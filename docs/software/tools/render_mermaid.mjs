// Export every ```mermaid block of docs/software/*.md to docs/software/img/diagrams/<name>.png with mermaid.js, so
// Plane (which does not render Mermaid) shows the same diagram. Each block must be preceded by
// `<!-- diagram: <name> -->`. diagrams.json records the SHA-256 of each block's source; tools/plane_docs_sync.py
// fails on a stale or missing PNG.
//
//   cd platform/software/units/operator-ui/02-design/app && pnpm install && pnpm exec playwright install chromium
//   node ../../../../../../docs/software/tools/render_mermaid.mjs            # from anywhere, after the above
//
// Uses the operator app's Playwright (headless Chromium) and mermaid 11.4.1 from jsDelivr (pinned).
import { createHash } from "node:crypto";
import { mkdirSync, readFileSync, readdirSync, writeFileSync } from "node:fs";
import { createRequire } from "node:module";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const here = dirname(fileURLToPath(import.meta.url));
const DOCS = resolve(here, "..");
const OUT = join(DOCS, "img", "diagrams");
const APP = resolve(DOCS, "../../platform/software/units/operator-ui/02-design/app");
const { chromium } = createRequire(join(APP, "package.json"))("@playwright/test");
const MERMAID = "https://cdn.jsdelivr.net/npm/mermaid@11.4.1/dist/mermaid.min.js";
const BLOCK = /<!--\s*diagram:\s*([a-z0-9-]+)\s*-->\s*\n```mermaid\n([\s\S]*?)\n```/g;

const blocks = [];
for (const f of readdirSync(DOCS).filter((f) => f.endsWith(".md")).sort()) {
  for (const m of readFileSync(join(DOCS, f), "utf8").matchAll(BLOCK)) blocks.push({ file: f, name: m[1], src: m[2] });
}
const names = new Set();
for (const b of blocks) {
  if (names.has(b.name)) throw new Error(`diagram name ${b.name} used twice`);
  names.add(b.name);
}
mkdirSync(OUT, { recursive: true });
const browser = await chromium.launch();
const page = await browser.newPage({ deviceScaleFactor: 2, viewport: { width: 1400, height: 900 } });
await page.setContent(`<!doctype html><html><body style="margin:0;background:#fff"><div id="d" style="display:inline-block;padding:16px;background:#fff"></div></body></html>`);
await page.addScriptTag({ url: MERMAID });
await page.evaluate(() => window.mermaid.initialize({ startOnLoad: false, theme: "default", securityLevel: "strict", fontFamily: "Helvetica, Arial, sans-serif" }));
const manifest = {};
for (const b of blocks) {
  const svg = await page.evaluate(async ({ name, src }) => (await window.mermaid.render(`m-${name}`, src)).svg, b);
  await page.evaluate((s) => (document.getElementById("d").innerHTML = s), svg);
  await page.locator("#d").screenshot({ path: join(OUT, `${b.name}.png`) });
  manifest[b.name] = createHash("sha256").update(b.src.trim()).digest("hex");
  console.log(`${b.file}: ${b.name}.png`);
}
writeFileSync(join(OUT, "diagrams.json"), JSON.stringify(manifest, null, 1) + "\n");
await browser.close();
