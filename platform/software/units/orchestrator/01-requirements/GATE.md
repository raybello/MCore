---
gate: 01-requirements
status: passed        # open | passed
approved_by: agent:claude-sw-orc   # agent:<name> for agent gates; a human id from 00-program/people.yaml for review/release
date: 2026-12-15       # YYYY-MM-DD
evidence:              # repo paths or URLs proving each exit criterion
  - platform/software/units/orchestrator/01-requirements/requirements.md  # R01-R36 with target, source and method; dependencies; ICD refs; conflicts C1-C11
---
# Gate 01-requirements · SW-ORC

Exit criteria: see plan.md section 12.2 and this folder's README.md.
Passing this gate: fill the front matter, open a PR titled `[MCORE-54] SW-ORC · requirements: gate`, then run
`python3 tools/unit.py advance SW-ORC` in the same PR so `unit.yaml` moves to the next stage.
