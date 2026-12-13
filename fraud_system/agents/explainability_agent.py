from langgraph.runtime import Runtime

from ._assessment import AssessmentContext, AssessmentState


def expose_explanation(state: AssessmentState, runtime: Runtime[AssessmentContext]):
    runtime.context.trace.add("explainability", "COMPLETED", "process_explanation_available",
                              {"local_status": "PENDING" if state["fraud"] else "UNAVAILABLE"})
    return {}
