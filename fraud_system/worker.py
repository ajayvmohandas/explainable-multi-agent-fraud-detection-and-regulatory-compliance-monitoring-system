import logging
import time
from datetime import timedelta
from uuid import uuid4

from sqlalchemy import and_, func, insert, or_, select, update
from sqlalchemy.dialects.postgresql import insert as pg_insert

from .agents.reporting_agent import generate, template
from .config import MODEL_VERSION
from .data import KEY, TIME, content_hash, eligible, iter_joined, record
from .db import (alerts, cases, engine, events, jobs, quarantine, reports, reviews, runs,
                 transactions, workers)
from .foundry import evidence_summary, foundry_settings, foundry_summary
from .learning import Bundle
from .policy import historical_velocity
from .workflow import Trace, analyse, utcnow

LOG = logging.getLogger("fraud.worker")
LEASE_SECONDS = 120
MAX_ATTEMPTS = 3


class LeaseLost(Exception):
    pass


def new_job(conn, kind, body, bundle, owner, result=None):
    now = utcnow()
    job_id = str(uuid4())
    conn.execute(insert(jobs).values(id=job_id, kind=kind, body=body, bundle=bundle, owner=owner, result=result,
                                    status="QUEUED", attempt=0, checkpoint=0, completed=0, quarantined=0, failed=0,
                                    created_at=now, updated_at=now))
    return job_id


def new_run(conn, source, source_id, snapshot, mode, bundle, job_id, ordinal):
    row_id = str(uuid4())
    now = utcnow()
    digest = content_hash(snapshot)
    conn.execute(pg_insert(transactions).values(id=row_id, source=source, source_id=source_id,
                                                source_time=snapshot[TIME], fingerprint=digest,
                                                snapshot=snapshot, created_at=now).on_conflict_do_nothing(
                                                    index_elements=["source", "source_id"]))
    transaction = conn.execute(select(transactions).where(transactions.c.source == source,
                               transactions.c.source_id == source_id).with_for_update()).mappings().one()
    if transaction["fingerprint"] != digest:
        raise ValueError("SOURCE_SNAPSHOT_CONFLICT")
    case_id = str(uuid4())
    conn.execute(pg_insert(cases).values(id=case_id, transaction_id=transaction["id"], status="NEW", version=1,
                                         created_at=now).on_conflict_do_nothing(index_elements=["transaction_id"]))
    case_id = conn.scalar(select(cases.c.id).where(cases.c.transaction_id == transaction["id"]))
    run_id = str(uuid4())
    conn.execute(insert(runs).values(id=run_id, case_id=case_id, job_id=job_id, ordinal=ordinal, bundle=bundle,
                                    mode=mode, status="PENDING", explanation_status="NOT_REQUESTED", created_at=now))
    return case_id, run_id


def add_events(conn, entries):
    if entries:
        conn.execute(insert(events), [{"id": entry["event_id"], "run_id": entry["run_id"],
                                       "sequence": entry["sequence"], "entry": entry} for entry in entries])


def append_event(conn, case, run, transaction, agent, stage, reason, output=None, evidence_ids=None):
    previous = conn.execute(select(events.c.sequence, events.c.id).where(events.c.run_id == run["id"])
                            .order_by(events.c.sequence.desc()).limit(1)).first()
    versions = {"bundle": run["bundle"], "policy": (run.get("assessment") or {}).get("policy_version")}
    trace = Trace(case["id"], run["id"], transaction["source_time"], transaction["fingerprint"],
                  versions, first_sequence=previous.sequence+1 if previous else 1)
    trace.add(agent, stage, reason, output, evidence_ids=evidence_ids if evidence_ids is not None else
              [previous.id] if previous else [])
    add_events(conn, trace.events)


def load_run_context(conn, case_id, run_id):
    # Case first, then run, to keep review, reporting and enrichment lock order consistent.
    case = conn.execute(select(cases).where(cases.c.id == case_id).with_for_update()).mappings().one()
    run = conn.execute(select(runs).where(runs.c.id == run_id, runs.c.case_id == case_id)
                       .with_for_update()).mappings().one()
    transaction = conn.execute(select(transactions).where(transactions.c.id == case["transaction_id"])).mappings().one()
    return case, run, transaction


class Worker:
    def __init__(self, model_version=MODEL_VERSION):
        self.version = model_version
        try:
            self.bundle = Bundle(model_version)
        except Exception as error:
            LOG.error("bundle=%s event=load_failed type=%s", model_version, type(error).__name__)
            self.heartbeat("INVALID", "MODEL_BUNDLE_INVALID")
            with engine.begin() as conn:
                active_ids = list(conn.scalars(select(jobs.c.id).where(
                    jobs.c.bundle == self.version, jobs.c.status == "QUEUED")))
                for job_id in active_ids:
                    conn.execute(update(jobs).where(jobs.c.id == job_id, jobs.c.status == "QUEUED")
                                 .values(status="FAILED", error="MODEL_BUNDLE_INVALID", failed=1, updated_at=utcnow()))
                    conn.execute(update(runs).where(runs.c.job_id == job_id, runs.c.status == "PENDING")
                                 .values(status="FAILED", explanation_status="UNAVAILABLE"))
            raise
        self.explainers = None
        self.heartbeat()
        LOG.info("bundle=%s event=worker_ready", model_version)

    def heartbeat(self, status="READY", detail=None):
        values = {"bundle": self.version, "status": status, "detail": detail, "updated_at": utcnow()}
        with engine.begin() as conn:
            conn.execute(pg_insert(workers).values(**values).on_conflict_do_update(
                index_elements=["bundle"], set_={key: value for key, value in values.items() if key != "bundle"}))
        self.last_heartbeat = time.monotonic()

    def claim(self):
        with engine.begin() as conn:
            now = utcnow()
            available = or_(jobs.c.status == "QUEUED", and_(jobs.c.status == "RUNNING", jobs.c.lease_until < now))
            expired = conn.execute(select(jobs).where(jobs.c.bundle == self.version, available,
                                   jobs.c.attempt >= MAX_ATTEMPTS).with_for_update(skip_locked=True)).mappings().all()
            for row in expired:
                self._terminal_failure(conn, row, "JOB_RETRIES_EXHAUSTED")
            row = conn.execute(select(jobs).where(jobs.c.bundle == self.version, available, jobs.c.attempt < MAX_ATTEMPTS)
                               .order_by(jobs.c.created_at, jobs.c.id).limit(1)
                               .with_for_update(skip_locked=True)).mappings().first()
            if row is None:
                return None
            values = {"status": "RUNNING", "attempt": row["attempt"]+1, "lease": str(uuid4()),
                      "lease_until": now+timedelta(seconds=LEASE_SECONDS), "updated_at": now}
            conn.execute(update(jobs).where(jobs.c.id == row["id"]).values(**values))
            return {**row, **values}

    def _leased(self, conn, job):
        row = conn.execute(select(jobs).where(jobs.c.id == job["id"]).with_for_update()).mappings().one()
        if row["lease"] != job["lease"] or row["status"] != "RUNNING":
            raise LeaseLost()
        return row

    def _complete(self, conn, job, *, completed=1, status="COMPLETED", result=None, error=None):
        conn.execute(update(jobs).where(jobs.c.id == job["id"]).values(
            status=status, completed=completed, result=result if result is not None else job["result"],
            error=error, lease=None, lease_until=None, updated_at=utcnow()))

    def _terminal_failure(self, conn, job, code):
        body = job["body"]
        conn.execute(update(jobs).where(jobs.c.id == job["id"]).values(
            status="PARTIAL" if job["completed"] else "FAILED", failed=job["failed"]+1, error=code,
            lease=None, lease_until=None, updated_at=utcnow()))
        if job["kind"] in {"score", "explanation"}:
            case, run, transaction = load_run_context(conn, body["case_id"], body["run_id"])
            changes = {"status": "FAILED", "explanation_status": "UNAVAILABLE"} if job["kind"] == "score" else {"explanation_status": "FAILED"}
            conn.execute(update(runs).where(runs.c.id == run["id"]).values(**changes))
            if job["kind"] == "score" and case["status"] in {"NEW", "MONITORED"}:
                conn.execute(update(cases).where(cases.c.id == case["id"]).values(status="OPEN", version=case["version"]+1))
            append_event(conn, case, run, transaction, job["kind"], "FAILED", code)
        if job["kind"] == "report":
            conn.execute(update(reports).where(reports.c.id == body["report_id"]).values(
                status="FAILED", validation={"status":"FAILED", "reason":code}))
        if job["kind"] == "prediction_summary":
            case, run, transaction = load_run_context(conn, body["case_id"], body["run_id"])
            self._save_prediction_summary(conn, case, run, transaction, evidence_summary(run["assessment"], "FALLBACK"))

    def _store_decision(self, conn, case_id, run_id, assessment, trace, job):
        case, run, _ = load_run_context(conn, case_id, run_id)
        review = assessment["review_required"]
        queued = review and assessment["fraud"] is not None
        explanation_status = "PENDING" if queued else "NOT_REQUESTED" if assessment["fraud"] else "UNAVAILABLE"
        conn.execute(update(runs).where(runs.c.id == run_id).values(
            status="INCOMPLETE" if assessment["scoring_error"] else "COMPLETE", assessment=assessment,
            risk_band=assessment["risk"]["band"], fraud_flag=assessment["fraud"]["flag"] if assessment["fraud"] else None,
            explanation_status=explanation_status))
        add_events(conn, trace)
        if case["status"] in {"NEW", "MONITORED"}:
            next_status = "OPEN" if review else "MONITORED"
            if case["status"] != next_status:
                conn.execute(update(cases).where(cases.c.id == case_id).values(status=next_status, version=case["version"]+1))
        if review:
            severity = "critical" if assessment["recommendation"] == "RECOMMEND_BLOCK" else (
                "high" if assessment["risk"]["band"] in {"high", "incomplete"} or
                any(rule["status"] == "WARN" and rule["severity"] == "high" for rule in assessment["rules"]) else "medium")
            conn.execute(pg_insert(alerts).values(id=str(uuid4()), case_id=case_id, run_id=run_id, severity=severity,
                findings={"reasons": assessment["reasons"], "rules": [rule["id"] for rule in assessment["rules"]
                           if rule["status"] in {"WARN", "FAIL", "UNKNOWN", "ERROR"}]}, created_at=utcnow())
                .on_conflict_do_nothing(index_elements=["run_id"]))
        if queued:
            new_job(conn, "explanation", {"case_id": case_id, "run_id": run_id}, run["bundle"], job["owner"])

    def score(self, job):
        body = job["body"]
        settings = foundry_settings()
        with engine.begin() as conn:
            self._leased(conn, job)
            case, run, transaction = load_run_context(conn, body["case_id"], body["run_id"])
            assessment, trace = analyse(transaction["snapshot"], self.bundle, case["id"], run["id"], run["mode"])
            assessment["short_explanation"] = evidence_summary(assessment, "PENDING" if settings else "LOCAL")
            if settings:
                new_job(conn, "prediction_summary", body, run["bundle"], job["owner"])
            self._store_decision(conn, case["id"], run["id"], assessment, trace, job)
            self._complete(conn, job, status="PARTIAL" if assessment["scoring_error"] else "COMPLETED",
                           error=assessment["scoring_error"])

    def _save_prediction_summary(self, conn, case, run, transaction, summary):
        assessment = {**run["assessment"], "short_explanation": summary}
        conn.execute(update(runs).where(runs.c.id == run["id"]).values(assessment=assessment))
        reason = "foundry_summary_ready" if summary["source"] == "foundry" else "evidence_summary_used"
        append_event(conn, case, run, transaction, "explainability", "COMPLETED", reason,
                     {"source": summary["source"], "status": summary["status"],
                      "deployment": summary["deployment"], "evidence_ids": summary["evidence_ids"]})

    def prediction_summary(self, job):
        body = job["body"]
        with engine.begin() as conn:
            self._leased(conn, job)
            _, run, _ = load_run_context(conn, body["case_id"], body["run_id"])
            assessment = run["assessment"]
            if assessment["short_explanation"]["status"] != "PENDING":
                self._complete(conn, job)
                return

        # Release the database locks while waiting for the optional network request.
        summary = foundry_summary(assessment, foundry_settings())
        with engine.begin() as conn:
            self._leased(conn, job)
            case, run, transaction = load_run_context(conn, body["case_id"], body["run_id"])
            self._save_prediction_summary(conn, case, run, transaction, summary)
            self._complete(conn, job)

    def replay(self, job):
        body = job["body"]
        history = {}
        ordinal = 0
        effective_lower = body.get("time_from")
        cap = body["limit"]
        # Earlier warm-up rows are read for strictly historical context. Retry rebuilds that same context.
        for frame in iter_joined(body["split"], upper=body.get("time_to")):
            if ordinal >= cap:
                break
            valid = eligible(frame).to_numpy()
            for source, good in zip(frame.to_dict("records"), valid):
                if ordinal >= cap:
                    break
                transaction = record(source)
                velocity = historical_velocity(transaction, history, self.bundle.scoring["policy"]) if good else None
                if effective_lower is not None and transaction[TIME] < effective_lower:
                    continue
                ordinal += 1
                if ordinal <= job["checkpoint"]:
                    continue
                with engine.begin() as conn:
                    current = self._leased(conn, job)
                    done, bad = current["completed"], current["quarantined"]
                    if good:
                        case_id, run_id = new_run(conn, body["split"], str(transaction[KEY]), transaction, body["mode"],
                                                  job["bundle"], job["id"], ordinal)
                        assessment, trace = analyse(transaction, self.bundle, case_id, run_id, body["mode"], velocity=velocity,
                                                    history="strictly earlier events from the same split and card/address proxy")
                        self._store_decision(conn, case_id, run_id, assessment, trace, job)
                        done += 1
                    else:
                        conn.execute(insert(quarantine).values(job_id=job["id"], ordinal=ordinal,
                                     source_id=str(transaction.get(KEY, "")), reason="INVALID_CORE_FEATURES"))
                        bad += 1
                    now = utcnow()
                    conn.execute(update(jobs).where(jobs.c.id == job["id"]).values(
                        checkpoint=ordinal, completed=done, quarantined=bad, updated_at=now,
                        failed=current["failed"]+int(good and bool(assessment["scoring_error"])),
                        lease_until=now+timedelta(seconds=LEASE_SECONDS)))
                if time.monotonic()-self.last_heartbeat > 5:
                    self.heartbeat()
        with engine.begin() as conn:
            current = self._leased(conn, job)
            status = "PARTIAL" if current["quarantined"] or current["failed"] else "COMPLETED"
            self._complete(conn, job, status=status, completed=current["completed"],
                           result={"accepted": current["completed"]})

    def explanation(self, job):
        body = job["body"]
        with engine.begin() as conn:
            self._leased(conn, job)
            case, run, transaction = load_run_context(conn, body["case_id"], body["run_id"])
            if run["explanation_status"] != "READY":
                if self.explainers is None:
                    from .explain import Explainers
                    self.explainers = Explainers(self.bundle)
                content = self.explainers.local(transaction["snapshot"])
                conn.execute(update(runs).where(runs.c.id == run["id"]).values(
                    explanation=content, explanation_status="READY"))
                append_event(conn, case, run, transaction, "explainability", "COMPLETED", "local_attribution_ready",
                             {"models": list(content["models"]), "bundle": self.version, "elapsed_ms": content["elapsed_ms"]})
            self._complete(conn, job)

    def report(self, job):
        body = job["body"]
        with engine.begin() as conn:
            self._leased(conn, job)
            report = conn.execute(select(reports).where(reports.c.id == body["report_id"])).mappings().one()
            case, run, transaction = load_run_context(conn, report["case_id"], report["run_id"])
            if report["kind"] == "generative":
                content, validation = generate(report["packet"])
            else:
                content, validation = template(report["packet"]), {"status": "VALIDATED", "provider": "template"}
            conn.execute(update(reports).where(reports.c.id == report["id"]).values(
                status="READY", content=content, validation=validation))
            append_event(conn, case, run, transaction, "reporting", "COMPLETED", "report_draft_available",
                         {"report_id": report["id"], "version": report["version"], "validation": validation["status"]})
            self._complete(conn, job)

    def run_one(self):
        if time.monotonic()-self.last_heartbeat > 5:
            self.heartbeat()
        job = self.claim()
        if job is None:
            return False
        start = time.perf_counter()
        try:
            {"score": self.score, "replay": self.replay, "explanation": self.explanation, "report": self.report,
             "prediction_summary": self.prediction_summary}[job["kind"]](job)
            LOG.info("job=%s kind=%s elapsed_ms=%.1f queue_ms=%.1f", job["id"], job["kind"],
                     (time.perf_counter()-start)*1000, (job["updated_at"]-job["created_at"]).total_seconds()*1000)
        except LeaseLost:
            LOG.info("job=%s event=lease_lost", job["id"])
        except Exception as error:
            LOG.error("job=%s kind=%s event=attempt_failed type=%s", job["id"], job["kind"], type(error).__name__)
            with engine.begin() as conn:
                current = self._leased(conn, job)
                if current["attempt"] >= MAX_ATTEMPTS:
                    self._terminal_failure(conn, current, "JOB_RETRIES_EXHAUSTED")
                else:
                    conn.execute(update(jobs).where(jobs.c.id == job["id"]).values(
                        status="QUEUED", error="ATTEMPT_FAILED", lease=None, lease_until=None, updated_at=utcnow()))
        return True

    def serve(self):
        while True:
            if not self.run_one():
                time.sleep(.35)
