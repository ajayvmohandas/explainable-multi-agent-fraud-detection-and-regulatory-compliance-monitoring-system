# Chapter 2 Literature Review

## 2.1 Introduction…

Digital banking, e-commerce and mobile payment services have made financial transactions faster and more accessible. They have also increased the amount and variety of payment activity that financial institutions must assess within short decision windows. Information about the payment instrument, device or recent transaction history can be incomplete at the point of assessment, and confirmation of fraud may arrive only after an investigation. Institutions must detect suspicious activity while managing investigation costs and the disruption caused by false alerts (Dal Pozzolo et al., 2018).

Rule-based controls give investigators an explicit basis for checking known conditions, such as whether an amount crosses a review limit. Machine learning can complement these controls by learning associations across several transaction characteristics, while anomaly detection can identify observations that are unusual relative to a reference population. Their practical value depends on identifying rare fraud within review capacity and maintaining performance as transaction patterns change (Bockel-Rickermann, Verdonck and Verbeke, 2023; Carcillo et al., 2021).

Compliance monitoring adds a separate requirement for accountability. Risk-based oversight depends on being able to identify the controls applied to a case, the evidence available at the time and the grounds for escalation. The FATF Recommendations place risk assessment and ongoing due diligence within a wider set of institutional responsibilities, while the Basel Committee emphasises the quality and traceability of risk information. In this study, those principles motivate a versioned experimental policy and a reviewable record of rule outcomes. The IEEE-CIS fraud labels support predictive evaluation, and simulated scenarios supply the expected outcomes needed to test the prototype’s policy checks (FATF, 2012; Basel Committee on Banking Supervision, 2013; IEEE-CIS and Vesta, 2019).

Agent-oriented software design provides a means of coordinating these different responsibilities. A transaction monitoring agent can establish which data are available, specialist scoring agents can estimate fraud and anomaly signals, and risk and compliance agents can turn this evidence into a recommendation. A coordinator can preserve the reasons for executing or bypassing a check, giving investigators a record of how the transaction reached their queue. Existing research on multi-agent anti-money-laundering systems establishes a precedent for combining analytical models with risk-based procedures. The application applies this design principle to payment screening through centrally coordinated agents with defined responsibilities and a common case record (Jennings, 2000; Alexandre and Balsa, 2023).

Explainable artificial intelligence (XAI) helps investigators examine the model’s contribution to a decision. A feature attribution addresses why a classifier produced a particular output. Explaining an operational recommendation also requires the relevant threshold, risk calculation, rule finding and execution route. A case report can bring those elements together with the reviewer’s recorded action. Generative AI can help organise that material when its use is bounded by the available evidence and the resulting report remains subject to human approval (Černevičienė and Kabašinskas, 2024; Autio et al., 2024).

This chapter critically reviews financial fraud detection, compliance monitoring, enterprise risk management, agentic AI and multi-agent systems, XAI, and generative AI for reporting. It examines how prior work evaluates predictive effectiveness, explains decisions and preserves evidence for review. This review motivates the research project, *Explainable Multi Agent System for Intelligent Fraud Detection and Regulatory Compliance Monitoring*. The project records the fraud score, risk calculation and rule findings so an investigator can see why a payment was referred for review. It also compares two workflows to measure how many warnings are missed when the adaptive workflow skips selected checks for eligible low-risk payments.

## 2.2 Literature Review Methodology…

This study used a structured narrative review to examine research on financial fraud detection, regulatory compliance, enterprise risk, agentic AI and multi-agent systems, explainable AI, and generative AI for reporting. The review began with targeted searches and assessment against explicit eligibility criteria. The relevant material was then screened and synthesised by theme. Using the research questions to guide each stage helped focus the review on evidence that could inform the design or evaluation. The sources studied different tasks and used different datasets, outcomes and evaluation procedures. A narrative synthesis allowed those differences to inform the interpretation of findings (Snyder, 2019).

### 2.2.1 Literature Search and Database strategy

The search terms were organised by research theme. Fraud-modelling searches combined “credit card fraud” with “concept drift”, “delayed supervision” or “precision recall”. Searches on regulatory monitoring combined “multiagent” with “anti-money laundering” or “risk-based”. Searches on explanation and reporting paired “SHAP” with “fidelity” or “sensitivity”, and “controlled generation” with “data-to-text” or “hallucination”. Targeted searches identified publications in IEEE Xplore, ACM Digital Library, ScienceDirect, SpringerLink, NeurIPS proceedings and the ACL Anthology. Exact-title and DOI searches located publisher or proceedings records and verified bibliographic details. Official institutional sources supplied definitions and guidance on risk-based supervision, risk reporting and AI governance. The competition documentation was consulted for the dataset’s label, time field and file structure (IEEE-CIS and Vesta, 2019).

### 2.2.2 Literature Eligibility and Selection Criteria

Peer-reviewed journal articles and conference papers were eligible when they addressed a review theme and contributed evidence relevant to a research question. Recent studies were considered alongside foundational publications that introduced a method or concept used in the project. Empirical studies were assessed for whether the description of their data, methods and evaluation supported the particular claim for which they were cited. Official standards, institutional guidance and dataset documentation were eligible for governance requirements, provenance terminology and dataset definitions. Sources with unverifiable bibliographic details, limited relevance to the research questions or performance claims without sufficient context were excluded from the synthesis.

### 2.2.3 Literature Screening and Selection Process

Titles and abstracts were screened for fit with the review themes. The relevant methods, results or guidance sections were then consulted to determine whether each candidate source supported the intended claim. For fraud benchmarks, this involved examining the prediction target, class prevalence, feature availability, temporal split and alert threshold where reported. For multi-agent and XAI studies, the review examined which tasks were coordinated or explained, what evidence was retained and which outcomes were evaluated. For example, Dal Pozzolo et al. (2018) informed the treatment of time ordering and label delays, while Alexandre and Balsa (2023) supplied an architectural precedent for combining machine learning with risk-based procedures.

Selected sources were grouped by theme and synthesised in relation to decisions such as chronological evaluation, separate anomaly scoring, paired testing of rule execution and evidence-constrained reporting. The review documents the search terms, source types and screening criteria used. Its recorded methodology does not include a prespecified publication window, search-hit totals or independent reviewer agreement. Those limits define the scope of the narrative synthesis (Snyder, 2019).

## 2.3 Financial Services and Fraud Detection…

Digital payment services give financial institutions a continuous stream of transactions to assess, often before the outcome of an individual payment is known. Monitoring therefore serves two linked purposes. A scoring model ranks payments for attention, and an operational process determines which payments warrant review given the available evidence and the capacity of the investigation team. Models and controls can be evaluated usefully only when the unit of analysis, timing of available information and consequences of a flag are clear (Dal Pozzolo et al., 2018; Bockel-Rickermann, Verdonck and Verbeke, 2023).

The unit of analysis is an e-commerce transaction. The relevant literature explains why the prototype uses a supervised score for labelled fraud, a separate anomaly signal for unusual behaviour and configurable policy rules for operational follow-up. This distinction affects both the model comparison and the interpretation of the alerts produced by the complete workflow.

### 2.3.1 Overview of Financial Fraud…

Financial fraud includes materially different activities, such as deceptive financial statements, fraudulent claims and unauthorised or otherwise fraudulent payments. Ngai et al. (2011) organise this literature by fraud domain and analytical task. In e-commerce, the useful unit for immediate screening is often the individual payment, supported where possible by evidence about recent transactions and account behaviour. Money-laundering investigations can involve relationships and activity across customers, accounts and time, with the unit of concern extending well beyond a single payment (Alexandre and Balsa, 2023).

The IEEE-CIS benchmark supplies a binary fraud outcome for labelled transactions and anonymised transaction or identity-related inputs. Its label provides a criterion for measuring fraud classification and the recovery of labelled fraud among escalated cases. The dataset provides no supervisory finding, verified customer identity, sanctions-screening result or legal conclusion. The project therefore uses an additional experimental rule layer to examine monitoring and reporting independently of the classifier label (IEEE-CIS and Vesta, 2019).

A payment can therefore contribute to two different evaluations. Its benchmark label determines whether a classifier recovered a known fraud in the historical data. The features available at assessment determine whether a simulated policy condition was met and whether the payment should be referred for review. The two outcomes can differ, for example when a legitimate payment meets a high-amount review rule.

### 2.3.2 Machine Learning Techniques for Fraud Detection

Regularised Logistic Regression provides a linear baseline in the transformed feature space. Its scores can be evaluated alongside flexible tree models, and its signed coefficients support a direct interpretation of the fitted log-odds. Random Forest averages trees trained with bootstrap samples and random feature selection, allowing it to capture nonlinear relationships while limiting the variance of individual trees (Breiman, 2001). XGBoost uses sequential boosting to improve a regularised objective and can model interactions in heterogeneous tabular data (Chen and Guestrin, 2016). Since these methods can rank transactions differently and produce scores on different probability scales, an ensemble requires a development procedure for calibration and weighting (Niculescu-Mizil and Caruana, 2005).

Isolation Forest supplies a complementary measure based on how easily observations are separated by random partitions. Shorter isolation paths indicate observations that are unusual relative to the fitted population (Liu, Ting and Zhou, 2008). Carcillo et al. (2021) show how supervised and unsupervised evidence can be combined in payment-fraud analysis. The application uses the anomaly score as a separate input to risk and routing. A rare benign transaction may be anomalous, while a fraudulent payment designed to resemble common activity may receive an ordinary anomaly score. A standalone anomaly benchmark therefore measures agreement with the fraud label and helps determine how much weight to place on the signal in practice.

The blend also provides an empirical comparison with retaining a single supervised model. A strong component may dominate the weighted score, and a complementary model may help recover frauds it ranks lower. The selection procedure tests whether this improvement occurs in later development data before the resulting configuration is evaluated on the holdout.

### 2.3.3 Challenges in Existing Fraud Detection Systems

Fraud prevalence is low enough that aggregate accuracy can conceal weak detection. A useful assessment relates the number of recovered frauds to the size of the alert queue. Precision–recall analysis is especially informative under class imbalance, and average precision (AP) summarises the performance of the ranking without committing to one intervention threshold. ROC-AUC remains useful for comparing class separation, while precision, recall and alert counts describe the workload at a chosen cutoff (Saito and Rehmsmeier, 2015).

Temporal change and verification delay introduce further difficulties. Dal Pozzolo et al. (2018) show that an operational stream can change before confirmed labels are received, and investigations themselves shape which labels become available promptly. Historical transaction aggregates can provide information beyond a single payment (Whitrow et al., 2009), but an aggregate must be built from evidence plausibly available at scoring time. A random split can mix adjacent activity or permit later observations to influence features for earlier rows. Chronological separation helps address this problem, while entity recurrence and uncertain feature provenance still limit claims about performance in a different population. Recent fraud analytics research identifies dataset availability and field provenance as continuing constraints on realistic evaluation (Bockel-Rickermann, Verdonck and Verbeke, 2023).

These challenges have different methodological implications. Imbalance motivates precision and recall at an explicit alert volume. Concept drift motivates holding out later observations. Label delay governs whether historical fraud rates would be available at scoring time. Sparse identity evidence motivates a comparison of transactions with and without an identity record. Each issue therefore has a corresponding design choice or qualification in Chapter 3.

## 2.4 Compliance Monitoring and Enterprise Risk Management

Compliance monitoring checks whether defined controls were applied and whether the resulting evidence supports an action. Enterprise risk management places such findings in a wider institutional process that sets risk appetite, assigns responsibilities and monitors exposure. At the transaction level, this relationship can be examined through the progression from an observed risk signal to a rule outcome and a documented review. Reliable data and clear responsibility for action are central to that progression (Basel Committee on Banking Supervision, 2013, 2021).

The study examines that progression using a versioned experimental policy. It records separate evidence for the statistical score, the rule finding and the human disposition. This allows the study to investigate control coverage and accountability within the prototype while keeping institutional compliance and portfolio-level exposure as distinct questions.

### 2.4.1 Regulatory Compliance in Financial Institutions

Risk-based supervision calls for controls proportionate to the risks identified by the relevant institution and jurisdiction. The Financial Action Task Force (FATF) Recommendations establish an international framework for combating money laundering and terrorist financing. Recommendation 1 concerns identifying and assessing risk and applying a risk-based approach. Recommendation 10 addresses customer due diligence, including ongoing monitoring. These provisions concern institutional responsibilities and the surrounding legal regime, whereas an experimental alert on an anonymised payment establishes only that the prototype’s specified rule condition was met (FATF, 2012).

The prototype implements a rule contract that records the applicable policy version, required evidence, comparator, threshold, action and finding. This structure allows the study to test whether a control ran and whether its outcome was faithfully reported. The empirical examples use thresholds defined for the simulation and an explicitly synthetic watch-list match. Actual customer verification, jurisdiction-specific threshold reporting and case submissions to authorities require additional data, governance and integrations.

The policy version makes each simulated check interpretable in context. An analyst can establish which limit applied and whether the transaction met it. This is especially important for an anonymised dataset, where a recorded amount is available for comparison but the jurisdiction, account relationship and currency context required for a legal determination are unavailable.

### 2.4.2 Enterprise Risk Management

Operational risk management connects controls to governance, assigned responsibilities and escalation. The Basel Committee’s principles on operational risk and risk data aggregation emphasise reliable information, monitoring and reporting to support these functions (Basel Committee on Banking Supervision, 2013, 2021). At transaction level, analogous principles motivate retaining the component values, their source and the policy version used in a decision.

The application implements a transparent, bounded transaction-priority score that combines calibrated fraud probability, a reference-relative anomaly percentile and a business signal. The weights and bands belong to the experimental policy. Their explicit representation supports inspection and repeatability. Validation of enterprise-wide exposure would require further evidence about loss severity, portfolios, risk appetite, the control environment and dependencies across transactions. Accordingly, the study evaluates case prioritisation and escalation within the prototype’s defined operating environment.

A transaction score has an operational role because it can affect which cases are reviewed first. Its aggregation into institutional risk measures would require a definition of exposure, including how repeated payments and related accounts are counted. The prototype’s factor-level record supports examination of the prioritisation decision without requiring assumptions about those wider exposures.

### 2.4.3 AI-Driven Compliance monitoring…

Machine learning can rank cases for examination, while explicit rules encode criteria that must remain inspectable. Combining them requires a representation for situations in which a rule was inapplicable, a controlled shortcut skipped it, or required evidence was unavailable. Conflating these outcomes with a pass would make the absence of a warning appear to confirm compliance. The system instead retains the rule result and the reason for its execution status.

Alexandre and Balsa (2023) present a risk-based multiagent approach that incorporates machine learning into anti-money-laundering analysis. Their work supports the architectural premise that specialist components can combine analytical and policy knowledge. It does not supply validation data for the present project’s rules. The project uses paired historical replay and explicit boundary fixtures to test its own warning coverage. This provides an empirical basis for deciding whether a lower-cost route is acceptable under the defined experimental policy.

The always-run workflow offers a reference for assessing a routing policy because it records the outcome of applicable checks for each case. A missing warning in the adaptive route can then be paired with its reference counterpart. This is a measure of coverage under the specified policy, with the benchmark fraud label reserved for evaluating fraud recovery.

## 2.5 Agentic AI and Multi-Agent System

Agentic AI describes systems that can take actions in service of an assigned goal. Multi-agent architecture describes how responsibilities are distributed and coordinated among system components (Jennings, 2000). The distinction matters in financial monitoring because a component may act automatically within a narrowly defined role while intervention and approval remain subject to explicit rules. The coordinator assigns bounded responsibilities for monitoring, prediction, risk assessment, compliance checks, explanation and reporting.

The review examines coordination as a research design choice. By recording the evidence passed between stages and the reason for each route, a coordinator makes it possible to test how a change in rule execution affects the final queue. In this setting, claims of greater efficiency depend on measured runtime and coverage.

### 2.5.1 Fundamentals of Agentic Artificial Intelligence in Finance

Agent-oriented design treats computational units as having defined responsibilities, observations and actions within a larger environment (Jennings, 2000). Autonomy can range from rule-governed action within an assigned role to independent planning. Financial controls benefit from bounded action because the conditions under which a component may recommend, escalate or change state need to be visible. For example, a monitoring component may establish what evidence is available while a compliance component determines whether a declared predicate was satisfied. The two functions use the same transaction but have different responsibilities.

In this research, the term *agentic* refers to specialist decision and evidence-producing stages with explicit responsibilities, typed outputs and conditional execution under a coordinator. The workflow uses programmed execution and rules for assessment. Optional language-model calls have a restricted role in presenting evidence. Human reviewers retain authority for case dispositions and report approval.

The relevant form of autonomy is the system’s ability to execute an assigned assessment and recommend a next action from the available evidence. Case closure and report approval have different authority requirements, so their human actions are recorded separately.

### 2.5.2 Multi-Agent System Architecture

A central coordinator can enforce sequencing, share a common case context and record how one stage contributes to the next. Transaction monitoring prepares observations. Supervised fraud and anomaly stages produce statistical evidence. Risk assessment converts agreed factors into prioritisation points. Compliance evaluates admissible rules and the coordinator applies intervention precedence. Explainability, alerts and reporting expose different views of the recorded evidence. Typed contracts and persisted event identifiers are important because each hand-off could otherwise lose the context that explains a decision (Jennings, 2000; Moreau and Missier, 2013).

The architecture also creates testable execution boundaries. If both workflow modes share the same scores and mandatory rules, the analysis can attribute differences in warnings to the enhanced-rule gate. Central coordination favours reproducibility and tractable failure handling in this prototype. It also means queueing and worker behaviour must be evaluated separately from the underlying model. The project implements shared context and direct calls inside a worker, with a persistent job queue for asynchronous work.

Separating case scoring from asynchronous explanations also clarifies the dependency between components. The decision event is available for investigation once the scoring and policy stages finish. An explanation or report can later refer to that event and its evidence without becoming a prerequisite for scoring the payment.

### 2.5.3 Application of Agentic AI in Financial Services

Financial monitoring often requires multiple specialist perspectives on the same evidence. A transaction might be unusual for a reference cohort, cross a fixed review threshold or have missing history. These findings are independently useful and can require different follow-up. Alexandre and Balsa (2023) offer a precedent for coordinating risk analysis and machine learning in an AML setting. The present study applies a related design principle to payment triage and to the provenance of a rule and review workflow.

Risk-adaptive execution is attractive when expensive, low-yield checks can be omitted for cases with sufficient evidence. The gain depends on where processing time is spent and which warnings the gate suppresses. When the reduced route retains feature construction and all model scoring, savings from skipping inexpensive predicates may be small. Holding other elements fixed and measuring the coverage cost are therefore necessary parts of the architectural evaluation.

For example, a fixed high-amount rule can refer a payment for review regardless of whether a fraud score crosses its own threshold. A second case may require review because necessary proxy history is missing. Relaying the reason matters to the investigator because a known threshold crossing and an evidence gap call for different follow-up.

## 2.6 Explainable Artificial Intelligence in Compliance Monitoring…

Financial institutions use artificial intelligence to identify suspicious activity and prioritise cases for review. In regulated settings, reviewers also need to understand how a recommendation was reached and what evidence supports it. A fraud investigator may need to know which transaction characteristics influenced a model’s prediction. A compliance officer may need to verify which rule triggered a referral, while an auditor may need to reconstruct the decision under the policy version in force at the time. Explainable artificial intelligence (XAI) supports these tasks by making model behaviour open to examination. (Černevičienė and Kabašinskas, 2024)

In compliance monitoring and enterprise risk management, explanations can help reviewers recognise when a model relies on unexpected inputs or when an automated recommendation warrants closer scrutiny. Feature attributions can indicate which inputs raised or lowered a model’s output. A record of rule execution can show which checks were applied, what evidence they used, and why a case was escalated. These forms of explanation support different kinds of review. Their value depends on how faithfully they represent the underlying model or decision process. (Barredo Arrieta et al., 2020)

This project combines these approaches. SHAP explains the outputs of individual fraud models, while the application records the calibrated scores, risk contributions, simulated rule findings and reasons for referral. A reviewer can use this record to distinguish a referral driven by the fraud score from one triggered by a policy warning or missing evidence. The study evaluates whether the explanations faithfully represent those outputs and provide enough evidence to reconstruct the decision.

### 2.6.1 Importance of Explainability in Financial Decision-Making…

An investigator needs a concise account of why a case entered the queue and access to the underlying values for verification. A model developer needs to identify where a fitted function depends on a feature or subgroup. An auditor needs a record of the applicable policy, software version and actions actually taken. Explanations are useful in relation to these tasks. The social-science literature emphasises that people typically seek selective explanations that answer a particular question (Miller, 2019). Rudin (2019) cautions that post-hoc explanations of complex models can be inadequate in high-stakes settings, especially if they are mistaken for a transparent decision procedure.

The application addresses those concerns in part by making operational risk arithmetic and policy logic explicit, and by retaining an interpretable linear comparator alongside the tree models. The study evaluates component-level fidelity and the completeness of a process trace. Whether this material improves investigator judgement, reduces review time or develops appropriate trust remains an empirical question requiring work with users.

The level of detail can be matched to each task. A reviewer may begin with the immediate reason for referral and then inspect the model threshold or rule value. An audit reconstruction proceeds from the recorded decision back to the case run, its applicable policy and the evidence that populated the report. These uses motivate a short summary supported by a more detailed record.

### 2.6.2 Explainability Techniques for Machine Learning Models

SHAP expresses a fitted output through a baseline and additive feature contributions derived from Shapley values. The interpretation depends on the target output and how feature absence or dependence is represented (Lundberg and Lee, 2017). TreeSHAP efficiently computes attributions for tree ensembles and supports aggregation across cases (Lundberg et al., 2020). A tree margin, a linear model’s log-odds and an uncalibrated probability have different units, so a feature contribution is interpreted in its own model space. Local interpretable model-agnostic explanations, such as LIME, instead fit a simpler surrogate around a prediction. Their fidelity is local and can depend on how the neighbourhood is sampled (Ribeiro, Singh and Guestrin, 2016).

Permutation importance estimates the change in a chosen performance measure when feature values are shuffled (Breiman, 2001). A shared permutation of correlated fields can reveal joint dependence, although shuffling can also create unlikely combinations. Counterfactual analysis asks whether a defined input change would alter an outcome. Re-scoring verifies the outcome change within the fitted system, while feasibility and causal interpretation require separate evidence. Yeh et al. (2019) further distinguish fidelity and sensitivity. This motivates reporting arithmetic reconciliation and perturbation stability separately. The project uses SHAP for its component models, grouped permutation for ensemble dependence, and bounded amount perturbations as supplementary checks.

The comparison between these techniques shaped the evaluation in Chapter 3. Component SHAP explains the local direction and magnitude of a feature contribution. Grouped permutation estimates how disturbing a set of fields changes performance over a cohort. Examining both helps distinguish a prominent contribution in one case from a dependence that affects the broader ranking.

### 2.6.3 Explainable AI in Fraud Detection and Compliance Monitoring

A local explanation of a supervised score cannot account for information that only the policy sees, such as a missing history requirement or a synthetic fixture that triggers a block recommendation. The system addresses this by displaying calibrated component scores with their weights, risk points with their calculation, and rule outcomes with their applicability, evidence and comparator. The process trace links these records to execution, recommendations and human actions. This follows a provenance-oriented conception of evidence as a record of entities, activities and their relationships, without requiring formal adoption of the W3C PROV representation (Moreau and Missier, 2013).

Larger attribution magnitudes can help prioritise investigation of model behaviour, but an association attached to an anonymised field cannot establish a fraud mechanism or legal fact. Model-level explanations can be reconciled to their outputs, and process-level explanations can be checked against recorded rule data. Both remain bounded by the quality of the observed inputs and the policy being applied.

An explanation of a skipped control is especially important in a risk-adaptive workflow. The recorded route can show that the check was eligible but bypassed, while a paired run can reveal whether executing it would have raised a warning. This form of evidence makes the explanation relevant to assessing the design of the controls as well as reviewing an individual case.

## 2.7 Generative AI for Compliance Automation

Generative AI can support compliance staff by arranging a large volume of structured evidence into a readable case summary. The accuracy of that summary depends on the underlying record and on whether the tool preserves qualifiers, numerical values and links to supporting evidence. In an audit setting, a fluent description of an unavailable check can be misleading if it suggests that the check passed (Autio et al., 2024).

The project therefore examines generation after the decision has been made. The system first records the scores, findings and human actions independently. Those records determine the facts eligible for a summary or a report, including any skipped or unknown outcomes that a reviewer may need to interpret.

### 2.7.1 Fundamentals of Generative AI…

Transformer architectures use attention to relate elements across an input sequence and underpin many contemporary language models (Vaswani et al., 2017). A model conditioned on structured evidence can organise a summary, but its training objective alone does not guarantee that it preserves numerical values, qualifiers, provenance or uncertainty. NIST identifies confidently stated erroneous content as a relevant risk in generative AI and discusses evaluation and governance controls for such systems (Autio et al., 2024).

Two practical consequences follow for the application. Authoritative decisions are calculated before any language-model call. The optional language-model output is restricted to selection or ordering, with the displayed text reconstructed from verified content. A model can influence which supporting fact appears first, while threshold values, risk points and the recorded recommendation remain generated by conventional code. Selection still deserves scrutiny because omitting a material fact can change how an otherwise accurate summary is understood.

Selection and ordering are useful test cases for this reason. An assessment can permit a model to choose which approved fact to show first while retaining the ability to verify each selected fact against the stored result. The underlying score and rule findings remain available to the reader.

### 2.7.2 Automated Report Generation

Controlled data-to-text research frames generation as describing selected facts from structured inputs. The ToTTo benchmark, for instance, gives highlighted table cells to a model to guide the content of a description (Parikh et al., 2020). This supports a general design principle for reporting from a case record. The prototype applies a narrower contract because a case report must retain supporting evidence, include each required section and preserve the findings at the time of review.

The deterministic template is the comparator and the available baseline for every case. Optional generation may reorder complete approved sections. Consequently, the benchmark can check section coverage and rejection of unsupported changes. Readability, judgement quality and time saved by human reviewers are different outcomes that require comparative user evidence. Timing for template execution or a disabled-generator fallback cannot answer those questions.

A report also requires a defined point in time. If a reviewer changes the case after a draft is created, an earlier report can describe a different disposition. Binding content to the evidence and case version lets the application check that an approved export reflects the intended snapshot.

### 2.7.3 Generative AI for Regulatory Compliance

Using a language model in a regulated setting raises questions about the authority of the source evidence, exposure of sensitive data, review responsibility and the retention of generated content (Autio et al., 2024). A safe use case within this study is summarising facts from a simulated decision already produced by versioned code. The architecture uses a restricted list of facts for an optional external decision summary and a loopback-only contract for ordering report sections. The case record holds the exact decision and the evidence used for approval.

This design leaves regulatory interpretation, external reporting and case disposition with authorised humans and institutional procedures. It accommodates routine presentation assistance while exposing the decision basis for independent inspection. Its practical value depends on showing that the resulting explanation helps reviewers complete their work, a claim that cannot be established by structural checks alone.

The governance boundary also determines the success criteria. The prototype can test whether a draft retains the required facts and whether an unapproved report is withheld from export. Evaluating legal sufficiency or reductions in operational reporting effort requires separate institutional evidence.

## 2.8 Research Gap Identification…

Research has established methods for fraud ranking, anomaly detection, model attribution and risk-based coordination. This thesis examines the gap between evidence for these individual methods and evidence for the payment-monitoring workflow that combines them. The integration is evaluated through a common set of transactions, matched alert volumes, paired policy execution and a reviewable evidence record.

**Table 2.1. Research gap analysis based on the reviewed literature**

| Research area | Existing evidence | Question addressed in this thesis | Implemented response |
| --- | --- | --- | --- |
| Financial fraud detection | Temporal evaluation and precision–recall measures account for changing transaction patterns and rare fraud (Dal Pozzolo et al., 2018; Saito and Rehmsmeier, 2015). | How much fraud does the ensemble recover at a comparable review workload? | Compare calibrated models on later IEEE-CIS transactions and evaluate their rankings at matched alert volumes and fraud recovery. |
| Compliance monitoring | Risk-based monitoring can combine analytical methods and rules (Alexandre and Balsa, 2023). | How much experimental warning coverage changes when selected enhanced rules are bypassed? | Compare always-run and adaptive checks on identical transactions using fixed scoring and rule definitions. |
| Transaction risk assessment | Broader risk governance involves data quality, responsibility and review (Basel Committee on Banking Supervision, 2013, 2021). | Can a reviewer reconstruct how distinct signals contributed to transaction priority? | Record the calibrated fraud probability, anomaly percentile, risk points and resulting review recommendation. |
| Explainable artificial intelligence | SHAP attributes a model output to its inputs, while provenance records how evidence was produced (Lundberg et al., 2020; Moreau and Missier, 2013). | Which evidence links model attribution to the operational recommendation? | Evaluate component-level attribution alongside the recorded risk arithmetic, rule findings, route and review reason. |
| Multi-agent systems | Agent-oriented design assigns separate responsibilities and coordinates their interactions (Jennings, 2000; Alexandre and Balsa, 2023). | What effect does the routing decision have on rule workload, fraud escalation and latency? | Use a deterministic coordinator to execute specialist stages and measure the consequences of alternative routes. |
| Generative reporting | Controlled generation and evidence validation can improve traceability of produced text (Parikh et al., 2020; Autio et al., 2024). | Can report claims remain linked to case evidence through drafting, approval and export? | Constrain the optional generator to approved narrative sections and verify evidence preservation and reviewer approval. |

Together these questions define the contribution as an implementation and paired evaluation of an explainable monitoring workflow for IEEE-CIS payment transactions. The wider-feature experiments extend the predictive comparison under different evidence assumptions. The design establishes the extent to which decisions and warnings can be reproduced in this environment. Investigator outcomes and regulatory effectiveness require evidence from a different setting.

## 2.9 Chapter Summary…

The review showed that payment monitoring must identify rare fraud within the capacity of an investigation team and preserve the evidence behind each referral. Studies on class imbalance and changing fraud patterns support chronological testing and the use of precision, recall and alert volume (Dal Pozzolo et al., 2018; Saito and Rehmsmeier, 2015). Research on agent coordination and explainability informed the use of specialist agents, SHAP explanations and a case trace that records risk factors, simulated rule outcomes and reasons for referral (Alexandre and Balsa, 2023; Lundberg et al., 2020).

Selective execution can reduce the number of checks performed. It can also suppress warnings that would otherwise prompt investigation. This trade-off motivates comparing both workflows under identical scoring and policy conditions. The case record preserves which checks ran and what evidence was available when a reviewer considered the recommendation.

Chapter 3 describes how the project tests these design choices using IEEE-CIS data. It explains the chronological model comparison, the evaluation of warning coverage and runtime under always-run and adaptive routing, and the checks that link case evidence to reviewer-approved reports.

# Chapter 3 Research Methodology…

## 3.1 Introduction…

This chapter describes the methodology used to develop and evaluate the application for the research project *Explainable Multi Agent System for Intelligent Fraud Detection and Regulatory Compliance Monitoring*. The artefact is a local workbench that scores e-commerce transactions, assesses the available risk and policy evidence, and maintains a case record through investigation and report approval. The central methodological question is how to evaluate both the predictive model and the decision process it supports. A reliable ranking is useful for prioritising transactions. Assessing the complete workflow also requires observing which checks ran, why a case was escalated and what evidence a reviewer could inspect.

The research uses the IEEE-CIS historical transaction and identity files. The labelled portion supports model development and evaluation on later observations. The selected application bundle uses the latest 20% as its primary holdout, with the final 15% providing a common cohort for comparison with earlier bundles and expanded-feature experiments. A supplementary random stratified split preserves the dataset’s class proportions and evaluates performance on held-out transactions from across the same period. Explicit policy fixtures and the primary chronological holdout support the comparison of always-run and adaptive execution (IEEE-CIS and Vesta, 2019).

The chapter first explains the research design, dataset and statistical analysis plan. It then follows the transaction through preparation, analytical agents, risk assessment and simulated compliance checks. It describes how model attributions, case evidence and a reviewer’s disposition are preserved in the application, and relates those mechanisms to the recorded evaluation of predictions, rule coverage, explanation and reporting. [Research proposal](<Ref docs/ResearchProposal_AjayVM.pdf>)

## 3.2 Research Design…

The research combines construction of a functioning information-system artefact with retrospective, quantitative evaluation and scenario-based verification. The artefact integrates model training and versioning with a browser-based investigation workflow. The quantitative analysis estimates how classifiers rank and flag transaction fraud under a chronological protocol. Scenario analysis checks whether the implementation follows specified policy logic when evidence is available, absent or at a decision boundary. This build-and-evaluate cycle follows the logic of design science research in information systems (Hevner et al., 2004).

The design uses comparisons at the level where the change is introduced. Model comparisons use a common transaction holdout. The routing experiment holds model outputs fixed and changes the enhanced-rule gate. The explanation evaluation checks the fitted output and the evidence record, while reporting is tested against the case snapshot and the approval state. This alignment makes it possible to attribute coverage differences to routing even though predictive performance can change across model bundles.

### 3.2.1 Research Approaches

The predictive study is a supervised binary classification benchmark with an unsupervised anomaly comparator. It tests a reference workbench bundle, an enhanced successor and selected wider-feature research configurations on the same labelled holdout. Comparisons between models use common records, and improvements in ranking are examined alongside practical alert volumes. The workbench comparison changes both features and parameter settings between bundle versions. Its effect estimates the combined configuration change.

The orchestration study compares adaptive and always-run execution on the same transactions using the same model scores and policy. The enhanced-rule gate is the controlled difference. A rule finding is also evaluated against an expected result in hand-authored fixtures. Software tests and archived end-to-end runs verify behaviour such as repeated requests, event persistence and report approval. Explanation and reporting assessments use numerical and structural criteria, providing a technical evaluation of the artefact. Analyst comprehension and review effort would require a separate empirical study.

The quantitative and artefact evaluations produce complementary evidence. For instance, higher average precision indicates an improved ordering of labelled fraud within a particular cohort. The review and export tests establish whether a case outcome can be recorded and later checked against the same run. Both are relevant to a monitoring application, and each supports a specific claim.

### 3.2.2 Overall Research Methodology…

The methodology combined the development of a payment-monitoring application with an evaluation of how it scored, routed and documented transactions. The following stages connect the research objectives to the data, the implemented workflow and the evidence used to assess it.

1. **Data acquisition and chronological partitioning.** The project used the IEEE-CIS Fraud Detection dataset. It validated the supplied files and joined transaction records to available identity records using `TransactionID`. The labelled transactions were ordered by `TransactionDT` and divided into fitting, calibration, selection and holdout windows. This structure supports evaluation on later transactions while keeping their fraud labels outside model development (Dal Pozzolo et al., 2018). The unlabelled competition test files provided records for replay and software demonstrations. [Dataset validation](artifacts/data-validation.json)

2. **Preprocessing and feature engineering.** The application treated missing numeric values, encoded categorical values, and standardised numerical inputs where required by the workbench pipeline. It derived features from transaction amounts, relative timing and identity availability. The enhanced configuration also used card and address statistics estimated from the fitting window. The project considered class weighting during model development and retained the observed class distribution in the calibration, selection and holdout windows. [Data preparation](fraud_system/data.py) · [Feature construction](fraud_system/transaction_features.py)

3. **Fraud modelling and calibration.** Logistic Regression, Random Forest and XGBoost were fitted and compared as supervised classifiers. Component probabilities were calibrated on a separate window. Ensemble weights and classification thresholds were selected on later development data and fixed before holdout scoring. Isolation Forest provided a separate anomaly percentile used in the risk calculation. Fitted models, preprocessing parameters, thresholds and the experimental policy were saved in versioned bundles. [Training and model selection](fraud_system/learning.py)

4. **Multi-agent workflow integration.** The coordinator linked transaction preparation, fraud and anomaly scoring, risk assessment and simulated compliance checks. The always-run workflow evaluated all applicable checks. The adaptive workflow could skip selected enhanced checks for eligible low-risk transactions while retaining the mandatory checks. The application stored the scores, risk factors, rule outcomes and reasons for the recommendation in an evidence record that a reviewer could inspect. [Workflow coordinator](fraud_system/workflow.py) · [Experimental policy](fraud_system/policy.py)

5. **Explainability and report preparation.** The application used LinearSHAP for Logistic Regression and TreeSHAP for Random Forest and XGBoost (Lundberg et al., 2020). The decision trace connected these model outputs to the risk calculation, rule findings and reasons for referral. Reports were generated from versioned case records. The optional generative step could reorder the report sections, subject to preserving their wording and evidence references. Exporting the selected report version required reviewer approval. [Model explanations](fraud_system/explain.py) · [Report validation](fraud_system/reporting.py)

6. **Predictive and operational evaluation.** The primary test used the latest 118,108 labelled transactions. Comparisons with the preceding bundle used the final 88,581 transactions, which both models held out. The paired workflow experiment held the transactions, scores and policy definitions constant to measure the effects of routing on rule workload, warning coverage, fraud escalation and processing time. Scenario fixtures tested policy boundaries and missing evidence. Explanation and report checks assessed numerical fidelity, trace completeness and the review-to-export workflow. [Evaluation protocol](artifacts/evaluations/v004/protocol.json) · [Recorded results](artifacts/evaluations/v004/report.json) · [Shared-holdout comparison](artifacts/research/chronological-80-20/comparison.json)

## 3.3 Research Philosophical Underpinning…

This study adopts a pragmatic research philosophy. The choice of method follows the question being investigated. Historical transaction data support the evaluation of fraud predictions, while controlled scenarios and software tests show how the application applies rules and records decisions. These forms of evidence together allow the study to assess the application as a tool for payment monitoring (Clarke and Visser, 2019).

1. **Ontological position.** The study treats a recorded payment, its historical fraud label and the application’s assessment as distinct observations. The payment and label remain fixed when the same case is evaluated under both workflow modes. The recommendation can change because each mode evaluates a different set of enhanced checks. This distinction allows the study to examine how the application’s rules and routing affect the decision.

2. **Epistemological position.** Claims are supported by evidence appropriate to the outcome. Fraud predictions are compared with labels in the IEEE-CIS holdout using metrics such as average precision, precision and recall. Simulated compliance findings are checked against predefined rule conditions. Decision explanations and reports are assessed against the stored scores, policy events and recorded review actions.

3. **Research paradigm and methodological alignment.** The pragmatic orientation supports combining quantitative evaluation with design science. The project develops an application and evaluates it against its intended functions of fraud detection, risk assessment, simulated compliance monitoring, explanation and reporting (Peffers et al., 2007). The findings concern the application’s performance under the tested conditions. Effects on investigators’ judgement and institutional compliance would require evidence from operational use.

## 3.4 Statistical Analysis Plan…

**Unit of analysis and primary partitioning.** The predictive unit was one eligible labelled transaction. The selected ensemble followed a chronological 80/20 development and test design to represent scoring later activity (Dal Pozzolo et al., 2018). The fitting, calibration, selection and holdout windows accounted for 70%, 5%, 5% and 20% of the source. They contained 413,378, 29,527, 29,527 and 118,108 transactions, including 14,538, 1,025, 1,036 and 4,064 frauds, respectively. Cutoffs of 10,437,996, 11,246,605 and 12,192,842 elapsed seconds placed all tied observations in the same partition. The holdout spanned 12,192,900–15,811,131 seconds. The fitting window re-estimated the preprocessing and model parameters using the estimator settings selected by the earlier temporal search within the first 60% of the source. The earlier workbench runs used a 60/15/10/15 design, leaving the final 88,581 transactions available for a comparison between both designs on identical records. [Model manifest](artifacts/models/v004/manifest.json) · [Split specification](artifacts/research/chronological-80-20/split.json)

**Supplementary partitioning.** The random stratified experiment allocated the same number of transactions to fitting, calibration, selection and testing. It stratified each allocation by `isFraud`, retaining 16,530 frauds among 472,432 development transactions and 4,133 frauds among 118,108 test transactions. Both shares round to 3.499%. Hyperparameter selection took place within the fitting partition. This design estimates performance on a random subset from the same observation period. The chronological experiment estimates performance on subsequent transactions. A separate sampling experiment used equal counts of fraud and non-fraud in each chronological partition and checked transfer to the original holdout prevalence. [Stratified benchmark](artifacts/research/stratified-80-20/results.json) · [Equal-class experiment](artifacts/research/chronological-80-20/class-balanced/comparison.json)

**Predictive performance and calibration.** Average precision (AP) was the primary ranking measure. It weights precision at successive cutoffs by the increase in recall. ROC-AUC describes how well scores discriminate between labelled fraud and non-fraud. At each frozen threshold, the confusion matrix supplies true positives (TP), false positives (FP), true negatives (TN) and false negatives (FN). Precision is TP/(TP + FP), recall is TP/(TP + FN), and F1 is their harmonic mean. Accuracy and the false-positive and false-negative rates were also recorded. A constant-score baseline used holdout prevalence as its score, yielding AP equal to prevalence and ROC-AUC of 0.5. For predicted probabilities, the study reported Brier loss and reliability summaries across ten probability intervals. Isolation Forest percentiles were evaluated as rankings and thresholded anomaly signals (Saito and Rehmsmeier, 2015; Silva Filho et al., 2023).

**Review capacity.** The evaluation compared frozen operating points and reported retrospective comparisons at matched fraud recovery, matched alert volume and a 5% alert budget. Chronological row order broke score ties. In the expanded-feature studies, the selection threshold maximised the smaller of precision and recall on development data. Holdout threshold sweeps assessed the feasibility of target precision and recall after evaluation.

**Paired workflow analysis.** Each holdout transaction was evaluated with identical scores and policy rules under both execution modes. Classifier recall counts frauds flagged by the classifier. Escalation recall counts labelled frauds referred for review or block. Warning recall counts the fraction of always-run warning or failure events retained by the adaptive route, matched by transaction and rule identifier. The rule workload included applicable outcomes recorded as `PASS`, `WARN`, `FAIL`, `UNKNOWN` or `ERROR`. The protocol permitted losses of at most one percentage point in each recall measure, required zero missed critical or mandatory findings in the boundary fixtures, and targeted at least a 10% reduction in warm 95th-percentile latency.

The paired loss intervals used 120 bootstrap draws with seed 42, resampling non-overlapping relative-day groups with replacement. The selected bundle's holdout contained 42 such groups. This group-level resampling retains the paired evidence within each day, following the rationale for resampling blocks of dependent observations (Politis and Romano, 1994). The resulting intervals are approximate and reflect the chosen block length. Differences in AP are reported descriptively. [Evaluation code](fraud_system/evaluation.py) · [Frozen evaluation protocol](artifacts/evaluations/v004/protocol.json)

## 3.5 IEEE Fraud Detection Dataset

The project used the IEEE-CIS Fraud Detection benchmark, which contains Vesta e-commerce transaction and identity records (Nguyen et al., 2022). The labelled competition training file supplied the four chronological windows used for model development and evaluation. The unlabelled competition test file supplied transactions for replay and software verification.

The task is appropriate for studying rare-event prediction because fraud is infrequent and many transactions have incomplete identity evidence. Benchmark labels support model evaluation. Expected outcomes for the simulated policy checks were established separately through rule fixtures. [Dataset inventory and split checks](artifacts/data-validation.json)

### 3.5.1 Dataset Description…

The locally supplied files contribute different evidence to the analysis.

- **Training transactions.** The file contains 590,540 rows and 394 columns, including 20,663 labelled frauds and 569,877 non-frauds. Fraud prevalence is approximately 3.50%.
- **Competition test transactions.** This file contains 506,691 rows and 393 columns. The supplied version has no fraud label and supports scoring and replay.
- **Training and test identity.** The identity files contain 144,233 and 141,907 rows respectively, with 41 columns each. The corresponding transaction match rates are 24.42% and 28.01%. The left joins retain 446,307 training transactions and 364,784 test transactions with no identity match.
- **Sample submission.** This file repeats the competition test identifiers in order and contains 0.5 as a placeholder prediction for each row.

`TransactionDT` is elapsed time in seconds from an undisclosed reference. Values range from 86,400 to 15,811,131 in the training transaction data and from 18,403,224 to 34,214,345 in the competition test data. These values support chronological splits and time-window calculations. The pre-join missing-cell proportions are 41.07% for training transactions, 36.91% for competition test transactions, 35.58% for training identity and 36.19% for test identity. Identity match rates describe whole rows at the join, while missing-cell proportions describe absent values within the supplied tables. Both affect the evidence available for a transaction. [Dataset inventory](artifacts/data-validation.json)

### 3.5.2 Feature Description…

The source data include transaction amount and product code, card and address proxies, email domains, counts `C1`–`C14`, relative-day fields `D1`–`D15`, matching indicators `M1`–`M9`, anonymised Vesta fields `V1`–`V339`, and device and identity attributes. The workbench uses a selected input schema, including `TransactionAmt`, `ProductCD`, `card4`, `card6`, selected count and delta fields, device type and selected `id_*` fields. Its baseline feature processor uses 38 numeric inputs, including derived variables, and 13 categorical inputs before encoding. [Source fields and data joins](fraud_system/data.py)

`TransactionID` links records and identifies the evidence for a case. The fraud label provides the supervised target and the basis for holdout comparisons. Both are excluded from the predictor matrix. Elapsed time sets the chronological split, supports preceding-event counts in replay and contributes derived timing features to the enhanced models. The fields `card1` and `addr1` support a proxy for earlier activity. An anonymised field can carry statistical signal while its operational meaning and time of availability remain uncertain.

Some fields serve different purposes across the pipeline. Amount contributes to the model feature representation and can be checked directly against a simulated policy threshold. Elapsed time helps determine which earlier events count towards velocity. The case evidence distinguishes the observed value from the derived quantity used for scoring or risk assessment.

### 3.5.3 Data Collection…

The study used the five CSV files obtained from the official IEEE-CIS competition distribution and stored under `Data/`. The dataset validation command records the schema, file sizes, row counts, missingness, source time ranges, SHA-256 fingerprints and fraud counts by window. It checks the binary training labels, timestamp order, key uniqueness, split separation, identity join integrity and agreement between sample submission keys and the competition test file. The recorded audit found zero ineligible core rows in either supplied transaction file. [Dataset validation code](fraud_system/data.py) · [Validation report](artifacts/data-validation.json)

The fingerprints and partition counts identify the version of the source data against which the results can be reproduced. A preparation command can save an inspected joined sample or split as Parquet, while training, evaluation and historical replay share the ingestion and feature definitions.

## 3.6 Data Pre-processing & feature Extraction…

The preprocessing pipeline converts heterogeneous source records into a consistent model input while retaining the information needed to interpret missing evidence. Imputation, scaling, category selection and fitted feature references are learned within each allowed training fold and applied unchanged to later observations. The workbench stores these transformations with the fitted models so that batch evaluation and individual scoring use the same feature definitions.

Policy checks use case evidence with its original availability status. The feature values supplied to a model can therefore differ from the evidence available for a particular rule.

### 3.6.1 Data Cleaning

The loader reads the ordered transaction stream in 25,000-row chunks with defined column types. It standardises the identity field names from `id-XX` to `id_XX` and performs a validated one-to-one left join within each split. Unmatched transactions are retained with an indicator for identity-row presence. A modelling row requires nonnegative relative time, finite positive amount and a product code among C, H, R, S and W. Replay records invalid rows as quarantined, and the API separately validates manually submitted transactions against typed input bounds. [Ingestion and eligibility checks](fraud_system/data.py) · [Replay and quarantine](fraud_system/worker.py)

In the workbench preprocessor, non-finite numerical inputs become missing values. A fitted median fills each numeric field, followed by standardisation using the fitting-window mean and scale. Categories are limited to the 12 most frequent levels with at least five fitting observations, with distinct representations for missing and rare or unseen values. The one-hot representation is combined with the numerical fields in a common floating-point matrix. Logistic Regression converts the matrix to sparse form during fitting or prediction. Imputation supplies a model input in the absence of an observation. The policy engine still treats a missing required fact as unavailable. [Workbench preprocessor](fraud_system/learning.py)

### 3.6.2 Feature Engineering

**Transaction-level transformations.** The baseline represents amount as `log(1 + amount)` and adds both an identity-row presence flag and the fraction of 13 selected identity fields observed. The logarithm compresses the right tail while preserving relative amount order. The enhanced profile adds relative daily and weekly sine and cosine encodings, fractional amount, offsets from selected D fields, and indicators for unavailable values. The cyclical features preserve proximity across a relative period boundary. Their interpretation depends on the undisclosed reference origin.

**Fitted group references and replay velocity.** Historical aggregation can capture patterns that are absent from a single payment (Whitrow et al., 2009). The enhanced workbench fits references for `card1`, `addr1` and their combination on the relevant training fold. Groups with at least five observations supply a log-frequency feature and the difference between the transaction’s log amount and the group mean. Unseen or undersized groups have zero recorded frequency and a missing difference before imputation. At inference, these references remain fixed. Replay velocity uses a separate calculation based on transactions sharing the joint proxy strictly before the current time and within 900 seconds. Earlier rows from the same split provide warm-up context, which is reconstructed on retry. Same-time rows are excluded from the count, and manual assessments may have a proxy with no corresponding history. [Enhanced features](fraud_system/transaction_features.py) · [Replay implementation](fraud_system/worker.py)

**Expanded research features.** The supplementary experiments include extra card, address, distance, matching and identity fields, fitted categorical codes and frequencies, and a subset of 86 Vesta fields. The earliest 45,000 labelled records determine the Vesta subset. Within each consecutive group of up to eight V fields, the procedure retains the two strongest by univariate AP among a presence indicator and both directions of the observed values. Hashed attribute combinations form entity proxies. The research features record historical counts, differences from previous mean log amounts and smoothed fraud rates of (observed frauds + 0.35)/(prior count + 10). Training observations use histories from earlier relative weeks, and the later windows use references frozen from the completed fitting block. The tuned profile uses additional entity keys. The method prevents a label from entering its own transaction’s feature, but assumes earlier labels were already available without explicit verification delays. [Expanded research features](fraud_system/precision_study.py)

### 3.6.3 Handling Imbalanced Data

The development search considered class weighting because fraud was rare and each false alert creates additional review work. Logistic Regression had balanced and unweighted candidates, Random Forest had alternative weighting configurations, and some XGBoost candidates used a positive-class weight. The workbench retains natural prevalence in each time window. Random Forest uses its usual internal bootstrap procedure to construct diverse trees, and the preprocessing pipeline uses no synthetic oversampling. Isolation Forest is fitted without access to fraud labels.

Weighting can shift the scale of supervised scores, so the procedure fits calibrators separately and selects operating thresholds on later development data (Silva Filho et al., 2023). The test reports ranking measures and frozen-threshold confusion matrices. In a low-prevalence population, a small false-positive rate can still generate a large review queue, which makes alert counts and precision important alongside recall (Saito and Rehmsmeier, 2015). [Model parameter search](fraud_system/learning.py)

## 3.7 Proposed Agentic Multi-Agent System

The application uses a coordinator-driven workflow to divide transaction monitoring into specialist responsibilities. Agent-oriented design supports defining these responsibilities and the information exchanged between them (Jennings, 2000). In this implementation, each agent is a programmatic stage with a specified input and output. The coordinator determines the order of execution, records the route taken and persists the resulting assessment for review.

The always-run and adaptive modes share the same data processing, models and simulated policy rules. The execution mode controls whether eligible enhanced checks are evaluated. Optional explanations and reports use the evidence from the completed run. [Workflow coordinator](fraud_system/workflow.py)

### 3.7.1 Agentic AI Architecture

**User interface and API.** The React and TypeScript workbench supports scoring, historical replay, alerts, case review, explanation and report export. Operators submit transactions and request replay. Investigators can work with cases, reviewers record formal dispositions and approve reports, and auditors can inspect evidence and retrieve approved exports. FastAPI validates requests and permissions, opens case runs and queues jobs.

**Persistence and execution.** PostgreSQL stores the job queue, case runs and evidence. SQLAlchemy defines the relational schema, and Alembic manages migrations. The API returns a job identifier so the interface can track progress. A separate Python worker loads the verified scoring bundle for its configured version, then claims jobs for that version and runs the monitoring, scoring, risk and policy stages. The worker persists the recommendation, evidence trace and any alerts before optional attribution, summary and report jobs proceed. The native and container configurations default to the selected chronological bundle, `v004`. The API and worker share the database and configured model version. Stored jobs and case runs retain the bundle used at the time of assessment. [Application service](fraud_system/api.py) · [Worker](fraud_system/worker.py) · [Database schema](fraud_system/db.py) · [Service configuration](compose.yaml)

The architecture below shows the flow from a user request to a stored assessment and its later explanation or report.

```mermaid
flowchart LR
    A["React workbench"] --> B["FastAPI"]
    B --> A
    B --> C["PostgreSQL jobs and case evidence"]
    C --> D["Scoring worker"]
    D --> E["Monitoring and feature preparation"]
    E --> F["Fraud and anomaly scoring"]
    J["Versioned scoring bundle"] --> E
    J --> F
    F --> G["Risk assessment and policy checks"]
    G --> H["Recommendation, trace and alert"]
    H --> C
    C --> I["Worker explanation and report jobs"]
    I --> C
    C --> B
```

The stored run is the point of reference for later investigation. An enrichment job can retrieve the original inputs and version metadata even after the initial decision is available in the interface.

### 3.7.2 Intelligent Agents and Their Roles

The agents produce complementary evidence at different points in the assessment.

- **Monitoring** prepares the transaction representation and records input completeness and availability of earlier activity.
- **Fraud detection** obtains the three supervised model probabilities, applies their calibrators and records the weighted score, threshold comparison and model disagreement.
- **Anomaly detection** supplies an Isolation Forest score and its percentile relative to the fitted reference distribution.
- **Risk assessment** combines the fraud probability, anomaly percentile and business indicators into a score and band. Missing core scores lead to an incomplete risk assessment.
- **Compliance and coordination** apply the experimental rules, determine the execution route and resolve the recommendation using the policy’s precedence and overrides.
- **Alerting** records the reasons for escalation and creates one alert per actionable run with a severity based on policy and risk evidence.
- **Explainability** exposes the process trace and computes local SHAP for eligible review cases or on request. The optional summary job selects case facts for an individual assessment.
- **Reporting** assembles a versioned report from the assessment and review record. It applies the selected template or validated section ordering, with export subject to human approval.

The outputs can be inspected separately. Changing an amount rule can change the recommendation while the model score remains fixed. The review record links the investigator’s action or the reviewer’s disposition to the run without overwriting the original recommendation. [Agent stages and evidence](fraud_system/workflow.py) · [Rule implementation](fraud_system/policy.py)

### 3.7.3 Agent Communication Mechanism

Communication occurs at two levels. Within a scoring run, stages use direct function calls and typed state. The fraud, anomaly and risk objects pass scores, thresholds and outcome details to the next operation. Between the API and worker, PostgreSQL stores the requested operation, bundle version, owner, progress and result. Workers use row locks, time-limited leases and bounded retries. A replay saves its progress and rebuilds its preceding-event context when retried. The API compares request fingerprints for each idempotency key scoped to the actor and route. An identical retry returns the earlier result, while reuse of the same key with a different request generates a conflict.

The case identifier groups related assessments. A run identifier distinguishes individual assessments, and the event identifiers preserve their evidence in order. Each event records the responsible stage, UTC processing time, relative source time, input fingerprint, reason and version information. Evidence can also reference earlier events. The worker records the assessment, evidence events and related case or alert changes in a transaction. Review notes, escalation, disposition and report approval add their own events, with later requests checked against the current case version and associated evidence. This applies the provenance principle of linking outputs to the inputs and activities that produced them (Herschel, Diestelkämper and Ben Lahmar, 2017). [Queue and evidence persistence](fraud_system/worker.py) · [Review and approval API](fraud_system/api.py)

## 3.8 Compliance Monitoring Framework…

The compliance framework applies a versioned simulation policy, `simulation-1`, to the recorded scoring and transaction evidence. Policy configuration is stored with each scoring bundle so the original thresholds, severity levels and rule requirements can be identified for a historical run. The purpose is to test whether the application evaluates and documents experimental controls consistently.

The evaluation separates three decisions. Rule applicability determines which checks concern the transaction. Routing determines which eligible enhanced checks are executed. Decision precedence determines whether the system records simulated approval, recommends review or recommends a block. This separation makes it possible to identify why a finding or escalation differs between the two workflows. [Experimental policy](fraud_system/policy.py)

### 3.8.1 Compliance Validation Process

**Mandatory rules.** `INPUT_EVIDENCE` checks for the scoring evidence needed to calculate risk. `HIGH_AMOUNT` raises a warning at or above 1,000 dataset amount units. Both workflows apply these rules.

**Enhanced rules.** `RAPID_REPEAT` raises a warning when an available card-and-address proxy has at least four earlier transactions within 900 seconds. `UNUSUAL_PATTERN` raises a warning at an anomaly percentile of 0.90 or greater. `SIMULATED_MATCH` tests a watch-list flag supplied only by the synthetic fixture, with a positive match triggering the experimental block rule.

Each result records the rule version, input, comparator, cutoff, unit, severity, available value and reason. A cleared check is `PASS`, a review trigger is `WARN`, a block trigger is `FAIL`, and unavailable required evidence is `UNKNOWN`. The policy distinguishes `NOT_APPLICABLE` from `SKIPPED_BY_POLICY`. A repeat-payment rule is inapplicable without both parts of the proxy. With a valid proxy and unavailable history, the result is unknown. The workflow treats an explicit error finding as a review condition.

The amount fixtures test 999, 1,000 and 1,001 units. The first clears the rule, while values at or above the cutoff produce a warning. A separate case verifies that unavailable history is recorded as unknown. These observations establish how the coded policy treats boundary values and incomplete inputs. [Policy definitions](fraud_system/policy.py) · [Scenario checks](fraud_system/evaluation.py)

### 3.8.2 Regulatory Decision Workflow

The coordinator computes risk and applies the mandatory checks before selecting a route for the enhanced rules. The adaptive route can be reduced only when risk is low and there is no override. Overrides include incomplete scores, a fraud flag, component disagreement of at least 0.25, an anomaly percentile meeting the 0.97 flag threshold, missing history for a valid proxy, an adverse or incomplete mandatory finding, or a synthetic fixture. The always-run route evaluates all applicable enhanced rules for which evidence is available.

A confirmed experimental block takes precedence and yields `RECOMMEND_BLOCK`. Warnings, failed or unavailable checks, overrides, and a medium or high risk band under the configured policy lead to `REVIEW`. The remaining cases receive `APPROVE_SIMULATED`. The output records the route, reasons and whether review is required. Investigators can claim, annotate or escalate a case. Reviewers can record a disposition with evidence references, separately from the fraud label and the initial system recommendation. [Routing and decision precedence](fraud_system/policy.py) · [Case review API](fraud_system/api.py)

The enhanced-warning fixture illustrates the impact of selective execution. For an amount of 40 dataset units, a fraud score of 0.0001 and an anomaly percentile of 0.91, the risk score is approximately 22.76. The anomaly score meets the enhanced warning threshold of 0.90 while remaining below the 0.97 routing override. Always-run records the unusual-pattern warning and recommends review. The eligible adaptive route records the check as skipped and recommends simulated approval. [Scenario results](artifacts/evaluations/v003/report.json)

### 3.8.3 Enterprise Risk Assessment

The implemented risk assessment prioritises individual transactions. Let $p$ be the calibrated ensemble fraud probability and $a$ the empirical anomaly percentile. The business component $b$ uses the indicators $I_A$ and $I_V$, which equal one when the amount reaches 450 dataset units or the observed velocity reaches four preceding payments, respectively.

$$
b = 0.75 I_A + 0.25 I_V, \qquad R = 100(0.65p + 0.25a + 0.10b).
$$

Scores below 30 are low risk, those from 30 up to 65 are medium risk, and scores of 65 or above are high risk. Unobserved velocity contributes zero optional points and remains recorded as unknown. Missing fraud or anomaly scoring evidence yields an incomplete risk band, which blocks simulated approval through the normal decision logic. These rules allow a reviewer to reproduce both the score and the route.

The weights are explicit experimental choices. A transaction can be prioritised because of an anomaly or the business component even when its fraud probability does not cross the model cutoff. An institution-wide assessment would also need information about exposure, losses and countermeasures (Vanini et al., 2023). [Risk calculation and bands](fraud_system/policy.py)

## 3.9 Fraud Detection Framework…

The fraud detection framework produces two outputs for the coordinator. The supervised classifiers estimate fraud probability, which the workbench combines using fitted calibration functions and stored ensemble weights. Isolation Forest produces a separate anomaly percentile based on a reference distribution. Keeping these signals distinguishable allows the study to assess fraud ranking and to inspect how unusual activity affects risk or policy routing.

The same fitted feature processor and versioned settings support single-transaction scoring and batch evaluation. Wider-feature experiments use the shared later holdout to study classifiers with additional transaction and historical evidence. Those research configurations are reported separately so their feature and label-availability assumptions remain explicit. [Scoring implementation](fraud_system/learning.py) · [Expanded research experiments](fraud_system/precision_study.py)

### 3.9.1 Machine Learning Model

**Model selection and fitting.** Two expanding-window validation folds were formed within the fitting block. Each preprocessor was fitted on its own training data. Mean validation AP was used to select candidate configurations. XGBoost used early stopping in these folds, and the median selected number of iterations set the final boosting rounds. The linear model provides a regularised comparison, while bagged and boosted trees can model interactions among transaction features (Breiman, 2001; Friedman, 2002).

The main workbench configurations were as follows.

- **Logistic Regression.** The selected `v003` configuration uses balanced class weighting, inverse regularisation strength 0.15 and the LBFGS solver.
- **Random Forest.** The selected `v003` configuration uses 48 trees, a maximum depth of 23, a minimum of five observations per leaf and square-root feature sampling, with no class weights.
- **XGBoost.** The `v003` configuration uses CPU histogram construction with depth eight, learning rate 0.075, minimum child weight 10 and L2 penalty six. Row and column subsampling are 0.90 and 0.88. The final model has 278 boosting rounds. The reference model used 86 rounds and depth six.
- **Isolation Forest.** The detector uses 90 trees and at most 512 observations per tree. It is fitted on the full fitting input matrix without fraud labels. Its empirical score reference comes from the calibration window (Liu, Ting and Zhou, 2008).

**Calibration and bundle checks.** For each supervised component, the procedure fits a sigmoid mapping on the logit of the initial probability. It also fits an isotonic mapping when the calibration window contains at least 30 frauds. The mapping with lower Brier loss on the selection window is retained. The full reference and enhanced models use isotonic calibrators for Logistic Regression and XGBoost and sigmoid calibration for Random Forest. This separation keeps calibration model selection outside the final holdout (Silva Filho et al., 2023).

The smoke bundle `v001` uses 3,000 observations per development window. The full workbench bundles contain fitted models, preprocessing, calibrators, anomaly and explanation references, thresholds and policy settings. The selected `v004` bundle retained the `v003` estimator settings and fitted them on 59,054 additional early transactions. It re-estimated preprocessing, probability calibration, ensemble weights and thresholds within its own development windows. Each manifest records software versions, fitting parameters and checksums for sources and bundle contents. The application verifies the required files and configuration before loading a trusted bundle. [Training code](fraud_system/learning.py) · [Reference manifest](artifacts/models/v003/manifest.json) · [Selected model manifest](artifacts/models/v004/manifest.json)

**Expanded-feature experiments.** The standard, larger-fit and tuned experiments retain the same holdout while using approximately 60%, 75% and 78% of the labelled dataset for fitting respectively. The larger-fit experiment uses 442,905 fit records and 29,527 each for calibration and selection. The tuned experiment uses 460,621 fit records and 20,669 each for calibration and selection. The tuned XGBoost search reuses a quantised representation of a file-backed input matrix across six configurations at depths five to ten and fits a sigmoid calibrator for each candidate.

The individual expanded-feature study uses the tuned split. Its selected Logistic Regression uses 96 features, up to 112 quantile bins and a missing bin. The selected Random Forest uses 64 trees and depth 30, with sample and feature fractions of 0.70 and 0.20. The selected XGBoost uses depth eight and 440 rounds. The selected Isolation Forest uses 128 trees with a sample cap of 512. Its features exclude historical fraud rates, and its percentile mapping uses no labels. A labelled development window informs its final threshold. These experiments evaluate full benchmark records with additional information and are kept separate from the serving bundles for manual assessments. [Expanded training implementation](fraud_system/precision_study.py) · [Individual-model study](fraud_system/individual_study.py)

### 3.9.2 Fraud Classification Process

The ensemble probability $p$ is the weighted average of the supervised models’ calibrated probabilities $p_i$, with nonnegative weights $w_i$ that sum to one.

$$
p = \sum_i w_i p_i.
$$

The selection grid compares equal weights with alternatives in one-eighth increments. The reference grid requires positive weight for all three models, and the enhanced grid permits zero weights. AP on the selection window determines the preferred combination. In Logistic Regression, Random Forest and XGBoost order, the weights are 0.125, 0.250 and 0.625 in `v002`, 0, 0.250 and 0.750 in `v003`, and 0, 0.125 and 0.875 in the selected `v004` bundle. The selected bundle uses sigmoid calibration for the two tree models and isotonic calibration for Logistic Regression. The linear model’s probability remains available for comparison and for calculating disagreement, the difference between the highest and lowest component probabilities. The stored weighted contributions sum to the ensemble probability. [Selected scoring settings](artifacts/models/v004/scoring.json)

The `v002` threshold of 0.07318 was chosen against a 10% flag budget on the selection window. The enhanced procedure takes the higher of the cutoff for that budget and the highest threshold that recovers at least 65% of selection frauds. The budget therefore has priority if the two requirements conflict. For `v004`, the resulting cutoff of 0.08257 produced 37.42% precision, 65.06% recall and a 6.10% flag rate in the selection window. Component thresholds use the 10% budget independently. Scores equal to or above the stored cutoff are flagged. The alert rate on later transactions depends on their score distribution.

Isolation Forest outputs are sign-reversed so that larger scores indicate greater unusualness. The model reports the fraction of calibration reference scores at or below the current score. The anomaly flag activates at the 97th reference percentile, and the fraud flag follows its own cutoff. The proportion of later transactions above the anomaly threshold can differ from 3% because the percentile was defined using the calibration population. [Workbench scoring settings](artifacts/models/v004/scoring.json)

The expanded-feature experiments choose weights from one-eighth increments by maximising the smaller of precision and recall on the selection window, with AP used for ties. The first two blends include the `v003` reference. The final tuned mixture weights the depth-nine model at 75% and the depth-seven and depth-eight models at 12.5% each, with a zero weight on `v003`. Some earlier reference development data overlap the pre-holdout windows of the supplementary runs. Each individual run keeps the final holdout outside its own selection procedure, while repeated examination of the holdout limits its role as an independent replication across experiments. [Tuned research settings](artifacts/evaluations/precision-recall-tuned-study.json)

For example, calibrated Random Forest and XGBoost probabilities of 0.04 and 0.10 give a `v004` ensemble score of 0.0925, above the stored cutoff of about 0.08257. The policy stage can then use the flag with the other triage evidence.

## 3.10 Explainable AI and Generative AI Integration

The application supports three related explanation tasks. Model attributions describe which inputs contributed to a model output. The decision trace shows how scores, risk factors and rule findings led to an operational recommendation. A case summary or report presents selected evidence for a reader. The design follows the distinction between feature attribution and rule-based explanation in financial XAI research (Černevičienė and Kabašinskas, 2024).

Each view uses the same recorded run, with its model and policy versions. Optional generation organises verified material after scoring and recommendation evidence has been recorded.

### 3.10.1 Explainable Decision Support

**Component explanations.** LinearSHAP explains Logistic Regression using 96 observations from the seeded training background. Path-dependent TreeSHAP uses the fitted tree paths for Random Forest and XGBoost (Lundberg et al., 2020). The positive-class outputs are expressed as linear-model log-odds, uncalibrated forest probabilities and raw XGBoost margins. One-hot contributions are grouped under their source fields. Each explanation records the base value, the 12 groups with largest absolute contributions, their signed values, the combined contribution of the remaining groups and the explained output. The application checks that the base plus all contributions reconstructs that output within 0.004. To account for the calibrated ensemble, the interface separately shows each component’s calibrated probability, stored weight and contribution to the weighted score. [Local attribution implementation](fraud_system/explain.py)

**Decision and cohort evidence.** The case trace records the score and cutoff, anomaly percentile, risk points, rule outcomes, route and review reasons. Global attribution analysis uses a seeded sample of up to 120 records per sufficiently represented cohort. It reports mean absolute grouped SHAP, standard errors and signed quantiles. Grouped permutation importance measures the AP loss from three shuffles of each predictor group in a sample of 800 holdout rows. It includes source-family groups such as `C1` with `C2`, and amount with log amount. [Global interpretation artefact](artifacts/evaluations/v004/interpretability.json)

**Fidelity and stability.** The local rubric draws one observation for each occupied combination of true label, model flag, risk band and identity availability. It checks coverage of model evidence, risk arithmetic, rule findings, routing and review reason. A 1% amount change and, for Logistic Regression, an alternate 64-row background support top-five Jaccard overlap checks. The evaluation also re-scores hypothetical amounts at 80% and 120% of the original, bounded below by 0.01, to identify classifier threshold crossings. These tests address numerical fidelity and sensitivity. Whether a change is feasible or would alter the operational recommendation depends on case and policy evidence (Vilone and Longo, 2021). [Explanation evaluation](fraud_system/evaluation.py)

**Optional decision summary.** An individual assessment has a deterministic summary. When Microsoft Foundry is configured, the worker sends a minimised dictionary of approved facts. The response selects an ordered list of two or three distinct known evidence IDs, including the action and a supporting reason when available. The application reconstructs the narrative from approved sentences. Raw transaction identifiers, source payment values and identity inputs are kept out of the call. Invalid output or an unavailable service leaves the deterministic summary available. This summary integration is separate from local report drafting. [Decision summary implementation](fraud_system/foundry.py)

### 3.10.2 Automated Audit Report Generation…

A report request identifies an existing run. The application snapshots its recommendation and evidence, model bundle, policy version, current case version and recorded reviews. The deterministic report has four sections covering the decision, model and risk evidence, experimental policy findings and human review. Each section links to relevant evidence event IDs where available. A SHA-256 hash associates the generated content with its evidence packet.

The optional generative draft sends those template sections to a loopback endpoint implementing the Ollama generate contract. The endpoint may reorder the sections. Each title, body and set of evidence IDs must match the template exactly, with each section present once. A rejected response, invalid endpoint or unavailable generator triggers the deterministic fallback with a recorded reason. A validated draft records the provider, model and prompt version. This design applies the principle of checking generated statements against source data and limits the model’s role to organising fixed content (Thomson, Reiter and Sundararajan, 2023; Mökander et al., 2024). [Report generation and validation](fraud_system/reporting.py)

### 3.10.3 Compliance Report Generation…

The audit report includes the recorded status and reason for each experimental policy rule. Together with the risk calculation and reviewer record, these findings explain the grounds for simulated approval, referral or a block recommendation. A reviewer can approve a specific ready report version when its case snapshot is current. For a run requiring review, the packet must include the reviewer’s disposition. A changed case requires a new report version before approval.

The API stores the approver and approval time and adds an approval event to the run. Authorised reviewers and auditors can export an approved report in JSON or PDF. The resulting document supports inspection of the simulated controls and human action. Statutory reporting would require jurisdiction-specific obligations and an institutional filing process. [Approval and export implementation](fraud_system/api.py) · [Approved example](artifacts/verification/approved-full-model-report.pdf)

## 3.11 Performance Evaluation…

**Primary chronological evaluation of the selected ensemble.** The latest 118,108 transactions contained 4,064 labelled frauds, a prevalence of 3.44%. The ensemble achieved AP 0.5073, ROC-AUC 0.9050 and Brier loss 0.02255. At the frozen cutoff of 0.08257, it issued 8,555 alerts, with 2,566 true positives, 5,989 false positives, 108,055 true negatives and 1,498 false negatives. Precision was 29.99%, recall was 63.14%, F1 was 0.4067 and accuracy was 93.66%. Standalone XGBoost approached the ensemble in AP at 0.5062. Its own threshold recovered 72.02% of frauds at 21.36% precision, yielding a lower F1 of 0.3295. Random Forest and Logistic Regression achieved AP of 0.4475 and 0.2483, respectively. Isolation Forest reached AP 0.0821 and retained its role as a separate anomaly signal. [Primary evaluation](artifacts/evaluations/v004/report.json)

**Basis for model selection.** On the shared final 15%, the selected ensemble improved AP from 0.4959 to 0.5155 and F1 from 0.3620 to 0.4101 relative to `v003`. At the two frozen thresholds, precision rose from 24.85% to 30.10% and recall fell from 66.62% to 64.35%, with 1,672 fewer alerts and 70 fewer detected frauds. At the same 8,264 alerts, the selected ranking recovered 2,114 frauds compared with 2,054 for its predecessor. At the same 2,054 recoveries it required 807 fewer alerts. These matched points describe the rankings retrospectively. The application uses the threshold set on its selection window. The stronger ranking at common review constraints supported selection of this bundle for the workbench. [Matched comparison](artifacts/research/chronological-80-20/comparison.json)

**Supplementary split and prevalence analysis.** Random stratification at the original fraud proportion yielded AP 0.7493, ROC-AUC 0.9529, precision 78.14%, recall 64.70% and F1 0.7079. The test rows spanned the same period as development data, so these scores describe within-period generalisation. The primary chronological result describes generalisation to later payments in the dataset. In the equal-class sampling experiment, performance on the original-prevalence chronological holdout fell to AP 0.4828 from 0.5073 for the selected ensemble. The balanced sample changed the available training observations and the distribution used for calibration and threshold selection. On the balanced selection sample, a 10% alert budget capped possible recall at 20%. These conditions explain why precision on an equal-class sample is a different quantity from precision on the original transaction stream (Saito and Rehmsmeier, 2015). [Stratified evaluation](artifacts/research/stratified-80-20/results.json) · [Equal-class comparison](artifacts/research/chronological-80-20/class-balanced/comparison.json)

The evaluation examines three questions. The first is how well the models rank and flag fraud on later labelled transactions. The second is how selective execution changes the coverage and runtime of simulated policy checks under the same scoring conditions. The third is what decision evidence and reporting behaviour the prototype can verify. Each set of results is read against its corresponding benchmark.

**Earlier workbench results on the shared chronological holdout.** The final 88,581 transactions contain 3,083 frauds, a prevalence of 3.48%. A constant prevalence baseline has AP 0.0348, 96.52% accuracy and zero recall at its reported operating point. The high baseline accuracy follows from the predominance of non-fraud cases. The following results document the earlier `v003` workbench at its frozen cutoffs.

- **Logistic Regression.** AP 0.2042, ROC-AUC 0.8128, precision 14.74%, recall 57.28%, F1 23.45% and Brier loss 0.03685.
- **Random Forest.** AP 0.4725, ROC-AUC 0.8765, precision 17.64%, recall 69.83%, F1 28.17% and Brier loss 0.02413.
- **XGBoost.** AP 0.4744, ROC-AUC 0.8983, precision 21.01%, recall 71.07%, F1 32.43% and Brier loss 0.02393.
- **Calibrated ensemble.** AP 0.4959, ROC-AUC 0.8998, precision 24.85%, recall 66.62%, F1 36.20% and Brier loss 0.02350. It produced 2,054 true positives, 6,210 false positives, 79,288 true negatives and 1,029 false negatives, giving 91.83% accuracy and 8,264 fraud flags.
- **Isolation Forest.** AP 0.0892, ROC-AUC 0.7104, precision 12.99%, recall 17.35% and F1 14.86% under the 0.97 reference-percentile threshold. Its 93.08% accuracy coexists with low recovery of labelled fraud. [Enhanced workbench results](artifacts/evaluations/v003/report.json)

The `v002` ensemble achieved AP 0.4466, ROC-AUC 0.8811, Brier loss 0.02532, precision 18.40% and recall 68.57%, with 11,490 flags, 2,114 true positives and 9,376 false positives. Its Random Forest had the highest AP among that bundle’s models, at 0.4585. The `v003` ensemble gained 0.0493 AP over the reference and reduced false alerts by 3,166 at the respective frozen thresholds. It also detected 60 fewer frauds at those thresholds. The matched operating-point analysis uses the observed holdout outcomes to compare the two rankings under common review constraints. When each ranking recovered 2,114 frauds, `v003` achieved 23.33% precision and reduced false alerts by 2,428. At 11,490 flags it found 2,254 frauds, 140 more than `v002`. At 4,429 flags, close to a 5% review budget, precision and recall were 38.74% and 55.66% for `v003`, compared with 33.35% and 47.91% for `v002`. The gains under matched constraints support the quality of the enhanced ranking on this dataset. [Reference workbench results](artifacts/evaluations/v002/report.json) · [Matched comparisons](artifacts/evaluations/v003/report.json)

**Identity and feature-coverage sensitivity.** The selected ensemble reached AP 0.6904 and recall 80.58% among 23,769 transactions with an identity row, including 2,219 frauds. Among the 94,339 transactions without an identity row, including 1,845 frauds, AP was 0.2398 and recall was 42.17%. The cohorts differ in prevalence and transaction composition, so the comparison describes observed performance under each level of identity availability. In a separate sensitivity comparison, uncalibrated full Logistic Regression achieved AP 0.2704, while the restricted model using amount, product, limited card and device inputs and identity summaries reached 0.1295. The difference is for the two predictor sets as a whole. Isotonic calibration can introduce score ties, so the feature comparison uses uncalibrated scores for both models. [Cohort and feature-coverage results](artifacts/evaluations/v004/report.json)

**Expanded-feature research results.** The first joint-target study used the standard fitting window. It reached AP 0.5781 and achieved 50.65% precision and 56.99% recall at the frozen cutoff of 0.19474. With the larger fitting window, AP reached 0.6362, and precision and recall were 60.68% and 58.77% at 0.23899. The standard run’s retrospective sweep reached at most 44.18% recall above 80% precision and 17.48% precision above 80% recall. For the larger-fit study these respective values were 49.37% and 24.00%. Neither ranking contained a holdout threshold meeting both 80% requirements. Differences in fitted candidates accompany the change in the fitting window, so the gain cannot be assigned to training-set size alone. [Standard-fit study](artifacts/evaluations/precision-recall-target-study.json) · [Larger-fit study](artifacts/evaluations/precision-recall-larger-fit-study.json)

The tuned ensemble recorded AP 0.6638 and, at its development-selected threshold of 0.25848, achieved 97.50% accuracy, 65.27% precision and 59.97% recall. There were 1,849 true positives and 984 false positives among 2,833 alerts, with 1,234 frauds below threshold. Accuracy, precision and recall each exceeded 50%. At the frozen cutoff, one more detected fraud would have moved recall above the joint 60% target. The retrospective sweep found a nearby cutoff at which both measures exceeded 60%. Because that cutoff was identified using holdout outcomes, it describes ranking capacity retrospectively. Prospective verification would require a later evaluation set. The earlier tuned run achieved AP 0.6537 and 61.14% precision and 59.55% recall at its frozen threshold. [Final tuned study](artifacts/evaluations/precision-recall-tuned-study.json) · [Earlier tuned study](artifacts/evaluations/precision-recall-tuned-initial.json)

On the same tuned-study windows, quantile-binned Logistic Regression achieved AP 0.5721, accuracy 96.81%, precision 54.13% and recall 54.85%. Random Forest reached AP 0.6240, accuracy 97.14%, precision 58.90% and recall 59.33%. Standalone XGBoost reached AP 0.6634, accuracy 97.49%, precision 65.34% and recall 59.55%. Isolation Forest achieved AP 0.0922, accuracy 90.19%, precision 13.93% and recall 35.13% against the fraud label. XGBoost alone performed close to the tuned ensemble. Their AP difference of about 0.0005 is descriptive and cannot establish a reliable advantage from blending without a further temporal replication or a suitable uncertainty analysis. The richer features that distinguish the workbench from the research models, including an assumed availability of historical fraud outcomes, are material to the interpretation (Dal Pozzolo et al., 2018). [Individual-model research results](artifacts/evaluations/individual-model-study.json)

**Orchestration effectiveness and runtime.** On the primary `v004` test set, always-run executed 460,487 applicable checks and found 16,637 warnings. It escalated 20,995 transactions and recovered 2,845 labelled frauds, giving 70.00% escalation recall. The adaptive route executed 260,938 checks and recovered 9,952 warnings, yielding 59.82% warning recall. It missed 6,685 warnings and escalated 14,324 transactions, including 2,695 labelled frauds, giving 66.31% escalation recall. The approximate paired 95% loss intervals were 3.06–4.18 percentage points for escalation recall and 33.07–45.51 points for warning recall. The boundary fixtures recorded zero critical mandatory misses. The constructed enhanced-warning example illustrates why skipping a check between the warning threshold and the anomaly override can change the recommendation. [Paired workflow and scenario results](artifacts/evaluations/v004/report.json)

The runtime benchmark used 32 cases, two repetitions and reversed mode order across repetitions. It recorded warm and cold workload timing, bundle load time, process CPU time, observed peak resident memory and throughput. Warm `v004` p50 and p95 were 42.4 and 48.7 ms for always-run, versus 44.1 and 52.5 ms for adaptive. Approximate single-process throughput was 23.24 and 22.26 transactions per second, respectively. Adaptive execution exceeded both coverage-loss limits and missed the latency target, supporting always-run as the application default. These timings represent the local scoring and coordination path on a Windows host with 16 logical CPUs. Request handling, database operations, queue waiting and asynchronous explanation work were outside the timed path. The earlier `v003` experiment showed the same direction of change in coverage and warm p95 for the two routes. [Primary workflow results](artifacts/evaluations/v004/report.json) · [Earlier workflow results](artifacts/evaluations/v003/report.json)

**Explanation and reporting outcomes.** The `v004` explanation rubric covered 20 sampled cases. The component attribution accounted for one of five evidence criteria. Combining it with the case trace satisfied all five criteria in each case. The maximum component additivity error was approximately 0.0000038. Four sampled observations crossed the classifier threshold under the tested amount changes. The rubric assesses numerical fidelity and the presence of decision evidence. Causal interpretations and practitioner understanding would require other evaluations (Lundberg et al., 2020; Vilone and Longo, 2021). [Local evidence rubric](artifacts/evaluations/v004/report.json) · [Grouped attribution and permutation analysis](artifacts/evaluations/v004/interpretability.json)

The deterministic template and generator-disabled fallback each returned the four required report sections in all 20 `v004` samples. The final software verification passed 26 tests, including isolated PostgreSQL tests for replay, score parity, attribution, job retry, evidence validation, reviewer approval and PDF export. The Foundry tests check that generated summaries use permitted evidence and that the application falls back when validation fails. These procedures measure structural correctness of evidence capture and export. Reviewer comprehension, investigation time and live generation reliability remain questions for an operational study. [Final software verification](artifacts/verification/v004/test-results.txt) · [Approved test report](artifacts/verification/v004/approved-report.pdf) · [Foundry tests](tests/test_foundry.py)

**Interpretation and validity.** The matched-recall comparisons quantify how classifier ranking affects false alerts under a common fraud-recovery constraint. The paired workflow comparison addresses a different source of referrals because simulated escalation also depends on risk, policy and previous activity. Adaptive execution bypassed inexpensive checks while retaining the dominant feature-preparation and scoring cost. The measured loss of warnings and failure to reach the latency target support the always-run default under the tested policy and workload.

The strongest empirical comparisons share one source and the same final time window. Model weights and cutoffs were frozen before individual test runs. The choice among evaluated bundles drew on the shared holdout results, so independent confirmation requires a new labelled temporal cohort. Dataset shift, label maturation, missing identity data and uncertain availability of anonymised fields restrict generalisation. Workbench versions and expanded research profiles differ in available predictors, fitted settings and training records. Their results estimate the performance of each complete configuration. A controlled investigation study with representative users would also be needed to assess whether the process evidence improves decisions, saves time or produces appropriately calibrated trust (Dal Pozzolo et al., 2018; Rudin, 2019; Miller, 2019).

## 3.12 Ethical Considerations

**Privacy and evidence minimisation.** The study uses secondary anonymised competition records. Payment, device and identity proxies can still encode sensitive patterns, so the original files and bundle artefacts remain local. The optional external summary service receives a minimised set of approved decision facts. The application applies authenticated sessions, role-based permissions and explicit report approval. Ethical deployment would also require a defined policy for retention, access and vendor processing (Jobin, Ienca and Vayena, 2019; Mökander et al., 2024).

**Errors and human oversight.** A false positive can add investigation workload and would risk delaying a legitimate payment in operational use. A false negative leaves an observed fraud unflagged. Reporting precision, recall and alert volume together makes the trade-off inspectable. Investigators can examine the scoring and policy evidence. Reviewers record reasoned dispositions associated with the run. The historical fraud label, simulated recommendation and human disposition are retained separately.

**Coverage and fairness.** The identity-availability comparison examines a difference in evidence coverage. Protected attributes and suitable outcome data would be needed to assess fairness for protected groups. Documenting the intended use, evaluation conditions and limitations supports scrutiny of the automated decision process (Mökander et al., 2021).

## 3.13 Alignment of Research Objectives with Methodology…

Each objective is linked to a method and the evidence used to assess it.

1. **Compare fraud models and the calibrated ensemble.** Use the primary 20% chronological test for the selected bundle and the common final 15% for matched comparisons between versions. The expanded-feature study addresses the effect of a wider evidence set. [Primary workbench results](artifacts/evaluations/v004/report.json) · [Matched comparison](artifacts/research/chronological-80-20/comparison.json) · [Expanded-feature research](artifacts/evaluations/precision-recall-tuned-study.json)
2. **Explain model outputs and operational decisions.** Use component SHAP and additivity checks for model fidelity. Assess whether the run trace covers the model evidence, risk arithmetic, rule findings, route and reason for review. Perturbation and background checks address explanation stability. [Interpretability analysis](artifacts/evaluations/v004/interpretability.json)
3. **Evaluate risk-adaptive execution.** Compare both routes using fixed model outputs and policy definitions. Measure rule workload, warning recall, fraud-escalation recall and warm latency, and use fixtures to test boundary behaviour. [Paired workflow protocol](artifacts/evaluations/v004/protocol.json) · [Paired workflow results](artifacts/evaluations/v004/report.json)
4. **Produce evidence-grounded reports under human oversight.** Generate reports from versioned case snapshots and validate any optional reordering. Verify that a reviewer’s approval and the selected export can be traced to the case run. [Report implementation](fraud_system/reporting.py) · [Approved example](artifacts/verification/approved-full-model-report.pdf)

This alignment identifies the evidence needed for each research claim. Benchmark scores measure historical prediction, policy comparisons and fixtures measure simulated control behaviour, and attribution and report checks measure what the recorded evidence can explain. Research with investigators would be needed to evaluate the effect on their judgement or review time.

## 3.14 Chapter Summary

This chapter presented the methodology for preparing IEEE-CIS data and integrating calibrated fraud models with anomaly detection, simulated controls, decision explanations and case reporting. The selected workbench ensemble uses a chronological 80/20 development and test design. Its gain on the shared holdout supports the choice for the application, while the stratified benchmark characterises performance in a sample with the original class proportions drawn from the same period. The paired policy evaluation supports always-run checks. The explanation and reporting checks document the evidence available from a saved assessment and reviewed report.

The enhanced workbench improved fraud ranking and reduced false alerts at a common recall. Expanded-feature experiments improved ranking further under their stated data assumptions. Adaptive routing executed fewer checks but missed warnings and fell short of the protocol’s coverage and latency criteria, supporting always-run as the default. The application demonstrates traceable payment triage and evidence-grounded reporting within the simulated setting. Generalisation, analyst usefulness and documentation time would require evaluation with later or operational data.

# References

Alexandre, C.R. and Balsa, J. (2023) ‘Incorporating machine learning and a risk-based strategy in an anti-money laundering multiagent system’, *Expert Systems with Applications*, 217, article 119500. [https://doi.org/10.1016/j.eswa.2023.119500](https://doi.org/10.1016/j.eswa.2023.119500)

Autio, C., Schwartz, R., Dunietz, J., Jain, S., Stanley, M., Tabassi, E., Hall, P. and Roberts, K. (2024) *Artificial Intelligence Risk Management Framework: Generative Artificial Intelligence Profile*. NIST AI 600-1. Gaithersburg, MD: National Institute of Standards and Technology. [https://doi.org/10.6028/NIST.AI.600-1](https://doi.org/10.6028/NIST.AI.600-1)

Basel Committee on Banking Supervision (2013) *Principles for effective risk data aggregation and risk reporting*. Basel: Bank for International Settlements. [BIS publication](https://www.bis.org/publ/bcbs239.htm)

Basel Committee on Banking Supervision (2021) *Revisions to the Principles for the Sound Management of Operational Risk*. Basel: Bank for International Settlements. [BIS publication](https://www.bis.org/bcbs/publ/d515.htm)

Bockel-Rickermann, C., Verdonck, T. and Verbeke, W. (2023) ‘Fraud analytics: A decade of research: Organizing challenges and solutions in the field’, *Expert Systems with Applications*, 232, article 120605. [https://doi.org/10.1016/j.eswa.2023.120605](https://doi.org/10.1016/j.eswa.2023.120605)

Breiman, L. (2001) ‘Random forests’, *Machine Learning*, 45(1), pp. 5–32. [https://doi.org/10.1023/A:1010933404324](https://doi.org/10.1023/A:1010933404324)

Carcillo, F., Le Borgne, Y.-A., Caelen, O., Kessaci, Y., Oblé, F. and Bontempi, G. (2021) ‘Combining unsupervised and supervised learning in credit card fraud detection’, *Information Sciences*, 557, pp. 317–331. [https://doi.org/10.1016/j.ins.2019.05.042](https://doi.org/10.1016/j.ins.2019.05.042)

Černevičienė, J. and Kabašinskas, A. (2024) ‘Explainable artificial intelligence (XAI) in finance: A systematic literature review’, *Artificial Intelligence Review*, 57, article 216. [https://doi.org/10.1007/s10462-024-10854-8](https://doi.org/10.1007/s10462-024-10854-8)

Chen, T. and Guestrin, C. (2016) ‘XGBoost: A scalable tree boosting system’, in *Proceedings of the 22nd ACM SIGKDD International Conference on Knowledge Discovery and Data Mining*. New York: Association for Computing Machinery, pp. 785–794. [https://doi.org/10.1145/2939672.2939785](https://doi.org/10.1145/2939672.2939785)

Clarke, E. and Visser, J. (2019) ‘Pragmatic research methodology in education: Possibilities and pitfalls’, *International Journal of Research & Method in Education*, 42(5), pp. 455–469. [https://doi.org/10.1080/1743727X.2018.1524866](https://doi.org/10.1080/1743727X.2018.1524866)

Dal Pozzolo, A., Boracchi, G., Caelen, O., Alippi, C. and Bontempi, G. (2018) ‘Credit card fraud detection: A realistic modeling and a novel learning strategy’, *IEEE Transactions on Neural Networks and Learning Systems*, 29(8), pp. 3784–3797. [https://doi.org/10.1109/TNNLS.2017.2736643](https://doi.org/10.1109/TNNLS.2017.2736643)

Financial Action Task Force (FATF) (2012) *International standards on combating money laundering and the financing of terrorism & proliferation: The FATF Recommendations*. Paris: FATF. As amended. Accessed 8 December 2026. [Official recommendations](https://www.fatf-gafi.org/en/publications/Fatfrecommendations/Fatf-recommendations.html)

Friedman, J.H. (2002) ‘Stochastic gradient boosting’, *Computational Statistics & Data Analysis*, 38(4), pp. 367–378. [https://doi.org/10.1016/S0167-9473(01)00065-2](https://doi.org/10.1016/S0167-9473%2801%2900065-2)

Herschel, M., Diestelkämper, R. and Ben Lahmar, H. (2017) ‘A survey on provenance: What for? What form? What from?’, *The VLDB Journal*, 26(6), pp. 881–906. [https://doi.org/10.1007/s00778-017-0486-1](https://doi.org/10.1007/s00778-017-0486-1)

Hevner, A.R., March, S.T., Park, J. and Ram, S. (2004) ‘Design science in information systems research’, *MIS Quarterly*, 28(1), pp. 75–105. [https://doi.org/10.2307/25148625](https://doi.org/10.2307/25148625)

IEEE Computational Intelligence Society (IEEE-CIS) and Vesta (2019) *IEEE-CIS Fraud Detection*. Kaggle competition dataset and data documentation. Accessed 8 December 2026. [Competition data](https://www.kaggle.com/c/ieee-fraud-detection/data)

Jennings, N.R. (2000) ‘On agent-based software engineering’, *Artificial Intelligence*, 117(2), pp. 277–296. [Publisher record](https://www.sciencedirect.com/science/article/pii/S0004370299001071)

Jobin, A., Ienca, M. and Vayena, E. (2019) ‘The global landscape of AI ethics guidelines’, *Nature Machine Intelligence*, 1(9), pp. 389–399. [https://doi.org/10.1038/s42256-019-0088-2](https://doi.org/10.1038/s42256-019-0088-2)

Liu, F.T., Ting, K.M. and Zhou, Z.-H. (2008) ‘Isolation forest’, in *2008 Eighth IEEE International Conference on Data Mining*. IEEE, pp. 413–422. [https://doi.org/10.1109/ICDM.2008.17](https://doi.org/10.1109/ICDM.2008.17)

Lundberg, S.M. and Lee, S.-I. (2017) ‘A unified approach to interpreting model predictions’, in *Advances in Neural Information Processing Systems 30*, pp. 4765–4774. [NeurIPS proceedings](https://proceedings.neurips.cc/paper_files/paper/2017/hash/8a20a8621978632d76c43dfd28b67767-Abstract.html)

Lundberg, S.M., Erion, G., Chen, H., DeGrave, A., Prutkin, J.M., Nair, B., Katz, R., Himmelfarb, J., Bansal, N. and Lee, S.-I. (2020) ‘From local explanations to global understanding with explainable AI for trees’, *Nature Machine Intelligence*, 2(1), pp. 56–67. [https://doi.org/10.1038/s42256-019-0138-9](https://doi.org/10.1038/s42256-019-0138-9)

Miller, T. (2019) ‘Explanation in artificial intelligence: Insights from the social sciences’, *Artificial Intelligence*, 267, pp. 1–38. [https://doi.org/10.1016/j.artint.2018.07.007](https://doi.org/10.1016/j.artint.2018.07.007)

Mökander, J., Morley, J., Taddeo, M. and Floridi, L. (2021) ‘Ethics-based auditing of automated decision-making systems: Nature, scope, and limitations’, *Science and Engineering Ethics*, 27, article 44. [https://doi.org/10.1007/s11948-021-00319-4](https://doi.org/10.1007/s11948-021-00319-4)

Mökander, J., Schuett, J., Kirk, H.R. and Floridi, L. (2024) ‘Auditing large language models: A three-layered approach’, *AI and Ethics*, 4, pp. 1085–1115. [https://doi.org/10.1007/s43681-023-00289-2](https://doi.org/10.1007/s43681-023-00289-2)

Moreau, L. and Missier, P. (eds.) (2013) *PROV-DM: The PROV Data Model*. W3C Recommendation, 30 April. [W3C Recommendation](https://www.w3.org/TR/prov-dm/)

Ngai, E.W.T., Hu, Y., Wong, Y.H., Chen, Y. and Sun, X. (2011) ‘The application of data mining techniques in financial fraud detection: A classification framework and an academic review of literature’, *Decision Support Systems*, 50(3), pp. 559–569. [Publisher record](https://www.sciencedirect.com/science/article/pii/S0167923610001302)

Nguyen, N., Duong, T., Chau, T., Nguyen, V.-H., Trinh, T., Tran, D. and Ho, T. (2022) ‘A proposed model for card fraud detection based on CatBoost and deep neural network’, *IEEE Access*, 10, pp. 96852–96861. [https://doi.org/10.1109/ACCESS.2022.3205416](https://doi.org/10.1109/ACCESS.2022.3205416)

Niculescu-Mizil, A. and Caruana, R. (2005) ‘Predicting good probabilities with supervised learning’, in *Proceedings of the 22nd International Conference on Machine Learning*. New York: Association for Computing Machinery, pp. 625–632. [https://doi.org/10.1145/1102351.1102430](https://doi.org/10.1145/1102351.1102430)

Parikh, A., Wang, X., Gehrmann, S., Faruqui, M., Dhingra, B., Yang, D. and Das, D. (2020) ‘ToTTo: A controlled table-to-text generation dataset’, in *Proceedings of the 2020 Conference on Empirical Methods in Natural Language Processing*. Association for Computational Linguistics, pp. 1173–1186. [https://doi.org/10.18653/v1/2020.emnlp-main.89](https://doi.org/10.18653/v1/2020.emnlp-main.89)

Peffers, K., Tuunanen, T., Rothenberger, M.A. and Chatterjee, S. (2007) ‘A design science research methodology for information systems research’, *Journal of Management Information Systems*, 24(3), pp. 45–77. [https://doi.org/10.2753/MIS0742-1222240302](https://doi.org/10.2753/MIS0742-1222240302)

Politis, D.N. and Romano, J.P. (1994) ‘The stationary bootstrap’, *Journal of the American Statistical Association*, 89(428), pp. 1303–1313. [https://doi.org/10.1080/01621459.1994.10476870](https://doi.org/10.1080/01621459.1994.10476870)

Ribeiro, M.T., Singh, S. and Guestrin, C. (2016) ‘“Why should I trust you?” Explaining the predictions of any classifier’, in *Proceedings of the 22nd ACM SIGKDD International Conference on Knowledge Discovery and Data Mining*. New York: Association for Computing Machinery, pp. 1135–1144. [https://doi.org/10.1145/2939672.2939778](https://doi.org/10.1145/2939672.2939778)

Rudin, C. (2019) ‘Stop explaining black box machine learning models for high stakes decisions and use interpretable models instead’, *Nature Machine Intelligence*, 1(5), pp. 206–215. [https://doi.org/10.1038/s42256-019-0048-x](https://doi.org/10.1038/s42256-019-0048-x)

Saito, T. and Rehmsmeier, M. (2015) ‘The precision-recall plot is more informative than the ROC plot when evaluating binary classifiers on imbalanced datasets’, *PLOS ONE*, 10(3), article e0118432. [https://doi.org/10.1371/journal.pone.0118432](https://doi.org/10.1371/journal.pone.0118432) [PubMed](https://pubmed.ncbi.nlm.nih.gov/25738806/)

Silva Filho, T., Song, H., Perello-Nieto, M., Santos-Rodriguez, R., Kull, M. and Flach, P. (2023) ‘Classifier calibration: A survey on how to assess and improve predicted class probabilities’, *Machine Learning*, 112, pp. 3211–3260. [https://doi.org/10.1007/s10994-023-06336-7](https://doi.org/10.1007/s10994-023-06336-7)

Snyder, H. (2019) ‘Literature review as a research methodology: An overview and guidelines’, *Journal of Business Research*, 104, pp. 333–339. [https://doi.org/10.1016/j.jbusres.2019.07.039](https://doi.org/10.1016/j.jbusres.2019.07.039)

Thomson, C., Reiter, E. and Sundararajan, B. (2023) ‘Evaluating factual accuracy in complex data-to-text’, *Computer Speech & Language*, 80, article 101482. [https://doi.org/10.1016/j.csl.2023.101482](https://doi.org/10.1016/j.csl.2023.101482)

Vanini, P., Rossi, S., Zvizdic, E. and Domenig, T. (2023) ‘Online payment fraud: From anomaly detection to risk management’, *Financial Innovation*, 9, article 66. [https://doi.org/10.1186/s40854-023-00470-w](https://doi.org/10.1186/s40854-023-00470-w)

Vaswani, A., Shazeer, N., Parmar, N., Uszkoreit, J., Jones, L., Gomez, A.N., Kaiser, Ł. and Polosukhin, I. (2017) ‘Attention is all you need’, in *Advances in Neural Information Processing Systems 30*, pp. 5998–6008. [NeurIPS proceedings](https://proceedings.neurips.cc/paper_files/paper/2017/hash/3f5ee243547dee91fbd053c1c4a845aa-Abstract.html)

Vilone, G. and Longo, L. (2021) ‘Notions of explainability and evaluation approaches for explainable artificial intelligence’, *Information Fusion*, 76, pp. 89–106. [https://doi.org/10.1016/j.inffus.2021.05.009](https://doi.org/10.1016/j.inffus.2021.05.009)

Whitrow, C., Hand, D.J., Juszczak, P., Weston, D. and Adams, N.M. (2009) ‘Transaction aggregation as a strategy for credit card fraud detection’, *Data Mining and Knowledge Discovery*, 18(1), pp. 30–55. [https://doi.org/10.1007/s10618-008-0116-z](https://doi.org/10.1007/s10618-008-0116-z)

Yeh, C.-K., Hsieh, C.-Y., Suggala, A.S., Inouye, D.I. and Ravikumar, P.K. (2019) ‘On the (in)fidelity and sensitivity of explanations’, in *Advances in Neural Information Processing Systems 32*, pp. 10967–10978. [NeurIPS proceedings](https://proceedings.neurips.cc/paper_files/paper/2019/hash/a7471fdc77b3435276507cc8f2dc2569-Abstract.html)
