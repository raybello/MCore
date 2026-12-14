# PRS-CXY · Design review

Plane: [MCORE-23](https://plane.raybello.com/voltpak/browse/MCORE-23/) (PRS-CXY). Owner action item:
[MCORE-86](https://plane.raybello.com/voltpak/browse/MCORE-86/).

| Field | Value |
|---|---|
| Design commit | 289d6db (PR #8, design gate); review revision 38aadcb (PR #29) |
| Reviewers | raybello (owner), decided by the Project Manager under owner delegation; agent pre-review and revision by agent:claude-prs-cxy |
| Date | pre-review 2026-12-13; revision and approval 2026-12-14 |
| Outcome | **Approved** on 2026-12-14 by the Project Manager under owner delegation. The decisions below are recorded; the design was revised to them (design.md section 0, C1–C12) before approval. |

## Agent pre-review findings and resolutions
| # | Finding | Severity (H/M/L) | Resolution | Commit |
|---|---|---|---|---|
| 1 | R03 50 % load rule not met by 2.5–3 kg generic stages | H | Stage = PBC BE111S-B0601-50, rated ≥ 4.9 kg (decision 21) → R03 ≤ 2.45 kg (plan.md v1.2). Re-run with the Ø140 top plate (144 g): Y carriage 2.20–2.62 kg. **Met for M1** (MVP fine stage: ≤ 2.41 kg). **Not guaranteed for v1.0** (1.433 kg fine stage): met only if a PBC stage weighs ≤ 0.335 kg; else MGN add-on or 165 g off FST-BAS at v1.0. Not waived (BU §1) | 38aadcb |
| 2 | All stage dimensions are placeholders | H | `stage_params.yaml` redone around the PBC listing; still UNVERIFIED. **Rule: no milling before the receipt inspection** (04-build), then regenerate CAD and re-run the clearance check for the chosen guide option | 38aadcb |
| 3 | Lead screw instead of ballscrew | M | Closed: ballscrew 0601, 1 mm lead (decision 21) | 38aadcb |
| 4 | Encoder error 0.29 µm per µm of gap → rigid, locked bracket; re-mount = recalibration | M | Kept (design.md 4.4, calibration step 0) | — |
| 5 | R11 margin at the 1.1 mm gap corner (35 mT) | L | Closed: nominal gap 0.95 mm, band 0.85–1.05 mm → 37–46 mT, every corner ≥ 36 mT (EF §2) | 38aadcb |
| 6 | Fine-stage pattern, mass and height were placeholders | M | Closed: top plate per ICD-08 8.4, FST 1.433 / 1.23 kg, H_w 240 (Abbe: R04 1.36 µm, R05 ±2.05 µm) | 38aadcb |
| 7 | Granite pattern was a proposal | M | Closed: base plate per ICD-08 8.3 | 38aadcb |
| 8 | Glass micrometer certificate is the largest R05 term | M | Closed: 50 mm, 0.1 mm divisions, ≤ ±1 µm certificate (decision 20, ORD-012) | — |
| 9 | MT6835 module sensing-centre position unknown | L | ORD-008 modules for M1, sensing centre measured on receipt before the bracket is milled; ELC-MCB small board is a v1.0 item | 38aadcb |
| 10 | BE111S guide/carriage not confirmed; "length 50 mm" may be the stroke (< 53 mm) | H | MGN9 rail add-on designed as a ready option (design.md 3.1, 0 interferences); questions added to the PBC call [MCORE-83](https://plane.raybello.com/voltpak/browse/MCORE-83/). **Flag:** the add-on raises the seat plane z 70 → 86 ([MCORE-118](https://plane.raybello.com/voltpak/browse/MCORE-118/)) | 38aadcb |
| 11 | ICD-08 8.4 Ø16 "through" cable hole is impossible (X carriage under the axis); Ø140 plate hits the X motor | M | Ø16 recess + 12 × 3 channel (7 mm passage); flat at x = −35. ICD-08 wording change via intake [MCORE-118](https://plane.raybello.com/voltpak/browse/MCORE-118/) | 38aadcb |
| 12 | PBC motor rated 1.00 A vs ELC-MCB-R03 ≤ 0.6 A | L | Thrust at 0.6 A: 119 N vs 6.3 N (×19); no change to ELC-MCB | 38aadcb |

## Decisions (Project Manager under owner delegation, 2026-12-14)
| # | Question | Decision |
|---|---|---|
| D1 | Stage | PBC BE111S-B0601-50 (ballscrew 0601, rating ≥ 4.9 kg). The guide/carriage is confirmed on the owner's PBC call ([MCORE-83](https://plane.raybello.com/voltpak/browse/MCORE-83/)). The 2 × MGN rail add-on per axis is kept ready and chosen only if the BE111S has no guide. |
| D2 | Over-travel (Q1) | 3 mm in total, 53 mm between hard stops. FW-MOT soft limits ±25.5 mm (FW-MOT-R12). |
| D3 | R03 | Accepted as analysed: met for M1; v1.0 re-checked with the weighed stage, no ADR now. |
| D4 | Encoders (Q4) | MT6835 modules of ORD-008 for M1; sensing centre measured on receipt; ELC-MCB small encoder board is a v1.0 item. |
| D5 | Encoder gap | Nominal 0.95 mm (band 0.85–1.05 mm). |
| D6 | Milling | No milling before the receipt inspection (04-build rule). |
| D7 | Requirements | requirements.md brought to v1.2 (plan.md v1.2 6.1.2). |
| D8 | ICD-08 8.4 | The cable recess + channel and the flat are accepted; the ICD wording follows via [MCORE-118](https://plane.raybello.com/voltpak/browse/MCORE-118/) (PGM-REQ). |

Owner-only items: the PBC call and the ORD-002 / ORD-008 orders are on the owner action track
([MCORE-83](https://plane.raybello.com/voltpak/browse/MCORE-83/), [MCORE-81](https://plane.raybello.com/voltpak/browse/MCORE-81/)).
No new purchase is opened by this review.
