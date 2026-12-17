---
gate: 02-design
status: passed
approved_by: agent:gemini-fdr-tap
date: 2026-12-17
evidence:
  - stations/feeder-station/units/tape-feeders/02-design/design.md
  - stations/feeder-station/units/tape-feeders/02-design/bom.csv
  - stations/feeder-station/units/tape-feeders/02-design/calcs/tap_params.py
  - stations/feeder-station/units/tape-feeders/02-design/calcs/tap_calcs.py
  - stations/feeder-station/units/tape-feeders/02-design/calcs/tap_calcs_output.txt
  - stations/feeder-station/units/tape-feeders/02-design/cad/tap_cad.py
  - stations/feeder-station/units/tape-feeders/02-design/cad/tap_cad_output.txt
  - stations/feeder-station/units/tape-feeders/02-design/cad/export/FDR-TAP.step
  - stations/feeder-station/units/tape-feeders/02-design/cad/export/FDR-TAP.glb
  - stations/feeder-station/units/tape-feeders/02-design/img/fdr_tap_iso.png
  - stations/feeder-station/units/tape-feeders/02-design/img/fdr_tap_single_detail.png
  - stations/feeder-station/units/tape-feeders/02-design/img/fdr_tap_fdr_zone.png
  - stations/feeder-station/units/tape-feeders/02-design/img/fdr_tap_cell_context.png
---
# Gate 02-design · FDR-TAP

Plane: [MCORE-43](https://plane.raybello.com/voltpak/browse/MCORE-43/) (FDR-TAP).
Passed by `agent:gemini-fdr-tap` on 2026-12-17.

Exit criteria verified:
- All requirements (`FDR-TAP-R01`…`R08`) met by calculation (`tap_calcs_output.txt`) and parametric CAD (`tap_cad_output.txt`).
- Lean CAD exports (`FDR-TAP.step` 1.1 MB, `FDR-TAP.glb` 143 KB / 5,808 faces), 0 BRep inter-lane hits, 0 enclosure wall deviations (`30 mm` front, `45 mm` right), `40 mm` `CTS-SPN` clearance, and `SW-ORC` strict twin verified (`test_twin`, `e2e-smoke`, `tv1`).
- Unit BOM `$127.00` vs `$130.00` allocation (`$3.00` under), Carvera-first compliance (`9.06 h`, 0 FR4 on Carvera), and program roll-ups (`cost-allocations.md`, `carvera_rev1_results.md`) updated.
