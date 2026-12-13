import { H1, H2, Select, Stack, Table, Text, useCanvasState } from "cursor/canvas";

type TableSection = { label: string; title: string; headers: string[]; rows: string[][]; description?: string };

const split: string[][] = [["Fit","70%","413,378","14,538","398,840","3.52%","Fit preprocessing, classifiers and Isolation Forest"],["Calibration","5%","29,527","1,025","28,502","3.47%","Fit probability calibrators and anomaly reference"],["Selection","5%","29,527","1,036","28,491","3.51%","Select calibrators, ensemble weights and thresholds"],["Development subtotal","80%","472,432","16,599","455,833","3.51%","Fit, calibration and selection combined"],["Final chronological test","20%","118,108","4,064","114,044","3.44%","Evaluate held-out later transactions"],["Dataset total","100%","590,540","20,663","569,877","3.50%","Labelled IEEE-CIS transactions"]];
const application: string[][] = [["Inputs","IEEE-CIS transaction fields and optional identity joined by TransactionID. Fitted features include amount, timing, missingness and card/address references."],["Fraud ensemble","87.5% sigmoid-calibrated XGBoost + 12.5% sigmoid-calibrated Random Forest."],["Logistic Regression","Isotonic-calibrated comparator. It contributes to the model disagreement signal and has zero ensemble weight."],["Alert selection","Frozen cutoff 0.08257. The selection window used a 10% alert budget and a 65% recall target, with priority given to the budget."],["Anomaly signal","Isolation Forest. Flag at the 97th calibration-reference percentile."],["Policy workflow","Always-run checks by default. Specialist agents record risk, policy outcomes and reasons for escalation."],["Explanation and reporting","Component SHAP plus decision trace. The report workflow uses reviewer approval and a deterministic fallback for optional generation."],["Unlabelled files","Competition test transactions and matching test identity data supply replay inputs."]];
const sections: Record<string, TableSection> = {
  "predictive": {
    "label": "Predictive metrics",
    "title": "Final v004 test ranking and classification",
    "headers": [
      "Model",
      "AP",
      "ROC-AUC",
      "Accuracy",
      "Precision",
      "Recall",
      "F1",
      "Brier loss"
    ],
    "rows": [
      [
        "Calibrated ensemble",
        "0.5073",
        "0.9050",
        "93.66%",
        "29.99%",
        "63.14%",
        "0.4067",
        "0.02255"
      ],
      [
        "XGBoost",
        "0.5062",
        "0.9039",
        "89.92%",
        "21.36%",
        "72.02%",
        "0.3295",
        "0.02266"
      ],
      [
        "Random Forest",
        "0.4475",
        "0.8844",
        "87.83%",
        "17.93%",
        "70.89%",
        "0.2862",
        "0.02472"
      ],
      [
        "Logistic Regression",
        "0.2483",
        "0.8155",
        "89.29%",
        "16.99%",
        "54.36%",
        "0.2588",
        "0.03414"
      ],
      [
        "Isolation Forest",
        "0.0821",
        "0.7129",
        "93.43%",
        "10.70%",
        "12.38%",
        "0.1148",
        "—"
      ],
      [
        "Constant prevalence baseline",
        "0.0344",
        "0.5000",
        "96.56%",
        "0.00%",
        "0.00%",
        "0.0000",
        "0.03323"
      ]
    ]
  },
  "confusion": {
    "label": "Confusion matrix and errors",
    "title": "Final v004 test confusion counts and error rates",
    "headers": [
      "Model",
      "Cutoff",
      "Alerts",
      "TP",
      "FP",
      "TN",
      "FN",
      "FPR",
      "FNR"
    ],
    "rows": [
      [
        "Calibrated ensemble",
        "0.08257",
        "8,555",
        "2,566",
        "5,989",
        "108,055",
        "1,498",
        "5.25%",
        "36.86%"
      ],
      [
        "XGBoost",
        "0.04237",
        "13,700",
        "2,927",
        "10,773",
        "103,271",
        "1,137",
        "9.45%",
        "27.98%"
      ],
      [
        "Random Forest",
        "0.06346",
        "16,070",
        "2,881",
        "13,189",
        "100,855",
        "1,183",
        "11.56%",
        "29.11%"
      ],
      [
        "Logistic Regression",
        "0.06392",
        "13,004",
        "2,209",
        "10,795",
        "103,249",
        "1,855",
        "9.47%",
        "45.64%"
      ],
      [
        "Isolation Forest",
        "0.97000",
        "4,700",
        "503",
        "4,197",
        "109,847",
        "3,561",
        "3.68%",
        "87.62%"
      ],
      [
        "Constant prevalence baseline",
        "0.50000",
        "0",
        "0",
        "0",
        "114,044",
        "4,064",
        "0.00%",
        "100.00%"
      ]
    ]
  },
  "benchmark": {
    "label": "Approaches tested",
    "title": "Ensemble benchmarks by evaluation cohort",
    "headers": [
      "Approach",
      "Test design",
      "Rows",
      "Fraud share",
      "AP",
      "Precision",
      "Recall"
    ],
    "rows": [
      [
        "v002 · reference ensemble",
        "60/15/10/15 chronological",
        "88,581",
        "3.48%",
        "0.4466",
        "18.40%",
        "68.57%"
      ],
      [
        "v003 · enhanced reference",
        "60/15/10/15 chronological",
        "88,581",
        "3.48%",
        "0.4959",
        "24.85%",
        "66.62%"
      ],
      [
        "v004 · active ensemble",
        "70/5/5/20 chronological",
        "118,108",
        "3.44%",
        "0.5073",
        "29.99%",
        "63.14%"
      ],
      [
        "v005 · 50/50 holdout",
        "Chronological, 50% fraud",
        "8,128",
        "50.00%",
        "0.9068",
        "99.50%",
        "24.41%"
      ],
      [
        "v005 · original-prevalence check",
        "Chronological, original prevalence",
        "118,108",
        "3.44%",
        "0.4828",
        "83.57%",
        "24.41%"
      ],
      [
        "v006 · same-proportion stratification",
        "70/5/5/20 random stratified",
        "118,108",
        "3.50%",
        "0.7493",
        "78.14%",
        "64.70%"
      ],
      [
        "Expanded features",
        "Chronological final 15%",
        "88,581",
        "3.48%",
        "0.5781",
        "50.65%",
        "56.99%"
      ],
      [
        "Expanded features, larger fit",
        "Chronological final 15%",
        "88,581",
        "3.48%",
        "0.6362",
        "60.68%",
        "58.77%"
      ],
      [
        "Expanded features, initial tuned ensemble",
        "Chronological final 15%",
        "88,581",
        "3.48%",
        "0.6537",
        "61.14%",
        "59.55%"
      ],
      [
        "Expanded features, final tuned ensemble",
        "Chronological final 15%",
        "88,581",
        "3.48%",
        "0.6638",
        "65.27%",
        "59.97%"
      ]
    ],
    "description": "Compare precision and average precision with the test design and fraud share in view. The expanded-feature models use more source fields and prior fraud labels."
  },
  "individual": {
    "label": "Expanded-feature individual models",
    "title": "Independent model tuning on the final 88,581 chronological transactions",
    "headers": ["Research model", "AP", "Accuracy", "Precision", "Recall"],
    "rows": [
      ["Logistic Regression", "0.5721", "96.81%", "54.13%", "54.85%"],
      ["Random Forest", "0.6240", "97.14%", "58.90%", "59.33%"],
      ["XGBoost", "0.6634", "97.49%", "65.34%", "59.55%"],
      ["Isolation Forest", "0.0922", "90.19%", "13.93%", "35.13%"]
    ]
  },
  "operating": {
    "label": "Matched alert workload",
    "title": "Operating points on the shared final 88,581 transactions",
    "headers": [
      "Model and operating point",
      "Alerts",
      "Frauds caught",
      "False alerts",
      "Precision",
      "Recall"
    ],
    "rows": [
      [
        "v003 · frozen cutoff",
        "8,264",
        "2,054",
        "6,210",
        "24.85%",
        "66.62%"
      ],
      [
        "v004 · frozen cutoff",
        "6,592",
        "1,984",
        "4,608",
        "30.10%",
        "64.35%"
      ],
      [
        "v004 · same alert count as v003",
        "8,264",
        "2,114",
        "6,150",
        "25.58%",
        "68.57%"
      ],
      [
        "v004 · same fraud count as v003",
        "7,457",
        "2,054",
        "5,403",
        "27.54%",
        "66.62%"
      ],
      [
        "v003 · 5% alert budget",
        "4,429",
        "1,716",
        "2,713",
        "38.74%",
        "55.66%"
      ],
      [
        "v004 · 5% alert budget",
        "4,429",
        "1,776",
        "2,653",
        "40.10%",
        "57.61%"
      ]
    ],
    "description": "The matched points characterise the two rankings retrospectively. Each application bundle uses its selection-window threshold."
  },
  "workflow": {
    "label": "Policy routing",
    "title": "Primary holdout policy coverage and warm runtime",
    "headers": [
      "Metric",
      "Always-run",
      "Adaptive"
    ],
    "rows": [
      [
        "Applicable checks executed",
        "460,487",
        "260,938"
      ],
      [
        "Warnings recorded",
        "16,637",
        "9,952"
      ],
      [
        "Warnings missed",
        "0",
        "6,685"
      ],
      [
        "Warning recall",
        "100.00%",
        "59.82%"
      ],
      [
        "Cases escalated",
        "20,995",
        "14,324"
      ],
      [
        "Labelled frauds escalated",
        "2,845",
        "2,695"
      ],
      [
        "Fraud escalation recall",
        "70.00%",
        "66.31%"
      ],
      [
        "Warm p50 latency",
        "42.4 ms",
        "44.1 ms"
      ],
      [
        "Warm p95 latency",
        "48.7 ms",
        "52.5 ms"
      ],
      [
        "Warm throughput",
        "23.24 tx/s",
        "22.26 tx/s"
      ]
    ],
    "description": "Paired 95 loss intervals were 3.06–4.18 for fraud-escalation recall and 33.07–45.51 for warning recall, expressed in percentage points."
  },
  "agent": {
    "label": "Per-agent latency",
    "title": "Warm coordinator stage latency in milliseconds",
    "headers": [
      "Agent",
      "Always-run p50",
      "Always-run p95",
      "Adaptive p50",
      "Adaptive p95"
    ],
    "rows": [
      [
        "anomaly detection",
        "5.263",
        "7.136",
        "5.308",
        "7.098"
      ],
      [
        "coordinator",
        "0.067",
        "0.104",
        "0.070",
        "0.106"
      ],
      [
        "fraud detection",
        "17.062",
        "20.548",
        "17.745",
        "22.904"
      ],
      [
        "monitoring",
        "19.715",
        "23.114",
        "20.332",
        "23.601"
      ],
      [
        "risk assessment",
        "0.048",
        "0.071",
        "0.050",
        "0.073"
      ]
    ]
  },
  "calibration": {
    "label": "Ensemble probability calibration",
    "title": "Final ensemble reliability bins on the primary holdout",
    "headers": [
      "Mean predicted fraud",
      "Observed fraud",
      "Transactions"
    ],
    "rows": [
      [
        "1.28%",
        "1.46%",
        "110,821"
      ],
      [
        "13.92%",
        "12.75%",
        "3,192"
      ],
      [
        "24.45%",
        "22.67%",
        "1,085"
      ],
      [
        "34.81%",
        "25.08%",
        "618"
      ],
      [
        "44.82%",
        "40.35%",
        "456"
      ],
      [
        "54.64%",
        "55.76%",
        "330"
      ],
      [
        "65.17%",
        "62.54%",
        "323"
      ],
      [
        "74.90%",
        "70.95%",
        "296"
      ],
      [
        "85.41%",
        "83.06%",
        "360"
      ],
      [
        "95.64%",
        "88.84%",
        "627"
      ]
    ]
  },
  "cohort": {
    "label": "Identity availability",
    "title": "Final ensemble metrics by identity-row availability",
    "headers": [
      "Cohort",
      "Transactions",
      "Frauds",
      "Average precision",
      "Precision",
      "Recall",
      "F1"
    ],
    "rows": [
      [
        "Identity record available",
        "23,769",
        "2,219",
        "0.6904",
        "40.24%",
        "80.58%",
        "0.5368"
      ],
      [
        "Identity record unavailable",
        "94,339",
        "1,845",
        "0.2398",
        "18.92%",
        "42.17%",
        "0.2612"
      ]
    ]
  },
  "evidence": {
    "label": "Explainability, reporting and verification",
    "title": "Evidence checks and software verification",
    "headers": [
      "Check",
      "Result"
    ],
    "rows": [
      [
        "SHAP-only decision rubric",
        "1 of 5 criteria per case"
      ],
      [
        "SHAP plus decision trace",
        "20 of 20 cases met all five criteria"
      ],
      [
        "Maximum component SHAP additivity error",
        "3.815e-6"
      ],
      [
        "Cases with a threshold crossing during amount perturbation",
        "4 of 20"
      ],
      [
        "Reporting fallback",
        "20 of 20 cases used the template fallback"
      ],
      [
        "Mandatory-rule scenario misses",
        "0"
      ],
      [
        "Uncalibrated Logistic Regression, full and restricted AP",
        "0.2704 and 0.1295"
      ],
      [
        "Software verification",
        "26 tests passed, including PostgreSQL integration"
      ],
      [
        "Manual effort and human usefulness",
        "Unmeasured"
      ]
    ]
  }
};

export default function FinalizedProjectTables() {
  const [section, selectSection] = useCanvasState("final-table-section", "predictive");
  const current = sections[section] ?? sections.predictive;

  return (
    <Stack gap={18}>
      <Stack gap={5}>
        <H1>Finalized project tables</H1>
        <Text>Selected chronological ensemble v004 · IEEE-CIS payment fraud and simulated policy monitoring</Text>
      </Stack>
      <Stack gap={8}>
        <H2>Final data split</H2>
        <Table headers={["Partition", "Share", "Transactions", "Fraud", "Non-fraud", "Fraud rate", "Role"]} rows={split} />
        <Text>Transactions were ordered by elapsed time. The final test spans 12,192,900 to 15,811,131 relative seconds.</Text>
      </Stack>
      <Stack gap={8}>
        <H2>Final application configuration</H2>
        <Table headers={["Component", "Final choice"]} rows={application} />
      </Stack>
      <Stack gap={8}>
        <H2>Tested approaches and evaluation metrics</H2>
        <label>
          Table{" "}
          <Select value={section} onChange={selectSection}
            options={Object.entries(sections).map(([value, item]) => ({ value, label: item.label }))} />
        </label>
        <Text>{current.title}</Text>
        <Table headers={current.headers} rows={current.rows} />
        {current.description && <Text>{current.description}</Text>}
      </Stack>
      <Text>Sources include the frozen v004 evaluation, shared-holdout comparison, and supplementary stratified, balanced, and expanded-feature reports.</Text>
    </Stack>
  );
}
