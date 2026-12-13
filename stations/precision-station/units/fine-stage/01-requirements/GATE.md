---
gate: 01-requirements
status: passed        # open | passed
approved_by: agent:claude-prs-fst  # agent:<name> for agent gates; a human id from 00-program/people.yaml for review/release
date: 2026-12-13      # YYYY-MM-DD
evidence: [stations/precision-station/units/fine-stage/01-requirements/requirements.md]  # repo paths or URLs proving each exit criterion
---
# Gate 01-requirements · PRS-FST

Exit criteria: see plan.md section 12.2 and this folder's README.md.
Passing this gate: fill the front matter, open a PR titled `[MCORE-24] PRS-FST · requirements: gate`, then run
`python3 tools/unit.py advance PRS-FST` in the same PR so `unit.yaml` moves to the next stage.
