---
gate: 01-requirements
status: passed        # open | passed
approved_by: agent:claude-fw-io   # agent:<name> for agent gates; a human id from 00-program/people.yaml for review/release
date: 2026-12-15       # YYYY-MM-DD
evidence:              # repo paths or URLs proving each exit criterion
  - platform/firmware/units/io-firmware/01-requirements/requirements.md  # R01-R22 with target + method; dependencies; ICD refs; open questions RQ1-RQ2
---
# Gate 01-requirements · FW-IO

Exit criteria: see plan.md section 12.2 and this folder's README.md.
Passing this gate: fill the front matter, open a PR titled `[MCORE-53] FW-IO · requirements: gate`, then run
`python3 tools/unit.py advance FW-IO` in the same PR so `unit.yaml` moves to the next stage.
