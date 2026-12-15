---
gate: 02-design
status: passed        # open | passed
approved_by: agent:claude-sw-orc   # agent:<name> for agent gates; a human id from 00-program/people.yaml for review/release
date: 2026-12-15       # YYYY-MM-DD
evidence:              # repo paths or URLs proving each exit criterion
  - platform/software/units/orchestrator/02-design/design.md            # traces R01-R36; architecture, PackML mapping, interlocks, twin, interface for SW-UI, Q1-Q11
  - platform/software/units/orchestrator/02-design/orc/                 # code skeleton: drivers + simulators, engine, twin, API; pytest suite (CI: code-units)
  - platform/software/units/orchestrator/02-design/calcs/twin_benchmark.out.md  # python-fcl vs BRepExtrema, 17 pairs
  - platform/software/units/orchestrator/02-design/calcs/twin_cache.py  # STEP cache for the PRS units
  - platform/software/units/orchestrator/02-design/calcs/diagrams.py    # state machines, sequence, Gantt timelines
  - platform/software/units/orchestrator/02-design/img/
---
# Gate 02-design · SW-ORC

Exit criteria: see plan.md section 12.2 and this folder's README.md.
Passing this gate: fill the front matter, open a PR titled `[MCORE-54] SW-ORC · design: gate`, then run
`python3 tools/unit.py advance SW-ORC` in the same PR so `unit.yaml` moves to the next stage.

Scope note (agent): no bom.csv — a code unit makes and buys no parts (gate_check requires it only for hardware and
electronics units; allocation $0). The skeleton lives in 02-design as FW-IO's did; it moves to 04-build/src after
the owner passes 03-review (design.md §17).
