# 04 · Build

**Produce:**
* `build-plan.md` — sequence, jigs, who does what (agent / human), expected hours.
* Fab files by route: `print/` (STL + 3MF with print settings for the Adventurer 5M), `mill/` (STEP + Makera CAM/G-code, stock size, workholding), `sendcutsend/` (DXF + order notes), `jlcpcb/` (gerbers, BOM, CPL), `cots/` (datasheets, links).
* `orders/` — one markdown file per order: route, items, quote, **status: draft | approved | placed | received**. Agents draft; only a human sets approved/placed.
* `src/` — code units: the implementation (with tests).
* `build-log.md` — dated log of what was made, deviations, photos (in `build-log/`).

**Gate (agent may pass, human confirms physical work):** all parts made or received, assembled, code compiles and unit tests pass.
