---
gate: 05-verification
status: open          # open | passed
approved_by:          # agent:<name> for agent gates; a human id from 00-program/people.yaml for review/release
date:                 # YYYY-MM-DD
evidence: []          # repo paths or URLs proving each exit criterion
---
# Gate 05-verification · SW-ORC

Exit criteria: see plan.md section 12.2 and this folder's README.md.
Passing this gate: fill the front matter, open a PR titled `[MCORE-54] SW-ORC · verification: gate`, then run
`python3 tools/unit.py advance SW-ORC` in the same PR so `unit.yaml` moves to the next stage.
