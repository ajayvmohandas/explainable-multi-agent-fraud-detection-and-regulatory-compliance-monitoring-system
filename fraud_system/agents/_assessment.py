import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import TYPE_CHECKING, TypedDict
from uuid import uuid4

import numpy as np
import pandas as pd

from ..policy import AnomalySignal, FraudSignal, Mode, RiskAssessment

if TYPE_CHECKING:
    from ..learning import Bundle


def utcnow():
    return datetime.now(timezone.utc)


@dataclass
class Trace:
    case_id: str
    run_id: str
    source_time: int
    input_hash: str
    versions: dict
    events: list = field(default_factory=list)
    first_sequence: int = 1

    def add(self, agent, status, reason, output=None, started=None, evidence_ids=None):
        event_id = str(uuid4())
        now = utcnow()
        parents = evidence_ids if evidence_ids is not None else [self.events[-1]["event_id"]] if self.events else []
        self.events.append({
            "event_id": event_id, "case_id": self.case_id, "run_id": self.run_id,
            "sequence": self.first_sequence + len(self.events), "parent_evidence_ids": parents,
            "agent": agent, "stage": status, "started_at": (started[0] if started else now).isoformat(),
            "occurred_at": now.isoformat(), "elapsed_ms": (time.perf_counter()-started[1])*1000 if started else 0,
            "source_time": self.source_time, "input_fingerprint": self.input_hash,
            "output_reference": f"{self.run_id}:{event_id}", "versions": self.versions,
            "reason_code": reason, "output": output,
        })
        return event_id

    def start(self, name):
        timing = (utcnow(), time.perf_counter())
        self.add(name, "DISPATCHED", "agent_invoked")
        return timing


@dataclass(frozen=True)
class AssessmentContext:
    transaction: dict
    bundle: "Bundle"
    mode: Mode
    velocity: int | None
    history: str | None
    trace: Trace


class AssessmentState(TypedDict, total=False):
    frame: pd.DataFrame
    derived: pd.DataFrame
    monitoring: dict
    matrix: np.ndarray
    components: dict[str, np.ndarray]
    fraud: FraudSignal | None
    anomaly: AnomalySignal | None
    scoring_error: str | None
    risk: RiskAssessment
    risk_data: dict
    assessment: dict
