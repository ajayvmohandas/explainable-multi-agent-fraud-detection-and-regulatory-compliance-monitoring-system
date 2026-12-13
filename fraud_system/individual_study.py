"""Fit and verify individual model benchmarks on the expanded IEEE-CIS records."""

from dataclasses import dataclass
from time import perf_counter

import joblib
import numpy as np
from scipy.sparse import csr_matrix
from scipy.special import logit
from sklearn.ensemble import IsolationForest, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score
from xgboost import QuantileDMatrix

from .config import ARTIFACTS, EVALUATION_ROOT, SEED, THREADS
from .data import CHUNK, TARGET, fingerprint, read_json, write_json
from .precision_study import (TUNED_BUNDLE, TUNED_REPORT, ResearchFeatures, TrainingBatches,
                             calibrated, expanded_rows, fit_tuned_booster, measured_point, raw_scores,
                             save_research_model, study_reference, threshold_summary)


REPORT = EVALUATION_ROOT / "individual-model-study.json"
MODEL = ARTIFACTS / "research" / "individual-models.joblib"
TARGET_RATE = .50
LOGISTIC_GRIDS = ((64, 12), (64, 28), (64, 64), (96, 64), (96, 112))
ANOMALY_GRIDS = (("expanded", 512, 1.), ("expanded", 2048, .75), ("expanded", 8192, .75),
                 ("behaviour", 1024, 1.), ("behaviour", 4096, 1.))


@dataclass
class QuantileBins:
    columns: np.ndarray
    cuts: tuple

    def transform(self, matrix):
        indices = np.empty((len(matrix), len(self.columns)), dtype=np.int32)
        offset = 0
        for index, (column, cuts) in enumerate(zip(self.columns, self.cuts)):
            values = matrix[:, column]
            indices[:, index] = offset + np.where(np.isnan(values), len(cuts) + 1,
                                                   np.searchsorted(cuts, values, side="right"))
            offset += len(cuts) + 2
        indptr = np.arange(len(matrix) + 1, dtype=np.int32) * len(self.columns)
        return csr_matrix((np.ones(indices.size), indices.ravel(), indptr), shape=(len(matrix), offset))


@dataclass
class Component:
    name: str
    model: object
    parameters: dict
    bins: QuantileBins | None = None
    columns: np.ndarray | None = None
    calibrator: LogisticRegression | None = None
    reference: np.ndarray | None = None
    threshold: float = 0.

    def raw(self, matrix):
        if self.bins is not None:
            matrix = self.bins.transform(matrix)
        if self.columns is not None:
            matrix = np.nan_to_num(matrix[:, self.columns], copy=False, nan=-999.)
        if self.name == "isolation_forest":
            return -self.model.score_samples(matrix)
        if self.name == "xgboost":
            return raw_scores(self.model, matrix)
        if self.name == "random_forest":
            with joblib.parallel_config(backend="sequential"):
                return self.model.predict_proba(matrix)[:, 1]
        return self.model.predict_proba(matrix)[:, 1]

    def calibrate(self, matrix, target):
        raw = self.raw(matrix)
        if self.name == "isolation_forest":
            self.reference = np.sort(raw)
        else:
            logits = logit(np.clip(raw, 1e-6, 1 - 1e-6)).reshape(-1, 1)
            self.calibrator = LogisticRegression().fit(logits, target)

    def scores(self, matrix):
        raw = self.raw(matrix)
        if self.reference is not None:
            return np.searchsorted(self.reference, raw, side="right") / len(self.reference)
        return calibrated(raw, self.calibrator)


def logistic_candidates(matrix, target, grids=LOGISTIC_GRIDS):
    rows = np.linspace(0, len(target) - 1, min(len(target), 40_000), dtype=int)
    sample = matrix[rows]

    def signal(values):
        present = np.isfinite(values)
        if not present.any():
            return 0.
        return max(average_precision_score(target[rows], np.where(present, values, -1e20)),
                   average_precision_score(target[rows], np.where(present, -values, -1e20)))

    ranked = np.argsort([signal(values) for values in sample.T], kind="stable")
    for width, count in grids:
        columns = ranked[-width:]
        quantiles = np.arange(1, count) / count
        cuts = tuple(np.unique(np.nanquantile(sample[:, col], quantiles)) for col in columns)
        bins = QuantileBins(columns, cuts)
        encoded = bins.transform(matrix)
        for regularization in (.1, 1.):
            params = {"C": regularization, "quantile_bins": count, "selected_features": len(columns)}
            estimator = LogisticRegression(C=regularization, tol=.001, max_iter=300).fit(encoded, target)
            yield Component("logistic_regression", estimator, params, bins=bins)


def forest_candidates(matrix, target):
    for params in (
        {"n_estimators": 48, "max_depth": 23, "min_samples_leaf": 5, "max_features": "sqrt", "max_samples": .8},
        {"n_estimators": 64, "max_depth": 30, "min_samples_leaf": 2, "max_features": .20, "max_samples": .7},
        {"n_estimators": 64, "max_depth": 26, "min_samples_leaf": 4, "max_features": "sqrt", "max_samples": .8,
         "class_weight": "balanced_subsample"},
    ):
        estimator = RandomForestClassifier(random_state=SEED, n_jobs=THREADS, **params).fit(matrix, target)
        yield Component("random_forest", estimator, params)


def xgboost_candidates(matrix, target, tuned, report):
    selected = [(params, report["ensemble_weights"][f"xgb_depth_{params['max_depth']}"])
                for params in report["candidate_parameters"]
                if report["ensemble_weights"][f"xgb_depth_{params['max_depth']}"]]
    for (params, weight), (saved_weight, estimator, _) in zip(selected, tuned.components, strict=True):
        if weight != saved_weight:
            raise ValueError("The tuned component order does not match its evaluation")
        yield Component("xgboost", estimator, params)

    extra = next((params for params in report["candidate_parameters"] if params["max_depth"] == 6), None)
    if extra is not None and not any(params == extra for params, _ in selected):
        batches = TrainingBatches(matrix, target)
        fit_data = QuantileDMatrix(batches, nthread=THREADS, max_bin=96)
        yield Component("xgboost", fit_tuned_booster(fit_data, extra), extra)


def anomaly_candidates(matrix, feature_names, grids=ANOMALY_GRIDS):
    behaviour = {"amount_log", "amount_fraction", "relative_hour", "relative_weekday", "identity_present"}
    feature_sets = {
        "expanded": [i for i, name in enumerate(feature_names) if not name.endswith("_prior_fraud_rate")],
        "behaviour": [i for i, name in enumerate(feature_names)
                      if name in behaviour or name.endswith(("_count", "_frequency", "_distance", "_start"))],
    }
    for group in dict.fromkeys(group for group, _, _ in grids):
        columns = np.array(feature_sets[group])
        selected = np.nan_to_num(matrix[:, columns], copy=False, nan=-999.)
        for feature_set, samples, fraction in grids:
            if feature_set != group:
                continue
            params = {"n_estimators": 128, "max_samples": samples, "max_features": fraction}
            estimator = IsolationForest(random_state=SEED, n_jobs=THREADS, **params).fit(selected)
            yield Component("isolation_forest", estimator, params | {"feature_set": group}, columns=columns)
        del selected


def balanced_rank(summary):
    point = summary["balanced"]
    return min(point["precision"], point["recall"]), summary["average_precision"]


def select_component(candidates, calibration, selection):
    best = None
    trials = []
    for candidate in candidates:
        candidate.calibrate(*calibration)
        summary = threshold_summary(selection[1], candidate.scores(selection[0]), target_rate=TARGET_RATE)
        rank = balanced_rank(summary)
        trials.append({"parameters": candidate.parameters, "selection": summary})
        if best is None or rank > best[0]:
            candidate.threshold = summary["balanced"]["threshold"]
            best = rank, candidate, summary
        print(f"{candidate.name} {candidate.parameters} development balance {rank[0]:.4f}, AP {rank[1]:.4f}", flush=True)
    return best[1], best[2], trials


def holdout_metrics(components, processor, report):
    holdout, = expanded_rows(report["v_columns"], report["window_boundaries"], holdout=True)
    scores = {name: [] for name in components}
    for start in range(0, len(holdout), CHUNK):
        matrix = processor.transform(holdout.iloc[start:start + CHUNK])
        for name, component in components.items():
            scores[name].append(component.scores(matrix))
    target = holdout[TARGET].to_numpy()
    results = {}
    for name, batches in scores.items():
        values = np.concatenate(batches)
        point = measured_point(target, values, components[name].threshold, target_rate=TARGET_RATE)
        results[name] = point | {"average_precision": float(average_precision_score(target, values)),
                                 "all_metrics_above_50": min(point[key] for key in ("accuracy", "precision", "recall")) > .5}
    return results


def individual_study():
    started = perf_counter()
    study_reference()
    prior = read_json(TUNED_REPORT)
    if fingerprint(TUNED_BUNDLE) != prior["bundle_sha256"]:
        raise ValueError("The tuned ensemble checksum does not match its evaluation")
    tuned = joblib.load(TUNED_BUNDLE)
    columns, boundaries = prior["v_columns"], prior["window_boundaries"]
    fit, calibration, selection = expanded_rows(columns, boundaries)
    fit_target = fit[TARGET].to_numpy(copy=True)
    processor = ResearchFeatures(columns, detailed_history=True)
    matrix = processor.transform(fit, fitting=True)
    del fit
    cal = processor.transform(calibration), calibration[TARGET].to_numpy(copy=True)
    sel = processor.transform(selection), selection[TARGET].to_numpy(copy=True)
    del calibration, selection
    models = {}
    components = {}
    print(f"Prepared {len(matrix)} fitting rows and {matrix.shape[1]} expanded features", flush=True)
    for candidates in (logistic_candidates(matrix, fit_target), forest_candidates(matrix, fit_target),
                       xgboost_candidates(matrix, fit_target, tuned, prior), anomaly_candidates(matrix, processor.column_names)):
        component, development, trials = select_component(candidates, cal, sel)
        components[component.name] = component
        models[component.name] = {"parameters": component.parameters, "selection": development, "trials": trials}
    del matrix, cal, sel, tuned
    report = {"v_columns": columns, "window_boundaries": boundaries, "window_counts": prior["window_counts"],
              "target": TARGET_RATE, "models": models, "source_bundle_sha256": prior["bundle_sha256"]}
    for name, outcome in holdout_metrics(components, processor, report).items():
        models[name]["holdout_frozen_threshold"] = outcome
    save_research_model((processor, components), MODEL)
    report.update(bundle_sha256=fingerprint(MODEL), elapsed_seconds=perf_counter() - started)
    write_json(REPORT, report)
    return {name: model["holdout_frozen_threshold"] for name, model in models.items()}


def verify_individual_study():
    study_reference()
    report = read_json(REPORT)
    if fingerprint(MODEL) != report["bundle_sha256"]:
        raise ValueError("The individual model checksum does not match its evaluation")
    processor, components = joblib.load(MODEL)
    verified = holdout_metrics(components, processor, report)
    if verified != {name: model["holdout_frozen_threshold"] for name, model in report["models"].items()}:
        raise ValueError("The saved individual models did not reproduce their frozen holdout metrics")
    return verified
