---
gate: 01-requirements
status: passed        # open | passed
approved_by: agent:claude-prs-chk  # agent:<name> for agent gates; a human id from 00-program/people.yaml for review/release
date: 2026-12-13      # YYYY-MM-DD
evidence: [stations/precision-station/units/vacuum-chuck/01-requirements/requirements.md]  # repo paths or URLs proving each exit criterion
---
# Gate 01-requirements · PRS-CHK

Exit criteria: see plan.md section 12.2 and this folder's README.md.
Passing this gate: fill the front matter, open a PR titled `[MCORE-25] PRS-CHK · requirements: gate`, then run
`python3 tools/unit.py advance PRS-CHK` in the same PR so `unit.yaml` moves to the next stage.
