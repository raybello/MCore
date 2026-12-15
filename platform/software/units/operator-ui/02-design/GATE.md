---
gate: 02-design
status: passed        # open | passed
approved_by: agent:claude-sw-ui   # agent:<name> for agent gates; a human id from 00-program/people.yaml for review/release
date: 2026-12-15       # YYYY-MM-DD
evidence:              # repo paths or URLs proving each exit criterion
  - platform/software/units/operator-ui/02-design/design.md         # traces R01-R34; design language, layout, tokens, twin, security, interface, Q1-Q7
  - platform/software/units/operator-ui/02-design/app/              # working skeleton: Next.js static export + Electron, unit tests and Playwright e2e (CI: code-units / operator-ui)
  - platform/software/units/operator-ui/02-design/calcs/            # arm_visual.py, self_collision.py, park_search.py (+ .out.md), fk_fixture.py, make_gif.py
  - platform/software/units/operator-ui/02-design/img/              # screenshots of the app and the simulated-run GIF
  - platform/software/units/orchestrator/02-design/orc/tests/test_api_ui.py   # additive SW-ORC display endpoints
  - platform/software/units/orchestrator/02-design/orc/tests/test_selfcol.py  # SW-ORC-R37 arm self-collision
---
# Gate 02-design · SW-UI

Exit criteria: see plan.md section 12.2 and this folder's README.md.
Passing this gate: fill the front matter, open a PR titled `[MCORE-57] SW-UI · design: gate`, then run
`python3 tools/unit.py advance SW-UI` in the same PR so `unit.yaml` moves to the next stage.

Scope note (agent): bom.csv is header only: a code unit makes and buys no parts (BOM $0 vs allocation $0). The skeleton
lives in 02-design as SW-ORC's did; it moves to 04-build/src after the owner passes 03-review (design.md §15).
