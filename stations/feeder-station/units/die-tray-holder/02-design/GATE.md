---
gate: 02-design
status: passed
approved_by: agent:gemini-fdr-try
date: 2026-12-17
evidence:
  - stations/feeder-station/units/die-tray-holder/02-design/design.md
  - stations/feeder-station/units/die-tray-holder/02-design/bom.csv
  - stations/feeder-station/units/die-tray-holder/02-design/calcs/try_params.py
  - stations/feeder-station/units/die-tray-holder/02-design/calcs/try_calcs.py
  - stations/feeder-station/units/die-tray-holder/02-design/calcs/try_calcs_output.txt
  - stations/feeder-station/units/die-tray-holder/02-design/cad/try_cad.py
  - stations/feeder-station/units/die-tray-holder/02-design/cad/try_cad_output.txt
  - stations/feeder-station/units/die-tray-holder/02-design/cad/export/FDR-TRY.step
  - stations/feeder-station/units/die-tray-holder/02-design/cad/export/FDR-TRY.glb
  - stations/feeder-station/units/die-tray-holder/02-design/img/fdr_try_iso.png
  - stations/feeder-station/units/die-tray-holder/02-design/img/fdr_try_top_datums.png
  - stations/feeder-station/units/die-tray-holder/02-design/img/fdr_try_fdr_zone.png
  - stations/feeder-station/units/die-tray-holder/02-design/img/fdr_try_cell_context.png
---
# Gate 02-design · FDR-TRY

Plane: [MCORE-44](https://plane.raybello.com/voltpak/browse/MCORE-44/) (FDR-TRY).

Exit criteria checked:
- `design.md` traces every requirement (`FDR-TRY-R01`…`FDR-TRY-R07`) with verified numbers from `try_calcs_output.txt` and `try_cad_output.txt`.
- `bom.csv` has 5 priced lines, all within legal fab routes (`mill-carvera` 6061-T6, `print-ad5m` ESD-PETG-CF, `cots`; 0 FR4 on Carvera), totaling **`$14.40`** vs **`$15.00`** allocation (`$0.60` under; MV lever `$4.40` vs `$8.00` target).
- Parametric CAD exported (`FDR-TRY.step` 1.05 MB, `FDR-TRY.glb` 113.8 KB / 4,468 faces), 0 BRep hits, `placements.yaml` / `materials.yaml` / `transits.json` (`784aa9df13cab6fb`) / `test_twin.py` updated, `test_twin` 10/10 + `e2e-smoke` + `tv1` PASS on the strict twin with 0 collisions.
- Program BOM roll-ups (`cost-allocations.md`, `carvera_rev1_results.md` P13 `6.7 h`) refreshed.
