import itertools
import re
import shutil
import sys
from dataclasses import dataclass
from importlib.metadata import version
from pathlib import Path
from uuid import uuid4

import joblib
import numpy as np
import pandas as pd
from scipy.sparse import csr_matrix
from scipy.special import logit
from sklearn.ensemble import IsolationForest, RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.isotonic import IsotonicRegression
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, brier_score_loss
from sklearn.model_selection import StratifiedKFold, TimeSeriesSplit
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from xgboost import XGBClassifier

from .config import BUNDLE_ROOT, DATA, FEATURE_VERSION, SEED, SPLIT_BOUNDARIES, THREADS
from .data import (AMOUNT, CATEGORY, MODEL_NUMERIC, RESTRICTED, TARGET, TIME, feature_schema,
                   features, fingerprint, read_json, windows, write_json)
from .transaction_features import TransactionFeatures

SUPERVISED = ("logistic_regression", "random_forest", "xgboost")
DEPENDENCIES = ("numpy", "pandas", "scipy", "scikit-learn", "joblib", "xgboost", "shap")
VERSION_PATTERN = re.compile(r"v[0-9]{3,}")
REVIEW_BUDGET = 0.10
SELECTION_RECALL_TARGET = 0.65
MISSING = "__missing__"
UNKNOWN = "__unknown__"


def bundle_path(root, bundle_version):
    if not VERSION_PATTERN.fullmatch(bundle_version):
        raise ValueError("Bundle version must use v followed by at least three digits")
    return root / bundle_version


@dataclass
class Preprocessor:
    numeric: tuple
    categorical: tuple
    categories: dict
    imputer: SimpleImputer
    scaler: StandardScaler
    encoder: OneHotEncoder
    transaction_features: TransactionFeatures | None = None

    @classmethod
    def fit(cls, raw, restricted=False, enhanced=False):
        frame = features(raw, restricted)
        numeric = tuple(name for name in MODEL_NUMERIC if name in frame)
        categorical = tuple(name for name in CATEGORY if name in frame)
        transaction_features = TransactionFeatures.fit(raw) if enhanced and not restricted else None
        if transaction_features is not None:
            frame = transaction_features.transform(raw, frame)
            numeric = tuple(name for name in frame if name not in categorical)
        numeric_values = frame[list(numeric)]
        imputer = SimpleImputer(strategy="median", keep_empty_features=True).fit(numeric_values)
        scaler = StandardScaler().fit(imputer.transform(numeric_values))
        categories = {}
        for name in categorical:
            values = frame[name].value_counts()
            categories[name] = values[values >= 5].head(12).index.to_list()
        encoder = OneHotEncoder(categories=[[MISSING, UNKNOWN, *categories[name]] for name in categorical],
                                dtype=np.float32, sparse_output=False)
        instance = cls(numeric, categorical, categories, imputer, scaler, encoder, transaction_features)
        encoder.fit(instance.category_frame(frame))
        return instance

    def category_frame(self, frame):
        return pd.DataFrame({
            name: frame[name].where(frame[name].isin(self.categories[name]), UNKNOWN)
                .where(frame[name].notna(), MISSING)
            for name in self.categorical
        })

    def transform(self, raw, *, prepared=None):
        frame = features(raw) if prepared is None else prepared
        if self.transaction_features is not None:
            frame = self.transaction_features.transform(raw, frame)
        numeric = self.scaler.transform(self.imputer.transform(frame[list(self.numeric)]))
        encoded = self.encoder.transform(self.category_frame(frame))
        return np.column_stack((numeric, encoded)).astype("float32", copy=False)

    def column_names(self):
        return [*self.numeric, *self.encoder.get_feature_names_out().tolist()]

    def origins(self):
        return [*self.numeric, *(name for name, values in zip(self.categorical, self.encoder.categories_)
                                  for _ in values)]


def model_parameters(smoke, enhanced=False):
    if enhanced and not smoke:
        return {
            "logistic_regression": [{"C": .15, "class_weight": "balanced"}, {"C": 1., "class_weight": None}],
            "random_forest": [
                {"max_depth": 18, "min_samples_leaf": 8, "class_weight": None, "n_estimators": 48},
                {"max_depth": 23, "min_samples_leaf": 5, "class_weight": None, "n_estimators": 48},
            ],
            "xgboost": [
                {"max_depth": 6, "learning_rate": .09, "min_child_weight": 8, "reg_lambda": 4,
                 "subsample": .9, "colsample_bytree": .88, "n_estimators": 340},
                {"max_depth": 8, "learning_rate": .075, "min_child_weight": 10, "reg_lambda": 6,
                 "subsample": .9, "colsample_bytree": .88, "n_estimators": 380},
                {"max_depth": 8, "learning_rate": .075, "min_child_weight": 10, "reg_lambda": 6,
                 "subsample": .9, "colsample_bytree": .88, "scale_pos_weight": 2, "n_estimators": 380},
            ],
        }
    return {
        "logistic_regression": [{"C": .4, "class_weight": "balanced"}, {"C": 1., "class_weight": None}],
        "random_forest": [{"max_depth": 12, "min_samples_leaf": 12, "class_weight": "balanced_subsample"},
                          {"max_depth": 16, "min_samples_leaf": 8, "class_weight": None}],
        "xgboost": [{"max_depth": 4, "learning_rate": .12, "weighted": True, "reg_lambda": 3},
                    {"max_depth": 6, "learning_rate": .14, "weighted": False, "reg_lambda": 1}],
    }


def fit_model(name, parameters, x, y, *, smoke=False, validation=None, rounds=None):
    params = parameters.copy()
    if name == "logistic_regression":
        solver = "saga" if smoke else "lbfgs"
        return LogisticRegression(solver=solver, max_iter=250 if smoke else 500, tol=0.002,
                                  random_state=SEED, **params).fit(csr_matrix(x), y)
    if name == "random_forest":
        return RandomForestClassifier(n_estimators=params.pop("n_estimators", 20 if smoke else 48), max_features="sqrt",
                                      random_state=SEED, n_jobs=THREADS, **params).fit(x, y)
    weighted = params.pop("weighted", False)
    positives = int(np.count_nonzero(y))
    params.setdefault("scale_pos_weight", (len(y)-positives)/positives if weighted else 1.0)
    kwargs = {"eval_set": [validation], "verbose": False} if validation else {}
    maximum_rounds = params.pop("n_estimators", 35 if smoke else 120)
    model = XGBClassifier(n_estimators=rounds or maximum_rounds, n_jobs=THREADS,
                          tree_method="hist", max_bin=128, eval_metric="aucpr", random_state=SEED,
                          early_stopping_rounds=(24 if maximum_rounds > 120 else 12) if validation else None, **params)
    return model.fit(x, y, **kwargs)


def predict(name, model, matrix):
    if name == "logistic_regression":
        matrix = csr_matrix(matrix)
    if name == "random_forest" and matrix.shape[0] == 1:
        # Avoid a thread-pool dispatch for each transaction in the worker or a replay.
        with joblib.parallel_config(backend="sequential"):
            return model.predict_proba(matrix)[:, 1]
    return model.predict_proba(matrix)[:, 1]


def calibrate(method, values, result):
    values = np.clip(values, 1e-6, 1-1e-6)
    if method == "sigmoid":
        return result.predict_proba(logit(values).reshape(-1, 1))[:, 1]
    return result.predict(values)


def fit_calibrators(name, model, cal_x, cal_y, sel_x, sel_y):
    raw = np.clip(predict(name, model, cal_x), 1e-6, 1-1e-6)
    candidates = {"sigmoid": LogisticRegression(C=10).fit(logit(raw).reshape(-1, 1), cal_y)}
    if np.count_nonzero(cal_y) >= 30:
        candidates["isotonic"] = IsotonicRegression(out_of_bounds="clip").fit(raw, cal_y)
    selection = predict(name, model, sel_x)
    losses = {method: float(brier_score_loss(sel_y, calibrate(method, selection, candidate)))
              for method, candidate in candidates.items()}
    method = min(losses, key=losses.get)
    return method, candidates[method], losses


def threshold_for_budget(values, budget):
    descending = np.sort(np.asarray(values, dtype=float))[::-1]
    maximum = max(1, int(len(descending) * budget))
    choice = descending[min(maximum, len(descending)-1)]
    return float(min(1., np.nextafter(choice, np.inf)))


def threshold_for_recall(values, target, minimum_recall):
    fraud_scores = np.asarray(values)[np.asarray(target) == 1]
    required = int(np.ceil(len(fraud_scores) * minimum_recall))
    return float(np.partition(fraud_scores, len(fraud_scores) - required)[-required])


def _cv_fit(frame, smoke, enhanced=False, *, stratified=False):
    candidates = model_parameters(smoke, enhanced)
    results = {model: [[] for _ in values] for model, values in candidates.items()}
    rounds = [[] for _ in candidates["xgboost"]]
    if stratified:
        folds = StratifiedKFold(n_splits=2, shuffle=True, random_state=SEED)
        splits = ((frame.iloc[fit], frame.iloc[validation])
                  for fit, validation in folds.split(frame, frame[TARGET]))
    else:
        groups = np.unique(frame[TIME])
        splits = ((frame[frame[TIME] <= groups[fit[-1]]],
                   frame[frame[TIME].between(groups[validation[0]], groups[validation[-1]])])
                  for fit, validation in TimeSeriesSplit(n_splits=2).split(groups))
    for train, valid in splits:
        transform = Preprocessor.fit(train, enhanced=enhanced)
        train_x, valid_x = transform.transform(train), transform.transform(valid)
        train_y, valid_y = train[TARGET].to_numpy(), valid[TARGET].to_numpy()
        for name, params in candidates.items():
            for index, candidate in enumerate(params):
                model = fit_model(name, candidate, train_x, train_y, smoke=smoke,
                                  validation=(valid_x, valid_y) if name == "xgboost" else None)
                results[name][index].append(float(average_precision_score(valid_y, predict(name, model, valid_x))))
                if name == "xgboost":
                    rounds[index].append(model.best_iteration + 1)
                if enhanced:
                    design = "Stratified" if stratified else "Temporal"
                    print(f"{design} CV {name} candidate {index + 1}: AP {results[name][index][-1]:.4f}", flush=True)
    best = {name: max(range(len(values)), key=lambda index: np.mean(values[index]))
            for name, values in results.items()}
    return {name: candidates[name][index] for name, index in best.items()}, results, int(np.median(rounds[best["xgboost"]]))


def train(bundle_version, *, limit=None, root=BUNDLE_ROOT, enhanced=False, split_seed=None):
    from .policy import POLICY

    output = bundle_path(root, bundle_version)
    if output.exists():
        raise FileExistsError(f"Immutable bundle already exists: {output}")
    smoke = limit is not None
    split = None
    if split_seed is None:
        fit, calibration, selection = windows(limit=limit, include_holdout=False)
    else:
        if smoke:
            raise ValueError("Stratified 80/20 training requires the full labelled archive")
        from .splits import stratified_development, stratified_membership

        membership, split = stratified_membership(split_seed)
        fit, calibration, selection = stratified_development(membership)
        print("Stratified rows and frauds:", {
            name: (part["rows"], part["fraud"]) for name, part in split["partitions"].items()
        }, flush=True)
    for frame in (fit, calibration, selection):
        if frame.empty or frame[TARGET].nunique() != 2:
            raise ValueError("Each development window needs both target classes")
    print(f"Loaded development partitions: {[len(fit), len(calibration), len(selection)]}", flush=True)
    chosen, tuning, rounds = (_cv_fit(fit, smoke, enhanced) if split is None
                              else _cv_fit(fit, smoke, enhanced, stratified=True))
    print(f"Selected model configurations and {rounds} XGBoost rounds", flush=True)
    processor = Preprocessor.fit(fit, enhanced=enhanced)
    fit_x, cal_x, select_x = (processor.transform(frame) for frame in (fit, calibration, selection))
    fit_y, cal_y, select_y = (frame[TARGET].to_numpy() for frame in (fit, calibration, selection))
    models = {name: fit_model(name, chosen[name], fit_x, fit_y, smoke=smoke,
                              rounds=rounds if name == "xgboost" else None) for name in SUPERVISED}
    anomaly = IsolationForest(n_estimators=40 if smoke else 90, max_samples=512, random_state=SEED,
                              n_jobs=THREADS).fit(fit_x)
    reference = np.sort(-anomaly.score_samples(cal_x))
    calibrated = {}
    methods = {}
    losses = {}
    candidates = []
    for name, model in models.items():
        methods[name], calibrated[name], losses[name] = fit_calibrators(name, model, cal_x, cal_y, select_x, select_y)
        candidates.append(calibrate(methods[name], predict(name, model, select_x), calibrated[name]))
    matrix = np.asarray(candidates)
    grid = [(1/3, 1/3, 1/3), *(tuple(i/8 for i in row) for row in itertools.product(range(1, 7), repeat=3) if sum(row) == 8)]
    if enhanced:
        grid.extend(tuple(i/8 for i in row) for row in itertools.product(range(9), repeat=3)
                    if sum(row) == 8 and 0 in row)
    best = max(grid, key=lambda w: average_precision_score(select_y, np.asarray(w) @ matrix))
    ensemble = np.asarray(best) @ matrix
    scores = {"weights": dict(zip(SUPERVISED, best)), "fraud_threshold": threshold_for_budget(ensemble, REVIEW_BUDGET),
              "component_thresholds": {name: threshold_for_budget(values, REVIEW_BUDGET) for name, values in zip(SUPERVISED, matrix)},
              "anomaly_reference": "preprocessing/anomaly_reference.npy", "anomaly_threshold": .97,
              "review_budget": REVIEW_BUDGET, "calibration_methods": methods, "policy": POLICY,
              "selection_average_precision": float(average_precision_score(select_y, ensemble))}
    if enhanced:
        scores["fraud_threshold"] = max(
            scores["fraud_threshold"], threshold_for_recall(ensemble, select_y, SELECTION_RECALL_TARGET))
        marked = ensemble >= scores["fraud_threshold"]
        scores["selection_operating_point"] = {
            "target_recall": SELECTION_RECALL_TARGET, "alert_rate": float(marked.mean()),
            "precision": float(select_y[marked].mean()) if marked.any() else 0.,
            "recall": float(select_y[marked].sum() / select_y.sum()),
        }
    restricted_processor = Preprocessor.fit(fit, restricted=True)
    restricted = fit_model("logistic_regression", chosen["logistic_regression"], restricted_processor.transform(fit),
                           fit_y, smoke=smoke)
    root.mkdir(parents=True, exist_ok=True)
    staging = root / f".staging-{uuid4().hex}"
    staging.mkdir()
    try:
        for directory in ("models", "preprocessing", "calibrators"):
            (staging / directory).mkdir()
        for name, model in models.items():
            if name == "xgboost":
                model.save_model(staging / "models/xgboost.ubj")
            else:
                joblib.dump(model, staging / f"models/{name}.joblib")
        joblib.dump(anomaly, staging / "models/isolation_forest.joblib")
        joblib.dump(processor, staging / "preprocessing/fitted.joblib")
        joblib.dump(restricted_processor, staging / "preprocessing/restricted.joblib")
        joblib.dump(restricted, staging / "models/restricted_logistic.joblib")
        for name, model in calibrated.items():
            joblib.dump(model, staging / f"calibrators/{name}.joblib")
        np.save(staging / scores["anomaly_reference"], reference, allow_pickle=False)
        indices = np.random.default_rng(SEED).choice(len(fit_x), min(160, len(fit_x)), replace=False)
        np.save(staging / "preprocessing/shap_background.npy", fit_x[indices], allow_pickle=False)
        write_json(staging / "preprocessing/schema.json", feature_schema())
        write_json(staging / "scoring.json", scores)
        hashes = {path.relative_to(staging).as_posix(): fingerprint(path) for path in sorted(staging.rglob("*")) if path.is_file()}
        manifest = {"version": bundle_version, "profile": "smoke" if smoke else "full", "feature_version": FEATURE_VERSION,
                    "python": sys.version.split()[0], "dependencies": {name: version(name) for name in DEPENDENCIES},
                    "source_fingerprints": {path.name: fingerprint(path) for path in sorted(DATA.glob("*.csv"))},
                    "hashes": hashes, "training": {"seed": SEED, "threads": THREADS, "limit": limit,
                    "windows": SPLIT_BOUNDARIES if split is None else None,
                    "enhanced_features": enhanced,
                    "counts": [len(fit), len(calibration), len(selection)], "parameters": chosen, "cv_average_precision": tuning,
                    "logistic_solver": "saga" if smoke else "lbfgs",
                    "xgboost_rounds": rounds, "calibration_selection_brier": losses, "restricted_fields": RESTRICTED}}
        if split is not None:
            manifest["training"]["split"] = split
            manifest["training"]["cv_method"] = "two-fold shuffled stratified cross-validation within fitting rows"
        write_json(staging / "manifest.json", manifest)
        if output.exists():
            raise FileExistsError(f"Immutable bundle already exists: {output}")
        staging.rename(output)
    finally:
        if staging.exists():
            shutil.rmtree(staging)
    return manifest


def inspect_bundle(bundle_version, root=BUNDLE_ROOT):
    path = bundle_path(root, bundle_version)
    try:
        manifest = read_json(path / "manifest.json")
        scores = read_json(path / "scoring.json")
        expected = {"scoring.json", "preprocessing/fitted.joblib", "preprocessing/schema.json",
                    "preprocessing/shap_background.npy", "preprocessing/anomaly_reference.npy",
                    "models/xgboost.ubj", "models/isolation_forest.joblib",
                    *(f"models/{name}.joblib" for name in SUPERVISED if name != "xgboost"),
                    *(f"calibrators/{name}.joblib" for name in SUPERVISED)}
        if manifest["version"] != bundle_version or manifest["feature_version"] != FEATURE_VERSION:
            raise ValueError("Bundle or feature version mismatch")
        if not expected.issubset(manifest["hashes"]) or scores["anomaly_reference"] != "preprocessing/anomaly_reference.npy":
            raise ValueError("Incomplete bundle")
        if set(scores["weights"]) != set(SUPERVISED) or any(not 0 <= w <= 1 for w in scores["weights"].values()) or not np.isclose(sum(scores["weights"].values()), 1):
            raise ValueError("Invalid ensemble weights")
        if not all(np.isfinite(scores[key]) and 0 <= scores[key] <= 1 for key in ("fraud_threshold", "anomaly_threshold")):
            raise ValueError("Invalid scoring thresholds")
        for relative, digest in manifest["hashes"].items():
            artifact = path / relative
            if not artifact.resolve().is_relative_to(path.resolve()) or fingerprint(artifact) != digest:
                raise ValueError(f"Invalid artifact checksum: {relative}")
        if manifest["dependencies"] != {name: version(name) for name in DEPENDENCIES}:
            raise ValueError("Model dependencies differ from the training environment")
        from .policy import validate_policy
        validate_policy(scores["policy"])
        return path, manifest, scores
    except (OSError, KeyError, TypeError, AttributeError) as error:
        raise ValueError(f"Missing or invalid model bundle: {bundle_version}") from error


class Bundle:
    def __init__(self, bundle_version, root=BUNDLE_ROOT):
        self.path, self.manifest, self.scoring = inspect_bundle(bundle_version, root)
        self.version = bundle_version
        self.processor = joblib.load(self.path / "preprocessing/fitted.joblib")
        self.models = {name: joblib.load(self.path / f"models/{name}.joblib") for name in SUPERVISED if name != "xgboost"}
        self.models["xgboost"] = XGBClassifier(n_jobs=THREADS)
        self.models["xgboost"].load_model(self.path / "models/xgboost.ubj")
        self.calibrators = {name: joblib.load(self.path / f"calibrators/{name}.joblib") for name in SUPERVISED}
        self.anomaly = joblib.load(self.path / "models/isolation_forest.joblib")
        self.reference = np.load(self.path / self.scoring["anomaly_reference"], allow_pickle=False)
        self.background = np.load(self.path / "preprocessing/shap_background.npy", allow_pickle=False)
        if not len(self.reference) or not np.isfinite(self.reference).all() or self.background.shape[1] != len(self.processor.column_names()):
            raise ValueError("Invalid reference data")

    def supervised(self, matrix):
        return {name: calibrate(self.scoring["calibration_methods"][name],
                                predict(name, self.models[name], matrix), self.calibrators[name])
                for name in SUPERVISED}

    def ensemble(self, scores):
        return sum(self.scoring["weights"][name] * values for name, values in scores.items())

    def anomalies(self, matrix):
        raw = self.anomaly.score_samples(matrix)
        percentiles = np.searchsorted(self.reference, -raw, side="right") / len(self.reference)
        return raw, percentiles

    def predict_frame(self, frame):
        matrix = self.processor.transform(frame)
        components = self.supervised(matrix)
        raw, anomaly = self.anomalies(matrix)
        return components, self.ensemble(components), raw, anomaly
