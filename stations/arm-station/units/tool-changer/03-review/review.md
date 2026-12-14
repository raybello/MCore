# ARM-ATC · Design review

| Field | Value |
|---|---|
| Unit | ARM-ATC, Plane: [MCORE-33](https://plane.raybello.com/voltpak/browse/MCORE-33/) (ARM-ATC) |
| Design reviewed | `02-design/` at d469863 (PR #58, agent design gate), then the review changes in the same PR |
| Reviewers | Project Manager under owner delegation (gate signed `raybello`). Owner item [MCORE-174](https://plane.raybello.com/voltpak/browse/MCORE-174/) was approved by the Project Manager and released |
| Agent pre-review | agent:claude-arm-atc, 2026-12-14 (findings P1–P9 below). It is not an approval |
| Date | 2026-12-14 |

## Agent pre-review findings

| # | Finding | Severity (H/M/L) | Resolution | Commit |
|---|---|---|---|---|
| P1 | At the PRS dock the J4 margin drops below 10° after 26 mm of vertical travel (9.1° at the 30 mm vertical segment of ICD-02 §2.3) with the flange pointing straight down | H | **Closed (Q7, no waiver).** A 5° wedge in the ATC-M01 flange face keeps the tool plate level with the flange 5° off vertical. J4 margin is **14.5°** on the whole couple / rock / 30 mm lift path, and ≥ 10° up to +48 mm. All rack, feeder, tray and up-camera paths hold or improve (arm check W, R, E). Option B (plate 10 mm lower at Fz (0, −140): 11.8°) was not needed | this PR |
| P2 | Straight 24.4 N dock lift needs 107.7 N of clamp (× 1.02) | M | **Closed (Q6).** The 3° rock (× 6.1) is mandatory for every dock release; a straight lift is not permitted; a rock fault stops the release with the tool latched and seated | this PR |
| P3 | R02 had no reference point | M | **Closed (Q2):** tool-plate centre ≤ 0.05 mm + ≤ 0.6 mrad; lever effect into the ARM-INT capture budget | this PR |
| P4 | 18 conductors vs ARM-INT C05 12-core | M | **Closed (Q3):** C05 → 20-core, ARM-INT intake | this PR |
| P5 | Hobby servo does not fit and is not self-locking | L | **Closed (Q1):** worm gearmotor + Hall end sensing + dead-centre crank is the servo | this PR |
| P6 | Bought-part data UNVERIFIED (OI-1 gearmotor, OI-2 wave spring/bearing, OI-3 spring pins, OI-4 flange, μ) | M | Open build items, checked before any order; drive margin × 4.2 (× 2.7 at μ 0.20) | this PR |
| P7 | 4 H7 slots on the Carvera are marginal | M | Slots finished to a go / no-go gauge pin; 50-cycle test in 05; JLCPCB CNC plates as the fallback | this PR |
| P8 | The 3° rock sweeps the master to r 32.4, past the Ø64 corridor reservation (no PRS part within 26.3 mm) | L | PGM-REQ notes the sweep in ICD-02 §2.10 (Q6 intake) | this PR |
| P9 | WET spin-etch: ARM-INT's 130 mm retreat fails with or without the changer | M | Not a changer item: ARM-INT re-teach intake [MCORE-175](https://plane.raybello.com/voltpak/browse/MCORE-175/) | this PR |
| P10 | Owner rule (PM review): Carvera for rev 1 where tolerances allow. The one-piece housing was a closed cavity and could not be milled; the 7075 inserts and crank are not in the PM's 6061/POM/PEEK list | M | **Closed:** housing split into M01 top (wedge) + M06 lower cup with 9 mm pockets (≤ 4 × 1/8 in); M04 and M05 in 6061 (bending × 31.8). All 7 made part numbers are Carvera 6061 (design.md §13, R17) | this PR |

## Decisions (Project Manager under owner delegation, 2026-12-14)

| # | Decision | Applied in |
|---|---|---|
| Q1 | Worm gearmotor with Hall end sensing accepted as the servo | `01-requirements/requirements.md` R01; PGM-REQ intake for plan.md 6.2.2 |
| Q2 | R02 at the tool-plate centre ≤ 0.05 mm, plus ≤ 0.6 mrad | R02 |
| Q3 | ARM-INT C05 becomes a 20-core torsion-rated cable | ARM-INT intake |
| Q4 | ELC-IOB I/O (1 AI, 2 DI, 2 DO, 5 V 0.75 A), R16 unlatch interlock, `ARM_E11` | ELC-IOB expansion-board intake |
| Q5 | ATC-TP is the ICD-04 tool plate; ARM-ATC makes all 6 | PGM-REQ intake (ICD-04 §4.3 + the 5° wedge note for ARM-WEE and the ARM-INT teach pin tool) |
| Q6 | 3° rock mandatory for every dock release; straight lift not acceptable | R08; calcs B; ARM-INT / SW-ORC sequence intake |
| Q7 | No J4 waiver: J4 ≥ 10° on the whole dock path | 5° wedge (M01), `calcs/atc_arm_check.py` W/D, design.md §5 |
| Carvera | All made parts Carvera 6061 for rev 1 | R17, `bom.csv`, design.md §13 |

The design review is **approved** with these changes. The gate is signed `raybello` (Project Manager under owner
delegation). Nothing is ordered, printed or milled by this gate; the open build items OI-1…OI-4 come first.
