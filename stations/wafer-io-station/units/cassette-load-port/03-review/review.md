# WIO-CAS · Design review

| | |
|---|---|
| Unit | WIO-CAS, Plane [MCORE-36](https://plane.raybello.com/voltpak/browse/MCORE-36/) |
| Reviewed | `02-design/` at the PR head (requirements R01–R14, design.md, calcs, CAD, BOM) |
| Reviewer | **open: the Project Manager (owner delegation) or the owner signs `GATE.md`** |
| Agent pre-review | agent:claude-wio, 2026-12-14 (below); not an approval |

## Agent pre-review (findings the reviewer should check first)

| # | Finding | Severity | Resolution / question |
|---|---|---|---|
| P1 | R01 (standard 25-slot PP cassette) cannot be met with the DR-04 fork; the design is a custom 5-slot carrier | major (requirement change) | Q1: change R01 through PGM-REQ; option (b) second narrow fork kept for v1.1 |
| P2 | WIO zone exceeded: carrier front y 178.7 (zone ≤ 150), top deck + 253.5 (≤ 200) | major (ICD-01) | Q2: extend the zone to y ≤ 185 / ≤ 260 high over the carrier; neighbours pass (wio_arm_check N) |
| P3 | R03 mapping by a touch check with S5, no reflective sensor; double wafers not detected | minor | Q3: accept, or add per-shelf sensors (+$35) |
| P4 | First-pick location budget ±0.34 of ±0.40 (wafer diameter dominates) | thin margin | Q5: order 100 ± 0.2 mm wafers; measured in 05 (25 loads) |
| P5 | Slot 1 path 22.5 mm from the CUR lid, joint margin 16.4° | thin margin | heading −105 spare (22.0 mm); keep the CUR lid closed during WIO moves (the scene already has it closed) |
| P6 | The first CAD sweep put a returned wafer on a stop pin with the DR-03 +1.5 mm error (0.75 mm back-off) | fixed in design | back-off 2.0 mm (cas_params.PLACE_BACKOFF), retreat margin 6.65 mm |
| P7 | Cost $94 vs $60 | owner | Q11 |
| P8 | H7 holes (posts, L1/L2) and spacer length ±0.02 are tighter than the Carvera holds | process | hand reamer and micrometer check (design §10) |

## Findings (reviewer)

| # | Finding | Severity | Resolution | Commit |
|---|---|---|---|---|
| | | | | |
