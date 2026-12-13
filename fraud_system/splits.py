"""Reproducible stratified partitions for the labelled transaction archive."""

import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split

from .data import AMOUNT, KEY, TARGET, TIME, content_hash, eligible, iter_joined, source_path

PARTITIONS = ("fit", "calibration", "selection", "holdout")


def stratified_membership(seed):
    source = pd.read_csv(
        source_path("train", "transaction"),
        usecols=[KEY, TIME, AMOUNT, "ProductCD", TARGET],
    )
    source = source.loc[eligible(source)].reset_index(drop=True)
    if source[KEY].duplicated().any() or set(source[TARGET]) != {0, 1}:
        raise ValueError("The labelled archive needs unique transaction IDs and binary fraud labels")
    target = source[TARGET].to_numpy()

    def split(indices, count):
        return train_test_split(indices, test_size=count, stratify=target[indices], random_state=seed)

    development, holdout = split(np.arange(len(source)), len(source) // 5)
    twentieth = len(source) // 20
    fit, validation = split(development, 2 * twentieth)
    calibration, selection = split(validation, twentieth)
    membership = np.full(len(source), -1, dtype=np.int8)
    summary = {}
    for group, (name, indices) in enumerate(zip(PARTITIONS, (fit, calibration, selection, holdout))):
        if (membership[indices] != -1).any():
            raise ValueError("Stratified partitions overlap")
        membership[indices] = group
        part = source.iloc[np.sort(indices)]
        positives = int(part[TARGET].sum())
        summary[name] = {
            "rows": len(part), "fraud": positives, "non_fraud": len(part) - positives,
            "fraud_rate": positives / len(part),
            "time_range": [int(part[TIME].min()), int(part[TIME].max())],
            "transaction_id_hash": content_hash(part[KEY].tolist()),
        }
    if (membership < 0).any():
        raise ValueError("A labelled transaction was omitted from the split")
    protocol = {
        "method": "stratified_80_20", "seed": seed, "source_rows": len(source),
        "source_fraud": int(target.sum()), "partitions": summary,
    }
    return pd.Series(membership, index=source[KEY]), protocol


def stratified_development(membership):
    parts = [[], [], []]
    for chunk in iter_joined("train", labels=True):
        assignment = chunk[KEY].map(membership)
        for group, frames in enumerate(parts):
            frames.append(chunk.loc[assignment == group])
    frames = [pd.concat(chunks, ignore_index=True) for chunks in parts]
    if sum(map(len, frames)) != int((membership < 3).sum()):
        raise ValueError("Stratified development rows did not match the recorded membership")
    return frames
