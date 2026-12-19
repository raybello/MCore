// Measure the live camera stream in the real SW-UI (MCORE-270): frame rate and glass-to-UI latency per camera role,
// read from the camera inset (`data-fps`, `data-latency-ms`, computed by src/lib/camstream.ts when each frame is
// drawn), plus a screenshot of the workbench with the live feed. Needs SW-ORC serving the web build with the Isaac
// Sim bridge running (docs/software/isaac-sim.md). The browser and the bridge must share a clock (same host).
//
//   node scripts/measure-camera-stream.ts http://localhost:8000 op <password> 20 out.json shot.png
import { writeFileSync } from "node:fs";
import { chromium } from "@playwright/test";

const [base = "http://localhost:8000", user = "op", password = "", secs = "20", out = "camera-stream.json", shot = ""] =
  process.argv.slice(2);
const ROLES = ["cam-scope", "cam-up", "cam-spare"];

function pct(v: number[], p: number): number {
  const s = [...v].sort((a, b) => a - b);
  return s.length ? s[Math.min(s.length - 1, Math.round((p / 100) * (s.length - 1)))]! : Number.NaN;
}

// Full Chromium with GPU rasterisation and WebGL (the headless shell renders the three.js twin in software, which
// starves the main thread that draws the camera frames; an operator machine has a GPU).
const browser = await chromium.launch({
  channel: "chromium",
  args: ["--enable-gpu", "--ignore-gpu-blocklist", "--use-angle=d3d11", "--enable-unsafe-swiftshader=false"],
});
const page = await browser.newPage({ viewport: { width: 1600, height: 960 } });
await page.goto(base);
await page.getByTestId("login-user").fill(user);
await page.getByTestId("login-password").fill(password);
await page.getByTestId("login-submit").click();
await page.getByTestId("workbench").waitFor({ timeout: 60_000 });
const inset = page.getByTestId("camera-inset");
const gpu = await page.evaluate(() => {
  const gl = document.createElement("canvas").getContext("webgl");
  const ext = gl?.getExtension("WEBGL_debug_renderer_info");
  return ext ? String(gl!.getParameter(ext.UNMASKED_RENDERER_WEBGL)) : "no WebGL";
});
const result: Record<string, unknown> = { base, seconds_per_role: Number(secs), webgl_renderer: gpu, roles: {} };
console.log("WebGL renderer:", gpu);
for (const role of ROLES) {
  await page.getByLabel("Camera", { exact: true }).selectOption(role);
  await page.waitForFunction(() => document.querySelector('[data-testid="camera-inset"]')?.getAttribute("data-live") === "1", null, { timeout: 30_000 });
  await page.waitForTimeout(3000); // fill the 60-frame window
  const fps: number[] = [];
  const lat: number[] = [];
  const t_end = Date.now() + Number(secs) * 1000;
  while (Date.now() < t_end) {
    const f = Number(await inset.getAttribute("data-fps"));
    const l = Number(await inset.getAttribute("data-latency-ms"));
    if (Number.isFinite(f) && f > 0) fps.push(f);
    if (Number.isFinite(l) && l > 0) lat.push(l);
    await page.waitForTimeout(500);
  }
  (result.roles as Record<string, unknown>)[role] = {
    samples: fps.length,
    fps_p50: pct(fps, 50),
    fps_min: Math.min(...fps),
    latency_ms_p50: pct(lat, 50),
    latency_ms_p95: pct(lat, 95),
    latency_ms_max: Math.max(...lat),
    label: await page.getByTestId("camera-rate").textContent(),
  };
  console.log(role, JSON.stringify((result.roles as Record<string, unknown>)[role]));
  if (shot && role === "cam-scope") await page.screenshot({ path: shot.replace(".png", `_${role}.png`) });
}
if (shot) await page.screenshot({ path: shot });
writeFileSync(out, JSON.stringify(result, null, 2));
await browser.close();
