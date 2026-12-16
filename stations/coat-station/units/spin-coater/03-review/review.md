# CTS-SPN · Design review

| Field | Value |
|---|---|
| Unit | CTS-SPN, Plane: [MCORE-38](https://plane.raybello.com/voltpak/browse/MCORE-38/) (CTS-SPN) |
| Design commit | 3c099cb (`02-design/` as passed by the agent design gate), aligned to ADR-0021 (5 kg CTS budget, PR #49) in the next commit |
| Reviewers | Project Manager under owner delegation (gate signed `raybello`, owner item [MCORE-149](https://plane.raybello.com/voltpak/browse/MCORE-149/) approved by the Project Manager) |
| Agent pre-review | agent:claude-cts-spn, 2026-12-14. **This is not an approval.** |
| Date | 2026-12-14 |

## Agent pre-review findings

| # | Finding | Severity (H/M/L) | Resolution | Commit |
|---|---|---|---|---|
| P1 | The coater's own 60 mm paddle retreat brings the arm elbow to 12 mm of the WET arm-side wall (ARM-INT rule ≥ 20 mm). ARM-INT's own allocation (510, 775) goes 8.4 mm into the wall on the same straight-line path; its end-point check does not see path interferences. | H | **Closed** (Q1 not accepted, fixed): seat (535, 728, 125), heading 68°, retreat turned 4° toward +X → 20.5 mm along the whole path, every ARM-INT rule met; all 22 other hand-offs pass the end-point method (design §3, `calcs/cts_arm_check_output.txt`). ARM-INT intake for its own path check | this PR |
| P2 | Spin chucks lose the prealigned flat angle; the index gives ±15° (paddle-safe) but not the ±0.5° SW-VIS needs at the PRS. | M | Q2: re-prealign at WIO-PAL after the bake (SW-ORC flow) → **Closed: Q2 accepted** | 3c099cb |
| P3 | The bowl comes to 5 mm of the enclosure back inner face; ICD-01 1.5 asks ≥ 30 mm. The rule cannot be met by any Ø154 bowl in the 200 mm deep zone. | M | Q3: PGM-REQ amends ICD-01 1.5 for CTS → **Closed: Q3 accepted** | 3c099cb |
| P4 | The coater needs a 15 m³/h solvent exhaust that ICD-07 does not have; it takes 15–47 % of the FFU supply. | M | Q4: branch into WET-EXH through a second deck pass-through; FRM-ENC balance → **Closed: Q4 accepted** | 3c099cb |
| P5 | Several bought-part data are not verified: BLD-305S features and size (OI-1), motor rotor inertia and mass (OI-2), lip-seal friction and leak (OI-3), bearing ratings, belt rating, S1813 viscosity. | M | Large margins (torque 7.1×, vacuum 4.7×, dispense 1.8×) absorb them; each is checked at 04-build before the parts are machined | 3c099cb |
| P6 | The fragment containment number (2.3×) is a screening shear-plug estimate with an assumed PP shear strength and contact size. | M | Deliberate-break test at 6000 rpm with the lid closed in 05 (IEC 61010-1 7.7); 4 mm PC doors are the second barrier | 3c099cb |
| P7 | R05 (±3 % thickness) has no measuring method in the cell yet. | M | Q8: decide at 05 (reflectometer or lab measurement) → **Closed: Q8 accepted** | 3c099cb |
| P8 | The ICD-06/07 additions (V20, lock output, zero-speed AND, second signal connector) raise the IOB I/O count (open conflict G-17). | L | Q6: PGM-REQ folds them into ICD-06/07 with ELC-IOB → **Closed: Q6 accepted** | 3c099cb |

| P9 | WET spin-etch: ARM-INT's own 130 mm retreat drops to 9.5° joint margin (rule 10°) along its path, with or without the coater (the coater keeps 20.2 mm from it). | M | Not a CTS-SPN item: added to the ARM-INT intake (path check of every hand-off) | this PR |

## Decisions (Project Manager under owner delegation, 2026-12-14)

Design review **approved** once Q1 was fixed. The gate is signed `raybello` (owner delegation); the owner item
[MCORE-149](https://plane.raybello.com/voltpak/browse/MCORE-149/) is approved by the Project Manager and released.

| # | Question | Decision | Applied in |
|---|---|---|---|
| Q1 | Arm elbow 12 mm from the WET wall on the coater retreat; ARM-INT's allocation 8.4 mm into it | **Not accepted.** Restore ≥ 20 mm along the whole retreat path. **Fixed:** seat (535, 728, 125), heading 68°, 60 mm retreat turned 4° toward +X, then lift: 20.5 mm worst point, joint margin 15.0°, every ARM-INT rule met; every other station re-run with every body (22/22 end-point pass) | `02-design/calcs/cts_params.py`, `cts_arm_check.py` (+ output), CAD, `placements.yaml`, design §3, `img/q1_wet_clearance.png` |
| Q2 | Orientation after coat ±15° vs ±0.5° at the PRS | **Accepted:** re-prealign at WIO-PAL after the CUR-HOT bake | SW-ORC flow (carried to 04-build list) |
| Q3 | 5 mm to the enclosure back wall (ICD-01 1.5 asks 30) | **Accepted** as an ICD-01 change | PGM-REQ intake (ICD-01/03/06/07) |
| Q4 | 15 m³/h coater exhaust branch into WET-EXH, second pass-through, FRM-ENC balance | **Accepted** as an ICD-07 change | PGM-REQ intake |
| Q5 | No PRS fine step while the coater spins above 1000 rpm | **Accepted** | SW-ORC rule (04-build list) |
| Q6 | ICD-06/07: V20 lid valve, lock output, zero-speed AND, second CTS signal connector, V9/V10 on the WET rail, V8 hold-on-de-energise | **Accepted** as ICD-06/07 changes | PGM-REQ intake |
| Q7 | CTS approach height A = 20 mm | **Accepted** as an ICD-03 change (with heading 68°, 4° retreat turn) | PGM-REQ intake |
| Q8 | R05 thickness method decided at 05 | **Accepted** | 05-verification |
| Q9 | No spin-rinse-dry on the coater | **Accepted** | Plane item text |
| Q10 | PGM-BOM rolls up the ≈ $885 after quotes | **Accepted** | PGM-BOM |

## 04-build entry conditions
* OI-1 BLD-305S manual (hall, brake, speed-pulse, speed input, size); OI-2 motor rotor inertia and mass; OI-3 lip-seal
  friction and leak at 6000 rpm on the bench before the bowl goes on.
* JLCPCB CNC quote for the spindle shaft J01 (order by 2027-01-20, R11/CNY): an owner action when the build starts.
* Teach the coater hand-off at (535, 728, 125), heading 68°, retreat turned 4°; measure the elbow-to-WET-wall gap at
  the worst retreat point (model 20.5 mm) in 05.
* SW-ORC: re-prealign after the bake (Q2); no PRS fine step above 1000 rpm (Q5).

## Post-review change: layout E placement (2026-12-16, [MCORE-38](https://plane.raybello.com/voltpak/browse/MCORE-38/))

ADR-0023 (owner item 25, study [MCORE-247](https://plane.raybello.com/voltpak/browse/MCORE-247/)) moves the coater to the front strip. No part changes; the placement and the
hand-off do (placement PR, branch `MCORE-38-layout-e`).

| # | Change | Before | After | Evidence |
|---|---|---|---|---|
| E1 | Placement (placements.yaml) | spindle (535, 728), rotation 0 | **(528, 140), turned −90°**; base plate x 451–605, y 58–318; L1/L2/3 × M6 on rev B grid holes | ICD-01 §1.7 (in effect), study §4.2 |
| E2 | Hand-off (ICD-03 §3.4) | heading 68°, retreat turned 4° "toward +X" | **heading −22°**, the same approach in the coater frame; retreat turned 4° CCW in the coater frame | `config` = placements.yaml handoffs; SW-ORC `poses.py` |
| E3 | Strict twin, real ARM-WEE fork, no allowance | F9 self −1.37 (red), F11 riser contact, F3 7.4 / 10 | **self 6.5 / 5, fork → raised lid 11.2 / 10, fork → motor C01 3.6 / 3, other 22.5 / 20, structure 48.4 / 30, walls 50.4 / 30, joint margin 27.7°** | `00-program/layout/calcs/cts_spn_study/out/placement_E.json` |
| E4 | Deviations | – | base plate 28.0 mm to the front door (30), chemistry tray 82 mm to the arm axis (100): owner-accepted with conditions | ICD-01 §1.5; [MCORE-251](https://plane.raybello.com/voltpak/browse/MCORE-251/), [MCORE-252](https://plane.raybello.com/voltpak/browse/MCORE-252/) |
| E5 | Exhaust and harness | Ø40 at (515, 778), slot (400, 675) | Ø40 at **(578, 160)** hole-sawn at install, slot **(400, 150)** (FRM-BAS before ORD-017); hose +0.7 m Ø32 PP, **+$5** | study §4.2, §8 |

Decision: Project Manager under the owner's ADR-0023 acceptance; no lid-stroke change (F3 passes with the real fork).
