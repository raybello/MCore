---
gate: 01-requirements
status: passed        # open | passed
approved_by: agent:claude-cts-spn  # agent:<name> for agent gates; a human id from 00-program/people.yaml for review/release
date: 2026-12-14      # YYYY-MM-DD
evidence: [stations/coat-station/units/spin-coater/01-requirements/requirements.md, https://plane.raybello.com/voltpak/browse/MCORE-38/]  # repo paths or URLs proving each exit criterion
---
# Gate 01-requirements · CTS-SPN

Exit criteria: see plan.md section 12.2 and this folder's README.md.
Passing this gate: fill the front matter, open a PR titled `[MCORE-38] CTS-SPN · requirements: gate`, then run
`python3 tools/unit.py advance CTS-SPN` in the same PR so `unit.yaml` moves to the next stage.
