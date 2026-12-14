---
gate: 01-requirements
status: passed        # open | passed
approved_by: agent:claude-arm-wee  # agent:<name> for agent gates; a human id from 00-program/people.yaml for review/release
date: 2026-12-14      # YYYY-MM-DD
evidence: [stations/arm-station/units/wafer-end-effector/01-requirements/requirements.md, https://plane.raybello.com/voltpak/browse/MCORE-34/]  # repo paths or URLs proving each exit criterion
---
# Gate 01-requirements · ARM-WEE

Exit criteria: see plan.md section 12.2 and this folder's README.md.
Passing this gate: fill the front matter, open a PR titled `[MCORE-34] ARM-WEE · requirements: gate`, then run
`python3 tools/unit.py advance ARM-WEE` in the same PR so `unit.yaml` moves to the next stage.
