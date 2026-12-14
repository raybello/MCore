---
gate: 01-requirements
status: passed        # open | passed
approved_by: agent:claude-elc-pwr  # agent:<name> for agent gates; a human id from 00-program/people.yaml for review/release
date: 2026-12-14      # YYYY-MM-DD
evidence: [platform/electronics/units/power-safety/01-requirements/requirements.md, 00-program/interfaces/ICD-09-power-safety-signals.md, platform/safety/units/hazard-analysis/02-design/interlocks.md, https://plane.raybello.com/voltpak/browse/MCORE-48/]  # repo paths or URLs proving each exit criterion
---
# Gate 01-requirements · ELC-PWR

Exit criteria: see plan.md section 12.2 and this folder's README.md.
Passing this gate: fill the front matter, open a PR titled `[MCORE-48] ELC-PWR · requirements: gate`, then run
`python3 tools/unit.py advance ELC-PWR` in the same PR so `unit.yaml` moves to the next stage.
