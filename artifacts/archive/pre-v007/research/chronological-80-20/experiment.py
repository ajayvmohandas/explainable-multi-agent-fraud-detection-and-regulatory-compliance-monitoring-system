"""Run an isolated chronological 80/20 comparison using the workbench pipeline."""

import argparse
import functools
import json
from pathlib import Path
from unittest.mock import patch

import numpy as np
import pandas as pd

from fraud_system import config, data, learning

ROOT = config.ARTIFACTS / "research" / "chronological-80-20"
MODELS = ROOT / "models"
RUN = "v004"
BASELINE = "v003"
BOUNDARY_PERCENTAGES = (70, 75, 80)


def split_specification():
    source = data.source_path("train", "transaction")
    times = pd.read_csv(source, usecols=[data.TIME], dtype={data.TIME: "int64"})[data.TIME].to_numpy()
    if not np.all(times[1:] >= times[:-1]):
        raise ValueError("Training source is not chronological")

    baseline = data.read_json(config.BUNDLE_ROOT / BASELINE / "manifest.json")
    expected = baseline["source_fingerprints"]
    for kind in ("transaction", "identity"):
        path = data.source_path("train", kind)
        if data.fingerprint(path) != expected[path.name]:
            raise ValueError(f"Input {path.name} differs from the baseline source")

    boundaries = tuple(int(times[len(times) * p // 100 - 1]) for p in BOUNDARY_PERCENTAGES)
    cut_counts = [0, *np.searchsorted(times, boundaries, side="right").tolist(), len(times)]
    counts = dict(zip(("fit", "calibration", "selection", "holdout"), map(int, np.diff(cut_counts))))
    original = tuple(baseline["training"]["windows"])
    if not original[0] <= boundaries[0] <= boundaries[2] < original[-1]:
        raise ValueError("Candidate and baseline partitions are inconsistent")

    return {
        "candidate": RUN,
        "baseline": BASELINE,
        "split": "chronological",
        "boundary_percentages": list(BOUNDARY_PERCENTAGES),
        "cutoffs_inclusive": list(boundaries),
        "source_rows": len(times),
        "source_window_counts": counts,
        "estimator_settings": "Fixed v003 hyperparameters and boosting rounds, originally selected within the first 60%.",
        "training": "Fresh preprocessing and model fitting, plus fresh calibration, ensemble weights and cutoffs within the first 80%.",
        "shared_holdout_first_time": original[-1] + 1,
    }, baseline


def set_windows(specification):
    cuts = tuple(specification["cutoffs_inclusive"])
    config.SPLIT_BOUNDARIES = data.SPLIT_BOUNDARIES = learning.SPLIT_BOUNDARIES = cuts


def train():
    spec, baseline = split_specification()
    print("Experiment partitions:", spec["source_window_counts"], flush=True)
    print("Inclusive time boundaries:", spec["cutoffs_inclusive"], flush=True)
    set_windows(spec)
    training = baseline["training"]
    fixed_settings = (training["parameters"], {}, training["xgboost_rounds"])
    with patch.object(learning, "_cv_fit", return_value=fixed_settings):
        manifest = learning.train(RUN, root=MODELS, enhanced=True)
    if manifest["training"]["counts"] != list(spec["source_window_counts"].values())[:3]:
        raise ValueError("Fitted row counts do not match the experiment specification")
    spec["model_manifest_sha256"] = data.fingerprint(MODELS / RUN / "manifest.json")
    data.write_json(ROOT / "split.json", spec)
    print("Fresh models and calibrators saved to", MODELS / RUN, flush=True)


def score(bundle, frame):
    from fraud_system.evaluation import metrics

    target = frame[data.TARGET].to_numpy()
    components, probability, _, percentile = bundle.predict_frame(frame)
    model_metrics = {
        name: metrics(target, values, bundle.scoring["component_thresholds"][name])
        for name, values in components.items()
    }
    model_metrics["ensemble"] = metrics(target, probability, bundle.scoring["fraud_threshold"])
    model_metrics["isolation_forest"] = metrics(
        target, percentile, bundle.scoring["anomaly_threshold"], probability=False
    )
    prevalence = float(target.mean())
    model_metrics["prevalence_baseline"] = metrics(target, np.full(len(target), prevalence), 0.5)
    return model_metrics, probability


def evaluate_shared():
    from fraud_system import evaluation

    spec = data.read_json(ROOT / "split.json")
    candidate = learning.Bundle(RUN, root=MODELS)
    if spec["model_manifest_sha256"] != data.fingerprint(candidate.path / "manifest.json"):
        raise ValueError("Candidate bundle differs from the frozen experiment specification")
    frame, _ = evaluation.holdout(candidate)
    if len(frame) != spec["source_window_counts"]["holdout"]:
        raise ValueError("Holdout row count differs from the experiment specification")
    y = frame[data.TARGET].to_numpy()
    full, all_scores = score(candidate, frame)
    mask = frame[data.TIME].to_numpy() >= spec["shared_holdout_first_time"]
    common = frame.loc[mask]
    common_y = y[mask]
    baseline = learning.Bundle(BASELINE)
    current, _ = score(candidate, common)
    reference, reference_scores = score(baseline, common)

    archived = data.read_json(config.EVALUATION_ROOT / BASELINE / "report.json")
    if len(common) != archived["rows"] or int(common_y.sum()) != archived["fraud"]:
        raise ValueError("Shared cohort differs from the archived v003 holdout")
    for metric in ("average_precision", "roc_auc", "tp", "fp", "tn", "fn"):
        if not np.isclose(reference["ensemble"][metric], archived["models"]["ensemble"][metric], rtol=0, atol=1e-9):
            raise ValueError(f"Shared baseline did not reproduce archived {metric}")

    comparison = evaluation.compare_operating_points(
        common_y, reference_scores, all_scores[mask],
        baseline.scoring["fraud_threshold"], candidate.scoring["fraud_threshold"],
    )
    result = {
        "protocol": spec,
        "candidate_settings": {
            key: candidate.scoring[key] for key in
            ("fraud_threshold", "anomaly_threshold", "weights", "calibration_methods", "component_thresholds",
             "selection_operating_point")
        },
        "full_20_percent_holdout": {
            "rows": len(frame), "fraud": int(y.sum()), "prevalence": float(y.mean()), "models": full,
            "relative_time_range": [int(frame[data.TIME].min()), int(frame[data.TIME].max())],
        },
        "shared_15_percent_holdout": {
            "rows": len(common), "fraud": int(common_y.sum()), "prevalence": float(common_y.mean()),
            "candidate_models": current, "reference_models": reference,
            "relative_time_range": [int(common[data.TIME].min()), int(common[data.TIME].max())],
            "operating_points": comparison,
        },
    }
    data.write_json(ROOT / "comparison.json", result)
    display = {
        "candidate_20_percent": full["ensemble"],
        "candidate_shared": current["ensemble"],
        "reference_shared": reference["ensemble"],
    }
    print(json.dumps({k: {m: v for m, v in vals.items() if m not in ("precision_recall", "roc", "calibration")}
        for k, vals in display.items()}, indent=2), flush=True)
    print("Model comparison saved to", ROOT / "comparison.json", flush=True)


def evaluate_workflow():
    from fraud_system import evaluation

    with patch.object(evaluation, "Bundle", functools.partial(learning.Bundle, root=MODELS)):
        summary = evaluation.evaluate(RUN, root=ROOT / "evaluations")
    print("Full workflow and explanation evaluation saved to", ROOT / "evaluations" / RUN, flush=True)
    print("Rows evaluated:", summary["rows"], flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("train", "compare", "workflow"))
    args = parser.parse_args()
    {"train": train, "compare": evaluate_shared, "workflow": evaluate_workflow}[args.stage]()
