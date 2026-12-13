---
gate: 01-requirements
status: passed        # open | passed
approved_by: agent:claude-elc-mcb   # agent:<name> for agent gates; a human id from 00-program/people.yaml for review/release
date: 2026-12-13       # YYYY-MM-DD
evidence:              # repo paths or URLs proving each exit criterion
  - platform/electronics/units/motion-controllers/01-requirements/requirements.md  # R01-R14 with target + method; dependencies; ICD refs; open questions Q1-Q5
---
# Gate 01-requirements · ELC-MCB

Exit criteria: see plan.md section 12.2 and this folder's README.md.
Passing this gate: fill the front matter, open a PR titled `[MCORE-49] ELC-MCB · requirements: gate`, then run
`python3 tools/unit.py advance ELC-MCB` in the same PR so `unit.yaml` moves to the next stage.
