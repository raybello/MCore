# ELC-MCB · Design review

| Field | Value |
|---|---|
| Design commit | |
| Reviewers | |
| Date | |

| # | Finding | Severity (H/M/L) | Resolution | Commit |
|---|---|---|---|---|
| A1 | (agent pre-review) Rev B is specified to block level only; no captured schematic yet | M | owner decides: accept spec for review, or return to design for schematic capture | |
| A2 | (agent pre-review) ICD-02/04 tool connector has 4 SIG lines; θ motor + MT6835 + Hall I²C need ≥ 12 lines (Q1) | H | PGM-REQ change request (12-pin) | |
| A3 | (agent pre-review) Motor coil R values are catalogue typicals (UNVERIFIED); amplitude caps provisional (Q2) | M | measure on receipt, re-run calcs/motor_current.py | |
| A4 | (agent pre-review) JLC BOM has 3 lines without LCSC numbers (J5, C1–C3, J1–J3) and the CPL rotations are unverified | M | owner selects in JLC BOM matcher and checks the placement preview before paying | |
| A5 | (agent pre-review) No ICD for 24 V / safety-OK / fault signals (Q5) | M | propose ICD-08 to PGM-REQ | |

Agent pre-review by agent:claude-elc-mcb on 2026-12-13. The owner fills reviewers, design commit and
resolutions, and passes 03-review/GATE.md (human-only gate).
