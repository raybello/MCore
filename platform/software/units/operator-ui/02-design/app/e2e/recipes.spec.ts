// MCORE-261: run a test-vehicle or e2e recipe from the app, end to end, and read how it performed. For each case, on
// a fresh simulated cell (SW-ORC `serve --sim`): pick the recipe and its slots, timing classic (the only working
// option), dry run (every move checked on the twin), Reset, run at the maximum simulation speed, read the
// performance read-out (virtual cycle time, tightest clearance per step (least slack to its rule), tilt, slip, amber / red),
// then play the recorded run in the 3D view.
//
// The cycle times reflect the MCORE-261 slow-zone joint-speed cap (0.12 rad/s) and departure lead-in (SW-ORC design
// 8.5): the cell clock at the end of the run reads 1257.2 / 4567.7 / 7582.6 s; the run itself starts 0.6 s after the
// cell clock (IOB settle at cell start), so its own duration (`cycle_s`) is 0.6 s less. On a served cell the clock
// keeps running between runs, so the test reads the run's own duration.
//
// Its own Playwright project "recipes" (headless Chromium), after the web and Electron flows so it never loads the
// runner while they run; one fresh cell per case: a completed run leaves the WET lid open (MCORE-235).
// `RUNBOOK_VISUALS=1` also writes the runbook screenshots and playback frames (docs/software/tools/runbook_visuals.sh).
import type { ChildProcess } from "node:child_process";
import { mkdirSync, rmSync, writeFileSync } from "node:fs";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { chromium, type Page } from "@playwright/test";
import { bodyMatrix, expect, glArgs, login, takeControl, test } from "./fixtures";
import { startCellAt, stopCell } from "./orc-server";

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), "../../../../../../..");
const SHOTS = join(ROOT, "docs/software/img/runbook");
const FRAMES = join(ROOT, ".work/runbook-frames");
const VISUALS = !!process.env.RUNBOOK_VISUALS;
const PORT = 8794;

interface Case {
  name: string;
  recipe: string;
  slots: string;
  clockEnd: number; // the cell clock at the end of the run in `mcore-orc run` (SW-ORC design 8.5, #129)
}

const CASES: Case[] = [
  { name: "e2e-smoke slot 1", recipe: "e2e-smoke", slots: "1", clockEnd: 1257.2 },
  { name: "TV-1 slot 1", recipe: "tv1", slots: "1", clockEnd: 4567.7 },
  { name: "TV-1 slots 1-2", recipe: "tv1", slots: "1,2", clockEnd: 7582.6 },
];
const IOB_SETTLE_S = 0.6; // IobSim.start advance(0.6): the cell clock at the first step of a `mcore-orc run`

test.describe.configure({ mode: "serial" });

async function shot(page: Page, name: string): Promise<void> {
  if (!VISUALS) return;
  mkdirSync(SHOTS, { recursive: true });
  await page.waitForTimeout(800);
  await page.screenshot({ path: join(SHOTS, `${name}.png`) });
}

for (const c of CASES) {
  test(`run ${c.name} from the app: dry run, run, read-out, playback; cycle time as re-planned in #129`, async () => {
    test.setTimeout(3_600_000);
    const slug = `${c.recipe}-${c.slots.replace(",", "")}`;
    const cell: ChildProcess = await startCellAt(`recipes-${slug}`, PORT);
    const browser = await chromium.launch({ args: glArgs() });
    try {
      const page = await (await browser.newContext({ viewport: { width: 1600, height: 960 } })).newPage();
      await page.goto(`http://127.0.0.1:${PORT}/`);
      await login(page);
      await expect(page.getByTestId("viewport")).toHaveAttribute("data-ready", "1", { timeout: 180_000 });
      await takeControl(page);
      await expect(page.getByTestId("packml-mode")).toContainText("Production");

      // 1. recipe, slots, timing: classic is the default; the trained-policy slot is listed and cannot be chosen
      await page.getByTestId("tab-guided").click();
      await page.getByTestId("recipe-select").selectOption(c.recipe);
      await page.locator("#slots").fill(c.slots);
      await expect(page.getByTestId("timing-select")).toHaveValue("classic");
      await expect(page.getByTestId("timing-select").locator('option[value="rl-policy"]')).toBeDisabled();
      if (c.recipe === "tv1" && c.slots === "1") await shot(page, "rb-01-recipe-slots-timing");

      // 2. dry run: every step and every move checked on the twin, nothing moves
      await page.getByTestId("guided-dryrun").click();
      await expect(page.getByTestId("plan-status")).toHaveAttribute("data-status", "ok", { timeout: 1_800_000 });
      // the first step with an arm move (station-only steps have no clearance and read "-")
      const moving = await page.evaluate(() => {
        const st = (window.__mcore!.store as { getState(): { plan: { steps: Array<{ index: number; perf?: { min_clearance: unknown } }> } } }).getState();
        return st.plan.steps.find((x) => x.perf?.min_clearance)?.index ?? -1;
      });
      expect(moving).toBeGreaterThanOrEqual(0);
      await page.getByTestId(`tree-step-${moving}`).click();
      await expect(page.getByTestId("step-min-clearance")).toContainText("rule");
      if (c.recipe === "tv1" && c.slots === "1") await shot(page, "rb-02-dry-run-step-clearance");

      // 3. run at the maximum simulation speed (the result is the same at any speed: one clock, SW-ORC-R34)
      await page.getByTestId("cmd-Reset").click();
      await expect(page.getByTestId("packml-state")).toHaveText("Idle", { timeout: 60_000 });
      await page.getByTestId("sim-speed").selectOption(String(1e6));
      await page.getByTestId("guided-start").click();
      await expect(page.getByTestId("packml-state")).toHaveText("Complete", { timeout: 2_400_000 });

      // 4. the read-out: loaded when the run ends
      await expect(page.getByTestId("perf-summary")).toBeVisible({ timeout: 60_000 });
      await page.getByTestId("perf-open").click();
      const ro = page.getByTestId("perf-readout");
      await expect(ro).toBeVisible({ timeout: 60_000 });
      const cycle = Number(await ro.getAttribute("data-cycle"));
      const runId = (await ro.getAttribute("data-run")) ?? "";
      expect(cycle).toBeCloseTo(c.clockEnd - IOB_SETTLE_S, 1);
      await expect(page.getByTestId("perf-status")).toHaveAttribute("data-status", "ok");
      await expect(page.getByTestId("perf-min-clearance")).toContainText("rule");
      await expect(page.getByTestId("perf-tilt")).toContainText("/ 30 deg");
      await expect(page.getByTestId("perf-steps").locator("tbody tr")).not.toHaveCount(0);
      await expect(page.getByTestId("perf-steps").locator('tbody tr[data-status="red"]')).toHaveCount(0);
      await expect(page.getByTestId("perf-steps").locator('tbody tr[data-status="amber"]')).toHaveCount(0);
      // the same numbers from the API (what a script reads)
      const api = await page.evaluate(async (id) => {
        const st = (window.__mcore!.store as { getState(): { token: string } }).getState();
        const r = await fetch(`/api/v1/runs/${id}/performance`, { headers: { authorization: `Bearer ${st.token}` } });
        return (await r.json()) as { cycle_s: number; timing: string; summary: { slip: null; red_motions: number }; trajectory: { frames: number } };
      }, runId);
      if (VISUALS) {
        mkdirSync(join(ROOT, ".work"), { recursive: true });
        writeFileSync(join(ROOT, `.work/runbook-perf-${slug}.json`), JSON.stringify({ case: c.name, ...api }));
      }
      expect(api.cycle_s).toBe(cycle);
      expect(api.timing).toBe("classic");
      expect(api.summary.slip).toBeNull();
      expect(api.summary.red_motions).toBe(0);
      expect(api.trajectory.frames).toBeGreaterThan(100);
      if (c.recipe === "tv1" && c.slots === "1") await shot(page, "rb-03-performance-readout");

      // 5. playback of the recorded run in the 3D view: the arm moves, nothing is sent to the cell
      await page.getByTestId("perf-play").click();
      await expect(page.getByTestId("player-mode")).toHaveAttribute("data-playback", runId, { timeout: 120_000 });
      const before = await bodyMatrix(page, "link2");
      await expect.poll(async () => JSON.stringify(await bodyMatrix(page, "link2")) !== JSON.stringify(before), { timeout: 60_000 }).toBe(true);
      if (VISUALS && c.recipe === "tv1" && c.slots === "1") {
        await shot(page, "rb-04-playback");
        rmSync(FRAMES, { recursive: true, force: true });
        mkdirSync(FRAMES, { recursive: true });
        await page.getByTestId("toggle-3d-only").click();
        await page.getByTestId("replay-speed").selectOption("100");
        for (let i = 0; i < 90; i++) {
          await page.screenshot({ path: join(FRAMES, `f${String(i).padStart(3, "0")}.png`), clip: { x: 0, y: 40, width: 1600, height: 860 } });
          await page.waitForTimeout(250);
        }
        await page.getByTestId("toggle-3d-only").click();
      }
      await page.getByTestId("player-live").click();
      await expect(page.getByTestId("player-mode")).toHaveAttribute("data-playback", "");
    } finally {
      await browser.close();
      await stopCell(cell);
    }
  });
}
