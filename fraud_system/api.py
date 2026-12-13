import base64
import hashlib
import hmac
import logging
import os
import secrets
import time
from datetime import datetime, timedelta
from typing import Annotated, Literal
from uuid import uuid4

from fastapi import APIRouter, Depends, FastAPI, Header, HTTPException, Query, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field, StringConstraints, create_model, model_validator
from sqlalchemy import and_, func, insert, or_, select, update
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.exc import SQLAlchemyError

from .config import BUNDLE_ROOT, EVALUATION_ROOT, FEATURE_VERSION, MODEL_VERSION
from .data import (AMOUNT, IDENTITY_CATEGORY, IDENTITY_NUMERIC, INPUT_CATEGORY, INPUT_NUMERIC,
                   content_hash, read_json)
from .db import (alerts, cases, engine, events, jobs, mutations, reports, reviews, runs, sessions,
                 transactions, users, workers)
from .foundry import evidence_summary
from .learning import VERSION_PATTERN
from .reporting import packet_for, pdf_report
from .worker import append_event, load_run_context, new_job, new_run
from .workflow import utcnow

LOG = logging.getLogger("fraud.api")
app = FastAPI(title="FraudTrace API", version="1.0.0", description="IEEE-CIS research simulation and investigation.")
router = APIRouter(prefix="/api/v1")
COOKIE = "fraud_session"
DEMO_ACCOUNTS = {
    "user": "operator",
    "operator": "operator",
    "investigator": "investigator",
    "reviewer": "reviewer",
    "auditor": "auditor",
}
MUTATIONS = {"investigator", "reviewer"}
Mode = Literal["adaptive", "always-run"]
Disposition = Literal["APPROVE_SIMULATED", "REVIEW", "RECOMMEND_BLOCK"]
Identifier = Annotated[str, StringConstraints(pattern=r"^[0-9a-f-]{36}$")]
Idempotency = Annotated[str, Header(alias="Idempotency-Key", min_length=8, max_length=100)]


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)


class Credentials(Strict):
    username: str = Field(min_length=1, max_length=80)
    password: str = Field(min_length=1, max_length=160)


class Identity(Strict):
    username: str
    role: str
    csrf: str
    permissions: list[str]


FeatureFields = create_model("FeatureFields", __base__=Strict,
    **{name: (float | None, None) for name in INPUT_NUMERIC if name != AMOUNT},
    **{name: (Annotated[str, StringConstraints(max_length=120)] | None, None)
       for name in INPUT_CATEGORY if name != "ProductCD"})


class Submission(FeatureFields):
    source_id: str = Field(min_length=1, max_length=100, pattern=r"^[A-Za-z0-9._-]+$")
    feature_schema: Literal["ieee-cis-v1"] = FEATURE_VERSION
    TransactionDT: int = Field(ge=0, le=2_000_000_000)
    TransactionAmt: float = Field(gt=0, le=1_000_000_000)
    ProductCD: Literal["C", "H", "R", "S", "W"]
    DeviceInfo: str | None = Field(default=None, max_length=120)
    mode: Mode = "always-run"
    identity_present: bool | None = None
    synthetic: bool = True
    synthetic_watchlist_match: bool | None = None

    @model_validator(mode="after")
    def validate_fixture(self):
        if not self.synthetic and self.synthetic_watchlist_match is not None:
            raise ValueError("Experimental match fields require a synthetic record")
        return self


class Replay(Strict):
    dataset: Literal["ieee-cis"] = "ieee-cis"
    split: Literal["train", "test"] = "test"
    mode: Mode = "always-run"
    limit: int = Field(ge=1, le=5000, default=50)
    time_from: int | None = Field(default=None, ge=0)
    time_to: int | None = Field(default=None, ge=0)

    @model_validator(mode="after")
    def check_time_range(self):
        if self.time_from is not None and self.time_to is not None and self.time_from > self.time_to:
            raise ValueError("The end time must be at or after the start time")
        return self


class Review(Strict):
    case_version: int = Field(ge=1)
    action: Literal["claim", "note", "escalate", "disposition"]
    run_id: Identifier | None = None
    reason: str = Field(min_length=1, max_length=1200)
    disposition: Disposition | None = None
    evidence_ids: list[Identifier] = Field(default_factory=list, max_length=30)

    @model_validator(mode="after")
    def check_action(self):
        if not self.reason.strip():
            raise ValueError("A reason is required")
        if (self.action == "disposition") != bool(self.disposition) or (self.disposition and not self.run_id):
            raise ValueError("A disposition requires its reviewed run and explicit outcome")
        if self.evidence_ids and not self.run_id:
            raise ValueError("Evidence IDs require their run")
        return self


class ReportRequest(Strict):
    run_id: Identifier
    kind: Literal["template", "generative"] = "template"


class Approval(Strict):
    version: int = Field(ge=1)


class JobAccepted(Strict):
    job_id: str
    status_url: str
    case_id: str | None = None
    run_id: str | None = None
    report_id: str | None = None


class JobView(Strict):
    id: str
    kind: str
    status: Literal["QUEUED", "RUNNING", "COMPLETED", "PARTIAL", "FAILED"]
    bundle: str
    completed: int
    accepted: int
    quarantined: int
    failed: int
    attempt: int
    error: str | None
    result: dict | None
    updated_at: str
    created_at: str
    worker_status: str


class TransactionView(Strict):
    run_id: str
    case_id: str
    source: str
    source_id: str
    source_time: int
    amount: float
    mode: Mode
    bundle: str
    status: str
    case_status: str
    risk_band: str | None
    fraud_flag: bool | None
    fraud_probability: float | None
    anomaly_percentile: float | None
    risk_score: float | None
    recommendation: Disposition | None
    policy_finding: str | None


class TransactionPage(Strict):
    items: list[TransactionView]
    next_cursor: str | None


class EventView(Strict):
    event_id: str
    case_id: str
    run_id: str
    sequence: int
    parent_evidence_ids: list[str]
    agent: str
    stage: Literal["DISPATCHED", "COMPLETED", "SKIPPED", "FAILED"]
    started_at: str
    occurred_at: str
    elapsed_ms: float
    source_time: int
    input_fingerprint: str
    output_reference: str
    versions: dict[str, str | None]
    reason_code: str
    output: dict | None


class EventPage(Strict):
    items: list[EventView]


class ExplanationView(Strict):
    status: str
    bundle: str
    local: dict | None
    process: dict | None


class RunView(Strict):
    id: str
    case_id: str
    job_id: str
    ordinal: int
    bundle: str
    mode: Mode
    status: str
    risk_band: str | None
    fraud_flag: bool | None
    assessment: dict | None
    explanation_status: str
    created_at: str


def missing(message="Resource unavailable"):
    raise HTTPException(404, message)


def conflict(message):
    raise HTTPException(409, message)


@app.middleware("http")
async def request_metadata(request: Request, call_next):
    request.state.request_id = uuid4().hex
    started = time.perf_counter()
    if request.method in {"POST", "PUT", "PATCH"}:
        try:
            size = int(request.headers.get("content-length", 0))
        except ValueError:
            size = 0
        if size > 65536:
            return error_response(request, 413, "BODY_TOO_LARGE", "Request exceeds 64 KiB")
        if size == 0 and request.url.path.startswith("/api/v1") and len(await request.body()) > 65536:
            return error_response(request, 413, "BODY_TOO_LARGE", "Request exceeds 64 KiB")
    response = await call_next(request)
    response.headers["X-Request-ID"] = request.state.request_id
    if request.url.path.startswith("/api/"):
        LOG.info("request=%s method=%s path=%s status=%s elapsed_ms=%.1f", request.state.request_id,
                 request.method, request.url.path, response.status_code, (time.perf_counter()-started)*1000)
    return response


def error_response(request, status, code, message, fields=None):
    return JSONResponse(status_code=status, content={"code": code, "message": message,
        "request_id": request.state.request_id, "field_errors": fields or []})


@app.exception_handler(HTTPException)
def http_error(request, error):
    codes = {401:"UNAUTHENTICATED",403:"FORBIDDEN",404:"NOT_FOUND",409:"CONFLICT",422:"INVALID_REQUEST",503:"UNAVAILABLE"}
    return error_response(request, error.status_code, codes.get(error.status_code, "REQUEST_FAILED"), str(error.detail))


@app.exception_handler(RequestValidationError)
def validation_error(request, error):
    return error_response(request, 422, "VALIDATION_FAILED", "Check the submitted fields",
                          [{"field": ".".join(map(str, item["loc"])), "code": item["type"]} for item in error.errors()])


@app.exception_handler(SQLAlchemyError)
def database_error(request, error):
    LOG.error("request=%s event=database_error type=%s", request.state.request_id, type(error).__name__)
    return error_response(request, 503, "DATABASE_UNAVAILABLE", "The case store is temporarily unavailable")


def password_hash(password, salt=None):
    salt = salt or secrets.token_hex(16)
    return salt + "$" + hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), 600_000).hex()


def seed_users(password):
    if len(password) < 12:
        raise ValueError("Demo password must contain at least 12 characters")
    with engine.begin() as conn:
        for username, role in DEMO_ACCOUNTS.items():
            conn.execute(pg_insert(users).values(username=username, role=role, password=password_hash(password))
                         .on_conflict_do_nothing(index_elements=["username"]))


def token_hash(token):
    return hashlib.sha256(token.encode()).hexdigest()


def actor(request: Request):
    token = request.cookies.get(COOKIE)
    if not token or len(token) > 100:
        raise HTTPException(401, "Sign in to continue")
    with engine.connect() as conn:
        user = conn.execute(select(users.c.username, users.c.role, sessions.c.csrf).select_from(
            sessions.join(users, users.c.username == sessions.c.username)).where(
            sessions.c.token == token_hash(token), sessions.c.expires_at > utcnow())).mappings().first()
    if user is None:
        raise HTTPException(401, "Session expired")
    if request.method not in {"GET", "HEAD", "OPTIONS"} and not hmac.compare_digest(user["csrf"], request.headers.get("X-CSRF-Token", "")):
        raise HTTPException(403, "Invalid CSRF token")
    return dict(user)


def allowed(user, roles):
    if user["role"] not in roles:
        raise HTTPException(403, "This action requires a different role")


def identity(user):
    role = user["role"]
    permissions = ["read"]
    if role == "operator":
        permissions += ["replay", "score"]
    if role in MUTATIONS:
        permissions += ["report", "review", "explain"]
    if role == "reviewer":
        permissions += ["approve", "disposition"]
    if role in {"reviewer", "auditor"}:
        permissions += ["export"]
    return Identity(**user, permissions=permissions)


@router.post("/auth/session", response_model=Identity)
def sign_in(body: Credentials, response: Response):
    with engine.begin() as conn:
        user = conn.execute(select(users).where(users.c.username == body.username)).mappings().first()
        stored = user["password"] if user else "00000000000000000000000000000000$" + "0"*64
        valid = hmac.compare_digest(stored, password_hash(body.password, stored.split("$", 1)[0]))
        if not valid or user is None:
            raise HTTPException(401, "Invalid username or password")
        token, csrf = secrets.token_urlsafe(32), secrets.token_urlsafe(32)
        conn.execute(insert(sessions).values(token=token_hash(token), csrf=csrf, username=body.username,
                                             expires_at=utcnow()+timedelta(hours=8)))
    response.set_cookie(COOKIE, token, httponly=True, samesite="strict", max_age=28800,
                        secure=os.getenv("FRAUD_HTTPS") == "1", path="/")
    return identity({"username": body.username, "role": user["role"], "csrf": csrf})


@router.delete("/auth/session", status_code=204)
def sign_out(request: Request, user=Depends(actor)):
    with engine.begin() as conn:
        conn.execute(sessions.delete().where(sessions.c.token == token_hash(request.cookies[COOKIE])))
    response = Response(status_code=204)
    response.delete_cookie(COOKIE)
    return response


@router.get("/auth/me", response_model=Identity)
def me(user=Depends(actor)):
    return identity(user)


@router.get("/health/live")
def live():
    return {"status": "live"}


def model_readiness(conn, bundle=MODEL_VERSION):
    row = conn.execute(select(workers).where(workers.c.bundle == bundle)).mappings().first()
    if row is None or row["updated_at"] < utcnow()-timedelta(seconds=45):
        return "WORKER_UNAVAILABLE"
    return row["detail"] or row["status"]


@router.get("/health/ready")
def ready():
    with engine.connect() as conn:
        status = model_readiness(conn)
    if status != "READY":
        raise HTTPException(503, status)
    return {"status": "ready", "model_bundle": MODEL_VERSION}


def execute_once(user, route, key, body, operation):
    digest = content_hash(body)
    with engine.begin() as conn:
        inserted = conn.execute(pg_insert(mutations).values(actor=user["username"], route=route, key=key,
            fingerprint=digest, created_at=utcnow()).on_conflict_do_nothing().returning(mutations.c.key)).scalar()
        if inserted is None:
            prior = conn.execute(select(mutations).where(mutations.c.actor == user["username"],
                mutations.c.route == route, mutations.c.key == key)).mappings().one()
            if prior["fingerprint"] != digest:
                conflict("This idempotency key was used with a different request")
            return prior["result"]
        result = operation(conn)
        conn.execute(update(mutations).where(mutations.c.actor == user["username"], mutations.c.route == route,
                     mutations.c.key == key).values(result=result))
        return result


def require_worker(conn, bundle=MODEL_VERSION):
    readiness = model_readiness(conn, bundle)
    if readiness != "READY":
        raise HTTPException(503, readiness)


def accepted(job, **values):
    return {"job_id": job, "status_url": f"/api/v1/jobs/{job}", **values}


@router.post("/transactions", response_model=JobAccepted, status_code=202)
def submit(body: Submission, key: Idempotency, user=Depends(actor)):
    allowed(user, {"operator"})
    values = body.model_dump(exclude_none=True)
    snapshot = {name: value for name, value in values.items() if name not in {"source_id", "feature_schema", "mode"}}
    snapshot["identity_present"] = values.get("identity_present",
         any(name in values for name in IDENTITY_NUMERIC + IDENTITY_CATEGORY))
    def operation(conn):
        require_worker(conn)
        job = new_job(conn, "score", {}, MODEL_VERSION, user["username"])
        try:
            case_id, run_id = new_run(conn, "simulated", body.source_id, snapshot, body.mode, MODEL_VERSION, job, 1)
        except ValueError:
            conflict("Source ID already identifies a different immutable transaction")
        conn.execute(update(jobs).where(jobs.c.id == job).values(body={"case_id": case_id, "run_id": run_id}))
        return accepted(job, case_id=case_id, run_id=run_id)
    return execute_once(user, "transactions", key, values, operation)


@router.post("/replays", response_model=JobAccepted, status_code=202)
def replay(body: Replay, key: Idempotency, user=Depends(actor)):
    allowed(user, {"operator"})
    values = body.model_dump()
    def operation(conn):
        require_worker(conn)
        return accepted(new_job(conn, "replay", values, MODEL_VERSION, user["username"]))
    return execute_once(user, "replays", key, values, operation)


def as_json_row(row, exclude=()):
    return {key: value.isoformat() if hasattr(value, "isoformat") else value
            for key, value in row.items() if key not in exclude}


@router.get("/jobs/{job_id}", response_model=JobView)
def job_status(job_id: Identifier, user=Depends(actor)):
    with engine.connect() as conn:
        row = conn.execute(select(jobs).where(jobs.c.id == job_id)).mappings().first()
        if row is None:
            missing("Job not found")
        worker = model_readiness(conn, row["bundle"])
        visible = ("id","kind","status","bundle","completed","quarantined","failed","attempt","error",
                   "result","updated_at","created_at")
        return {key: as_json_row(row)[key] for key in visible} | {
            "accepted": row["body"].get("limit") if row["kind"] == "replay" and row["status"] in {"QUEUED","RUNNING"}
                else row["completed"] if row["kind"] == "replay" else 1, "worker_status": worker}


listing = runs.join(cases, runs.c.case_id == cases.c.id).join(transactions, cases.c.transaction_id == transactions.c.id)


class ListingFilters(BaseModel):
    source: Literal["train", "test", "simulated"] | None = None
    mode: Mode | None = None
    risk_band: Literal["low", "medium", "high", "incomplete"] | None = None
    fraud_flag: bool | None = None
    case_status: Literal["NEW", "MONITORED", "OPEN", "CLAIMED", "ESCALATED", "RESOLVED"] | None = None
    job_id: Identifier | None = None
    time_from: int | None = Field(default=None, ge=0)
    time_to: int | None = Field(default=None, ge=0)

    def conditions(self):
        fields = ((transactions.c.source, self.source), (runs.c.mode, self.mode), (runs.c.risk_band, self.risk_band),
                  (runs.c.fraud_flag, self.fraud_flag), (cases.c.status, self.case_status), (runs.c.job_id, self.job_id))
        result = [column == value for column, value in fields if value is not None]
        if self.time_from is not None:
            result.append(transactions.c.source_time >= self.time_from)
        if self.time_to is not None:
            result.append(transactions.c.source_time <= self.time_to)
        return result


def cursor_encode(position, run_id):
    return base64.urlsafe_b64encode(f"{position}:{run_id}".encode()).decode()


def cursor_decode(value, parse_position):
    try:
        position, run_id = base64.urlsafe_b64decode(value.encode()).decode().rsplit(":", 1)
        return parse_position(position), run_id
    except (ValueError, UnicodeError):
        raise HTTPException(422, "Invalid pagination cursor")


def summary_item(row):
    assessment = row["assessment"] or {}
    return {"run_id": row["id"], "case_id": row["case_id"], "source": row["source"], "source_id": row["source_id"],
        "source_time": row["source_time"], "amount": row["snapshot"][AMOUNT], "mode": row["mode"], "bundle": row["bundle"],
        "status": row["status"], "case_status": row["case_status"], "risk_band": row["risk_band"],
        "fraud_flag": row["fraud_flag"], "fraud_probability": (assessment.get("fraud") or {}).get("probability"),
        "anomaly_percentile": (assessment.get("anomaly") or {}).get("percentile"), "risk_score": (assessment.get("risk") or {}).get("score"),
        "recommendation": assessment.get("recommendation"), "policy_finding": next((rule["id"] for rule in sorted(
          assessment.get("rules", []), key=lambda rule: {"critical":0,"high":1,"medium":2}.get(rule["severity"],3))
          if rule["status"] in {"WARN","FAIL","UNKNOWN","ERROR"}), None)}


@router.get("/transactions", response_model=TransactionPage)
def list_transactions(filters: Annotated[ListingFilters, Depends()],
                      page_size: Annotated[int, Query(ge=1,le=100)]=30,
                      cursor: Annotated[str | None, Query(max_length=160)]=None,
                      order: Literal["dataset_time", "recent"]="dataset_time", user=Depends(actor)):
    position = runs.c.created_at if order == "recent" else transactions.c.source_time
    query = select(runs, cases.c.status.label("case_status"), transactions.c.source, transactions.c.source_id,
                   transactions.c.source_time, transactions.c.snapshot).select_from(listing).where(*filters.conditions())
    if cursor:
        cursor_position, run_id = cursor_decode(cursor, datetime.fromisoformat if order == "recent" else int)
        query = query.where(or_(position < cursor_position, and_(position == cursor_position, runs.c.id < run_id)))
    with engine.connect() as conn:
        rows = conn.execute(query.order_by(position.desc(), runs.c.id.desc()).limit(page_size+1)).mappings().all()
    more = cursor_encode(rows[page_size-1][position], rows[page_size-1]["id"]) if len(rows) > page_size else None
    return {"items": [summary_item(row) for row in rows[:page_size]], "next_cursor": more}


@router.get("/dashboard/summary")
def dashboard(filters: Annotated[ListingFilters, Query()], user=Depends(actor)):
    where = filters.conditions()
    with engine.connect() as conn:
        row = conn.execute(select(func.count().label("total"),
            func.count().filter(runs.c.status.in_(["COMPLETE","INCOMPLETE"])).label("evaluated"),
            func.count().filter(runs.c.fraud_flag.is_(True)).label("fraud_flags"),
            func.count().filter(runs.c.risk_band == "high").label("high_risk"),
            func.count().filter(runs.c.status.in_(["INCOMPLETE","FAILED"])).label("incomplete"),
        ).select_from(listing).where(*where)).mappings().one()
        open_count = conn.scalar(select(func.count()).select_from(listing.join(alerts, alerts.c.run_id == runs.c.id))
            .where(*where, cases.c.status.in_(["OPEN","CLAIMED","ESCALATED"])))
        bucket = (transactions.c.source_time - transactions.c.source_time % 86400).label("start")
        series = conn.execute(select(bucket, func.count().label("transactions"),
            func.count(alerts.c.id).label("alerts")).select_from(listing.outerjoin(alerts, alerts.c.run_id == runs.c.id))
            .where(*where).group_by(bucket).order_by(bucket)).mappings().all()
        recent = conn.execute(select(jobs.c.id, jobs.c.status, jobs.c.completed, jobs.c.body, jobs.c.created_at)
                              .where(jobs.c.kind == "replay").order_by(jobs.c.created_at.desc()).limit(20)).mappings().all()
    return {**row, "open_alerts": open_count, "as_of": utcnow().isoformat(), "series": [dict(item) for item in series],
            "replays": [as_json_row(item) for item in recent], "scope": filters.model_dump()}


@router.get("/alerts")
def list_alerts(severity: Literal["critical","high","medium"] | None=None, status: str | None=None,
                rule: str | None=None, job_id: Identifier | None=None, limit: Annotated[int, Query(ge=1,le=100)]=50,
                user=Depends(actor)):
    query = select(alerts, cases.c.status.label("case_status"), transactions.c.source_id).select_from(
        listing.join(alerts, alerts.c.run_id == runs.c.id))
    if severity:
        query = query.where(alerts.c.severity == severity)
    if status:
        query = query.where(cases.c.status == status)
    if rule:
        query = query.where(alerts.c.findings.op("->")("rules").op("?")(rule))
    if job_id:
        query = query.where(runs.c.job_id == job_id)
    with engine.connect() as conn:
        return {"items":[as_json_row(row) for row in conn.execute(query.order_by(alerts.c.created_at.desc(), alerts.c.id.desc())
                                                                      .limit(limit)).mappings()]}


def get_case(conn, case_id):
    row = conn.execute(select(cases, transactions.c.source, transactions.c.source_id, transactions.c.source_time,
        transactions.c.snapshot).select_from(cases.join(transactions, cases.c.transaction_id == transactions.c.id))
        .where(cases.c.id == case_id)).mappings().first()
    if row is None:
        missing("Case not found")
    data = as_json_row(row, ("snapshot",))
    data["transaction"] = {"amount": row["snapshot"][AMOUNT], "product": row["snapshot"]["ProductCD"],
                           "identity_present": row["snapshot"].get("identity_present", False),
                           "synthetic": row["source"] == "simulated",
                           "device_info": row["snapshot"].get("DeviceInfo")}
    return data


def get_run(conn, case_id, run_id):
    row = conn.execute(select(runs).where(runs.c.case_id == case_id, runs.c.id == run_id)).mappings().first()
    if row is None:
        missing("Case run not found")
    return dict(row)


def timeline(conn, run_id):
    return list(conn.scalars(select(events.c.entry).where(events.c.run_id == run_id).order_by(events.c.sequence)))


@router.get("/cases/{case_id}")
def case_detail(case_id: Identifier, user=Depends(actor)):
    with engine.connect() as conn:
        data = get_case(conn, case_id)
        rows = conn.execute(select(runs).where(runs.c.case_id == case_id).order_by(runs.c.created_at.desc())).mappings()
        data["runs"] = [as_json_row(row, ("assessment","explanation")) for row in rows]
        data["reviews"] = [as_json_row(row) for row in conn.execute(select(reviews).where(reviews.c.case_id == case_id)
                                                 .order_by(reviews.c.case_version)).mappings()]
        return data


@router.get("/cases/{case_id}/runs/{run_id}", response_model=RunView)
def run_detail(case_id: Identifier, run_id: Identifier, user=Depends(actor)):
    with engine.connect() as conn:
        result = as_json_row(get_run(conn, case_id, run_id), ("explanation",))
    assessment = result["assessment"]
    if assessment is not None and "short_explanation" not in assessment:
        result["assessment"] = {**assessment, "short_explanation": evidence_summary(assessment)}
    return result


@router.get("/cases/{case_id}/runs/{run_id}/events", response_model=EventPage)
def audit_events(case_id: Identifier, run_id: Identifier, user=Depends(actor)):
    with engine.connect() as conn:
        get_run(conn, case_id, run_id)
        return {"items": timeline(conn, run_id)}


@router.get("/cases/{case_id}/runs/{run_id}/explanations", response_model=ExplanationView)
def explanations(case_id: Identifier, run_id: Identifier, user=Depends(actor)):
    with engine.connect() as conn:
        row = get_run(conn, case_id, run_id)
        return {"status": row["explanation_status"], "bundle": row["bundle"], "local": row["explanation"],
                "process": {key: row["assessment"][key] for key in ("risk","routing","rules","reasons","decision_rule")}
                           if row["assessment"] else None}


@router.post("/cases/{case_id}/runs/{run_id}/explanations", status_code=202, response_model=JobAccepted)
def new_explanation(case_id: Identifier, run_id: Identifier, key: Idempotency, user=Depends(actor)):
    allowed(user, MUTATIONS)
    def operation(conn):
        get_run(conn, case_id, run_id)
        _, run, _ = load_run_context(conn, case_id, run_id)
        if not run["assessment"] or not run["assessment"]["fraud"]:
            conflict("Scoring evidence is required")
        existing = conn.scalar(select(jobs.c.id).where(jobs.c.kind == "explanation",
            jobs.c.body["run_id"].as_string() == run_id, jobs.c.status.in_(["QUEUED","RUNNING","COMPLETED"])).limit(1))
        if existing:
            return accepted(existing, case_id=case_id, run_id=run_id)
        require_worker(conn, run["bundle"])
        job = new_job(conn, "explanation", {"case_id":case_id, "run_id":run_id}, run["bundle"], user["username"])
        conn.execute(update(runs).where(runs.c.id == run_id).values(explanation_status="PENDING"))
        return accepted(job, case_id=case_id, run_id=run_id)
    return execute_once(user, f"explanations/{run_id}", key, {}, operation)


@router.post("/cases/{case_id}/reviews")
def review_case(case_id: Identifier, body: Review, key: Idempotency, user=Depends(actor)):
    allowed(user, {"reviewer"} if body.action == "disposition" else MUTATIONS)
    def operation(conn):
        case = conn.execute(select(cases).where(cases.c.id == case_id).with_for_update()).mappings().first()
        if case is None:
            missing("Case not found")
        if case["version"] != body.case_version:
            conflict("Case changed. Refresh before recording this review.")
        if case["status"] == "RESOLVED" and body.action not in {"note","escalate"}:
            conflict("Escalate the resolved case before changing its disposition")
        run = get_run(conn, case_id, body.run_id) if body.run_id else None
        if body.disposition and (not run["assessment"] or run["status"] not in {"COMPLETE","INCOMPLETE"}):
            conflict("The selected run has no completed recommendation")
        if body.evidence_ids and not set(body.evidence_ids).issubset({entry["event_id"] for entry in timeline(conn, body.run_id)}):
            raise HTTPException(422, "Evidence does not belong to the selected run")
        changes = {"version": case["version"]+1}
        if body.action == "claim":
            if case["assignee"] and case["assignee"] != user["username"]:
                conflict("Another investigator has claimed this case")
            changes.update(status="CLAIMED", assignee=user["username"])
        if body.action == "escalate":
            changes["status"] = "ESCALATED"
            changes["disposition"] = None
        if body.action == "disposition":
            changes.update(status="RESOLVED", disposition=body.disposition)
        conn.execute(update(cases).where(cases.c.id == case_id).values(**changes))
        review_id = str(uuid4())
        conn.execute(insert(reviews).values(id=review_id, case_id=case_id, case_version=changes["version"],
             actor=user["username"], created_at=utcnow(), **body.model_dump(exclude={"case_version"})))
        if run is None:
            latest = conn.scalar(select(runs.c.id).where(runs.c.case_id == case_id).order_by(runs.c.created_at.desc()).limit(1))
            run = get_run(conn, case_id, latest)
        _, _, transaction = load_run_context(conn, case_id, run["id"])
        append_event(conn, case, run, transaction, "human_review", "COMPLETED", body.action,
                     {"review_id": review_id, "actor": user["username"], "disposition":body.disposition,
                      "reason":body.reason, "case_version":changes["version"]}, body.evidence_ids or None)
        return get_case(conn, case_id)
    return execute_once(user, f"reviews/{case_id}", key, body.model_dump(), operation)


@router.get("/cases/{case_id}/reports")
def case_reports(case_id: Identifier, user=Depends(actor)):
    with engine.connect() as conn:
        get_case(conn, case_id)
        data = conn.execute(select(reports).where(reports.c.case_id == case_id).order_by(reports.c.version.desc())).mappings()
        return {"items":[as_json_row(row, ("packet","content")) for row in data]}


@router.post("/cases/{case_id}/reports", status_code=202, response_model=JobAccepted)
def create_report(case_id: Identifier, body: ReportRequest, key: Idempotency, user=Depends(actor)):
    allowed(user, MUTATIONS)
    def operation(conn):
        get_run(conn, case_id, body.run_id)
        case, run, _ = load_run_context(conn, case_id, body.run_id)
        if not run["assessment"]:
            conflict("The selected run has no decision evidence")
        require_worker(conn, run["bundle"])
        history = [as_json_row(row) for row in conn.execute(select(reviews).where(reviews.c.case_id == case_id,
                 or_(reviews.c.run_id == body.run_id, reviews.c.run_id.is_(None))).order_by(reviews.c.case_version)).mappings()]
        packet = packet_for(case, run, timeline(conn, run["id"]), history)
        report_id = str(uuid4())
        version = (conn.scalar(select(func.max(reports.c.version)).where(reports.c.case_id == case_id)) or 0) + 1
        conn.execute(insert(reports).values(id=report_id, case_id=case_id, run_id=run["id"], version=version,
                     kind=body.kind, status="PENDING", packet=packet, created_at=utcnow()))
        return accepted(new_job(conn, "report", {"report_id":report_id}, run["bundle"], user["username"]),
                        report_id=report_id, case_id=case_id, run_id=run["id"])
    return execute_once(user, f"reports/{case_id}", key, body.model_dump(), operation)


def get_report(conn, report_id):
    row = conn.execute(select(reports).where(reports.c.id == report_id)).mappings().first()
    if row is None:
        missing("Report not found")
    return dict(row)


@router.get("/reports/{report_id}")
def report_detail(report_id: Identifier, user=Depends(actor)):
    with engine.connect() as conn:
        return as_json_row(get_report(conn, report_id))


@router.post("/reports/{report_id}/approvals")
def approve_report(report_id: Identifier, body: Approval, key: Idempotency, user=Depends(actor)):
    allowed(user, {"reviewer"})
    def operation(conn):
        data = get_report(conn, report_id)
        case, run, transaction = load_run_context(conn, data["case_id"], data["run_id"])
        locked = conn.execute(select(reports).where(reports.c.id == report_id).with_for_update()).mappings().one()
        if locked["version"] != body.version or locked["status"] != "READY":
            conflict("Only the specified ready report version can be approved")
        if locked["packet"]["case_version"] != case["version"]:
            conflict("Case changed after draft creation. Generate a new report version.")
        if run["assessment"]["review_required"] and not any(row["action"] == "disposition" for row in locked["packet"]["human_reviews"]):
            conflict("Record a disposition for this run before approving its report")
        conn.execute(update(reports).where(reports.c.id == report_id).values(
            status="APPROVED", approved_at=utcnow(), approved_by=user["username"]))
        append_event(conn, case, run, transaction, "reporting", "COMPLETED", "report_approved",
                     {"report_id":report_id, "version":body.version, "actor":user["username"]})
        return as_json_row(get_report(conn, report_id), ("packet","content"))
    return execute_once(user, f"approvals/{report_id}", key, body.model_dump(), operation)


@router.get("/reports/{report_id}/export", responses={200: {"content": {"application/pdf": {}, "application/json": {}}}})
def export_report(report_id: Identifier, format: Literal["pdf","json"]="pdf", user=Depends(actor)):
    allowed(user, {"reviewer","auditor"})
    with engine.connect() as conn:
        data = get_report(conn, report_id)
        if data["status"] != "APPROVED":
            conflict("Only approved reports can be exported")
        headers = {"Content-Disposition":f'attachment; filename="investigation-{report_id}.{format}"'}
        if format == "pdf":
            return Response(pdf_report(data), media_type="application/pdf", headers=headers)
        return JSONResponse(as_json_row(data), headers=headers)


@router.get("/models")
def list_models(user=Depends(actor)):
    return {"active":MODEL_VERSION, "items":[read_json(path/"manifest.json") for path in sorted(BUNDLE_ROOT.glob("v*"))
            if VERSION_PATTERN.fullmatch(path.name) and (path/"manifest.json").is_file()]}


@router.get("/models/{model_version}/interpretability")
def model_interpretability(model_version: Annotated[str, StringConstraints(pattern=r"^v[0-9]{3,}$")], user=Depends(actor)):
    path = EVALUATION_ROOT / model_version / "interpretability.json"
    if not path.is_file():
        missing("Interpretability has not been computed for this bundle")
    return read_json(path)


@router.get("/evaluations")
def list_evaluations(user=Depends(actor)):
    reports = []
    for path in sorted(EVALUATION_ROOT.glob("v*/report.json")):
        data = read_json(path)
        reports.append({key:data[key] for key in ("bundle","profile","rows","evaluated_at")})
    research = []

    def add_research(name, windows, point, average_precision, target):
        fit, _, _, holdout = windows
        research.append({"name": name, "fit": fit, "holdout": holdout, "target": target,
                         "average_precision": average_precision, "precision": point["precision"],
                         "recall": point["recall"], "accuracy": point.get("accuracy"),
                         "threshold": point["threshold"], "meets_both": point["meets_both"]})

    for filename, label in (
        ("precision-recall-tuned-study.json", "Tuned ensemble"),
        ("precision-recall-larger-fit-study.json", "Earlier larger-fit ensemble"),
    ):
        path = EVALUATION_ROOT / filename
        if not path.is_file():
            continue
        study = read_json(path)
        outcome = study["candidate"]
        add_research(label, study["window_counts"], outcome["holdout_frozen_threshold"],
                     outcome["holdout_threshold_sweep"]["average_precision"],
                     study["target"]["precision_strictly_greater_than"])
    individual_path = EVALUATION_ROOT / "individual-model-study.json"
    if individual_path.is_file():
        study = read_json(individual_path)
        for name, label in (("logistic_regression", "Tuned Logistic Regression"), ("random_forest", "Tuned Random Forest"),
                            ("xgboost", "Tuned XGBoost"), ("isolation_forest", "Tuned Isolation Forest")):
            point = study["models"][name]["holdout_frozen_threshold"]
            add_research(label, study["window_counts"], point, point["average_precision"], study["target"])
    return {"items": reports, "research": research}


@router.get("/evaluations/{evaluation_id}")
def evaluation_detail(evaluation_id: Annotated[str, StringConstraints(pattern=r"^v[0-9]{3,}$")], user=Depends(actor)):
    path = EVALUATION_ROOT / evaluation_id / "report.json"
    if not path.is_file():
        missing("Evaluation has not been run")
    report = read_json(path)
    # Historical evaluation artifacts still contain this former comparison row.
    report["models"].pop("prevalence_baseline", None)
    return report


app.include_router(router)
