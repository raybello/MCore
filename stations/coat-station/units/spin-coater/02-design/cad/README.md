# CTS-SPN CAD

`cts_cad.py` (CadQuery 2.8, `tools/requirements.txt`) builds every part from `../calcs/cts_params.py` in the station
frame Fc (origin on the spindle axis at the deck top, Z up; ADR-0018). Output of the last run: `cts_cad_output.txt`,
`cad_report.json` (sizes, z ranges, volumes, masses used by `../calcs/cts_calcs.py`).

| File | Content |
|---|---|
| `export/CTS-SPN.step`, `export/CTS-SPN.glb` | ADR-0018 export, lid closed, all parts named `M../J../S../C..` (COTS simplified) |
| `CTS-SPN_lid-open.step` | lid raised 60 mm + reference wafer on the chuck (hand-off state, renders) |
| `CTS-SPN-<part>.step` | each made part (M = Carvera, J = JLCPCB CNC, S = SendCutSend), as listed in `../bom.csv` |

Placement in the bench frame: `00-program/layout/placements.yaml` → `CTS-SPN: position [525, 728, 186.18]`.
Regenerate: `python3 cts_cad.py > cts_cad_output.txt`, then `python3 tools/render.py glb .../export/CTS-SPN.step --unit CTS-SPN`.
