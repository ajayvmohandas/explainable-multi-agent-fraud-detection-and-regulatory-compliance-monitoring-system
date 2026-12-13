import { H1, H2, Select, Stack, Table, Text, useCanvasState } from "cursor/canvas";

const partitions: [string, number, number, number][] = [["Development (80%)",472432,16530,455902],["Model fitting (70%)",413378,14464,398914],["Calibration (5%)",29527,1033,28494],["Ensemble and threshold selection (5%)",29527,1033,28494],["Holdout testing (20%)",118108,4133,113975]];
const models: Record<string, string> = {"ensemble":"Ensemble","xgboost":"XGBoost","random_forest":"Random forest","logistic_regression":"Logistic regression","isolation_forest":"Isolation forest","prevalence_baseline":"Constant prevalence baseline"};
const metricNames: string[] = ["Accuracy","Precision","Recall","F1 score","Average precision","ROC AUC","Brier score","False-positive rate","False-negative rate","Alerts","True positives","False positives","True negatives","False negatives","Score threshold"];
const results: Record<string, (number | null)[]> = {"ensemble":[0.9813137128729638,0.7814143775569842,0.6469876602951851,0.7078755790866975,0.7492783548759852,0.9528514000936295,0.014953164003606542,0.0065628427286685675,0.3530123397048149,3422,2674,748,113227,1459,0.2958463070556043],"isolation_forest":[0.9443390794865716,0.1499856610266705,0.12654246310186304,0.13727034120734907,0.09626974251645327,0.7054163411808518,null,0.026005703005044966,0.873457536898137,3487,523,2964,111011,3610,0.97],"logistic_regression":[0.9371761438683239,0.2660498220640569,0.4522138882167917,0.33500627352572143,0.31403629205235994,0.8271397284000768,0.027668490768690948,0.045237990787453386,0.5477861117832084,7025,1869,5156,108819,2264,0.07501933488012376],"prevalence_baseline":[0.9650066041250381,0,0,0,0.0349933958749619,0.5,0.033768858120100095,0,1,0,0,0,113975,4133,0.5],"random_forest":[0.9304196159447286,0.3115601070209429,0.8170820227437696,0.45110873630777454,0.7034715086459072,0.9417484499144401,0.016235557897194712,0.0654704979162097,0.18291797725623035,10839,3377,7462,106513,756,0.046439628482972145],"xgboost":[0.9221475259931589,0.2897840531561462,0.8441809823372852,0.4314598404748655,0.7450790450466586,0.9527581208434385,0.01502482068540417,0.07502522483000658,0.15581901766271475,12040,3489,8551,105424,644,0.04107032077248125]};

const count = new Intl.NumberFormat("en-US");
const percent = new Intl.NumberFormat("en-US", { style: "percent", minimumFractionDigits: 2, maximumFractionDigits: 2 });
const proportion = new Intl.NumberFormat("en-US", { style: "percent", minimumFractionDigits: 4, maximumFractionDigits: 4 });

function format(value: number | null, index: number) {
  if (value === null) return "Not applicable";
  if ([0, 1, 2, 7, 8].includes(index)) return percent.format(value);
  if (index >= 9 && index <= 13) return count.format(value);
  return value.toFixed(4);
}

export default function StratifiedEvaluation() {
  const [model, chooseModel] = useCanvasState("model", "ensemble");
  const metrics = results[model] ?? results.ensemble;

  return (
    <Stack gap={16}>
      <Stack gap={6}>
        <H1>Stratified 80/20 evaluation</H1>
        <Text>IEEE-CIS labelled transactions. Random assignment within each fraud class kept the original class proportions to whole-transaction precision.</Text>
      </Stack>
      <H2>Fraud prevalence by partition</H2>
      <Table
        headers={["Partition", "Transactions", "Fraud", "Non-fraud", "Fraud rate"]}
        columnAlign={["left", "right", "right", "right", "right"]}
        rows={partitions.map(([name, total, fraud, legitimate]) => [
          name, count.format(total), count.format(fraud), count.format(legitimate), proportion.format(fraud / total),
        ])}
      />
      <H2>Model metrics on the 118,108-row stratified test set</H2>
      <label>
        Model{" "}
        <Select value={model} onChange={chooseModel} options={Object.entries(models).map(([value, label]) => ({ value, label }))} />
      </label>
      <Table
        headers={["Metric", "Value"]}
        columnAlign={["left", "right"]}
        rows={metricNames.map((name, index) => [name, format(metrics[index], index)])}
      />
      <Text>The stratified test samples transactions throughout the dataset period. The chronological test uses later transactions.</Text>
    </Stack>
  );
}
