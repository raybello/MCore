// MCORE-261: the recipe and sequence builder (SW-UI-R11) as an operator uses it, on its own fresh simulated cell.
//
// 1. A sequence from scratch: add, label, edit with schema checks (invalid input refused at the field path), delete
//    with the chain re-linked, undo / redo, move up / down, disconnect and connect by dragging handles, refused
//    connections (branch, merge, cycle) with a clear error, dry run, then the run in Manual mode.
// 2. e2e-smoke rebuilt node by node from scratch (driven from the shipped e2e-smoke.yaml), saved to the cell as
//    0.1.1, dry run there: the same plan as the built-in (step by step), then run in Production at the maximum
//    simulation speed with the 3D playback: the same cycle time as the built-in (MCORE-261 slow-zone fix, 1257.2 s at the end).
// 3. TV-1 opened from the cell: unchanged (YAML and JSON export canonical-equal to the stored recipe), saved as a new
//    version (SW-ORC parses it back equal), upload validation (YAML syntax, schema path, recipe vs sequence, comments
//    notice, version clash), and a viewer who cannot save.
//
// BUILDER_VISUALS=1 also writes the user-guide screenshots and the GIF frames (docs/software/tools/builder_visuals.sh).
import type { ChildProcess } from "node:child_process";
import { mkdirSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { chromium, type Browser, type Locator, type Page } from "@playwright/test";
import { parse } from "yaml";
import { canonical } from "../src/lib/canonical";
import { bodyMatrix, expect, glArgs, login, takeControl, test } from "./fixtures";
import { ORC_DIR, startCellAt, stopCell } from "./orc-server";

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), "../../../../../../..");
const SHOTS = join(ROOT, "docs/software/img/builder");
const FRAMES = join(ROOT, ".work/builder-frames");
const VISUALS = !!process.env.BUILDER_VISUALS;
const PORT = 8795;
const IOB_SETTLE_S = 0.6;
const recipeYaml = (n: string) => readFileSync(join(ORC_DIR, "mcore_orc/recipes", `${n}.yaml`), "utf8");

type Step = { id?: string; action: string; args?: Record<string, unknown>; label?: string; segment?: string };
type Recipe = { name: string; version: string; title?: string; sources?: string[]; status?: string; pipeline?: { interleave?: boolean }; start?: Step[]; flow: Step[] };

test.describe.configure({ mode: "serial" });

let cell: ChildProcess;
let browser: Browser;
let page: Page;
let frame = 0;

async function shot(name: string): Promise<void> {
  if (!VISUALS) return;
  mkdirSync(SHOTS, { recursive: true });
  await page.waitForTimeout(500);
  await page.screenshot({ path: join(SHOTS, `${name}.png`) });
}

/** One frame of the builder GIF (only with BUILDER_VISUALS). */
async function gifFrame(): Promise<void> {
  if (!VISUALS) return;
  mkdirSync(FRAMES, { recursive: true });
  await page.waitForTimeout(150);
  await page.screenshot({ path: join(FRAMES, `f${String(frame++).padStart(3, "0")}.png`) });
}

function rfNode(label: string): Locator {
  return page.locator(".react-flow__node", { has: page.getByTestId(`fnode-${label}`) });
}

async function select(label: string): Promise<void> {
  await page.getByTestId(`fnode-${label}`).locator(".t").click();
}

/** Drag from a node's bottom (source) handle to another node's top (target) handle, as an operator does. */
async function drag(from: string, to: string): Promise<void> {
  const s = await rfNode(from).locator(".react-flow__handle.source").boundingBox();
  const t = await rfNode(to).locator(".react-flow__handle.target").boundingBox();
  if (!s || !t) throw new Error(`handles of ${from} / ${to} not found`);
  await page.mouse.move(s.x + s.width / 2, s.y + s.height / 2);
  await page.mouse.down();
  await page.mouse.move((s.x + t.x) / 2 + 30, (s.y + t.y) / 2, { steps: 8 });
  await page.mouse.move(t.x + t.width / 2, t.y + t.height / 2, { steps: 8 });
  await page.mouse.up();
}

async function token(): Promise<string> {
  return page.evaluate(() => (window.__mcore!.store as { getState(): { token: string } }).getState().token);
}

async function api<T>(method: string, path: string, body?: unknown): Promise<{ status: number; json: T }> {
  return page.evaluate(
    async ({ method, path, body, tok }) => {
      const r = await fetch(`/api/v1${path}`, { method, headers: { authorization: `Bearer ${tok}`, "content-type": "application/json" }, body: body === undefined ? undefined : JSON.stringify(body) });
      return { status: r.status, json: (await r.json()) as T };
    },
    { method, path, body, tok: await token() },
  );
}

async function lastExport(): Promise<{ file: string; text: string }> {
  return page.evaluate(() => window.__mcore!.lastExport as { file: string; text: string });
}

/** The steps of the open document as exported (sequence JSON). */
async function exportedSteps(): Promise<string[]> {
  await page.getByTestId("export-json").click();
  return (JSON.parse((await lastExport()).text) as { steps: Step[] }).steps.map((s) => s.label ?? s.action);
}

async function stepCount(n: number): Promise<void> {
  await expect(page.getByTestId("builder-doc")).toContainText(`${n} ${n === 1 ? "step" : "steps"}`);
}

async function setArgs(args: Record<string, unknown>): Promise<void> {
  await page.getByTestId("node-args").fill(JSON.stringify(args));
  await expect(page.getByTestId("node-apply")).toBeEnabled();
  await page.getByTestId("node-apply").click();
}

test.beforeAll(async () => {
  test.setTimeout(600_000);
  cell = await startCellAt("builder", PORT);
  browser = await chromium.launch({ args: glArgs() });
  page = await (await browser.newContext({ viewport: { width: 1600, height: 960 }, acceptDownloads: true })).newPage();
  await page.goto(`http://127.0.0.1:${PORT}/`);
  await login(page);
  await expect(page.getByTestId("viewport")).toHaveAttribute("data-ready", "1", { timeout: 180_000 });
  await takeControl(page);
  if (VISUALS) rmSync(FRAMES, { recursive: true, force: true });
});

test.afterAll(async () => {
  await browser?.close();
  if (cell) await stopCell(cell);
});

test("builder: a sequence from scratch; edit, schema errors, delete, undo / redo, move, connect / disconnect, refused connections; dry run and run in Manual", async () => {
  test.setTimeout(900_000);
  await page.getByTestId("tab-editor").click();
  await page.getByTestId("builder-new-sequence").click();
  await expect(page.getByTestId("builder")).toHaveAttribute("data-kind", "sequence");
  await stepCount(0);
  await page.getByTestId("sequence-name").fill("scratch");

  // add three nodes from the catalogue: each goes after the selected one, and is selected
  for (const [label, s] of [["w1", 1], ["w2", 2], ["w3", 3]] as const) {
    await page.getByTestId("palette-wait").click();
    await page.getByTestId("node-label").fill(label);
    await setArgs({ s });
  }
  await stepCount(3);
  expect(await exportedSteps()).toEqual(["w1", "w2", "w3"]);

  // invalid input: refused at the field path, Apply disabled; a JSON syntax error is shown with its line
  await select("w2");
  await page.getByTestId("node-args").fill('{"s": -5}');
  await expect(page.getByTestId("field-errors")).toContainText("$.nodes[");
  await expect(page.getByTestId("field-errors")).toContainText(".data.args.s");
  await expect(page.getByTestId("node-apply")).toBeDisabled();
  await shot("builder-02-parameters-invalid");
  await page.getByTestId("node-args").fill('{"s": oops}');
  await expect(page.getByTestId("field-errors")).toContainText("JSON");
  await expect(page.getByTestId("node-apply")).toBeDisabled();
  await page.getByTestId("node-args").fill('{"s": 2, "nope": 1}');
  await expect(page.getByTestId("field-errors")).toContainText("nope");
  await page.getByTestId("node-revert").click();
  await expect(page.getByTestId("node-args")).toHaveValue(/"s": 2/);

  // move up / down
  await select("w3");
  await page.getByTestId("builder-up").click();
  expect(await exportedSteps()).toEqual(["w1", "w3", "w2"]);
  await page.getByTestId("builder-down").click();
  expect(await exportedSteps()).toEqual(["w1", "w2", "w3"]);

  // delete with the keyboard: the chain is re-linked; undo and redo
  await select("w2");
  await page.keyboard.press("Delete");
  await stepCount(2);
  expect(await exportedSteps()).toEqual(["w1", "w3"]);
  await page.getByTestId("builder-undo").click();
  await stepCount(3);
  expect(await exportedSteps()).toEqual(["w1", "w2", "w3"]);
  await page.getByTestId("builder-redo").click();
  await stepCount(2);
  await page.keyboard.press("ControlOrMeta+z");
  await stepCount(3);
  // Start cannot be deleted
  await select("Start");
  await page.keyboard.press("Delete");
  await expect(page.getByTestId("fnode-Start")).toBeVisible();

  // disconnect w1 -> w2: the rest is loose and validation says so
  await page.locator('.react-flow__edge[aria-label="Edge from ' + (await nodeId("w1")) + " to " + (await nodeId("w2")) + '"]').click({ force: true });
  await expect(page.getByTestId("edge-info")).toBeVisible();
  await page.getByTestId("edge-delete").click();
  await page.getByTestId("editor-validate").click();
  await expect(page.getByTestId("field-errors")).toContainText("nodes not connected to Start");
  // refused connections, each with a clear error: a branch, a merge, a cycle
  await drag("Start", "w3");
  await expect(page.getByTestId("field-errors")).toContainText("no branches");
  await drag("w1", "w3");
  await expect(page.getByTestId("field-errors")).toContainText("already has a previous step");
  await drag("w3", "w2");
  await expect(page.getByTestId("field-errors")).toContainText("cycle");
  await expect(page.getByTestId("field-errors")).toContainText("connection w3 -> w2"); // labels, as on the canvas
  await shot("builder-03-connection-refused");
  // reconnect: valid again
  await drag("w1", "w2");
  await page.getByTestId("editor-validate").click();
  await expect(page.getByTestId("field-errors")).toHaveCount(0);
  expect(await exportedSteps()).toEqual(["w1", "w2", "w3"]);

  // dry run (SW-ORC twin check), then the run in Manual mode: Start sequence runs exactly this step list
  await page.getByTestId("editor-dryrun").click();
  await expect(page.getByTestId("plan-status")).toHaveAttribute("data-status", "ok", { timeout: 300_000 });
  await expect(page.getByTestId("fnode-w2")).toHaveAttribute("data-status", "ok");
  await page.getByTestId("builder-to-manual").click();
  await page.getByTestId("mode-Manual").click();
  await expect(page.getByTestId("packml-mode")).toContainText("Manual");
  await page.getByTestId("tab-editor").click();
  // regression: the document survives a workspace switch (it used to come back as the default demo graph)
  await stepCount(3);
  expect(await exportedSteps()).toEqual(["w1", "w2", "w3"]);
  await page.getByTestId("builder-undo").click(); // the undo history survives too
  await page.getByTestId("builder-redo").click();
  await page.getByTestId("editor-dryrun").click(); // a dry run in Manual: the one the run must match
  await expect(page.getByTestId("plan-status")).toHaveAttribute("data-status", "ok", { timeout: 300_000 });
  await page.getByTestId("builder-to-manual").click();
  await page.getByTestId("cmd-Reset").click(); // the PackML commands are in Manual too (MCORE-261)
  await expect(page.getByTestId("packml-state")).toHaveText("Idle", { timeout: 60_000 });
  await expect(page.getByTestId("sequence-start")).toBeEnabled({ timeout: 30_000 });
  await page.getByTestId("sequence-start").click();
  // in Manual a finished sequence stops (PackML: no Complete state outside Production, SW-ORC packml.py)
  await expect.poll(async () => page.evaluate(() => (window.__mcore!.store as { getState(): { runId: string | null } }).getState().runId), { timeout: 60_000 }).not.toBeNull();
  const runId = await page.evaluate(() => (window.__mcore!.store as { getState(): { runId: string } }).getState().runId);
  await expect.poll(async () => (await api<{ run: { last_done: number; state: string } }>("GET", `/runs/${runId}`)).json.run.last_done, { timeout: 300_000 }).toBe(2);
  await expect(page.getByTestId("packml-state")).toHaveText("Stopped", { timeout: 60_000 });
  const done = await api<{ run: { version: string }; steps: Array<{ step_id: string; status: string }> }>("GET", `/runs/${runId}`);
  expect(done.json.steps.map((x) => x.step_id)).toEqual(["wait_1", "wait_2", "wait_3"]);
  await page.getByTestId("mode-Production").click();
  await expect(page.getByTestId("packml-mode")).toContainText("Production");
});

async function nodeId(label: string): Promise<string> {
  return (await rfNode(label).getAttribute("data-id")) ?? "";
}

test("builder: e2e-smoke rebuilt node by node, saved as 0.1.1: the same plan and cycle time as the built-in; run in Production with 3D playback", async () => {
  test.setTimeout(3_600_000);
  const src = parse(recipeYaml("e2e-smoke")) as Recipe;
  await page.getByTestId("tab-editor").click();
  await page.getByTestId("builder-new-recipe").click();
  await expect(page.getByTestId("builder")).toHaveAttribute("data-kind", "recipe");
  await gifFrame();
  await page.getByTestId("recipe-name").fill(src.name);
  await page.getByTestId("recipe-version").fill(src.version);
  await page.getByTestId("recipe-bump").click();
  await expect(page.getByTestId("recipe-version")).toHaveValue("0.1.1");
  await page.locator("#r-title").fill(src.title ?? "");
  expect(src.status).toBe("draft");
  await shot("builder-01-new-recipe");

  // the start steps go after Start (above Per wafer), the flow after Per wafer; each insert follows the selection
  const build = async (anchor: string, steps: Step[]) => {
    await select(anchor);
    for (const s of steps) {
      await page.getByTestId(`palette-${s.action}`).click();
      await page.getByTestId("node-step-id").fill(s.id ?? "");
      if (s.args) await setArgs(s.args);
      await gifFrame();
    }
  };
  await build("Start", src.start ?? []);
  await build("Per wafer", src.flow);
  await stepCount((src.start ?? []).length + src.flow.length);
  await page.getByTestId("editor-validate").click();
  await expect(page.getByTestId("field-errors")).toHaveCount(0);

  // what was built is the stored recipe, apart from the version (and the sources line, a provenance note)
  await page.getByTestId("export-recipe-json").click();
  const built = JSON.parse((await lastExport()).text) as Recipe;
  const { sources: _sources, ...want } = { ...src, version: "0.1.1" };
  expect(canonical(built)).toBe(canonical(want));
  await shot("builder-04-e2e-smoke-built");
  await gifFrame();

  // saved to the cell (SW-ORC validates it) and dry run there under its version
  await page.getByTestId("builder-slots").fill("1");
  await page.getByTestId("editor-dryrun").click();
  await expect(page.getByTestId("builder-plan-recipe")).toHaveAttribute("data-version", "0.1.1", { timeout: 1_800_000 });
  await expect(page.getByTestId("builder-plan-recipe")).toHaveAttribute("data-source", "upload");
  await expect(page.getByTestId("plan-status")).toHaveAttribute("data-status", "ok");
  await expect(page.getByTestId("fnode-to_cts")).toHaveAttribute("data-status", "ok");
  await shot("builder-05-dry-run");
  await gifFrame();
  const mine = await page.evaluate(() => (window.__mcore!.store as { getState(): { plan: unknown } }).getState().plan);
  const builtin = await api<unknown>("POST", "/plan", { recipe: "e2e-smoke", cassette_slots: [1], wafer_d_mm: 100 });
  expect(builtin.status).toBe(200);
  const strip = (p: unknown) => {
    const x = p as { est_total_s: number; status: string; steps: Array<{ id: string; action: string; status: string; est_s?: number; start_s: number }>; recipe: { version: string; source: string } };
    return { est: x.est_total_s, status: x.status, steps: x.steps.map((s) => [s.id, s.action, s.status, s.est_s, s.start_s]) };
  };
  expect((builtin.json as { recipe: { source: string } }).recipe.source).toBe("built-in");
  expect(strip(mine)).toEqual(strip(builtin.json));

  // run it in Production (guided): Reset, maximum simulation speed, Start; the read-out and the 3D playback
  await page.getByTestId("builder-to-production").click();
  await expect(page.getByTestId("recipe-select")).toHaveValue("e2e-smoke@0.1.1");
  await expect(page.getByTestId("ppr-context")).toContainText("e2e-smoke 0.1.1");
  await page.getByTestId("cmd-Reset").click();
  await expect(page.getByTestId("packml-state")).toHaveText("Idle", { timeout: 60_000 });
  await page.getByTestId("sim-speed").selectOption(String(1e6));
  await page.getByTestId("guided-start").click();
  await expect(page.getByTestId("packml-state")).toHaveText("Complete", { timeout: 2_400_000 });
  await page.getByTestId("perf-open").click({ timeout: 120_000 });
  const ro = page.getByTestId("perf-readout");
  await expect(ro).toBeVisible({ timeout: 60_000 });
  const cycle = Number(await ro.getAttribute("data-cycle"));
  const runId = (await ro.getAttribute("data-run")) ?? "";
  expect(cycle).toBeCloseTo(1257.2 - IOB_SETTLE_S, 1);
  await expect(page.getByTestId("perf-status")).toHaveAttribute("data-status", "ok");
  const rec = await api<{ run: { recipe: string; version: string } }>("GET", `/runs/${runId}`);
  expect(rec.json.run.version).toBe("0.1.1");
  await page.getByTestId("perf-play").click();
  await expect(page.getByTestId("player-mode")).toHaveAttribute("data-playback", runId, { timeout: 120_000 });
  const before = await bodyMatrix(page, "link2");
  await expect.poll(async () => JSON.stringify(await bodyMatrix(page, "link2")) !== JSON.stringify(before), { timeout: 60_000 }).toBe(true);
  if (VISUALS) {
    await page.getByTestId("replay-speed").selectOption("100");
    for (let i = 0; i < 12; i++) await gifFrame();
  }
  await shot("builder-06-production-playback");
  await page.getByTestId("player-live").click();
});

test("builder: TV-1 opens unchanged and round-trips; saved as a new version; upload validation; a viewer cannot save", async () => {
  test.setTimeout(900_000);
  await page.getByTestId("tab-editor").click();
  const stored = (await api<{ recipe: Recipe; sha256: string }>("GET", "/recipes/tv1")).json.recipe;
  await page.getByTestId("builder-open-select").selectOption("tv1@0.2.0");
  await page.getByTestId("builder-open").click();
  await expect(page.getByTestId("builder")).toHaveAttribute("data-kind", "recipe");
  await expect(page.getByTestId("builder-source")).toContainText("unchanged");
  await stepCount((stored.start ?? []).length + stored.flow.length);
  await expect(page.getByTestId("recipe-interleave")).toBeChecked({ checked: stored.pipeline?.interleave === true });
  await shot("builder-07-tv1-opened");
  // export unchanged: canonical-equal in JSON and YAML
  await page.getByTestId("export-recipe-json").click();
  expect(canonical(JSON.parse((await lastExport()).text))).toBe(canonical(stored));
  await page.getByTestId("export-yaml").click();
  const y = await lastExport();
  expect(y.file).toBe("tv1-0.2.0.yaml");
  expect(canonical(parse(y.text))).toBe(canonical(stored));
  // a step with placeholders, segment and interlocks shows them (kept unchanged)
  const withSeg = stored.flow.find((s) => s.segment);
  if (withSeg?.id && withSeg.segment) {
    await select(withSeg.label ?? withSeg.id);
    await expect(page.getByTestId("node-segment")).toHaveValue(withSeg.segment);
  }

  // a change under the same version is refused by SW-ORC (409: it is built in): bump the version
  await page.locator("#r-title").fill(`${stored.title ?? ""} (copy)`);
  await expect(page.getByTestId("builder-version-clash")).toBeVisible();
  await page.getByTestId("recipe-save").click();
  await expect(page.getByTestId("field-errors")).toContainText("new version");
  await page.locator("#r-title").fill(stored.title ?? "");
  await page.getByTestId("recipe-bump").click();
  await page.getByTestId("recipe-save").click();
  await expect(page.getByTestId("recipe-save")).toHaveText(/Saved/, { timeout: 30_000 });
  const saved = await api<{ recipe: Recipe; version: string }>("GET", "/recipes/tv1?version=0.2.1");
  expect(saved.status).toBe(200);
  expect(canonical(saved.json.recipe)).toBe(canonical({ ...stored, version: "0.2.1" })); // read back by SW-ORC (PyYAML)
  mkdirSync(join(ROOT, ".work"), { recursive: true });
  await page.getByTestId("export-yaml").click();
  writeFileSync(join(ROOT, ".work/builder-tv1-0.2.1.yaml"), (await lastExport()).text);

  // upload validation
  const file = (name: string, text: string) => page.getByTestId("import-file").setInputFiles({ name, mimeType: "text/plain", buffer: Buffer.from(text) });
  await file("tv1.yaml", recipeYaml("tv1"));
  await expect(page.getByTestId("builder-notice").first()).toContainText("comments are not kept");
  await expect(page.getByTestId("builder-source")).toContainText("a file");
  await file("bad.yaml", "name: bad\nversion: 1.0.0\nflow: [\n");
  await expect(page.getByTestId("field-errors")).toContainText("YAML");
  await file("bad-station.yaml", "name: bad\nversion: 1.0.0\nflow:\n  - {action: lid, args: {station: NOWHERE, position: open}}\n");
  await expect(page.getByTestId("field-errors")).toContainText("$.flow[0].args.station");
  await file("no-version.json", JSON.stringify({ name: "nov", flow: [{ action: "park" }] }));
  await expect(page.getByTestId("field-errors")).toContainText("$.version");
  await file("seq.yaml", "name: s\nsteps:\n  - {action: wait, args: {s: 1}}\n"); // a sequence in YAML: compiled by SW-ORC
  await expect(page.getByTestId("builder")).toHaveAttribute("data-kind", "sequence");
  await stepCount(1);

  // a viewer can open and dry run what is on the cell, but not save to it
  const v = await (await browser.newContext({ viewport: { width: 1600, height: 960 } })).newPage();
  await v.goto(`http://127.0.0.1:${PORT}/`);
  await login(v, "view");
  await v.getByTestId("tab-editor").click();
  await v.getByTestId("builder-open-select").selectOption("tv1@0.2.0");
  await v.getByTestId("builder-open").click();
  await v.locator("#r-title").fill("viewer edit");
  await expect(v.getByTestId("recipe-save")).toBeDisabled();
  await expect(v.getByTestId("editor-dryrun")).toBeDisabled();
  await v.getByTestId("tab-guided").click();
  await expect(v.getByTestId("guided-start")).toBeDisabled();
  await v.close();
});
