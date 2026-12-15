---
gate: 01-requirements
status: passed        # open | passed
approved_by: agent:claude-frm-std  # agent:<name> for agent gates; a human id from 00-program/people.yaml for review/release
date: 2026-12-15      # YYYY-MM-DD
evidence:             # repo paths or URLs proving each exit criterion
  - platform/frame-enclosure/units/cell-stand/01-requirements/requirements.md   # R01-R14: ID, target, method; dependencies
  - plan.md                                                                      # 7.1.3 FRM-STD block, change log row 50
  - https://plane.raybello.com/voltpak/browse/MCORE-236/                          # owner requirements 2026-12-15
---
# Gate 01-requirements · FRM-STD

Exit criteria: see plan.md section 12.2 and this folder's README.md.
Passing this gate: fill the front matter, open a PR titled `[MCORE-236] FRM-STD · requirements: gate`, then run
`python3 tools/unit.py advance FRM-STD` in the same PR so `unit.yaml` moves to the next stage.
