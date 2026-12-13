# PRS-CXY · Design review

| Field | Value |
|---|---|
| Design commit | 289d6db |
| Reviewers | owner (raybello) — pending; agent pre-review below by agent:claude-prs-cxy |
| Date | pre-review 2026-12-13 |

## Agent pre-review findings (owner to resolve or accept)
| # | Finding | Severity (H/M/L) | Resolution | Commit |
|---|---|---|---|---|
| 1 | R03 50 % load rule not met by 2.5–3 kg generic stages (Y carriage 1.9–2.4 kg, BU §1) | H | owner: buy ≥ 4.9 kg-rated variant, or ADR (Q2) | |
| 2 | All stage dimensions are placeholders (no readable drawing); plates must not be milled before receipt inspection + CAD regeneration + clearance check | H | process gate in design.md 2.2; owner confirms | |
| 3 | Generic listings default to T6 × 1 lead screw, not ballscrew (Q3) | M | owner: order a listing that states ballscrew 0601 | |
| 4 | Encoder error moves 0.29 µm per µm of gap change → sensor bracket must be rigid and locked; any re-mount = recalibration | M | design.md 4.4, calibration-procedure step 0 | |
| 5 | R11 margin: 35 mT at gap 1.1 mm is 1 mT under the 36 mT target (datasheet min 30 mT kept) | L | tune gap to 0.9–1.0 mm (43–39 mT) | |
| 6 | Fine-stage mass/height and bottom pattern are placeholders (PRS-FST-R10) | M | update top plate when PRS-FST publishes; ICD-08 proposal | |
| 7 | Granite pattern 4 × M6 on 90 × 200 + Ø6 hole/slot is a proposal to PRS-MFR | M | ICD-08 via PGM-REQ (MCORE-61) | |
| 8 | Glass micrometer certificate ±1 µm is the largest R05 term (Q5) | M | owner purchase spec | |
| 9 | MT6835 module sensing-centre position unknown (Q4) | L | prefer ELC-MCB encoder board | |
