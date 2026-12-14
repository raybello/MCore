# FRM-BAS · Design review

| Field | Value |
|---|---|
| Design commit | |
| Reviewers | |
| Date | |

| # | Finding | Severity (H/M/L) | Resolution | Commit |
|---|---|---|---|---|

## Changes since the 02-design gate (for the reviewer)

* 2026-12-14, MCORE-46: FRM-BAS-R04 now traces to SYS-024 = 130 kg (was the v1.0 90 kg cap). Changed: `01-requirements/requirements.md` R04 and open question 3; `02-design/calcs/calcs.py` and `results.md` (C3, new C4b at 130 kg, C9); `02-design/design.md` (option B note, R04, R10, risks 3 and 10). All FRM-BAS checks still pass at 130 kg. The PGM-REQ cell roll-up (`00-program/requirements/calcs/mass_rollup.md`) projects 160.6–199.8 kg, over SYS-024: see design.md risk 10.
* 2026-12-14, MCORE-61 (owner decision 34, ADR-0017): SYS-024 raised to 170 kg (scenario (c) of `00-program/requirements/calcs/mass_reduction_study.md`). Changed: `01-requirements/requirements.md` R04 (170 kg), R05 (compressor off the cell), open questions 3–4; `02-design/calcs/calcs.py` and `results.md` (C3 text, C4b reworked at 170 kg, C9); `02-design/bom.csv` FRM-BAS-C13 feet ≥ 100 → ≥ 150 kg static; `02-design/design.md` R04, R05, R10, risks 3, 4, 10. All FRM-BAS checks pass at 170 kg: feet need ≥ 106.2 kg (factor 2.83 with 150 kg), worst static deflection 0.645 mm, worst removal change 0.256 mm. For the reviewer: C4b no longer scales the PRS with the cap (that would put 46.8 kg on a ≤ 30 kg station); the scaled case is kept as a bounding static case and governs C9. Roll-up now 144.9–161.7 kg vs 170 kg.
