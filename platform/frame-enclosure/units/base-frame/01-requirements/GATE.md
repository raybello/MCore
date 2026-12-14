---
gate: 01-requirements
status: passed        # open | passed
approved_by: agent:claude-frm-bas  # agent:<name> for agent gates; a human id from 00-program/people.yaml for review/release
date: 2026-12-13      # YYYY-MM-DD
evidence:             # repo paths or URLs proving each exit criterion
  - platform/frame-enclosure/units/base-frame/01-requirements/requirements.md   # R01-R14: ID, target, method; interfaces -> ICD-01/07, deps
  - https://plane.raybello.com/voltpak/browse/MCORE-74/  # intake, open questions
  - https://plane.raybello.com/voltpak/browse/MCORE-75/
  - https://plane.raybello.com/voltpak/browse/MCORE-76/
---
# Gate 01-requirements · FRM-BAS

Exit criteria: see plan.md section 12.2 and this folder's README.md.
Passing this gate: fill the front matter, open a PR titled `[MCORE-46] FRM-BAS · requirements: gate`, then run
`python3 tools/unit.py advance FRM-BAS` in the same PR so `unit.yaml` moves to the next stage.

## Revision after the gate

* 2026-12-14 (MCORE-46, owner go-ahead): FRM-BAS-R04 traced to SYS-024 = 130 kg (plan.md v1.1, change log row 3) in place of the v1.0 90 kg cell cap. Requirement text and open question 3 updated; no other requirement changed, no target weakened. The gate stays passed; the change is listed for the 03-review reviewer in `03-review/review.md`.
* 2026-12-14 (MCORE-61, owner decision 34, ADR-0017): R04 traced to SYS-024 = 170 kg (plan.md v1.2 change log row 7); R05 list drops the compressor (moved off the cell). Open questions 3 and 4 updated. No target weakened (R04 still factor ≥ 2, now on a larger load). The gate stays passed; listed in `03-review/review.md`.
