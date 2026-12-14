# WIO-PAL · Wafer prealigner — Requirements

Seeded from plan.md on scaffold. This file is now the controlled copy for this unit.

PGM-REQ update 2026-12-14 ([MCORE-61](https://plane.raybello.com/voltpak/browse/MCORE-61/), catch-up #2): rows WIO-PAL-R05 copied from plan.md v1.2 (change log rows 18–47; this unit is still at the requirements stage).

#### 6.3.2 WIO-PAL · Prealigner — MCORE-37
| ID | Requirement | Target | Ver. |
|---|---|---|---|
| WIO-PAL-R01 | Spindle | Ø 60 mm vacuum chuck on NEMA 17 + MT6835 | I |
| WIO-PAL-R02 | Edge sensing | linear CCD (TSL1401 class) or through-beam sensor reads the edge over 360° | T |
| WIO-PAL-R03 | Output | centre offset ±0.1 mm, flat angle ±0.2°; wafer rotated flat-to-reference before pick | T |
| WIO-PAL-R04 | Cycle time | ≤ 20 s | T |
| WIO-PAL-R05 | Arm clearance | the arm's pick/place path at the prealigner, including a **90 mm** seat-sized retreat, keeps ≥ 20 mm from every other station (the CUR-HOT lid: 28.0 mm), checked along the whole path (ICD-03 §3.4; v1.2 row 37) | A |

## Dependencies

## Open questions
