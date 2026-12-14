---
gate: 01-requirements
status: passed        # open | passed
approved_by: agent:claude-prs-t1s  # agent:<name> for agent gates; a human id from 00-program/people.yaml for review/release
date: 2026-12-13      # YYYY-MM-DD
evidence: [stations/precision-station/units/tool-scribe/01-requirements/requirements.md]  # repo paths or URLs proving each exit criterion
---
# Gate 01-requirements · PRS-T1S

Exit criteria: see plan.md section 12.2 and this folder's README.md.
Passing this gate: fill the front matter, open a PR titled `[MCORE-28] PRS-T1S · requirements: gate`, then run
`python3 tools/unit.py advance PRS-T1S` in the same PR so `unit.yaml` moves to the next stage.
