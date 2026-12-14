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
