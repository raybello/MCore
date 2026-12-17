---
gate: 02-design
status: passed
approved_by: agent:gemini-prs-t3d
date: 2026-12-17
evidence:
  - stations/precision-station/units/tool-dispense/02-design/design.md
  - stations/precision-station/units/tool-dispense/02-design/bom.csv
  - stations/precision-station/units/tool-dispense/02-design/calcs/t3d_params.py
  - stations/precision-station/units/tool-dispense/02-design/calcs/t3d_calcs.py
  - stations/precision-station/units/tool-dispense/02-design/calcs/t3d_calcs_output.txt
  - stations/precision-station/units/tool-dispense/02-design/cad/t3d_cad.py
  - stations/precision-station/units/tool-dispense/02-design/cad/t3d_cad_output.txt
  - stations/precision-station/units/tool-dispense/02-design/cad/export/PRS-T3D.step
  - stations/precision-station/units/tool-dispense/02-design/cad/export/PRS-T3D.glb
  - stations/precision-station/units/tool-dispense/02-design/img/t3d_iso.png
  - stations/precision-station/units/tool-dispense/02-design/img/t3d_underside.png
  - stations/precision-station/units/tool-dispense/02-design/img/t3d_docked_prs.png
  - stations/precision-station/units/tool-dispense/02-design/img/t3d_rack_slot3.png
---
# Gate 02-design · PRS-T3D

Plane: [MCORE-30](https://plane.raybello.com/voltpak/browse/MCORE-30/) (PRS-T3D).

## Exit criteria check
- `design.md` traces every requirement (`PRS-T3D-R01`…`PRS-T3D-R11`) with verified numbers from `t3d_calcs_output.txt` and `t3d_cad_output.txt`.
- `bom.csv` is 100 % priced (`$89.80` vs `$90.00` allocation, 0 unpriced lines), legal fab routes (`mill-carvera`, `jlcpcb`, `print-ad5m`, `cots`), zero FR4 on Carvera.
- Parametric CadQuery CAD (`t3d_cad.py`) exports all 5 made-part STEPs plus lean `PRS-T3D.step` (1.0 MB) and `PRS-T3D.glb` (235 KB, 9,664 faces) with 0 BRep collisions against `PRS-DCK` rev B, `PRS-OPT`, and `ARM-RCK` slot 3, and passes `SW-ORC` strict twin `test_twin.py` (10/10), `e2e-smoke` (15/15), and `tv1` (39/39).
- All 4 CAD renders committed in `02-design/img/`.
