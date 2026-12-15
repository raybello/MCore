# ELC-IOB · Design review

| Field | Value |
|---|---|
| Design commit | see the PR (branch `MCORE-50-station-io-board`) |
| Reviewers | Project Manager under owner delegation: round 1 on 2026-12-15 (PR #70 comment 7726959585), Q1 and Q3 conditions met; `GATE.md` signed `raybello` (as PR #66). Owner: Q11 cost accepted 2026-12-15 ([MCORE-220](https://plane.raybello.com/voltpak/browse/MCORE-220/)). Agent pre-review by agent:claude-elc-iob (not an approval) |
| Date | 2026-12-15 (pre-review, PM review, gate) |

Plane: [MCORE-50](https://plane.raybello.com/voltpak/browse/MCORE-50/) (ELC-IOB). Gate **passed 2026-12-15** under the owner
delegation (approved_by raybello: Project Manager round 1 on PR #70); Q11 cost accepted by the owner (about $300 for rev 1, levers to the MV study).

## What to review
* `02-design/design.md`: §2 I/O census and conflicts C1–C9, §3 architecture and pin budget, §4 channel circuits,
  §5 hardware safety blocks HB1–HB8 and their place next to ELC-PWR, §6 power and fusing, §8 connector and harness
  plan, §10 IEC 61010-1, §11 Carvera, §12 cost, §14 questions, §17 the full census table.
* `02-design/calcs/io_census.yaml` (the I/O list) and its outputs; `iob_calcs_output.txt` (A–O).
* `02-design/cad/kicad/*.kicad_sch` (block-level skeleton), `cad/jlc/`, `cad/export/ELC-IOB.step`.
* Images in `02-design/img/`: `block_diagram.png`, `safety_logic.png`, `io_census.png`, `assembly.png`,
  `iob_main_board.png`, `iob_expansion_board.png`, `cell_context.png`.

## Key numbers
| Item | Value |
|---|---|
| Census | 146 signals, 140 live channels, 194 built, every type ≥ 20 % spare (DI24 50/66, DOLS 35/46, AIP 9/12 …) |
| Safety-chain inputs | 25 isolated (R08 ≥ 25), FAULT "on" at 0.23 mA LED current (≤ 2 mA), max input 2.37 mA |
| SF-08 trip | 208.1–211.0 °C (≤ 215 °C), latched, own PT100 |
| Solvent limits | overspeed trip 117–123 rpm (cap 100), dispense limiter 3.6–4.4 s (≤ 4.5), DI-flow timer 21.6–26.4 s (≥ 20) |
| Power | 46.2 W plausible on the control rail (+6.2 W over the ELC-PWR allocation); fuses 3.15 A ≤ 3.45 A limited-energy ceiling |
| Size, place | 282 × 190 × 71 mm at bench (255, 15, 0); 0 cell-report warnings; 0 interferences |
| Cost | **$300 vs $156** allocation (+$144), accepted by the owner for rev 1 (Q11) |

## Findings (agent pre-review)
| # | Finding | Severity (H/M/L) | Resolution | Commit |
|---|---|---|---|---|
| P1 | Cost $300 against a $156 allocation sized for R04/R05 | H | **Owner Q11: accepted** about $300 for rev 1 (MCORE-220); levers (5-set build, JLC basic parts, one board at the MV respin) in the MV study, `cost-allocations.md` | this PR |
| P2 | WET-BNC's hardware conductivity comparator cannot be built on the digital EZO-EC | M | **PM Q1 approved**: timer AND firmware EC; WET-BNC E1a/E1b re-run 0 failing of 3.49 M (also with the EC check removed), guarantee in WET-BNC design §4.2 | this PR |
| P3 | SF-08 independent sensor existed in no BOM | M | **PM Q2 approved**: IOB-C04; CUR-HOT probe hole MCORE-216 | this PR |
| P4 | A single spindle tach for the lid-lock zero speed lets one open sensor read "stopped" | M | HB2 uses spindle tach AND motor FG AND EN-off 0.5 s (calc C) | this PR |
| P5 | Limited-energy margin of the 3.15 A input fuses is 9 % (3.45 A ceiling at 29 V) | L | silk note "3.15 A T max"; spare fuses of that rating only | 04-build |
| P6 | Schematic is block level; ERC/DRC not run (no kicad-cli on the design workstation) | L | 04-build: transistor-level sheets, ERC/DRC, routed layout, real CPL | 04-build |
| P7 | Several source conflicts (C3–C9) need other units' changes | L | **PM Q3–Q10, Q12 approved**; intakes MCORE-215–219; arm FAULT strap listed as a known gap (design §5) | this PR |

## Review round 1 (Project Manager, PR #70 comment 7726959585, 2026-12-15)
| # | Finding / question | Decision | Resolution | Commit |
|---|---|---|---|---|
| Q1 | AQX reset with a digital EZO-EC | approved: hardware DI-flow timer (24 s, AQ open) AND firmware EC OK; condition: re-run the WET-BNC segregation check, record the hardware-only guarantee | WET-BNC calcs E1a 0/3,485,040 (power-up + rinsed start), E1b 0 with the EC check removed (timer ≥ 21.6 s vs 19 s, ×1.14; nominal ×1.26), E1c sensitivity 1152 if F1 were wrong; WET-BNC design §4.2 | this PR |
| Q2 | SF-08 own PT100 | approved | IOB-C04 on this BOM; MCORE-216 | – |
| Q3 | arm FAULT source | approved; condition: list the strapped input as a known gap | design §5 "Known gap" paragraph; MCORE-218 | this PR |
| Q4 | guard-unlock relays | approved: 2 + 1 spare | as designed | – |
| Q5 | B18 status contact | approved: to ELC-PWR | MCORE-217 | – |
| Q6 | button "S5" | approved: S12 | MCORE-215, MCORE-217 | – |
| Q7 | valve numbers | approved: V27, V28–V31 | MCORE-215 | – |
| Q8 | sensor owners | approved: stations keep theirs, S5 here, S6 1–5 V | MCORE-219 | – |
| Q9 | rack inputs | approved: 5 + 1 spare; close the 6/66 mA wording in MCORE-205 | MCORE-205 comment | – |
| Q10 | clone headers | approved: check the fit at bring-up | 04-build plan | – |
| Q11 | cost $300 vs $156 | **owner: accepted** about $300 for rev 1, levers to the MV study (2026-12-15) | MCORE-220 closed; overrun + MV candidate rows in `cost-allocations.md` | this PR |
| Q12 | F42 two feeds | approved | MCORE-217 | – |
| B1 | 04-build prerequisites (not gate blockers) | transistor-level sheets, ERC/DRC, routed layout, real CPL, LCSC matching; KiCad 9 install step with the shared disk check | 04-build/build-plan.md | this PR |
