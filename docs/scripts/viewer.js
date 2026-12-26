// Keep one dialog outside Material's instant-navigation content.
const viewer = document.createElement("dialog")
viewer.className = "media-viewer"
viewer.setAttribute("aria-label", "Enlarged illustration")
viewer.innerHTML = `<header>
  <button aria-label="Zoom out">−</button><button aria-label="Fit to screen">Fit</button>
  <button aria-label="Zoom in">+</button><button aria-label="Close">Close</button>
</header><div tabindex="0"></div><footer></footer>`
document.body.append(viewer)
const viewport = viewer.querySelector("div")
let scale = 1

function zoom(factor) {
  scale = factor ? Math.min(32, Math.max(0.5, scale * factor)) : 1
  const image = viewport.firstElementChild
  if (image.matches(".mermaid")) {
    image.style.zoom = 1
    const ratio = Math.min(1, viewport.clientHeight / image.scrollHeight,
      viewport.clientWidth / image.scrollWidth)
    image.style.zoom = ratio * scale
    return
  }
  const ratio = image.naturalWidth / image.naturalHeight
  image.style.width = Math.min(viewport.clientWidth, viewport.clientHeight * ratio) * scale + "px"
}
const [minus, fit, plus, closeViewer] = viewer.querySelectorAll("button")
minus.onclick = () => zoom(0.75)
plus.onclick = () => zoom(1.5)
fit.onclick = () => zoom(0)
closeViewer.onclick = () => viewer.close()
viewer.onclose = () => {
  const diagram = viewport.querySelector(".mermaid")
  if (diagram) {
    diagram.style.zoom = ""
    diagram.placeholder.replaceWith(diagram)
    diagram.focus()
  }
  viewport.replaceChildren()
}
window.addEventListener("resize", () => { if (viewer.open) zoom(0) })

function openMedia(source, caption) {
  if (source.matches(".mermaid")) {
    source.placeholder = document.createElement("span")
    source.before(source.placeholder)
    viewport.replaceChildren(source)
    viewer.querySelector("footer").textContent = caption
    viewer.showModal()
    zoom(0)
    return
  }
  const media = source.cloneNode(true)
  media.removeAttribute("tabindex")
  media.removeAttribute("role")
  media.removeAttribute("style")
  media.removeAttribute("height")
  media.removeAttribute("width")
  if (media.tagName === "IMG") media.loading = "eager"
  viewport.replaceChildren(media)
  viewer.querySelector("footer").textContent = caption
  viewer.showModal()
  zoom(0)
  media.onload = () => zoom(0)
}

function enhance(article) {
  for (const source of article.querySelectorAll("img:not([data-view]), div.mermaid:not([data-view])")) {
    if (source.closest("button")) continue
    source.dataset.view = ""
    const diagram = source.matches(".mermaid")
    const block = source
    const heading = [...article.querySelectorAll("h1,h2,h3,h4")]
      .filter(h => h.compareDocumentPosition(block) & Node.DOCUMENT_POSITION_FOLLOWING).pop()
    const caption = source.getAttribute("alt") || heading?.innerText.replace("¶", "") || document.title
    if (!diagram) source.alt = caption
    const label = document.createElement("span")
    label.className = "media-caption"
    label.textContent = caption
    if (!block.closest("figure")?.querySelector("figcaption")) block.after(label)
    source.setAttribute("role", "button")
    source.setAttribute("aria-label", "Enlarge " + caption)
    source.setAttribute("tabindex", "0")
    source.onclick = event => {
      event?.preventDefault()
      openMedia(source, caption)
    }
    source.onkeydown = event => {
      if (["Enter", " "].includes(event.key)) {
        event.preventDefault()
        source.onclick()
      }
    }
  }
}

const changes = new MutationObserver(() => enhance(document.querySelector("article")))
document$.subscribe(() => {
  changes.disconnect()
  viewer.close()
  const article = document.querySelector("article")
  if (!article) return
  enhance(article)
  changes.observe(article, {subtree: true, childList: true})
})

document$.subscribe(() => {
  const host = document.querySelector("#registry-filter")
  if (!host || host.children.length) return
  const registry = [...host.parentElement.querySelectorAll("table")].find(t =>
    t.tHead?.rows[0].cells[3]?.textContent.trim() === "Stage")
  if (!registry) return
  const rows = [...registry.tBodies[0].rows]
  const stage = row => row.cells[3].textContent.trim()
  const filter = document.createElement("select")
  filter.setAttribute("aria-label", "Filter units by stage")
  filter.add(new Option("All stages", ""))
  for (const value of [...new Set(rows.map(stage))].sort()) filter.add(new Option(value, value))
  const url = new URL(location.href)
  filter.value = url.searchParams.get("stage") || ""
  const link = document.createElement("a")
  function apply() {
    for (const row of rows) row.hidden = !!filter.value && stage(row) !== filter.value
    if (filter.value) url.searchParams.set("stage", filter.value)
    else url.searchParams.delete("stage")
    url.hash = host.id
    link.href = url.href
    link.textContent = 'Link to ' + rows.filter(row => !row.hidden).length + ' units'
  }
  host.append(filter, " · ", link)
  filter.onchange = apply
  apply()
})
