---
gate: 02-design
status: passed
approved_by: agent:gemini-prs-t2p
date: 2026-12-17
evidence:
  - stations/precision-station/units/tool-probe/02-design/design.md
  - stations/precision-station/units/tool-probe/02-design/bom.csv
  - stations/precision-station/units/tool-probe/02-design/calcs/t2p_params.py
  - stations/precision-station/units/tool-probe/02-design/calcs/t2p_calcs.py
  - stations/precision-station/units/tool-probe/02-design/calcs/t2p_calcs_output.txt
  - stations/precision-station/units/tool-probe/02-design/cad/t2p_cad.py
  - stations/precision-station/units/tool-probe/02-design/cad/t2p_cad_output.txt
  - stations/precision-station/units/tool-probe/02-design/cad/export/PRS-T2P.step
  - stations/precision-station/units/tool-probe/02-design/cad/export/PRS-T2P.glb
  - stations/precision-station/units/tool-probe/02-design/img/t2p_iso.png
  - stations/precision-station/units/tool-probe/02-design/img/t2p_underside.png
  - stations/precision-station/units/tool-probe/02-design/img/t2p_docked_prs.png
  - stations/precision-station/units/tool-probe/02-design/img/t2p_rack_slot2.png
---
# Gate 02-design · PRS-T2P

Plane: [MCORE-29](https://plane.raybello.com/voltpak/browse/MCORE-29/) (PRS-T2P).

Exit criteria checked:
- `design.md` traces all 12 requirements (`PRS-T2P-R01`…`PRS-T2P-R12`) with verified Python calculations (`t2p_calcs_output.txt`) and BRep CAD outputs (`t2p_cad_output.txt`).
- `bom.csv` valid against `00-program/fab-routes.yaml`: 3 Carvera-milled 6061 parts (`5.65 h` total), 3 `jlcpcb` FR4 PCBs (zero fiberglass on Carvera), 1 `print-ad5m` PETG guard cap, 9 COTS lines; total **`$249.60`** vs `$250.00` allocation.
- Parametric CAD exports `export/PRS-T2P.step` (`997 KB`) and `export/PRS-T2P.glb` (`996 KB`) in `Fm`, placed in `00-program/layout/placements.yaml` (rack slot 2) with 0 BRep collisions against `PRS-DCK` rev B (seated & slide-in), `PRS-OPT` objective keep-out, and `ARM-RCK` slot 2.
