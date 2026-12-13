from dataclasses import asdict

from langgraph.runtime import Runtime

from ..policy import assess_risk
from ._assessment import AssessmentContext, AssessmentState


def evaluate_risk(state: AssessmentState, runtime: Runtime[AssessmentContext]):
    ctx = runtime.context
    trace = ctx.trace
    policy = ctx.bundle.scoring["policy"]
    started = trace.start("risk_assessment")
    risk = assess_risk(ctx.transaction, state["fraud"], state["anomaly"], ctx.velocity, policy)
    risk_data = {**asdict(risk), "bands": policy["bands"]}
    trace.add("risk_assessment", "COMPLETED", "risk_arithmetic", risk_data, started)
    return {"risk": risk, "risk_data": risk_data}
