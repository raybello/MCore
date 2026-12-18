---
gate: 03-review
status: passed
approved_by: raybello
date: 2026-12-17
evidence:
  - stations/feeder-station/units/up-camera/03-review/review.md
  - stations/feeder-station/units/up-camera/02-design/design.md
  - stations/feeder-station/units/up-camera/02-design/bom.csv
  - stations/feeder-station/units/up-camera/02-design/calcs/upc_calcs_output.txt
  - stations/feeder-station/units/up-camera/02-design/cad/upc_cad_output.txt
  - stations/feeder-station/units/up-camera/02-design/cad/export/FDR-UPC.step
  - stations/feeder-station/units/up-camera/02-design/cad/export/FDR-UPC.glb
---
# Gate 03-review · FDR-UPC

Plane: [MCORE-45](https://plane.raybello.com/voltpak/browse/MCORE-45/) (FDR-UPC).

Approved by PM under owner delegation (`raybello`, 2026-12-17):
- Q1–Q4 all approved as recorded in `03-review/review.md`.
- Rebased onto `MCORE-257` / `ADR-0024` (WET/CUR <-> PRS corner swap) and re-verified all clearances (`FDR-TRY 37.5 mm`, `FDR-TAP 45.0 mm`, `FRM-ENC right 32.5 mm` with 0 deviations, relocated `CUR-HOT` actuator `58.0 mm`, `ARM-WEE` slot 5 `40.0 mm` Y / `132.5 mm` X), optical stack (`4.929 µm/px`, `7.18 × 5.36 mm` FOV, `±0.192 mm` DOF, `±1.49 µm` XY / `±0.0265°` θ RSS), `590 nm` DR-11 illumination (`1.31 ms` exposure, `39.4 °C` peak), 7/7 `ARM-INT + PRS-T4N` poses (`54.2–69.2 mm` wall clr, `46.1–48.0°` joint margin), PE bond (`0.0267 Ω`), BOM (`$284.79 ≤ $285.00`), Carvera rules (`8.56 h`, 0 FR4), and lean GLB (`123.5 KB`, `4,896 faces`, `transits.json` hash `d9f13cdc002fb5d3`).
- Unit advances to `04-build` (M4 build stage; orders remain `draft` until owner sign-off).
