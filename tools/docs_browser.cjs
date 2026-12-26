// Run from the repository root against build/site served on loopback.
const fs = require('node:fs')
const assert = require('node:assert/strict')
const { chromium } = require(process.cwd() + '/platform/software/units/operator-ui/02-design/app/node_modules/@playwright/test')
const root = 'build/site/'
async function check() {
  const browser = await chromium.launch()
  try {
    const page = await browser.newPage({viewport: {width: 375, height: 740}})
    // Inspect Material's closed shadow DOM through Chromium DevTools.
    const cdp = await page.context().newCDPSession(page)
    const errors = []
    page.on('pageerror', e => errors.push(e.message))
    page.on('console', m => {
      if (/syntax error in text|parse error|mermaid.*error/i.test(m.text())) errors.push(m.text())
    })
    let total = 0
    for (const file of fs.readdirSync(root, {recursive: true})) {
      if (!file.endsWith('.html')) continue
      const count = fs.readFileSync(root + file, 'utf8').match(/<pre class="mermaid">/g)?.length
      if (!count) continue
      console.log(file, count)
      await page.goto('http://127.0.0.1:8765/' + file)
      const diagrams = page.locator('article div.mermaid[data-view]')
      await diagrams.nth(count - 1).waitFor()
      for (let i = 0; i < count; i++) {
        const diagram = diagrams.nth(i)
        await diagram.scrollIntoViewIfNeeded()
        await page.evaluate(() => document.fonts.ready)
        for (const key of ['Enter', 'Space']) {
          await diagram.press(key)
          const viewer = page.locator('dialog.media-viewer[open]')
          await viewer.waitFor()
          await viewer.getByLabel('Zoom in').click()
          await viewer.getByLabel('Fit to screen').click()
          const {root} = await cdp.send('DOM.getDocument', {depth: 0})
          const {nodeId} = await cdp.send('DOM.querySelector', {
            nodeId: root.nodeId, selector: 'dialog[open] .mermaid'
          })
          const {node: host} = await cdp.send('DOM.describeNode', {nodeId})
          const {object} = await cdp.send('DOM.resolveNode', {
            backendNodeId: (host.shadowRoots?.[0] || host).backendNodeId
          })
          const inspect = function() {
            const node = this.querySelector('svg')
            const box = node.getBoundingClientRect()
            const frame = document.querySelector('.media-viewer > div').getBoundingClientRect()
            const v = node.viewBox.baseVal
            const b = node.getBBox()
            return box.width > 0 && box.height > 0 && box.left >= frame.left - 2 &&
              box.right <= frame.right + 2 && box.top >= frame.top - 2 && box.bottom <= frame.bottom + 2 &&
              b.x >= v.x - 2 && b.y >= v.y - 2 && b.x+b.width <= v.x+v.width+2 &&
              b.y+b.height <= v.y+v.height+2 && !/syntax error in text/i.test(node.textContent)
          }
          const {result} = await cdp.send('Runtime.callFunctionOn', {
            objectId: object.objectId, functionDeclaration: inspect.toString(), returnByValue: true
          })
          await cdp.send('Runtime.releaseObject', {objectId: object.objectId})
          assert(result.value, file + ' missing or cropped diagram ' + i)
          await page.keyboard.press('Escape')
          await viewer.waitFor({state:'hidden'})
          await diagram.waitFor()
        }
        console.log(`PASS ${file} diagram ${i + 1}/${count} · 375px Enter Space Fit Escape`)
        total++
      }
      assert.deepEqual(errors, [])
    }
    assert(total > 0)
    console.log(`Verified ${total} diagrams`)
    const docs = JSON.parse(fs.readFileSync(root + 'search/search_index.json')).docs
    for (const query of ['api','format']) {
      assert(docs.some(d => d.location.includes('reference/sw-ui/') &&
        d.title.toLowerCase().includes(query + ' · ')), 'Missing module search result for ' + query)
    }
  } finally {
    await browser.close()
  }
}
check().catch(e => {console.error(e); process.exitCode = 1})
