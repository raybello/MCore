# ARM-ATC CAD

`atc_cad.py` (CadQuery 2.8, `tools/requirements.txt`) builds every part from `../calcs/atc_params.py` in the unit frame
Fm: origin on the changer axis in interface T (master pad face = tool-plate pad tops), +Z toward the arm flange (flange
face at z 35), +X = flange x (ADR-0018). Output of the last run: `atc_cad_output.txt`, `cad_report.json` (volumes,
masses, envelope check used by `../calcs/atc_calcs.py` I).

| File | Content |
|---|---|
| `export/ARM-ATC.step`, `export/ARM-ATC.glb` | ADR-0018 export: master LOCKED with one tool plate coupled; parts named `ATC-M..`, `ATC-C..`, `ATC-J..`, `ATC-TP` |
| `ARM-ATC_open_no-plate.step` | ring OPEN, no plate |
| `ARM-ATC_open_approach.step` | ring OPEN, plate 12 mm below (couple GIF) |
| `ARM-ATC-<part>.step` | each made part (M01 housing top with the 5° wedge face, M06 housing lower cup, M02 base, M03 ring, M04 insert, M05 crank, TP tool plate), as in `../bom.csv`; all Carvera 6061 (design.md §13) |

Placement: `00-program/layout/placements.yaml` → `ARM-ATC` on the flange of the parked arm (ARM-INT park pose).
Regenerate: `python3 atc_cad.py > atc_cad_output.txt`, then
`python3 tools/render.py glb stations/arm-station/units/tool-changer/02-design/cad/export/ARM-ATC.step --unit ARM-ATC`.
`build(phi)`, `sweep(phi)` and `couple(dz)` are hooks for `tools/render.py gif --script`.
