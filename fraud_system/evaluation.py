import platform
import time
from collections import Counter, defaultdict
from datetime import datetime, timezone

import joblib
import numpy as np
import pandas as pd
import psutil
from sklearn.metrics import (accuracy_score, average_precision_score, brier_score_loss, confusion_matrix,
                             f1_score, precision_recall_curve, precision_score, recall_score, roc_auc_score, roc_curve)

from .config import DATA, EVALUATION_ROOT, SEED, THREADS
from .data import AMOUNT, KEY, TARGET, TIME, eligible, fingerprint, iter_joined, record, write_json
from .explain import Explainers
from .learning import Bundle, SUPERVISED, predict
from .policy import (AnomalySignal, FraudSignal, assess_risk, evaluate_rules, historical_velocity, signal_from_scores)
from .reporting import generate, packet_for, template
from .workflow import analyse

PROTOCOL = {"version": "paired-ieee-cis-1", "max_escalation_recall_loss": .01,
            "max_warning_recall_loss": .01, "critical_mandatory_misses": 0,
            "target_p95_speedup": .10, "bootstrap_seed": SEED, "bootstrap_repetitions": 120,
            "benchmark_cases": 32, "benchmark_repeats": 2, "relative_block_seconds": 86400}
WARNING = {"WARN", "FAIL"}


def sampled(array, limit=160):
    indices = np.unique(np.linspace(0, len(array)-1, min(limit, len(array)), dtype=int))
    return np.asarray(array)[indices].tolist()


def metrics(y, values, threshold, *, probability=True):
    labels = np.asarray(values) >= threshold
    tn, fp, fn, tp = confusion_matrix(y, labels, labels=[0,1]).ravel().tolist()
    result = {"threshold": threshold, "alerts": int(labels.sum()), "tn":tn, "fp":fp,"fn":fn,"tp":tp,
        "accuracy": float(accuracy_score(y, labels)), "precision": float(precision_score(y, labels, zero_division=0)),
        "recall": float(recall_score(y, labels, zero_division=0)), "f1": float(f1_score(y, labels, zero_division=0)),
        "fpr": fp/max(fp+tn,1), "fnr":fn/max(fn+tp,1)}
    if len(set(y)) == 2:
        p, r, _ = precision_recall_curve(y, values)
        fpr, tpr, _ = roc_curve(y, values)
        result |= {"average_precision":float(average_precision_score(y, values)), "roc_auc":float(roc_auc_score(y, values)),
                   "precision_recall":sampled(np.column_stack((r,p))), "roc":sampled(np.column_stack((fpr,tpr)))}
    if probability:
        result["brier"] = float(brier_score_loss(y, values))
        result["calibration"] = []
        bins = np.minimum((np.asarray(values)*10).astype(int), 9)
        for index in range(10):
            mask = bins == index
            if mask.any():
                result["calibration"].append({"predicted":float(np.mean(values[mask])),
                    "observed":float(np.mean(y[mask])), "rows":int(mask.sum())})
    return result


def compare_operating_points(target, baseline_scores, candidate_scores, baseline_threshold, candidate_threshold):
    fraud = int(target.sum())

    def operating_point(marked):
        true_positives = int(target[marked].sum())
        alerts = int(marked.sum())
        return {"alerts": alerts, "true_positives": true_positives, "false_positives": alerts - true_positives,
                "precision": true_positives / alerts if alerts else 0., "recall": true_positives / fraud}

    def top_ranked(order, count):
        marked = np.zeros(len(target), dtype=bool)
        marked[order[:count]] = True
        return operating_point(marked)

    baseline = operating_point(baseline_scores >= baseline_threshold)
    candidate = operating_point(candidate_scores >= candidate_threshold)
    order = np.argsort(-candidate_scores, kind="stable")
    recovered_fraud = np.cumsum(target[order])
    matched_recall_count = (int(np.searchsorted(recovered_fraud, baseline["true_positives"]) + 1)
                            if baseline["true_positives"] else 0)
    five_percent_budget = int(len(target) * .05)
    return {
        "baseline": baseline | {"threshold": baseline_threshold,
                                "average_precision": float(average_precision_score(target, baseline_scores))},
        "candidate": candidate | {"threshold": candidate_threshold,
                                  "average_precision": float(average_precision_score(target, candidate_scores))},
        "candidate_at_baseline_alert_count": top_ranked(order, baseline["alerts"]),
        "candidate_at_baseline_true_positives": top_ranked(order, matched_recall_count),
        "at_five_percent_alert_budget": {
            "baseline": top_ranked(np.argsort(-baseline_scores, kind="stable"), five_percent_budget),
            "candidate": top_ranked(order, five_percent_budget),
        },
        "tie_break": "chronological input order",
    }


def holdout(bundle):
    smoke = bundle.manifest["profile"] == "smoke"
    training = bundle.manifest["training"]
    if "split" in training:
        return stratified_holdout(training["split"], bundle.scoring["policy"])
    skipped = 0
    windows = training["windows"]
    if not isinstance(windows, (list, tuple)) or len(windows) != 3:
        raise ValueError("Chronological evaluation requires three recorded training boundaries")
    limit = training["limit"]
    lower = windows[1 if smoke else 2] + 1
    upper = windows[2] if smoke else None
    warmup_start = max(0, lower - bundle.scoring["policy"]["velocity_window_seconds"])
    history = {}
    selected = []
    velocities = []
    collected = 0
    for frame in iter_joined("train", labels=True, lower=warmup_start, upper=upper):
        valid = frame[eligible(frame)]
        keep = pd.Series(False, index=valid.index)
        for index, t in zip(valid.index, valid.to_dict("records")):
            velocity = historical_velocity(record(t), history, bundle.scoring["policy"])
            if t[TIME] < lower:
                continue
            if smoke and skipped < limit:
                skipped += 1
                continue
            if smoke and collected >= limit:
                break
            keep.at[index] = True
            collected += 1
            velocities.append(velocity)
        selected.append(valid[keep])
        if smoke and collected >= limit:
            break
    return pd.concat(selected, ignore_index=True), velocities


def stratified_holdout(split, policy):
    from .splits import PARTITIONS, stratified_membership

    if split["method"] != "stratified_80_20":
        raise ValueError("Unsupported evaluation split")
    membership, reproduced = stratified_membership(split["seed"])
    if reproduced != split:
        raise ValueError("Stratified holdout does not reproduce the frozen split")

    history = {}
    selected = []
    velocities = []
    holdout_group = PARTITIONS.index("holdout")
    for chunk in iter_joined("train", labels=True):
        valid = chunk[eligible(chunk)]
        keep = valid[KEY].map(membership).eq(holdout_group)
        # Replay prior observations from the raw archive without fraud labels.
        inputs = valid[[TIME, "card1", "addr1"]].to_dict("records")
        for transaction, is_test in zip(inputs, keep):
            velocity = historical_velocity(record(transaction), history, policy)
            if is_test:
                velocities.append(velocity)
        selected.append(valid.loc[keep])
    frame = pd.concat(selected, ignore_index=True)
    if len(frame) != split["partitions"]["holdout"]["rows"] or len(velocities) != len(frame):
        raise ValueError("Evaluated transaction counts differ from the frozen holdout")
    return frame, velocities


def scenario_checks(bundle):
    policy = bundle.scoring["policy"]
    cases = [
        ("below_limit", 999, .2, None, None, "HIGH_AMOUNT", "PASS"),
        ("equal_limit", 1000, .2, None, None, "HIGH_AMOUNT", "WARN"),
        ("above_limit", 1001, .2, None, None, "HIGH_AMOUNT", "WARN"),
        ("missing_proxy_history", 40, .2, None, False, "RAPID_REPEAT", "UNKNOWN"),
        ("enhanced_warning_can_be_skipped", 40, .91, 0, None, "UNUSUAL_PATTERN", "WARN"),
        ("critical_simulated_match", 1000, .2, None, True, "SIMULATED_MATCH", "FAIL"),
    ]
    results = []
    for name, amount, percentile, velocity, fixture, rule_id, expected in cases:
        t = {AMOUNT:amount, "synthetic":fixture is not None}
        if fixture is not None:
            t |= {"card1":100, "addr1":100, "synthetic_watchlist_match":fixture}
        fraud = FraudSignal(.0001, .5, .005, {})
        anomaly = AnomalySignal(-.4, percentile, .97)
        risk = assess_risk(t, fraud, anomaly, velocity, policy)
        computed = {mode:evaluate_rules(t, fraud, anomaly, risk, velocity, mode, policy) for mode in ("adaptive","always-run")}
        statuses = {mode:next(rule["status"] for rule in result["rules"] if rule["id"]==rule_id) for mode,result in computed.items()}
        results.append({"scenario":name,"rule":rule_id,"expected":expected,**statuses,
                        "reference_correct":statuses["always-run"]==expected,
                        "adaptive_warning_missed":expected in WARNING and statuses["adaptive"] not in WARNING,
                        "adaptive_recommendation":computed["adaptive"]["recommendation"]})
    return results


def paired(bundle, frame, components, ensemble, raw, percentile, velocities):
    modes = ("adaptive","always-run")
    outputs = {mode:Counter() for mode in modes}
    blocks = defaultdict(Counter)
    band = []
    for index, (row, velocity) in enumerate(zip(frame.to_dict("records"), velocities)):
        transaction = record(row)
        flagged = bool(row[TARGET])
        block = blocks[row[TIME]//PROTOCOL["relative_block_seconds"]]
        fraud, anomaly = signal_from_scores(bundle, {name:value[index] for name,value in components.items()},
                                            ensemble[index], raw[index], percentile[index])
        policy = bundle.scoring["policy"]
        risk = assess_risk(transaction, fraud, anomaly, velocity, policy)
        band.append(risk.band)
        decisions = {}
        for mode in modes:
            decision = evaluate_rules(transaction, fraud, anomaly, risk, velocity, mode, policy)
            counts = outputs[mode]
            counts["escalated"] += decision["review_required"]
            counts["fraud_escalated"] += int(flagged and decision["review_required"])
            counts["full"] += int(decision["routing"] == "full")
            counts["reduced"] += int(decision["routing"] == "reduced")
            counts["applicable"] += sum(rule["applicable"] for rule in decision["rules"])
            counts.update(rule["status"] for rule in decision["rules"])
            decisions[mode] = decision
        reference = {rule["id"] for rule in decisions["always-run"]["rules"] if rule["status"] in WARNING}
        adaptive = {rule["id"] for rule in decisions["adaptive"]["rules"] if rule["status"] in WARNING}
        outputs["always-run"]["warning_events"] += len(reference)
        outputs["adaptive"]["warning_events"] += len(reference & adaptive)
        outputs["adaptive"]["missed_warnings"] += len(reference - adaptive)
        block["fraud"] += flagged
        block["fraud_difference"] += int(flagged)*(int(decisions["always-run"]["review_required"])-int(decisions["adaptive"]["review_required"]))
        block["warnings"] += len(reference)
        block["warning_difference"] += len(reference-adaptive)
    rng = np.random.default_rng(SEED)
    samples = list(blocks.values())
    deltas = []
    for _ in range(PROTOCOL["bootstrap_repetitions"]):
        chosen = rng.choice(len(samples), len(samples), replace=True)
        rollup = sum((samples[index] for index in chosen), Counter())
        deltas.append([rollup["fraud_difference"]/max(rollup["fraud"],1),
                       rollup["warning_difference"]/max(rollup["warnings"],1)])
    for mode in modes:
        counts = outputs[mode]
        counts["rule_checks"] = sum(counts[key] for key in ("PASS","WARN","FAIL","UNKNOWN","ERROR"))
        counts["escalation_recall"] = counts["fraud_escalated"]/max(int(frame[TARGET].sum()),1)
        counts["warning_recall"] = counts["warning_events"]/max(outputs["always-run"]["warning_events"],1)
    return {**outputs, "time_blocks":len(blocks), "paired_loss_interval_95":{
        "escalation":np.quantile(deltas,[.025,.975],axis=0)[:,0].tolist(),
        "warnings":np.quantile(deltas,[.025,.975],axis=0)[:,1].tolist()}}, np.asarray(band)


def timings(bundle, frame, velocity):
    process = psutil.Process()
    modes = ("adaptive","always-run")
    sample = np.linspace(0,len(frame)-1,min(PROTOCOL["benchmark_cases"],len(frame)),dtype=int)
    def measure(mode, active):
        timings_ms = []
        by_agent = defaultdict(list)
        peak = process.memory_info().rss
        cpu_before = time.process_time()
        for index in sample:
            start = time.perf_counter()
            _, trace = analyse(record(frame.iloc[index].to_dict()), active, "research", "research", mode,
                               velocity=velocity[index])
            timings_ms.append((time.perf_counter()-start)*1000)
            for event in trace:
                if event["elapsed_ms"] and event["stage"] == "COMPLETED":
                    by_agent[event["agent"]].append(event["elapsed_ms"])
            peak = max(peak, process.memory_info().rss)
        return {"ms":timings_ms,"cpu_seconds":time.process_time()-cpu_before,"observed_peak_rss_bytes":peak,
                "per_agent_ms":dict(by_agent)}
    warm = defaultdict(list)
    cold = defaultdict(list)
    for iteration in range(PROTOCOL["benchmark_repeats"]):
        for mode in (modes if iteration%2==0 else modes[::-1]):
            start = time.perf_counter()
            loaded = Bundle(bundle.version)
            load_ms = (time.perf_counter()-start)*1000
            cold[mode].append({"bundle_start_ms":load_ms,"first_workload":measure(mode, loaded)})
            warm[mode].append(measure(mode, bundle))
    result = {}
    for mode in modes:
        times = [value for item in warm[mode] for value in item["ms"]]
        agent = defaultdict(list)
        for item in warm[mode]:
            for name, values in item["per_agent_ms"].items():
                agent[name].extend(values)
        result[mode] = {"warm_runs":warm[mode], "cold_runs":cold[mode], "latency_p50_ms":float(np.median(times)),
                        "latency_p95_ms":float(np.quantile(times,.95)), "throughput_per_second":1000*len(times)/sum(times),
                        "agents":{name:{"p50_ms":float(np.median(values)),"p95_ms":float(np.quantile(values,.95))}
                                  for name,values in agent.items()}}
    return result


def interpretability(bundle, data, bands, engine):
    rng = np.random.default_rng(SEED)
    groups = {"all": np.arange(len(data)), "with_identity":np.flatnonzero(data["identity_present"]),
              "without_identity":np.flatnonzero(~data["identity_present"]), "low_risk":np.flatnonzero(bands=="low"),
              "high_risk":np.flatnonzero(bands=="high")}
    result = {"bundle":bundle.version, "seed":SEED,"sample":"seeded random sample within holdout cohort","cohorts":{}}
    for group, indices in groups.items():
        if len(indices) < 8:
            continue
        sample = rng.choice(indices, min(120,len(indices)), replace=False)
        matrix = bundle.processor.transform(data.iloc[sample])
        models = {}
        for name in SUPERVISED:
            contributions, _, _, errors, units = engine.explain_matrix(name,matrix)
            summary = [{"feature":feature,"mean_absolute":float(np.mean(np.abs(values))),
                        "standard_error_absolute":float(np.std(np.abs(values),ddof=1)/np.sqrt(len(values))),
                        "signed_quantiles":np.quantile(values,[.05,.25,.5,.75,.95]).tolist()}
                       for feature,values in contributions.items()]
            models[name] = {"units":units,"max_additivity_error":float(errors.max()),
                            "features":sorted(summary,key=lambda row:row["mean_absolute"],reverse=True)}
        result["cohorts"][group] = {"rows":len(indices),"sample_size":len(sample),"models":models}
    sample = data.iloc[rng.choice(len(data), min(800,len(data)),replace=False)]
    target = sample[TARGET].to_numpy()
    matrix = bundle.processor.transform(sample)
    baseline = bundle.ensemble(bundle.supervised(matrix))
    ap = average_precision_score(target,baseline)
    source_fields = list(dict.fromkeys(bundle.processor.origins()))
    permutation = []
    correlated = {"amount_and_log":["TransactionAmt","amount_log"],"C1_C2":["C1","C2"]}
    for fields in [[feature] for feature in source_fields]+list(correlated.values()):
        columns = [index for index, name in enumerate(bundle.processor.origins()) if name in fields]
        scores = []
        for _ in range(3):
            varied = matrix.copy()
            varied[:,columns] = matrix[rng.permutation(len(matrix))][:,columns]
            scores.append(float(ap-average_precision_score(target,bundle.ensemble(bundle.supervised(varied)))))
        permutation.append({"features":fields,"mean_ap_drop":float(np.mean(scores)),"std":float(np.std(scores)), "repeats":scores})
    result["permutation"] = {"sample_size":len(sample),"metric":"average_precision","baseline":float(ap),
                             "groups":sorted(permutation,key=lambda row:row["mean_ap_drop"],reverse=True)}
    return result


def explanation_rubric(bundle, frame, mode, velocity, explainer, ensemble, bands):
    def rank(values):
        return set(sorted(values, key=lambda item:abs(item["contribution"]),reverse=True)[i]["feature"]
                   for i in range(min(5,len(values))))
    rng = np.random.default_rng(SEED)
    flagged = ensemble >= bundle.scoring["fraud_threshold"]
    strata = defaultdict(list)
    for index, (label, predicted, band, identity) in enumerate(zip(frame[TARGET],flagged,bands,frame["identity_present"])):
        strata[(int(label),bool(predicted),band,bool(identity))].append(index)
    indices = [int(rng.choice(group)) for group in strata.values()]
    results = []
    reports = []
    alternate = Explainers(bundle, background=bundle.background[-64:])
    for index in indices:
        row = record(frame.iloc[index].to_dict())
        scoring, trace = analyse(row,bundle,"research","research",mode,velocity=velocity[index])
        baseline = explainer.local(row)
        perturb = explainer.local({**row,AMOUNT:row[AMOUNT]*1.01})
        alternative = alternate.local(row)
        stability = {}
        for name in SUPERVISED:
            a,b,c = (rank(item["models"][name]["features"]) for item in (baseline,perturb,alternative))
            stability[name] = {"amount_perturbation_jaccard":len(a&b)/max(len(a|b),1),
                               "background_change_jaccard":len(a&c)/max(len(a|c),1) if name=="logistic_regression" else None}
        original_score = scoring["fraud"]["probability"]
        hypothetical = []
        for factor in (.8,1.2):
            value = max(.01,row[AMOUNT]*factor)
            score = float(bundle.predict_frame(pd.DataFrame([{**row,AMOUNT:value}]))[1][0])
            if (score>=bundle.scoring["fraud_threshold"]) != scoring["fraud"]["flag"]:
                hypothetical.append({"amount":value,"verified_score":score,"original_amount":row[AMOUNT],"original_score":original_score})
        points = sum(item["points"] for item in scoring["risk"]["factors"].values())
        evidence = {"model_score":bool(baseline["models"]),"risk_math":abs(points-scoring["risk"]["score"])<1e-8,
                    "rule_findings":len(scoring["rules"])==len(bundle.scoring["policy"]["rules"]),
                    "routing":any(event["agent"]=="coordinator" for event in trace),"review_reason":bool(scoring["reasons"])}
        results.append({"label":int(frame[TARGET].iloc[index]),"classifier_flag":bool(flagged[index]),"risk_band":bands[index],
                        "identity":bool(frame["identity_present"].iloc[index]),
                        "shap_only_rubric":1, "shap_plus_trace_rubric":sum(evidence.values()),"criteria":evidence,
                        "max_additivity_error":max(m["additivity_error"] for m in baseline["models"].values()),"stability":stability,
                        "hypothetical_amount_crossings":hypothetical,"counterfactual_status":"verified" if hypothetical else "no_crossing_in_tested_range"})
        case = {"id":"research","version":1}
        run = {"id":"research","bundle":bundle.version,"assessment":scoring}
        evidence_packet = packet_for(case,run,trace,[])
        start = time.perf_counter()
        report = template(evidence_packet)
        template_ms = (time.perf_counter()-start)*1000
        start = time.perf_counter()
        generated, validation = generate(evidence_packet)
        reports.append({"template_ms":template_ms,"draft_path_ms":(time.perf_counter()-start)*1000,
                        "template_sections":len(report["sections"]),"generated_sections":len(generated["sections"]),
                        "validation":validation,"generator_used":generated["mode"]=="generative"})
    return results,reports


def evaluate(bundle_version, root=EVALUATION_ROOT, *, baseline_version=None):
    bundle = Bundle(bundle_version)
    baseline = Bundle(baseline_version) if baseline_version else None
    training = bundle.manifest["training"]
    if baseline is not None and (
        bundle.manifest["profile"] != "full" or baseline.manifest["profile"] != "full"
        or bundle.manifest["source_fingerprints"] != baseline.manifest["source_fingerprints"]
        or training["windows"] != baseline.manifest["training"]["windows"]
        or training.get("split") != baseline.manifest["training"].get("split")
    ):
        raise ValueError("Comparison requires two full bundles fitted and evaluated on the same dataset windows")
    path = root / bundle_version
    if (path/"report.json").exists():
        raise FileExistsError("Evaluation already exists for this immutable bundle")
    protocol = {**PROTOCOL, "bundle":bundle.version,
                "manifest_sha256":fingerprint(bundle.path/"manifest.json")}
    if "split" in training:
        protocol["split"] = training["split"]
    write_json(path/"protocol.json", protocol)
    for name in ("train_transaction.csv","train_identity.csv"):
        if fingerprint(DATA/name) != bundle.manifest["source_fingerprints"][name]:
            raise ValueError("Training source fingerprint changed")
    frame, velocity = holdout(bundle)
    print(f"Scoring {len(frame):,} {bundle.manifest['profile']} evaluation rows",flush=True)
    components, ensemble, raw, percentile = bundle.predict_frame(frame)
    target = frame[TARGET].to_numpy()
    models = {name:metrics(target,values,bundle.scoring["component_thresholds"][name]) for name,values in components.items()}
    models["ensemble"] = metrics(target,ensemble,bundle.scoring["fraud_threshold"])
    models["isolation_forest"] = metrics(target,percentile,bundle.scoring["anomaly_threshold"],probability=False)
    if "split" in training:
        prevalence = training["split"]["partitions"]["fit"]["fraud_rate"]
        models["prevalence_baseline"] = metrics(target, np.full(len(target), prevalence), .5)
    matched_components = {
        name: compare_operating_points(
            target, ensemble, values, bundle.scoring["fraud_threshold"], models[name]["threshold"]
        )["candidate_at_baseline_alert_count"]
        for name, values in (components | {"isolation_forest": percentile}).items()
    }
    operating_points = None
    if baseline is not None:
        baseline_scores = baseline.ensemble(baseline.supervised(baseline.processor.transform(frame)))
        operating_points = {"baseline_bundle": baseline.version, "candidate_bundle": bundle.version} | compare_operating_points(
            target, baseline_scores, ensemble, baseline.scoring["fraud_threshold"], bundle.scoring["fraud_threshold"])
        print("Matched operating points:", operating_points, flush=True)
    restricted = joblib.load(bundle.path/"preprocessing/restricted.joblib")
    restricted_model = joblib.load(bundle.path/"models/restricted_logistic.joblib")
    restricted_score = predict("logistic_regression",restricted_model,restricted.transform(frame))
    sensitivity = {"restricted_logistic_average_precision":float(average_precision_score(target,restricted_score)),
                   "full_logistic_uncalibrated_average_precision":float(average_precision_score(
                       target,predict("logistic_regression",bundle.models["logistic_regression"],bundle.processor.transform(frame))))}
    cohorts = {}
    for label,mask in (("with_identity",frame["identity_present"].to_numpy()),("without_identity",~frame["identity_present"].to_numpy())):
        cohorts[label] = {"rows":int(mask.sum()),"fraud":int(target[mask].sum()),"metrics":metrics(
            target[mask],ensemble[mask],bundle.scoring["fraud_threshold"])}
    comparison,bands = paired(bundle,frame,components,ensemble,raw,percentile,velocity)
    comparison["performance"] = timings(bundle,frame,velocity)
    comparison["scenarios"] = scenario_checks(bundle)
    comparison["critical_mandatory_missed"] = sum(item["adaptive_warning_missed"] and item["rule"]=="HIGH_AMOUNT"
                                                 for item in comparison["scenarios"])
    print("Computed paired workflow results. Evaluating explanation fidelity.",flush=True)
    explainer = Explainers(bundle)
    global_xai = interpretability(bundle,frame,bands,explainer)
    write_json(path/"interpretability.json",global_xai)
    xai,reporting = explanation_rubric(bundle,frame,"adaptive",velocity,explainer,ensemble,bands)
    summary = {"bundle":bundle.version,"profile":bundle.manifest["profile"],"evaluated_at":datetime.now(timezone.utc).isoformat(),
               "rows":len(frame),"fraud":int(target.sum()),"prevalence":float(np.mean(target)), "models":models,
               "cohorts":cohorts,"restricted_features":sensitivity,"workflow":comparison,"explainability":xai,
               "matched_component_alerts":matched_components,
               "reporting":{"samples":reporting,"manual_effort":"unmeasured","human_usefulness":"unmeasured"},
               "hardware":{"system":platform.platform(),"cpu":platform.processor(),"logical_cpus":psutil.cpu_count(),
                           "ram_bytes":psutil.virtual_memory().total,"training_threads":THREADS},
               "protocol":protocol,"source_time_range":[int(frame[TIME].min()),int(frame[TIME].max())]}
    if operating_points is not None:
        summary["operating_point_comparison"] = operating_points
    write_json(path/"report.json",summary)
    return summary
