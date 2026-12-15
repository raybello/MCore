# ARM-RCK CAD

`rck_cad.py` (CadQuery 2.8, `tools/requirements.txt`) builds every part from `../calcs/rck_params.py`. The export frame
(ADR-0018) is the deck frame D of the ARM-INT model: bench x, y, z above the deck top, so the placement in
`00-program/layout/placements.yaml` is (0, 0, 186.18). Output of the last run: `rck_cad_output.txt`, `cad_report.json`
(volumes, masses, base outline, deck-grid fixing, read by `../calcs/rck_calcs.py`).

| File | Content |
|---|---|
| `export/ARM-RCK.step`, `export/ARM-RCK.glb` | ADR-0018 export: 6 cradles (yokes, column tubes, tie-rods, balls, lead-in dowels, magnets, sensor PCBs), base plate with its shim-ring pads, accessory block with cup, brush and target. Parts named `RCK-<part> s<slot>` |
| `ARM-RCK_with_tools.step` | the export + the 5 rack collars and targets + reference envelopes of the parked tools (ICD-02 80 × 80 docking-tool envelope + working arm, ARM-WEE fork export): renders only |
| `ARM-RCK_slot1_seated.step` | slot 1 cradle with a docking tool (collar, target, plate, body envelope) seated: the place GIF |
| `ARM-RCK-<part>.step` | each made part as placed (M01 yoke class D, M02 yoke class F, M05 rack collar, M04 accessory block, S01 base plate) |
| `ARM-RCK-M01_yoke_D_Fm.step`, `-M02_yoke_F_Fm.step`, `-M05_rack_collar_Fm.step` | the same parts in the tool-plate frame Fm (part renders, CAM) |

Regenerate: `python3 rck_cad.py > rck_cad_output.txt`, then
`python3 tools/render.py glb stations/arm-station/units/tool-rack/02-design/cad/export/ARM-RCK.step --unit ARM-RCK`.
`place(dz)` is the hook for `tools/render.py gif --script` (a docking tool coming down into slot 1).
