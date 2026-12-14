# CUR-HOT CAD

`cur_cad.py` (CadQuery 2.8, `tools/requirements.txt`) builds every part from `../calcs/cur_params.py` in the unit
frame Fh (origin at the wafer centre on the deck top, X/Y = bench axes, Z up; ADR-0018). Output of the last run:
`cur_cad_output.txt`, `cad_report.json` (sizes, z ranges, volumes, masses used by `../calcs/cur_calcs.py`).

| File | Content |
|---|---|
| `export/CUR-HOT.step`, `export/CUR-HOT.glb` | ADR-0018 export, lid closed, parts named `M../S../P../C..` (COTS simplified) |
| `CUR-HOT_lid-open.step` | lid open 85° + reference wafer on the pins (hand-off state, renders) |
| `CUR-HOT-<part>.step` | each made part (M = Carvera, S = SendCutSend, P = AD5M print), as listed in `../bom.csv` |

Placement in the bench frame: `00-program/layout/placements.yaml` → `CUR-HOT: position [140, 458, 186.18]`.
Regenerate: `python3 cur_cad.py > cur_cad_output.txt`, then
`python3 tools/render.py glb stations/cure-station/units/cure-hotplate/02-design/cad/export/CUR-HOT.step --unit CUR-HOT`.
Renders: `../img/render_handoff.py` (2-D figures, `frame()` for the 3D hand-off GIF) and `tools/render.py` (see design.md).
