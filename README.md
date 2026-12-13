# FraudTrace local setup

Use Python 3.12, Node.js 22 with npm, and PostgreSQL 17. Run the setup commands in Windows Command Prompt from the project root. The application uses the supplied `v007` model bundle and reads replay data from `Data`.

Download the IEEE-CIS Fraud Detection dataset separately and extract the CSV files into `Data` at the project root.

```bat
py -3.12 -m venv .venv
call .venv\Scripts\activate.bat
python -m pip install -r requirements-dev.txt
npm.cmd --prefix ui ci
```

Start PostgreSQL before running the backend. The default connection uses the `fraud` database and the `fraud` login on `127.0.0.1:5432`. The Docker Compose database service creates both:

```bat
docker compose up -d --wait db
```

For a native PostgreSQL installation, start its Windows service and create an application login and database. Open `psql` as the `postgres` administrator and run:

```sql
CREATE ROLE fraud WITH LOGIN PASSWORD 'fraud';
CREATE DATABASE fraud OWNER fraud;
```

For the portable installation under `%LOCALAPPDATA%\FraudTrace\PostgreSQL17`, the application database is already provisioned. Start PostgreSQL after a reboot with:

```bat
"%LOCALAPPDATA%\FraudTrace\PostgreSQL17\pgsql\bin\pg_ctl.exe" -D "%LOCALAPPDATA%\FraudTrace\PostgreSQL17\data" -l "%LOCALAPPDATA%\FraudTrace\PostgreSQL17\server.log" -w start
```

To use different credentials, a different port, or an existing PostgreSQL instance, set `FRAUD_DATABASE_URL` in the backend terminal before running the migration, seed command, API, and worker. Use a URL such as `postgresql+psycopg://user:password@127.0.0.1:5432/database`.

Run the migration, then seed the demo accounts once. Enter a password of at least 12 characters when prompted. The prompt hides your input.

```bat
python -m alembic upgrade head
python -m fraud_system seed-users
```

The seed command creates the `user`, `operator`, `investigator`, `reviewer`, and `auditor` accounts with the supplied password. Sign in as `user` for operator permissions. Existing accounts keep their passwords. For automated setup, supply the password through `FRAUD_DEMO_PASSWORD`.

In the first Command Prompt, run the API and worker from the project root.

```bat
call .venv\Scripts\activate.bat
start "FraudTrace Worker" /b python -m fraud_system worker
python -m uvicorn fraud_system.api:app --host 127.0.0.1 --port 8000
```

In the second Command Prompt, run the frontend from the project root.

```bat
call .venv\Scripts\activate.bat
npm.cmd --prefix ui run dev -- --port 5173 --strictPort
```

Open the [frontend](http://127.0.0.1:5173/) and sign in. The [API readiness endpoint](http://127.0.0.1:8000/api/v1/health/ready) confirms the database and worker are responding. The [API documentation](http://127.0.0.1:8000/docs) describes the request and response contracts.

Microsoft Foundry summaries are optional. The worker reads `FOUNDRY_ENDPOINT`, `FOUNDRY_DEPLOYMENT`, and `FOUNDRY_API_KEY` from its environment or the project `.env` file. To run locally without sending requests to Foundry when `.env` has credentials, set `set "FOUNDRY_ENDPOINT= "` before starting the worker.

## Agent implementation

The worker invokes the [assessment coordinator](fraud_system/agents/coordinator_agent.py), which runs these agent modules through the LangGraph workflow.

- [Monitoring](fraud_system/agents/monitoring_agent.py) prepares the transaction feature snapshot.
- [Fraud detection](fraud_system/agents/fraud_detection_agent.py) scores the prepared transaction with the supervised models.
- [Anomaly detection](fraud_system/agents/anomaly_detection_agent.py) scores the transaction against the anomaly reference.
- [Business risk assessment](fraud_system/agents/risk_assessment_agent.py) calculates the risk score and band.
- [Compliance](fraud_system/agents/compliance_agent.py) applies the experimental policy and records the findings and recommendation.
- [Explainability](fraud_system/agents/explainability_agent.py) records explanation availability. The [worker](fraud_system/worker.py) runs the queued attribution and summary jobs.
- [Alerting](fraud_system/agents/alerting_agent.py) records whether the assessment requires a review alert. The worker persists the alert.

The [reporting agent](fraud_system/agents/reporting_agent.py) builds the evidence packet and drafts the report for the worker. The [report API](fraud_system/api.py) handles approval and export.

## Run the checks

```powershell
.\.venv\Scripts\python.exe -m pytest -q
npm.cmd --prefix ui run build
```

To include the integration suite, set `FRAUD_DATABASE_URL` to a separate PostgreSQL database with `test` in its name, run `python -m alembic upgrade head`, and set `FRAUD_RUN_INTEGRATION=1` before running pytest. To keep the generated test PDF separate from the supplied research evidence, point `FRAUD_ARTIFACT_DIR` at a temporary directory containing a copy of `models/v007`.

## Repeat the stratified evaluation

Use an unused bundle version to train and evaluate against the recorded stratified protocol. This requires the labelled IEEE-CIS data in `Data`.

```powershell
.\.venv\Scripts\python.exe -m fraud_system train --version v008 --enhanced --stratified-seed 43
.\.venv\Scripts\python.exe -m fraud_system evaluate --version v008
```
