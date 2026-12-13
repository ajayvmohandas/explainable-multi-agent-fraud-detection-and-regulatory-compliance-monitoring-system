# FraudTrace

Multi-Agent Payment Fraud Detection and Compliance Monitoring

A local research prototype for explainable IEEE-CIS payment fraud scoring, simulated policy checks and human case review. The project scope and acceptance criteria are in [Project_Requirement.md](Project_Requirement.md).

## Quick start

Use Python 3.12, Node 18.18+ or Node 20, and PostgreSQL 17. Run these examples in PowerShell from the project root.

```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
$python = '.\.venv\Scripts\python.exe'
& $python -m fraud_system validate-data
& $python -m fraud_system prepare --split train
```

Training publishes an immutable bundle. This workspace serves the v007 calibrated ensemble, fitted from scratch on a stratified 80/20 development and test split. Earlier bundles can still serve their recorded cases. Use an unused bundle identifier for a fresh training run.

### PostgreSQL and API

Start a local PostgreSQL database, or use Docker only for PostgreSQL.

```powershell
docker compose up -d db
$env:FRAUD_DATABASE_URL = 'postgresql+psycopg://fraud:fraud@127.0.0.1:5432/fraud'
$env:FRAUD_MODEL_VERSION = 'v007'
$demoCredential = Get-Credential -UserName operator -Message 'Choose a local demo password of at least 12 characters'
$env:FRAUD_DEMO_PASSWORD = $demoCredential.GetNetworkCredential().Password
& $python -m alembic upgrade head
& $python -m fraud_system seed-users
& $python -m uvicorn fraud_system.api:app --host 127.0.0.1 --port 8000
```

Start a separate worker terminal with the same database URL and model version.

```powershell
$env:FRAUD_DATABASE_URL = 'postgresql+psycopg://fraud:fraud@127.0.0.1:5432/fraud'
$env:FRAUD_MODEL_VERSION = 'v007'
.\.venv\Scripts\python -m fraud_system worker
```

If Docker is available, an alternative is to set the model version and demo password, run `docker compose up -d --build`, then run `docker compose exec api python -m fraud_system seed-users`. The API and worker share the trained artifacts and run in separate processes. To request an attribution or report for an older bundle, start a worker configured for that bundle version alongside the active worker.

Run the UI in a third terminal.

```powershell
Set-Location ui
npm ci
npm run dev
```

Open http://127.0.0.1:5173/ and sign in as **operator** with the password you chose. Use **Fraud Prediction** to assess an individual transaction or **Replay** to queue a short Competition test replay. Sign out and sign in as **reviewer** to record a disposition and approve a report. The **investigator** can claim, annotate and escalate cases. The **auditor** can inspect evidence and download approved reports. The same local seed password initialises these prototype accounts. API documentation is at http://127.0.0.1:8000/docs.

### Native Windows verification database

This workspace was verified with a loopback PostgreSQL 17.9 instance in the ignored `.runtime-pg/` directory. If this directory is present, you can restart that database in its own terminal and use the verified port for the API and worker. For a fresh installation use your own PostgreSQL instance or the Compose database.

```powershell
& ./.runtime-pg/package/native/bin/postgres.exe -D (Join-Path $PWD '.runtime-pg/cluster') -h 127.0.0.1 -p 55432
```

For your own demo accounts, create a fresh database in that cluster before running the migration and seeding commands. From the root, using the Python environment set up above:

```powershell
& $python -c "import psycopg; c=psycopg.connect('postgresql://fraud@127.0.0.1:55432/postgres',autocommit=True); c.execute('CREATE DATABASE fraud_workbench'); c.close()"
$env:FRAUD_DATABASE_URL = 'postgresql+psycopg://fraud@127.0.0.1:55432/fraud_workbench'
```

Use that URL for both the API and worker.

## Artifacts and evaluation

- `artifacts/data-validation.json` contains the CSV inventory, null counts, hashes, split counts and join checks.
- `artifacts/models/v007/` contains the selected fitted estimators, preprocessing, calibrators, scoring configuration and checksum manifest. Load bundles produced locally from trusted code.
- `artifacts/evaluations/v007/` contains the active split protocol, benchmark report and interpretability results. Superseded benchmark files are archived under `artifacts/archive/pre-v007/`.
- `artifacts/verification/` holds the integration test's approved PDF and other local verification outputs.

The experimental rules and risk settings live in `fraud_system/policy.py` and are copied into the bundle at training time. Historical replay computes velocity from strictly earlier records with the same anonymised card/address proxy, including warm-up history. A single-transaction simulation shows unavailable history where applicable. Competition test labels and real regulatory outcomes are unavailable. Transaction time uses relative dataset seconds.

### Microsoft Foundry explanations

Set the following in the root `.env` file. Copy the deployment URL and deployment name from [Microsoft Foundry](https://learn.microsoft.com/en-us/azure/foundry/foundry-models/concepts/endpoints). The v1 base URL defaults to Chat Completions. You can also supply a full Chat Completions or Responses URL.

```dotenv
FOUNDRY_ENDPOINT=https://YOUR-RESOURCE.services.ai.azure.com/openai/v1/
FOUNDRY_API_KEY=
FOUNDRY_DEPLOYMENT=
```

The **Why this decision** section shows the recorded assessment as soon as scoring finishes. For individual transactions, the worker asks Foundry to select and order two or three evidence-backed sentences. It sends decision facts such as risk points and threshold comparisons. Transaction identifiers, payment inputs, and identity fields stay local. The recorded evidence summary remains available while the Foundry request runs, when the request fails, and when credentials are absent.

The native worker reads `.env` for each new assessment. With Docker Compose, recreate the worker after editing the settings with `docker compose up -d worker`.

For optional report drafting, configure `FRAUD_LOCAL_GENERATOR_URL` (a loopback endpoint implementing the Ollama generate contract) and `FRAUD_LOCAL_GENERATOR_MODEL` in the worker environment. The generator can order approved narrative sections using a minimised evidence packet. A change to the supplied claims, values or evidence references triggers the deterministic fallback. A human reviewer still approves the exact report version.

### Measured study results

The stratified test contained 118,108 transactions, including 4,133 labelled frauds. The selected ensemble achieved average precision of 0.7689, ROC-AUC of 0.9568, precision of 79.53%, recall of 66.37% and F1 of 0.7236. At the frozen threshold of 0.31171, it found 2,743 frauds among 3,449 alerts.

The selected ensemble weights isotonic-calibrated XGBoost at 87.5% and isotonic-calibrated Random Forest at 12.5%. Logistic Regression uses sigmoid calibration and its probability contributes to component disagreement. Its fraud-ensemble weight is zero.

Adaptive routing executed 45.09% fewer applicable checks and missed 6,482 experimental warnings. Fraud escalation recall was 76.29% in always-run and 74.62% in adaptive mode. Warm p95 latency was 60.5 ms and 57.7 ms, respectively. The measured coverage loss supports keeping always-run as the default.

[Frozen evaluation](artifacts/evaluations/v007/report.json) · [Split and evaluation protocol](artifacts/evaluations/v007/protocol.json) · [Frozen scoring settings](artifacts/models/v007/scoring.json)

### Repeat the stratified evaluation

Use the same data and dependency versions. The split seed is 43. Fit-only cross-validation and the estimators use seed 42. Change the bundle version if the example identifier already exists.

```powershell
& $python -m fraud_system train --version v008 --enhanced --stratified-seed 43
& $python -m fraud_system evaluate --version v008
```

The evaluation reconstitutes the holdout from the frozen seed and transaction identifiers and verifies the source data checksums.

## Verification

Create an isolated PostgreSQL database whose name includes `test`, then run the migration and integration suite against it. The example selects v007 to verify the application bundle. Set `FRAUD_MODEL_VERSION` to v001 to exercise the smoke bundle.

```powershell
$env:FRAUD_DATABASE_URL = 'postgresql+psycopg://fraud:fraud@127.0.0.1:5432/fraud_test'
$env:FRAUD_MODEL_VERSION = 'v007'
$env:FRAUD_RUN_INTEGRATION = '1'
& $python -m alembic upgrade head
& $python -m pytest -q
& $python -m fraud_system openapi
Set-Location ui
npm run contract
npm run build
```

For archival backup, pair a PostgreSQL custom-format dump with the matching model and evaluation directories. Restore into an isolated database and verify the corresponding bundle manifest before comparing case and event counts and replaying a known score.
