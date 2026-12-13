from langgraph.runtime import Runtime

from ..config import FEATURE_VERSION
from ..policy import evaluate_rules, serialise_anomaly, serialise_fraud

from ._assessment import AssessmentContext, AssessmentState


def validate_compliance(state: AssessmentState, runtime: Runtime[AssessmentContext]):
    ctx = runtime.context
    trace = ctx.trace
    policy = ctx.bundle.scoring["policy"]
    started = trace.start("compliance")
    decision = evaluate_rules(ctx.transaction, state["fraud"], state["anomaly"], state["risk"],
                              ctx.velocity, ctx.mode, policy)
    for rule in decision["rules"]:
        trace.add("compliance", "SKIPPED" if rule["status"] == "SKIPPED_BY_POLICY" else "COMPLETED",
                  rule["reason"], rule)
    trace.add("coordinator", "COMPLETED", decision["decision_rule"],
              {key: value for key, value in decision.items() if key != "rules"}, started)
    return {"assessment": {"fraud": serialise_fraud(state["fraud"]), "anomaly": serialise_anomaly(state["anomaly"]),
                           "risk": state["risk_data"], "monitoring": state["monitoring"],
                           "scoring_error": state["scoring_error"], "bundle": ctx.bundle.version,
                           "feature_version": FEATURE_VERSION, "policy_version": policy["version"],
                           "mode": ctx.mode, **decision}}
