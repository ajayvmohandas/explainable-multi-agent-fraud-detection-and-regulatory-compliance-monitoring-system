from langgraph.runtime import Runtime

from ..policy import serialise_anomaly, signal_from_scores

from ._assessment import AssessmentContext, AssessmentState


def detect_anomaly(state: AssessmentState, runtime: Runtime[AssessmentContext]):
    bundle, trace = runtime.context.bundle, runtime.context.trace
    started = trace.start("anomaly_detection")
    fraud = anomaly = None
    try:
        raw, percentile = bundle.anomalies(state["matrix"])
        components = state["components"]
        fraud, anomaly = signal_from_scores(bundle, {name: value[0] for name, value in components.items()},
                                            bundle.ensemble(components)[0], raw[0], percentile[0])
        trace.add("anomaly_detection", "COMPLETED", "anomaly_reference_percentile", serialise_anomaly(anomaly), started)
    except (ValueError, RuntimeError, ArithmeticError):
        failure = "ANOMALY_SCORING_FAILED"
        trace.add("anomaly_detection", "FAILED", failure, started=started)
        return {"fraud": fraud, "anomaly": anomaly, "scoring_error": failure}
    return {"fraud": fraud, "anomaly": anomaly}
