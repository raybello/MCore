# PRS-T4N · Placement nozzle tool (vacuum + theta) — Requirements

Seeded from plan.md on scaffold. This file is now the controlled copy for this unit.

#### 6.1.10 PRS-T4N · Placement nozzle tool — MCORE-31
The arm picks with this tool (via the tool changer), shows the part to the up-camera, then sets the whole
tool into the PRS dock and releases it. The stage brings the pad site under the nozzle (22 mm offset)
and the fine stage lifts the wafer into the part.

| ID | Requirement | Target | Ver. |
|---|---|---|---|
| PRS-T4N-R01 | Nozzle | Juki-compatible nozzles (503/504/505 class) on a hollow-shaft NEMA 8 stepper; MT6835 on the shaft | I |
| PRS-T4N-R02 | θ | ±180°, resolution ≤ 0.01°, accuracy ±0.05° | T |
| PRS-T4N-R03 | Compliance / sense | 3–5 mm Z spring compliance with Hall-sensed contact; placement force 0.1–1.0 N | T |
| PRS-T4N-R04 | Vacuum | vacuum and blow-off via utility port; vacuum sensor confirms pick and release within 50 ms | T |
| PRS-T4N-R05 | Interfaces | both the arm tool-changer plate (ICD-04) and the PRS dock balls (ICD-02) on one body; ≤ 250 g | I |
| PRS-T4N-R06 | Offset calibration | nozzle axis to optical axis measured to ≤ 2 µm after each docking (test touch on target) | T |

## Dependencies

## Open questions
