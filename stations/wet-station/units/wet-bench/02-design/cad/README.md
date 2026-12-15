# WET-BNC CAD

`bnc_cad.py` (CadQuery, shared venv) builds every part in the unit frame Fw (spindle axis at the deck top, bench
(195, 690, 186.18)) from `../calcs/bnc_params.py`, imports the reused CTS-SPN part STEPs (turned and raised), and writes:
`WET-BNC-W*.step` (made parts), `export/WET-BNC.step` + `.glb` (ADR-0018, lid closed), `WET-BNC_lid-open.step`,
`cad_report.json`, `bnc_cad_output.txt` (sizes, masses, interference check). `build_scene(t)` and `build_drain(s)` feed
`tools/render.py gif` (img/handoff*.gif, img/drain_valves.gif). `bnc_context.py <out.step>` writes a scratch context
STEP with the WET-EXH cutaway for `img/wet_zone_context.png` (not committed).

`bnc_cycle_gif.py <out.gif> [frames]` renders the full operating cycle (owner request) with exact BRepExtrema clearances per
frame (red = collision, amber = below the pair rule) and writes `img/cycle_clearance.png` and `cycle_clearances.json`.
