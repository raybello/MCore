---
gate: 01-requirements
status: passed        # open | passed
approved_by: agent:claude-arm-atc  # agent:<name> for agent gates; a human id from 00-program/people.yaml for review/release
date: 2026-12-14      # YYYY-MM-DD
evidence: [stations/arm-station/units/tool-changer/01-requirements/requirements.md, https://plane.raybello.com/voltpak/browse/MCORE-33/]  # repo paths or URLs proving each exit criterion
---
# Gate 01-requirements · ARM-ATC

Exit criteria: see plan.md section 12.2 and this folder's README.md.
Passing this gate: fill the front matter, open a PR titled `[MCORE-33] ARM-ATC · requirements: gate`, then run
`python3 tools/unit.py advance ARM-ATC` in the same PR so `unit.yaml` moves to the next stage.
