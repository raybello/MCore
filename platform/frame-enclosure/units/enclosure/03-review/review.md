# FRM-ENC · Design review record

Plane: [MCORE-47](https://plane.raybello.com/voltpak/browse/MCORE-47/) (FRM-ENC). Reviewer: **Project Manager / owner
(pending)**; agent pre-review by agent:claude-frm-enc on 2026-12-14. Reviewed: `02-design/` on branch
`MCORE-47-enclosure` (commit in the PR). Gate `GATE.md` stays `open` until a human signs. ICD-10 (draft) is signed by
the owner with this review.

## What to review
* `02-design/design.md`: concept §1, layout §2, frame interface §3, air §4, doors and interlocks §5, thermal partition
  §6, mass §9, strength/fragments/fire §10, noise §11, arm clearance §12, compliance table §12b, questions §13,
  allocations §14, IEC/UL 61010-1 §15. `bom.csv`.
* `02-design/calcs/enc_calcs_output.txt` (A–L), `enc_arm_check_output.txt` (R), `02-design/cad/enc_cad_output.txt`.
* Images in `02-design/img/`: `cutaway_context.png`, `assembly.png`, `door_swing.gif`, `wet_door_swing.gif`,
  `arm_clearance.png`, `air_balance.png`, `cell_context.png`.

## Key numbers
| Item | Value |
|---|---|
| Envelope | x 0.5–996, y 0.5–846; top 1082 (1092 with the feet up, ≤ 1100, margin 8 mm) |
| Inner faces / roof | x 30 / 970, y 30 / 820; roof 793.8 mm above the deck |
| Arm (23 paths) | 0 failures; min 49.0 mm to an enclosure part (rule 20), 48.4 mm to a wall (rule 30); roof 86 mm |
| Air | Δp loop holds +3.5 Pa at 0.17–0.31 m/s for leakage × 0.5–3; ≥ +2 Pa up to × 4.55; shutter open +0.50 Pa at FFU high |
| Deck holes | must be taped (open: 142 m³/h at 3.5 Pa > FFU 100 m³/h) |
| Thermal (R08) | worst side-to-side 0.78 K / 10 min ≤ 0.89 (margin 1.14) |
| Noise (R09) | 58.7 dBA allocation ≤ 60 (margin 1.3 dB); pump ≤ 59 dBA at source |
| Fragments (R12) | factor 3.2 (CTS 6000 rpm half wafer 2.37 J vs 7.7 J) |
| Mass | 25.89 kg vs 23.8 allocation (+2.09); FFU 2.37 ≤ 3.5; cell high 166.6 ≤ 170 |
| Cost | FRM-ENC $2,033 vs its $2,066 allocation (PR #55); frame + enclosure $3,596 vs the plan §9 line $0.9–1.6k |

## Findings (agent pre-review)
| # | Finding | Severity | Resolution | Commit |
|---|---|---|---|---|
| P1 | Mass 25.9 kg exceeds the 23.8 kg roll-up allocation (R11): cage 9.6 vs 8.4, hardware/locks/canopy 4.1 vs 2.0. SYS-024 still met (cell high 164.5 → 166.6 ≤ 170, margin 3.4 kg) | major | Q1 to the PM: raise the allocation to 26.0 kg (recommended) or cut (4 mm cut-to-size PC −0.6, drop back-lower solid −0.7, partial skirt −0.4) | open |
| P2 | Frame + enclosure $3,596 overruns the plan §9 line ($0.9–1.6k) by $2.0–2.7k; FRM-ENC alone is within its PR #55 allocation ($2,033 vs $2,066) | major (cost) | Q3 to the owner ([YOU] item MCORE-170); guard locks moved from AZM40 ($768) to PSENmlock mini ($340), saving $856 | open |
| P3 | Two-wall walls deflect ≈ 17 mm under the 61010-1 8.2.1 30 N push: they are no mechanical guard | minor | accepted by design: they guard no hazard (arm ≥ 48 mm inside, calc R; doors are solid PC); SAF-HAZ to confirm the reading in the compliance path | open |
| P4 | A full-height thermal wall at x 620 is impossible (arm crosses z 223–674, y 197–498); R08 met by canopy + vent + FFU position with a thin margin | minor | design §6; Q8 accepts and measures at M3; fallback downstand around the FFU | open |
| P5 | HDPE wet sealing frame is 10 mm from the CUR housing back-left corner | minor | CUR-HOT to confirm its outer skin ≤ 60 °C there, else a 5052 heat shield strip on the frame | open |
| P6 | Wet-door sensor risk time not known (SF-03 needs ≤ 30 ms) | minor | Q4: choose on a stated risk time, or guard-lock the wet door | open |
| P7 | Two-wall UL 94 rating not found (F-03) | minor | Q7: buy only a grade with a UL 94 file; fallback solid PC roof or FR-core ACM | open |
| P8 | Band-bolt head fit in the 2020 slot cavity unverified (Ø10.5 in ≈ 11 mm) | minor | check on the chosen profile at order; fallback cast foot plates (+0.4 kg) | open |
| P9 | SYS-013 depends on the room temperature (FFU passes it through) | minor | Q6: site requirement in the install guide via PGM-REQ | open |
| P11 | PSENmlock mini dimensions, lock principle (power-to-unlock or bistable), auxiliary release and risk time not confirmed | minor | confirm from the Pilz data sheet at order; envelope 119.5 × 40 × 20 kept in the arm check (49 mm margin) | open |
| P10 | ICD-10 needs the as-designed values (inner faces, roof 793.8, sealing face at x 40, tape, skirt, canopy) | minor | follow-up PGM-REQ PR ([MCORE-61](https://plane.raybello.com/voltpak/browse/MCORE-61/)); the ARM-INT allocation is replaced by the measured faces | open |
| P12 | ELC-PWR (merged after this branch started) puts its S2 e-stop box into the wet-door jamb post and its B18 heat detector into the CUR canopy over the relief vent | major | Q9 (box to y 470–530) and Q10 (B18 to (275, 485)); both in calc R; Q11: FFU is 24 V, not on the XS2 C13 outlet | open |

## Questions for the reviewer
Q1–Q11 in `02-design/design.md` §13, each with a recommendation. Q3 (cost) is the owner's; the rest are the Project
Manager's.

## Decisions
(to be filled at the review)
