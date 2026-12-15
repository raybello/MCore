---
gate: 02-design
status: passed        # open | passed
approved_by: agent:claude-frm-std  # agent:<name> for agent gates; a human id from 00-program/people.yaml for review/release
date: 2026-12-15      # YYYY-MM-DD
evidence:             # repo paths or URLs proving each exit criterion
  - platform/frame-enclosure/units/cell-stand/02-design/design.md               # every R01-R14 answered, questions Q1-Q5
  - platform/frame-enclosure/units/cell-stand/02-design/calcs/stand_calcs_output.md   # strength, deflection, frequency, tipping
  - platform/frame-enclosure/units/cell-stand/02-design/cad/export/FRM-STD.step  # parametric CAD (stand_cad.py), GLB beside it
  - platform/frame-enclosure/units/cell-stand/02-design/bom.csv                  # all lines cots, priced (shopping_list.md)
  - platform/frame-enclosure/units/cell-stand/02-design/build-guide.md           # illustrated build guide (R12)
---
# Gate 02-design · FRM-STD

Exit criteria: see plan.md section 12.2 and this folder's README.md.
Passing this gate: fill the front matter, open a PR titled `[MCORE-236] FRM-STD · design: gate`, then run
`python3 tools/unit.py advance FRM-STD` in the same PR so `unit.yaml` moves to the next stage.
