const path = require("node:path");
const fs = require("node:fs");
const { chromium } = require(path.join(process.env.USERPROFILE, ".cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright"));

(async () => {
  const workspace = process.cwd();
  const directory = path.join(workspace, "artifacts", "chapter4-build");
  const config = JSON.parse(fs.readFileSync(path.join(directory, "case.json"), "utf8"));
  const browser = await chromium.launch({
    executablePath: "C:/Program Files/Google/Chrome/Application/chrome.exe",
    headless: true
  });
  try {
    const context = await browser.newContext({ viewport: { width: 1520, height: 1050 }, deviceScaleFactor: 1.5 });
    const login = await context.request.post(config.origin + "/api/v1/auth/session", {
      data: { username: "reviewer", password: process.env.CHAPTER4_DEMO_PASSWORD }
    });
    if (!login.ok()) throw Error("The isolated application login failed");
    const page = await context.newPage();
    await page.goto(config.origin + "/models");
    const metrics = page.locator("section").filter({ has: page.getByRole("heading", { name: "Predictive performance", exact: true }) });
    await metrics.getByText("stratified 80/20 holdout", { exact: false }).waitFor();
    await metrics.screenshot({ path: path.join(directory, "ui-models.png") });
    await page.goto(config.origin + "/fraud-prediction?case=" + config.case_id + "&run=" + config.run_id);
    await page.getByText("Why this decision", { exact: true }).first().waitFor();
    const panel = page.locator(".decision-explanation").first();
    await page.screenshot({ path: path.join(directory, "ui-prediction.png"), animations: "disabled" });
    await page.goto(config.origin + "/cases/" + config.case_id + "?run=" + config.run_id);
    const rules = page.locator("section").filter({ has: page.getByRole("heading", { name: "Experimental policy findings", exact: true }) });
    await rules.getByText("High amount", { exact: true }).waitFor();
    await rules.screenshot({ path: path.join(directory, "ui-policy.png") });
    const explanation = page.locator("section").filter({ has: page.getByRole("heading", { name: "Local explanation", exact: false }) }).first();
    if (await explanation.count()) {
      await explanation.screenshot({ path: path.join(directory, "ui-shap.png") });
    }
  } finally {
    await browser.close();
  }
})().catch(error => { console.error(error.message); process.exitCode = 1; });
