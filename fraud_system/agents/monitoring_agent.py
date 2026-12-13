import pandas as pd
from langgraph.runtime import Runtime

from ..data import AMOUNT, features

from ._assessment import AssessmentContext, AssessmentState


def monitor(state: AssessmentState, runtime: Runtime[AssessmentContext]):
    transaction, trace = runtime.context.transaction, runtime.context.trace
    started = trace.start("monitoring")
    frame = pd.DataFrame([transaction])
    derived = features(frame)
    snapshot = {"amount": transaction[AMOUNT], "product": transaction["ProductCD"],
                "identity_present": bool(transaction.get("identity_present")),
                "identity_completeness": float(derived["identity_completeness"].iat[0]),
                "velocity": runtime.context.velocity,
                "history": runtime.context.history or "no historical context supplied"}
    trace.add("monitoring", "COMPLETED", "feature_snapshot_created", snapshot, started)
    return {"frame": frame, "derived": derived, "monitoring": snapshot}
