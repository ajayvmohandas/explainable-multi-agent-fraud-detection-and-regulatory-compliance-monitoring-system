# Project requirements for an explainable multi-agent fraud detection system

**Project** — Explainable Multi-Agent System for Intelligent Fraud Detection and Regulatory Compliance Monitoring  
**Status** — Pre-development specification for an academic prototype  
**Evidence reviewed** — The 29-page research proposal, the 117-page reference thesis and a full scan of all five supplied CSV files

## 1. Project understanding and objectives

### 1.1 Problem and motivation

Online payment fraud is rare, changes over time and can resemble legitimate activity. Static controls can generate large review queues while missing new patterns. A classifier can rank transactions by suspected fraud, but an investigator also needs to see which features affected the prediction, how operational risk was assigned, which policy checks ran, and why the transaction was escalated. An auditor must be able to reconstruct the decision using the evidence, configuration and model versions available at the time.

Build an academic prototype that replays historical e-commerce payments, combines supervised fraud models with anomaly detection, applies explicit experimental policy rules and produces a reviewable case record. Test whether conditional agent execution saves time and computing resources while preserving fraud recall and rule-warning coverage. Provide a browser dashboard for investigators, compliance reviewers and auditors to inspect and act on prototype cases. [Research proposal, pp. 4–6 and 13–19](<Ref docs/ResearchProposal_AjayVM.pdf>)

### 1.2 Objectives and research contributions

1. **Fraud detection.** Train Logistic Regression, Random Forest and XGBoost on labelled IEEE-CIS data. Add Isolation Forest as an independent anomaly detector. Compare individual models, a weighted ensemble and the full workflow on a shared chronological benchmark.
2. **Decision provenance.** Combine transaction-level feature attribution with a reconstructable chain of model outputs, risk calculations, rule findings, executed and skipped steps, and human review. Test whether that chain improves explanation completeness, fidelity and usefulness over SHAP alone.
3. **Risk-adaptive orchestration.** Compare a reduced workflow for eligible low-risk cases with an always-run workflow. Measure changes in compute and latency alongside any loss of fraud recall or expected warnings.
4. **Evidence-grounded reporting.** Generate a structured case report and evaluate whether a constrained generative draft improves preparation time and readability while preserving accuracy and evidence completeness. Record human approval or intervention for consequential dispositions.

Expected deliverables are a reproducible data and model pipeline, a coordinated prototype with a documented REST API, an investigation dashboard, exportable case evidence, and a dissertation-ready evaluation with results, limitations and reproducibility details. The contributions are the design and comparative evidence for the four objectives. Improvements are hypotheses to be tested.

### 1.3 Scope and use of sources

- **In scope.** Historical IEEE-CIS batch replay, single-transaction simulation, scoring and alerts, explicit rules with versioned applicability, risk-adaptive routing, human investigation, audit and reporting. Prototype recommendations may be recorded as `APPROVE_SIMULATED`, `REVIEW` or `RECOMMEND_BLOCK`.
- **Scope exclusions.** Live payment integration or blocking, real customer onboarding, autonomous regulatory filing, legal certification or jurisdiction-specific determinations, comprehensive AML or sanctions screening, continuous regulation retrieval and enterprise-scale deployment. Anonymised payment records provide fraud labels and partial identity signals. Formal KYC outcomes, sanctions matches and regulatory breaches require separate evidence. Compliance evaluation in this study uses labelled simulated rule scenarios. [Research proposal, pp. 17–20](<Ref docs/ResearchProposal_AjayVM.pdf>)
- **Reference thesis guidance.** Reuse the ideas of modular agents, chronological case evidence, class-imbalance reporting and structured audit outputs. The thesis used XGBoost as the primary classifier and reported 96.45% accuracy with 30.03% recall, illustrating why accuracy alone is weak evidence. Its model roster, reported scores, use of SMOTE, feature rankings and ethics sign-off belong to that study. This project follows its own proposal, evaluation design and approval process. [Reference thesis, chapters 3–5 and Appendix B, PDF pp. 46–96 and 113–117](<Ref docs/Final  Thesis.pdf>)

### 1.4 Functional requirements

- **FR-01 — Ingest and validate.** Import transaction and optional identity feeds by dataset split, validate joins and feature schemas, preserve incomplete identity records, quarantine invalid rows and report import counts and reasons. Support an IEEE-CIS-compatible JSON submission and controlled batch replay.
- **FR-02 — Score transactions.** Persist component fraud scores, anomaly score, weighted ensemble output, predicted class, decision threshold, model versions and score availability for each case run.
- **FR-03 — Assess risk.** Produce a versioned 0–100 business-risk score, risk band, component contributions, data-quality indicators and escalation reasons.
- **FR-04 — Evaluate policy.** Evaluate mandatory and eligible enhanced checks. Record applicability, rule outcomes, supporting evidence, skipped reasons and unknown inputs.
- **FR-05 — Coordinate decisions.** Run adaptive and always-run modes with shared inputs. Persist the routing rationale and simulated decision recommendation. Send consequential or unresolved cases to a human.
- **FR-06 — Explain and audit.** Provide local and global model interpretation, a deterministic decision trace and evidence links for fraud, risk, compliance and review. Preserve each historical version.
- **FR-07 — Manage investigations.** Create deduplicated alerts and let authorised investigators claim cases, record notes, escalate, resolve and submit a reasoned disposition. Keep recommendation and reviewer disposition as separate fields.
- **FR-08 — Produce reports.** Build a deterministic evidence report, support evidence-grounded generative drafts, record validation and reviewer sign-off, and export approved PDF and structured JSON.
- **FR-09 — Expose results.** Provide a versioned API and accessible UI for monitoring, investigating, reporting and viewing study results.
- **FR-10 — Evaluate and reproduce.** Record source hashes, time windows, feature policies, seeds, versions, metrics, workload settings and case scenarios. Re-run the same baselines without altering the study inputs.

### 1.5 Non-functional requirements

- **NFR-01 — Resource budget.** Target CPU execution on Windows 10/11 or Linux with 16 GB RAM and SSD storage. The proposal recommends a 512 GB SSD and allows optional GPU or notebook compute. Chunk preprocessing, use compact numeric or sparse representations, process large workloads in jobs and record peak memory, disk and CPU use.
- **NFR-02 — Responsiveness.** Provisional prototype targets are p95 under 1 second for a paginated dashboard read and p95 under 2 seconds from worker start to a persisted core decision for warmed single-record replay. Use a named CPU host, local database, recorded concurrency and representative fixtures. Measure queue wait, optional SHAP work and draft generation separately, and report full time to evidence and report availability. These targets are engineering budgets for validation.
- **NFR-03 — Reliability and integrity.** Persist auditable partial states, make worker retries and duplicate requests safe, protect against concurrent case updates, and verify restoration of a database snapshot with its versioned artifacts. Keep an append-only event history at the application and database-permission levels.
- **NFR-04 — Reproducibility.** Pin dependencies and artifacts, capture seeds and thread counts, and compare replay outputs against documented numeric tolerances. Record unavailable dependencies, rule versions and historical input context explicitly.
- **NFR-05 — Privacy and access.** Restrict job submission, case updates and report access by role, mask displayed identity and device signals where applicable, minimise exported fields, and redact logs and generative inputs. Keep credentials outside source control. Default to local access and use TLS for any networked demonstration.
- **NFR-06 — Usability and maintainability.** Support keyboard workflows, visible focus, meaningful labels, sufficient contrast and text equivalents for decision charts. Give each agent a typed interface and independently testable inputs and outputs. [Research proposal, pp. 24 and 26–27](<Ref docs/ResearchProposal_AjayVM.pdf>)

## 2. Multi-agent system architecture

Use a modular Python service and a background worker with a shared PostgreSQL store. A deterministic coordinator calls typed agents through an in-process dispatcher and persists their events. The architecture separates responsibilities so agents can be tested and replayed independently. A versioned policy controller owns routing and recommendation precedence. Analyst and compliance-review actions are recorded independently of automated recommendations.

```mermaid
flowchart TD
    A["Historical CSVs or simulated API input"] --> B["Coordinator and transaction monitoring"]
    B --> C["Fraud detection and weighted ensemble"]
    B --> D["Isolation Forest anomaly detection"]
    C --> E["Business-risk assessment"]
    D --> E
    E --> F["Mandatory policy checks"]
    F --> G{"Enhanced checks required?"}
    G -->|Yes or always-run mode| H["Enhanced compliance checks"]
    G -->|No and eligible| I["Record skipped checks"]
    H --> J["Decision recommendation and provenance"]
    I --> J
    J --> K["Explainability and evidence"]
    J --> L["Alerts and human review"]
    K --> M["Audit reporting"]
    L --> M
    M --> N["Versioned evidence and exports"]
```

### 2.1 Agent responsibilities and interfaces

- **Coordinator.** Creates a case run with immutable input and configuration references. Dispatches typed steps, controls state transitions, records routing decisions and assembles the automated recommendation.
- **Transaction Monitoring Agent.** Applies input validation and the frozen feature pipeline. Produces feature provenance, amount and device completeness indicators, and strictly historical velocity signals when a defensible entity proxy and history exist. Invalid records are rejected or quarantined, with auditable reasons.
- **Fraud Detection Agent.** Runs the three supervised classifiers and the weighted ensemble. Emits each calibrated fraud probability, model class and threshold, the ensemble value and model disagreement.
- **Anomaly Detection Agent.** Runs Isolation Forest independently. Emits raw anomaly output, its direction-normalised score, reference percentile and threshold status.
- **Business-Risk Assessment Agent.** Applies deterministic policy weights to the ensemble, anomaly percentile and approved business signals. Emits risk score, band, component evidence and review indicators.
- **Compliance Validation Agent.** Evaluates the versioned rule bundle against available evidence. Emits an outcome and explanation per rule as well as mandatory and enhanced rule summaries.
- **Explainability Agent.** Links model attributions to the scored feature snapshot and builds a trace of the risk arithmetic, policy checks and decision precedence. Queue local attributions for alerted cases and provide on-demand attribution for any scoreable run. The core trace is available while the attribution job runs.
- **Alerting Agent.** Emits severity, trigger reasons and linked evidence for actionable cases. Creates or updates an investigation without duplicating alerts or closing the case on a retry.
- **Reporting Agent.** Builds report versions from case and review evidence. Validates any generative draft and publishes downloadable artifacts for approved versions.

The proposal's four core decision functions are monitoring, fraud detection, business-risk assessment and compliance validation. Separate anomaly, explanation, alerts and reporting modules implement the extended responsibilities in its abstract and architecture figure. The reference thesis supplies useful sequential handoffs. This design computes preliminary risk before the enhanced policy gate so the adaptive and always-run variants can be compared. [Research proposal, pp. 4, 15 and 20–22](<Ref docs/ResearchProposal_AjayVM.pdf>) · [Reference thesis, §§3.7–3.10 and 4.5–4.7, PDF pp. 55–65 and 75–80](<Ref docs/Final  Thesis.pdf>)

### 2.2 Risk calculation and routing

Use a transparent starting configuration, subject to development validation and freezing before final evaluation. For an eligible full input, define `risk = 100 × (0.65 × p_fraud + 0.25 × anomaly_percentile + 0.10 × business_signal)`. The three inputs are bounded to [0,1]. The business signal is the weighted sum of enabled, versioned binary or normalised inputs, such as high relative amount and validated velocity. Record each factor's value, weight, points, cutoff, comparator and source event. Initial bands are low below 30, medium from 30 to below 65, and high from 65. Evaluate these bands independently of the classifier's fraud threshold. If a required factor is unavailable, return an incomplete assessment with known factors and a review reason. Record unavailable optional factors as unknown and apply only the missing-data behavior declared by the policy version.

1. **Run the shared stages.** Validate input, score, assess risk and evaluate mandatory checks. Any qualifying low-risk shortcut must have a complete core decision, sufficient policy evidence, no applicable mandatory warning, and no active override such as a fraud-threshold crossing, anomaly flag, high model disagreement or missing required evidence. Expected sparse identity fields alone do not force escalation unless the active policy needs them.
2. **Gate enhanced checks.** Run all applicable enhanced checks for medium/high risk, overrides, unknown applicability, and always-run mode. For eligible low-risk cases, record each bypassed rule and the policy reason. Keep `SKIPPED_BY_POLICY` distinct from `NOT_APPLICABLE`. Always-run shares models, thresholds, policy and downstream decision logic with adaptive mode and changes the enhanced-check gate.
3. **Apply precedence.** A confirmed experimental block rule can produce `RECOMMEND_BLOCK` for reviewer approval. Warnings, high risk, configured medium-risk escalation, score flags, missing required evidence or decision-critical errors produce `REVIEW`. Otherwise the coordinator may record `APPROVE_SIMULATED` under the active policy, including when all required enhanced checks ran and cleared. Store the matched decision rule, overriding reasons, whether review is required and the case status.
4. **Record human review.** An authorised reviewer can approve a simulated recommendation, override it with a reason, or escalate it. Record actor, timestamp, decision, rationale, evidence references and case version. Keep benchmark `isFraud` labels, investigator decisions and model predictions separately identified. Analyst feedback may be retained for offline research under a new versioned protocol.

### 2.3 Compliance rule contract

A rule has a stable ID, version, category, effective policy reference, applicability condition, required fields, predicate, unit and threshold where relevant, severity, action and explanation template. Administrators load reviewed, validated rule bundles as artifacts. Each result records evidence values and references and uses `PASS`, `WARN`, `FAIL`, `UNKNOWN`, `NOT_APPLICABLE`, `SKIPPED_BY_POLICY` or `ERROR`. An unknown input stays unknown throughout reporting and roll-ups.

Initial scenarios cover a mandatory evidence check, a mandatory high-amount review rule with dataset-unit thresholds, and enhanced rapid-repeat or unusual activity checks where supported by historical proxy evidence. Include below, equal and above threshold cases, missing evidence, rule conflicts and cases where the shortcut misses an expected warning. Use explicitly marked synthetic fields and fixtures for scenarios such as KYC or watch-list alerts. Link each rule to the versioned experimental policy and fixture specification.

### 2.4 Evidence and failure model

Every dispatched, skipped, failed or completed step appends a typed event with `event_id`, `case_id`, `run_id`, sequence, agent and stage, parent evidence IDs, UTC processing timestamps, elapsed time, input fingerprint, output reference, reason code and applicable versions. Record the original relative transaction time separately from wall-clock processing time. Store an immutable feature snapshot or a durable reference to it, plus model, calibrator, feature, rule and routing versions. Persist decision-critical state, derived alerts and their events atomically. Retries append attempts but reuse the same logical outputs. A scoring or policy failure blocks simulated approval and exposes the reason for review. Pending or failed optional explanation or draft work leaves the core decision and trace available with an explicit enrichment status.

## 3. Explainable AI

### 3.1 Transaction-level explanations

- Use TreeSHAP for XGBoost and Random Forest and LinearSHAP for Logistic Regression. Preserve the exact feature snapshot, explainer and background-sample versions, positive-class selection, base value, signed contributions, remaining contribution total when only top features are shown, and explained output units. Group encoded columns back to original field families where feasible and check additivity before rounding. Render the fraud-positive explanation in the output space it actually explains, including raw margin or log-odds where applicable. [SHAP TreeExplainer](https://shap.readthedocs.io/en/stable/generated/shap.TreeExplainer.html) · [SHAP LinearExplainer](https://shap.readthedocs.io/en/stable/generated/shap.LinearExplainer.html)
- For the weighted ensemble, display each calibrated probability, weight and contribution `w × p` with the summed score and threshold comparison. If evaluating local feature attributions for the final ensemble, explain the complete scoring wrapper in probability space and record numerical fidelity and runtime. Link component SHAP displays to their respective models and output spaces.
- For Isolation Forest, show the raw score, score direction, reference percentile, threshold and meaningful observed deviations from the reference cohort. Treat this context as supporting evidence and label any optional model-agnostic attribution with its target function and approximation quality.
- Trace risk arithmetic and compliance independently. Show the risk factor points and band threshold, and for every policy outcome show rule applicability, evaluated values, the stated comparator and the result. Explain reduced routing, overrides and review outcomes using the exact recorded reasons.
- Test constrained counterfactuals on a bounded research sample using feasible values and permitted editable fields. Re-score to verify any claimed threshold crossing, respect derived dependencies and label results as hypothetical. Provide a reason when a feasible counterfactual is unavailable. If used, LIME serves as a secondary benchmark with recorded neighbourhood, seed and local fidelity.

### 3.2 Global model interpretation

Produce mean absolute SHAP importance, signed SHAP distributions and held-out permutation importance with average precision as the main scorer. Include the model version, sample selection, cohort size and ranking variability. Compare rankings for high/low risk and with/without identity where sample sizes support it. Report sensitivity to correlated feature groups and to changes in the explanation background. Model-native importance can be displayed with its definition and scale. Keep anonymised fields such as `V94` under their source labels and describe attributions as model associations. [Lundberg and Lee, 2017](https://arxiv.org/abs/1705.07874) · [scikit-learn permutation importance](https://scikit-learn.org/stable/modules/permutation_importance.html)

### 3.3 Grounded narratives and investigation reports

Create a deterministic evidence packet with case and run IDs, data quality, model outputs, risk-factor points, policy findings, routing reasons, timeline and human dispositions. Generate a template report from that packet. The controlled generative path receives only minimised evidence and approved rule excerpts, returns a structured draft with evidence IDs, and has no authority to call decision tools or update case outcomes. Validate referenced IDs, numerical values, rule statuses, trace coverage and required sections. Keep model/provider, prompt and evidence-packet versions with the draft. Reject unsupported claims and expose the validated template if generation fails or is disabled. Keep drafts marked as such and require authorised sign-off for an approved export. Preserve exported report versions and approval records. [Research proposal, pp. 12, 15–16 and 22–23](<Ref docs/ResearchProposal_AjayVM.pdf>)

## 4. Multi-model machine learning

### 4.1 Dataset inventory and evidence

Counts and missingness below were measured across each complete CSV before joining. Missing-cell percentages use each file's full grid. Sizes use decimal MB.

- [train_transaction.csv](Data/train_transaction.csv) — 590,540 rows × 394 columns, 683.35 MB, 41.07% missing cells. The label is complete, with 20,663 fraud and 569,877 non-fraud cases (3.50% fraud). `TransactionDT` spans 86,400–15,811,131. Amounts range from 0.251 to 31,937.391, with a median of 68.769.
- [train_identity.csv](Data/train_identity.csv) — 144,233 rows × 41 columns, 26.53 MB, 35.58% missing cells. Identity matches 24.42% of training transactions. A left join retains 446,307 transactions without an identity row.
- [test_transaction.csv](Data/test_transaction.csv) — 506,691 rows × 393 columns, 613.19 MB, 36.91% missing cells. It has the same transaction-feature headers and no fraud label. `TransactionDT` spans 18,403,224–34,214,345. Amounts range from 0.018 to 10,270, with a median of 67.95.
- [test_identity.csv](Data/test_identity.csv) — 141,907 rows × 41 columns, 25.80 MB, 36.19% missing cells. Identity matches 28.01% of test transactions, leaving 364,784 without an identity row. Normalise `id-01` through `id-38` to `id_01` through `id_38` before joining.
- [sample_submission.csv](Data/sample_submission.csv) — 506,691 rows × 2 columns, 6.08 MB. The IDs match the test transaction file in order and the `isFraud` values are uniformly 0.5 placeholders.

All five files have unique, non-null transaction IDs within file. Train and test transaction IDs do not overlap. Both identity files have zero orphan IDs. `TransactionDT`, `TransactionAmt` and `ProductCD` are complete in both transaction files, and both are time-ordered. Training `dist2` and `D7` exceed 90% missingness, and nine fields in each identity file exceed that level. There are 432 candidate source fields after a validated join, excluding the key and label. These span amount, product, card and address proxies, email domains, C1–C14 counts, D1–D15 deltas, M1–M9 matches, V1–V339 anonymised features, and identity/device attributes. `TransactionDT` is relative elapsed time, and the dashboard labels it accordingly. [IEEE-CIS competition data documentation](https://www.kaggle.com/c/ieee-fraud-detection/data)

### 4.2 Data preparation and leakage controls

1. Keep raw inputs read-only and document file hashes, schema, dataset terms, missingness and row counts. Apply regularised dtypes, schema validation and one-to-one left joins on `TransactionID` within each split. Record identity-presence flags and distinguish an absent row from an identity field that is missing within a matched row.
2. Set aside `isFraud` as the research label and `TransactionID` as the join and evidence key. Fit imputation, category encoding, scaling, clipping and feature selection on allowed training rows in each fold. Use explicit missing and out-of-vocabulary categories, sparse numeric transforms for Logistic Regression, and retain or drop sparse features based on development evidence. Validate treatment of extreme amounts and evaluate a log amount feature.
3. Use strictly earlier records for any rolling, frequency or velocity signal that simulates available history. Document the grouping proxy, time window, equal-time exclusion and data availability. A replay starting midstream must use a versioned warm-up history or record the history gap and its effect on rule applicability. Validate online/batch parity and label proxy quality. Audit time-related and anonymised fields for plausible inference-time availability and report a restricted-feature sensitivity analysis.
4. Use four contiguous labelled windows, with equal time values kept together. The selected workbench fits through `10437996` (413,378 rows, 14,538 frauds), calibrates through `11246605` (29,527 rows, 1,025 frauds), selects ensemble and threshold settings through `12192842` (29,527 rows, 1,036 frauds), and tests on later records (118,108 rows, 4,064 frauds). The estimator settings came from expanding-window validation inside the earlier 60% fitting block. Freeze fitted models, calibration, ensemble weights, thresholds and policy before accessing holdout metrics. Use the final 88,581 records for comparisons with earlier bundles on identical held-out transactions. Publish the split manifest. Use the competition test files for unlabelled replay or submission-compatible scoring. [Selected split manifest](artifacts/research/chronological-80-20/split.json)
5. Compare class weighting with model defaults. If resampling is evaluated, confine it to training folds, use an approach appropriate to the feature encoding and record it as an ablation. Keep calibration, selection and holdout at their natural prevalence. Document the temporal gap to the unlabelled external files and monitor shifts in score distributions, missingness and identity coverage. [scikit-learn time-ordered splitting](https://scikit-learn.org/stable/modules/generated/sklearn.model_selection.TimeSeriesSplit.html) · [scikit-learn calibration](https://scikit-learn.org/stable/modules/calibration.html)

### 4.3 Models, ensemble and score use

- **Logistic Regression.** Use a regularised, sparse, class-weighted baseline with an explicit positive-class probability and documented encoding.
- **Random Forest.** Tune tree count, depth, leaf size and weighting while bounding CPU and memory. Capture probability calibration and compare model-native rankings with permutation importance.
- **XGBoost.** Use CPU histogram training and time-ordered early stopping within training validation. Tune class weighting, depth, learning rate and regularisation using development data.
- **Isolation Forest.** Fit on development features without using fraud labels as targets. Convert raw output to a higher-means-more-unusual score and map it to an empirical percentile using a frozen development reference. Compare standalone ranking and threshold performance against fraud labels as an anomaly baseline. Use the anomaly percentile in risk and routing as a separate signal. [scikit-learn Isolation Forest](https://scikit-learn.org/stable/modules/generated/sklearn.ensemble.IsolationForest.html)
- **Weighted ensemble.** Start with a simple mean and select nonnegative supervised-model weights summing to one on the selection window. Store `p_fraud = Σ(w_i × p_i)` with all components and calibration metadata. Verify reliability on the holdout. Compare sigmoid and isotonic calibration for the component scores. The selected application configuration uses 87.5% calibrated XGBoost and 12.5% calibrated Random Forest, with Logistic Regression retained for comparison and disagreement. The threshold comes from a 10% development alert budget and a 65% development recall target, with the alert budget taking priority. Use the Isolation Forest percentile as a separate risk and routing signal. [Frozen scoring settings](artifacts/models/v004/scoring.json)

If a required component is unavailable, record the ensemble as incomplete and route to review. Calibrators, feature schema, libraries, thresholds and weights ship together as one versioned artifact bundle. The inference startup validates bundle completeness and integrity.

## 5. Backend and REST API

### 5.1 Stack and service structure

- **API.** Python 3.12, FastAPI, Pydantic and Uvicorn. Organise code by ingestion, models and features, orchestration, policies, explanations, investigations, reporting and evaluation. Keep training and experiments outside the request path. Publish the OpenAPI contract from typed route and response models. [FastAPI features and OpenAPI documentation](https://fastapi.tiangolo.com/features/)
- **Data and models.** pandas and NumPy for preparation, Parquet for intermediate feature data, scikit-learn and XGBoost for modelling, and SHAP for attributions. Keep versioned model and experiment artifacts on a controlled local volume. Load trusted artifact builds and verify their fingerprints.
- **Persistence.** PostgreSQL with SQLAlchemy and Alembic. Store transactions keyed by dataset and source ID, import and analysis jobs, case runs, evidence events, predictions and explanation references, rule findings, alerts, reviews and report versions. Index the monitored listing filters and case/event lookup keys. Use foreign keys and uniqueness constraints for case lineage and idempotency.
- **Worker.** A separate process claims persisted jobs with leases and bounded retries. It runs replay, scoring, SHAP and report generation in independently retryable stages. Checkpoints and duplicate prevention allow a retry to resume without creating a second logical result. A replay can span chunks while preserving chronological context. Package API, worker, database and UI for local execution with Docker Compose or equivalent native process commands.
- **Access.** Use session-based prototype authentication with seeded investigator, compliance reviewer, auditor and operator roles. Restrict case and report changes by role at the API. Investigators handle claims and notes, authorised reviewers sign consequential outcomes and reports, auditors read evidence and approved exports, and operators submit permitted historical replays and inspect jobs. Protect session writes with CSRF controls.

### 5.2 Endpoint contract

All application routes below use the `/api/v1` prefix. Each transaction submission creates an analysis of the immutable input snapshot. Each replay produces a job with individual case runs. A case ID identifies the investigation record and a run ID identifies the exact analysis version. New analysis versions preserve prior evidence. Explanations and timelines are scoped to the selected run.

**Access and operations**

- `POST /auth/session` establishes a session and `DELETE /auth/session` ends it. `GET /auth/me` returns the session role and permissions.
- `GET /health/live` checks the process. `GET /health/ready` checks database access and availability of the active model and policy artifacts. Job status exposes worker health implications such as delayed or exhausted retries.

**Ingestion and monitoring**

- `POST /transactions` validates one simulated transaction and returns `202 Accepted` with case, run and job identifiers and a job status URL.
- `POST /replays` accepts a registered dataset ID, split, bounded relative-time range or record cap, and workflow mode. Returns `202 Accepted` with a job ID. Paths are resolved from the backend dataset registry.
- `GET /jobs/{job_id}` returns `QUEUED`, `RUNNING`, `COMPLETED`, `PARTIAL` or `FAILED`, with accepted, completed, quarantined and failed counts and safe typed errors where applicable.
- `GET /dashboard/summary` returns aggregates for the selected replay, workflow mode and transaction-time window, with data as-of time and explicit denominators.
- `GET /transactions` lists accessible transaction and case summaries. Support filters for source, run mode, relative-time bounds, risk band, fraud flag and investigation state, with stable cursor pagination and bounded page size.

**Evidence and investigations**

- `GET /cases/{case_id}` returns the case summary, current version and available analysis runs.
- `GET /cases/{case_id}/runs/{run_id}` returns model scores, a calibrated-component ensemble score and classifier threshold, risk factors, rule summary, recommendation, review requirement and enrichment status. Null scores include reason codes.
- `GET /cases/{case_id}/runs/{run_id}/explanations` returns local attributions and risk and policy rationale with output units and availability flags. `GET /cases/{case_id}/runs/{run_id}/events` returns the ordered audit timeline with evidence references.
- `POST /cases/{case_id}/runs/{run_id}/explanations` queues on-demand attribution for the frozen feature and model versions, reusing any matching active or completed job.
- `GET /alerts` lists and filters alerts by severity, status, rule and replay. `POST /cases/{case_id}/reviews` appends a claim, note, escalation or disposition. Require the expected case version and, for decisions, the reviewed run ID, reason and disposition. Return the updated case state.

**Reports and research**

- `POST /cases/{case_id}/reports` queues a template or generative report version for a specific run and creates a job. `GET /cases/{case_id}/reports` lists versions and their status.
- `GET /reports/{report_id}` returns status, validated content and evidence links. `POST /reports/{report_id}/approvals` records sign-off and locks the approved version. `GET /reports/{report_id}/export?format=pdf` and `?format=json` download approved artifacts.
- `GET /models` returns available model bundles and metadata. `GET /models/{model_version}/interpretability` returns computed global explanations for named cohorts. `GET /evaluations` and `GET /evaluations/{evaluation_id}` expose frozen experiment metadata and aggregate results.

### 5.3 Validation, failure handling and documentation

- Publish the input schema with a source identifier, a registered feature schema version, nonnegative relative time, finite positive dataset amount, a recognised product-code field and optional typed transaction and identity fields. Require the identifiers needed by the requested mode. Reject unknown schema keys, `isFraud` in scoring requests, invalid numeric values and invalid path or range parameters. Handle allowed unseen category values through the frozen feature pipeline. A valid but sparse request may yield an incomplete risk or policy assessment. CSV replay reads labels through the research pipeline and projects scoring fields separately.
- Use HTTP `401` for unauthenticated requests, `403` for unauthorised actions, `404` for missing resources, `409` for stale case versions or conflicting idempotency keys, `413` for oversized requests, `422` for schema errors and `503` when a required service is unavailable. Return a consistent JSON envelope with `code`, `message`, `request_id` and safe field errors. Use typed domain statuses for pending or incomplete results on otherwise successful reads.
- Require an idempotency key on replay, scoring, explanation, review and report mutations. An identical retry returns the original result. A key reused with a different validated payload returns a conflict. Enforce case version checks and audit inserts in the same transaction. Bound request payloads, pagination, batch sizes, retries and processing time. Record worker progress and surface terminal failures.
- Emit structured logs with UTC timestamp, request, job, case and run IDs where applicable, event name, duration and error category. Keep logs separate from the investigation evidence history. Redact identity signals, secrets, full request bodies and raw prompts. Capture queue wait, per-agent duration, endpoint latency and error rates for evaluation.
- Serve interactive Swagger UI at `/docs` and the machine-readable schema at `/openapi.json` in the development profile. Include request, success, pending, conflict and error examples, score/rule units and enum descriptions. Verify frontend types and endpoint contracts against OpenAPI in testing.

### 5.4 Browser integration

Use an OpenAPI-derived TypeScript client over same-origin HTTPS for a shared demo, with a development proxy for local development. JSON carries typed values, evidence references and explicit availability states. The UI polls job status with bounded backoff while jobs are active, invalidates affected case, alert and summary caches after updates, and fetches versioned exports from the API. The API supplies authoritative scores, policy results and role checks. The browser formats and visualises those values and avoids duplicating scoring or policy logic.

## 6. Frontend dashboard

### 6.1 Stack and application structure

Use React, TypeScript and Vite, with React Router for shareable case and model URLs, TanStack Query for asynchronous server state, and Apache ECharts for review and model charts. Organise features around monitoring, cases, alerts, reports and model evaluation. Use URL query parameters for replay selection and list filters so an investigator can return to the same queue. Use accessible forms, data grids, status labels, chart summaries and tabular alternatives. [React documentation](https://react.dev/learn) · [TanStack Query overview](https://tanstack.com/query/latest/docs/framework/react/overview) · [ECharts accessibility guidance](https://echarts.apache.org/handbook/en/best-practices/aria/)

### 6.2 Views and interactions

- **Monitoring overview.** Show replay/job scope, evaluated records, flagged fraud predictions, high-risk cases, open alerts and decision-incomplete cases. Include transaction and alert trends with a relative-time axis and scope/denominator. Filters cover replay, source, workflow mode, time and risk. Link each count to the matching list. Distinguish predicted flags from labelled fraud in study views.
- **Transactions and alerts.** Show transaction identifier, relative time, amount, calibrated-component ensemble score, risk band, highest-severity policy finding, workflow mode and case status. Support server-side filtering and sorting with bounded pagination. Prioritise review and block recommendations with severity text and explainable reason codes. Keep missing, skipped and unknown states visible.
- **Case investigation.** Lead with the recommendation, review requirement and current disposition. Tabs or anchored sections expose model scores and their contributions, the anomaly percentile, risk calculation, policy outcomes, local SHAP waterfall with a text equivalent and the step-by-step decision trace. Provide an action to generate local attributions when available on demand. Show model and policy versions, source fields, rule thresholds, evidence links, elapsed time and skip reasons. Allow an authorised reviewer to record reasoned actions and review the exact run version. Keep fraud probability, anomaly percentile and business risk visually and verbally distinct.
- **Investigation reports.** Let authorised users generate a report, view template or generated content with linked evidence, see validation findings, approve an exact version and export PDF or JSON. Show the evidence and review time included in a report so later case updates can be recognised.
- **Models and evaluation.** Display model comparisons, precision–recall and ROC curves, calibration, confusion matrices, global importance and performance across available cohorts. Include split, prevalence, model version and operating threshold. Provide an adaptive versus always-run comparison of warning coverage, fraud recall and runtime on the same workload. For unlabelled replay, show prediction distributions and availability counts.

Display loading, empty, partial, stale, failed and ready states. Keep essential case evidence usable if charts or optional enrichments are pending. Apply keyboard navigation, accessible names, visible focus, responsive layout and status text in addition to colour. Confirm consequential simulated dispositions and handle version conflicts by offering the latest case state while retaining the reviewer's draft rationale.

## 7. Academic evaluation and acceptance

### 7.1 Experimental comparisons

1. **RQ1 — Predictive performance.** Compare Logistic Regression, Random Forest, XGBoost, Isolation Forest and the supervised ensemble on the same labelled holdout. Include the prevalence and majority-class baselines. Report average precision as the primary PR summary, the precision–recall curve, ROC-AUC, precision, recall, F1, FPR, FNR, accuracy, confusion matrices, Brier score, and alert volume at frozen operating points. Distinguish model fraud-flag recall from workflow escalation recall, defined as the share of labelled fraud sent to review or recommended for block. Keep AP and trapezoidal PR-AUC labelled separately if both are computed. Use matched holdout predictions and uncertainty intervals across time blocks where feasible. [scikit-learn average precision definition](https://scikit-learn.org/stable/modules/generated/sklearn.metrics.average_precision_score.html)
2. **RQ2 — Explanation quality.** Compare transaction-level SHAP alone with SHAP plus process provenance on a frozen, stratified case sample spanning errors, risk bands and identity coverage. Check SHAP additivity and score reconstruction, risk and policy fidelity, decision-path completeness, and attribution stability under predefined small valid perturbations. Use a usefulness rubric with evidence-finding tasks, such as locating the decisive rule or review reason. Record reviewer agreement where applicable. If the research protocol has no participant approval, use a documented structured evidence rubric and report usefulness as unevaluated by users.
3. **RQ3 — Orchestration efficiency and coverage.** Pair always-run and adaptive replays of the same frozen cases, models, rules and workloads. Benchmark warm and cold conditions with repeated, order-balanced runs and recorded hardware, workers, caches and versions. Measure end-to-end and per-agent p50/p95 latency, throughput, peak RAM, CPU time and step counts. Report eligible and evaluated rules, unknowns and skipped counts. Use the always-run results to enumerate skipped warnings on historical replay and independently labelled synthetic rule scenarios to measure applicable-warning recall, rule correctness and missed critical cases. Denote the scenario denominator separately from the historical-fraud denominator. Predefine a tolerable escalation-recall loss and warning-coverage loss, a performance target and confidence interval method before holdout evaluation. Critical fixtures require zero missed mandatory warnings. Present measured trade-offs even if the adaptive variant falls short.
4. **RQ4 — Report quality and effort.** Compare manual case-evidence assembly, deterministic templates and validated generative drafts on the same versioned packet and rubric. Measure required-field coverage, factual consistency, unsupported-claim rates, generation time, and human preparation and correction time where approved and feasible. Report review conditions and any limits to estimating manual effort. Approval requires evidence fidelity, version traceability and documented sign-off.

Predefine the evaluation plan, case selection, thresholds and resource conditions. Use time-aware paired comparisons and report effect sizes and intervals where supported. Present the effect of imbalance, feature availability, drift and threshold choices. A simulated-policy scenario can validate the rule engine and routing logic. Claims about actual regulatory outcomes or cross-institution generalisation require separate evidence. Use the reference thesis to guide dissertation structure and objective-to-results traceability. Verify this project's dataset terms, ethics requirements and approvals with the applicable university process before using human reviewers as research participants or enabling an external generation service with case evidence. [Research proposal, pp. 14–16 and 22–27](<Ref docs/ResearchProposal_AjayVM.pdf>) · [Reference thesis, chapters 5–6 and Appendix B, PDF pp. 81–104 and 113–117](<Ref docs/Final  Thesis.pdf>)

### 7.2 Delivery sequence and acceptance checks

1. **Data and study design — FR-01, FR-10.** Verify the counts and identity join cardinality in §4.1. Test schema normalisation, duplicates, missing identity, unknown categories and timestamp boundaries. Freeze the split, hash inputs and validate that all features available in replay can be produced during scoring.
2. **Offline modelling — FR-02, FR-10.** Train and compare the required individual models and ensemble. Reproduce the frozen score on a sampled transaction and check preprocessing, calibration, prevalence and threshold provenance. Produce versioned metrics and manifests.
3. **Core orchestration — FR-03 to FR-07.** Run low-risk, escalated, unknown-evidence, block-recommendation and component-failure scenarios in both modes. Reconstruct decision inputs, risk points and rule outcomes from stored events. Test duplicate submissions, worker restart, replay checkpoints, alert deduplication and concurrent review.
4. **API and dashboard — FR-06 to FR-09.** Run an end-to-end replay from job submission through case detail, evidence inspection, human disposition and approved export. Verify API and UI agree on identifiers, score units, evidence states, roles and case versions. Exercise keyboard workflows, loading and failure states, report validation and template fallback.
5. **Research evaluation — FR-10, NFR-01 to NFR-06.** Execute the frozen protocol in §7.1. Include baseline tables and figures, risk/coverage trade-offs, representative traces, source and artifact versions, timing and resource measurements, and a limitations and ethics discussion. Deliver the dissertation and prototype demonstration with claims traceable to recorded evidence.

The first release uses a local worker, PostgreSQL, deterministic Python orchestration, React, PDF/JSON reporting and a chronological split. These are implementation design choices. Additional report formats shown in the proposal diagram can follow if needed for the academic submission. Confirm the operating point, policy bundle, analysis margins and generative provider during development, then freeze the applicable configuration before evaluation. The prototype remains usable with deterministic reporting while the controlled generation path is evaluated.
