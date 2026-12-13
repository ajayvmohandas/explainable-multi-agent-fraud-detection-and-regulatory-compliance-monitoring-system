import time
from collections import defaultdict

import numpy as np
import pandas as pd
import shap

from .learning import SUPERVISED, predict


class Explainers:
    def __init__(self, bundle, background=None):
        self.bundle = bundle
        self.background = bundle.background[:96] if background is None else background
        self.engines = {
            "logistic_regression": shap.LinearExplainer(bundle.models["logistic_regression"], self.background),
            "random_forest": shap.TreeExplainer(bundle.models["random_forest"], feature_perturbation="tree_path_dependent"),
            "xgboost": shap.TreeExplainer(bundle.models["xgboost"], feature_perturbation="tree_path_dependent"),
        }

    def explain_matrix(self, name, matrix):
        output = self.engines[name](matrix, check_additivity=False) if name != "logistic_regression" else self.engines[name](matrix)
        values = np.asarray(output.values)
        baseline = np.asarray(output.base_values)
        if values.ndim == 3:
            values = values[:, :, 1]
            baseline = baseline[:, 1]
        model = self.bundle.models[name]
        if name == "logistic_regression":
            actual = model.decision_function(matrix)
            units = "log_odds"
        elif name == "xgboost":
            actual = model.predict(matrix, output_margin=True)
            units = "raw_margin"
        else:
            actual = predict(name, model, matrix)
            units = "uncalibrated_probability"
        error = np.abs(baseline + values.sum(axis=1) - actual)
        if float(error.max()) > 0.004:
            raise ValueError(f"Attribution additivity check failed for {name}")
        grouped = defaultdict(lambda: np.zeros(len(matrix)))
        for origin, contribution in zip(self.bundle.processor.origins(), values.T):
            grouped[origin] += contribution
        return grouped, baseline, actual, error, units

    def local(self, transaction):
        start = time.perf_counter()
        matrix = self.bundle.processor.transform(pd.DataFrame([transaction]))
        result = {}
        for name in SUPERVISED:
            groups, bases, actual, errors, units = self.explain_matrix(name, matrix)
            values = sorted(((key, float(value[0])) for key, value in groups.items()),
                            key=lambda row: abs(row[1]), reverse=True)
            result[name] = {
                "method": "LinearSHAP" if name == "logistic_regression" else "TreeSHAP",
                "background": "training_sample" if name == "logistic_regression" else "tree_path_dependent",
                "positive_class": 1, "units": units, "base_value": float(bases[0]), "explained_output": float(actual[0]),
                "additivity_error": float(errors[0]), "remaining_contribution": sum(value for _, value in values[12:]),
                "features": [{"feature": feature, "contribution": value} for feature, value in values[:12]],
            }
        return {"bundle": self.bundle.version, "explainer_version": self.bundle.manifest["dependencies"]["shap"],
                "background_sha256": self.bundle.manifest["hashes"]["preprocessing/shap_background.npy"],
                "models": result, "elapsed_ms": (time.perf_counter()-start)*1000}
