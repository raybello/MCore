# ELC-PWR · Design review

| Field | Value |
|---|---|
| Design commit | see the PR (branch `MCORE-48-power-safety`) |
| Reviewers | owner raybello (Q1); Project Manager under owner delegation (Q2–Q9); agent pre-review by agent:claude-elc-pwr |
| Date | 2026-12-14 (pre-review and decisions) |

Plane: [MCORE-48](https://plane.raybello.com/voltpak/browse/MCORE-48/) (ELC-PWR). Gate passed 2026-12-14 (approved_by raybello: owner decision Q1, Project Manager Q2–Q9 under owner delegation).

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
| PL | SF-01/02/03/13/14 PL d (PFHd 3.4e-8 … 1.0e-7; SF-13 6.8e-8 with 2 diverse detectors) |
| Enclosure | 455 × 330 × 118 mm under the deck, 46.5 °C inside at a 30 °C room, 0 spacing violations, 0 interferences |
| Arm | smoke detector ≥ 127.6 mm, heat detector ≥ 165.7 mm, wet-side e-stop ≥ 92.3 mm on every path; park ≥ 253 mm |
| Mass / cost | 9.50 kg (cap 10 kg since owner Q1) / ≈ $2 955 (accepted $2 705 + $330 for PM Q3 − $80 for the SSR and bimetal, now CUR-HOT's) |

## Findings (agent pre-review)
| # | Finding | Severity (H/M/L) | Resolution | Commit |
|---|---|---|---|---|
| P1 | Unit mass 9.48 kg against the ADR-0017 ELC-1 cap of 5 kg. The cap counted PSUs, the relay and terminals, but no mains enclosure, contactors or operator devices | H | **Owner Q1: accepted.** Cap 10 kg (ADR-0017 amendment note 1); design 9.50 kg after Q3 and the CUR-HOT rebase (margin 0.50 kg, thin); cell roll-up 150.9–164.5 kg ≤ 170 | decisions commit |
| P2 | Cost ≈ $2 705 against this unit's $800 allocation; plan.md 9 "Electronics" $1 000–1 800 also holds the PCBs and the PC | H | **Owner Q1: accepted** for the prototype. plan.md 9 Electronics 3 445 – 3 985; one cell $13 271 – $15 697 vs SYS-022 $12 000 (incl. the CUR-HOT design BOMs, PR #53); ELC-PWR first in the MV cost-down study (MV.md). $330 added since by Q3 | decisions commit |
| P3 | SF-13 reaches PL c (one detector contact) against SAF-HAZ PLr d | M | **PM Q3: PL c not accepted.** Added B18 heat detector (diverse), 2-channel input I6/I20 with discrepancy monitoring on the new EF 8DI expansion, monthly test-button proof test: PFHd 6.8e-8, PL d (calc I); renders, CAD, arm check, BOM C24/C27/C28 updated | decisions commit |
| P4 | PE current at 240 V is 4.3 mA with the pump and FFU on the outlets (2.6 mA at 120 V) | M | **PM Q4: accepted** for the v1.0 US kit (2.6 mA at 120 V); CE-file action [MCORE-169](https://plane.raybello.com/voltpak/browse/MCORE-169/) (61010-1:2010+A1 6.3 limit; 5.2 marking + reinforced PE if mitigation fails) | decisions commit |
| P5 | ARM-INT §6.3 asks for Cat 0 on the enabling release; a brakeless arm falls | M | **PM Q2: accepted** (no brakes); ICD-09 / ARM-INT changes in MCORE-162/163 | – |
| P6 | Safety controller inputs 20 of 20 used | L | resolved by Q3: EF 8DI expansion fitted, 21 of 28 inputs used | decisions commit |
| P7 | Thin margins: R04 21 ms (assumed 1500 µF), K5 ≤ 500 ms 52 ms, ARM STOP 0 ms, inside 3.5 K, bimetal 5 K above 200 °C, arm fuse 1.89 × | M | each has a named test in 05 (design.md §10); datasheet values UNVERIFIED listed in §13 | – |
| P8 | The SF-13 detector is reachable by the arm in free jog (development mode); the wall keep-out does not cover it | M | intake [MCORE-168](https://plane.raybello.com/voltpak/browse/MCORE-168/) to ARM-INT: keep-out boxes around both detectors (+ 30 mm) | – |
| P9 | ICD-09 inconsistencies: WET valve rail 12 V (valves are 24 V), no ARM OFF request, enabling release category | L | PGM-REQ intake with the full §8 table | – |
| P10 | DR-10 vs mains appliance cords (vacuum pump, FFU) leaving the power enclosure | L | **PM Q5: accepted** | – |

## Decisions (2026-12-14)
| Q | Decided by | Decision | Applied |
|---|---|---|---|
| Q1 | **owner** | Accept the design for the prototype (≈ $2 705, 9.48 kg at review). ELC-PWR mass cap 5 → 10 kg; plan.md 9 Electronics and the cost and mass roll-ups updated; ELC-PWR first in the gate MV cost-down study | ADR-0017 amendment note 1; plan.md change log 32, decision 39, section 9; `00-program/bom/calcs/rollup.py` → `cost-rollup.md`; `00-program/requirements/calcs/mass_rollup.py` → `mass_rollup.md`; `00-program/gates/MV.md`; R20 |
| Q2 | Project Manager (owner delegation) | Accepted: Cat 1 on enabling-device release (no brakes) | design.md §3; intakes MCORE-162/163 |
| Q3 | Project Manager | **Not accepted:** SF-13 may not be waived to PL c. Reach PLr d with a second, diverse detector (heat + smoke), 2-channel input with discrepancy monitoring, monthly test-button check | B18 heat detector (BOM C27) + EF 8DI expansion (C28); calc I PFHd 6.8e-8 → PL d; CAD, renders, arm check (165.7 mm), diagrams |
| Q4 | Project Manager | Accepted for the v1.0 US kit (2.6 mA at 120 V). CE-file action to measure and mitigate at 240 V | intake [MCORE-169](https://plane.raybello.com/voltpak/browse/MCORE-169/); clause used: IEC 61010-1:2010+A1:2016 6.3 (3.5 mA), marking 5.2 (numbers to confirm against the purchased standard) |
| Q5 | Project Manager | Accepted: listed appliances on fused outlets | design.md §12 |
| Q6 | Project Manager | Accepted: heaters stay on WET PERMIT | design.md §3 |
| Q7 | Project Manager | Accepted: WET valve rail 24 V | ICD-09 intake MCORE-162 |
| Q8 | Project Manager | Accepted: PC on the 12 V rail | design.md §2 |
| Q9 | Project Manager | Accepted: bimetal 210 ± 5 °C | already in the merged CUR-HOT design (2 bimetals + SSR on the unit); ELC-PWR SSR1/B2 removed; MCORE-165 superseded |
| – | Project Manager | ARM-INT keep-out around the roof SF-13 detectors as an intake | [MCORE-168](https://plane.raybello.com/voltpak/browse/MCORE-168/) |

The Q3 fix costs $330 and 0.37 kg. Rebasing onto the merged CUR-HOT design (PR #53) removed the heater SSR and the
bimetal from ELC-PWR (CUR-HOT carries 2 bimetals and the SSR; −$80, −0.35 kg). Net: ≈ $2 955 and 9.50 kg (0.50 kg under
the new cap). Both go into the MV cost-down study; the owner's acceptance was given on the $2 705 / 9.48 kg figures and
is reported with the new numbers.

## Owner sign-off
| Reviewer | Date | Decision |
|---|---|---|
| raybello (owner) | 2026-12-14 | **Approved.** Q1 decided by the owner (prototype cost and mass accepted, ADR-0017 amendment note 1); Q2–Q9 decided by the Project Manager under owner delegation (Q3 not accepted as recommended: second, diverse SF-13 detector added, PL d). Gate passed; unit advances to build |
