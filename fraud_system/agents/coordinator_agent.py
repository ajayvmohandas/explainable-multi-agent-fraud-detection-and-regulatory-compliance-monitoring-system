from langgraph.graph import END, START, StateGraph
from langsmith import tracing_context

from ..config import FEATURE_VERSION
from ..data import TIME, content_hash
from ._assessment import AssessmentContext, AssessmentState, Trace
from .alerting_agent import record_alert_outcome
from .anomaly_detection_agent import detect_anomaly
from .compliance_agent import validate_compliance
from .explainability_agent import expose_explanation
from .fraud_detection_agent import detect_fraud
from .monitoring_agent import monitor
from .risk_assessment_agent import evaluate_risk


def after_fraud(state: AssessmentState):
    return "risk_assessment" if state["scoring_error"] else "anomaly_detection"


def build_assessment_graph():
    graph = StateGraph(AssessmentState, context_schema=AssessmentContext)
    graph.add_node("monitoring", monitor)
    graph.add_node("fraud_detection", detect_fraud)
    graph.add_node("anomaly_detection", detect_anomaly)
    graph.add_node("risk_assessment", evaluate_risk)
    graph.add_node("compliance", validate_compliance)
    graph.add_node("explainability", expose_explanation)
    graph.add_node("alerting", record_alert_outcome)
    graph.add_edge(START, "monitoring")
    graph.add_edge("monitoring", "fraud_detection")
    graph.add_conditional_edges("fraud_detection", after_fraud, ["anomaly_detection", "risk_assessment"])
    graph.add_edge("anomaly_detection", "risk_assessment")
    graph.add_edge("risk_assessment", "compliance")
    graph.add_edge("compliance", "explainability")
    graph.add_edge("explainability", "alerting")
    graph.add_edge("alerting", END)
    return graph.compile()


ASSESSMENT_GRAPH = build_assessment_graph()


def analyse(transaction, bundle, case_id, run_id, mode, *, velocity=None, history=None):
    policy = bundle.scoring["policy"]
    trace = Trace(case_id, run_id, transaction[TIME], content_hash(transaction),
                  {"bundle": bundle.version, "feature": FEATURE_VERSION, "calibration": bundle.version,
                   "policy": policy["version"], "routing": policy["version"]})
    context = AssessmentContext(transaction, bundle, mode, velocity, history, trace)
    with tracing_context(enabled=False):
        result = ASSESSMENT_GRAPH.invoke({"fraud": None, "anomaly": None, "scoring_error": None}, context=context)
    return result["assessment"], trace.events
