# ELC-PWR · Design review

| Field | Value |
|---|---|
| Design commit | see the PR (branch `MCORE-48-power-safety`) |
| Reviewers | owner (pending); agent pre-review by agent:claude-elc-pwr |
| Date | 2026-12-14 (pre-review) |

Plane: [MCORE-48](https://plane.raybello.com/voltpak/browse/MCORE-48/) (ELC-PWR). `GATE.md` stays `open` until the owner signs.

## What to review
* `02-design/design.md`:
  * §1 concept table, §2 rails, §3 safety logic and PL table, §4 stop timing;
  * §5 requirement by requirement, §6 enclosure, §7 arm interface;
  * §8 ICD-09 items, §9 61010-1 map, §10 thin margins, §12 questions.
* `02-design/bom.csv`.
* `02-design/calcs/pwr_calcs_output.txt` (A–M, flags at the end) and `pwr_arm_check_output.txt` (N).
* `02-design/cad/pwr_cad_output.txt` (interference and mains-spacing tables).
* Images in `02-design/img/`: `block_diagram.png`, `safety_wiring.png`, `stop_timing.png`, `enclosure_open.png`,
  `assembly.png`, `cell_context.png`, `service_slide.gif`, `arm_clearance.png`.

## Key numbers
| Item | Value |
|---|---|
| Plausible peak AC | 1026 W; worst 1201 W; 1478 W with the unused heater reserve (≤ 1500) |
| Motion rail < 2.4 V / heaters off / ARM STOP | 79 ms / 44 ms / 20 ms (≤ 100 ms) |
| K5 (arm) open | 403–448 ms (≥ 300 ms stop + 100 ms, ≤ 500 ms) |
| SAFETY-OK | 4 × 50 mA PTC branches from K1 + K2 aux, ≥ 32 mA |
| PL | SF-01/02/03/14 PL d (PFHd 3.4e-8 … 1.0e-7); SF-13 PL c (PLr d) |
| Enclosure | 455 × 330 × 118 mm under the deck, 46.5 °C inside at a 30 °C room, 0 spacing violations, 0 interferences |
| Arm | detector ≥ 127.6 mm, wet-side e-stop ≥ 92.3 mm on every path; park ≥ 253 mm |
| Mass / cost | 9.48 kg (cap 5 kg) / ≈ $2 705 |

## Findings (agent pre-review)
| # | Finding | Severity (H/M/L) | Resolution | Commit |
|---|---|---|---|---|
| P1 | Unit mass 9.48 kg against the ADR-0017 ELC-1 cap of 5 kg. The cap counted PSUs, the relay and terminals, but no mains enclosure, contactors or operator devices | H | Q1 to the owner: ADR-0017 amendment to 10 kg (roll-up high end 166.2 kg ≤ 170) | design commit |
| P2 | Cost ≈ $2 705 against this unit's $800 allocation; plan.md 9 "Electronics" $1 000–1 800 also holds the PCBs and the PC | H | Q1 to the owner: accept and raise "Electronics" by $1 500, or cut functions. Discrete relays do not save money (design.md §1) | design commit |
| P3 | SF-13 reaches PL c (one detector contact) against SAF-HAZ PLr d | M | Q3: accept PL c with a monthly test, or add a second detector + input expansion | – |
| P4 | PE current at 240 V is 4.3 mA with the pump and FFU on the outlets (2.6 mA at 120 V) | M | Q4: accept for the v1.0 US kit; measure and decide for the CE file | – |
| P5 | ARM-INT §6.3 asks for Cat 0 on the enabling release; a brakeless arm falls | M | Q2: Cat 1 on the same SO2 off-delay; ICD-09 and ARM-INT §6.3 change via intake | – |
| P6 | Safety controller inputs 20 of 20 used | L | any added safety input needs a PNOZ m EF 8DI-class expansion (~$300, UNVERIFIED) | – |
| P7 | Thin margins: R04 21 ms (assumed 1500 µF), K5 ≤ 500 ms 52 ms, ARM STOP 0 ms, inside 3.5 K, bimetal 5 K above 200 °C, arm fuse 1.89 × | M | each has a named test in 05 (design.md §10); datasheet values UNVERIFIED listed in §13 | – |
| P8 | The SF-13 detector is reachable by the arm in free jog (development mode); the wall keep-out does not cover it | M | intake to ARM-INT: keep-out box (detector + 30 mm) in `safety.py` | – |
| P9 | ICD-09 inconsistencies: WET valve rail 12 V (valves are 24 V), no ARM OFF request, enabling release category | L | PGM-REQ intake with the full §8 table | – |
| P10 | DR-10 vs mains appliance cords (vacuum pump, FFU) leaving the power enclosure | L | Q5: listed appliances on fused outlets allowed; FRM-ENC may choose a 24 V FFU | – |

## Open questions (design.md §12)
| Q | Owner of the answer | Recommendation |
|---|---|---|
| Q1 | owner (cost, ADR-0017 cap) | accept: ADR-0017 ELC-PWR cap 10 kg; plan.md 9 Electronics +$1 500 |
| Q2 | Project Manager | Cat 1 on the enabling release |
| Q3 | Project Manager | accept PL c for SF-13 + monthly detector test (SAF-HAZ SOP) |
| Q4 | Project Manager | accept for v1.0 (120 V); measure for CE |
| Q5 | Project Manager | allow listed appliance cords on fused outlets |
| Q6 | Project Manager | keep heaters on WET PERMIT |
| Q7 | Project Manager | WET valve rail 24 V |
| Q8 | Project Manager | PC on the 12 V rail |
| Q9 | Project Manager | bimetal 210 ± 5 °C satisfies the 215 °C cutoff |

## Owner sign-off
| Reviewer | Date | Decision |
|---|---|---|
| | | |
