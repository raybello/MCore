// Run with playwright-core on NODE_PATH and CHROME set to a Chromium executable.
// node tools/capture_docs.cjs .work/after
const { chromium } = require("playwright-core")
const fs = require("node:fs")
const path = require("node:path")

async function capture(page, output) {
  const site = path.resolve(process.env.DOCS_SITE || "build/site")
  await page.route("https://local.test/**", route => {
    const url = new URL(route.request().url())
    const file = path.resolve(site, decodeURIComponent(url.pathname.slice(1)),
                              url.pathname.endsWith("/") ? "index.html" : "")
    if (!file.startsWith(site + path.sep) || !fs.existsSync(file)) return route.abort()
    return route.fulfill({ path: file })
  })
  async function visit(location) {
    await page.goto("https://local.test/" + location, { waitUntil: "domcontentloaded" })
    await page.waitForSelector("article")
    await page.evaluate(() => document.fonts.ready)
  }
  async function shot(name) {
    await page.waitForTimeout(700)
    await page.screenshot({ path: path.join(output, name + ".png") })
  }

  await visit("")
  await shot("home")
  await page.locator("article img").first().click()
  await shot("render")
  await page.keyboard.press("Escape")
  await page.locator("label[for=__palette_1]").first().click()
  await page.waitForSelector("body[data-md-color-scheme=slate]")
  await shot("dark")
  await page.locator("label[for=__palette_0]").first().click()
  await visit("wiki/stations/precision-station/")
  await shot("station")
  await visit("manuals/software/architecture/")
  await shot("architecture")
  const diagram = page.locator("div.mermaid").first()
  await diagram.evaluate(element => element.scrollIntoView({ block: "center" }))
  if (await diagram.getAttribute("data-view") !== null) {
    await diagram.click()
    await page.getByRole("button", { name: "Zoom in" }).click()
  }
  await shot("diagram")
  if (!fs.existsSync(path.join(site, "wiki/map/index.html"))) return

  for (const [route, name] of [
    ["meta/architecture/", "deployment"],
    ["meta/orchestrator/", "orchestrator"],
    ["meta/safety/", "safety"],
    ["meta/wafer/", "wafer"],
    ["wiki/map/", "station-map"],
    ["program/milestones/", "milestones"],
    ["meta/publishing/", "publishing"],
  ]) {
    await visit(route)
    await page.waitForSelector("article div.mermaid[data-view]")
    await page.screenshot({ path: path.join(output, name + ".png"), fullPage: true })
  }
}

async function main() {
  const output = process.argv[2] || ".work/screenshots"
  fs.mkdirSync(output, { recursive: true })
  const browser = await chromium.launch({
    executablePath: process.env.CHROME,
    args: ["--disable-gpu", "--renderer-process-limit=1"],
  })
  try {
    const page = await browser.newPage({ viewport: { width: 1360, height: 900 } })
    await capture(page, output)
  } finally {
    await browser.close()
  }
}

main().catch(error => {
  console.error(error)
  process.exitCode = 1
})
