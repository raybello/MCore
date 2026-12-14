---
gate: 01-requirements
status: passed        # open | passed
approved_by: agent:claude-frm-enc  # agent:<name> for agent gates; a human id from 00-program/people.yaml for review/release
date: 2026-12-14      # YYYY-MM-DD
evidence:             # repo paths or URLs proving each exit criterion
  - platform/frame-enclosure/units/enclosure/01-requirements/requirements.md   # R01-R19: ID, target, method; dependencies; ICD-10/09/07 references
  - 00-program/interfaces/ICD-10-frame-enclosure.md                            # frame <-> enclosure interface (draft)
  - https://plane.raybello.com/voltpak/browse/MCORE-47/                         # open questions answered in 02-design, decided in 03-review
---
# Gate 01-requirements · FRM-ENC

Exit criteria: see plan.md section 12.2 and this folder's README.md.
Passing this gate: fill the front matter, open a PR titled `[MCORE-47] FRM-ENC · requirements: gate`, then run
`python3 tools/unit.py advance FRM-ENC` in the same PR so `unit.yaml` moves to the next stage.
