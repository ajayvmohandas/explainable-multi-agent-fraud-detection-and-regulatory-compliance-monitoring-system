"""Test a joint precision/recall target on the chronological IEEE-CIS benchmark."""

import gc
import json
from contextlib import nullcontext
from dataclasses import dataclass
from itertools import chain, combinations_with_replacement, product
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter
from uuid import uuid4

import joblib
import numpy as np
import pandas as pd
from scipy.special import logit
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, precision_recall_curve
from xgboost import Booster, DataIter, QuantileDMatrix, XGBClassifier, train as train_booster

from .config import ARTIFACTS, DATA, EVALUATION_ROOT, SEED, SPLIT_BOUNDARIES, THREADS
from .data import (AMOUNT, CATEGORY, CHUNK, IDENTITY_CATEGORY, IDENTITY_NUMERIC, KEY, TARGET, TIME, TRANSACTION_NUMERIC,
                   eligible, fingerprint, read_json, write_json)
from .learning import Bundle


TARGET_RATE = .80
TUNED_BUNDLE = ARTIFACTS / "research" / "precision-recall-tuned.joblib"
TUNED_REPORT = EVALUATION_ROOT / "precision-recall-tuned-study.json"
EXTRA_IDENTITY = ("id_17", "id_18", "id_24", "id_26", "id_32")
EXTRA_IDENTITY_CATEGORIES = ("DeviceInfo", "id_30", "id_31", "id_33", "id_34", "id_36", "id_38")
CARD = ("card1", "card2", "card3", "card5")
NUMERIC = (AMOUNT, *CARD, "addr1", "addr2", "dist1", "dist2",
           *(f"C{i}" for i in range(1, 15)), *(f"D{i}" for i in range(1, 16)), *IDENTITY_NUMERIC, *EXTRA_IDENTITY)
CATEGORICAL = (*CATEGORY, "M1", "M2", "M3", "M5", "M7", "M8", "M9", *EXTRA_IDENTITY_CATEGORIES)
CANDIDATES = (
    {"max_depth": 6, "n_estimators": 400, "learning_rate": .075, "min_child_weight": 8, "reg_lambda": 5},
    {"max_depth": 9, "n_estimators": 500, "learning_rate": .055, "min_child_weight": 8, "reg_lambda": 7},
)
LARGER_FIT_CANDIDATE = (
    {"max_depth": 8, "n_estimators": 380, "learning_rate": .07, "min_child_weight": 8, "reg_lambda": 6},
)
TUNED_CANDIDATES = (
    {"max_depth": 8, "n_estimators": 440, "learning_rate": .065, "min_child_weight": 8, "reg_lambda": 6},
    {"max_depth": 6, "n_estimators": 580, "learning_rate": .055, "min_child_weight": 5, "reg_lambda": 4},
    {"max_depth": 10, "n_estimators": 420, "learning_rate": .05, "min_child_weight": 12, "reg_lambda": 9},
    {"max_depth": 5, "n_estimators": 720, "learning_rate": .055, "min_child_weight": 3, "reg_lambda": 3,
     "scale_pos_weight": 1.75},
    {"max_depth": 7, "n_estimators": 580, "learning_rate": .05, "min_child_weight": 4, "reg_lambda": 5,
     "colsample_bytree": .72},
    {"max_depth": 9, "n_estimators": 440, "learning_rate": .06, "min_child_weight": 6, "reg_lambda": 7,
     "subsample": .82, "colsample_bylevel": .85},
)


def threshold_summary(target, scores, *, target_rate=TARGET_RATE):
    precision, recall, thresholds = precision_recall_curve(target, scores)
    precision, recall = precision[:-1], recall[:-1]

    def point(index):
        return {"threshold": float(thresholds[index]), "precision": float(precision[index]), "recall": float(recall[index])}

    def best_where(mask, metric):
        indices = np.flatnonzero(mask)
        return point(indices[np.argmax(metric[indices])]) if len(indices) else None

    joint = np.minimum(precision, recall)
    return {
        "average_precision": float(average_precision_score(target, scores)),
        "balanced": point(int(np.argmax(joint))),
        "at_precision_target": best_where(precision > target_rate, recall),
        "at_recall_target": best_where(recall > target_rate, precision),
        "meets_both": bool(np.any((precision > target_rate) & (recall > target_rate))),
    }


def measured_point(target, scores, threshold, *, target_rate=TARGET_RATE):
    flagged = scores >= threshold
    fraud = int(target[flagged].sum())
    alerts = int(flagged.sum())
    positives = int(target.sum())
    precision = fraud / alerts if alerts else 0.
    recall = fraud / positives
    false_positives = alerts - fraud
    false_negatives = positives - fraud
    true_negatives = len(target) - positives - false_positives
    return {"threshold": threshold, "alerts": alerts, "true_positives": fraud, "false_positives": false_positives,
            "true_negatives": true_negatives, "false_negatives": false_negatives,
            "accuracy": (fraud + true_negatives) / len(target), "precision": precision, "recall": recall,
            "meets_both": precision > target_rate and recall > target_rate}


def select_v_columns():
    groups = [tuple(f"V{j}" for j in range(i, min(i + 8, 340))) for i in range(1, 340, 8)]
    v_columns = [column for group in groups for column in group]
    sample = pd.read_csv(DATA / "train_transaction.csv", usecols=[TARGET, *v_columns],
                         dtype={column: "float32" for column in v_columns}, nrows=45_000)
    target = sample.pop(TARGET).to_numpy()

    def signal(column):
        values = sample[column].to_numpy()
        present = np.isfinite(values)
        if not present.any():
            return 0.
        return max(average_precision_score(target, present),
                   average_precision_score(target, np.where(present, values, -np.inf).clip(-1e20, 1e20)),
                   average_precision_score(target, np.where(present, -values, -np.inf).clip(-1e20, 1e20)))

    return tuple(column for group in groups for column in sorted(group, key=signal, reverse=True)[:2])


def expanded_rows(v_columns, boundaries, *, holdout=False):
    identity_columns = (KEY, *IDENTITY_NUMERIC, *IDENTITY_CATEGORY, *EXTRA_IDENTITY, *EXTRA_IDENTITY_CATEGORIES)
    numeric = tuple(dict.fromkeys((*NUMERIC, *v_columns, *TRANSACTION_NUMERIC)))
    identity = pd.read_csv(DATA / "train_identity.csv", usecols=identity_columns,
                           dtype={name: "float32" for name in numeric if name in identity_columns}).set_index(KEY)
    identity["identity_present"] = True
    numeric_transactions = [name for name in numeric if name not in identity_columns]
    categorical_transactions = [name for name in CATEGORICAL if name not in identity_columns]
    wanted = [KEY, TARGET, TIME, *numeric_transactions, *categorical_transactions]
    dtypes = {name: "float32" for name in numeric_transactions if name != AMOUNT} | {TARGET: "int8"}
    split_parts = [[] for _ in range(1 if holdout else 3)]
    boundary = boundaries[-1]
    with pd.read_csv(DATA / "train_transaction.csv", usecols=wanted, dtype=dtypes, chunksize=CHUNK) as reader:
        for chunk in reader:
            times = chunk[TIME].to_numpy()
            if not holdout and times[0] > boundary:
                break
            if holdout and times[-1] <= boundary:
                continue
            chunks = [chunk[times > boundary]] if holdout else (
                chunk[np.searchsorted(boundaries, times, side="left") == index] for index in range(3))
            for index, portion in enumerate(chunks):
                if not portion.empty:
                    joined = portion.loc[eligible(portion)].join(identity, on=KEY, validate="many_to_one")
                    joined["identity_present"] = joined["identity_present"].eq(True)
                    split_parts[index].append(joined)
    return [pd.concat(parts, ignore_index=True) for parts in split_parts]


def entity_keys(frame):
    day = frame[TIME] / 86400
    for name, columns, anchor in (
        ("card", CARD, None),
        ("card_location", (*CARD, "addr1", "addr2"), None),
        ("account_age", (*CARD, "addr1"), "D1"),
        ("account_activity", (*CARD, "addr1"), "D15"),
    ):
        values = frame[list(columns)]
        valid = frame["card1"].notna()
        if anchor:
            values = values.assign(origin_day=np.rint(day - frame[anchor]))
            valid &= frame[anchor].notna()
        hashed = pd.util.hash_pandas_object(values, index=False)
        yield name, hashed.where(valid, 0).to_numpy(dtype="uint64")


def detailed_entity_keys(frame):
    day = frame[TIME] / 86400
    location = (*CARD, "addr1", "addr2")
    for name, anchor in (("first_contact", "D4"), ("activity_start", "D10")):
        keys = frame[list(location)].assign(origin_day=np.rint(day - frame[anchor]))
        present = frame["card1"].notna() & frame[anchor].notna()
        yield name, pd.util.hash_pandas_object(keys, index=False).where(present, 0).to_numpy(dtype="uint64")

    for name, columns, required in (
        ("card_amount", (*CARD, "addr1", AMOUNT), "card1"),
        ("card_domain", (*CARD, "addr1", "P_emaildomain"), "P_emaildomain"),
        ("activity_pattern", ("ProductCD", "card6", "C1", "C2", "C6", "C11", "C13", "C14"), "C1"),
        ("card_address", ("card1", "addr1"), "card1"),
        ("card_group", ("card2", "card3", "card5", "card6"), "card2"),
        ("address_group", ("addr1", "addr2"), "addr1"),
        ("product_domain", ("ProductCD", "P_emaildomain"), "P_emaildomain"),
        ("product_device", ("ProductCD", "DeviceInfo"), "DeviceInfo"),
    ):
        present = frame[required].notna()
        yield name, pd.util.hash_pandas_object(frame[list(columns)], index=False).where(present, 0).to_numpy(dtype="uint64")


def entity_history(keys, weeks, target, amount):
    grouped = pd.DataFrame({"entity": keys, "week": weeks, "frauds": target, "amount": amount})
    blocks = grouped.groupby(["entity", "week"], sort=True).agg(
        count=("frauds", "size"), frauds=("frauds", "sum"), amount=("amount", "sum"))
    # Fit rows use labels from earlier weeks only.
    earlier = blocks.groupby(level="entity").cumsum() - blocks
    return earlier.reindex(pd.MultiIndex.from_arrays([keys, weeks])), blocks.groupby(level="entity").sum()


class ResearchFeatures:
    def __init__(self, v_columns, *, detailed_history=False):
        self.numeric = list(dict.fromkeys((*NUMERIC, *v_columns)))
        self.categories = {}
        self.entities = {}
        self.detailed_history = detailed_history

    def transform(self, frame, *, fitting=False):
        columns = {name: frame[name].to_numpy() for name in self.numeric}
        day = frame[TIME].to_numpy(dtype="float64") / 86400
        amount = np.log1p(frame[AMOUNT].to_numpy())
        columns.update(amount_log=amount, amount_fraction=np.round(frame[AMOUNT].to_numpy() % 1, 3),
                       relative_hour=(day % 1) * 24, relative_weekday=np.floor(day) % 7,
                       identity_present=frame["identity_present"].to_numpy())
        for name in ("D1", "D2", "D4", "D10", "D11", "D15"):
            columns[name + "_start"] = day - frame[name].to_numpy()
        for name in CATEGORICAL:
            field = frame[name]
            if fitting:
                self.categories[name] = field.value_counts().to_dict()
            frequencies = field.map(self.categories[name])
            columns[name + "_frequency"] = np.log1p(frequencies.fillna(0).to_numpy())
            if fitting:
                self.categories[name + "_code"] = {key: i for i, key in enumerate(self.categories[name])}
            columns[name + "_code"] = field.map(self.categories[name + "_code"]).fillna(-1).to_numpy()
        key_groups = entity_keys(frame)
        if self.detailed_history:
            key_groups = chain(key_groups, detailed_entity_keys(frame))
        for name, keys in key_groups:
            if fitting:
                weeks = np.floor(day / 7).astype("int32")
                stats, self.entities[name] = entity_history(keys, weeks, frame[TARGET], amount)
            else:
                stats = self.entities[name].reindex(keys)
            count = stats["count"].fillna(0).to_numpy()
            columns[name + "_count"] = np.where(keys != 0, np.log1p(count), np.nan)
            columns[name + "_prior_fraud_rate"] = np.where(keys != 0, (stats["frauds"].fillna(0).to_numpy() + .35) / (count + 10), np.nan)
            columns[name + "_amount_distance"] = np.where((count > 0) & (keys != 0),
                amount - stats["amount"].to_numpy() / np.maximum(count, 1), np.nan)
        if fitting:
            self.column_names = tuple(columns)
        return np.ascontiguousarray(np.stack(list(columns.values()), axis=1, dtype="float32"))


def calibrated(raw, calibrator):
    return calibrator.predict_proba(logit(np.clip(raw, 1e-6, 1 - 1e-6)).reshape(-1, 1))[:, 1]


def raw_scores(model, matrix):
    if isinstance(model, XGBClassifier):
        return model.predict_proba(matrix)[:, 1]
    return model.inplace_predict(matrix)


class TrainingBatches(DataIter):
    def __init__(self, features, target):
        super().__init__()
        self.features = features
        self.target = target
        self.position = 0

    def reset(self):
        self.position = 0

    def next(self, input_data):
        if self.position == len(self.target):
            return False
        stop = min(self.position + CHUNK, len(self.target))
        input_data(data=np.array(self.features[self.position:stop]), label=self.target[self.position:stop])
        self.position = stop
        return True


def fit_tuned_booster(matrix, parameters):
    parameters = parameters.copy()
    rounds = parameters.pop("n_estimators")
    return train_booster(
        {"objective": "binary:logistic", "tree_method": "hist", "max_bin": 96, "max_cached_hist_node": 32,
         "nthread": THREADS, "seed": SEED, "subsample": .9, "colsample_bytree": .85, **parameters},
        matrix, num_boost_round=rounds,
    )


def reference_scores(bundle, frame):
    return np.concatenate([
        bundle.ensemble(bundle.supervised(bundle.processor.transform(frame.iloc[start:start + CHUNK])))
        for start in range(0, len(frame), CHUNK)
    ])


@dataclass
class TunedEnsemble:
    """Fitted scorer for complete research records and frozen fitting-period history."""

    processor: ResearchFeatures
    components: tuple[tuple[float, Booster, LogisticRegression], ...]
    reference_weight: float
    reference_manifest_hash: str
    threshold: float

    def predict(self, frame, reference):
        if fingerprint(reference.path / "manifest.json") != self.reference_manifest_hash:
            raise ValueError("The fitted ensemble requires its original reference bundle")
        parts = []
        for start in range(0, len(frame), CHUNK):
            rows = frame.iloc[start:start + CHUNK]
            matrix = self.processor.transform(rows)
            scores = np.zeros(len(rows), dtype=float)
            if self.reference_weight:
                scores += self.reference_weight * reference_scores(reference, rows)
            for weight, model, calibrator in self.components:
                scores += weight * calibrated(raw_scores(model, matrix), calibrator)
            parts.append(scores)
        return np.concatenate(parts)


def save_research_model(model, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    staging = path.with_suffix(f".{uuid4().hex}.tmp")
    try:
        joblib.dump(model, staging, compress=3)
        staging.replace(path)
    finally:
        staging.unlink(missing_ok=True)


def study_reference():
    reference = Bundle("v003")
    for name in ("train_transaction.csv", "train_identity.csv"):
        if fingerprint(DATA / name) != reference.manifest["source_fingerprints"][name]:
            raise ValueError(f"The study requires the same data as v003 ({name})")
    return reference


def verify_tuned_ensemble():
    report = read_json(TUNED_REPORT)
    if fingerprint(TUNED_BUNDLE) != report["bundle_sha256"]:
        raise ValueError("Tuned model checksum does not match its evaluation")
    ensemble = joblib.load(TUNED_BUNDLE)
    reference = study_reference()
    holdout, = expanded_rows(report["v_columns"], report["window_boundaries"], holdout=True)
    target_rate = report["target"]["precision_strictly_greater_than"]
    verified = measured_point(holdout[TARGET].to_numpy(), ensemble.predict(holdout, reference),
                              ensemble.threshold, target_rate=target_rate)
    if verified != report["candidate"]["holdout_frozen_threshold"]:
        raise ValueError("The saved tuned model did not reproduce its frozen holdout metrics")
    return verified


def study_boundaries(larger_fit, *, tuned=False):
    if not (larger_fit or tuned):
        return SPLIT_BOUNDARIES
    fit_end, holdout_start = SPLIT_BOUNDARIES[1:]
    time = pd.read_csv(DATA / "train_transaction.csv", usecols=[TIME])[TIME].to_numpy()
    if tuned:
        fit_end = int(time[int(len(time) * .78) - 1])
    calibration_and_selection = time[(time > fit_end) & (time <= holdout_start)]
    calibration_end = int(calibration_and_selection[len(calibration_and_selection) // 2 - 1])
    return fit_end, calibration_end, holdout_start


def select_tuned_weights(target, predictions, target_rate):
    predictions = np.asarray(predictions)
    count = len(predictions)

    def evaluate(indices):
        weights = np.bincount(indices, minlength=count) / 8
        scores = np.einsum("i,ij->j", weights, predictions)
        return tuple(weights), threshold_summary(target, scores, target_rate=target_rate)

    def rank(candidate):
        _, summary = candidate
        point = summary["balanced"]
        return min(point["precision"], point["recall"]), summary["average_precision"]

    mixes = combinations_with_replacement(range(count), 8)
    return max(map(evaluate, mixes), key=rank)


def precision_study(output=None, *, larger_fit=False, tuned=False):
    if output is None:
        if tuned:
            output = TUNED_REPORT
        else:
            filename = "precision-recall-larger-fit-study.json" if larger_fit else "precision-recall-target-study.json"
            output = EVALUATION_ROOT / filename
    boundaries = study_boundaries(larger_fit, tuned=tuned)
    candidates = TUNED_CANDIDATES if tuned else LARGER_FIT_CANDIDATE if larger_fit else CANDIDATES
    target_rate = .60 if tuned else TARGET_RATE
    reference = study_reference()
    started = perf_counter()
    v_columns = select_v_columns()
    train, calibration, selection = expanded_rows(v_columns, boundaries)
    selection_reference = reference_scores(reference, selection)
    labels = [frame[TARGET].to_numpy(copy=True) for frame in (train, calibration, selection)]
    processor = ResearchFeatures(v_columns, detailed_history=tuned)
    fit_x = processor.transform(train, fitting=True)
    del train
    calibration_x = processor.transform(calibration)
    del calibration
    selection_x = processor.transform(selection)
    del selection
    gc.collect()
    print(f"Prepared development partitions {[len(item) for item in labels]} and {fit_x.shape[1]} features", flush=True)
    models, calibrators, scores = [], [], [selection_reference]
    selection_trials = []
    cache_directory = TemporaryDirectory(prefix="tuning-", dir=ARTIFACTS) if tuned else nullcontext()
    with cache_directory as cache:
        if tuned:
            # Keep the wide source array file-backed while XGBoost builds reusable quantised bins.
            matrix_path = Path(cache) / "fit.npy"
            np.save(matrix_path, fit_x, allow_pickle=False)
            del fit_x
            matrix = np.load(matrix_path, mmap_mode="r", allow_pickle=False)
            batches = TrainingBatches(matrix, labels[0])
            try:
                fit_data = QuantileDMatrix(batches, nthread=THREADS, max_bin=96)
            finally:
                batches.features = None
                del matrix
        else:
            fit_data = fit_x
            del fit_x
        try:
            for parameters in candidates:
                if tuned:
                    model = fit_tuned_booster(fit_data, parameters)
                else:
                    model = XGBClassifier(tree_method="hist", max_bin=128, n_jobs=THREADS, random_state=SEED,
                                          subsample=.9, colsample_bytree=.85, **parameters).fit(fit_data, labels[0])
                calibration_raw = np.clip(raw_scores(model, calibration_x), 1e-6, 1 - 1e-6)
                calibrator = LogisticRegression().fit(logit(calibration_raw).reshape(-1, 1), labels[1])
                selection_scores = calibrated(raw_scores(model, selection_x), calibrator)
                scores.append(selection_scores)
                models.append(model)
                calibrators.append(calibrator)
                trial = threshold_summary(labels[2], selection_scores, target_rate=target_rate)
                selection_trials.append({"parameters": parameters, "metrics": trial})
                print("Development candidate", parameters["max_depth"], trial, flush=True)
        finally:
            del fit_data
    del calibration_x, selection_x
    gc.collect()

    def mix(weights, predictions):
        return np.asarray(weights) @ np.asarray(predictions)

    if tuned:
        chosen, development = select_tuned_weights(labels[2], scores, target_rate)
    else:
        weights = [tuple(w / 8 for w in row) for row in product(range(9), repeat=len(scores)) if sum(row) == 8 and max(row) < 8]
        selections = [(row, threshold_summary(labels[2], mix(row, scores), target_rate=target_rate)) for row in weights]
        chosen, development = max(selections, key=lambda item: (
            min(item[1]["balanced"]["precision"], item[1]["balanced"]["recall"]), item[1]["average_precision"]))
    threshold = development["balanced"]["threshold"]
    print("Frozen ensemble weights and threshold", chosen, threshold, flush=True)
    if tuned:
        components = tuple((weight, model, calibrator) for weight, model, calibrator in
                           zip(chosen[1:], models, calibrators) if weight)
        ensemble = TunedEnsemble(processor, components, chosen[0],
                                 fingerprint(reference.path / "manifest.json"), threshold)
    holdout, = expanded_rows(v_columns, boundaries, holdout=True)
    target = holdout[TARGET].to_numpy()
    reference_holdout = reference_scores(reference, holdout)
    if tuned:
        candidate = ensemble.predict(holdout, reference)
    else:
        predictions = [reference_holdout]
        for model, calibrator in zip(models, calibrators):
            values = [calibrated(raw_scores(model, processor.transform(holdout.iloc[start:start + CHUNK])), calibrator)
                      for start in range(0, len(holdout), CHUNK)]
            predictions.append(np.concatenate(values))
        candidate = mix(chosen, predictions)
    result = {
        "target": {"precision_strictly_greater_than": target_rate, "recall_strictly_greater_than": target_rate},
        "window_boundaries": boundaries, "window_counts": [len(item) for item in labels] + [len(holdout)],
        "v_columns": v_columns, "candidate_parameters": candidates,
        "ensemble_weights": dict(zip(("v003", *(f"xgb_depth_{params['max_depth']}" for params in candidates)), chosen)),
        "reference": {"version": reference.version,
                      "holdout": threshold_summary(target, reference_holdout, target_rate=target_rate)},
        "candidate": {"selection": development,
                      "holdout_threshold_sweep": threshold_summary(target, candidate, target_rate=target_rate),
                      "holdout_frozen_threshold": measured_point(target, candidate, threshold, target_rate=target_rate)},
        "elapsed_seconds": perf_counter() - started,
    }
    if tuned:
        save_research_model(ensemble, TUNED_BUNDLE)
        result["selection_trials"] = selection_trials
        result["bundle_sha256"] = fingerprint(TUNED_BUNDLE)
    write_json(output, result)
    print(json.dumps(result["candidate"], indent=2), flush=True)
    return result
