"""Prepare v007 release documents from the frozen evaluation and manifest."""

import json
import re
from pathlib import Path

ROOT = Path.cwd()
STAGING = ROOT / "artifacts/retraining/v007-release"


def load(path):
    return json.loads((STAGING / path).read_text(encoding="utf-8"))


def source(name):
    return (ROOT / name).read_text(encoding="utf-8")


def paragraph(text, start, replacement):
    result, count = re.subn(r"(?m)^" + re.escape(start) + r".*$", lambda _: replacement, text)
    if count != 1:
        raise ValueError(f"Expected one paragraph beginning with {start!r}, found {count}")
    return result


def section(text, first, next_heading, body):
    start = text.index(first + "\n") + len(first) + 1
    end = text.index(next_heading, start)
    return text[:start] + "\n" + body.strip() + "\n\n" + text[end:]


def pct(value):
    return f"{value:.2%}"


def number(value):
    return f"{value:,}"


def table(headers, rows):
    return "\n".join([
        "| " + " | ".join(headers) + " |",
        "| " + " | ".join(["---"] * len(headers)) + " |",
        *["| " + " | ".join(map(str, row)) + " |" for row in rows],
    ])


report = load("evaluations/v007/report.json")
manifest = load("models/v007/manifest.json")
training = manifest["training"]
scoring = load("models/v007/scoring.json")
models = report["models"]
ensemble = models["ensemble"]
split = training["split"]
assert report["protocol"]["split"] == split
assert scoring["fraud_threshold"] == ensemble["threshold"]
assert sum(weight > 0 for weight in scoring["weights"].values()) >= 2
partitions = split["partitions"]
selection = scoring["selection_operating_point"]
weights = scoring["weights"]
calibration = scoring["calibration_methods"]
settings = training["parameters"]
thr = f'{scoring["fraud_threshold"]:.5f}'
ap, roc, f1 = (f'{ensemble[key]:.4f}' for key in ("average_precision", "roc_auc", "f1"))
precision, recall = (pct(ensemble[key]) for key in ("precision", "recall"))
a, b = (report["workflow"][name] for name in ("always-run", "adaptive"))
perf = report["workflow"]["performance"]
always_p95, adaptive_p95 = (perf[name]["latency_p95_ms"] for name in ("always-run", "adaptive"))
coverage = report["workflow"]["paired_loss_interval_95"]
xai = report["explainability"]
reports = report["reporting"]["samples"]
test_proof = (STAGING / "verification/v007/test-results.txt").read_text(encoding="utf-8")
tests = int(re.search(r"(\d+) passed", test_proof).group(1))
linked_report = "[Frozen evaluation](artifacts/evaluations/v007/report.json)"
linked_protocol = "[Split and evaluation protocol](artifacts/evaluations/v007/protocol.json)"
linked_scoring = "[Frozen scoring settings](artifacts/models/v007/scoring.json)"
test_link = "[Software verification](artifacts/verification/v007/test-results.txt)"
pdf_link = "[Approved example](artifacts/verification/v007/approved-report.pdf)"
model_names = {
    "ensemble": "Calibrated ensemble", "xgboost": "XGBoost", "random_forest": "Random Forest",
    "logistic_regression": "Logistic Regression", "isolation_forest": "Isolation Forest",
    "prevalence_baseline": "Constant fitted prevalence",
}

split_table = table(
    ["Partition", "Share", "Transactions", "Fraud", "Non-fraud", "Fraud prevalence"],
    [
        [name, share, number(p["rows"]), number(p["fraud"]), number(p["non_fraud"]), f'{p["fraud_rate"]:.3%}']
        for name, share, p in [
            ("Fitting", "70%", partitions["fit"]),
            ("Calibration", "5%", partitions["calibration"]),
            ("Selection", "5%", partitions["selection"]),
            ("Test", "20%", partitions["holdout"]),
        ]
    ],
)
score_table = table(
    ["Model", "Average precision", "ROC-AUC", "Accuracy", "Precision", "Recall", "F1", "Brier loss"],
    [[name, f'{m["average_precision"]:.4f}', f'{m["roc_auc"]:.4f}', pct(m["accuracy"]), pct(m["precision"]),
      pct(m["recall"]), f'{m["f1"]:.4f}', f'{m["brier"]:.5f}' if "brier" in m else "—"]
     for key, name in model_names.items() for m in [models[key]]],
)
confusion_table = table(
    ["Model", "Cutoff", "Alerts", "TP", "FP", "TN", "FN", "False-positive rate", "False-negative rate"],
    [[name, f'{m["threshold"]:.5f}', *[number(m[k]) for k in ("alerts", "tp", "fp", "tn", "fn")],
      pct(m["fpr"]), pct(m["fnr"])] for key, name in model_names.items() for m in [models[key]]],
)
matched = report["matched_component_alerts"]
matched_table = table(
    ["Model", "Alerts", "Frauds found", "False alerts", "Precision", "Recall"],
    [[model_names["ensemble"], number(ensemble["alerts"]), number(ensemble["tp"]), number(ensemble["fp"]),
      precision, recall]] +
    [[model_names[key], number(m["alerts"]), number(m["true_positives"]), number(m["false_positives"]),
      pct(m["precision"]), pct(m["recall"])] for key, m in matched.items()],
)
flow_table = table(
    ["Measure", "Always-run", "Adaptive"],
    [[label, fn(a[key]), fn(b[key])] for key, label, fn in (
        ("rule_checks", "Applicable rule checks", number), ("warning_events", "Warnings recorded", number),
        ("warning_recall", "Warning recall", pct), ("escalated", "Cases escalated", number),
        ("fraud_escalated", "Labelled frauds escalated", number), ("escalation_recall", "Fraud escalation recall", pct),
    )] + [["Missed warnings", "0", number(b["missed_warnings"])],
          ["Warm p95 latency", f"{always_p95:.1f} ms", f"{adaptive_p95:.1f} ms"]],
)
report_summary = (
    f"The stratified test contained {number(report['rows'])} transactions, including {number(report['fraud'])} labelled frauds. "
    f"The selected ensemble achieved average precision of {ap}, ROC-AUC of {roc}, precision of {precision}, "
    f"recall of {recall} and F1 of {f1}. At the frozen threshold of {thr}, it found "
    f"{number(ensemble['tp'])} frauds among {number(ensemble['alerts'])} alerts."
)
weights_summary = (
    f"The selected ensemble weights {calibration['xgboost']}-calibrated XGBoost at {weights['xgboost']:.1%} "
    f"and {calibration['random_forest']}-calibrated Random Forest at {weights['random_forest']:.1%}. "
    f"Logistic Regression uses {calibration['logistic_regression']} calibration and its probability contributes to "
    "component disagreement. Its fraud-ensemble weight is zero."
)
threshold_summary = (
    f"The frozen cutoff of {thr} achieved {pct(selection['precision'])} precision, {pct(selection['recall'])} recall "
    f"and a {pct(selection['alert_rate'])} alert rate on the selection partition. The rule takes the higher "
    "of the cutoff for a 10% alert budget and the highest cutoff recovering at least 65% of selection frauds. "
    "The budget takes priority when both constraints cannot be met. Isolation Forest flags the 97th calibration "
    "reference percentile independently of the classifier flag."
)
workflow_summary = (
    f"Adaptive routing executed {(1-b['rule_checks']/a['rule_checks']):.2%} fewer applicable checks and missed "
    f"{number(b['missed_warnings'])} experimental warnings. Fraud escalation recall was "
    f"{pct(a['escalation_recall'])} in always-run and {pct(b['escalation_recall'])} in adaptive mode. "
    f"Warm p95 latency was {always_p95:.1f} ms and {adaptive_p95:.1f} ms, respectively. "
    "The measured coverage loss supports keeping always-run as the default."
)
evidence_summary = (
    f"Component SHAP with the case trace met all five evidence criteria in "
    f"{sum(item['shap_plus_trace_rubric']==5 for item in xai)} of {len(xai)} sampled cases. The maximum component "
    f"additivity error was {max(item['max_additivity_error'] for item in xai):.2g}. "
    f"The template fallback produced the report sections in {sum(not item['generator_used'] for item in reports)} "
    f"of {len(reports)} reporting cases. The isolated PostgreSQL suite passed all {tests} tests and "
    "verified score parity, replay, explanation, reviewer approval and PDF export."
)
limitations = (
    "The random stratified holdout estimates performance on held-out transactions drawn from the same observation "
    "period. Records across partitions can share time periods or anonymised attributes. A later independent "
    "labelled cohort would be required to establish performance under temporal shift. The policy findings concern "
    "simulated controls, and the explanation checks evaluate numerical fidelity and evidence coverage."
)


def thesis():
    text = source("Thesis.md")
    revisions = {
        "Together these questions": "Together these questions define the contribution as the implementation and paired evaluation of an explainable IEEE-CIS payment-monitoring application. The design links predictive scores, warning coverage and case evidence within one evaluated workflow. User outcomes and regulatory effectiveness require operational evidence.",
        "Chapter 3 describes": "Chapter 3 describes the stratified model comparison, the paired evaluation of warning coverage and runtime, and the checks that link case evidence to reviewer-approved reports.",
        "The research uses the IEEE-CIS": "The research uses the IEEE-CIS historical transaction and identity files. It applies a seeded stratified 80/20 split to the labelled archive so development and testing retain the original fraud prevalence to whole-record precision. The evaluation combines a common labelled holdout for model comparisons with paired workflow tests and explicit policy fixtures.",
        "The research combines construction": "The research combines construction of an information-system artefact with retrospective, quantitative evaluation and scenario-based verification. The application integrates model training and versioning with a browser-based investigation workflow. The quantitative analysis estimates ranking and classification performance under a stratified protocol, while scenarios test policy boundaries and evidence availability. This build-and-evaluate cycle follows design science research in information systems (Hevner et al., 2004).",
        "The predictive study is": "The predictive study uses supervised binary classification with an unsupervised anomaly comparator. Logistic Regression, Random Forest, XGBoost and the calibrated ensemble are evaluated on the same stratified holdout. Isolation Forest supplies a separate percentile-based anomaly signal. Component comparisons use both their frozen thresholds and a retrospective common alert workload.",
        "1. **Data acquisition and chronological partitioning.**": "1. **Data acquisition and stratified partitioning.** The study joined available identity records to transactions by `TransactionID` and assigned the labelled rows to four disjoint partitions stratified by `isFraud`. Development comprised the fitting, calibration and selection partitions. The remaining 20% supplied the test set. The unlabelled competition files supplied replay inputs. " + linked_protocol,
        "6. **Predictive and operational evaluation.**": "6. **Predictive and operational evaluation.** The common stratified test supported comparisons using discrimination, accuracy, precision, recall, alert volumes and calibration. Both workflow modes evaluated the same scores and simulated policy definitions. Explanation and reporting checks assessed fidelity, trace coverage and review-to-export behaviour. " + linked_report,
        "**Unit of analysis and primary partitioning.**": "**Unit of analysis and stratified partitioning.** The unit was one eligible labelled transaction. With split seed 43, the study first set aside 20% using the fraud label for stratification. It partitioned the remaining 80% into 70% for fitting, 5% for calibration and 5% for selection. Development contained 472,432 transactions and 16,530 frauds. The test contained 118,108 transactions and 4,133 frauds. Both proportions round to 3.499%. Transaction identifiers were disjoint across partitions and their ordered hashes were recorded. " + linked_protocol + "\n\n" + split_table,
        "**Supplementary partitioning.**": "Two shuffled stratified folds inside the fitting partition selected estimator configurations. Each fold fitted its own preprocessing using its training rows. The test labels were used for allocation and final measurement, while candidate selection and calibration were confined to the designated development rows.",
        "**Review capacity.**": "**Review capacity.** The evaluation compared each model at its frozen cutoff and compared the component rankings at the ensemble's realised test alert count. Source transaction order broke ties. These matched comparisons describe ranking and workload on the observed test sample.",
        "The paired loss intervals used": f"The paired loss intervals used 120 bootstrap draws with seed 42 over {report['workflow']['time_blocks']} relative-day groups. This resampling retains paired observations within each time block (Politis and Romano, 1994). The intervals describe the measured workflow differences under this grouping. " + linked_protocol,
        "The project used the IEEE-CIS Fraud Detection benchmark": "The project used the IEEE-CIS Fraud Detection benchmark, which contains Vesta e-commerce transaction and identity records (Nguyen et al., 2022). The labelled transaction file supplied the four stratified partitions used for model development and testing. The competition test files supplied unlabelled transactions and identity context for replay.",
        "`TransactionID` links records": "`TransactionID` links records and identifies evidence for a case. `isFraud` supplies the training target and the evaluation outcome. Both fields are excluded from the predictors. Relative time contributes derived features and orders the raw event stream for prior-event counts. `card1` and `addr1` provide the proxy for earlier transaction activity.",
        "**Expanded research features.**": "",
        "The same fitted feature processor": "The same fitted feature processor and versioned settings support single-transaction scoring and batch evaluation. Logistic Regression, Random Forest and XGBoost use the same workbench input representation, which allows them to be compared on the common stratified test. [Scoring implementation](fraud_system/learning.py)",
        "1. **Compare fraud models and the calibrated ensemble.**": "1. **Compare fraud models and the calibrated ensemble.** Use the common 20% stratified test for discrimination and frozen-threshold metrics. Compare component scores at the ensemble's alert count to quantify ranking under a common workload. " + linked_report,
        "This chapter presented": "This chapter described the stratified 80/20 development and test design and the integration of calibrated fraud scores with anomaly detection, simulated controls, decision explanations and reporting. The methodology preserves the original fraud prevalence and uses separate fitting, calibration and selection stages before test scoring.",
        "The enhanced workbench improved": "The selected ensemble links a fraud probability to risk, simulated rule outcomes and a documented recommendation. The paired evaluation supports always-run checks under the tested policy. The application records explanations and reviewer-approved evidence for reconstruction of the assessment. " + limitations,
    }
    for start, replacement in revisions.items():
        text = paragraph(text, start, replacement)
    text = text.replace("thresholds were selected on later development data", "thresholds were selected on the separate development selection partition")
    text = text.replace("selects operating thresholds on later development data", "selects operating thresholds on its separate selection partition")
    text = text.replace("selected chronological bundle", "selected stratified bundle")
    text = text.replace("These values support chronological splits and time-window calculations.", "These values support ordering and time-window calculations.")
    text = text.replace("retains natural prevalence in each time window", "retains natural prevalence through stratified allocation")
    text = text.replace("artifacts/evaluations/v003/report.json", "artifacts/evaluations/v007/report.json")
    text = text.replace("v004", "v007").replace("artifacts/verification/approved-full-model-report.pdf", "artifacts/verification/v007/approved-report.pdf")
    text = section(text, "### 3.9.1 Machine Learning Model", "### 3.9.2", model_methods())
    text = section(text, "### 3.9.2 Fraud Classification Process", "## 3.10",
        """The fraud probability is the weighted average of the supervised components' calibrated probabilities. The grid evaluates equal weights and alternatives in one-eighth increments. Selection average precision determines the ensemble weights, using the development selection partition. The model's feature attributions and calibrated contributions remain available per component.

""" + weights_summary + "\n\n" + threshold_summary + " " + linked_scoring)
    text = section(text, "## 3.11 Performance Evaluation…", "## 3.12", evaluation_text())
    return text


def model_methods():
    lr, rf, xgb = (settings[k] for k in ("logistic_regression", "random_forest", "xgboost"))
    return (
        "Candidate configurations were evaluated using two shuffled stratified folds within the fitting partition. "
        "Each fold fitted its own preprocessor and selected candidates by mean validation average precision. "
        "The median best XGBoost iteration set the number of final boosting rounds. The final estimators were fitted "
        "anew on all fitting rows. Bagging and boosting allow the tree components to capture interactions among "
        "anonymised inputs (Breiman, 2001; Friedman, 2002).\n\n"
        f"- **Logistic Regression.** LBFGS, inverse regularisation strength {lr['C']} and class weighting set to "
        f"`{lr['class_weight']}`.\n"
        f"- **Random Forest.** {rf['n_estimators']} trees, maximum depth {rf['max_depth']} and at least "
        f"{rf['min_samples_leaf']} records per leaf, with square-root feature sampling.\n"
        f"- **XGBoost.** CPU histogram construction, depth {xgb['max_depth']}, learning rate {xgb['learning_rate']}, "
        f"minimum child weight {xgb['min_child_weight']}, L2 penalty {xgb['reg_lambda']}, positive-class weight "
        f"{xgb.get('scale_pos_weight',1)} and {training['xgboost_rounds']} boosting rounds.\n"
        "- **Isolation Forest.** 90 trees with up to 512 observations per tree. The detector fits unlabeled "
        "features from the fitting partition, with percentiles estimated from calibration records "
        "(Liu, Ting and Zhou, 2008).\n\n"
        "Sigmoid and isotonic calibrators were fitted on the calibration partition and compared on the selection "
        "partition by Brier loss (Silva Filho et al., 2023). The manifest records the selected parameters, "
        "partition descriptors, dependencies and checksums for the source and fitted artifacts. "
        "[Training manifest](artifacts/models/v007/manifest.json)"
    )


def evaluation_text():
    c, d = (report["cohorts"][key] for key in ("with_identity", "without_identity"))
    return (
        "**Predictive performance.** " + report_summary + "\n\n" + score_table + "\n\n" +
        "Average precision describes ranking across thresholds. The alert precision in the table is the share "
        "of fraud among alerts at each model's frozen cutoff. Isolation Forest uses reference percentiles. "
        "The constant fitted-prevalence score provides a discrimination baseline.\n\n" + confusion_table + "\n\n" +
        "**Review workload.** The following retrospective comparison fixes alert volumes at the ensemble's "
        "test alert count. It does not determine the deployed threshold.\n\n" + matched_table + "\n\n" +
        f"**Identity coverage.** Average precision was {c['metrics']['average_precision']:.4f} among "
        f"{number(c['rows'])} records with identity data and {d['metrics']['average_precision']:.4f} among "
        f"{number(d['rows'])} without it. The cohorts also differ in fraud prevalence and composition.\n\n" +
        "**Orchestration effectiveness.** " + workflow_summary + "\n\n" + flow_table + "\n\n" +
        "The evaluation used strictly earlier observations for historical velocity, including earlier raw "
        "transactions from outside the test sample. The paired timing measures the local scoring and "
        "coordination path. " + linked_report + "\n\n" +
        "**Explainability and reporting.** " + evidence_summary + " " + test_link + " · " + pdf_link + "\n\n" +
        "**Interpretation and validity.** " + limitations
    )


def readme():
    text = source("README.md")
    text = paragraph(text, "Training publishes an immutable bundle.",
        "Training publishes an immutable bundle. This workspace serves the v007 calibrated ensemble, "
        "fitted from scratch on a stratified 80/20 development and test split. Earlier bundles can still "
        "serve their recorded cases. Use an unused bundle identifier for a fresh training run.")
    text = paragraph(text, "- The v001 smoke bundle",
        "- `artifacts/models/v007/` contains the selected fitted estimators, preprocessing, calibrators, "
        "scoring configuration and checksum manifest. Load bundles produced locally from trusted code.")
    text = paragraph(text, "- The evaluation directories",
        "- `artifacts/evaluations/v007/` contains the active split protocol, benchmark report and "
        "interpretability results. Superseded benchmark files are archived under `artifacts/archive/pre-v007/`.")
    text = section(text, "### Measured study results", "## Verification",
        report_summary + "\n\n" + weights_summary + "\n\n" + workflow_summary + "\n\n" +
        linked_report + " · " + linked_protocol + " · " + linked_scoring + "\n\n" +
        "### Repeat the stratified evaluation\n\n"
        "Use the same data and dependency versions. The split seed is 43. Fit-only cross-validation and "
        "the estimators use seed 42. Change the bundle version if the example identifier already exists.\n\n"
        """```powershell
& $python -m fraud_system train --version v008 --enhanced --stratified-seed 43
& $python -m fraud_system evaluate --version v008
```

The evaluation reconstitutes the holdout from the frozen seed and transaction identifiers and verifies the source data checksums.
""")
    return text.replace("v004", "v007")


def project():
    text = source("Project.md")
    for start, replacement in {
        "The study used all 590,540": "The study used all 590,540 labelled IEEE-CIS transactions in a "
            "stratified 80/20 development and test design. Both sets retained approximately 3.499% fraud. "
            + report_summary + " " + workflow_summary,
        "**Aim.** Design": "**Aim.** Develop and evaluate an explainable multi-agent application for payment fraud "
            "detection and simulated compliance monitoring using a stratified IEEE-CIS benchmark.",
        "1. Build a reproducible data pipeline": "1. Build a reproducible pipeline for identity joins, missingness, "
            "and disjoint stratified fitting, calibration, selection and test partitions.",
        "6. Investigate the feasibility": "6. Evaluate the ensemble and component rankings at a common review workload.",
        "- **RQ1. Predictive performance.**": "- **RQ1. Predictive performance.** How does the calibrated ensemble "
            "compare with its component models on a common stratified test?",
        "- **RQ4. Operating target.**": "- **RQ4. Review workload.** How many frauds does each ranking retrieve at "
            "the ensemble's observed alert volume?",
        "- **RQ1.**": "- **RQ1.** " + report_summary,
        "- **RQ2.**": "- **RQ2.** " + workflow_summary,
        "- **RQ4.**": "- **RQ4.** The comparison at the ensemble alert count evaluates how many frauds each score "
            "could prioritise under a common review capacity. The frozen cutoffs serve the separate purpose of "
            "measuring each model's recorded operating behaviour.",
        "- **Dataset validity.**": "- **Dataset validity.** " + limitations,
        "The application demonstrates a research workflow": "The application integrates scoring, simulated policy checks, "
            "explanation and reviewer-approved reporting. The selected calibrated ensemble is evaluated on the common "
            "stratified holdout. Always-run remains the default under the measured policy coverage and runtime. "
            + limitations,
        "3. **Methodology.**": "3. **Methodology.** Use Section 3 for the stratified partition counts, preprocessing, "
            "model selection, calibration and threshold selection. " + linked_protocol,
        "5. **Results.**": "5. **Results.** Use Section 6 for holdout scores, common alert volume, paired policy checks, "
            "explanation evidence and report verification. " + linked_report,
        "7. **Appendices.**": "7. **Appendices.** Include the feature schema, frozen configuration, split protocol, "
            "example evidence events and approved report. " + linked_protocol + " · " + pdf_link,
        "Useful figures include the temporal validation timeline":
            "Supporting figures include the stratified split diagram, system architecture, held-out precision–recall "
            "and ROC curves, paired policy results and an evidence-linked report page. Label any demonstration "
            "capture with the bundle used to generate it.",
    }.items():
        text = paragraph(text, start, replacement)
    text = section(text, "### 3.2 Chronological design", "### 3.3",
        "The labelled archive was randomly partitioned by transaction and stratified by the fraud label "
        "with split seed 43. Each development partition and the test kept the original class proportions "
        "to whole-record precision. All test labels were set aside for the benchmark. The final test includes "
        "transactions across the observation period.\n\n" + split_table + "\n\n" + linked_protocol)
    text = text.replace("### 3.2 Chronological design", "### 3.2 Stratified 80/20 design")
    text = section(text, "### 3.4 Model development and versioning", "### 3.5",
        model_methods() + "\n\n" + weights_summary + "\n\n" + threshold_summary + " " + linked_scoring)
    text = section(text, "### 5.2 The five assessment samples", "### 5.3",
        "The prediction form offers five IEEE-CIS competition test records, one per product code. "
        "Selecting a sample loads its supported values, and submitting it creates a new assessment using "
        "the active bundle. These unlabelled records illustrate input handling and case evidence. "
        "Model performance is measured on the separate labelled stratified test. [Sample inputs](ui/src/predictionSample.ts) "
        "· " + linked_report)
    text = section(text, "## 6. Results", "## 7. Verification",
        "### 6.1 Stratified holdout and matched review workload\n\n" + evaluation_text())
    text = section(text, "### 7.1 Software verification", "### 7.2",
        evidence_summary + " " + test_link + " · " + pdf_link)
    text = section(text, "### 7.2 Environment and repeatable steps", "## 8. Discussion",
        "Native and Compose startup use `v007` by default. A fresh run uses the labelled CSVs, a new "
        "immutable bundle version and the recorded stratification seed. The evaluator verifies the source "
        "hashes and recorded membership before scoring. [Reproduction commands](README.md#repeat-the-stratified-evaluation) "
        "· " + linked_protocol)
    text = re.sub(r"artifacts/models/v00[1-6]/", "artifacts/models/v007/", text)
    text = text.replace("The enhanced `v003` profile", "The selected enhanced feature profile")
    text = text.replace(" · [Accuracy benchmark view](artifacts/verification/fraudtrace-evaluation-accuracy.png)", "")
    return text


def requirements():
    text = source("Project_Requirement.md")
    text = paragraph(text, "1. **Fraud detection.**",
        "1. **Fraud detection.** Retrain Logistic Regression, Random Forest, XGBoost and independent Isolation "
        "Forest. Calibrate supervised scores and evaluate the selected ensemble and component rankings on a common "
        "stratified 20% holdout.")
    text = paragraph(text, "4. Use four contiguous labelled windows",
        "4. Assign labelled transactions to disjoint fitting, calibration, selection and test partitions of "
        "70%, 5%, 5% and 20% using stratification by `isFraud`. Stratified cross-validation inside fitting "
        "selects candidates. Freeze all fitted scores, weights, thresholds and policy before test measurement. "
        "Record source checksums and partition membership hashes. Use competition test files for unlabelled replay. "
        + linked_protocol)
    text = paragraph(text, "5. Compare class weighting",
        "5. Compare class weights in the fitting partition. Maintain the original fraud prevalence across "
        "partitions using stratification. Document the temporal gap and changes in feature availability when "
        "replaying the unlabelled competition files.")
    text = paragraph(text, "- **Weighted ensemble.**",
        "- **Weighted ensemble.** Fit simplex weights on the selection partition using average precision. "
        + weights_summary + " " + threshold_summary + " " + linked_scoring)
    text = paragraph(text, "The first release uses",
        "The selected release uses a local worker, PostgreSQL, deterministic Python orchestration, React, "
        "PDF/JSON reporting and a stratified holdout. The model, policy and decision settings are frozen "
        "before test evaluation. Reviewers approve the selected report version before export.")
    return text


destination = STAGING / "documents"
destination.mkdir(exist_ok=True)
for filename, prepared in [
    ("Thesis.md", thesis()), ("README.md", readme()), ("Project.md", project()), ("Project_Requirement.md", requirements()),
]:
    assert not re.search(r"artifacts/(?:evaluations/v00[1-6]|research/(?:chronological|stratified)-80-20|verification/v004)", prepared), filename
    (destination / filename).write_text(prepared, encoding="utf-8")
