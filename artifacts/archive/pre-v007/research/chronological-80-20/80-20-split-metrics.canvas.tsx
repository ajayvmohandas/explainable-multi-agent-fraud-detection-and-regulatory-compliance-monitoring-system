import { H1, H2, Row, Select, Stack, Table, Text, useCanvasState } from "cursor/canvas";

type ModelMetrics = [string, ...(number | null)[]];
const metricLabels = ["Accuracy","Precision","Recall","F1 score","Average precision","ROC AUC","Brier score","False-positive rate","False-negative rate","Alerts","True positives","False positives","True negatives","False negatives","Score threshold"];
const modelLabels: Record<string, string> = {"ensemble":"Ensemble","xgboost":"XGBoost","random_forest":"Random forest","logistic_regression":"Logistic regression","isolation_forest":"Isolation forest","prevalence_baseline":"Constant prevalence baseline"};
const full: ModelMetrics[] = [["ensemble",0.936608866461205,0.2999415546464056,0.6313976377952756,0.40668832712576275,0.507335113562072,0.9049927062272138,0.022546715252543148,0.05251481884185051,0.3686023622047244,8555,2566,5989,108055,1498,0.08256860706898583],["xgboost",0.8991600907643852,0.21364963503649634,0.7202263779527559,0.32954289574420176,0.5062254839383515,0.9038959734977273,0.022664849492137294,0.09446354038792046,0.2797736220472441,13700,2927,10773,103271,1137,0.0423652739357364],["random_forest",0.8783147627595083,0.1792781580584941,0.7089074803149606,0.28618257673586966,0.44745711521077514,0.8843718004734049,0.02472279675171599,0.11564834625232366,0.29109251968503935,16070,2881,13189,100855,1183,0.0634596572296409],["logistic_regression",0.8928946388051614,0.16987080898185175,0.5435531496062992,0.25884696508085303,0.24833218233414622,0.8154601122922719,0.034142990428789675,0.09465644838834134,0.4564468503937008,13004,2209,10795,103249,1855,0.06392045454545456],["isolation_forest",0.9343143563518136,0.10702127659574467,0.12376968503937008,0.11478776814240073,0.08209384050690877,0.7129360454829978,null,0.03680158535302164,0.87623031496063,4700,503,4197,109847,3561,0.97],["prevalence_baseline",0.9655908151861009,0,0,0,0.034409184813899145,0.5,0.03322519281434209,0,1,0,0,0,114044,4064,0.5]];
const current: ModelMetrics[] = [["ensemble",0.935573091294973,0.30097087378640774,0.6435290301654233,0.41012919896640826,0.515519486794116,0.9046617506088065,0.02253182146396509,0.053895997567194556,0.3564709698345767,6592,1984,4608,80890,1099,0.08256860706898583],["xgboost",0.8966143981214934,0.21151106467850697,0.7223483619850795,0.3272112841610344,0.5144654271025665,0.9046318405590701,0.022656458749622188,0.09710168658915998,0.27765163801492054,10529,2227,8302,77196,856,0.0423652739357364],["random_forest",0.8696108646323704,0.17179626327622297,0.7187804086928317,0.2773119759729696,0.45532258869284636,0.8837721207940803,0.02499215584972546,0.12495029123488269,0.28121959130716834,12899,2216,10683,74815,867,0.0634596572296409],["logistic_regression",0.8849753333107552,0.16277524677296887,0.5562763542004541,0.2518540274616345,0.2529389449767602,0.8178723579446582,0.036467092726831754,0.10317200402348593,0.4437236457995459,10536,1715,8821,76677,1368,0.06392045454545456],["isolation_forest",0.9297704925435477,0.10814185814185814,0.14044761595848199,0.12219556935233526,0.08398417186741436,0.7172561608423775,null,0.04176705887857026,0.859552384041518,4004,433,3571,81927,2650,0.97],["prevalence_baseline",0.9651956965940778,0,0,0,0.03480430340592226,0.5,0.03359296387035077,0,1,0,0,0,85498,3083,0.5]];
const previous: ModelMetrics[] = [["ensemble",0.9182781860669895,0.24854791868344628,0.6662341874797275,0.36203401780206224,0.49592069096604685,0.8997770381064125,0.023503846000947477,0.07263327797141454,0.3337658125202725,8264,2054,6210,79288,1029,0.07947943518865212],["xgboost",0.8969192038924826,0.21006711409395973,0.710671423937723,0.3242803226522608,0.47441649444198375,0.8982588242404975,0.02392813004553318,0.09636482724742099,0.289328576062277,10430,2191,8239,77259,892,0.054817274212837226],["random_forest",0.8760343640284034,0.17641756801048836,0.6983457671099579,0.28167724210113165,0.47245319381802303,0.8765000218103597,0.02413171016430654,0.1175583054574376,0.3016542328900422,12204,2153,10051,75447,930,0.06937580191830633],["logistic_regression",0.8698592248902135,0.1474492777824163,0.5728186831008758,0.23452855245683932,0.20421255777604785,0.8128184264146803,0.03685143736947854,0.11942969426185408,0.42718131689912425,11977,1766,10211,75287,1317,0.10628019323671499],["isolation_forest",0.9307752226775493,0.12988589463462005,0.17353227375932534,0.14856984171063595,0.08916230710421913,0.7103811192864151,null,0.0419191092189291,0.8264677262406747,4119,535,3584,81914,2548,0.97],["prevalence_baseline",0.9651956965940778,0,0,0,0.03480430340592226,0.5,0.03359296387035077,0,1,0,0,0,85498,3083,0.5]];
const matched: [string, number, number, number, number, number][] = [["Previous threshold",8264,2054,6210,0.24854791868344628,0.6662341874797275],["80/20 selected threshold",6592,1984,4608,0.30097087378640774,0.6435290301654233],["80/20 at previous alert count",8264,2114,6150,0.2558083252662149,0.6856957508919883],["80/20 at previous fraud count",7457,2054,5403,0.2754458897680032,0.6662341874797275],["Previous model at 5% alert budget",4429,1716,2713,0.38744637615714606,0.5566007135906584],["80/20 model at 5% alert budget",4429,1776,2653,0.4009934522465568,0.5760622770029192]];

const counts = new Intl.NumberFormat("en-US");
const percent = new Intl.NumberFormat("en-US", { style: "percent", minimumFractionDigits: 2, maximumFractionDigits: 2 });

function formatMetric(value: number | null, position: number) {
  if (value === null) return "—";
  if ([0, 1, 2, 7, 8].includes(position)) return percent.format(value);
  if (position >= 9 && position <= 13) return counts.format(value);
  return value.toFixed(4);
}

export default function Results() {
  const [model, setModel] = useCanvasState("model", "ensemble");
  const readMetric = (group: ModelMetrics[], index: number) => {
    const record = group.find(([key]) => key === model) ?? group[0];
    return formatMetric(record[index + 1] as number | null, index);
  };

  return (
    <Stack gap={18}>
      <Stack gap={6}>
        <H1>Chronological 80/20 evaluation</H1>
        <Text>IEEE-CIS labelled transactions. Model fitting used the first 70%, with 5% each for calibration and selection. The final 20% were held out.</Text>
        <Text>Previous model development used the first 85%. The final 88,581 transactions were unseen by both runs.</Text>
      </Stack>
      <Stack gap={8}>
        <H2>Model metrics</H2>
        <Row>
          <label>
            Model{" "}
            <Select value={model} onChange={setModel} options={Object.entries(modelLabels).map(([value, label]) => ({ value, label }))} />
          </label>
        </Row>
        <Table headers={["Metric", "Previous · shared 15%", "80/20 · shared 15%", "80/20 · full 20%"]}
          columnAlign={["left", "right", "right", "right"]}
          rows={metricLabels.map((label, index) => [label, readMetric(previous, index), readMetric(current, index), readMetric(full, index)])} />
        <Text>The shared set contains 3,083 frauds among 88,581 transactions. The full 20% contains 4,064 frauds among 118,108 transactions.</Text>
      </Stack>
      <Stack gap={8}>
        <H2>Ensemble alerts and fraud recovery on the shared 15%</H2>
        <Table headers={["Operating point", "Alerts", "Frauds caught", "False alerts", "Precision", "Recall"]}
          columnAlign={["left", "right", "right", "right", "right", "right"]}
          rows={matched.map(([label, alerts, caught, falseAlerts, precision, recall]) => [
            label, counts.format(alerts), counts.format(caught), counts.format(falseAlerts),
            percent.format(precision), percent.format(recall),
          ])} />
        <Text>Matched operating points use the held-out scores to compare rankings at a common workload or fraud count.</Text>
      </Stack>
      <Stack gap={8}>
        <H2>Workflow outcomes on the full 20% holdout</H2>
        <Table headers={["Metric", "Always run", "Risk adaptive"]}
          columnAlign={["left", "right", "right"]}
          rows={[
            ["Applicable rule checks executed", "460,487", "260,938"],
            ["Experimental warnings found", "16,637", "9,952"],
            ["Fraud escalation recall", "70.00%", "66.31%"],
            ["95th-percentile latency in timed benchmark", "48.7 ms", "52.5 ms"],
          ]} />
        <Text>All 20 sampled cases met the five evidence criteria when SHAP and the decision trace were used together. All reporting samples used the template fallback because generation was disabled.</Text>
      </Stack>
    </Stack>
  );
}
