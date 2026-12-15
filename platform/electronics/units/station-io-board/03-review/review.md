# ELC-IOB · Design review

| Field | Value |
|---|---|
| Design commit | see the PR (branch `MCORE-50-station-io-board`) |
| Reviewers | owner (Q11, cost); Project Manager under owner delegation (Q1–Q10, Q12); agent pre-review by agent:claude-elc-iob |
| Date | 2026-12-15 (agent pre-review) |

Plane: [MCORE-50](https://plane.raybello.com/voltpak/browse/MCORE-50/) (ELC-IOB). Gate **open**: the 03-review gate is
human only (`approved_by` from `00-program/people.yaml`).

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
| Cost | **$300 vs $156** allocation (+$144, Q11 owner) |

## Findings (agent pre-review)
| # | Finding | Severity (H/M/L) | Resolution | Commit |
|---|---|---|---|---|
| P1 | Cost $300 against a $156 allocation sized for R04/R05 | H | open: owner Q11, levers to ≈ $180 in the MV study | – |
| P2 | WET-BNC's hardware conductivity comparator cannot be built on the digital EZO-EC | M | recommendation Q1: hardware DI-flow timer AND firmware EC OK; PM to decide | – |
| P3 | SF-08 independent sensor existed in no BOM | M | IOB-C04 added; CUR-HOT intake for the probe hole (Q2) | – |
| P4 | A single spindle tach for the lid-lock zero speed lets one open sensor read "stopped" | M | HB2 uses spindle tach AND motor FG AND EN-off 0.5 s (calc C) | this PR |
| P5 | Limited-energy margin of the 3.15 A input fuses is 9 % (3.45 A ceiling at 29 V) | L | silk note "3.15 A T max"; spare fuses of that rating only | 04-build |
| P6 | Schematic is block level; ERC/DRC not run (no kicad-cli on the design workstation) | L | 04-build: transistor-level sheets, ERC/DRC, routed layout, real CPL | 04-build |
| P7 | Several source conflicts (C3–C9) need other units' changes | L | intakes filed (design.md §16) | – |
