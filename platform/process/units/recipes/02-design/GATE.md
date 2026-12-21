---
gate: 02-design
status: passed
approved_by: agent:claude-opus-5-5
date: 2026-12-21
evidence:
  - platform/process/units/recipes/02-design/design.md                      # section 3 traces R01-R14; windows, DOE, SPC, acceptance, freeze, safety, cost, Q table
  - platform/process/units/recipes/02-design/calcs/prc_calcs_output.txt     # every number in the windows (sections A-I)
  - platform/process/units/recipes/02-design/calcs/validate_recipes_output.txt  # draft recipe passes SW-ORC loader and twin dry run, 0 failures
  - platform/process/units/recipes/02-design/recipes/prc-tv1.yaml           # draft recipe (code skeleton for a process unit)
  - platform/process/units/recipes/02-design/doe/doe-matrix.csv             # DOE runs
  - platform/process/units/recipes/02-design/bom.csv                        # valid, no parts (no hardware)
---
# Gate 02-design · PRC-RCP

Exit criteria: see plan.md section 12.2 and this folder's README.md.
Passing this gate: fill the front matter, open a PR titled `[MCORE-58] PRC-RCP · design: gate`, then run
`python3 tools/unit.py advance PRC-RCP` in the same PR so `unit.yaml` moves to the next stage.
