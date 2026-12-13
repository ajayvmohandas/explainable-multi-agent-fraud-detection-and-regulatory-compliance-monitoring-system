# FraudTrace

**Multi-Agent Payment Fraud Detection and Compliance Monitoring**

Research title — **Explainable Multi Agent System for Intelligent Fraud Detection and Regulatory Compliance Monitoring**

**Contents** · [Abstract](#abstract) · [Introduction](#1-introduction) · [Literature](#2-literature-and-rationale-for-the-design) · [Methodology](#3-dataset-and-research-methodology) · [Architecture](#4-system-architecture-and-implementation) · [Application](#5-application-and-explainability) · [Results](#6-results) · [Verification](#7-verification-and-reproducibility) · [Discussion](#8-discussion-limitations-and-future-work) · [Conclusion](#9-conclusion) · [Dissertation structure](#10-dissertation-structure-and-supporting-evidence) · [References](#references)

## Abstract

Payment fraud detection requires identifying rare fraudulent transactions while keeping the volume of alerts manageable. Reviewers also need to reconstruct why a transaction was escalated and what information was available when the recommendation was made. This project developed FraudTrace, a browser-based research prototype that combines supervised fraud scoring, unsupervised anomaly detection, business risk calculation, simulated policy checks, human case review and evidence-linked reporting. The system assigns these tasks to specialised software agents within a deterministic workflow. It also provides model-level SHAP explanations and an optional Microsoft Foundry integration that selects short, evidence-backed explanations for the user interface.

The study used all 590,540 labelled IEEE-CIS transactions in a stratified 80/20 development and test design. Both sets retained approximately 3.499% fraud. The stratified test contained 118,108 transactions, including 4,133 labelled frauds. The selected ensemble achieved average precision of 0.7689, ROC-AUC of 0.9568, precision of 79.53%, recall of 66.37% and F1 of 0.7236. At the frozen threshold of 0.31171, it found 2,743 frauds among 3,449 alerts. Adaptive routing executed 45.09% fewer applicable checks and missed 6,482 experimental warnings. Fraud escalation recall was 76.29% in always-run and 74.62% in adaptive mode. Warm p95 latency was 60.5 ms and 57.7 ms, respectively. The measured coverage loss supports keeping always-run as the default.

**Keywords** · payment fraud detection, IEEE-CIS, multi-agent systems, calibrated ensemble, anomaly detection, SHAP, simulated compliance, audit evidence, human review

## 1. Introduction

### 1.1 Background and problem statement

Electronic payments generate transaction histories that can support earlier fraud detection. Fraud is a minority outcome, and the relationship between available features and fraud can change over time. A detector tuned to recover more fraudulent transactions can also produce more legitimate transactions for manual investigation. The case for an operational workbench is that reviewing an alert requires a record of the model score, relevant evidence, applicable rules and the action taken. Temporal validation and precision–recall analysis are therefore central to this study. [Dal Pozzolo et al., 2018](https://doi.org/10.1109/TNNLS.2017.2736643) · [Davis & Goadrich, 2006](https://doi.org/10.1145/1143844.1143874)

In FraudTrace, a transaction can also need review because a policy rule fired or because evidence is missing. The project addresses how to combine those checks with a model prediction and make the resulting decision inspectable. For example, a low fraud probability can coexist with a review recommendation when the transaction carries a card and address proxy and the single-transaction submission has no earlier payments with which to evaluate the repeat-payment rule. Storing both the score and the rule finding makes the reason for review explicit.

### 1.2 Research aim and objectives

**Aim.** Develop and evaluate an explainable multi-agent application for payment fraud detection and simulated compliance monitoring using a stratified IEEE-CIS benchmark.

1. Build a reproducible pipeline for identity joins, missingness, and disjoint stratified fitting, calibration, selection and test partitions.
2. Compare Logistic Regression, Random Forest and XGBoost, construct a calibrated ensemble and measure an independent Isolation Forest signal.
3. Implement transaction intake, risk calculation, versioned policy rules, evidence-based routing, alerting and human review through a web application.
4. Explain model outputs with SHAP, reconstruct decisions from the recorded workflow and test evidence-constrained summaries and report drafts.
5. Quantify the fraud detection trade-offs at frozen thresholds and matched operating points, and measure the effect of adaptive routing on warning coverage and latency.
6. Evaluate the ensemble and component rankings at a common review workload.

### 1.3 Research questions

- **RQ1. Predictive performance.** How does the calibrated ensemble compare with its component models on a common stratified test?
- **RQ2. Workflow routing.** How much rule work can adaptive routing remove, and what happens to fraud-escalation recall, warning coverage and coordinator latency?
- **RQ3. Explainability and auditability.** Which parts of a decision can a reviewer reconstruct from model attributions, risk arithmetic, rule findings and linked events? How can a language model summarise those facts within a verifiable output contract?
- **RQ4. Review workload.** How many frauds does each ranking retrieve at the ensemble's observed alert volume?

### 1.4 Scope and contribution

The application supports single-transaction assessment, historical replay, review queues, model comparison, explanations, case disposition and approved PDF and JSON exports. Its research contribution is the implementation and paired evaluation of this end-to-end workflow. The policy rules are versioned experimental checks. The benchmark provides payment fraud labels, anonymised features and relative transaction times. Real regulatory case outcomes, verified customer identities, payment authorisation and live screening services are outside the study scope.

## 2. Literature and rationale for the design

- **Temporal evaluation and class imbalance.** Dal Pozzolo et al. (2018) describe practical fraud-detection constraints including imbalanced data, changing transaction patterns and delays in obtaining labels. Their work motivates the project’s chronological evaluation and the need to discuss availability of historical fraud labels. Davis and Goadrich (2006) explain why precision–recall analysis is informative when positives are rare. [Fraud-detection study](https://doi.org/10.1109/TNNLS.2017.2736643) · [Precision–recall and ROC curves](https://doi.org/10.1145/1143844.1143874)
- **Supervised learning.** Logistic Regression supplies a linear comparator. Random Forest combines diverse decision trees and XGBoost adds trees sequentially to optimise a regularised objective. The application compares them under one temporal protocol and uses calibrated probabilities in its ensemble. [Breiman, 2001](https://doi.org/10.1023/A:1010933404324) · [Chen & Guestrin, 2016](https://arxiv.org/abs/1603.02754)
- **Anomaly detection.** Isolation Forest identifies observations that tend to be isolated with relatively short tree paths. FraudTrace expresses its result as a percentile relative to a calibration cohort. The supervised and anomaly outputs represent different quantities and enter the business risk calculation separately. [Liu et al., 2008](https://doi.org/10.1109/ICDM.2008.17)
- **Multi-agent systems.** Wooldridge and Jennings (1995) provide a conceptual basis for agents with defined responsibilities that act on their environment. FraudTrace operationalises that idea through specialised functions with a coordinator, shared assessment data and persistent evidence. The implemented architecture is centrally orchestrated and the agents execute fixed responsibilities. [Wooldridge & Jennings, 1995](https://doi.org/10.1017/S0269888900008122)
- **Explainable AI and governance.** SHAP attributes an individual model output to its inputs. A financial reviewer can also need access to rule logic, decision thresholds and procedural evidence. FraudTrace uses SHAP for the model outputs and captures the rest of the decision in a structured trace. [Lundberg & Lee, 2017](https://proceedings.neurips.cc/paper_files/paper/2017/hash/8a20a8621978632d76c43dfd28b67767-Abstract.html) · [Černevičienė & Kabašinskas, 2024](https://doi.org/10.1007/s10462-024-10854-8)
- **RegTech and generative AI.** FATF discusses how technology can support AML/CFT processes and the challenges of implementation. It provides context for auditability, data quality and human control. The NIST generative AI profile motivates output validation and data minimisation in the summary feature. These sources inform the design principles behind the prototype’s experimental rules and review workflow. [FATF, 2021](https://www.fatf-gafi.org/content/fatf-gafi/en/publications/Digitaltransformation/Opportunities-challenges-new-technologies-for-aml-cft.html) · [Autio et al., 2024](https://doi.org/10.6028/NIST.AI.600-1)

**Research gap addressed by this project.** A classifier benchmark establishes how well model scores rank labelled fraud. The workbench adds the questions of how that score is used, what independent policy evidence changes the recommendation, what is gained or lost by skipping checks, and what a reviewer can reconstruct after the fact. The study tests those questions together using paired workflows, frozen model artefacts and case-level evidence.

## 3. Dataset and research methodology

### 3.1 Data source and unit of analysis

The study uses the IEEE Computational Intelligence Society fraud detection competition data provided by Vesta and distributed on Kaggle. A payment transaction is the unit of analysis. `TransactionID` is the join and source-record key, `TransactionDT` is elapsed time in seconds from an undisclosed origin, `TransactionAmt` is the amount in the dataset’s units, `ProductCD` is a categorical product code, and `isFraud` is the binary training label. Product codes and anonymised feature values should retain their dataset names when their real-world meanings are undisclosed. [IEEE-CIS competition data](https://www.kaggle.com/competitions/ieee-fraud-detection/data)

- **Labelled training release.** 590,540 transactions, with 20,663 labelled frauds (3.50%) and 569,877 non-frauds. Of those transactions, 144,233 have an identity row and 446,307 have none.
- **Competition test release.** 506,691 transactions, with 141,907 matching identity rows and 364,784 transactions without an identity row. The release supplies inputs for demonstrations and replay. Its fraud labels are unavailable for evaluating this project.
- **Local validation.** The pipeline verifies schemas, unique transaction keys, time ordering and one-to-one joins. It streams transaction rows in chunks and left-joins identity data. It normalises field names such as `id-01` to `id_01`. The validation report records file hashes, null counts, join coverage and zero orphan identity rows for both splits. The matching records retain their original missing values until preprocessing. [Data validation](artifacts/data-validation.json) · [Data pipeline](fraud_system/data.py)

### 3.2 Stratified 80/20 design

The labelled archive was randomly partitioned by transaction and stratified by the fraud label with split seed 43. Each development partition and the test kept the original class proportions to whole-record precision. All test labels were set aside for the benchmark. The final test includes transactions across the observation period.

| Partition | Share | Transactions | Fraud | Non-fraud | Fraud prevalence |
| --- | --- | --- | --- | --- | --- |
| Fitting | 70% | 413,378 | 14,464 | 398,914 | 3.499% |
| Calibration | 5% | 29,527 | 1,033 | 28,494 | 3.498% |
| Selection | 5% | 29,527 | 1,033 | 28,494 | 3.498% |
| Test | 20% | 118,108 | 4,133 | 113,975 | 3.499% |

[Split and evaluation protocol](artifacts/evaluations/v007/protocol.json)

### 3.3 Feature engineering and preprocessing

The standard input set combines transaction amount, selected anonymised `C`, `D`, `M` and `V` fields, product, card network and category, purchaser and recipient email domains, device type and selected `id_*` fields. Derived features include log amount, presence of an identity record and completeness across the selected identity fields. The system accepts `DeviceInfo` as descriptive context. Model inputs follow the persisted feature schema.

Numeric preprocessing fits a median imputer and standard scaler. Categorical preprocessing keeps up to 12 categories per field with at least five fitting observations and uses separate missing and unknown categories. These fitted artefacts are reused at inference. `TransactionID` provides lineage. `card1` and `addr1` support grouping as anonymised proxies and modelled fit-cohort reference features. A proxy match can represent multiple real-world entities.

The selected enhanced feature profile adds sine and cosine encodings of relative day and week phase, the fractional part of the amount, selected `D` fields anchored to relative transaction day and missingness indicators. It also derives the log frequency of card, address and card/address groups and the deviation from each group’s mean log amount. Reference groups require at least five observations in the fitting cohort. These offline reference features and the online rule’s 900-second repeat-payment count use distinct sources and time horizons. [Feature schema](artifacts/models/v007/preprocessing/schema.json) · [Enhanced feature code](fraud_system/transaction_features.py)

### 3.4 Model development and versioning

Candidate configurations were evaluated using two shuffled stratified folds within the fitting partition. Each fold fitted its own preprocessor and selected candidates by mean validation average precision. The median best XGBoost iteration set the number of final boosting rounds. The final estimators were fitted anew on all fitting rows. Bagging and boosting allow the tree components to capture interactions among anonymised inputs (Breiman, 2001; Friedman, 2002).

- **Logistic Regression.** LBFGS, inverse regularisation strength 0.15 and class weighting set to `balanced`.
- **Random Forest.** 48 trees, maximum depth 23 and at least 5 records per leaf, with square-root feature sampling.
- **XGBoost.** CPU histogram construction, depth 8, learning rate 0.075, minimum child weight 10, L2 penalty 6, positive-class weight 2 and 380 boosting rounds.
- **Isolation Forest.** 90 trees with up to 512 observations per tree. The detector fits unlabeled features from the fitting partition, with percentiles estimated from calibration records (Liu, Ting and Zhou, 2008).

Sigmoid and isotonic calibrators were fitted on the calibration partition and compared on the selection partition by Brier loss (Silva Filho et al., 2023). The manifest records the selected parameters, partition descriptors, dependencies and checksums for the source and fitted artifacts. [Training manifest](artifacts/models/v007/manifest.json)

The selected ensemble weights isotonic-calibrated XGBoost at 87.5% and isotonic-calibrated Random Forest at 12.5%. Logistic Regression uses sigmoid calibration and its probability contributes to component disagreement. Its fraud-ensemble weight is zero.

The frozen cutoff of 0.31171 achieved 79.93% precision, 65.54% recall and a 2.87% alert rate on the selection partition. The rule takes the higher of the cutoff for a 10% alert budget and the highest cutoff recovering at least 65% of selection frauds. The budget takes priority when both constraints cannot be met. Isolation Forest flags the 97th calibration reference percentile independently of the classifier flag. [Frozen scoring settings](artifacts/models/v007/scoring.json)

### 3.5 Evaluation measures

- **Model ranking.** Average precision (AP) summarises precision as recall increases across thresholds. ROC-AUC measures ranking across the positive and negative classes. AP is distinct from precision measured at one threshold.
- **Classification.** Precision is `TP / (TP + FP)`, recall is `TP / (TP + FN)`, accuracy is `(TP + TN) / N`, and F1 is the harmonic mean of precision and recall. Report the threshold, confusion counts and alert volume with these metrics. Brier loss measures probability error as the mean squared difference between predicted probability and label. Isolation Forest uses a percentile score, so its benchmark reports ranking and threshold performance without a Brier probability loss.
- **Workflow.** Fraud-escalation recall is the share of labelled frauds recommended for review or blocking by the complete workflow. Warning recall measures the share of warnings from always-run mode discovered by the adaptive workflow. Record rule evaluations, missed warnings, scenario outcomes, warm latency and throughput. These denominators differ from the classifier metrics.
- **Explainability and reporting.** Evaluate model additivity, feature stability, decision evidence coverage and validation of generated report sections. Record the coverage rubric separately from any study of how human reviewers use the explanations. [Evaluation code](fraud_system/evaluation.py)

## 4. System architecture and implementation

### 4.1 Components and data flow

FraudTrace uses a React and TypeScript front end built with Vite. React Router handles screens, TanStack Query manages API data and polling, and Apache ECharts renders evaluation charts. FastAPI exposes a versioned REST API, validates requests with Pydantic and produces the OpenAPI contract used by the front end. Uvicorn serves the API. SQLAlchemy and Psycopg access PostgreSQL, and Alembic manages schema migrations. A separate Python worker loads the configured model bundle and processes database-backed jobs. The modelling stack includes pandas, NumPy, scikit-learn, XGBoost and SHAP. ReportLab generates PDF exports.

```mermaid
flowchart LR
    Data[IEEE-CIS datasets] --> Train[Offline validation and model development]
    Train --> Bundle[Versioned model and policy bundle]
    Train --> Eval[Saved holdout evaluations]
    UI[FraudTrace browser interface] --> API[FastAPI service]
    Eval --> API
    API <--> DB[(PostgreSQL cases, jobs and evidence)]
    DB <--> Worker[Version-aware Python worker]
    Bundle --> Worker
    Data -->|Historical replay| Worker
    Worker -->|Curated decision facts| Foundry[Optional Microsoft Foundry summary]
    Foundry -->|Selected fact IDs| Worker
    Worker -->|Validated report draft| DB
    Reviewer[Human reviewer] --> UI
```

An operator submits a validated transaction or a replay request. The API creates a job and returns an HTTP 202 acknowledgement. The worker picks up the job for its bundle version, evaluates the transaction and persists the assessment, events and any alert. The interface polls job status and opens the associated case run. A failed scoring step produces an incomplete assessment that can be reviewed. Replay reads the selected dataset split in chronological order, including earlier warm-up rows for velocity, and records a checkpoint and quarantine counts. The replay API accepts 1–5,000 rows per request and optional bounds on the relative transaction time. [API implementation](fraud_system/api.py) · [Worker](fraud_system/worker.py) · [OpenAPI contract](artifacts/openapi.json)

### 4.2 Agent responsibilities

1. **Monitoring** creates the feature snapshot and records amount, product, identity coverage and the availability of earlier transactions.
2. **Fraud Detection** applies the fitted transformations and supervised models, calibrates component probabilities and records the ensemble probability, component disagreement and classifier decision.
3. **Anomaly Detection** scores the prepared transaction with Isolation Forest and records how unusual it is relative to the calibration cohort.
4. **Business Risk Assessment** combines the fraud probability, anomaly percentile and amount and velocity signals. It returns a risk band and the points contributed by each available factor.
5. **Compliance** applies the experimental mandatory and enhanced rules. Each finding includes the rule identity, applicability, comparison, threshold, result, reason and policy version.
6. **Coordinator** applies routing and outcome precedence. It records the full or reduced route, overrides, recommendation and reasons.
7. **Explainability** makes the process evidence available with the assessment and supports queued local SHAP attributions. For a single transaction with configured Foundry credentials, it also queues a short summary.
8. **Alerting** registers a review alert when the recommendation calls for human review and records when no alert is needed.
9. **Reporting** prepares an evidence-linked draft for a selected case run. A reviewer approves the exact report version before export.

These responsibilities execute as code under the coordinator and worker. Typed results pass between stages. The model bundle fixes the predictive and policy configuration for a run. The agents receive shared transaction context and use the evidence store to preserve their actions. [Workflow](fraud_system/workflow.py) · [Policy](fraud_system/policy.py) · [Worker and downstream jobs](fraud_system/worker.py)

### 4.3 Risk score, policy and review decision

Let `P` be the calibrated ensemble fraud probability, `A` the anomaly percentile scaled to `[0, 1]`, and `B` the business signal. The coordinator records `Risk = 100 × (0.65P + 0.25A + 0.10B)`. For `B`, an amount of at least 450 contributes 0.75 and four or more earlier payments within 900 seconds for the same card/address proxy contribute 0.25. The assessed score is low below 30, medium from 30 to below 65 and high from 65. It is incomplete if core scoring evidence is unavailable. The gauge displays this composite score on a 0–100 scale. Its accompanying fraud probability field displays `P`.

The versioned experimental policy `simulation-1` defines five rules.

- **`INPUT_EVIDENCE` — mandatory.** Check the availability of the core scoring evidence. Missing outputs trigger an unknown finding and review.
- **`HIGH_AMOUNT` — mandatory.** Warn when the amount reaches 1,000 dataset units.
- **`RAPID_REPEAT` — enhanced.** Warn when at least four payments occurred within the preceding 900 seconds for the same `card1` and `addr1` proxy. Use strictly earlier timestamps. An absent proxy makes the rule inapplicable. A present proxy with unavailable history yields an unknown finding.
- **`UNUSUAL_PATTERN` — enhanced.** Warn at or above the 90th percentile of the anomaly reference.
- **`SIMULATED_MATCH` — enhanced.** A positive match explicitly supplied in a synthetic fixture gives a blocking recommendation. This exercises the policy branch using a test field.

Findings distinguish `PASS`, `WARN`, `FAIL`, `UNKNOWN`, `NOT_APPLICABLE` and `SKIPPED_BY_POLICY`. A confirmed synthetic block takes precedence. Otherwise, fraud or anomaly threshold crossings, a spread of at least 0.25 between component model probabilities, medium or high risk, missing required evidence or applicable policy findings can lead to `REVIEW`. Cleared assessments can result in `APPROVE_SIMULATED`, presented as **Continue monitoring**. The review status and human disposition are recorded separately from the system recommendation. Amount cutoffs and missing-history findings document conditions that may require human investigation.

**Always-run mode** evaluates every applicable rule and is the default in the application. **Adaptive mode** always evaluates mandatory rules and can skip enhanced checks for a low-band assessment with no override. Overrides include incomplete scoring, fraud or anomaly flags, material model disagreement, a known proxy with missing history, mandatory findings and explicitly synthetic fixtures. A skipped check is visible in the trace. [Risk and routing policy](fraud_system/policy.py) · [Frozen configuration](artifacts/models/v007/scoring.json)

### 4.4 Persistence, access and audit trail

- **Transaction and run lineage.** A transaction source and identifier establish lineage. One case can have multiple runs with different timestamps, bundles or modes. Each run retains the assessed input snapshot, assessment and output references. An earlier run remains available after reassessment.
- **Evidence events.** Per-run events record their sequence, relevant parent evidence IDs, agent, status, reason, elapsed time, input fingerprint, version metadata and output. `TransactionDT` preserves the relative source chronology and UTC timestamps describe processing and review activity. The event chain identifies the data underlying the recommendation and the report.
- **Access roles.** The operator submits scores and replays. The investigator and reviewer can claim, annotate and escalate cases and request explanations and reports. The reviewer records a disposition and approves report drafts. Reviewers and auditors can download approved reports. The auditor can read the case and evidence records.
- **Integrity and recovery.** The API uses salted password hashes, HTTP-only session cookies, role checks and CSRF validation for authenticated mutations. Idempotency keys guard supported write requests against repeated submission. Workers claim jobs with leases and retry interrupted work. Version checks guard concurrent review and report updates. A readiness check tests that the configured bundle has an available worker. Bundle loading verifies hashes before reading fitted artefacts. [Database schema](fraud_system/db.py) · [Security and case endpoints](fraud_system/api.py) · [Worker recovery](fraud_system/worker.py)

## 5. Application and explainability

### 5.1 Workbench screens and a demonstration sequence

The application displays **FraudTrace** above its smaller subtitle. The left navigation provides **Fraud Prediction**, **Model & Thresholds**, **Data** and **Settings**, with a drawer on smaller screens. Data opens Monitoring, Transactions, Alerts and Replay. The case screen shows run history, assessment, rule findings, evidence, feature contributions, review actions and reports. Model & Thresholds presents benchmark metrics including Accuracy, operating thresholds, precision–recall and ROC curves, and interpretability results. Settings provides account controls and the header has a help menu.

1. Sign in as the operator, open **Fraud Prediction**, and select an ID in **Load sample record** or enter valid transaction fields. The sample fills supported inputs including available advanced `C`, `D`, `M`, `V` and identity fields.
2. Select **Analyze transaction**. The interface shows the risk gauge and band, estimated fraud probability, model threshold, model flag, recommended action and the short **Why this decision** explanation. The recent assessments list links to previous runs. Editing a sample and submitting it creates a manual simulation with its own lineage. The application marks manual form submissions as synthetic fixtures and the policy routes those runs to review.
3. Compare the low-band **Continue monitoring** example with a low-band **Review** example. Use the case trace to locate the policy finding that changes the recommendation.
4. Run a short historical replay. Inspect alert history, queue progress and velocity evidence. The same case data can be inspected across runs and workflow modes.
5. Open an escalated case as an investigator or reviewer and inspect its evidence. Record a reviewer disposition, generate a report draft, approve it and export it. The auditor can retrieve the approved output. [Sidebar](artifacts/verification/fraudtrace-left-navigation.png) · [Sample dropdown](artifacts/verification/fraudtrace-sample-selection.png)

### 5.2 The five assessment samples

The prediction form offers five IEEE-CIS competition test records, one per product code. Selecting a sample loads its supported values, and submitting it creates a new assessment using the active bundle. These unlabelled records illustrate input handling and case evidence. Model performance is measured on the separate labelled stratified test. [Sample inputs](ui/src/predictionSample.ts) · [Frozen evaluation](artifacts/evaluations/v007/report.json)

### 5.3 Three sources of explanations

**Local model attributions.** FraudTrace computes SHAP for the positive class of each supervised component using fitted preprocessing. Logistic Regression uses LinearSHAP in log-odds units. Random Forest uses TreeSHAP for uncalibrated class probability and XGBoost uses TreeSHAP for its raw margin. The implementation sums one-hot contributions by feature origin and displays the 12 largest absolute contributions plus a remainder. It checks that the baseline plus contributions reconstructs the raw output to within 0.004. These attributions describe each component’s prediction in its own units. The interface also stores calibrated component scores and ensemble arithmetic. [Local attribution code](fraud_system/explain.py) · [SHAP paper](https://proceedings.neurips.cc/paper_files/paper/2017/hash/8a20a8621978632d76c43dfd28b67767-Abstract.html)

**Process evidence.** The trace explains the recommendation with the model decision, anomaly percentile, risk contributions, rule findings, routing path and review reasons. For example, the explanation for sample 3663895 can state that the fraud probability was below the model threshold and that earlier payments were unavailable for a required check. This operational rationale draws on the policy state and history availability. Model attribution addresses which inputs influenced the classifier output. [Evidence workflow](fraud_system/workflow.py) · [Case and recommendation UI](ui/src/DecisionExplanation.tsx)

**Microsoft Foundry.** For individual transactions, a worker can use the configured model deployment to select and order two or three identifiers from a prewritten set of recorded decision facts. The service receives short sentences about the risk, threshold comparison, decision and relevant reason codes. Raw payment features, identity fields and transaction identifiers stay local. The worker requires distinct known identifiers including the action and a supporting reason when available. It renders the original sentences after validation. The user can read the local summary while the request is pending. Missing credentials, endpoint or service errors and invalid output leave a local explanation available. The optional integration uses a configured Chat Completions or Responses endpoint. Responses requests set `store=false`. The score, recommendation and audit data are determined by the local pipeline. [Foundry integration](fraud_system/foundry.py) · [Verified UI example](artifacts/verification/fraudtrace-foundry-verified.png) · [Microsoft Responses documentation](https://learn.microsoft.com/en-us/azure/foundry/openai/how-to/responses)

### 5.4 Draft reports and export approval

The report generator snapshots the decision, model and risk evidence, experimental policy findings and recorded human review for a selected run. The four report sections refer to evidence event IDs. The deterministic template is available locally. An optional loopback Ollama-compatible generator can order those sections. The validator requires the exact verified section titles, text, values and evidence references and falls back to the deterministic output after invalid or unavailable generation. This integration is distinct from the Foundry summary in Fraud Prediction. The report captures the model and policy versions, and a reviewer approves the report version for PDF and JSON export. [Report generation](fraud_system/reporting.py) · [Approved full-model PDF evidence](artifacts/verification/approved-full-model-report.pdf)

## 6. Results

### 6.1 Stratified holdout and matched review workload

**Predictive performance.** The stratified test contained 118,108 transactions, including 4,133 labelled frauds. The selected ensemble achieved average precision of 0.7689, ROC-AUC of 0.9568, precision of 79.53%, recall of 66.37% and F1 of 0.7236. At the frozen threshold of 0.31171, it found 2,743 frauds among 3,449 alerts.

| Model | Average precision | ROC-AUC | Accuracy | Precision | Recall | F1 | Brier loss |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Calibrated ensemble | 0.7689 | 0.9568 | 98.23% | 79.53% | 66.37% | 0.7236 | 0.01416 |
| XGBoost | 0.7566 | 0.9563 | 89.96% | 24.28% | 88.29% | 0.3809 | 0.01421 |
| Random Forest | 0.7062 | 0.9423 | 92.95% | 30.94% | 82.29% | 0.4497 | 0.01605 |
| Logistic Regression | 0.3446 | 0.8463 | 90.59% | 20.05% | 56.54% | 0.2960 | 0.02751 |
| Isolation Forest | 0.0845 | 0.7002 | 94.22% | 12.17% | 10.50% | 0.1127 | — |
| Constant fitted prevalence | 0.0350 | 0.5000 | 96.50% | 0.00% | 0.00% | 0.0000 | 0.03377 |

Average precision describes ranking across thresholds. The alert precision in the table is the share of fraud among alerts at each model's frozen cutoff. Isolation Forest uses reference percentiles. The constant fitted-prevalence score provides a discrimination baseline.

| Model | Cutoff | Alerts | TP | FP | TN | FN | False-positive rate | False-negative rate |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Calibrated ensemble | 0.31171 | 3,449 | 2,743 | 706 | 113,269 | 1,390 | 0.62% | 33.63% |
| XGBoost | 0.04069 | 15,027 | 3,649 | 11,378 | 102,597 | 484 | 9.98% | 11.71% |
| Random Forest | 0.05224 | 10,991 | 3,401 | 7,590 | 106,385 | 732 | 6.66% | 17.71% |
| Logistic Regression | 0.06340 | 11,658 | 2,337 | 9,321 | 104,654 | 1,796 | 8.18% | 43.46% |
| Isolation Forest | 0.97000 | 3,567 | 434 | 3,133 | 110,842 | 3,699 | 2.75% | 89.50% |
| Constant fitted prevalence | 0.50000 | 0 | 0 | 0 | 113,975 | 4,133 | 0.00% | 100.00% |

**Review workload.** The following retrospective comparison fixes alert volumes at the ensemble's test alert count. It does not determine the deployed threshold.

| Model | Alerts | Frauds found | False alerts | Precision | Recall |
| --- | --- | --- | --- | --- | --- |
| Calibrated ensemble | 3,449 | 2,743 | 706 | 79.53% | 66.37% |
| Isolation Forest | 3,449 | 415 | 3,034 | 12.03% | 10.04% |
| Logistic Regression | 3,449 | 1,433 | 2,016 | 41.55% | 34.67% |
| Random Forest | 3,449 | 2,574 | 875 | 74.63% | 62.28% |
| XGBoost | 3,449 | 2,741 | 708 | 79.47% | 66.32% |

**Identity coverage.** Average precision was 0.8697 among 28,732 records with identity data and 0.6433 among 89,376 without it. The cohorts also differ in fraud prevalence and composition.

**Orchestration effectiveness.** Adaptive routing executed 45.09% fewer applicable checks and missed 6,482 experimental warnings. Fraud escalation recall was 76.29% in always-run and 74.62% in adaptive mode. Warm p95 latency was 60.5 ms and 57.7 ms, respectively. The measured coverage loss supports keeping always-run as the default.

| Measure | Always-run | Adaptive |
| --- | --- | --- |
| Applicable rule checks | 459,261 | 252,180 |
| Warnings recorded | 13,470 | 6,988 |
| Warning recall | 100.00% | 51.88% |
| Cases escalated | 16,124 | 9,669 |
| Labelled frauds escalated | 3,153 | 3,084 |
| Fraud escalation recall | 76.29% | 74.62% |
| Missed warnings | 0 | 6,482 |
| Warm p95 latency | 60.5 ms | 57.7 ms |

The evaluation used strictly earlier observations for historical velocity, including earlier raw transactions from outside the test sample. The paired timing measures the local scoring and coordination path. [Frozen evaluation](artifacts/evaluations/v007/report.json)

**Explainability and reporting.** Component SHAP with the case trace met all five evidence criteria in 18 of 18 sampled cases. The maximum component additivity error was 2.9e-06. The template fallback produced the report sections in 18 of 18 reporting cases. The isolated PostgreSQL suite passed all 28 tests and verified score parity, replay, explanation, reviewer approval and PDF export. [Software verification](artifacts/verification/v007/test-results.txt) · [Approved example](artifacts/verification/v007/approved-report.pdf)

**Interpretation and validity.** The random stratified holdout estimates performance on held-out transactions drawn from the same observation period. Records across partitions can share time periods or anonymised attributes. A later independent labelled cohort would be required to establish performance under temporal shift. The policy findings concern simulated controls, and the explanation checks evaluate numerical fidelity and evidence coverage.

## 7. Verification and reproducibility

### 7.1 Software verification

Component SHAP with the case trace met all five evidence criteria in 18 of 18 sampled cases. The maximum component additivity error was 2.9e-06. The template fallback produced the report sections in 18 of 18 reporting cases. The isolated PostgreSQL suite passed all 28 tests and verified score parity, replay, explanation, reviewer approval and PDF export. [Software verification](artifacts/verification/v007/test-results.txt) · [Approved example](artifacts/verification/v007/approved-report.pdf)

### 7.2 Environment and repeatable steps

Native and Compose startup use `v007` by default. A fresh run uses the labelled CSVs, a new immutable bundle version and the recorded stratification seed. The evaluator verifies the source hashes and recorded membership before scoring. [Reproduction commands](README.md#repeat-the-stratified-evaluation) · [Split and evaluation protocol](artifacts/evaluations/v007/protocol.json)

## 8. Discussion, limitations and future work

### 8.1 Interpretation of the research questions

- **RQ1.** The stratified test contained 118,108 transactions, including 4,133 labelled frauds. The selected ensemble achieved average precision of 0.7689, ROC-AUC of 0.9568, precision of 79.53%, recall of 66.37% and F1 of 0.7236. At the frozen threshold of 0.31171, it found 2,743 frauds among 3,449 alerts.
- **RQ2.** Adaptive routing executed 45.09% fewer applicable checks and missed 6,482 experimental warnings. Fraud escalation recall was 76.29% in always-run and 74.62% in adaptive mode. Warm p95 latency was 60.5 ms and 57.7 ms, respectively. The measured coverage loss supports keeping always-run as the default.
- **RQ3.** The process trace supplies risk arithmetic and policy reasons that a component attribution cannot express. The structural rubric demonstrates evidence completeness in the evaluated cases. The Foundry contract tests the selection of permitted facts and the integration evidence demonstrates delivery to the UI. The project has no measured reviewer comprehension or investigation time outcomes.
- **RQ4.** The comparison at the ensemble alert count evaluates how many frauds each score could prioritise under a common review capacity. The frozen cutoffs serve the separate purpose of measuring each model's recorded operating behaviour.

### 8.2 Limits on generalisation and implications for governance

- **Dataset validity.** The random stratified holdout estimates performance on held-out transactions drawn from the same observation period. Records across partitions can share time periods or anonymised attributes. A later independent labelled cohort would be required to establish performance under temporal shift. The policy findings concern simulated controls, and the explanation checks evaluate numerical fidelity and evidence coverage.
- **Feature availability and label latency.** The quality of a manual assessment depends on which supported features and historical context are available. The entity-history experiments assume earlier labels are accessible after the fitting period. Real investigations may confirm fraud after a delay. A prospective design should represent that delay and use only information available at the event time.
- **Threshold and prevalence shift.** An alert budget was used during selection. The realised alert rate can differ on later transactions. A cost-sensitive evaluation could combine business costs, alert capacity, fraud losses and customer friction at comparable operating points. This project measures alert workload and observed fraud detection without estimating financial return.
- **Human and operational validity.** The benchmark measures programmatic evidence coverage and local timing. A user study would be needed to evaluate reviewer comprehension, reliance, review time and decision quality. Load testing would be needed to measure latency and recovery with concurrent users, production-scale storage and remote explanation requests.
- **Privacy and fairness.** The implementation keeps the original benchmark fields in the local workflow when generating Foundry summaries and exposes a small set of decision facts. Role controls and review approval support oversight. The benchmark lacks verified protected attributes and real-world customer identifiers for a demographic fairness assessment. Identity-availability cohorts are a feature-coverage comparison. [FATF technology report](https://www.fatf-gafi.org/content/fatf-gafi/en/publications/Digitaltransformation/Opportunities-challenges-new-technologies-for-aml-cft.html) · [NIST generative AI risk profile](https://doi.org/10.6028/NIST.AI.600-1)

### 8.3 Future research

1. Evaluate the frozen configuration prospectively on a new time period, track model and alert-volume drift and study recalibration with delayed labels.
2. Assess deployable entity-history features with realistic identity linking, data availability and label latency. Compare feature groups and fitting-window lengths in controlled ablations.
3. Investigate review-cost-sensitive thresholds and alert budgets with feedback from fraud operations. Separate model flags from workflow escalations when estimating queue demand.
4. Compare explanation formats with human investigators using blinded task-based measures of evidence comprehension, decision time and decision quality.
5. Test adaptive routing on costly optional checks and measure warning coverage, system load and quality together. Preserve mandatory checks and explicit handling of missing evidence.
6. Extend the policy library with authorised compliance-domain evidence, reviewed rules and representative validation cases. Assess the effects and operational requirements before any live use.

## 9. Conclusion

The application integrates scoring, simulated policy checks, explanation and reviewer-approved reporting. The selected calibrated ensemble is evaluated on the common stratified holdout. Always-run remains the default under the measured policy coverage and runtime. The random stratified holdout estimates performance on held-out transactions drawn from the same observation period. Records across partitions can share time periods or anonymised attributes. A later independent labelled cohort would be required to establish performance under temporal shift. The policy findings concern simulated controls, and the explanation checks evaluate numerical fidelity and evidence coverage.

## 10. Dissertation structure and supporting evidence

1. **Introduction.** Use the research problem, aim, objectives, questions, scope and contribution in Section 1. State that the study evaluates payment fraud and experimental policy monitoring.
2. **Literature review.** Build on the topics and references in Section 2. Compare study design, data and label availability, evaluation measures, explainability and the role of human review. Tie each strand to a decision in the implementation or evaluation.
3. **Methodology.** Use Section 3 for the stratified partition counts, preprocessing, model selection, calibration and threshold selection. [Split and evaluation protocol](artifacts/evaluations/v007/protocol.json)
4. **Design and implementation.** Use Sections 4 and 5 for the architecture, agent responsibilities, risk formula, rule precedence, access roles and evidence flow. Include the architecture diagram and a short case walkthrough. A low-band review case is a suitable illustration of evidence-based policy escalation. [Prediction and sample selection](artifacts/verification/fraudtrace-sample-selection.png) · [Foundry explanation](artifacts/verification/fraudtrace-foundry-verified.png)
5. **Results.** Use Section 6 for holdout scores, common alert volume, paired policy checks, explanation evidence and report verification. [Frozen evaluation](artifacts/evaluations/v007/report.json)
6. **Discussion and conclusion.** Answer each question using Sections 8 and 9. Discuss missing information, sample validity, human usability and unrealised performance targets. Distinguish measured outcomes from proposed future work.
7. **Appendices.** Include the feature schema, frozen configuration, split protocol, example evidence events and approved report. [Split and evaluation protocol](artifacts/evaluations/v007/protocol.json) · [Approved example](artifacts/verification/v007/approved-report.pdf)

Supporting figures include the stratified split diagram, system architecture, held-out precision–recall and ROC curves, paired policy results and an evidence-linked report page. Label any demonstration capture with the bundle used to generate it.

## References

- Autio, C., Schwartz, R., Dunietz, J., Jain, S., Stanley, M., Tabassi, E., Hall, P., & Roberts, K. (2024). *Artificial intelligence risk management framework: Generative artificial intelligence profile* (NIST AI 600-1). National Institute of Standards and Technology. [NIST and DOI](https://doi.org/10.6028/NIST.AI.600-1)
- Breiman, L. (2001). *Random forests*. Machine Learning, 45, 5–32. [Publisher and DOI](https://doi.org/10.1023/A:1010933404324)
- Chen, T., & Guestrin, C. (2016). *XGBoost: A scalable tree boosting system*. Proceedings of the 22nd ACM SIGKDD International Conference on Knowledge Discovery and Data Mining, 785–794. [DOI](https://doi.org/10.1145/2939672.2939785) · [Authors’ preprint](https://arxiv.org/abs/1603.02754)
- Černevičienė, J., & Kabašinskas, A. (2024). *Explainable artificial intelligence (XAI) in finance: A systematic literature review*. Artificial Intelligence Review, 57, 216. [Publisher and DOI](https://doi.org/10.1007/s10462-024-10854-8)
- Dal Pozzolo, A., Boracchi, G., Caelen, O., Alippi, C., & Bontempi, G. (2018). *Credit card fraud detection: A realistic modeling and a novel learning strategy*. IEEE Transactions on Neural Networks and Learning Systems, 29(8), 3784–3797. [DOI](https://doi.org/10.1109/TNNLS.2017.2736643)
- Davis, J., & Goadrich, M. (2006). *The relationship between Precision-Recall and ROC curves*. Proceedings of the 23rd International Conference on Machine Learning, 233–240. [DOI](https://doi.org/10.1145/1143844.1143874)
- Financial Action Task Force. (2021). *Opportunities and challenges of new technologies for AML/CFT*. [FATF report](https://www.fatf-gafi.org/content/fatf-gafi/en/publications/Digitaltransformation/Opportunities-challenges-new-technologies-for-aml-cft.html)
- Howard, A., Bouchon-Meunier, B., Huang, C., inversion, Lei, J., Lynn@Vesta, Marcus2010, & Abbass, H. (2019). *IEEE-CIS Fraud Detection* [Competition dataset]. Kaggle. [Competition](https://www.kaggle.com/competitions/ieee-fraud-detection) · [Data description](https://www.kaggle.com/competitions/ieee-fraud-detection/data)
- Liu, F. T., Ting, K. M., & Zhou, Z.-H. (2008). *Isolation forest*. Proceedings of the Eighth IEEE International Conference on Data Mining, 413–422. [IEEE and DOI](https://doi.org/10.1109/ICDM.2008.17)
- Lundberg, S. M., & Lee, S.-I. (2017). *A unified approach to interpreting model predictions*. Advances in Neural Information Processing Systems, 30. [Proceedings](https://proceedings.neurips.cc/paper_files/paper/2017/hash/8a20a8621978632d76c43dfd28b67767-Abstract.html)
- Microsoft. (n.d.). *Use the Azure OpenAI Responses API*. Microsoft Learn. [Official documentation](https://learn.microsoft.com/en-us/azure/foundry/openai/how-to/responses)
- Wooldridge, M., & Jennings, N. R. (1995). *Intelligent agents: Theory and practice*. The Knowledge Engineering Review, 10(2), 115–152. [Publisher and DOI](https://doi.org/10.1017/S0269888900008122)
