---
gate: 02-design
status: passed
approved_by: agent:gemini-prs-t4n
date: 2026-12-17
evidence:
  - stations/precision-station/units/tool-nozzle/02-design/design.md
  - stations/precision-station/units/tool-nozzle/02-design/bom.csv
  - stations/precision-station/units/tool-nozzle/02-design/calcs/t4n_params.py
  - stations/precision-station/units/tool-nozzle/02-design/calcs/t4n_calcs.py
  - stations/precision-station/units/tool-nozzle/02-design/calcs/t4n_calcs_output.txt
  - stations/precision-station/units/tool-nozzle/02-design/cad/t4n_cad.py
  - stations/precision-station/units/tool-nozzle/02-design/cad/t4n_cad_output.txt
  - stations/precision-station/units/tool-nozzle/02-design/cad/export/PRS-T4N.step
  - stations/precision-station/units/tool-nozzle/02-design/cad/export/PRS-T4N.glb
  - stations/precision-station/units/tool-nozzle/02-design/img/t4n_iso.png
  - stations/precision-station/units/tool-nozzle/02-design/img/t4n_underside.png
  - stations/precision-station/units/tool-nozzle/02-design/img/t4n_docked_prs.png
  - stations/precision-station/units/tool-nozzle/02-design/img/t4n_rack_slot4.png
---
# Gate 02-design · PRS-T4N

Plane: [MCORE-31](https://plane.raybello.com/voltpak/browse/MCORE-31/) (PRS-T4N).

## Exit criteria check
- All requirements (`PRS-T4N-R01`…`PRS-T4N-R11`) verified in `design.md` with traced Python calculations (`t4n_calcs_output.txt`) and OpenCascade BRep collision checks (`t4n_cad_output.txt`: 0 collisions across `PRS-DCK` rev B, `PRS-OPT`, and `ARM-RCK` slot 4).
- Parametric CAD exported to `export/PRS-T4N.step` (`1.2 MB`) and lean `export/PRS-T4N.glb` (`287 KB`, `11,852` faces); `00-program/layout/placements.yaml` and `materials.yaml` updated; `SW-ORC` strict twin verified (`test_twin`, `e2e-smoke`, `tv1`, 0 collisions).
- Carvera-first rev-1 compliance: 4 structural 6061-T6 parts (`T4N-BPL`, `T4N-ADB`, `T4N-ARM`, `T4N-MNT`, `7.77 h`) on `mill-carvera` (`unit_cost_usd = 0.00`, stock in `T4N-STK`); FR4 PCBs (`T4N-PAD12`, `T4N-ENC`) on `jlcpcb`; `T4N-CAP` on `print-ad5m`.
- Unit BOM cost `$174.56` vs `$175.00` allocation (`$0.44` under); MV cost-down levers (`~$97` / `~$88` vs `$92` target-scaled) documented in `design.md` §4 & Q4.
- Four CAD renders generated via `tools/render.py` and committed in `02-design/img/`.
