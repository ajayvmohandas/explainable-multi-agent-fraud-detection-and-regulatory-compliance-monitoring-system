# FraudTrace

**Multi-Agent Payment Fraud Detection and Compliance Monitoring**

Research title — **Explainable Multi Agent System for Intelligent Fraud Detection and Regulatory Compliance Monitoring**

**Contents** · [Abstract](#abstract) · [Introduction](#1-introduction) · [Literature](#2-literature-and-rationale-for-the-design) · [Methodology](#3-dataset-and-research-methodology) · [Architecture](#4-system-architecture-and-implementation) · [Application](#5-application-and-explainability) · [Results](#6-results) · [Verification](#7-verification-and-reproducibility) · [Discussion](#8-discussion-limitations-and-future-work) · [Conclusion](#9-conclusion) · [Dissertation structure](#10-dissertation-structure-and-supporting-evidence) · [References](#references)

## Abstract

Payment fraud detection requires identifying rare fraudulent transactions while keeping the volume of alerts manageable. Reviewers also need to reconstruct why a transaction was escalated and what information was available when the recommendation was made. This project developed FraudTrace, a browser-based research prototype that combines supervised fraud scoring, unsupervised anomaly detection, business risk calculation, simulated policy checks, human case review and evidence-linked reporting. The system assigns these tasks to specialised software agents within a deterministic workflow. It also provides model-level SHAP explanations and an optional Microsoft Foundry integration that selects short, evidence-backed explanations for the user interface.

The study used all 590,540 labelled IEEE-CIS training transactions across separate chronological fitting, calibration, selection and test windows. The selected application ensemble, `v004`, combines calibrated XGBoost and Random Forest predictions. On the final 118,108 transactions it achieved average precision of 0.5073, ROC-AUC of 0.9050, precision of 29.99% and recall of 63.14% at its frozen threshold. On 88,581 shared holdout transactions it detected 60 more frauds than `v003` at the same alert count. The expanded-feature research ensemble reached 65.27% precision and 59.97% recall at its frozen cutoff under different assumptions about available evidence. Adaptive routing saved 43.33% of applicable checks in the final workload while lowering warning and fraud-escalation recall and increasing warm p95 latency. The default runs all applicable checks.

**Keywords** · payment fraud detection, IEEE-CIS, multi-agent systems, calibrated ensemble, anomaly detection, SHAP, simulated compliance, audit evidence, human review

## 1. Introduction

### 1.1 Background and problem statement

Electronic payments generate transaction histories that can support earlier fraud detection. Fraud is a minority outcome, and the relationship between available features and fraud can change over time. A detector tuned to recover more fraudulent transactions can also produce more legitimate transactions for manual investigation. The case for an operational workbench is that reviewing an alert requires a record of the model score, relevant evidence, applicable rules and the action taken. Temporal validation and precision–recall analysis are therefore central to this study. [Dal Pozzolo et al., 2018](https://doi.org/10.1109/TNNLS.2017.2736643) · [Davis & Goadrich, 2006](https://doi.org/10.1145/1143844.1143874)

In FraudTrace, a transaction can also need review because a policy rule fired or because evidence is missing. The project addresses how to combine those checks with a model prediction and make the resulting decision inspectable. For example, a low fraud probability can coexist with a review recommendation when the transaction carries a card and address proxy and the single-transaction submission has no earlier payments with which to evaluate the repeat-payment rule. Storing both the score and the rule finding makes the reason for review explicit.

### 1.2 Research aim and objectives

**Aim.** Design, implement and evaluate an explainable multi-agent payment fraud and simulated compliance monitoring workbench using chronological IEEE-CIS transactions.

1. Build a reproducible data pipeline that validates and joins the transaction and identity records, retains missing identity data and separates fitting, calibration, selection and evaluation by time.
2. Compare Logistic Regression, Random Forest and XGBoost, construct a calibrated ensemble and measure an independent Isolation Forest signal.
3. Implement transaction intake, risk calculation, versioned policy rules, evidence-based routing, alerting and human review through a web application.
4. Explain model outputs with SHAP, reconstruct decisions from the recorded workflow and test evidence-constrained summaries and report drafts.
5. Quantify the fraud detection trade-offs at frozen thresholds and matched operating points, and measure the effect of adaptive routing on warning coverage and latency.
6. Investigate the feasibility of achieving precision and recall above 80% at a single threshold using a richer feature set and a larger fitting window.

### 1.3 Research questions

- **RQ1. Predictive performance.** How does the enhanced calibrated ensemble compare with its component models and the earlier ensemble on later transactions, including at matched alert volumes and matched recall?
- **RQ2. Workflow routing.** How much rule work can adaptive routing remove, and what happens to fraud-escalation recall, warning coverage and coordinator latency?
- **RQ3. Explainability and auditability.** Which parts of a decision can a reviewer reconstruct from model attributions, risk arithmetic, rule findings and linked events? How can a language model summarise those facts within a verifiable output contract?
- **RQ4. Operating target.** Can a richer feature pipeline and a larger fitting window support precision and recall above 80% at one threshold on the same held-out transactions?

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

### 3.2 Chronological design

The selected `v004` protocol splits all labelled transactions into 413,378 for fitting, 29,527 for calibration, 29,527 for selection and 118,108 for testing. These are chronological windows of 70%, 5%, 5% and 20%. The latest 88,581 transactions form the common test cohort with the reference bundles. The earlier windows below document the reference protocol. A separate random stratified 80/20 run preserves the approximately 3.499% fraud share in each partition and measures within-period performance. [Selected split](artifacts/research/chronological-80-20/split.json) · [Stratified benchmark](artifacts/research/stratified-80-20/results.json)

The study uses a quantitative prototype evaluation. The full labelled release contributes to four consecutive windows, each with a different role. The default split boundaries are 8,745,772, 11,246,605 and 13,151,840 relative seconds. Records sharing a timestamp stay on the same side of each boundary.

1. **Model fitting, earliest 60%.** 354,324 transactions with 11,988 frauds. Used to fit preprocessing, historical references and models, with expanding time-ordered folds for hyperparameter selection.
2. **Calibration, next 15%.** 88,581 transactions with 3,575 frauds. Used to fit probability calibrators and the anomaly reference distribution.
3. **Model and threshold selection, next 10%.** 59,054 transactions with 2,017 frauds. Used to compare calibrators, select ensemble weights and freeze decision thresholds.
4. **Final holdout, latest 15%.** 88,581 transactions with 3,083 frauds (3.48%). Used for the published evaluation. Observed holdout timestamps range from 13,151,880 to 15,811,131 relative seconds.

Thus, the standard models fit their parameters on 354,324 rows and the study uses all 590,540 labelled rows for its full protocol. Final holdout labels are unavailable to the fitting, calibration and selection stages. The enhanced and earlier bundles share the same holdout, enabling paired comparisons. Multiple research iterations describe performance on this one benchmark. A fresh temporal cohort would be needed to estimate performance independently after those iterations. [Split counts](artifacts/data-validation.json) · [Training manifest](artifacts/models/v003/manifest.json) · [Evaluation protocol](artifacts/evaluations/v003/protocol.json)

### 3.3 Feature engineering and preprocessing

The standard input set combines transaction amount, selected anonymised `C`, `D`, `M` and `V` fields, product, card network and category, purchaser and recipient email domains, device type and selected `id_*` fields. Derived features include log amount, presence of an identity record and completeness across the selected identity fields. The system accepts `DeviceInfo` as descriptive context. Model inputs follow the persisted feature schema.

Numeric preprocessing fits a median imputer and standard scaler. Categorical preprocessing keeps up to 12 categories per field with at least five fitting observations and uses separate missing and unknown categories. These fitted artefacts are reused at inference. `TransactionID` provides lineage. `card1` and `addr1` support grouping as anonymised proxies and modelled fit-cohort reference features. A proxy match can represent multiple real-world entities.

The enhanced `v003` profile adds sine and cosine encodings of relative day and week phase, the fractional part of the amount, selected `D` fields anchored to relative transaction day and missingness indicators. It also derives the log frequency of card, address and card/address groups and the deviation from each group’s mean log amount. Reference groups require at least five observations in the fitting cohort. These offline reference features and the online rule’s 900-second repeat-payment count use distinct sources and time horizons. [Feature schema](artifacts/models/v003/preprocessing/schema.json) · [Enhanced feature code](fraud_system/transaction_features.py)

### 3.4 Model development and versioning

- **`v001`** is a smoke bundle built from limited chronological windows to exercise the application and integration path. Full performance claims use `v002` and `v003`.
- **`v002`** is the full reference model. Its ensemble weights were 12.5% Logistic Regression, 25% Random Forest and 62.5% XGBoost. Its frozen fraud threshold was 0.073184.
- **`v003`** is the earlier enhanced workbench bundle. The search used two expanding temporal folds within the fitting window, mean average precision for model selection, and median best iteration across the selected XGBoost folds. The run used random seed 42 and six training threads.
- **`v004`** is the selected application bundle. It refits the `v003` estimator settings on the larger chronological fitting window and refits its calibrators and selection settings. It weights calibrated XGBoost at 87.5% and calibrated Random Forest at 12.5%. Logistic Regression provides a comparator and a component of the disagreement signal. The frozen ensemble cutoff is 0.08257. [Selected manifest](artifacts/models/v004/manifest.json) · [Selected scoring settings](artifacts/models/v004/scoring.json)

The selected `v003` settings were as follows.

- **Logistic Regression.** `C=0.15`, balanced class weights, `lbfgs`, 500 maximum iterations and tolerance `0.002`. Retained for standalone comparison, disagreement calculation and attribution.
- **Random Forest.** 48 estimators, depth 23, minimum five observations per leaf, square-root feature sampling and default class weights.
- **XGBoost.** 278 final rounds, depth 8, learning rate `0.075`, minimum child weight 10, L2 regularisation `6`, row subsampling `0.90`, column subsampling `0.88` and positive class weight `1`. It uses histogram trees with 128 bins and precision–recall evaluation for early stopping in tuning.
- **Isolation Forest.** 90 trees with a maximum of 512 observations per tree. A sorted calibration reference maps the direction-normalised anomaly score to a percentile. The anomaly flag uses the 97th percentile. The policy’s unusual-pattern warning separately starts at the 90th percentile.

In `v003`, Logistic Regression and XGBoost selected isotonic calibration and Random Forest selected sigmoid calibration. In `v004`, both tree models selected sigmoid calibration and Logistic Regression selected isotonic calibration. Both methods were fitted on the calibration window and compared using Brier loss on the selection window. A grid of convex weights was compared by selection average precision. Selection used a 10% alert-budget ceiling and a 65% recall target. The `v004` cutoff attained 37.42% precision, 65.06% recall and a 6.10% alert rate on the selection window. The chronological training protocol retained the observed transactions and their labels. [Training code](fraud_system/learning.py) · [Selected scoring configuration](artifacts/models/v004/scoring.json)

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

**Always-run mode** evaluates every applicable rule and is the default in the application. **Adaptive mode** always evaluates mandatory rules and can skip enhanced checks for a low-band assessment with no override. Overrides include incomplete scoring, fraud or anomaly flags, material model disagreement, a known proxy with missing history, mandatory findings and explicitly synthetic fixtures. A skipped check is visible in the trace. [Risk and routing policy](fraud_system/policy.py) · [Frozen configuration](artifacts/models/v003/scoring.json)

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
5. Open an escalated case as an investigator or reviewer and inspect its evidence. Record a reviewer disposition, generate a report draft, approve it and export it. The auditor can retrieve the approved output. [Sidebar](artifacts/verification/fraudtrace-left-navigation.png) · [Sample dropdown](artifacts/verification/fraudtrace-sample-selection.png) · [Accuracy benchmark view](artifacts/verification/fraudtrace-evaluation-accuracy.png)

### 5.2 The five assessment samples

The dropdown contains five IEEE-CIS competition test records, one per product code. The following results are fresh local `v003` calculations for the same dataset records using always-run, single-transaction context. The labels low, medium and high describe model-derived bands. The records have no public fraud labels.

- **3668280, product C.** Amount 30.003, estimated fraud probability 0.89%, risk 20.35/100, low, **Continue monitoring**. An absent address prevents formation of the repeat-payment proxy, so that rule is inapplicable.
- **3668439, product H.** Amount 450.00, estimated fraud probability 19.60%, risk 44.50/100, medium, **Review**. The fraud probability exceeds the model threshold and the amount reaches the business risk contribution cutoff.
- **3680216, product R.** Amount 175.00, estimated fraud probability 91.80%, risk 84.09/100, high, **Review**. The fraud flag and the anomaly finding both support escalation.
- **3671738, product S.** Amount 400.00, estimated fraud probability 93.25%, risk 84.55/100, high, **Review**. The fraud flag, high risk and unusual-pattern warning support escalation.
- **3663895, product W.** Amount 68.95, estimated fraud probability 0.56%, risk 17.40/100, low, **Review**. The card/address proxy is available and its earlier payments are unavailable in the single-record test. The policy records the unknown repeat-payment finding and routes the case to review. [Sample inputs](ui/src/predictionSample.ts) · [Rule implementation](fraud_system/policy.py)

### 5.3 Three sources of explanations

**Local model attributions.** FraudTrace computes SHAP for the positive class of each supervised component using fitted preprocessing. Logistic Regression uses LinearSHAP in log-odds units. Random Forest uses TreeSHAP for uncalibrated class probability and XGBoost uses TreeSHAP for its raw margin. The implementation sums one-hot contributions by feature origin and displays the 12 largest absolute contributions plus a remainder. It checks that the baseline plus contributions reconstructs the raw output to within 0.004. These attributions describe each component’s prediction in its own units. The interface also stores calibrated component scores and ensemble arithmetic. [Local attribution code](fraud_system/explain.py) · [SHAP paper](https://proceedings.neurips.cc/paper_files/paper/2017/hash/8a20a8621978632d76c43dfd28b67767-Abstract.html)

**Process evidence.** The trace explains the recommendation with the model decision, anomaly percentile, risk contributions, rule findings, routing path and review reasons. For example, the explanation for sample 3663895 can state that the fraud probability was below the model threshold and that earlier payments were unavailable for a required check. This operational rationale draws on the policy state and history availability. Model attribution addresses which inputs influenced the classifier output. [Evidence workflow](fraud_system/workflow.py) · [Case and recommendation UI](ui/src/DecisionExplanation.tsx)

**Microsoft Foundry.** For individual transactions, a worker can use the configured model deployment to select and order two or three identifiers from a prewritten set of recorded decision facts. The service receives short sentences about the risk, threshold comparison, decision and relevant reason codes. Raw payment features, identity fields and transaction identifiers stay local. The worker requires distinct known identifiers including the action and a supporting reason when available. It renders the original sentences after validation. The user can read the local summary while the request is pending. Missing credentials, endpoint or service errors and invalid output leave a local explanation available. The optional integration uses a configured Chat Completions or Responses endpoint. Responses requests set `store=false`. The score, recommendation and audit data are determined by the local pipeline. [Foundry integration](fraud_system/foundry.py) · [Verified UI example](artifacts/verification/fraudtrace-foundry-verified.png) · [Microsoft Responses documentation](https://learn.microsoft.com/en-us/azure/foundry/openai/how-to/responses)

### 5.4 Draft reports and export approval

The report generator snapshots the decision, model and risk evidence, experimental policy findings and recorded human review for a selected run. The four report sections refer to evidence event IDs. The deterministic template is available locally. An optional loopback Ollama-compatible generator can order those sections. The validator requires the exact verified section titles, text, values and evidence references and falls back to the deterministic output after invalid or unavailable generation. This integration is distinct from the Foundry summary in Fraud Prediction. The report captures the model and policy versions, and a reviewer approves the report version for PDF and JSON export. [Report generation](fraud_system/reporting.py) · [Approved full-model PDF evidence](artifacts/verification/approved-full-model-report.pdf)

## 6. Results

### 6.1 Holdout benchmarks for the enhanced bundle

On the primary 118,108-transaction test, `v004` achieved AP 0.5073, ROC-AUC 0.9050, 93.66% accuracy, 29.99% precision, 63.14% recall and F1 0.4067. It caught 2,566 frauds with 5,989 false alerts. On the final 88,581 transactions held out by both ensembles, AP improved from 0.4959 to 0.5155. At the same 8,264 alerts the new ranking recovered 2,114 frauds, compared with 2,054. It needed 807 fewer alerts to reach the earlier fraud count of 2,054. At its frozen cutoff, the new bundle traded 70 fewer fraud recoveries for 1,672 fewer alerts on that shared cohort. [Primary test](artifacts/evaluations/v004/report.json) · [Shared holdout](artifacts/research/chronological-80-20/comparison.json)

The random stratified experiment reached AP 0.7493, precision 78.14% and recall 64.70% on its own holdout. It estimates within-period performance. The equal-class sampling experiment reached AP 0.4828 on the original-prevalence chronological holdout, compared with 0.5073 for `v004`. [Stratified benchmark](artifacts/research/stratified-80-20/results.json) · [Equal-class comparison](artifacts/research/chronological-80-20/class-balanced/comparison.json)

The frozen thresholds listed below apply to the earlier `v003` forecast on 88,581 holdout transactions. AP and ROC-AUC use the full ranking. Accuracy, precision, recall and F1 refer to the individual model’s frozen threshold. The three component models use their own thresholds, which yield different numbers of flags on the holdout.

- **Logistic Regression**, threshold `0.10628` — AP 0.2042, ROC-AUC 0.8128, accuracy 86.99%, precision 14.74%, recall 57.28%, F1 23.45% and Brier loss 0.03685.
- **Random Forest**, threshold `0.06938` — AP 0.4725, ROC-AUC 0.8765, accuracy 87.60%, precision 17.64%, recall 69.83%, F1 28.17% and Brier loss 0.02413.
- **XGBoost**, threshold `0.05482` — AP 0.4744, ROC-AUC 0.8983, accuracy 89.69%, precision 21.01%, recall 71.07%, F1 32.43% and Brier loss 0.02393.
- **Calibrated ensemble**, threshold `0.07948` — AP 0.4959, ROC-AUC 0.8998, accuracy 91.83%, precision 24.85%, recall 66.62%, F1 36.20% and Brier loss 0.02350. The classifier flagged 8,264 transactions (9.33%), yielding 2,054 true positives, 6,210 false positives, 79,288 true negatives and 1,029 false negatives.
- **Isolation Forest**, threshold at the 97th reference percentile — AP 0.0892, ROC-AUC 0.7104, accuracy 93.08%, precision 12.99%, recall 17.35% and F1 14.86% against the fraud label. This benchmark shows how often unusual patterns coincide with labelled fraud. Its high accuracy and low recall occur together because negatives dominate the dataset and the anomaly threshold flags a small share of observations. [Full v003 benchmark](artifacts/evaluations/v003/report.json)

### 6.2 Comparison with the full reference bundle

At its frozen threshold the `v002` ensemble had AP 0.4466, ROC-AUC 0.8811, accuracy 88.32%, precision 18.40%, recall 68.57% and F1 29.01%. Its 11,490 flags included 2,114 true positives and 9,376 false positives. It produced 76,122 true negatives and 969 false negatives. The `v003` frozen operating point reduced false alerts by 3,166 and detected 60 fewer labelled frauds. The AP increase of approximately 0.0493 describes the ranking gain across thresholds. The difference between the two frozen operating points also reflects their respective thresholds.

The report compares both rankings under matched constraints using chronological order to break ties.

- **Same number of frauds detected.** For 2,114 true positives and 68.57% recall, `v003` needed 9,062 alerts and achieved 23.33% precision. It generated 6,948 false positives. That is 2,428 fewer false alerts than `v002` at the same recall.
- **Same 11,490 alerts.** `v003` recovered 2,254 of the 3,083 frauds, giving 73.11% recall and 19.62% precision. This is 140 more recovered frauds than `v002` at that alert volume.
- **Same 5% review budget.** Both rankings take 4,429 alerts. `v003` achieved 38.74% precision and 55.66% recall, compared with 33.35% precision and 47.91% recall for `v002`.

These matched points are retrospective analyses of ranking quality. The application uses the threshold stored in its configured bundle. [v002 evaluation](artifacts/evaluations/v002/report.json) · [Paired operating points in the v003 evaluation](artifacts/evaluations/v003/report.json)

### 6.3 Identity availability and feature coverage

On the primary `v004` test set, the 23,769 transactions with an identity row yielded AP 0.6904 and recall 80.58%. The 94,339 transactions without an identity row yielded AP 0.2398 and recall 42.17%. Comparison of the uncalibrated Logistic Regression feature sets gave AP 0.2704 for the full inputs and 0.1295 for the restricted inputs. The differences reflect both feature coverage and the characteristics of the evaluated transactions. [Primary cohort and feature analysis](artifacts/evaluations/v004/report.json)

The holdout cohort with an identity row contains 18,668 transactions and 1,763 frauds. The `v003` ensemble reached AP 0.6947, 34.57% precision and 85.88% recall in that cohort. The cohort without an identity row contains 69,913 transactions and 1,320 frauds. Its AP was 0.1706, precision 13.90% and recall 40.91%. Both cohorts use the same frozen threshold. The cohorts differ in fraud prevalence and available features. The comparison measures performance in those two cohorts. Estimating the causal effect of supplying identity fields would require a different experimental design.

In a supplementary feature-coverage check, the uncalibrated full Logistic Regression reached AP 0.2466, compared with 0.1284 for Logistic Regression restricted to amount, log amount, identity-presence and completeness signals, product, card network and category, and device type. The test supports the value of the wider feature set within this protocol. Manual inputs can leave many of those features unavailable. [Cohorts and restricted-feature analysis](artifacts/evaluations/v003/report.json)

### 6.4 Adaptive routing and performance

The workflow evaluation runs always-run and adaptive policy against the same chronological cases and model outputs. It uses daily relative-time blocks and 120 bootstrap repetitions for paired loss intervals. The evaluation protocol targets at most a one percentage point loss in fraud-escalation recall and warning recall, zero missed critical or mandatory findings in the boundary fixtures, and at least a 10% reduction in warm p95 latency.

The final `v004` run found 16,637 warnings in always-run and 9,952 in adaptive mode. The adaptive route saved 199,549 applicable checks, missed 6,685 warnings and reduced fraud escalation recall from 70.00% to 66.31%. Warm p95 increased from 48.7 ms to 52.5 ms. Always-run keeps the warning coverage measured by the paired evaluation. [Primary workflow results](artifacts/evaluations/v004/report.json)

- **`v003` always-run** evaluated 345,036 rules and raised 12,634 rule warnings. It recommended escalation for 16,854 transactions, including 2,200 labelled frauds (71.36% escalation recall). Warm p50 latency was 60.9 ms and p95 was 68.4 ms.
- **`v003` adaptive** evaluated 199,123 rules, about 42.3% fewer, and raised 8,625 rule warnings. It recommended escalation for 12,847 transactions, including 2,147 labelled frauds (69.64% escalation recall). It captured 68.27% of always-run warnings and missed 4,009. Warm p50 was 61.9 ms and p95 was 70.3 ms. The recorded 95% paired loss intervals were 1.12–2.46 percentage points for escalation recall and 25.81–37.56 points for warning recall.
- **Scenario checks** covered amounts below, at and above the 1,000 cutoff, missing proxy history, an enhanced warning that adaptive mode can skip and a confirmed synthetic block. The boundary fixtures recorded zero critical or mandatory misses. The lost enhanced warning demonstrates the route’s intended trade-off.
- **Earlier `v002` evaluation** reduced checks from 345,036 to 202,058. Escalation recall went from 72.40% to 70.61%, warning recall was 67.81% and p95 was 88.1 ms for always-run and 83.0 ms for adaptive. The gains in rule count and the v002 latency measurement were insufficient for the predefined acceptance limits. Always-run remains the application default.

The archived timing covers the local scoring and coordination path on the benchmark machine. The `v003` protocol used 32 cases and two repetitions with cold and warm measurements. Rule evaluation used little time compared with feature preparation and supervised scoring. A separate paired engineering check on 24 competition test records repeated twice used the same preprocessed inputs and measured p95 of 65.7 ms with threaded Random Forest prediction and 52.8 ms with sequential single-row prediction, with identical fraud probabilities. The check excludes database work and Foundry response time. [v003 benchmark protocol](artifacts/evaluations/v003/protocol.json) · [v003 timings and scenarios](artifacts/evaluations/v003/report.json) · [Engineering check](README.md#measured-study-results)

### 6.5 Joint precision and recall experiments

The research CLI explored whether a broader feature set and more fitting data could achieve both metrics **strictly above 80% at one threshold**. It selected 86 candidate `V` fields through univariate signal checks on the earliest 45,000 training rows, added categorical frequency features, and built proxy counts, mean log-amount differences and smoothed prior fraud rates from labelled fitting rows. When constructing fitting features for a record, historical fraud information came from earlier weeks only. Calibration, selection and holdout rows used the completed fitting-window references. This assumes prior labels were available at scoring time, so the result motivates a future label-delay simulation. The study blends sigmoid-calibrated XGBoost candidates with the `v003` scores. The selection window chooses weights and a threshold by maximising the smaller of precision and recall, using AP to break weight-selection ties.

- **Standard fit experiment.** Fit, calibration, selection and holdout counts were 354,324, 88,581, 59,054 and 88,581. The blend used 12.5% `v003`, 37.5% depth-6 XGBoost and 50.0% depth-9 XGBoost. The candidate reached AP 0.5781. Its frozen threshold of 0.19474 yielded 50.65% precision and 56.99% recall, with 1,757 true positives among 3,469 alerts. In the holdout sweep, the highest recall above 80% precision was 44.18%, and the highest precision above 80% recall was 17.48%. [Standard research run](artifacts/evaluations/precision-recall-target-study.json)
- **Larger fit experiment.** The split was 75% fitting, 5% calibration, 5% selection and 15% holdout, with 442,905, 29,527, 29,527 and 88,581 records. The candidate was 87.5% depth-8 XGBoost and 12.5% `v003`. It reached AP 0.6362. Its frozen threshold of 0.23899 yielded 60.68% precision and 58.77% recall, with 1,812 true positives among 2,986 alerts. In the holdout sweep, the highest recall above 80% precision was 49.37%, and the highest precision above 80% recall was 24.00%. [Larger-fit research run](artifacts/evaluations/precision-recall-larger-fit-study.json)

The experiments found no threshold at which both measures met the target. The same retrospective sweep for `v003` obtained 27.57% recall above 80% precision and 14.64% precision above 80% recall. A threshold changes the number and mix of alerts. Achieving both goals requires a ranking that separates fraud and legitimate transactions more effectively. The research candidates used additional features and modelling choices. The application benchmark and demonstration still use `v003`. The combined changes across the research configurations also limit attribution of the improvement to the larger fit window alone. [Research implementation](fraud_system/precision_study.py)

The subsequent tuned experiment used 460,621 fitting rows, 20,669 calibration rows and 20,669 selection rows. The search compared six XGBoost configurations and candidate blends with `v003`. The selection window chose a blend of 75% depth-9, 12.5% depth-7 and 12.5% depth-8 XGBoost with a cutoff of `0.25848`. On the shared 88,581-row holdout, the frozen model achieved **97.50% accuracy, 65.27% precision and 59.97% recall**, with average precision of 0.6638. It flagged 2,833 transactions, including 1,849 labelled frauds. All three threshold-based metrics exceeded 50%. An additional detected fraud would have put recall above the 60% stretch target. The fitted research model uses expanded fields and fitting-period fraud history. [Tuned benchmark](artifacts/evaluations/precision-recall-tuned-study.json) · [Initial tuned benchmark](artifacts/evaluations/precision-recall-tuned-initial.json)

The individual model study used the same chronological windows and selected a separate configuration and cutoff for each model. On the 88,581-row holdout, quantile-binned Logistic Regression achieved **96.81% accuracy, 54.13% precision and 54.85% recall**. Random Forest achieved **97.14% accuracy, 58.90% precision and 59.33% recall**. Standalone XGBoost achieved **97.49% accuracy, 65.34% precision and 59.55% recall**. Isolation Forest, fitted without fraud labels and with historical fraud-rate inputs excluded, achieved **90.19% accuracy, 13.93% precision and 35.13% recall** against the fraud label. [Individual model benchmark](artifacts/evaluations/individual-model-study.json)

### 6.6 Explanation and reporting results

In the selected `v004` run, SHAP attributions and the process trace together met all five evidence criteria in the 20 sampled cases. The maximum component additivity error was 0.0000038. Both the report template and its generator-disabled fallback returned four sections per case. Separate PostgreSQL integration tests completed scoring, review, approval and PDF export using the selected bundle. [Explanation and reporting evaluation](artifacts/evaluations/v004/report.json) · [Verification report](artifacts/verification/v004/approved-report.pdf)

The `v003` explanation rubric sampled 20 observed strata across true class, classifier output, risk band and identity availability. The rubric covers model score explanation, risk arithmetic, rule findings, routing and review reason. By its definition, SHAP alone accounts for one of the five criteria. SHAP with the process trace covered all five criteria in each sampled case. The largest component additivity error was approximately `0.0000043`, below the implementation tolerance. The report also records stability under a 1% amount perturbation, alternate Logistic Regression explanation background and verified classifier-threshold crossings for tested hypothetical amount changes. These are implementation checks of evidence coverage and arithmetic fidelity.

Grouped permutation importance was measured on a seeded holdout sample of 800 records using AP. Shuffling `C1` and `C2` together dropped AP by about 0.155 on average over three repeats. Shuffling `C1` alone dropped it by about 0.150. Correlation between features can change permutation importance. Both SHAP and permutation results describe the fitted model’s dependence on the available features and are unsuitable for causal inference.

The archived reporting benchmark evaluated the deterministic template and generator-disabled fallback on 20 `v003` cases. The separate saved Foundry screenshot demonstrates the short-summary integration. Saved integration outputs also include an approved full-model PDF and a 24-record HTTP replay under `v002`, with 18 events on the reviewed run and three model attributions. The corresponding local dashboard-read p95 was 34.1 ms in that verification run. User-rated usefulness, live generator time savings and effect on investigator decisions were unmeasured. [Interpretability results](artifacts/evaluations/v003/interpretability.json) · [Evidence rubric and reporting benchmark](artifacts/evaluations/v003/report.json) · [HTTP replay verification](artifacts/verification/http-replay.json)

## 7. Verification and reproducibility

### 7.1 Software verification

- **Unit, contract and integration tests** passed all 26 checks against the selected `v004` bundle. Coverage includes model-specific chronological boundaries, fit-only feature references, threshold ties, matched operating points, replay, idempotency, job retry, score parity, evidence validation, reviewer approval and report export. Foundry contract tests cover evidence-based summaries and deterministic fallback. The run recorded a test-client dependency deprecation warning. [Verification results](artifacts/verification/v004/test-results.txt) · [Approved test report](artifacts/verification/v004/approved-report.pdf)
- **PostgreSQL integration scenarios** cover data replay, model parity, access permissions, idempotency, job retries, bundle checksum rejection, evidence validation, rule boundaries and the report workflow. The workspace retains verification outputs from earlier runs, including a `v001` database copy check in which 15 cases, 39 runs, 683 evidence events, four reports and four reviews matched between the source and restored copy. [Integration tests](tests/test_application.py) · [Database restoration evidence](artifacts/verification/restore.json)
- **UI and API contract** use a generated TypeScript client schema. The project build type-checks the front end before creating the production build. The README documents generating the OpenAPI contract, running the front end and testing with an isolated PostgreSQL database. [OpenAPI schema](artifacts/openapi.json) · [Verification instructions](README.md#verification)

### 7.2 Environment and repeatable steps

The local setup uses Python 3.12, Node 18.18+ or Node 20, and PostgreSQL 17. The API usually listens on `127.0.0.1:8000`, and the Vite interface on `127.0.0.1:5173`. The API and worker share the database and active model version. A separate worker for an older bundle can serve jobs attached to that version. Native and Compose configurations default to `v004`. `FRAUD_DATABASE_URL` selects the database. The optional Foundry settings are `FOUNDRY_ENDPOINT`, `FOUNDRY_DEPLOYMENT` and `FOUNDRY_API_KEY`, supplied on the worker side. [Installation and launch steps](README.md#quick-start) · [Compose configuration](compose.yaml)

To rerun the modelling workflow, install the pinned requirements, put the original competition files in the configured data directory, validate and optionally prepare the training split, then train and evaluate using the project CLI. The commands below use a new version as an example. Bundle versions are immutable, so choose an unused identifier for a fresh run. Retain the original evaluation JSON and model manifest alongside the rerun.

```powershell
$fraudPython = '.\.venv\Scripts\python.exe'
& $fraudPython -m fraud_system validate-data
& $fraudPython -m fraud_system prepare --split train
& $fraudPython -m fraud_system train --version v007 --enhanced
& $fraudPython -m fraud_system evaluate --version v007 --baseline v002
```

The generic CLI example uses the original reference windows. The selected 80/20 protocol and its artifacts are recorded by the dedicated experiment runner. The separate `precision-study` research paths expect the referenced `v003` bundle and matching source data. Reproducibility depends on source checksums, feature schemas, random seed, dependency versions, data splits, versioned thresholds, evaluation protocol and benchmark hardware. The selected manifest records Python 3.12.0, scikit-learn 1.8.0, XGBoost 3.3.0 and SHAP 0.52.0 among its dependencies. [80/20 runner](artifacts/research/chronological-80-20/experiment.py) · [Pinned dependencies](requirements.txt) · [Selected manifest](artifacts/models/v004/manifest.json)

## 8. Discussion, limitations and future work

### 8.1 Interpretation of the research questions

- **RQ1.** The selected `v004` ensemble improved AP from 0.4959 to 0.5155 on the shared test cohort and recovered 60 additional frauds at the same alert count. Its frozen threshold reduced the number of alerts and recovered fewer frauds than the earlier frozen threshold. The study reports both ranking gains and the change in review load. Precision, recall and confusion counts qualify overall accuracy in this low-prevalence dataset.
- **RQ2.** Adaptive routing removed 43.33% of applicable checks in the `v004` experiment, while losing warning coverage, reducing fraud-escalation recall and increasing warm p95 latency. The measured rules were cheap relative to model inference. The evaluation supports always-run for this implementation.
- **RQ3.** The process trace supplies risk arithmetic and policy reasons that a component attribution cannot express. The structural rubric demonstrates evidence completeness in the evaluated cases. The Foundry contract tests the selection of permitted facts and the integration evidence demonstrates delivery to the UI. The project has no measured reviewer comprehension or investigation time outcomes.
- **RQ4.** Additional features and the larger fitting configuration improved average precision and reached a higher precision operating point. At the frozen threshold of the larger study, 1,271 of the 3,083 labelled frauds fell below the cutoff. The 80% joint target remained unmet. The experiment supplies a documented performance boundary for the tested configurations and conditions.

### 8.2 Limits on generalisation and implications for governance

- **Dataset validity.** The results describe one anonymised public dataset and one final time window. Other payment populations, attack patterns, periods and institutions may differ, especially in the coverage of identity and enrichment data. The study can measure fraud-labelled outcomes, experimental rule behaviour and evidence capture. Measuring regulatory effectiveness requires jurisdiction-specific rules, appropriate outcomes and institutional validation.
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

The application demonstrates a research workflow from transaction submission and chronological replay to scoring, simulated policy evaluation, explanation and human-approved reporting. The selected ensemble improved fraud ranking and reduced false alerts at matched recall on the common IEEE-CIS holdout. The expanded-feature experiment improved ranking under a wider evidence set and fell short of the joint precision and recall target. The routing experiment found that selectively skipping enhanced checks reduced warning coverage and increased warm p95 latency. The recorded evidence supports reconstruction of individual decisions and comparison of these operating trade-offs.

## 10. Dissertation structure and supporting evidence

1. **Introduction.** Use the research problem, aim, objectives, questions, scope and contribution in Section 1. State that the study evaluates payment fraud and experimental policy monitoring.
2. **Literature review.** Build on the topics and references in Section 2. Compare study design, data and label availability, evaluation measures, explainability and the role of human review. Tie each strand to a decision in the implementation or evaluation.
3. **Methodology.** Use Section 3 for provenance, temporal partitions, preprocessing, model selection, calibration, threshold selection and evaluation measures. Include the chronological split counts and name which data are allowed in each step. [Dataset validation](artifacts/data-validation.json) · [Selected split specification](artifacts/research/chronological-80-20/split.json) · [Training manifest](artifacts/models/v004/manifest.json)
4. **Design and implementation.** Use Sections 4 and 5 for the architecture, agent responsibilities, risk formula, rule precedence, access roles and evidence flow. Include the architecture diagram and a short case walkthrough. A low-band review case is a suitable illustration of evidence-based policy escalation. [Prediction and sample selection](artifacts/verification/fraudtrace-sample-selection.png) · [Foundry explanation](artifacts/verification/fraudtrace-foundry-verified.png)
5. **Results.** Use the held-out model metrics, confusion counts, matched operating points, paired workflow checks and explanation rubric from Section 6. Label figures with their bundle, cohort, threshold or fixed alert volume. Document the evidence assumptions of each study. [Selected bundle results](artifacts/evaluations/v004/report.json) · [Shared holdout](artifacts/research/chronological-80-20/comparison.json) · [Expanded-feature study](artifacts/evaluations/precision-recall-tuned-study.json)
6. **Discussion and conclusion.** Answer each question using Sections 8 and 9. Discuss missing information, sample validity, human usability and unrealised performance targets. Distinguish measured outcomes from proposed future work.
7. **Appendices.** Include the feature dictionary, training and policy configuration, example evidence event structure, evaluation protocol, run instructions, screenshot captures and an approved report sample. Keep deployment credentials and session data out of the dissertation and any shared artefacts. [Feature schema](artifacts/models/v003/preprocessing/schema.json) · [Protocol](artifacts/evaluations/v003/protocol.json) · [Approved PDF](artifacts/verification/approved-full-model-report.pdf)

Useful figures include the temporal validation timeline, system architecture, holdout precision–recall and ROC curves, the paired policy-routing results, the Fraud Prediction screen for two contrasting decisions and an evidence-linked report page. Use the archived curves and case versions in captions. Any example shown before a transaction is analysed is an illustrative interface state. The saved Foundry screenshots and replay evidence were collected during prior verification, so the displayed bundle and scores can differ from a new `v003` run.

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
