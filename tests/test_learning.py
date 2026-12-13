from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest
from sklearn.ensemble import RandomForestClassifier

from fraud_system import evaluation
from fraud_system.evaluation import compare_operating_points
from fraud_system.learning import Preprocessor, predict, threshold_for_recall
from fraud_system.splits import stratified_membership


def test_enhanced_features_use_fitted_references_and_handle_missing_inputs():
    fit = pd.DataFrame([{"TransactionAmt": 25, "TransactionDT": 0, "ProductCD": "W",
                         "card1": 101, "addr1": 202, "D1": 0}] * 6)
    processor = Preprocessor.fit(fit, enhanced=True)
    test = pd.DataFrame([
        {"TransactionAmt": 25, "TransactionDT": 86400, "ProductCD": "W", "card1": 101, "addr1": 202},
        {"TransactionAmt": 25, "TransactionDT": 86400, "ProductCD": "W"},
        {"TransactionAmt": 50, "TransactionDT": 86400, "ProductCD": "W", "card1": 999, "addr1": 202},
    ])
    result = processor.transform(test)
    assert result.shape[1] == len(processor.column_names()) == len(processor.origins())
    assert np.isfinite(result).all()
    card_frequency_column = processor.numeric.index("card_frequency")
    assert result[0, card_frequency_column] > result[1, card_frequency_column]
    assert result[1, card_frequency_column] == result[2, card_frequency_column]
    assert np.allclose(result[1], processor.transform(test.iloc[[1]])[0])


def test_selection_recall_threshold_keeps_boundary_ties():
    scores = np.array([.9, .8, .7, .7, .5, .3])
    target = np.array([1, 0, 1, 1, 0, 1])
    threshold = threshold_for_recall(scores, target, .5)
    assert threshold == .7
    assert (target[scores >= threshold].sum() / target.sum()) == .75


def test_evaluation_uses_the_bundles_own_holdout_boundary(monkeypatch):
    transactions = pd.DataFrame({
        "TransactionDT": [39, 40, 41],
        "TransactionAmt": [5, 5, 5],
        "ProductCD": ["W", "W", "W"],
    })
    bundle = SimpleNamespace(
        manifest={"profile": "full", "training": {"limit": None, "windows": [10, 20, 40]}},
        scoring={"policy": {"velocity_window_seconds": 2}},
    )

    def joined(split, *, labels, lower, upper):
        assert (split, labels, lower, upper) == ("train", True, 39, None)
        yield transactions

    monkeypatch.setattr(evaluation, "iter_joined", joined)
    monkeypatch.setattr(evaluation, "historical_velocity", lambda *args: None)
    holdout, velocity = evaluation.holdout(bundle)
    assert holdout["TransactionDT"].tolist() == [41]
    assert velocity == [None]


def test_stratified_split_keeps_the_class_proportion_and_unique_membership(tmp_path, monkeypatch):
    count = 400
    transactions = pd.DataFrame({
        "TransactionID": np.arange(count),
        "TransactionDT": np.arange(count),
        "TransactionAmt": 10.,
        "ProductCD": "W",
        "isFraud": np.arange(count) % 10 == 0,
    })
    path = tmp_path / "train_transaction.csv"
    transactions.assign(isFraud=transactions["isFraud"].astype(int)).to_csv(path, index=False)
    monkeypatch.setattr("fraud_system.splits.source_path", lambda *args: path)
    membership, protocol = stratified_membership(43)
    assert membership.index.is_unique and len(membership) == count
    parts = protocol["partitions"]
    assert [(part["rows"], part["fraud"]) for part in parts.values()] == [
        (280, 28), (20, 2), (20, 2), (80, 8)
    ]
    repeated, _ = stratified_membership(43)
    assert membership.equals(repeated)


def test_stratified_holdout_uses_strictly_earlier_rows_as_velocity_context(monkeypatch):
    frame = pd.DataFrame({
        "TransactionID": [1, 2, 3, 4, 5],
        "TransactionDT": [10, 11, 11, 15, 16],
        "TransactionAmt": 5.,
        "ProductCD": "W",
        "card1": 101,
        "addr1": 202,
        "isFraud": [0, 0, 1, 1, 0],
    })
    split = {"method": "stratified_80_20", "seed": 43, "partitions": {"holdout": {"rows": 2}}}
    membership = pd.Series([0, 1, 3, 3, 2], index=frame["TransactionID"])
    monkeypatch.setattr("fraud_system.splits.stratified_membership", lambda seed: (membership, split))
    monkeypatch.setattr(evaluation, "iter_joined", lambda *args, **kwargs: iter((frame.iloc[:2], frame.iloc[2:])))
    test, velocity = evaluation.stratified_holdout(split, {"velocity_window_seconds": 10})
    assert test["TransactionID"].tolist() == [3, 4]
    assert velocity == [1, 3]


def test_operating_point_comparison_matches_alerts_and_detected_frauds():
    target = np.array([1, 0, 0, 1, 1, 0])
    baseline = np.array([.9, .8, .7, .6, .5, .4])
    candidate = np.array([.9, .65, .3, .8, .7, .5])
    result = compare_operating_points(target, baseline, candidate, .6, .7)
    assert result["baseline"]["alerts"] == 4
    assert result["baseline"]["true_positives"] == 2
    assert result["candidate_at_baseline_alert_count"]["precision"] == .75
    assert result["candidate_at_baseline_true_positives"]["alerts"] == 2
    assert result["candidate_at_baseline_true_positives"]["recall"] == pytest.approx(2 / 3)


def test_single_transaction_forest_prediction_matches_batch():
    matrix = np.arange(20, dtype="float32").reshape(10, 2)
    labels = [0, 1] * 5
    model = RandomForestClassifier(n_estimators=8, n_jobs=3, random_state=42).fit(matrix, labels)
    together = predict("random_forest", model, matrix)
    individually = np.concatenate([predict("random_forest", model, row.reshape(1, -1)) for row in matrix])
    np.testing.assert_allclose(individually, together)
    assert model.n_jobs == 3
