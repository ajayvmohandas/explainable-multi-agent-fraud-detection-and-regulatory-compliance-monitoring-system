from langgraph.runtime import Runtime

from ._assessment import AssessmentContext, AssessmentState


def record_alert_outcome(state: AssessmentState, runtime: Runtime[AssessmentContext]):
    assessment = state["assessment"]
    review = assessment["review_required"]
    runtime.context.trace.add("alerting", "COMPLETED" if review else "SKIPPED",
                              "review_alert_registered" if review else "review_not_required",
                              {"reasons": assessment["reasons"]})
    return {}
