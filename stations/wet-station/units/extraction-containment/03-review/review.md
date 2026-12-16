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
| Containment | 846 / 846 / 1010 ml per stream (≥ 110 %); 3677 ml total |
| Mass in the cell | 6.13 kg (cap 7 kg) |
| Arm-side wall | x 285.0 (mechanism ≤ 304), 400.0 mm above the deck; CTS-SPN retreat 24.9 mm to the wall, 21.3 mm to the mechanism; paddle clears the opening by 22 mm each side |

## Findings (agent pre-review)
| # | Finding | Severity | Resolution | Commit |
|---|---|---|---|---|
| P1 | The only fan found that meets R02 as written costs $1,499 (Plastec P15SS4P033), above what plan section 9 implies for an inline fan | major (cost) | Owner decision Q3 (2026-12-14): site-supplied extraction to an MCore spec, prototype AC Infinity Cloudline PRO S4 with accepted risk (ADR-0022, design.md §15, calc N) | ADR-0022 commit |
| P2 | Aqueous stream (2 L) has no segregated containment in the WET zone | major | PM decision Q2: outside the cell in a bench-side PP tray (R17); in-cell containment 148 % (after the x 285 change) | Q2 commit |
| P3 | Without a shutter, R01 (5 Pa) and the cell's +2–5 Pa (FRM-ENC-R03) cannot both hold | major | Shutter added (R16); FFU high during hand-offs (allocation to FRM-ENC/SW-ORC) | design commit |
| P4 | Under-deck bottles were an unextracted solvent space next to the vacuum pump | major | Cabinet extracted by its own branch (R12, F-EXH-07) | design commit |
| P5 | Cabinet inner height check printed a false pass (112.3 vs 115 mm) | minor | Cabinet panels are 3.18 mm: inner 118.6 ≥ 117.5 mm; calc G2 now evaluates the check | review commit |
| P6 | Fan curve between the catalogue end points is assumed | minor | Sensitivity B2.7: −25 % pressure still gives 124 m³/h; measured at M3 commissioning | — |
| P7 | Leak sensor and bottle candidates are not yet chosen (UNVERIFIED rows in bom.csv) | minor | Part search in 04-build; polysulfone bodies excluded (acetone) | — |
| P10 | No buyable fan meets R02 as written under ~$400 (search: PR #50 comment 7711119482) | major (cost) | ADR-0022: R02 becomes a site interface; prototype Cloudline PRO S4 | ADR-0022 commit |
| P9 | The shutter mechanism at x 300–319 was 7.5 mm from the CTS-SPN retreat (rule 20), found after PR #51 merged | major | PM option (a): wall x 285, mechanism x 285–304, hand-off (195, 690): 21.3 mm (calc M); ARM-INT re-teaches the WET retreat (intake) | x285 commit |
| P8 | ICD changes needed: ICD-10 §10.4/10.5 (own back wall, collar sealing face, Ø50 branch protrusion), ICD-07 §7.1/7.6 (fan off the cell, −60 W) | minor | PGM-REQ PR after the review (not in this PR, AGENTS.md 3) | — |

## Project Manager decisions (owner delegation, 2026-12-14)
| Q | Decision | Applied |
|---|---|---|
| Q1 | ~~Yes: the shutter mechanism may sit at x 300–319 (≥ 136 mm arm clearance left)~~ **Corrected 2026-12-14 (PM):** that answer checked only the WET hand-off; the merged CTS-SPN retreat (PR #51) passes 7.5 mm from a mechanism at x 300–319 (rule 20). **Option (a):** wall x ≤ 285, mechanism x 285–304 (21.3 mm, 24.9 mm to the wall) | R07, design.md §14, calc M |
| Q2 | **Aqueous stream outside the cell**: DI supply and rinse waste in a bench-side PP tray with a bulkhead in the wet-side panel | new WET-EXH-R17; R03/R04 notes; design.md §6; calc G4/G5; bom.csv EXH-AQ-* |
| Q4 | **Accepted**: own back wall and left collar sealed to an FRM-ENC sealing face at x = 40; the ICD-10 change goes in the follow-up PGM-REQ PR | design.md §12; intake [MCORE-147](https://plane.raybello.com/voltpak/browse/MCORE-147/) |
| Q5 | **Accepted, hand-off moved by option (a)**: bowl outer Ø ≤ 157 mm at the **(195, 690)** hand-off (was 210); plenum slimmed to x 110 | allocation to WET-BNC, intake [MCORE-146](https://plane.raybello.com/voltpak/browse/MCORE-146/) |
| Q6 | **Accepted**: V20 and the shutter/level inputs go on the ELC-IOB expansion board (now 6 inputs with the R17 rinse-waste level) | intake [MCORE-148](https://plane.raybello.com/voltpak/browse/MCORE-148/) extended |
| Q3 | **Owner decision 2026-12-14:** (1) buyers supply their own fan or extraction system and MCore specifies it (WET-EXH-R02 → site interface, ADR-0022); (2) the prototype uses an AC Infinity Cloudline PRO S4 (~$90); the owner accepts the open points on its housing plastic and IP44 rating as a prototype risk, with mitigations: identify the plastic on receipt, an acetone coupon test or inspection after 50 solvent cycles, quarterly inspection and replace on any sign, 22.4 % LEL worst case kept. [MCORE-145](https://plane.raybello.com/voltpak/browse/MCORE-145/) cancelled | ADR-0022; R02; design.md §15; calc N; bom.csv EXH-FAN |

## Owner sign-off
| Reviewer | Date | Decision |
|---|---|---|
| raybello (owner) | 2026-12-14 | **Approved.** Q3 decided by the owner (ADR-0022, prototype fan risk accepted); Q1–Q6 approved by the Project Manager under owner delegation. Gate passed; unit advances to build |

## Note: WET hand-off heading 169° (2026-12-16, [MCORE-38](https://plane.raybello.com/voltpak/browse/MCORE-38/))

The real ARM-WEE fork neck passed 2.32 mm from the shutter (rule 3) at the WET-BNC heading 166°; WET-BNC re-teaches
169° (3.57 mm). No WET-EXH hardware change (shutter, stroke and opening unchanged). See WET-BNC review; intake [MCORE-254](https://plane.raybello.com/voltpak/browse/MCORE-254/).
