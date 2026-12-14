# PRC-RCP · Process recipes — Requirements

Seeded from plan.md on scaffold. This file is now the controlled copy for this unit.

PGM-REQ update 2026-12-14 ([MCORE-61](https://plane.raybello.com/voltpak/browse/MCORE-61/), catch-up #2): rows PRC-RCP-R07 copied from plan.md v1.2 (change log rows 18–47; this unit is still at the requirements stage).

#### 7.5.1 PRC-RCP · Process recipes — MCORE-58
| ID | Requirement | Target | Ver. |
|---|---|---|---|
| PRC-RCP-R01 | Coat | spin curve (thickness vs rpm) for the chosen resist; bake time/temp | T |
| PRC-RCP-R02 | Scribe | line width vs force and speed; chosen window gives SYS-004/005 | T |
| PRC-RCP-R03 | Etch | Au and Cr etch rate and over-etch; undercut ≤ 1 µm | T |
| PRC-RCP-R04 | Strip/clean | residue-free strip verified at 50× | T |
| PRC-RCP-R05 | Dispense/cure | dot size vs time/pressure; cured joint resistance ≤ 0.1 Ω (0402) and shear ≥ 5 N | T |
| PRC-RCP-R06 | Freeze | each recipe versioned, with DOE data and SPC limits, signed by the owner | I |
| PRC-RCP-R07 | Hotplate offsets | bake and cure recipes set the CUR-HOT plate setpoint + an offset for the wafer on 0.1 mm proximity pins (model: wafer 2.1 K below the plate at the soft bake, 2.6 K at the cure, 1.3 K spread over Ø100; CUR-HOT calcs), calibrated in 05 with a thermocouple bonded to a scrap wafer (CUR-HOT review Q5) | T |

## Dependencies

## Open questions
