"""Fit and test an exact 80/20 sample balanced within chronological windows."""

from unittest.mock import patch

import numpy as np
import pandas as pd

from experiment import MODELS, ROOT, RUN, score, set_windows, split_specification
from fraud_system import data, evaluation, learning

OUTPUT = ROOT / "class-balanced"
VERSION = "v005"
PARTS = ("fit", "calibration", "selection", "holdout")
UNITS = (14, 1, 1, 4)


def sample_window(frame, per_class, rng):
    target = frame[data.TARGET].to_numpy()
    picked = np.concatenate([
        rng.choice(np.flatnonzero(target == label), per_class, replace=False)
        for label in (0, 1)
    ])
    return frame.iloc[np.sort(picked)].reset_index(drop=True)


def compare(frame, reference, candidate):
    reference_metrics, reference_scores = score(reference, frame)
    candidate_metrics, candidate_scores = score(candidate, frame)
    target = frame[data.TARGET].to_numpy()
    return {
        "rows": len(frame),
        "fraud": int(target.sum()),
        "reference_models": reference_metrics,
        "balanced_models": candidate_metrics,
        "operating_points": evaluation.compare_operating_points(
            target, reference_scores, candidate_scores,
            reference.scoring["fraud_threshold"], candidate.scoring["fraud_threshold"],
        ),
    }


def main():
    specification, _ = split_specification()
    set_windows(specification)
    reference = learning.Bundle(RUN, root=MODELS)
    training = reference.manifest["training"]
    if tuple(training["windows"]) != tuple(specification["cutoffs_inclusive"]):
        raise ValueError("Reference model used different chronological windows")

    windows = data.windows()
    originals = [frame[data.TARGET].value_counts().to_dict() for frame in windows]
    if [len(frame) for frame in windows] != list(specification["source_window_counts"].values()):
        raise ValueError("Window sizes differ from the reference")

    # One unit per class for each 5% of the final sample, limited by the
    # smaller class in whichever chronological window binds first.
    per_unit = min(min(counts[0], counts[1]) // units for counts, units in zip(originals, UNITS))
    if per_unit < 1:
        raise ValueError("Insufficient labelled data for the balanced split")
    per_class = [per_unit * units for units in UNITS]
    rng = np.random.default_rng(learning.SEED)
    samples = [sample_window(frame, count, rng) for frame, count in zip(windows, per_class)]
    keys = pd.concat([sample[data.KEY] for sample in samples], ignore_index=True)
    if keys.duplicated().any():
        raise ValueError("A transaction was selected more than once")
    partitions = {}
    for part, source_counts, sample, count in zip(PARTS, originals, samples, per_class):
        if sample[data.TARGET].value_counts().to_dict() != {0: count, 1: count}:
            raise ValueError(f"{part} window is not balanced")
        partitions[part] = {
            "rows": len(sample),
            "fraud": count,
            "non_fraud": count,
            "original_fraud": source_counts[1],
            "original_non_fraud": source_counts[0],
            "sample_id_hash": data.content_hash(sample[data.KEY].tolist()),
        }
    print("Balanced partitions:", {k: v["rows"] for k, v in partitions.items()}, flush=True)
    original_holdout = windows[-1]
    del windows

    fixed = (training["parameters"], {}, training["xgboost_rounds"])
    model_root = OUTPUT / "models"
    with patch.object(learning, "windows", return_value=samples[:3]), patch.object(
        learning, "_cv_fit", return_value=fixed
    ):
        manifest = learning.train(VERSION, enhanced=True, root=model_root)
    if manifest["training"]["counts"] != [len(sample) for sample in samples[:3]]:
        raise ValueError("Unexpected fitted sample sizes")
    print("Fresh balanced model bundle saved. Scoring the two models.", flush=True)
    candidate = learning.Bundle(VERSION, root=model_root)
    result = {
        "sampling": {
            "method": "Seeded within-window undersampling without replacement for each class",
            "seed": learning.SEED,
            "cutoffs_inclusive": specification["cutoffs_inclusive"],
            "partitions": partitions,
            "candidate": VERSION,
            "reference": RUN,
            "estimator_settings": "Same estimator hyperparameters and boosting rounds as the previous 80/20 run",
            "selection_operating_point": candidate.scoring["selection_operating_point"],
        },
        "balanced_holdout": compare(samples[-1], reference, candidate),
        "original_prevalence_diagnostic": compare(original_holdout, reference, candidate),
    }
    archived = data.read_json(ROOT / "comparison.json")["full_20_percent_holdout"]["models"]
    remade = result["original_prevalence_diagnostic"]["reference_models"]
    for name, metrics in archived.items():
        for key in ("accuracy", "average_precision", "roc_auc", "tp", "fp", "tn", "fn"):
            if not np.isclose(remade[name][key], metrics[key], rtol=0, atol=1e-9):
                raise ValueError(f"Reference model did not reproduce {name} {key}")
    data.write_json(OUTPUT / "comparison.json", result)
    print("Saved:", OUTPUT / "comparison.json", flush=True)


if __name__ == "__main__":
    main()
