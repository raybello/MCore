---
gate: 01-requirements
status: passed        # open | passed
approved_by: agent:claude-sw-ui   # agent:<name> for agent gates; a human id from 00-program/people.yaml for review/release
date: 2026-12-15       # YYYY-MM-DD
evidence:              # repo paths or URLs proving each exit criterion
  - platform/software/units/operator-ui/01-requirements/requirements.md  # R01-R33 with target, source and method; dependencies (SW-ORC design §10 replaces ICD-06 §6.7); conflicts C1-C9; Q1-Q6; intakes MCORE-232..234
---
# Gate 01-requirements · SW-UI

Exit criteria: see plan.md section 12.2 and this folder's README.md.
Passing this gate: fill the front matter, open a PR titled `[MCORE-57] SW-UI · requirements: gate`, then run
`python3 tools/unit.py advance SW-UI` in the same PR so `unit.yaml` moves to the next stage.
