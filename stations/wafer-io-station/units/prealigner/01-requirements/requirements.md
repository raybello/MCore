# WIO-PAL · Wafer prealigner — Requirements

Seeded from plan.md on scaffold. This file is now the controlled copy for this unit.

PGM-REQ update 2026-12-14 ([MCORE-61](https://plane.raybello.com/voltpak/browse/MCORE-61/), catch-up #2): rows WIO-PAL-R05 copied from plan.md v1.2 (change log rows 18–47; this unit is still at the requirements stage).

Refined 2026-12-14 by agent:claude-wio ([MCORE-37](https://plane.raybello.com/voltpak/browse/MCORE-37/)): R01–R05 are the plan.md v1.2
rows, unchanged. R06–R15 are added from ICD-03 (seat rules, orientation chain), PRS-CHK-R03 and ADR-0016 (flat from
the prealigner chain, ±0.5° at PRS), ARM-WEE (pad band, Q5/Q6, intake
[MCORE-188](https://plane.raybello.com/voltpak/browse/MCORE-188/)), CUR-HOT intake
[MCORE-160](https://plane.raybello.com/voltpak/browse/MCORE-160/), DR-04, DR-10, DR-11 and AGENTS.md 3b/4a. No plan.md target is weakened.

#### 6.3.2 WIO-PAL · Prealigner — MCORE-37
| ID | Requirement | Target | Ver. |
|---|---|---|---|
| WIO-PAL-R01 | Spindle | Ø 60 mm vacuum chuck on NEMA 17 + MT6835 | I |
| WIO-PAL-R02 | Edge sensing | linear CCD (TSL1401 class) or through-beam sensor reads the edge over 360° | T |
| WIO-PAL-R03 | Output | centre offset ±0.1 mm, flat angle ±0.2°; wafer rotated flat-to-reference before pick | T |
| WIO-PAL-R04 | Cycle time | ≤ 20 s | T |
| WIO-PAL-R05 | Arm clearance | the arm's pick/place path at the prealigner, including a **90 mm** seat-sized retreat, keeps ≥ 20 mm from every other station (the CUR-HOT lid: 28.0 mm), checked along the whole path (ICD-03 §3.4; v1.2 row 37) | A |
| WIO-PAL-R06 | Hand-off pose | chuck axis at bench (255, 120), Z_s = deck + 160; paddle heading −70°; ICD-03 §3.4 vertical approach A = 30; straight retreat at Z_s − 3 sized to the seat, then lift 30; recorded in `placements.yaml` `handoffs:` | A |
| WIO-PAL-R07 | Seat and paddle clearance | chuck Ø60 ≤ Ø80 (DR-04); every structure inside the paddle footprint ≥ 8 mm under the seat (ICD-03 §3.3); edge sensor and light outside the footprint; with the designed fork and the DR-03 errors (±1.5 mm, ±2°) the fork and wafer never touch the prealigner or the WIO-CAS carrier and its wafers (exact CAD distance > 0), nominal ≥ 1.0 mm (≥ 3 mm to WIO-CAS) | A |
| WIO-PAL-R08 | Orientation chain | flat toward +Y in Fp at the pick (ICD-03 §3.3), so the flat reaches the PRS chuck at deck +Y within **±0.5°** (PRS-CHK-R03, ADR-0016) after the arm and the CUR guides | A, T |
| WIO-PAL-R09 | Centre output | the measured centre offset (x, y in the deck frame) is returned on ICD-06 and applied by ARM-INT to the pick pose, so the wafer sits on the paddle within ±0.3 mm (ARM-WEE pad band, ±0.4 limit) | T |
| WIO-PAL-R10 | Sensing range | edges from r 44.5 to 52.5 mm in the sensor window: wafers up to ±2.0 mm off the chuck axis are measured; beyond that the unit returns `E_RANGE` and SW-ORC re-places the wafer | T |
| WIO-PAL-R11 | Light | edge-sensor light ≥ 800 nm (no light < 500 nm, DR-11) and none aimed at the wafer front surface | I |
| WIO-PAL-R12 | Vacuum | chuck holds ≥ 50 kPa below ambient through V7 / S6 (ICD-07 §7.5); the wafer does not slip at the scan acceleration with factor ≥ 3 | T, A |
| WIO-PAL-R13 | Safety (IEC/UL 61010-1) | ≤ 24 V everywhere (DR-10); chuck ≤ 60 rpm and the stepper torque-limited so a finger at the chuck is not trapped (cl. 7.3 moving parts); motor power from the MAIN motion rail (off with a door open, ICD-09); edges broken | A, I |
| WIO-PAL-R14 | Mass and envelope | ≤ 1.5 kg (WIO zone budget share with WIO-CAS, ICD-01 §1.3); ≥ 30 mm inside the enclosure inner faces; inside the WIO zone x ≤ 330 | I |
| WIO-PAL-R15 | Cost and route | BOM stated against the allocation in `00-program/bom/cost-allocations.md` (AGENTS.md 4a); made parts on Carvera (6061) per AGENTS.md 3b | A |

## Interfaces (each one references its ICD)
| Interface | ICD | What WIO-PAL provides / needs |
|---|---|---|
| Station ↔ deck | ICD-01 §1.3–1.5 | bolts to the WIO station base plate of WIO-CAS (WIO-CAS-M06, one type P mount) |
| Wafer hand-off | ICD-03 §3.3, §3.4 | Ø60 spindle seat, A = 30, heading −70°, retreat, output flat toward +Y in Fp |
| Device protocol | ICD-06 §6.2/6.3 | prealigner on a third v4 motion board (MCB-C): `align/run` → `{dx_mm, dy_mm, flat_deg, r_mm, ok}`, `align/state`; vacuum `valve/V7`, `ain/S6` on ELC-IOB |
| Utilities | ICD-07 §7.5 | vacuum V7 (prealigner) and sensor S6 (prealigner vacuum), −70 kPa(g) header |
| Power and safety signals | ICD-09 §9.1 | stepper power from the MAIN motion rail (MCB-C enable from the safety chain, as MCB-A/B) |

## Dependencies
* ARM-WEE ([MCORE-34](https://plane.raybello.com/voltpak/browse/MCORE-34/)): fork geometry and `ARM-WEE_handoff.step`; pad band ±0.4 mm.
* ARM-INT ([MCORE-32](https://plane.raybello.com/voltpak/browse/MCORE-32/)): taught pose, pick with the measured offset (`pick(offset=…)`), intake [MCORE-186](https://plane.raybello.com/voltpak/browse/MCORE-186/).
* PRS-CHK ([MCORE-25](https://plane.raybello.com/voltpak/browse/MCORE-25/)): flat at deck +Y within ±0.5° (R03, ADR-0016); CUR-HOT ([MCORE-42](https://plane.raybello.com/voltpak/browse/MCORE-42/)): guide on the flat keeps the orientation.
* ELC-MCB ([MCORE-49](https://plane.raybello.com/voltpak/browse/MCORE-49/)): a third v4 board (one of the 3 spare PCBs) as MCB-C, its spare ADC pin for the TSL1401; FW-MOT ([MCORE-52](https://plane.raybello.com/voltpak/browse/MCORE-52/)): the `align` commands.
* ELC-IOB ([MCORE-50](https://plane.raybello.com/voltpak/browse/MCORE-50/)): V7 and S6; FW-IO ([MCORE-53](https://plane.raybello.com/voltpak/browse/MCORE-53/)).
* SW-ORC ([MCORE-54](https://plane.raybello.com/voltpak/browse/MCORE-54/)) and SW-VIS ([MCORE-55](https://plane.raybello.com/voltpak/browse/MCORE-55/)): flat/offset fit code (pal_calcs B is the reference).
* WIO-CAS ([MCORE-36](https://plane.raybello.com/voltpak/browse/MCORE-36/)): base plate, neighbour clearance.

## Open questions
Raised in the design (`02-design/design.md` §12) with recommendations: Q6 position (255, 120) instead of (240, 120),
Q7 controller (third v4 board), Q8 retreat 70 instead of 90 (R05), Q9 ICD-06 `align/` paths.
