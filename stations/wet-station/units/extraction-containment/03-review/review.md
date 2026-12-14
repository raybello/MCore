# WET-EXH · Design review record

Plane: [MCORE-41](https://plane.raybello.com/voltpak/browse/MCORE-41/) (WET-EXH). Reviewer: **owner (pending)**; agent
pre-review by agent:claude-wet-exh on 2026-12-14. Reviewed: `02-design/` on branch `MCORE-41-extraction-containment`
(commit in the PR). Gate `GATE.md` stays `open` until the owner signs.

## What to review
* `02-design/design.md` (concept table §1, air results §3, airflow proving §4, LEL margin §5, containment §6, strength §8,
  IEC/UL 61010-1 table §9, open questions §12), `fmea.md`, `bom.csv`.
* `02-design/calcs/exh_calcs_output.txt` (sections A–L) and `02-design/cad/exh_cad_output.txt`.
* Images in `02-design/img/`: `cutaway_context.png`, `assembly.png`, `shutter_travel.gif`, `handoff.gif`, `cell_context.png`.

## Key numbers
| Item | Value |
|---|---|
| Extraction | 145–151 m³/h in 12 states (R02 ≥ 120) |
| Sub-enclosure below the cell, shutter closed | ≥ 12.7 Pa (R01 ≥ 5) |
| Face velocity, shutter open | ≥ 1.37 m/s (R01 ≥ 0.4) |
| LEL, worst modelled spill | 15.2 % operating, 22.4 % at the 100 m³/h switch trip (R06 ≤ 25); 4.5× below the LEL at the trip |
| Airflow switch | Dwyer 1910-00 on an Ø80 orifice, trip 31.7 Pa = 100 m³/h; limit flow for 25 % LEL is 90 m³/h |
| Purge | 30 s = ≥ 30 volume changes |
| Containment | 846 / 846 / 1010 ml per stream (≥ 110 %); 3767 ml total |
| Mass in the cell | 6.21 kg (cap 7 kg) |
| Arm-side wall | x 300.0, 400.0 mm above the deck; paddle clears the opening by 22 mm each side |

## Findings (agent pre-review)
| # | Finding | Severity | Resolution | Commit |
|---|---|---|---|---|
| P1 | The only fan found that meets R02 as written costs $1,499 (Plastec P15SS4P033), above what plan section 9 implies for an inline fan | major (cost) | Owner decision Q3 ([YOU] item); design holds with the Plastec; alternatives listed in design.md §12 | — |
| P2 | Aqueous stream (2 L) has no segregated containment in the WET zone | major | Q2 recommendation: outside the cell in a bench-side PP tray; total containment then 152 % | — |
| P3 | Without a shutter, R01 (5 Pa) and the cell's +2–5 Pa (FRM-ENC-R03) cannot both hold | major | Shutter added (R16); FFU high during hand-offs (allocation to FRM-ENC/SW-ORC) | design commit |
| P4 | Under-deck bottles were an unextracted solvent space next to the vacuum pump | major | Cabinet extracted by its own branch (R12, F-EXH-07) | design commit |
| P5 | Cabinet inner height check printed a false pass (112.3 vs 115 mm) | minor | Cabinet panels are 3.18 mm: inner 118.6 ≥ 117.5 mm; calc G2 now evaluates the check | review commit |
| P6 | Fan curve between the catalogue end points is assumed | minor | Sensitivity B2.7: −25 % pressure still gives 124 m³/h; measured at M3 commissioning | — |
| P7 | Leak sensor and bottle candidates are not yet chosen (UNVERIFIED rows in bom.csv) | minor | Part search in 04-build; polysulfone bodies excluded (acetone) | — |
| P8 | ICD changes needed: ICD-10 §10.4/10.5 (own back wall, collar sealing face, Ø50 branch protrusion), ICD-07 §7.1/7.6 (fan off the cell, −60 W) | minor | PGM-REQ PR after the review (not in this PR, AGENTS.md 3) | — |

## Owner sign-off
| Reviewer | Date | Decision |
|---|---|---|
| | | |
