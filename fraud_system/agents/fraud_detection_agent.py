from langgraph.runtime import Runtime

from ._assessment import AssessmentContext, AssessmentState


def detect_fraud(state: AssessmentState, runtime: Runtime[AssessmentContext]):
    bundle, trace = runtime.context.bundle, runtime.context.trace
    started = trace.start("fraud_detection")
    try:
        matrix = bundle.processor.transform(state["frame"], prepared=state["derived"])
        components = bundle.supervised(matrix)
        trace.add("fraud_detection", "COMPLETED", "calibrated_components_scored",
                  {"probabilities": {name: float(values[0]) for name, values in components.items()},
                   "ensemble": float(bundle.ensemble(components)[0])}, started)
    except (ValueError, RuntimeError, ArithmeticError):
        failure = "FRAUD_SCORING_FAILED"
        trace.add("fraud_detection", "FAILED", failure, started=started)
        trace.add("anomaly_detection", "SKIPPED", "feature_scoring_failed")
        return {"scoring_error": failure}
    return {"matrix": matrix, "components": components}
