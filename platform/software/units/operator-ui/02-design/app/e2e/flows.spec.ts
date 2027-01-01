// Main flows of SW-UI-R14 on the web build and on the Electron build, each against its own SW-ORC simulator:
// login, take control, guided e2e-smoke run with the twin moving, guided step-through, a dry run with a planted
// collision (step and parts red), node-graph build and export, rejected uploads, take-over.
import { existsSync, readFileSync } from "node:fs";
import { join } from "node:path";
import { apiSession, bodyMatrix, expect, login, packml, resetCell, takeControl, test, viewStats } from "./fixtures";

test.describe.configure({ mode: "serial" });

// every attempt starts from a clean cell state (a CI retry used to start in Manual with the lock elsewhere)
test.beforeAll(async ({ cellUrl }) => {
  await resetCell(cellUrl);
});

async function waitState(page: import("@playwright/test").Page, state: string, timeout = 60_000): Promise<void> {
  await expect(page.getByTestId("packml-state")).toHaveText(state, { timeout });
}

test("login, live stream, 3D twin loaded, take control", async ({ app }) => {
  await login(app);
  await expect(app.getByTestId("viewport")).toHaveAttribute("data-ready", "1", { timeout: 90_000 });
  const s = await viewStats(app);
  expect(s.parts).toBeGreaterThan(500); // every unit's parts as the twin loads them
  expect(s.bodies).toBeGreaterThanOrEqual(10); // 6 links + tool bodies + tines + wafer
  // the idle cell: nothing highlighted (owner direction 2026-12-15: the arm at rest never collides with itself)
  expect(s.red).toEqual([]);
  expect(s.amber).toEqual([]);
  await takeControl(app);
  await expect(app.getByTestId("packml-mode")).toContainText("Production");
  // MCORE-269: runtime shield & policy telemetry panel visible on login (default classic)
  await expect(app.getByTestId("shield-panel")).toBeVisible();
  await expect(app.getByTestId("topbar-shield")).toBeVisible();
  await expect(app.getByTestId("shield-policy")).toContainText("classic");
  // no named simulation exclusion is left (F10: ARM-INT park cradle, MCORE-240; F9, F11: layout E and F3: the ARM-WEE
  // fork in the twin, MCORE-38): the simulated cell runs the real-cell twin, so the status bar shows no exclusion item
  await expect(app.getByTestId("status-exclusions")).toHaveCount(0);
  // collapsible side panels: the 3D view takes the freed width
  const w0 = (await app.getByTestId("viewport").boundingBox())!.width;
  await app.getByTestId("toggle-3d-only").click();
  await expect(app.getByTestId("activities-tree").or(app.getByText("Open a recipe"))).toBeHidden();
  await expect.poll(async () => (await app.getByTestId("viewport").boundingBox())!.width).toBeGreaterThan(w0 + 400);
  await app.getByTestId("toggle-3d-only").click();
  await app.getByTestId("toggle-right").click();
  await expect(app.getByTestId("joint-panel")).toBeHidden();
  await app.getByTestId("toggle-right").click();
  await expect(app.getByTestId("joint-panel")).toBeVisible();
});

test("guided: dry run e2e-smoke, step-through with operator confirmation, then run to Complete; the twin moves", async ({ app }) => {
  // One run per simulated cell: a second e2e-smoke needs the WET lid closed first (SW-ORC intake MCORE-235).
  await app.getByTestId("tab-guided").click();
  await app.getByTestId("recipe-select").selectOption("e2e-smoke");
  await app.getByTestId("guided-dryrun").click();
  await expect(app.getByTestId("plan-status")).toHaveAttribute("data-status", "ok", { timeout: 900_000 });
  // MCORE-269: dry-run preview shows shield status, active timing/policy, clearance and slip margins
  await expect(app.getByTestId("dryrun-shield-preview")).toBeVisible();
  await expect(app.getByTestId("dryrun-shield-status")).toHaveAttribute("data-status", "pass");
  await expect(app.getByTestId("dryrun-shield-policy")).toContainText("classic");
  await expect(app.getByTestId("dryrun-shield-margins")).toContainText("Clearance");
  await expect(app.getByTestId("dryrun-shield-margins")).toContainText("Slip margin");
  await expect(app.getByTestId("tree-step-14")).toBeVisible();
  // the whole recipe, the held wafer included, clears the arm riser, pedestal, enclosure and deck: nothing highlighted
  const clean = await viewStats(app);
  expect(clean.red.filter((k) => /^(ARM-INT|FRM-BAS|FRM-ENC|ELC-)/.test(k))).toEqual([]);
  expect(clean.amber).toEqual([]);
  await app.getByTestId("cmd-Reset").click();
  await waitState(app, "Idle");
  await app.getByTestId("sim-speed").selectOption("50");
  const before = await bodyMatrix(app, "link2");
  await app.getByTestId("step-through").check();
  await app.getByTestId("guided-start").click();
  // step-through: Hold before each step, the operator confirms (SW-UI-R06)
  await waitState(app, "Held", 60_000);
  await expect(app.getByTestId("packml-ladder").locator('[data-state="Held"]')).toBeVisible();
  await expect(app.getByTestId("tree-step-0").locator('[aria-label="done"]')).toBeVisible();
  await app.getByTestId("confirm-step").click();
  await waitState(app, "Held", 60_000);
  await expect(app.getByTestId("tree-step-1").locator('[aria-label="done"]')).toBeVisible();
  await expect.poll(async () => JSON.stringify(await bodyMatrix(app, "link2")) !== JSON.stringify(before), { timeout: 30_000 }).toBe(true);
  // then let it run: the twin keeps moving and the run completes
  await app.getByTestId("step-through").uncheck();
  await app.getByTestId("cmd-Unhold").click();
  await expect.poll(() => packml(app), { timeout: 30_000 }).toMatch(/Unholding|Execute/);
  await waitState(app, "Complete", 900_000); // execution re-checks each motion against the fixed structure (SW-ORC-R38)
  await expect(app.getByTestId("tree-step-14").locator('[aria-label="done"]')).toBeVisible();
  await app.getByTestId("cmd-Reset").click();
  await waitState(app, "Idle");
});

test("advanced: dry run of a planted collision shows the step and the parts red", async ({ app }) => {
  await app.getByTestId("tab-advanced").click();
  await app.getByTestId("mode-Manual").click();
  await expect(app.getByTestId("packml-mode")).toContainText("Manual");
  // Maintenance (development mode) is hardware-keyed: disabled with the reason while SW-ORC reads no key switch,
  // and SW-ORC itself refuses the request; the app keeps showing the mode SW-ORC reports (PM review fix 3)
  await expect(app.getByTestId("mode-Maintenance")).toBeDisabled();
  await expect(app.getByTestId("mode-Maintenance-wrap")).toHaveAttribute("title", /key switch in MAINT/);
  const refused = await app.evaluate(async () => {
    const st = (window.__mcore!.store as { getState(): { token: string } }).getState();
    const r = await fetch("/api/v1/mode", { method: "POST", headers: { "content-type": "application/json", authorization: `Bearer ${st.token}` }, body: JSON.stringify({ mode: "Maintenance" }) });
    return { status: r.status, body: await r.text() };
  });
  expect(refused.status).toBe(409);
  expect(refused.body).toContain("key switch");
  await expect(app.getByTestId("packml-mode")).toContainText("Manual");
  // the arm at rest: a dry run of a move to the current (park) pose is clean, self-collision included (SW-ORC-R37)
  // targets initialised from the live joints (the arm rests where the guided run left it)
  const j2 = Number((await app.getByTestId("joint-2").textContent())?.replace(" deg", ""));
  await expect.poll(async () => Math.abs(Number(await app.getByTestId("jog-2").inputValue()) - j2)).toBeLessThan(0.05);
  await app.getByTestId("jog-dryrun").click();
  await expect(app.getByTestId("tree-step-0")).toHaveAttribute("data-status", "ok", { timeout: 60_000 });
  await expect(app.getByTestId("legend-red")).toBeHidden();
  await expect(app.getByTestId("legend-amber")).toBeHidden();
  const q = [0, 40, 60, 0, 0, 0]; // drives the fork into the rack and the probe tool envelope
  for (let i = 0; i < 6; i++) await app.getByTestId(`jog-${i + 1}`).fill(String(q[i]));
  await app.getByTestId("jog-dryrun").click();
  await expect(app.getByTestId("tree-step-0")).toHaveAttribute("data-status", "red");
  await expect(app.getByTestId("legend-red")).toBeVisible();
  await expect(app.getByTestId("step-status")).toHaveText("red");
  await expect(app.getByTestId("pair-table")).toBeVisible();
  const s = await viewStats(app);
  expect(s.red.some((k) => k.includes("/"))).toBe(true); // a cell part ("UNIT/part") is red
  expect(s.red).toContain("fork-tines"); // and the moving body that hits it
  await expect(app.getByTestId("sequence-start")).toBeDisabled(); // a refused sequence cannot start
  // a planted move through the arm riser: the riser part and the held tool on the flange are both red (owner report)
  const qr = [0, -110, -20, 40, 0, 0];
  for (let i = 0; i < 6; i++) await app.getByTestId(`jog-${i + 1}`).fill(String(qr[i]));
  await app.getByTestId("jog-dryrun").click();
  await expect.poll(async () => (await viewStats(app)).red.some((k) => k.startsWith("ARM-INT/"))).toBe(true);
  const riser = await viewStats(app);
  expect(riser.red).toContain("tool-fork");
  expect(riser.red.filter((k) => k.startsWith("ARM-INT/")).length).toBeGreaterThan(0);
});

test("sequence editor: build a node graph, dry run it, export JSON and MSL", async ({ app, downloads, cell }) => {
  await app.getByTestId("tab-editor").click();
  await app.getByTestId("palette-move_joints").click();
  await app.getByTestId("node-args").fill('{"q_deg": [0, 40, 60, 0, 0, 0], "speed": "corridor"}');
  await app.getByTestId("node-apply").click();
  await app.getByTestId("editor-dryrun").click();
  await expect(app.locator('[data-testid="fnode-move_joints"]')).toHaveAttribute("data-status", "red", { timeout: 900_000 });
  await app.getByTestId("export-json").click();
  await app.getByTestId("export-msl").click();
  const last = await app.evaluate(() => window.__mcore?.lastExport as { file: string; text: string });
  expect(last.file).toBe("my-sequence.msl");
  expect(last.text).toContain("move_joints q_deg=[0, 40, 60, 0, 0, 0] speed=corridor");
  if (cell === "electron") {
    expect(existsSync(join(downloads, "my-sequence.json"))).toBe(true);
    const doc = JSON.parse(readFileSync(join(downloads, "my-sequence.json"), "utf8")) as { steps: Array<{ action: string }> };
    expect(doc.steps.at(-1)?.action).toBe("move_joints");
  }
});

test("rejected uploads: schema error at the field path, file type, SW-ORC script error", async ({ app }) => {
  const bad = JSON.stringify({ steps: [{ action: "transfer", args: { from: "NOWHERE", to: "WIO-PAL" } }] });
  await app.getByTestId("import-file").setInputFiles({ name: "bad.json", mimeType: "application/json", buffer: Buffer.from(bad) });
  await expect(app.getByTestId("field-errors")).toContainText("$.steps[0].args.from");
  await app.getByTestId("import-file").setInputFiles({ name: "tool.exe", mimeType: "application/octet-stream", buffer: Buffer.from("MZ") });
  await expect(app.getByTestId("field-errors")).toContainText("type '.exe' not allowed");
  await app.getByTestId("import-file").setInputFiles({ name: "bad.msl", mimeType: "text/plain", buffer: Buffer.from("prealign\nimport os\n") });
  await expect(app.getByTestId("field-errors")).toContainText("line 2");
});

test("take-over: the holder refuses once, then hands over; the app becomes read-only", async ({ app, cellUrl }) => {
  await app.getByTestId("tab-guided").click();
  const other = await apiSession(cellUrl, "op2");
  // The request stays pending until the holder answers or the requester asks again after 10 s (SW-ORC-R31), so the
  // dialog may take longer than 10 s to show without the lock moving: on CI the software-GL renderer starves the
  // page's 1 Hz poll by seconds (main @ 6ac393d: polls 3-7 s apart while the server answered in 5-25 ms).
  await other.post("/control/acquire", { force: false });
  await expect(app.getByTestId("takeover-dialog")).toBeVisible({ timeout: 30_000 });
  await app.getByTestId("takeover-refuse").click();
  await expect(app.getByTestId("takeover-dialog")).toBeHidden();
  await expect(app.getByTestId("lock-holder")).toContainText("Control: op");
  await other.post("/control/acquire", { force: false });
  await expect(app.getByTestId("takeover-dialog")).toBeVisible({ timeout: 30_000 });
  await app.getByTestId("takeover-allow").click();
  await expect(app.getByTestId("lock-holder")).toContainText("Control: op2", { timeout: 10_000 });
  await expect(app.getByTestId("cmd-Reset")).toBeDisabled();
  await expect(app.getByTestId("take-control")).toHaveText("Request control");
});
