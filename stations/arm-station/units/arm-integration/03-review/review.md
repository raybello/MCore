# ARM-INT · Design review record

| | |
|---|---|
| Unit | ARM-INT, Plane: [MCORE-32](https://plane.raybello.com/voltpak/browse/MCORE-32/) (ARM-INT) |
| Reviewed | `02-design/` at the commit of the PR that opened this stage |
| Reviewer | the owner (gate 03-review is human-only) |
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

## Owner decisions

(to be filled by the owner)
