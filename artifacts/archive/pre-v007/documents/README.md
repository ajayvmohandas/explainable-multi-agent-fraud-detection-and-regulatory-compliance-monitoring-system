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

Training publishes an immutable bundle. This workspace includes v001 (smoke), v002 and v003 (chronological references), and v004 (the selected application ensemble). Use an unused version for a fresh training run. The generic training command uses the original reference windows. The [v004 experiment runner](artifacts/research/chronological-80-20/experiment.py) records the 80/20 development and test protocol and its fixed estimator settings. Training, the worker and evaluation share the same streaming join and feature functions.

### PostgreSQL and API

Start a local PostgreSQL database, or use Docker only for PostgreSQL.

```powershell
docker compose up -d db
$env:FRAUD_DATABASE_URL = 'postgresql+psycopg://fraud:fraud@127.0.0.1:5432/fraud'
$env:FRAUD_MODEL_VERSION = 'v004'
$demoCredential = Get-Credential -UserName operator -Message 'Choose a local demo password of at least 12 characters'
$env:FRAUD_DEMO_PASSWORD = $demoCredential.GetNetworkCredential().Password
& $python -m alembic upgrade head
& $python -m fraud_system seed-users
& $python -m uvicorn fraud_system.api:app --host 127.0.0.1 --port 8000
```

Start a separate worker terminal with the same database URL and model version.

```powershell
$env:FRAUD_DATABASE_URL = 'postgresql+psycopg://fraud:fraud@127.0.0.1:5432/fraud'
$env:FRAUD_MODEL_VERSION = 'v004'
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
- The v001 smoke bundle, v002 and v003 reference bundles, and active v004 bundle are in `artifacts/models/`. Each includes fitted models, preprocessing, calibrators, scoring configuration and a checksum manifest. Only load bundles produced locally from trusted code.
- The evaluation directories in `artifacts/evaluations/` contain each protocol, benchmark report and interpretability results. Archive these files together with the matching model bundle for research reproducibility.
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

**Selected workbench ensemble.** Version v004 uses 87.5% calibrated XGBoost and 12.5% calibrated Random Forest, with Logistic Regression retained for comparison and model disagreement. The first 80% of labelled transactions is divided chronologically into 70% for fitting, 5% for calibration and 5% for selection. Its frozen threshold of 0.08257 achieved AP 0.5073, ROC-AUC 0.9050, precision 29.99% and recall 63.14% on the latest 118,108 transactions. On the 88,581 transactions held out by both v003 and v004, v004 improved AP from 0.4959 to 0.5155 and recovered 60 more frauds at the same 8,264 alerts. At its own threshold, it issued 1,672 fewer alerts and recovered 70 fewer frauds than v003 on that shared cohort. [Model settings](artifacts/models/v004/scoring.json) · [Frozen evaluation](artifacts/evaluations/v004/report.json) · [Matched comparison](artifacts/research/chronological-80-20/comparison.json)

The v004 workflow comparison supports retaining always-run as the default. Adaptive execution saved 199,549 applicable rule checks, missed 6,685 experimental warnings and reduced fraud escalation recall from 70.00% to 66.31%. Warm p95 latency was 48.7 ms in always-run and 52.5 ms in adaptive mode. [Workflow report](artifacts/evaluations/v004/report.json)

The supplementary random stratified 80/20 experiment preserved approximately 3.499% fraud in both partitions. The ensemble achieved AP 0.7493, precision 78.14% and recall 64.70% on that randomly sampled holdout. The chronological result is the basis for the application model because it tests transactions later than the development period. [Stratified benchmark](artifacts/research/stratified-80-20/results.json)

The full v002 holdout had 88,581 transactions and 3,083 labelled frauds. The ensemble reached 0.447 average precision, 0.881 ROC-AUC, 68.57% recall and 18.40% precision at the frozen threshold. Random Forest had the highest average precision at 0.459.

The v003 profile adds transaction timing, feature availability and card/address reference features fitted on the earliest labelled window. It retunes model parameters using time-ordered folds. The selected XGBoost model uses 278 boosting rounds, a maximum depth of 8 and a learning rate of 0.075. The Random Forest uses 48 trees, a maximum depth of 23 and at least five observations per leaf. The selection window determines calibration methods, ensemble weights and the fraud threshold. The enhanced ensemble selected 75% XGBoost and 25% Random Forest, with Logistic Regression retained for individual comparison. The final holdout is shared with v002 to support a paired model comparison.

On that holdout, v003 improved average precision to 0.496. At its frozen threshold, precision reached 24.85%, recall was 66.62% and false alerts fell from 9,376 to 6,210. At the same 68.57% recall as v002, the v003 ranking reached 23.33% precision with 2,428 fewer false alerts. At a matched 5% alert budget, v003 reached 38.74% precision and 55.66% recall. The matched points are retrospective benchmarks recorded in `artifacts/evaluations/v003/report.json`.

The scoring worker reuses the prepared feature frame and evaluates the forest sequentially for single transactions. In a paired check on 24 Competition test transactions repeated twice, switching from threaded to sequential forest prediction reduced v003's warm scoring p95 from 65.7 ms to 52.8 ms with the same fraud probabilities. This timing covers the scoring workflow before database and Foundry work.

In the v002 evaluation, adaptive mode evaluated 202,058 rules compared with 345,036 in always-run mode. Fraud-escalation recall was 70.61% versus 72.40%, and adaptive warning recall was 67.81%. Adaptive mode missed 4,121 enhanced warnings and zero mandatory warnings in the predefined boundary fixtures. Warm coordinator p95 was 83.0 ms versus 88.1 ms on the measured local workload. The adaptive workflow exceeded both predefined coverage-loss limits and fell short of the 10% latency improvement target. Always-run is therefore the application default. The evaluation contains both modes, with the original policy and thresholds frozen.

### Joint precision and recall target

The research CLI evaluates whether precision and recall can both exceed 80% at one threshold. It adds more source fields and entity-history features. Each fitting row's history uses labels from earlier weeks. Calibration, ensemble weights and the operating threshold are selected on development data before scoring the final 88,581 transactions.

```powershell
& $python -m fraud_system precision-study
& $python -m fraud_system precision-study --larger-fit
```

The larger-fit experiment uses the earliest 75% of labelled transactions for fitting, then 5% each for calibration and selection, followed by the same final 15% holdout. Its frozen threshold achieved 60.68% precision and 58.77% recall, with average precision of 0.636. The holdout threshold sweep reached 49.37% recall above 80% precision and 24.00% precision above 80% recall. The joint target was unmet for both experiments. The reports are `artifacts/evaluations/precision-recall-target-study.json` and `artifacts/evaluations/precision-recall-larger-fit-study.json`.

### Tuning for a joint 60% target

The tuned profile uses the earliest 78% of labelled transactions for fitting and preserves the original 15% holdout. It tests six XGBoost configurations and blends them with the `v003` reference model in 12.5 percentage-point weight increments. It chooses the blend and cutoff that maximise the smaller of precision and recall on the selection window, using average precision to break ties. Model & Thresholds shows the frozen holdout result under **Model tuning benchmarks**. The fitted research ensemble uses the expanded IEEE-CIS fields and fitting-period fraud history. The application serves the workbench model bundle selected by `FRAUD_MODEL_VERSION` for transaction entry.

At the frozen cutoff of `0.25848`, the tuned ensemble achieved **97.50% accuracy, 65.27% precision and 59.97% recall** across 88,581 holdout transactions. It flagged 2,833 transactions and identified 1,849 of the 3,083 labelled frauds. All three metrics exceeded 50%. Recall was one detected fraud short of exceeding the 60% stretch target. [Tuned benchmark](artifacts/evaluations/precision-recall-tuned-study.json)

```powershell
& $python -m fraud_system precision-study --tuned
& $python -m fraud_system precision-study --verify-tuned
```

The first command writes `artifacts/evaluations/precision-recall-tuned-study.json` and `artifacts/research/precision-recall-tuned.joblib`. The second checks the model checksum, reloads the fitted model and reproduces the frozen threshold metrics on the holdout. Use the full-record study scores when comparing these research runs.

### Individual model tuning

The individual study uses the same fitting, calibration, selection and holdout windows. It tunes Logistic Regression with quantile-binned inputs, Random Forest with different tree and sampling settings, and standalone XGBoost using candidates from the ensemble search. Isolation Forest fits without fraud labels and excludes historical fraud-rate inputs. The selection window chooses each model's configuration and threshold by maximising the smaller of precision and recall, with average precision breaking ties. The full-record results appear in **Model tuning benchmarks** alongside the ensemble.

```powershell
& $python -m fraud_system precision-study --individual
& $python -m fraud_system precision-study --verify-individual
```

The study uses the saved tuned ensemble and writes `artifacts/evaluations/individual-model-study.json` and `artifacts/research/individual-models.joblib`. Verification reloads the saved components and reproduces each frozen holdout result.

The evidence rubric used 19 cases and the reporting comparison exercised deterministic reports and the generator fallback. Usefulness with real operators and time saved with a live generator remain unmeasured.

## Verification

Create an isolated PostgreSQL database whose name includes `test`, then run the migration and integration suite against it. The example selects v004 to verify the application bundle. Set `FRAUD_MODEL_VERSION` to v001 to exercise the smoke bundle.

```powershell
$env:FRAUD_DATABASE_URL = 'postgresql+psycopg://fraud:fraud@127.0.0.1:5432/fraud_test'
$env:FRAUD_MODEL_VERSION = 'v004'
$env:FRAUD_RUN_INTEGRATION = '1'
& $python -m alembic upgrade head
& $python -m pytest -q
& $python -m fraud_system openapi
Set-Location ui
npm run contract
npm run build
```

For archival backup, pair a PostgreSQL custom-format dump with the matching model and evaluation directories. Restore into an isolated database and verify the corresponding bundle manifest before comparing case and event counts and replaying a known score.
