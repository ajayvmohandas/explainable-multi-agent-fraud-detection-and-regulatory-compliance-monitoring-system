"""Train and evaluate on an 80/20 split stratified by fraud label."""

from unittest.mock import patch

import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split

from experiment import ROOT, score, split_specification
from fraud_system import data, learning

OUTPUT = ROOT.parent / "stratified-80-20"
VERSION = "v006"
PARTITIONS = ("fit", "calibration", "selection", "holdout")


def stratified_windows():
    labels = pd.read_csv(
        data.source_path("train", "transaction"),
        usecols=[data.TARGET],
        dtype={data.TARGET: "int8"},
    )[data.TARGET].to_numpy()

    def split(indices, size):
        return train_test_split(indices, test_size=size, stratify=labels[indices],
                                random_state=learning.SEED)

    fifth = len(labels) // 5
    twentieth = len(labels) // 20
    development, holdout = split(np.arange(len(labels)), fifth)
    fit, validation = split(development, 2 * twentieth)
    calibration, selection = split(validation, twentieth)
    indices = (fit, calibration, selection, holdout)
    assignment = np.full(len(labels), -1, dtype=np.int8)
    for position, rows in enumerate(indices):
        if np.any(assignment[rows] != -1):
            raise ValueError("A transaction appears in more than one partition")
        assignment[rows] = position
    if np.any(assignment < 0):
        raise ValueError("A transaction was omitted")

    pieces = [[] for _ in indices]
    offset = 0
    for frame in data.iter_joined("train", labels=True):
        stop = offset + len(frame)
        if not data.eligible(frame).all() or not np.array_equal(frame[data.TARGET], labels[offset:stop]):
            raise ValueError("The joined source is ineligible or differs from the stratification source")
        partition = assignment[offset:stop]
        for position, chunks in enumerate(pieces):
            chunks.append(frame.loc[partition == position])
        offset = stop
    if offset != len(labels):
        raise ValueError("The joined source row count differs from the stratification source")
    return [pd.concat(chunks, ignore_index=True) for chunks in pieces]


def partition_summary(frame):
    positives = int(frame[data.TARGET].sum())
    return {
        "rows": len(frame), "fraud": positives, "non_fraud": len(frame) - positives,
        "fraud_rate": positives / len(frame),
        "time_range": [int(frame[data.TIME].min()), int(frame[data.TIME].max())],
        "transaction_id_hash": data.content_hash(frame[data.KEY].tolist()),
    }


def main():
    source, _ = split_specification()
    parts = stratified_windows()
    partition_info = dict(zip(PARTITIONS, map(partition_summary, parts)))
    prevalence = sum(part["fraud"] for part in partition_info.values()) / source["source_rows"]
    if sum(len(part) for part in parts) != source["source_rows"] or any(
        abs(part["fraud_rate"] - prevalence) > 1 / part["rows"] for part in partition_info.values()
    ):
        raise ValueError("Stratified partitions did not preserve the source class proportions")
    print("Partition rows and frauds:", {
        name: (part["rows"], part["fraud"]) for name, part in partition_info.items()
    }, flush=True)

    model_root = OUTPUT / "models"
    bundle_path = model_root / VERSION
    if not bundle_path.exists():
        with patch.object(learning, "windows", return_value=parts[:3]), patch.object(
            learning, "SPLIT_BOUNDARIES", None
        ):
            learning.train(VERSION, root=model_root, enhanced=True)
    bundle = learning.Bundle(VERSION, root=model_root)
    if bundle.manifest["training"]["windows"] is not None or (
        bundle.manifest["training"]["counts"] != [len(part) for part in parts[:3]]
    ):
        raise ValueError("Unexpected model development partitions")
    print("Scoring the independent stratified 20% holdout.", flush=True)
    models, _ = score(bundle, parts[-1])
    data.write_json(OUTPUT / "results.json", {
        "protocol": {
            "split": "Random by transaction, stratified by isFraud",
            "seed": learning.SEED,
            "bundle": VERSION,
            "manifest_sha256": data.fingerprint(bundle.path / "manifest.json"),
            "source_rows": source["source_rows"],
            "source_fraud_rate": prevalence,
            "partitions": partition_info,
            "tuning": "Temporal cross-validation within the fitting partition only",
        },
        "selection_operating_point": bundle.scoring["selection_operating_point"],
        "ensemble_weights": bundle.scoring["weights"],
        "models": models,
    })
    print("Saved:", OUTPUT / "results.json", flush=True)


if __name__ == "__main__":
    main()
