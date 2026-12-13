"""Capture the original interface with a disposable PostgreSQL test case."""

import json
import os
import subprocess
import sys
from pathlib import Path
from threading import Thread
from uuid import uuid4

import psycopg
from psycopg import sql

ROOT = Path.cwd()
BUILD = ROOT / "artifacts" / "chapter4-build"
DB = "fraud_test_chapter4_" + uuid4().hex[:10]
ORIGIN = "http://127.0.0.1:8013"
PASSWORD = uuid4().hex


def capture():
    import uvicorn
    from fastapi.responses import FileResponse
    from fastapi.staticfiles import StaticFiles
    from fastapi.testclient import TestClient
    from fraud_system.api import app, seed_users
    import fraud_system.worker as workers

    workers.foundry_settings = lambda: None
    seed_users(PASSWORD)
    worker = workers.Worker("v007")
    with TestClient(app) as operator, TestClient(app) as reviewer:
        for user, client in (("operator", operator), ("reviewer", reviewer)):
            reply = client.post("/api/v1/auth/session", json={"username": user, "password": PASSWORD})
            reply.raise_for_status()
            client.headers.update({"X-CSRF-Token": reply.json()["csrf"]})

        def post(client, url, body):
            response = client.post("/api/v1/" + url, json=body, headers={"Idempotency-Key": str(uuid4())})
            response.raise_for_status()
            return response.json()

        case = post(operator, "transactions", {
            "source_id": "chapter-4-fixture", "TransactionDT": 18_500_000, "TransactionAmt": 1000,
            "ProductCD": "W", "card1": 111, "addr1": 222, "synthetic": True, "synthetic_watchlist_match": True,
            "mode": "always-run"
        })
        while worker.run_one():
            pass
        base = f"cases/{case['case_id']}"
        run_url = f"{base}/runs/{case['run_id']}"
        post(reviewer, run_url + "/explanations", {})
        while worker.run_one():
            pass
        case_state = reviewer.get("/api/v1/" + base).json()
        events = reviewer.get("/api/v1/" + run_url + "/events").json()["items"]
        run = reviewer.get("/api/v1/" + run_url).json()
        assert run["assessment"]["bundle"] == "v007"
        assert run["assessment"]["recommendation"] == "RECOMMEND_BLOCK"
        post(reviewer, base + "/reviews", {
            "case_version": case_state["version"], "action": "disposition", "run_id": case["run_id"],
            "reason": "Reviewed the experimental amount and synthetic-match findings.",
            "disposition": "RECOMMEND_BLOCK", "evidence_ids": [events[-1]["event_id"]]
        })
        generated = post(reviewer, base + "/reports", {"run_id": case["run_id"], "kind": "generative"})
        while worker.run_one():
            pass
        report_url = "reports/" + generated["report_id"]
        draft = reviewer.get("/api/v1/" + report_url).json()
        post(reviewer, report_url + "/approvals", {"version": draft["version"]})
        export = reviewer.get("/api/v1/" + report_url + "/export?format=pdf")
        export.raise_for_status()
        (BUILD / "fixture-report.pdf").write_bytes(export.content)
        (BUILD / "fixture-result.json").write_text(json.dumps(run["assessment"], indent=2), encoding="utf-8")
        (BUILD / "case.json").write_text(json.dumps({"origin": ORIGIN, **case}), encoding="utf-8")

    dist = ROOT / "ui" / "dist"
    app.mount("/assets", StaticFiles(directory=dist / "assets"), name="chapter-assets")

    @app.get("/{route:path}")
    def frontend(route: str):
        return FileResponse(dist / "index.html")

    server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=8013, log_level="warning"))
    thread = Thread(target=server.run, daemon=True)
    thread.start()
    import time
    for _ in range(40):
        if server.started:
            break
        time.sleep(.1)
    try:
        subprocess.run(["node.exe", str(BUILD / "capture.cjs")],
                       env=os.environ | {"CHAPTER4_DEMO_PASSWORD": PASSWORD}, check=True, timeout=80)
    finally:
        server.should_exit = True
        thread.join(timeout=7)


if __name__ == "__main__":
    with psycopg.connect(host="127.0.0.1", port=55432, user="fraud", password="fraud",
                         dbname="postgres", autocommit=True) as admin:
        admin.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(DB)))
        try:
            os.environ["FRAUD_DATABASE_URL"] = f"postgresql+psycopg://fraud:fraud@127.0.0.1:55432/{DB}"
            os.environ["FRAUD_MODEL_VERSION"] = "v007"
            os.environ.pop("FRAUD_LOCAL_GENERATOR_URL", None)
            subprocess.run([sys.executable, "-m", "alembic", "upgrade", "head"], check=True)
            capture()
        finally:
            admin.execute(sql.SQL("DROP DATABASE {} WITH (FORCE)").format(sql.Identifier(DB)))
