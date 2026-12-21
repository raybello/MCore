---
gate: 01-requirements
status: passed
approved_by: agent:claude-opus-5-5
date: 2026-12-21
evidence:
  - platform/process/units/recipes/01-requirements/requirements.md   # R01-R14, each with ID, target, method (section 1)
  - platform/process/units/recipes/01-requirements/requirements.md   # trace to SYS and station units, ICDs (section 2), dependencies (section 3)
  - platform/process/units/recipes/02-design/design.md               # open questions RQ1-RQ4 answered or forwarded in the Q table
---
# Gate 01-requirements · PRC-RCP

Exit criteria: see plan.md section 12.2 and this folder's README.md.
Passing this gate: fill the front matter, open a PR titled `[MCORE-58] PRC-RCP · requirements: gate`, then run
`python3 tools/unit.py advance PRC-RCP` in the same PR so `unit.yaml` moves to the next stage.
