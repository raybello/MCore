// Screenshots and the simulated-run animation for the design record (02-design/img/), taken from the app itself
// against the SW-ORC simulator: `VISUALS=1 pnpm e2e --project=electron e2e/visuals.spec.ts`. Skipped in normal runs.
// Frames for the GIF go to 02-design/img/frames/ (not committed); 02-design/calcs/make_gif.py assembles them.
import { mkdirSync, rmSync, writeFileSync } from "node:fs";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { bodyMatrix, expect, login, packml, takeControl, test, viewStats } from "./fixtures";

const IMG = resolve(dirname(fileURLToPath(import.meta.url)), "../../img");
const FRAMES = join(IMG, "frames");

test.describe.configure({ mode: "serial" });
test.skip(!process.env.VISUALS, "visuals only on request (VISUALS=1)");

const shot = (name: string) => join(IMG, name);

test("visuals: main layout, guided run animation, collision, node editor, signals", async ({ app }) => {
  test.setTimeout(900_000);
  mkdirSync(IMG, { recursive: true });
  rmSync(FRAMES, { recursive: true, force: true });
  mkdirSync(FRAMES, { recursive: true });
  await login(app);
  await expect(app.getByTestId("viewport")).toHaveAttribute("data-ready", "1", { timeout: 120_000 });
  await takeControl(app);
  await app.getByTestId("recipe-select").selectOption("e2e-smoke");
  await app.getByTestId("guided-dryrun").click();
  await expect(app.getByTestId("plan-status")).toHaveAttribute("data-status", "ok", { timeout: 900_000 });
  await app.getByTestId("tree-step-3").click();
  await app.waitForTimeout(1500);
  await app.screenshot({ path: shot("ui_main_light.png") });
  await app.getByTestId("theme-toggle").click();
  await app.waitForTimeout(1000);
  await app.screenshot({ path: shot("ui_main_dark.png") });
  await app.getByTestId("theme-toggle").click();
  await app.getByTestId("tree-step-3").click();

  // the idle arm, close up (no highlight), vendor B601-DM model on the SW-ORC kinematics
  await app.getByTestId("toggle-3d-only").click();
  await app.evaluate(() => {
    const v = window.__mcore!.view as { controls: { target: { set(x: number, y: number, z: number): void }; update(): void }; camera: { position: { set(x: number, y: number, z: number): void } } };
    v.controls.target.set(470, 390, 470);
    v.camera.position.set(1080, -180, 820);
    v.controls.update();
  });
  await app.waitForTimeout(1200);
  await app.screenshot({ path: shot("ui_idle_arm.png") });
  await app.getByTestId("toggle-3d-only").click();
  await app.evaluate(() => (window.__mcore!.view as { setView(v: string): void }).setView("iso"));

  // 3D only (side panels collapsed)
  await app.getByTestId("toggle-3d-only").click();
  await app.waitForTimeout(1200);
  await app.screenshot({ path: shot("ui_3d_only.png") });
  await app.getByTestId("toggle-3d-only").click();
  await app.waitForTimeout(600);

  // guided run at 10x; record the 3D view
  await app.getByTestId("cmd-Reset").click();
  await expect(app.getByTestId("packml-state")).toHaveText("Idle", { timeout: 30_000 });
  await app.getByTestId("sim-speed").selectOption("10");
  await app.getByTestId("guided-start").click();
  await expect.poll(() => packml(app), { timeout: 30_000 }).toBe("Execute");
  const vp = (await app.getByTestId("viewport").boundingBox())!;
  let n = 0;
  const t0 = Date.now();
  let guidedShot = false;
  while (Date.now() - t0 < 75_000 && (await packml(app)) !== "Complete") {
    await app.screenshot({ path: join(FRAMES, `f${String(n).padStart(4, "0")}.png`), clip: vp });
    n += 1;
    if (!guidedShot && Date.now() - t0 > 9_000) {
      await app.screenshot({ path: shot("ui_guided_mode.png") });
      guidedShot = true;
    }
    await app.waitForTimeout(150);
  }
  const s = await viewStats(app);
  writeFileSync(join(IMG, "frames", "meta.json"), JSON.stringify({ frames: n, seconds: (Date.now() - t0) / 1000, stats: s, link2: await bodyMatrix(app, "link2") }, null, 1));
  await expect(app.getByTestId("packml-state")).toHaveText("Complete", { timeout: 900_000 });
  await app.getByTestId("cmd-Reset").click();
  await expect(app.getByTestId("packml-state")).toHaveText("Idle", { timeout: 30_000 });

  // advanced mode with a planted collision
  await app.getByTestId("tab-advanced").click();
  await app.getByTestId("mode-Manual").click();
  await expect(app.getByTestId("packml-mode")).toContainText("Manual");
  const q = [0, 40, 60, 0, 0, 0];
  for (let i = 0; i < 6; i++) await app.getByTestId(`jog-${i + 1}`).fill(String(q[i]));
  await app.getByTestId("jog-dryrun").click();
  await expect(app.getByTestId("legend-red")).toBeVisible();
  await app.waitForTimeout(1500);
  await app.screenshot({ path: shot("ui_advanced_collision.png") });
  await app.getByTestId("theme-toggle").click();
  await app.waitForTimeout(800);
  await app.screenshot({ path: shot("ui_advanced_collision_dark.png") });
  await app.getByTestId("theme-toggle").click();

  // signals monitor with a watch list
  await app.getByRole("button", { name: "Watch J1.ActualPosition_deg" }).click();
  await app.getByRole("button", { name: "Watch J2.ActualPosition_deg" }).click();
  await app.getByRole("button", { name: "Watch door_L" }).click();
  await app.getByRole("button", { name: "Watch WET-BNC.lid_state" }).click().catch(() => undefined);
  await app.getByTestId("tab-watch").click();
  await app.waitForTimeout(600);
  await app.screenshot({ path: shot("ui_signals_panel.png") });

  // node editor
  await app.getByTestId("tab-editor").click();
  await app.getByTestId("palette-move_joints").click();
  await app.getByTestId("node-args").fill('{"q_deg": [0, 40, 60, 0, 0, 0], "speed": "corridor"}');
  await app.getByTestId("node-apply").click();
  await app.getByTestId("editor-dryrun").click();
  await expect(app.locator('[data-testid="fnode-move_joints"]')).toHaveAttribute("data-status", "red", { timeout: 900_000 });
  await app.waitForTimeout(800);
  await app.screenshot({ path: shot("ui_node_editor.png") });
});

test("visuals: a jog through the arm riser is red on the riser and the fork; the named simulation exclusions", async ({ app }) => {
  mkdirSync(IMG, { recursive: true });
  await login(app);
  await expect(app.getByTestId("viewport")).toHaveAttribute("data-ready", "1", { timeout: 120_000 });
  await takeControl(app);
  await app.getByTestId("tab-advanced").click();
  await app.getByTestId("mode-Manual").click();
  await expect(app.getByTestId("packml-mode")).toContainText("Manual");
  // the arm riser is a hard body (SW-ORC-R38): a jog through it is red on the riser part and the held fork
  const riser = [0, -110, -20, 40, 0, 0];
  for (let i = 0; i < 6; i++) await app.getByTestId(`jog-${i + 1}`).fill(String(riser[i]));
  await app.getByTestId("jog-dryrun").click();
  await expect.poll(async () => (await viewStats(app)).red.some((n) => n.startsWith("ARM-INT/")), { timeout: 600_000 }).toBe(true);
  await app.waitForTimeout(1500);
  await app.screenshot({ path: shot("ui_riser_collision.png") });
  // the named simulation exclusions, as the status bar lists them (PM review fix 2)
  await app.getByTestId("status-exclusions").click();
  await expect(app.getByTestId("exclusions-dialog")).toBeVisible();
  await app.screenshot({ path: shot("ui_twin_exclusions.png") });
  await app.getByTestId("exclusions-close").click();
});
