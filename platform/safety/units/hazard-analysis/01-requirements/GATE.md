---
gate: 01-requirements
status: passed        # open | passed
approved_by: agent:claude-saf-haz  # agent:<name> for agent gates; a human id from 00-program/people.yaml for review/release
date: 2026-12-13      # YYYY-MM-DD
evidence: [platform/safety/units/hazard-analysis/01-requirements/requirements.md, platform/safety/units/hazard-analysis/unit.yaml]  # repo paths or URLs proving each exit criterion
---
# Gate 01-requirements · SAF-HAZ

Exit criteria: see plan.md section 12.2 and this folder's README.md.
Passing this gate: fill the front matter, open a PR titled `[MCORE-60] SAF-HAZ · requirements: gate`, then run
`python3 tools/unit.py advance SAF-HAZ` in the same PR so `unit.yaml` moves to the next stage.
