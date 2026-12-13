import os
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from io import BytesIO
from uuid import uuid4

import pandas as pd
import pytest
from fastapi.testclient import TestClient
from pypdf import PdfReader
from sqlalchemy import delete, select, update
from sqlalchemy.exc import DBAPIError

from fraud_system.api import app, seed_users
from fraud_system.config import ARTIFACTS
from fraud_system.data import record
from fraud_system.db import engine, events, jobs, reviews, runs
from fraud_system.learning import Bundle, inspect_bundle
from fraud_system.reporting import validate_draft
from fraud_system.worker import Worker, new_job, new_run
from fraud_system.workflow import utcnow

PASSWORD = os.getenv("FRAUD_TEST_PASSWORD", "fraud-isolated-test")
pytestmark = pytest.mark.skipif(os.getenv("FRAUD_RUN_INTEGRATION") != "1", reason="Use an isolated PostgreSQL integration database")


@pytest.fixture(autouse=True)
def disable_foundry_for_integration(monkeypatch):
    monkeypatch.setattr("fraud_system.worker.foundry_settings", lambda: None)


@pytest.fixture(scope="module")
def worker():
    assert "test" in engine.url.database, "An isolated PostgreSQL test database is required"
    seed_users(PASSWORD)
    return Worker()


@pytest.fixture()
def clients(worker):
    with TestClient(app) as operator, TestClient(app) as reviewer, TestClient(app) as auditor:
        for client, username in ((operator,"user"),(reviewer,"reviewer"),(auditor,"auditor")):
            logged = client.post("/api/v1/auth/session",json={"username":username,"password":PASSWORD})
            assert logged.status_code == 200, logged.text
            client.headers["X-CSRF-Token"] = logged.json()["csrf"]
        yield operator, reviewer, auditor


def require(response, status):
    assert response.status_code == status, response.text
    return response.json()


def post(client, path, data, key=None, status=202):
    return require(client.post("/api/v1"+path,json=data,headers={"Idempotency-Key":key or str(uuid4())}), status)


def drain(worker, client, job):
    for _ in range(100):
        status = require(client.get(job["status_url"]),200)
        if status["status"] not in {"QUEUED","RUNNING"}:
            assert status["status"] == "COMPLETED", status
            return
        assert worker.run_one()
    pytest.fail("Job did not finish")


def test_model_parity_and_validated_end_to_end(worker, clients):
    operator, reviewer, auditor = clients
    assert operator.get("/api/v1/health/ready").status_code == 200
    data = {"source_id":str(uuid4()),"TransactionDT":18500000,"TransactionAmt":1000,"ProductCD":"W",
            "card1":111,"addr1":222,"synthetic":True,"synthetic_watchlist_match":True}
    key = str(uuid4())
    result = post(operator,"/transactions",data,key)
    assert post(operator,"/transactions",data,key)==result
    post(operator,"/transactions",{**data,"TransactionAmt":1030},key,status=409)
    drain(worker,operator,result)
    scope = {"job_id": result["job_id"]}
    matching = require(operator.get("/api/v1/alerts", params={**scope, "rule": "HIGH_AMOUNT"}), 200)
    assert [item["run_id"] for item in matching["items"]] == [result["run_id"]]
    missing = require(operator.get("/api/v1/alerts", params={**scope, "rule": "HIGH_AMOUN"}), 200)
    assert missing["items"] == []
    url = f"/api/v1/cases/{result['case_id']}"
    run_url = f"{url}/runs/{result['run_id']}"
    case = require(reviewer.get(url),200)
    run = require(reviewer.get(run_url),200)
    assessment = run["assessment"]
    assert assessment["recommendation"]=="RECOMMEND_BLOCK"
    assert not assessment["monitoring"]["identity_present"]
    assert next(item for item in assessment["rules"] if item["id"]=="RAPID_REPEAT")["status"]=="UNKNOWN"
    t = {key:value for key,value in data.items() if key!="source_id"} | {"identity_present":False}
    assert abs(float(worker.bundle.predict_frame(pd.DataFrame([t]))[1][0])-assessment["fraud"]["probability"]) < 1e-10
    explanation = post(reviewer,run_url.removeprefix("/api/v1")+"/explanations",{})
    drain(worker,reviewer,explanation)
    local = require(reviewer.get(run_url+"/explanations"),200)["local"]
    assert local["bundle"]==assessment["bundle"] and len(local["models"])==3
    assert max(m["additivity_error"] for m in local["models"].values()) < .004
    evidence = require(reviewer.get(run_url+"/events"),200)["items"]
    assert len({event["event_id"] for event in evidence})==len(evidence)
    body = {"case_version":case["version"],"action":"disposition","run_id":result["run_id"],
            "reason":"Reviewed simulated policy findings.","disposition":"RECOMMEND_BLOCK","evidence_ids":[evidence[-1]["event_id"]]}
    with ThreadPoolExecutor(max_workers=2) as threads:
        responses = list(threads.map(lambda _: reviewer.post(url+"/reviews",json=body,headers={"Idempotency-Key":str(uuid4())}),range(2)))
    assert sorted(response.status_code for response in responses)==[200,409]
    for statement in (
        delete(events).where(events.c.run_id == result["run_id"]),
        update(reviews).where(reviews.c.case_id == result["case_id"]).values(reason="Changed"),
    ):
        with pytest.raises(DBAPIError, match="Audit records are append-only"), engine.begin() as conn:
            conn.execute(statement)
    report = post(reviewer,url.removeprefix("/api/v1")+"/reports",{"run_id":result["run_id"],"kind":"generative"})
    drain(worker,reviewer,report)
    rurl = f"/api/v1/reports/{report['report_id']}"
    draft = require(reviewer.get(rurl),200)
    assert draft["validation"]["status"] in {"VALIDATED","FALLBACK"}
    post(reviewer,rurl.removeprefix("/api/v1")+"/approvals",{"version":draft["version"]},status=200)
    json_export = require(auditor.get(rurl+"/export?format=json"),200)
    assert json_export["status"]=="APPROVED" and len(json_export["packet"]["human_reviews"])==1
    pdf_export = auditor.get(rurl+"/export?format=pdf")
    assert pdf_export.status_code==200
    assert "Investigation report" in PdfReader(BytesIO(pdf_export.content)).pages[0].extract_text()
    (ARTIFACTS/"verification").mkdir(parents=True,exist_ok=True)
    (ARTIFACTS/"verification"/"approved-report.pdf").write_bytes(pdf_export.content)


def test_replay_queries_and_permissions(worker,clients):
    operator, reviewer, auditor = clients
    denied = auditor.post("/api/v1/replays",json={},headers={"Idempotency-Key":str(uuid4())})
    assert denied.status_code==403
    replay = post(operator,"/replays",{"dataset":"ieee-cis","split":"test","limit":8,"mode":"adaptive"})
    drain(worker,operator,replay)
    scope = {"job_id":replay["job_id"]}
    summary = require(operator.get("/api/v1/dashboard/summary",params=scope),200)
    assert summary["total"]==8
    first = require(operator.get("/api/v1/transactions",params={**scope,"page_size":4}),200)
    assert len(first["items"])==4 and first["next_cursor"]
    next_page = require(operator.get("/api/v1/transactions",params={**scope,"page_size":4,"cursor":first["next_cursor"]}),200)
    assert len(next_page["items"])==4 and not next_page["next_cursor"]
    assert not {item["run_id"] for item in first["items"]}&{item["run_id"] for item in next_page["items"]}
    alerts = require(operator.get("/api/v1/alerts",params={**scope,"rule":"HIGH_AMOUNT"}),200)
    assert all("HIGH_AMOUNT" in item["findings"]["rules"] for item in alerts["items"])


def test_retry_claim_and_invalid_bundle(worker,clients):
    operator, _, _ = clients
    submitted = post(operator,"/transactions",{"source_id":str(uuid4()),"TransactionDT":1,"TransactionAmt":21,"ProductCD":"W",
                                                "synthetic":False})
    while True:
        job = worker.claim()
        if job["id"]==submitted["job_id"]:
            break
        {"score":worker.score,"explanation":worker.explanation,"report":worker.report}[job["kind"]](job)
    with engine.begin() as conn:
        conn.execute(update(jobs).where(jobs.c.id==job["id"]).values(lease_until=utcnow()-timedelta(seconds=1)))
    drain(worker,operator,submitted)
    status = require(operator.get(submitted["status_url"]),200)
    assert status["attempt"]==2
    with engine.connect() as conn:
        assert len(list(conn.scalars(select(runs.c.id).where(runs.c.job_id==job["id"]))))==1
    with engine.begin() as conn:
        invalid_job = new_job(conn,"replay",{},"v999","operator")
    with pytest.raises(ValueError):
        Worker("v999")
    assert require(operator.get(f"/api/v1/jobs/{invalid_job}"),200)["error"]=="MODEL_BUNDLE_INVALID"


def test_bundle_checksum_and_evidence_validation(worker, tmp_path):
    import shutil
    shutil.copytree(worker.bundle.path,tmp_path/worker.version)
    with (tmp_path/worker.version/"scoring.json").open("a",encoding="utf-8") as stream:
        stream.write(" ")
    with pytest.raises(ValueError,match="checksum"):
        inspect_bundle(worker.version,tmp_path)
    section = {"title":"Decision","text":"Review","evidence_ids":["evidence"]}
    assert validate_draft({"sections":[section]},{"sections":[section]})==[section]
    with pytest.raises(ValueError,match="Unsupported"):
        validate_draft({"sections":[{**section,"text":"Approve"}]},{"sections":[section]})


def test_adaptive_checks_and_mandatory_boundary(worker):
    from fraud_system.policy import AnomalySignal, FraudSignal, assess_risk, evaluate_rules

    policy = worker.bundle.scoring["policy"]
    fraud = FraudSignal(.001,.5,.01,{})
    anomaly = AnomalySignal(-.45,.91,.97)
    low_value = {"TransactionAmt":40}
    risk = assess_risk(low_value,fraud,anomaly,None,policy)
    adaptive = evaluate_rules(low_value,fraud,anomaly,risk,None,"adaptive",policy)
    complete = evaluate_rules(low_value,fraud,anomaly,risk,None,"always-run",policy)
    finding = lambda result, name: next(rule["status"] for rule in result["rules"] if rule["id"]==name)
    assert finding(adaptive,"UNUSUAL_PATTERN")=="SKIPPED_BY_POLICY"
    assert finding(complete,"UNUSUAL_PATTERN")=="WARN"
    at_boundary = {"TransactionAmt":1000}
    risk = assess_risk(at_boundary,fraud,anomaly,None,policy)
    adaptive = evaluate_rules(at_boundary,fraud,anomaly,risk,None,"adaptive",policy)
    assert finding(adaptive,"HIGH_AMOUNT")=="WARN"
    assert adaptive["routing"]=="full" and adaptive["review_required"]
