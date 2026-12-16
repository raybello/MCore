# ARM-RCK · Build log

| Date | Who | What | Deviation from design | Evidence |
|---|---|---|---|---|
| 2026-12-15 | agent:claude-pgm-bom | RCK-M05 × 4 moved mill-carvera → **jlcpcb** (owner decision, PM item 25; ORD-018, [MCORE-189](https://plane.raybello.com/voltpak/browse/MCORE-189/)); JLC package in `jlcpcb/` | Route only; geometry = design STEP. Open: bom note names U1/U2 glands, the STEP has plain Ø3 bores (README) | `bom-changes.csv`, `jlcpcb/README.md` |
| 2026-12-16 | agent:claude-cts-layout | **Layout E: base plate C moved +125, +475 on the deck grid** ([MCORE-38](https://plane.raybello.com/voltpak/browse/MCORE-38/), ADR-0023): slot 3 (485, 675), pin (462.5, 737.5), bolts (512.5, 762.5), (587.5, 687.5); `rck_cad.py` re-run, export STEP/GLB regenerated; slot 3 couple/release pass on the strict twin (jm 29.5°) | same parts; position only; $0 | `02-design/cad/rck_cad_output.txt`, `img/layout_E_rck3_dock.gif` |
