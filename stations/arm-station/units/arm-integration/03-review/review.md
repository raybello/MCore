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
