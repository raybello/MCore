---
gate: 02-design
status: passed
approved_by: agent:gemini-fdr-upc
date: 2026-12-17
evidence:
  - stations/feeder-station/units/up-camera/02-design/design.md
  - stations/feeder-station/units/up-camera/02-design/bom.csv
  - stations/feeder-station/units/up-camera/02-design/calcs/upc_params.py
  - stations/feeder-station/units/up-camera/02-design/calcs/upc_calcs.py
  - stations/feeder-station/units/up-camera/02-design/calcs/upc_calcs_output.txt
  - stations/feeder-station/units/up-camera/02-design/cad/upc_cad.py
  - stations/feeder-station/units/up-camera/02-design/cad/upc_cad_output.txt
  - stations/feeder-station/units/up-camera/02-design/cad/export/FDR-UPC.step
  - stations/feeder-station/units/up-camera/02-design/cad/export/FDR-UPC.glb
  - stations/feeder-station/units/up-camera/02-design/img/fdr_upc_iso.png
  - stations/feeder-station/units/up-camera/02-design/img/fdr_upc_cutaway.png
  - stations/feeder-station/units/up-camera/02-design/img/fdr_upc_fdr_zone.png
  - stations/feeder-station/units/up-camera/02-design/img/fdr_upc_cell_context.png
  - 00-program/layout/placements.yaml
  - 00-program/layout/materials.yaml
  - 00-program/bom/cost-allocations.md
  - 00-program/bom/calcs/carvera_rev1_results.md
---
# Gate 02-design · FDR-UPC

Plane: [MCORE-45](https://plane.raybello.com/voltpak/browse/MCORE-45/) (FDR-UPC).

## Exit criteria verification
- All requirements (`FDR-UPC-R01`…`FDR-UPC-R08`) verified with sourced Python calculations (`upc_calcs_output.txt`) and BRep CAD (`upc_cad_output.txt`): `4.93 µm/px`, `7.18 × 5.36 mm` FOV, `±0.192 mm` DOF, `±1.49 µm` XY / `±0.0265°` θ (3σ), `590 nm` dual-zone LED (`1.31 ms` exposure, `35.6 °C` avg / `39.4 °C` cont. peak), `WD = 42.0 mm`, `7/7` `ARM-INT + PRS-T4N` poses PASS (`54.2–69.2 mm` wall clr, `46.1–48.0°` joint margin), `0.0267 Ω` PE bond, `737.5 g` mass, all clearances `≥ 30.0 mm` (zero wall deviations), `0` BRep collisions.
- Lean CAD exports (`FDR-UPC.step`, `FDR-UPC.glb` `123.5 KB` / `4,896 faces`), `placements.yaml`, `materials.yaml`, `test_twin.py`, and `transits.json` (`24cb3b1d48c323b2`) updated and verified on the strict twin.
- Carvera-first compliance (`AGENTS.md` §3b): `UPC-BAS` (`2.57 h`) and `UPC-HSG` (`5.99 h`, total `8.56 h` P14) on `mill-carvera` with `unit_cost_usd = 0.00` (stock in `UPC-STK`); `UPC-HOD`/`UPC-BEZ` on `print-ad5m` (ESD-PETG-CF); `UPC-LED` FR4 strictly on `jlcpcb` (zero FR4/fiberglass on Carvera).
- Cost vs allocation (`AGENTS.md` §4a): rev-1 BOM `$284.79` vs `$285.00` allocation (`$0.21` under), MV levers documented (`$152.79` toward `$149` target-scaled share); `allocations.py`, `rollup.py`, and `carvera_rev1.py` updated.
- Visuals (`AGENTS.md` §6a): 4 renders committed in `02-design/img/`.
