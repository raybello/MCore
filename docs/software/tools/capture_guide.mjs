// Screenshots of the real operator app for docs/software/simulation-setup.md, and the app-side measurements for
// docs/software/system-requirements.md. Drives the Electron build (desktop) and the web build (headless Chromium)
// against a running simulated SW-ORC; run it through capture.sh, which starts and stops the simulator.
//
//   node docs/software/tools/capture_guide.mjs --cell http://127.0.0.1:8792 --user op --password ... \
//        --out docs/software/img/screens --measure docs/software/measure/results/app.json
//
// Steps (one screenshot each): login, workbench with the twin loaded, control taken, recipe chosen, TV-1 dry
// run result, the full TV-1 run at 50x (executing, complete), a planted collision in advanced mode (red), the arm
// riser collision, the simulation exclusion list, and the web app login. Uses the app's Playwright and data-testids.
import { execFile, execFileSync } from "node:child_process";
import { promisify } from "node:util";
import { mkdirSync, writeFileSync } from "node:fs";
import { createRequire } from "node:module";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { parseArgs } from "node:util";

const here = dirname(fileURLToPath(import.meta.url));
const APP = resolve(here, "../../../platform/software/units/operator-ui/02-design/app");
const { _electron: electron, chromium } = createRequire(join(APP, "package.json"))("@playwright/test");

const { values: o } = parseArgs({
  options: {
    cell: { type: "string" }, user: { type: "string" }, password: { type: "string" },
    out: { type: "string" }, measure: { type: "string", default: "" },
    "no-sandbox": { type: "boolean", default: false }, "ws-py": { type: "string", default: "" },
  },
});
mkdirSync(o.out, { recursive: true });
const shot = (page, name) => page.screenshot({ path: join(o.out, `${name}.png`), scale: "css" });
const tid = (page, id) => page.getByTestId(id);
const log = (...a) => console.log(new Date().toISOString().slice(11, 19), ...a);

async function until(fn, timeoutMs, everyMs = 500) {
  const t0 = Date.now();
  for (;;) {
    const v = await fn();
    if (v) return v;
    if (Date.now() - t0 > timeoutMs) throw new Error(`timed out after ${timeoutMs} ms`);
    await new Promise((r) => setTimeout(r, everyMs));
  }
}
const attr = (page, id, name) => tid(page, id).getAttribute(name, { timeout: 1000 }).catch(() => null);
const text = async (page, id) => ((await tid(page, id).textContent({ timeout: 5000 }).catch(() => "")) ?? "").trim();

/** Resident memory (MiB) of a process and all its descendants, from `ps` (macOS and Linux). */
function treeRssMiB(root) {
  const rows = execFileSync("ps", ["-A", "-o", "pid=,ppid=,rss="], { encoding: "utf8" }).trim().split("\n")
    .map((l) => l.trim().split(/\s+/).map(Number));
  const kids = new Map();
  for (const [p, pp] of rows) kids.set(pp, [...(kids.get(pp) ?? []), p]);
  const rss = new Map(rows.map(([p, , r]) => [p, r]));
  let sum = 0;
  const todo = [root];
  while (todo.length) {
    const p = todo.pop();
    sum += rss.get(p) ?? 0;
    todo.push(...(kids.get(p) ?? []));
  }
  return Math.round(sum / 1024);
}

/** three.js scene: triangles, geometry buffer bytes (vertex + index arrays = what the GPU holds), WebGL renderer. */
const sceneInfo = (page) => page.evaluate(() => {
  const v = window.__mcore.view;
  let bytes = 0;
  const seen = new Set();
  v.scene.traverse((ob) => {
    const g = ob.geometry;
    if (!g || seen.has(g.uuid)) return;
    seen.add(g.uuid);
    for (const a of Object.values(g.attributes)) bytes += a.array.byteLength;
    if (g.index) bytes += g.index.array.byteLength;
  });
  const gl = v.renderer.getContext();
  const ext = gl.getExtension("WEBGL_debug_renderer_info");
  return { ...v.stats(), geometryMiB: Math.round((bytes / 1048576) * 10) / 10, geometries: seen.size,
           renderer: ext ? gl.getParameter(ext.UNMASKED_RENDERER_WEBGL) : gl.getParameter(gl.RENDERER),
           webgl2: typeof WebGL2RenderingContext !== "undefined" && gl instanceof WebGL2RenderingContext,
           info: v.renderer.info.memory, jsHeapMiB: performance.memory ? Math.round(performance.memory.usedJSHeapSize / 1048576) : null };
});

async function login(page) {
  await tid(page, "login-user").fill(o.user);
  await tid(page, "login-password").fill(o.password);
  await tid(page, "login-submit").click();
  await tid(page, "workbench").waitFor({ timeout: 120_000 });
  await until(async () => (await text(page, "link-state")).includes("Live"), 120_000);
}

const MEASURE_DIR = o.measure ? dirname(o.measure) : "";
/** /ws/state bandwidth at 30 and 60 Hz (docs/software/measure/ws_bandwidth.py), when --ws-py names a Python with websockets. */
async function wsBandwidth(name, seconds) {
  if (!o["ws-py"] || !MEASURE_DIR) return null;
  mkdirSync(MEASURE_DIR, { recursive: true });
  const out = join(MEASURE_DIR, `${name}.json`);
  await promisify(execFile)(o["ws-py"], [join(here, "../measure/ws_bandwidth.py"), "--cell", o.cell, "--user", o.user,
    "--password", o.password, "--hz", "30", "60", "--seconds", String(seconds), "--out", out]);
  return out;
}
const phases = [];
const phase = (name) => { phases.push({ name, t: Math.round(Date.now() / 100) / 10 }); log("phase", name); };
const m = { phases, cell: o.cell, when: new Date().toISOString(), platform: process.platform, arch: process.arch, electron: {}, web: {} };

// ------------------------------------------------------------------------------------------------ desktop (Electron)
log("electron: launch");
const app = await electron.launch({
  args: [APP, ...(o["no-sandbox"] ? ["--no-sandbox"] : [])],
  cwd: APP,
  env: { ...process.env, MCORE_CELL_URL: o.cell, MCORE_WIN_W: "1600", MCORE_WIN_H: "960" },
});
const pid = app.process().pid;
const page = await app.firstWindow();
await tid(page, "login-user").waitFor({ timeout: 120_000 });
await page.waitForTimeout(800);
await shot(page, "sim-01-login");
m.electron.rss_login_mib = treeRssMiB(pid);
await login(page);
await until(async () => (await attr(page, "viewport", "data-ready")) === "1", 300_000);
await page.waitForTimeout(2000);
await shot(page, "sim-02-workbench");
phase("ws-idle");
await wsBandwidth("ws_state_idle", 15);
m.electron.rss_idle_twin_mib = treeRssMiB(pid);
m.electron.scene_idle = await sceneInfo(page);
log("electron: twin loaded", m.electron.rss_idle_twin_mib, "MiB");

await tid(page, "take-control").click();
await until(async () => (await text(page, "lock-holder")).includes(`Control: ${o.user}`), 30_000);
await tid(page, "recipe-select").selectOption("tv1");
await page.waitForTimeout(800);
await shot(page, "sim-03-control-recipe");
// guided Start needs Idle and a dry run of the loaded recipe (GuidedPanel canStart)
await tid(page, "cmd-Reset").click();
await until(async () => (await text(page, "packml-state")) === "Idle", 60_000);

{
  log("electron: TV-1 dry run");
  phase("dryrun-tv1-start");
  const t0 = Date.now();
  await tid(page, "guided-dryrun").click();
  const st = await until(async () => {
    const v = await attr(page, "plan-status", "data-status");
    return v && v !== "running" && v !== "pending" ? v : null;
  }, 3_600_000, 2000);
  if (st !== "ok") {
    await shot(page, "sim-04-dryrun-FAILED");
    throw new Error(`dry run status ${st}`);
  }
  m.electron.dryrun_tv1_wall_s = Math.round((Date.now() - t0) / 1000);
  phase("dryrun-tv1-end");
  await tid(page, "tree-step-3").click().catch(() => undefined);
  await page.waitForTimeout(1500);
  await shot(page, "sim-04-dryrun-ok");
  log("electron: dry run ok in", m.electron.dryrun_tv1_wall_s, "s");
}

log("electron: TV-1 run at 50x");
await tid(page, "sim-speed").selectOption("50");
await tid(page, "guided-start").click();
await until(async () => (await text(page, "packml-state")) === "Execute", 60_000);
phase("tv1-run-start");
const wsRun = wsBandwidth("ws_state_tv1_run", 20).catch((e) => log("ws bandwidth failed", String(e)));
let peak = 0;
const tRun = Date.now();
let execShot = false;
const samples = [];
while ((await text(page, "packml-state")) !== "Complete") {
  const s = await text(page, "packml-state");
  if (["Aborted", "Stopped", "Held"].includes(s)) throw new Error(`TV-1 run ended in ${s}`);
  const r = treeRssMiB(pid);
  peak = Math.max(peak, r);
  samples.push(r);
  if (!execShot && Date.now() - tRun > 20_000) {
    await shot(page, "sim-05-tv1-running");
    m.electron.scene_running = await sceneInfo(page);
    execShot = true;
  }
  if (Date.now() - tRun > 3_600_000) throw new Error("TV-1 run did not complete within 60 min");
  await page.waitForTimeout(2000);
}
m.electron.tv1_run_wall_s_at_50x = Math.round((Date.now() - tRun) / 1000);
phase("tv1-run-end");
await wsRun;
m.electron.rss_run_peak_mib = peak;
m.electron.rss_run_mean_mib = Math.round(samples.reduce((a, b) => a + b, 0) / Math.max(1, samples.length));
await page.waitForTimeout(1500);
await shot(page, "sim-06-tv1-complete");
log("electron: TV-1 complete in", m.electron.tv1_run_wall_s_at_50x, "s; peak", peak, "MiB");

// advanced mode: a planted collision (red), then the arm riser (fixed structure) and the exclusion list
await tid(page, "cmd-Reset").click();
await until(async () => (await text(page, "packml-state")) === "Idle", 60_000);
await page.getByTestId("tab-advanced").click();
await page.getByTestId("mode-Manual").click();
await until(async () => (await text(page, "packml-mode")).includes("Manual"), 30_000);
const jog = async (q) => {
  for (let i = 0; i < 6; i++) await page.getByTestId(`jog-${i + 1}`).fill(String(q[i]));
  await page.getByTestId("jog-dryrun").click();
};
await jog([0, 40, 60, 0, 0, 0]);
await tid(page, "legend-red").waitFor({ timeout: 900_000 });
await page.waitForTimeout(1500);
await shot(page, "sim-07-collision-red");
phase("collision-shots");
await jog([0, -110, -20, 40, 0, 0]);
await until(async () => (await page.evaluate(() => window.__mcore.view.stats().red)).some((n) => n.startsWith("ARM-INT/")), 900_000, 2000);
await page.waitForTimeout(1500);
await shot(page, "sim-08-riser-red");
await tid(page, "status-exclusions").click();
await tid(page, "exclusions-dialog").waitFor();
await page.waitForTimeout(600);
await shot(page, "sim-09-exclusions");
await tid(page, "exclusions-close").click();
await tid(page, "release-control").click().catch(() => undefined);
await app.close();

// ------------------------------------------------------------------------------------------------ web (browser)
log("web: launch");
const browser = await chromium.launch();
const ctx = await browser.newContext({ viewport: { width: 1600, height: 960 } });
const web = await ctx.newPage();
await web.goto(`${o.cell}/`);
await tid(web, "login-user").waitFor({ timeout: 120_000 });
await web.waitForTimeout(800);
await shot(web, "web-01-login");
await login(web);
await until(async () => (await attr(web, "viewport", "data-ready")) === "1", 300_000);
await web.waitForTimeout(2000);
await shot(web, "web-02-workbench");
m.web.scene_idle = await sceneInfo(web);
m.web.note = "headless Chromium (software GL): memory and scene size are valid, fps is not";
await browser.close();

if (o.measure) {
  mkdirSync(dirname(o.measure), { recursive: true });
  writeFileSync(o.measure, JSON.stringify(m, null, 1) + "\n");
}
log("done");
