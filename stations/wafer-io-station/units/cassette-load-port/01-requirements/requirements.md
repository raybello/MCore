# WIO-CAS · Wafer cassette load port — Requirements

Seeded from plan.md on scaffold. This file is now the controlled copy for this unit.

PGM-REQ update 2026-12-14 ([MCORE-61](https://plane.raybello.com/voltpak/browse/MCORE-61/), catch-up #2): rows WIO-CAS-R05 copied from plan.md v1.2 (change log rows 18–47; this unit is still at the requirements stage).

Refined 2026-12-14 by agent:claude-wio ([MCORE-36](https://plane.raybello.com/voltpak/browse/MCORE-36/)): R01–R05 are the plan.md v1.2
rows, unchanged. R06–R14 are added from the inputs below (ARM-WEE design and intake
[MCORE-188](https://plane.raybello.com/voltpak/browse/MCORE-188/), CUR-HOT intake
[MCORE-160](https://plane.raybello.com/voltpak/browse/MCORE-160/), ICD-01, ICD-03, ADR-0019, AGENTS.md 3b/4a). No plan.md target
is weakened here. Where the design cannot meet a plan.md row as written (R01, R03), the design proposes a change
as an open question (design Q1, Q3); the row stays as written until PGM-REQ changes plan.md.

#### 6.3.1 WIO-CAS · Cassette load port — MCORE-36
| ID | Requirement | Target | Ver. |
|---|---|---|---|
| WIO-CAS-R01 | Cassette | standard 4-inch PP cassette, 25 slots (use 5 in MVP), horizontal wafers | I |
| WIO-CAS-R02 | Nest | printed kinematic nest (3-2-1), cassette seated detection | T |
| WIO-CAS-R03 | Mapping | slot mapping by reflective sensor swept by the arm; detects empty, present, cross-slotted | T |
| WIO-CAS-R04 | Access | loaded through the front door without reaching past the arm envelope | I |
| WIO-CAS-R05 | Arm clearance | the arm's pick/place path at the cassette, including a **110 mm** seat-sized retreat (or the seats raised by 20 mm), keeps ≥ 20 mm from every other station (the CUR-HOT lid: 23.1 mm), checked along the whole path (ICD-03 §3.4; v1.2 row 37) | A |
| WIO-CAS-R06 | Hand-off pose | every slot seat at bench (130, 120), Z_s = deck + 180, 190, 200, 210, 220 (slots 1–5); paddle heading −110°; horizontal slot entry at Z_s + 2 (ICD-03 §3.4 hover); straight retreat at Z_s − 3 of ≥ the length that takes the tine tips out of the stack (+ 10 mm), then lift; recorded in `00-program/layout/placements.yaml` `handoffs:` (ARM-WEE design Q5, [MCORE-188](https://plane.raybello.com/voltpak/browse/MCORE-188/)) | A |
| WIO-CAS-R07 | First-pick location | for SEMI M1 wafers 100 ± 0.5 mm: a wafer loaded by the operator sits with its centre within **±0.4 mm** of the slot pose corrected for the lot diameter (entered with the run, ±0.1 mm), flat toward the paddle tips (+Y in Fp) within ±10°, so every ARM-WEE pad land touches only r ≥ 47 (ICD-03 §3.1) and every vacuum slot stays ≥ 0.3 mm inside the wafer edge. The prealigner is downstream of every first pick (SW-ORC). (ARM-WEE Q6, [MCORE-188](https://plane.raybello.com/voltpak/browse/MCORE-188/); reworded per the PM review round 1 on Q5, PR #66: ±0.4 about the nominal pose cannot be met at SEMI ±0.5, cas_calcs F) | T |
| WIO-CAS-R08 | Paddle clearance in the stack | with the designed ARM-WEE fork and the DR-03 errors (±1.5 mm in x and y, ±2° yaw) the fork and the carried wafer never touch a carrier part or another wafer on the pick and place sequences (exact CAD distance > 0); nominal ≥ 1.0 mm; every structure inside the paddle footprint ≥ 8 mm under the seat (ICD-03 §3.3) | A |
| WIO-CAS-R09 | Envelope and mass | the unit stays ≥ 30 mm inside the enclosure inner faces (ICD-01 §1.5); WIO-CAS + WIO-PAL ≤ 5 kg (ICD-01 §1.3 WIO budget); height and zone per ICD-01 §1.3 or an approved zone change (design Q2); carrier lifted by the operator ≤ 1 kg with wafers | I, A |
| WIO-CAS-R10 | Operator loading | the carrier is placed on and lifted off the nest by hand through an open front door, without tools; the nest captures it from ±5 mm into the kinematic seat; the wafers are held in the carrier while it is carried (retaining bar) and the bar is parked on the nest before the arm may enter | D |
| WIO-CAS-R11 | Interlock inputs | carrier seated and retaining bar parked are 24 V inputs on ELC-IOB (ICD-06 `din/`); SW-ORC sends the arm into WIO-CAS only when both are true; the operator reaches the carrier only with the front doors unlocked (arm parked and powered off, ADR-0019, FRM-ENC-R02/R15) | T |
| WIO-CAS-R12 | Wafer contact and cleanliness | the wafer touches only PEEK (4 buttons in the r 47–50 edge band, 2 stops at its edge); no sliding wafer contact in the arm sequences; every part IPA-cleanable; carrier aluminium bonded to the nest/deck (ESD path ≤ 10⁹ Ω) | I |
| WIO-CAS-R13 | Safety (IEC/UL 61010-1) | no hazardous live parts (24 V inputs only, DR-10); no moving parts or stored energy in the unit; edges broken ≥ 0.3 mm; the carrier stays on the nest under the 61010-1 cl. 7 tip test (10° tilt); the structure carries a 30 N push (cl. 8.2.1) without losing the seat | A, I |
| WIO-CAS-R14 | Cost and route | BOM stated against the allocation in `00-program/bom/cost-allocations.md` (AGENTS.md 4a); made parts on Carvera (aluminium, PEEK) or AD5M (PETG nest) per AGENTS.md 3b | A |

## Interfaces (each one references its ICD)
| Interface | ICD | What WIO-CAS provides / needs |
|---|---|---|
| Station ↔ deck | ICD-01 §1.3–1.5 | one WIO station base plate (type P: 3 pads, L1/L2 on grid holes, ≤ 4 × M6) carrying WIO-CAS and WIO-PAL; WIO zone x 0–330, y 0–150, ≤ 200 high, ≤ 5 kg; ≥ 30 mm from the enclosure inner faces |
| Wafer hand-off | ICD-03 §3.1–3.5 | slot seats, heading, approach (slot entry), retreat; DR-03 capture; ≥ 8 mm proud under the paddle footprint; ICD-03 §3.5 open item 03-1 (pitch and slot use) |
| Device protocol | ICD-06 §6.3 | `din/wio_carrier_seated`, `din/wio_bar_parked` (new paths) |
| Utilities | ICD-07 | none (no vacuum, no air at WIO-CAS) |
| Power and safety signals | ICD-09 §9.6 | the two inputs are plain 24 V digital inputs, not safety inputs; operator access is guarded by the front-door guard lock (ADR-0019) |
| Enclosure | ICD-10, FRM-ENC-R02, R15 | front doors with guard locking; loading only with the arm parked |

## Dependencies
* ARM-WEE ([MCORE-34](https://plane.raybello.com/voltpak/browse/MCORE-34/)): fork geometry (tines |x| 43–53, tips +28, root y ≤ −44, 3.0 mm thick), `ARM-WEE_handoff.step`; vacuum sensor S5 (touch check of a slot, design §6).
* ARM-INT ([MCORE-32](https://plane.raybello.com/voltpak/browse/MCORE-32/)): taught poses (`config/poses.yaml`), the WIO paths of intake [MCORE-186](https://plane.raybello.com/voltpak/browse/MCORE-186/).
* CUR-HOT ([MCORE-42](https://plane.raybello.com/voltpak/browse/MCORE-42/)): the lid is the nearest other body on the retreat (intake [MCORE-160](https://plane.raybello.com/voltpak/browse/MCORE-160/)).
* ELC-IOB ([MCORE-50](https://plane.raybello.com/voltpak/browse/MCORE-50/)): 2 × 24 V digital inputs (expansion board, ELC-IOB-R09).
* FRM-ENC ([MCORE-47](https://plane.raybello.com/voltpak/browse/MCORE-47/)): front doors and guard locking; FRM-BAS ([MCORE-46](https://plane.raybello.com/voltpak/browse/MCORE-46/)): deck grid.
* WIO-PAL ([MCORE-37](https://plane.raybello.com/voltpak/browse/MCORE-37/)): shares the WIO base plate; first stop of every wafer.
* SW-ORC ([MCORE-54](https://plane.raybello.com/voltpak/browse/MCORE-54/)): slot list in `POST /runs`, slot state, touch check, interlock gating.
* PGM-BOM ([MCORE-62](https://plane.raybello.com/voltpak/browse/MCORE-62/)): wafer order spec (diameter tolerance, flat length).

## Open questions
Raised in the design (`02-design/design.md` §12). PM review round 1 on PR #66 (2026-12-14):
* Q1–Q4 and Q6–Q10 are approved as recommended. The plan.md and ICD changes go to PGM-REQ intake
  [MCORE-209](https://plane.raybello.com/voltpak/browse/MCORE-209/). The SW-ORC rules go to
  [MCORE-208](https://plane.raybello.com/voltpak/browse/MCORE-208/) and the MCB-C pins to
  [MCORE-207](https://plane.raybello.com/voltpak/browse/MCORE-207/).
* Q5 is not accepted: the design is for SEMI M1 100 ± 0.5 mm wafers. R07 is reworded above, and the design adds the
  lot-diameter feed-forward (design §4.3).
* Q11 (cost) is accepted by the owner for rev 1; the levers go into the MV study.
