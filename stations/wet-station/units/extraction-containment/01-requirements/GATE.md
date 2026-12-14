---
gate: 01-requirements
status: passed        # open | passed
approved_by: agent:claude-wet-exh  # agent:<name> for agent gates; a human id from 00-program/people.yaml for review/release
date: 2026-12-14      # YYYY-MM-DD
evidence: [stations/wet-station/units/extraction-containment/01-requirements/requirements.md, https://plane.raybello.com/voltpak/browse/MCORE-41/]  # repo paths or URLs proving each exit criterion
---
# Gate 01-requirements · WET-EXH

Exit criteria: see plan.md section 12.2 and this folder's README.md.
Passing this gate: fill the front matter, open a PR titled `[MCORE-41] WET-EXH · requirements: gate`, then run
`python3 tools/unit.py advance WET-EXH` in the same PR so `unit.yaml` moves to the next stage.
