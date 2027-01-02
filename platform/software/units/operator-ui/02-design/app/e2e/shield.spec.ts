// MCORE-269 Phase 7: Runtime safety shield & opt-in pure-NumPy rl-policy UI verification.
// Starts a dedicated simulated cell with opt-in rl-policy enabled (classic stays default), verifies
// the Timing selector exposes arm_transit/gen4/v1 [candidate], runs a shielded dry-run preview of
// e2e-smoke, and checks live shield telemetry (status, policy version/stage, clearance & slip margins).
// Set CAPTURE_P7_UI=1 to write Phase 7 UI screenshots into isaac-rl/img/.
import { mkdirSync } from "node:fs";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { chromium, expect, test } from "@playwright/test";
import { glArgs, login, takeControl } from "./fixtures";
import { startCellAt, stopCell } from "./orc-server";

const PORT = 8794;
const ISAAC_IMG = resolve(dirname(fileURLToPath(import.meta.url)), "../../../../orchestrator/04-build/src/isaac-rl/img");

test("runtime shield & opt-in rl-policy telemetry and dry-run preview (MCORE-269)", async ({}, testInfo) => {
  test.skip(testInfo.project.name !== "web", "runs once on web project against its own opt-in rl-policy cell");
  const externalUrl = process.env.MCORE_E2E_SHIELD_URL;
  const proc = externalUrl
    ? null
    : await startCellAt("shield-rl", PORT, {
        MCORE_ORC_ENABLE_RL_POLICY: "1",
        MCORE_ORC_ALLOW_CANDIDATE_POLICY: "1",
        MCORE_ORC_PLAN_PROCESS: "0",
        OPENBLAS_NUM_THREADS: "1",
      });
  const baseUrl = externalUrl ?? `http://127.0.0.1:${PORT}`;
  const browser = await chromium.launch({ args: glArgs() });
  try {
    const ctx = await browser.newContext({ viewport: { width: 1600, height: 960 } });
    const page = await ctx.newPage();
    await page.goto(`${baseUrl}/`);
    await login(page);
    await expect(page.getByTestId("viewport")).toHaveAttribute("data-ready", "1", { timeout: 90_000 });
    await takeControl(page);

    // Classic remains the default timing; rl-policy is opted in with model_id and candidate stage
    await expect(page.getByTestId("timing-select")).toHaveValue("classic");
    await expect(page.getByTestId("timing-select").locator('option[value="rl-policy"]')).toContainText("arm_transit/gen4/v1 [candidate]");
    await expect(page.getByTestId("shield-panel")).toBeVisible();
    await expect(page.getByTestId("shield-policy")).toContainText("classic");

    // Select rl-policy and run shielded dry-run preview of e2e-smoke
    await page.getByTestId("timing-select").selectOption("rl-policy");
    await page.getByTestId("recipe-select").selectOption("e2e-smoke");
    await page.getByTestId("guided-dryrun").click();
    await expect(page.getByTestId("plan-status")).toHaveAttribute("data-status", "ok", { timeout: 900_000 });

    // Dry-run preview shows PASS, rl-policy + arm_transit/gen4/v1 [candidate], clearance & slip margin
    await expect(page.getByTestId("dryrun-shield-preview")).toBeVisible();
    await expect(page.getByTestId("dryrun-shield-status")).toHaveAttribute("data-status", "pass");
    await expect(page.getByTestId("dryrun-shield-status")).toContainText("PASS");
    await expect(page.getByTestId("dryrun-shield-policy")).toContainText("arm_transit/gen4/v1 [candidate]");
    await expect(page.getByTestId("dryrun-shield-margins")).toContainText("Clearance +");
    await expect(page.getByTestId("dryrun-shield-margins")).toContainText("Slip margin");
    await expect(page.getByTestId("dryrun-shield-margins")).toContainText("0 fallback, 0 hold");

    // Live telemetry panel updated from the shielded dry-run verification
    await expect(page.getByTestId("shield-status")).toHaveAttribute("data-status", "pass");
    await expect(page.getByTestId("shield-clearance")).toContainText("mm");
    await expect(page.getByTestId("shield-slip")).toContainText("%");
    await expect(page.getByTestId("topbar-shield")).toHaveAttribute("data-status", "pass");

    // Select a wafer transfer step to inspect per-motion shield verdict in Step info
    await page.getByTestId("tree-step-1").click();
    await expect(page.getByTestId("step-info")).toContainText("shield PASS");

    if (process.env.CAPTURE_P7_UI === "1") {
      mkdirSync(ISAAC_IMG, { recursive: true });
      await page.waitForTimeout(1000);
      await page.screenshot({ path: join(ISAAC_IMG, "p7_sw_ui_shield_dryrun.png") });
      await page.getByTestId("shield-panel").scrollIntoViewIfNeeded();
      await page.waitForTimeout(500);
      await page.screenshot({ path: join(ISAAC_IMG, "p7_sw_ui_shield_telemetry.png") });
    }
  } finally {
    await browser.close();
    if (proc) await stopCell(proc);
  }
});
