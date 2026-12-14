# WET-BNC · Spin-etch processor — Requirements

Seeded from plan.md on scaffold. This file is now the controlled copy for this unit.

PGM-REQ update 2026-12-14 ([MCORE-61](https://plane.raybello.com/voltpak/browse/MCORE-61/), catch-up #2): rows WET-BNC-R07(upd), WET-BNC-R08, WET-BNC-R09 copied from plan.md v1.2 (change log rows 18–47; this unit is still at the requirements stage).

#### 6.5.1 WET-BNC · Spin-etch processor — MCORE-40
| ID | Requirement | Target | Ver. |
|---|---|---|---|
| WET-BNC-R01 | Chemistries | Au etch (KI/I₂, e.g. Transene TFA), Cr etch (ceric ammonium nitrate), resist strip (acetone then IPA), DI water | I |
| WET-BNC-R02 | Delivery | 4 dispense lines from sealed bottles via chemical-resistant solenoid valves + pressure-pot (N₂/air ≤ 0.5 bar); puddle volume 3–5 ml ±10 % | T |
| WET-BNC-R03 | Spin | 0–3000 rpm, PP/PTFE chuck Ø 60 mm, PVDF/PP bowl; drain diverter routes each chemistry to its waste bottle | T |
| WET-BNC-R04 | Rinse / dry | DI spray rinse to ≥ 1 MΩ·cm effluent (conductivity cell in drain), N₂/air knife spin-dry | T |
| WET-BNC-R05 | Etch control | etch-end detected by camera reflectance (Au → Cr colour change) or timed ±5 % | T |
| WET-BNC-R06 | Materials | all wetted parts per DR-05 | I |
| WET-BNC-R07 | Interlocks | no dispense unless lid closed, extraction airflow proven (hardware WET PERMIT, ELC-PWR-R03), leak sensor dry, waste bottle not full; after airflow loss, ≥ 30 s purge before spin motor or dispense re-enable (calc D5) | T |
| WET-BNC-R08 | Ignition sources | spin motor and ESC outside the bowl/exhaust vapour space or in a sealed housing; no heater in the wet sub-enclosure (a closed 5 ml acetone puddle exceeds the LEL, PR #1 C10) | I |
| WET-BNC-R09 | WET-EXH interfaces | bowl outer Ø ≤ 157 mm centred on the arm hand-off **(195, 690)**; bowl exhaust Ø50 hose to the WET-EXH plenum port at (118, 690, deck + 120), ≤ 30 m³/h (plenum suction ≈ 20–50 Pa); supply bottles (oxidiser, iodide, acetone, IPA, 250 ml each) in the under-deck cabinet drawers with their waste bottles, low-form ≤ 95 mm tall, keyed and colour-coded caps, one drain line per stream through the pass-through (150, 575); nothing powered inside the sub-enclosure except sealed ≤ 24 V sensors (WET-EXH-R10); DI supply and rinse waste outside the cell (WET-EXH-R17) (v1.2 row 47) | I |

## Dependencies

## Open questions
