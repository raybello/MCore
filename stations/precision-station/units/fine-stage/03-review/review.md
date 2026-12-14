# PRS-FST · Design review

Plane: [MCORE-24](https://plane.raybello.com/voltpak/browse/MCORE-24/) (PRS-FST). Owner action item:
[MCORE-85](https://plane.raybello.com/voltpak/browse/MCORE-85/).

| Field | Value |
|---|---|
| Design commit | 49080e6 (PR #10, design gate); review revision ae16059 (PR #29) |
| Reviewers | raybello (owner), decided by the Project Manager under owner delegation; review revision by agent:claude-prs-fst |
| Date | 2026-12-14 |
| Outcome | **Approved** on 2026-12-14 by the Project Manager under owner delegation. The decisions below are recorded; the design was revised to them (design.md "Changes since the 02-design gate", F1–F8) before approval. |

## Findings and resolutions
| # | Finding | Severity (H/M/L) | Resolution | Commit |
|---|---|---|---|---|
| 1 | Seat preload raised 4 → 8 N (decision 32, ICD-08 8.5): can the Ø10 × 3 N52 magnet reach 8 N at a gap ≥ 0.1 mm? | H | Calc §K (image method, magpylib field): 24.1 N at 0.1 mm on an ideal plate; with a 0.5 knock-down for the Ø12 × 2 disc, 12.1 N at 0.1 mm and 8 N at 0.45 mm. The disc does not saturate. **Ø10 × 3 kept**; Ø12 × 3 is the fallback. UNVERIFIED until the PRS-CHK shim-and-pull step | ae16059 |
| 2 | Seat contact and slip at 8 N | M | 9.08 N total: 1225 MPa (allow ~2500), slip 6.71 N → 34× on 200 mN (§J) | ae16059 |
| 3 | Z sag and R04 moving mass at 8 N | L | Preload is internal to the seat and the magnet is unchanged: 273 g, sag 5.99 µm, unchanged (§J) | ae16059 |
| 4 | Bottom interface height | M | ICD-08 8.4 at z 70.0 (placeholder until the PBC stage is measured) → seat 227.37, H_w 239.97 (ICD 227.4 / 240.0). §G calc now agrees with the CAD (157.37 mm) | ae16059 |
| 5 | R02 test definition | L | 50 nm resolved against 20 nm RMS on means of ≤ 25 frames (SW-VIS-R02, PRS-OPT-R07) | ae16059 |
| 6 | Motor choice drives R11 and the FST-BAS rear-cap mount | M | Motor fixed: ≤ 34 mm body, 17HS3401 class; printed collar clamp is the fallback | ae16059 |
| 7 | R05 MVP lateral 0.224 vs 0.2 µm | M | Accepted as an M1 risk; tested at build; ADR only if it fails; v1.0 metal horns 0.145 µm | ae16059 |
| 8 | R06 relies on SYS-013, which has allocation gap G-09 | M | Intake to PGM-REQ: [MCORE-117](https://plane.raybello.com/voltpak/browse/MCORE-117/) | ae16059 |
| 9 | PRS-CXY top plate cannot pass the Ø16 cable hole through (X carriage under the axis) | L | Cables leave FST-BAS sideways through the 7 mm passage (PRS-CXY C4); ICD-08 wording via [MCORE-118](https://plane.raybello.com/voltpak/browse/MCORE-118/) | ae16059 |

## Decisions (Project Manager under owner delegation, 2026-12-14)
| # | Question | Decision |
|---|---|---|
| D1 | Seat preload | 8 N (ICD-08 8.5) with the Ø10 × 3 N52 magnet, set by shims in PRS-CHK; Ø12 × 3 only if the measurement needs a gap < 0.1 mm. |
| D2 | Bottom interface | ICD-08 8.4 at z 70.0, placeholder until the PBC stage is measured; seat plane 227.4, H_w 240. |
| D3 | R02 test | 20 nm RMS on means of ≤ 25 frames. |
| D4 | Motor | Fixed now: NEMA 17, body ≤ 34 mm, 17HS3401 class; printed collar clamp as the fallback mount. |
| D5 | R05 | 0.224 vs 0.2 µm accepted as a risk for M1; test at build; ADR only if it fails. |
| D6 | G-09 | Flagged to PGM-REQ as intake [MCORE-117](https://plane.raybello.com/voltpak/browse/MCORE-117/). |
| D7 | Requirements | requirements.md brought to v1.2 (plan.md v1.2 6.1.3). |
| D8 | Q2 (base frame on the motor rear caps) | Accepted, with the collar-clamp fallback. |

Owner-only items: none new. The fine-stage motors, magnets and PCBs are ordered from 04-build drafts; the MT6835
modules are on [MCORE-81](https://plane.raybello.com/voltpak/browse/MCORE-81/).
