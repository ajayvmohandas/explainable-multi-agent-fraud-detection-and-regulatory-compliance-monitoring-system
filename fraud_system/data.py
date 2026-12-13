import hashlib
import json
import re
from pathlib import Path

import numpy as np
import pandas as pd

from .config import DATA, FEATURE_VERSION, SPLIT_BOUNDARIES

KEY = "TransactionID"
TARGET = "isFraud"
TIME = "TransactionDT"
AMOUNT = "TransactionAmt"
TRANSACTION_NUMERIC = (AMOUNT, "C1", "C2", "C3", "C5", "C6", "C7", "C9", "C11",
                       "C13", "C14", "D1", "D2", "D4", "D10", "D15",
                       "V12", "V56", "V70", "V83", "V91", "V94", "V187", "V201", "V258", "V283", "V307", "V317")
TRANSACTION_CATEGORY = ("ProductCD", "card4", "card6", "P_emaildomain", "R_emaildomain", "M4", "M6")
IDENTITY_NUMERIC = ("id_01", "id_02", "id_05", "id_06", "id_13", "id_19", "id_20")
IDENTITY_CATEGORY = ("DeviceType", "id_12", "id_15", "id_16", "id_28", "id_29")
NUMERIC = TRANSACTION_NUMERIC + IDENTITY_NUMERIC
CATEGORY = TRANSACTION_CATEGORY + IDENTITY_CATEGORY
MODEL_NUMERIC = NUMERIC + ("amount_log", "identity_present", "identity_completeness")
RESTRICTED = (AMOUNT, "amount_log", "identity_present", "identity_completeness", "ProductCD", "card4", "card6", "DeviceType")
INPUT_NUMERIC = NUMERIC + ("card1", "addr1")
INPUT_CATEGORY = CATEGORY
PRODUCTS = {"C", "H", "R", "S", "W"}
CHUNK = 25000


def fingerprint(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def json_data(value) -> str:
    return json.dumps(value, sort_keys=True, allow_nan=False, default=str)


def content_hash(value) -> str:
    return hashlib.sha256(json_data(value).encode()).hexdigest()


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json_data(value) + "\n", encoding="utf-8")


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def normalise_column(name: str) -> str:
    return name.replace("-", "_", 1) if re.fullmatch(r"id-\d\d", name) else name


def source_path(split, kind, root=DATA):
    if split not in {"train", "test"} or kind not in {"identity", "transaction"}:
        raise ValueError("Unknown dataset source")
    return root / f"{split}_{kind}.csv"


def _layout(path, wanted):
    raw = list(pd.read_csv(path, nrows=0).columns)
    selected = [name for name in raw if normalise_column(name) in wanted]
    if {normalise_column(name) for name in selected} != set(wanted):
        raise ValueError(f"{path.name}: required columns missing")
    return selected


def _read_identity(split, root):
    path = source_path(split, "identity", root)
    columns = _layout(path, (KEY, *IDENTITY_NUMERIC, *IDENTITY_CATEGORY))
    dtypes = {name: "string" if normalise_column(name) in IDENTITY_CATEGORY else
              "int64" if name == KEY else "float32" for name in columns}
    identity = pd.read_csv(path, usecols=columns, dtype=dtypes).rename(columns=normalise_column)
    if identity[KEY].duplicated().any():
        raise ValueError(f"{path.name}: duplicate transaction keys")
    return identity.assign(identity_present=True)


def iter_joined(split, *, root=DATA, lower=None, upper=None, labels=False):
    """Stream ordered transactions, retaining unmatched identity rows."""
    if labels and split != "train":
        raise ValueError("Competition test has no ground truth")
    path = source_path(split, "transaction", root)
    identity = _read_identity(split, root)
    columns = _layout(path, (KEY, TIME, *TRANSACTION_NUMERIC, *TRANSACTION_CATEGORY,
                             "card1", "addr1", *((TARGET,) if labels else ())))
    dtypes = {name: "string" if name in TRANSACTION_CATEGORY else
              "int64" if name in (KEY, TIME) else "int8" if name == TARGET else
              "float64" if name == AMOUNT else "float32" for name in columns}
    previous_time = None
    seen = set()
    with pd.read_csv(path, usecols=columns, dtype=dtypes, chunksize=CHUNK) as reader:
        for chunk in reader:
            if not chunk[TIME].is_monotonic_increasing or (
                previous_time is not None and chunk[TIME].iat[0] < previous_time
            ):
                raise ValueError("Transaction time must be sorted")
            previous_time = int(chunk[TIME].iat[-1])
            identifiers = set(chunk[KEY])
            if len(identifiers) != len(chunk) or not seen.isdisjoint(identifiers):
                raise ValueError("Transaction keys must be unique")
            seen.update(identifiers)
            if lower is not None:
                chunk = chunk[chunk[TIME] >= lower]
            if upper is not None:
                chunk = chunk[chunk[TIME] <= upper]
            if not chunk.empty:
                joined = chunk.merge(identity, on=KEY, how="left", validate="one_to_one", sort=False)
                joined["identity_present"] = joined["identity_present"].eq(True)
                yield joined
            if upper is not None and previous_time > upper:
                return


def eligible(frame):
    return (frame[TIME].ge(0) & np.isfinite(frame[AMOUNT]) & frame[AMOUNT].gt(0)
            & frame["ProductCD"].isin(PRODUCTS))


def windows(split="train", limit=None, include_holdout=True):
    cuts = SPLIT_BOUNDARIES
    bounds = [(None, cuts[0]), (cuts[0]+1, cuts[1]), (cuts[1]+1, cuts[2]), (cuts[2]+1, None)]
    if not include_holdout:
        bounds = bounds[:3]
    pieces = [[] for _ in bounds]
    counts = [0 for _ in bounds]
    upper = None if include_holdout else cuts[2]
    for frame in iter_joined(split, upper=upper, labels=True):
        for position, (start, stop) in enumerate(bounds):
            if limit and counts[position] == limit:
                continue
            selection = frame
            if start is not None:
                selection = selection[selection[TIME] >= start]
            if stop is not None:
                selection = selection[selection[TIME] <= stop]
            selection = selection[eligible(selection)]
            if limit:
                selection = selection.iloc[:limit-counts[position]]
            if len(selection):
                pieces[position].append(selection)
                counts[position] += len(selection)
        if limit and all(count == limit for count in counts):
            break
    return [pd.concat(part, ignore_index=True) if part else pd.DataFrame() for part in pieces]


def features(frame, restricted=False):
    result = pd.DataFrame(index=frame.index)
    for column in NUMERIC:
        result[column] = pd.to_numeric(frame.get(column, pd.Series(np.nan, index=frame.index)),
                                      errors="coerce").replace([np.inf, -np.inf], np.nan).astype("float32")
    for column in CATEGORY:
        result[column] = frame.get(column, pd.Series(pd.NA, index=frame.index)).astype("string")
    result["amount_log"] = np.log1p(result[AMOUNT].clip(lower=0))
    result["identity_present"] = frame.get("identity_present", pd.Series(False, index=frame.index)).fillna(False).astype("float32")
    result["identity_completeness"] = result[list(IDENTITY_NUMERIC + IDENTITY_CATEGORY)].notna().mean(axis=1).astype("float32")
    return result[list(RESTRICTED)] if restricted else result


def record(source):
    result = {}
    for key, value in source.items():
        if key == TARGET or pd.isna(value):
            continue
        if isinstance(value, np.generic):
            value = value.item()
        if isinstance(value, float) and not np.isfinite(value):
            continue
        result[key] = value
    return result


def feature_schema():
    return {"version": FEATURE_VERSION, "numeric": list(INPUT_NUMERIC), "categorical": list(INPUT_CATEGORY),
            "products": sorted(PRODUCTS), "model_numeric": list(MODEL_NUMERIC),
            "model_categorical": list(CATEGORY), "identity_features": list(IDENTITY_NUMERIC + IDENTITY_CATEGORY)}


def validate_data(root=DATA):
    results = {}
    ids = {}
    labels = None
    for path in sorted(root.glob("*.csv")):
        if path.name not in {f"{a}_{b}.csv" for a in ("train", "test") for b in ("identity", "transaction")} | {"sample_submission.csv"}:
            continue
        missing = pd.Series(dtype="int64")
        id_parts = []
        row_count = 0
        fraud = 0
        invalid_core = 0
        first_time = last_time = None
        window_rows = [0] * 4
        window_fraud = [0] * 4
        for chunk in pd.read_csv(path, chunksize=12000, low_memory=False):
            count = chunk.isna().sum()
            missing = (missing.add(count, fill_value=0).astype("int64") if len(missing) else count)
            row_count += len(chunk)
            id_parts.append(chunk[KEY].to_numpy())
            if TARGET in chunk and path.stem == "train_transaction":
                if not chunk[TARGET].isin([0, 1]).all():
                    raise ValueError("Unexpected fraud label")
                fraud += int(chunk[TARGET].sum())
                partition = np.searchsorted(SPLIT_BOUNDARIES, chunk[TIME], side="left")
                for index in range(4):
                    mask = partition == index
                    window_rows[index] += int(mask.sum())
                    window_fraud[index] += int(chunk.loc[mask, TARGET].sum())
            if path.stem == "sample_submission" and not chunk[TARGET].eq(0.5).all():
                raise ValueError("Unexpected sample-submission value")
            if TIME in chunk:
                invalid_core += int((~eligible(chunk)).sum())
                if not chunk[TIME].is_monotonic_increasing or (last_time is not None and chunk[TIME].iat[0] < last_time):
                    raise ValueError(f"{path.name}: nonchronological records")
                first_time = int(chunk[TIME].iat[0]) if first_time is None else first_time
                last_time = int(chunk[TIME].iat[-1])
        ids[path.stem] = pd.Index(np.concatenate(id_parts))
        if ids[path.stem].hasnans or not ids[path.stem].is_unique:
            raise ValueError(f"{path.name}: duplicate or null keys")
        results[path.name] = {"rows": row_count, "columns": len(missing), "sha256": fingerprint(path),
                              "size_bytes": path.stat().st_size, "missing_cells": int(missing.sum()),
                              "missing_by_field": missing.to_dict(), "invalid_core": invalid_core,
                              "time_range": [first_time, last_time] if first_time is not None else None}
        if path.stem == "train_transaction":
            labels = {"fraud": fraud, "non_fraud": row_count-fraud, "window_rows": window_rows, "window_fraud": window_fraud}
    joins = {}
    for split in ("train", "test"):
        transaction, identity = ids[f"{split}_transaction"], ids[f"{split}_identity"]
        matched = int(transaction.isin(identity).sum())
        joins[split] = {"matched": matched, "unmatched_transactions": len(transaction)-matched,
                        "orphan_identity": int((~identity.isin(transaction)).sum())}
        if joins[split]["orphan_identity"]:
            raise ValueError("Orphan identity records")
    if not ids["sample_submission"].equals(ids["test_transaction"]) or len(ids["train_transaction"].intersection(ids["test_transaction"])):
        raise ValueError("Unexpected transaction/submission keys")
    return {"files": results, "labels": labels, "joins": joins, "feature_schema": feature_schema(),
            "boundaries": SPLIT_BOUNDARIES, "dataset": "https://www.kaggle.com/c/ieee-fraud-detection/data"}
