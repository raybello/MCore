# PRS-OPT · Design review

Plane: [MCORE-26](https://plane.raybello.com/voltpak/browse/MCORE-26/) (PRS-OPT). Owner action item: [MCORE-88](https://plane.raybello.com/voltpak/browse/MCORE-88/).

| Field | Value |
|---|---|
| Design commit | PR #5 (design gate, 2026-12-13); review revision in PR #32 |
| Reviewers | raybello (owner), decided by the Project Manager under owner delegation; review revision by agent:claude-prs-opt |
| Date | 2026-12-14 |
| Outcome | **Approved** on 2026-12-14 by the Project Manager under owner delegation. The design was revised to the decisions below (`02-design/design.md` "Changes since the 02-design gate", O1–O11) before approval. No CAD geometry changed. |

## Findings and resolutions
| # | Finding | Severity (H/M/L) | Resolution | Commit |
|---|---|---|---|---|
| 1 | LED driver ownership open (Q2) | M | Mean Well LDD-1000HS on 24 V, analog DC DIM from ELC-IOB; ICD-06 §6.3 `led/scope/current_a`; ELC-IOB input as intake [MCORE-123](https://plane.raybello.com/voltpak/browse/MCORE-123/) | PR #32 |
| 2 | ORD-004 ordered the TTL200-A ($450 allowance) and only an illuminator allowance ($700) | M | ORD-004 now orders the AC254-200-A and the full illuminator list (M590L4, EBS1, ACL2520U-A, DG10-600, SM1 tubes, LDD-1000HS): $1,150 → $531.68 est., ≈ $380 saved on the tube lens; TTL200-A only if the USAF corner test fails; master-bom LL-04/LL-06 updated | PR #32 |
| 3 | **PRS-MFR rev. B placed the face pattern at centre H_w + 115 with dowels at x ±35; the PR #5 back plate has centre H_w + 120 and dowels at x 0, z H_w + 70 / H_w + 167** | H | PR #5 pattern kept (dowels at ±35 would overlap the M5 focus-clamp holes at (±35, H_w + 118)); exact positions written into ICD-08 8.6 and sent to PRS-MFR ([MCORE-22](https://plane.raybello.com/voltpak/browse/MCORE-22/), build entry condition 5) to change `OPT_PAT_ZC` and `OPT_DOWELS` before the bridge plate is made (`calcs/review_checks_results.md` R1) | PR #32 |
| 4 | R12 rev. B (1.0 → 1.5 kg) and camera heat needed owner confirmation | L | Accepted: 1.5 kg (estimate 1.25 kg), camera ≈ 3 W counted toward SYS-013 | PR #32 |
| 5 | Calibration grid (Q5) not sourced | M | Owner purchase; shortlist of 3 in `bom.csv` OPT-GRID (NIST SRM 2800 recommended, Labtech S8 UKAS if its certificate states ≤ 0.2 µm); owner item [MCORE-126](https://plane.raybello.com/voltpak/browse/MCORE-126/) | PR #32 |
| 6 | Tracking target wording (R07) vs SW-VIS-R02 | L | "≤ 20 nm RMS on means of ≤ 25 frames" (plan.md v1.2 change 30) | PR #32 |
| 7 | New duty: chuck flatness by autofocus map (owner decision 33) | M | R16 added: 7 × 7 map, ≈ 0.6 min, 5 : 1 tolerance to repeat, 3 maps at 0/120/240° separate stage Z runout; risk R-d (featureless face) with fallback (`calcs/review_checks_results.md` R3) | PR #32 |
| 8 | Chuck fiducials moved to the seat face (owner decision 28): FOV and illumination | L | Reachable (1.7 mm margin), centre in the FOV, groove walls image dark on the lapped land; SW-VIS fits the outer in-focus edges, not the 50 µm-deep floor (R2) | PR #32 |
| 9 | Nikon 20x model, thread and barrel engraving unconfirmed | L | Owner physical check on the existing print/test-fit item [MCORE-95](https://plane.raybello.com/voltpak/browse/MCORE-95/) | — |
| 10 | Q1 (R03 wording), Q3 (H_w), Q4 (ICD) | L | Closed by plan.md v1.2 R03, ICD-08 8.2 (H_w 240.0) and ICD-08 8.6 | PR #32 |

## Decisions (Project Manager under owner delegation, 2026-12-14)
| # | Question | Decision |
|---|---|---|
| D1 | LED drive | Local Mean Well LDD-1000HS on 24 V, analog DIM from ELC-IOB; recorded in ICD-06 and as an ELC-IOB input. |
| D2 | Tube lens | AC254-200-A as designed; TTL200-A only as the upgrade if the USAF corner test fails. ORD-004 fixed and carries the illuminator list so it can be split and placed. |
| D3 | Mass and heat | R12 rev. B 1.5 kg on the bridge accepted; camera ≈ 3 W toward SYS-013 accepted. |
| D4 | Calibration grid | Owner purchase from the shortlist ([MCORE-126](https://plane.raybello.com/voltpak/browse/MCORE-126/)). |
| D5 | Nikon 20x | Owner barrel check on [MCORE-95](https://plane.raybello.com/voltpak/browse/MCORE-95/). |
| D6 | Face mount | ICD-08 8.6 with the PR #5 positions (centre H_w + 120, dowels on x = 0); PRS-MFR updates its `params.py`. |
| D7 | Tracking | 20 nm RMS on means of ≤ 25 frames, as SW-VIS. |
| D8 | Flatness map | PRS-OPT carries the PRS-CHK-R01 autofocus-map duty (R16). |
| D9 | Requirements | requirements.md brought to v1.2. |
| D10 | Inspection adapter DR-07 note | Printed optical threads accepted for the manual-inspection adapter (no insert exists); the tapped T variant is the fallback. |

Owner-only items: [MCORE-126](https://plane.raybello.com/voltpak/browse/MCORE-126/) (new, calibration grid), [MCORE-79](https://plane.raybello.com/voltpak/browse/MCORE-79/) (optics order, ORD-004 updated), [MCORE-95](https://plane.raybello.com/voltpak/browse/MCORE-95/) (Nikon barrel check).
