from types import SimpleNamespace

import numpy as np
import pytest

from fraud_system.policy import POLICY
from fraud_system.workflow import analyse


@pytest.mark.parametrize(("failure", "anomaly_status", "expect_error"), [
    (None, "COMPLETED", None),
    ("fraud", "SKIPPED", "FRAUD_SCORING_FAILED"),
    ("anomaly", "FAILED", "ANOMALY_SCORING_FAILED"),
])
def test_assessment_graph_routes_scoring_failures_and_keeps_evidence(failure, anomaly_status, expect_error):
    def supervised(matrix):
        if failure == "fraud":
            raise ValueError("Invalid feature input")
        return {"xgboost": np.array([.001]), "random_forest": np.array([.002])}

    def anomalies(matrix):
        if failure == "anomaly":
            raise RuntimeError("Anomaly model unavailable")
        return np.array([.5]), np.array([.91])

    bundle = SimpleNamespace(
        version="test",
        scoring={"policy": POLICY, "fraud_threshold": .5, "anomaly_threshold": .97,
                 "weights": {"xgboost": .875, "random_forest": .125},
                 "component_thresholds": {"xgboost": .5, "random_forest": .5}},
        processor=SimpleNamespace(transform=lambda frame, *, prepared: np.array([[1.0]])),
        supervised=supervised, anomalies=anomalies, ensemble=lambda components: np.array([.001125]),
    )
    transaction = {"TransactionDT": 1, "TransactionAmt": 40, "ProductCD": "W"}

    result, events = analyse(transaction, bundle, "case", "run", "adaptive")

    assert result["scoring_error"] == expect_error
    assert [event["stage"] for event in events if event["agent"] == "anomaly_detection"] == (
        [anomaly_status] if failure == "fraud" else ["DISPATCHED", anomaly_status]
    )
    assert [event["sequence"] for event in events] == list(range(1, len(events) + 1))
    for previous, current in zip(events, events[1:]):
        assert current["parent_evidence_ids"] == [previous["event_id"]]
    if failure:
        assert result["routing"] == "full"
        assert result["risk"]["band"] == "incomplete"
        assert result["recommendation"] == "REVIEW"
        assert result["fraud"] is None and result["anomaly"] is None
        assert events[-1]["reason_code"] == "review_alert_registered"
    else:
        assert result["routing"] == "reduced"
        assert result["recommendation"] == "APPROVE_SIMULATED"
        assert result["fraud"]["probability"] == pytest.approx(.001125)
        assert events[-1]["reason_code"] == "review_not_required"
