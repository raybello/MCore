# ARM-INT · Design review record

| | |
|---|---|
| Unit | ARM-INT, Plane: [MCORE-32](https://plane.raybello.com/voltpak/browse/MCORE-32/) (ARM-INT) |
| Reviewed | `02-design/` at the commit of the PR that opened this stage |
| Reviewer | the owner (raybello) and the Project Manager under owner delegation, 2026-12-14; owner review item [MCORE-129](https://plane.raybello.com/voltpak/browse/MCORE-129/) |
| PR | [#34](https://github.com/raybello/MCore/pull/34) |
| Agent pre-review | agent:claude-arm-int, 2026-12-14. **This is not an approval.** |

## Agent pre-review findings

| # | Finding | Severity | Resolution / status |
|---|---|---|---|
| P1 | The PRS-DCK design puts the ICD-04 plate over the dock ball-circle centre C. The B601-DM wrist hangs ~90 mm beside the flange, so every vertical descent onto C enters the PRS-OPT envelope by 22 mm (calcs B3). | high | Open question Q1: plate 60 mm in front of C (28 mm clearance). Needs PRS-DCK, ICD-02/04 and PRS-T1S (in build) to follow. |
| P2 | No position in the CTS zone works for the soft-bake hotplate (CTS-HOT) once the coater sits at x ≥ 510, which it must to keep the arm's elbow off the WET wall. | high | Q5: one hotplate (CUR-HOT) for soft bake and cure. This is a scope change for the owner. |
| P3 | The ICD-01 RCK zone cannot hold 6 cradles the arm can serve. | medium | Q3: 5 cradles at x 155–395, y 185–425 plus 1 in the back corridor (400, 605). |
| P4 | The WET sub-enclosure, if built to 600 mm at x 330, blocks the arm when it serves CTS and WET. | medium | Q4: arm-side wall at x ≤ 300 and ≤ 400 high. |
| P5 | J2 static torque in the most stretched pose (10.9 N·m) exceeds the ~9 N·m rated torque (UNVERIFIED). | medium | Q8: measure J2 current and temperature in 05; fallback is to move the station 30 mm closer. |
| P6 | The flange face position (53 mm on link6) and the M3 thread of interface F come from vendor CAD only. | low | Measure on receipt (04-build); ICD-04 4.2 carries UNVERIFIED until then. |
| P7 | The station boxes are allocations (ICD-01 heights) for every unit without a design. A unit that grows past its box can break a pose. | low | Each station unit re-runs `calcs/arm_calcs.py` with its own envelope in `calcs/scene.py` at its design gate. Stated in design §3. |
| P8 | The Cat 1 stop and the maintenance mode change SYS-016 and the SAF-HAZ safety functions. | medium | OI-1 to OI-3 for PGM-REQ, SAF-HAZ and ELC-PWR (requirements.md). ELC-PWR has to provide the delayed output. |

## Owner decisions (2026-12-14)

Design review **approved**. Q5 and Q7 are owner decisions; Q1–Q4, Q6 and Q8 are Project Manager decisions under owner delegation.

| # | Question | Decision | By | Applied in |
|---|---|---|---|---|
| Q1 | Docking tool ICD-04 plate over the dock C puts the wrist 22 mm into PRS-OPT | **Accepted:** every docking tool's ICD-04 plate is offset **60 mm toward −Y** from C (28 mm clearance). Closes P1. | PM | ICD-02 / ICD-04 by [PR #38](https://github.com/raybello/MCore/pull/38) (merged); PRS-T1S adapter bracket follows in PRS-T1S |
| Q2 | PRS optical axis on the deck | **Accepted: (790, 640).** | PM | `00-program/layout/placements.yaml`, ICD-01 by PR #38 |
| Q3 | RCK zone cannot hold 6 cradles | **Accepted:** rack at **x 155–395, y 185–435**, 6 cradles at 80 mm pitch, ≤ 120 mm high. Closes P3 (all 6 cradles in the zone; the back-corridor cradle of P3 is not needed). | PM | ICD-01 by PR #38 |
| Q4 | WET wall blocks the elbow | **Accepted:** WET arm-side wall at **x ≤ 300 mm, ≤ 400 mm** high. Closes P4. | PM | ICD-01 / ICD-10 by PR #38 |
| Q5 | No spot in the CTS zone for the soft-bake hotplate | **Owner decision: ONE hotplate.** CUR-HOT (rated 200 °C) does both soft bake and cure; **CTS-HOT is dropped** ([MCORE-39](https://plane.raybello.com/voltpak/browse/MCORE-39/) cancelled). Closes P2; R09 becomes 23/23 hand-offs (the failing CTS hotplate hand-off no longer exists). | **owner** | Scope change in [PR #49](https://github.com/raybello/MCore/pull/49) ([MCORE-61](https://plane.raybello.com/voltpak/browse/MCORE-61/), PGM-REQ): ADR-0021, plan.md v1.2 row 31 / decision 38, units.yaml, CUR-HOT R01–R09, ICDs, SAF-HAZ, mass and cost roll-ups |
| Q6 | Key switch and enabling device: ARM-INT or ELC-PWR BOM | **Accepted: ELC-PWR hardware and BOM.** ARM-INT keeps the specification (R12). | PM | ICD-09 §9.8 by PR #38 |
| Q7 | Buy the Seeed power discharge module? | **Owner decision: yes, with the first arm order.** Seeed 100050746 "Circuit Protection and Emergency Stop Switch Module for reBot Arm B601-DM", $59.90 excl. VAT ([Seeed datasheet](https://files.seeedstudio.com/Bazaar/product_pdf/100050746.pdf), updated 2026-11-11). ARM-INT bom C04 = master BOM **LL-23**. Its own e-stop button is a local arm stop, not the cell safety stop. | **owner** | `00-program/bom/master-bom.csv` LL-23, `00-program/bom/orders/ORD-001-seeed-rebot-arm.md` (still draft, subtotal $1,813.89), `00-program/bom/cost-rollup.md`, `00-program/bom/calcs/rollup.py`; owner arm-order item in Plane updated |
| Q8 | J2 static torque above the UNVERIFIED rated torque in the most stretched pose | **Accepted** for now. Measure J2 current and temperature in **05-verification**; fallback is to move the station 30 mm closer. Closes P5 for this gate. | PM | 05-verification test list (carried below) |

P6 (flange face and M3 thread from vendor CAD) and P7 (station boxes are allocations) stay as written: P6 is measured on receipt in 04-build, P7 is each station unit's re-run of `calcs/arm_calcs.py` at its design gate. P8 (OI-1…OI-3) is closed upstream: SYS-016 (arm Cat 1, development mode) by ADR-0019, SAF-HAZ SF-14 / IT-14 in the SAF-HAZ design, and the arm K5 ≤ 0.5 s delayed output plus key switch and enabling device in ICD-09 (PR #38).

## 04-build entry conditions

* Nothing is ordered, printed or milled by an agent. ORD-001 (arm + LL-23) stays `draft`; placing it is the owner's.
* On receipt: measure the flange face position and the interface-F M3 thread (P6) and record them in `04-build/`; ICD-04 4.2 drops UNVERIFIED after that.
* Riser (C01/P01/P02), park rest (P04), teach pin (P05) and DIN carrier (P06) are built from `02-design/cad/` as released here.
* 05-verification must include the J2 current/temperature check in the most stretched pose (Q8) and the Cat 1 stop distance (R12).

## Design change after the review: park pose and park cradle (2026-12-15)

Plane: [MCORE-240](https://plane.raybello.com/voltpak/browse/MCORE-240/) (ARM-INT). Owner direction 2026-12-15: the arm
parks resting on a fixed padded cradle, so removing power causes no motion; the riser, the pedestal and the cradle are
hard collision bodies for every moving body. Calcs: `02-design/calcs/park_cradle.py` (output
`park_cradle_output.txt`), exact check `02-design/cad/park_cradle_brep.py` (output `park_cradle_brep_output.txt`).
Design: `02-design/design.md` R06, §6.2. The old park [0, −75, −10, 70, 0, 0]° self-collides on the vendor meshes
(8 pairs) and the P04 rest did not carry J2; both are replaced.

| # | Item | Decision | By | Applied in |
|---|---|---|---|---|
| 24 | Cradle designed fit | The seat and the fixed final 15 mm leg are the cradle's designed fit, as a tool in its rack cradle: only the seating links link3 and link6 touch, only on their pad faces; every other path keeps 10 mm (ICD-03 own station) from the riser and the cradle. A designed-fit allowance owned by the cradle body in SW-ORC, not a named exclusion. | PM | `park_cradle.py` H, I; `park_cradle_brep.py` |
| 25 | Floor at the seat and on the final leg | **1.0 mm** for every non-contact link and tool by exact geometry (deviation from the 2.5 mm floor proposed first), with a 120° padded funnel lead-in where it fits. Final leg at 20 mm/s (Cat 1 stop 1.10 mm). The parked arm shows "seated (designed fit)". | **owner** | `park_cradle.py` (FLOOR 1.0); design §6.2 |
| 25a | Park pose refined | **[−147.5, −80, −30, −8, −8, −90]°** (J4/J5 −8 instead of 0). On the exact tool envelopes the ARM-ATC master, fork and docking tool overlap the flange-side half of link6 by 5–9 mm, so the link6 vee moved to the J5-side half; there, with J4/J5 = 0, the docking tool leaves **0.14 N·m on J4 unsupported**. At −8/−8 every joint is carried (LP residual 0.000 N·m). A refinement inside the accepted concept. | PM | `park_cradle.py` PARK |
| 26 | Power-off rule | Powered approach unchanged (item 25). In an uncontrolled power-off sag anywhere on the final leg, **link3 and link6 may touch any surface of their own cradle head**; every other pair keeps **1.0 mm** by exact geometry (other links against the heads and columns, tools, fork, wafer, cell bodies, arm self); the arm may come to rest friction-held off the seat. Therefore: each head is **one TPU 95A print** (no rigid core), every outer edge R2, M3 screw heads sunk ≥ 3 mm; the worst sag hit is stated with its TPU pressure; SW-ORC re-seats on power restore before any other move. | PM | `park_cradle.py` J; `arm_int_cad.py` (P08/P09 TPU); design §6.2; SW-ORC note in the PR |
| 27 | J4 housing counts as link3 at the link3 head (sag rule only) | The link4 part nearest the link3 head is its J4 housing, fixed to link3 up to the J4 turn. **Sag rule: link3, including the link4 J4 housing (a body of revolution fixed to link3), may touch the link3 TPU head.** J4 housing: link4 faces within 45 mm of the J4 axis that stay within 0.35 mm of the link4 surface over J4 park ±20° (measured rim runout 0.3 mm). Proof (exact mesh slices every 0.1 mm, rays every 0.25°, faces subdivided to 0.2 mm, 0.5° steps): 9 370 faces, 16.6 % of the link4 area, worst 0.335 mm. Stop rule: any sag that turns J4 more than ±10°. Rule 1 (powered) still applies to all of link4 (1.22 mm). | PM | `park_cradle.py` j4_hub(); `data/link4_j4_housing_faces.npy`; `img/park_cradle_j4_housing.png` |
| 28 | Link3 capture | The 0.9 mm "side drift" of the first leg estimate ran mostly along the link axis: across the vees the drift is 0.25 / 0.02 mm (link6 / link3) at the top of the leg and 0 at the seat (FK). The lateral error at contact is the 0.56 mm stack; the link3 vee captures 1.0 mm (margin +0.44); the link6 funnel captures 9.7 mm. The Cat 1 stop acts along the leg. Accepted. | PM | `park_cradle.py` I |
| 29 | Final leg and the cradle approach zone | The fixed final leg stays **15 mm** at 20 mm/s, designed-fit floor 1.0 mm. A 60 mm leg was tried and dropped: its power-off sag from 30 mm drives the link4 arm (outside the J4 housing) onto the link3 head (0.00 mm, 17.9° off the seat). The approach into the pre-seat is planned by SW-ORC after PR #77 with the cradle as a body, at **≥ 5 mm inside the cradle approach zone** (the volume within 60 mm of the pre-seat) and 10 mm everywhere else. The pre-seat itself clears the cradle by 11.7 mm. The power-off sag analysis covers the final 15 mm only. | PM | `park_cradle.py` APPROACH, APPROACH_ZONE; SW-ORC R37 text at the rebase |
| 30 | TPU for a sag hit | Material **BASF Ultrafuse TPU 95A** (BOM P08/P09). No TPU 95A filament datasheet gives a compressive or contact strength. Criterion: **peak hit strain ≤ 12.5 %** = half the ISO 815 test strain (25 %); Ultrafuse TPU 95A compression set 38 % (72 h, 23 °C), [TDS v1.0](https://cdn.shopify.com/s/files/1/0264/8791/4555/files/Ultrafuse_TPU_95A_TDS_EN_v1.0.pdf). Worst hit 221 mJ: with the real TPU depth under the flank contacts (38.1 mm to the column end) the strain is **6.0 %** (× 2.1), 1.6 MPa, 243 N. The first estimate (a 3 mm layer: 27.5 %, 7.2 MPa) is superseded. | PM | `park_cradle.py` J (STRAIN_MAX) |
| 31 | Power loss away from the cradle | Recorded as a general hazard (the B601-DM has no brakes): "a power loss during motion relies on the ELC-PWR delayed arm output (≤ 0.5 s) and the driver Cat 1 ramp; a free fall needs that output to fail; the cradle sag analysis covers the final 15 mm only." Not decided here: intake to SAF-HAZ [MCORE-243](https://plane.raybello.com/voltpak/browse/MCORE-243/) and to ELC-PWR / FW-MOT to confirm the Cat 1 ramp completes within the hold time [MCORE-244](https://plane.raybello.com/voltpak/browse/MCORE-244/). | PM | Plane intake |
| 32 | Cradle columns (PM review of PR #84) | C12 3/4 in 6061-T6 square tube, 1.65 mm wall (I 5 847 mm⁴), cantilevered from P07 on an M6 tie-rod (`calcs/arm_calcs.py` L; loads from `park_cradle.py`: the worst seat load over every equilibrium the friction allows, the worst first hit per head). (1) Static seat deflection under the worst lateral load: link3 column 0.344 mm (5.5 N, fork; the PM hand estimate 0.2 mm is corrected), link6 0.154 mm (4.4 N); a repeatable offset taught out at park; against the stack: link3 capture 1.0 − (0.56 + 0.34) = +0.10 mm, link4 → P08 3.41 − 0.34 = 3.07 mm ≥ 1.0. (2) Power-off hit, TPU in series with the column: link3 221 mJ → 106 N (261 N for a rigid column), root 31.5 N·m, 51 MPa (× 5.4 on 276 MPa); base plate 123 MPa (× 2.2, effective width 2b); deck bolt 1 343 N (× 6.7). link6 98 mJ → 83 N, root × 8.3, plate × 3.4, bolt × 10.5. (3) Column + head 108 Hz (link3) / 160 Hz (link6) vs the riser rocking mode 178 Hz (ratios 0.61 / 0.90, empty column while the arm works); parked, the coupled arm-on-column lateral mode is ≥ 23 Hz (lower bound): the driver drops holding torque once seated (the cradle carries every joint) and 05 adds a tap test. (4) Column-to-plate joint: 3 kN tie-rod preload holds to 28.6 N·m; at the link3 hit it opens, the rod carries 3 303 N (× 2.7 on M6 A2-70 yield; thread strip in P07 × 2.9); foot slip × 12. Every strength margin ≥ 2 (smallest × 2.2, base plate): no change. | agent (for PM review) | `calcs/arm_calcs.py` L, `calcs/data/cradle_columns.json` |
| Q9 | Cost | ARM-INT BOM $1,268 vs allocation $1,233 (+$35, the cradle stock and fixings). **PM accepted, reported to the owner**; rolled into `cost-allocations.md`. | PM | design §10 Q9 |

Results (exact geometry; tables in the outputs):

| Check | Result | Rule |
|---|---|---|
| Support, no tool / fork / docking tool | every joint carried, residual 0.000 N·m; largest pad force 13.5 N; TPU 0.45 MPa (× 2.2 on 1.0 MPa) | all joints |
| Seat and final leg (15 mm), all tool states | non-contact ≥ 1.22 mm on the sharp-edged prism (link4 → link3 head; 0.66 mm with the worst-case stack), **3.41 mm on the CAD** (R2 edges, exact BRep); self ≥ 17.7 mm; cell rules +18.2 mm; pre-seat ≥ 11.7 mm from the cradle | 1.0 mm (item 25) |
| Power-off sag: 0, 3, 6, 9, 12, 15 mm × 3 tool states × point-mass inertia; 0 and 3 mm × 3 + 6 mm no tool on the gear-dominated bound | every pair outside items 26/27 ≥ **2.75 mm** on the prism (rest of link4 → link3 head, 15 mm, no tool), **5.42 mm** exact BRep on the CAD; J4 turns ≤ 3.66°; on the seat the arm moves ≤ 0.11° | 1.0 mm; J4 ≤ ±10° |
| Worst sag hit | 221 mJ (docking tool, 15 mm; all of the potential energy, no losses), normal speed ≤ 841 mm/s; R30 into the TPU head, 38.1 mm of TPU to the column: 2.28 mm, 243 N, 1.6 MPa, **strain 6.0 %** | ≤ 12.5 % (item 30) |
| Cradle columns (item 32) | static seat deflection 0.34 / 0.15 mm (link3 / link6); hit 106 N, root × 5.4, base plate × 2.2, deck bolt × 6.7, tie-rod × 2.7; column + head 108 / 160 Hz, parked ≥ 23 Hz | margins ≥ 2 |
| Every other path (10 mm, ICD-03 own station; exact BRep) | CUR-HOT, WIO-CAS 1/3/5, WIO-PAL, WET-BNC, PRS-CHK, RCK:1–5, PRS-DCK ≥ 68.96 mm (RCK:4, docking tool → FRM-BAS pedestal); riser at the park and the pre-seat ≥ 111.6 mm. CTS-SPN touches the riser (F9, carried open; the CTS teach is unchanged) | 10 mm |
| Arm self / cell at the park | self ≥ 20.0 mm; cell +19.9 mm (fork tines → FRM-ENC walls); J1 margin 12.9° | 5 mm; ICD-03 |
| Envelope | radius 402 mm from the base axis (R06's 140 mm was the point model; the vendor meshes give 197 mm for the old park); top 673 mm, 120 mm under the FFU | 30 mm to the FFU |
