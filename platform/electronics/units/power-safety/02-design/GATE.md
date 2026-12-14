---
gate: 02-design
status: passed        # open | passed
approved_by: agent:claude-elc-pwr  # agent:<name> for agent gates; a human id from 00-program/people.yaml for review/release
date: 2026-12-14      # YYYY-MM-DD
evidence: [platform/electronics/units/power-safety/02-design/design.md, platform/electronics/units/power-safety/02-design/bom.csv, platform/electronics/units/power-safety/02-design/calcs/pwr_params.py, platform/electronics/units/power-safety/02-design/calcs/pwr_calcs.py, platform/electronics/units/power-safety/02-design/calcs/pwr_calcs_output.txt, platform/electronics/units/power-safety/02-design/calcs/pwr_arm_check.py, platform/electronics/units/power-safety/02-design/calcs/pwr_arm_check_output.txt, platform/electronics/units/power-safety/02-design/cad/pwr_cad.py, platform/electronics/units/power-safety/02-design/cad/pwr_cad_output.txt, platform/electronics/units/power-safety/02-design/cad/export/ELC-PWR.step, platform/electronics/units/power-safety/02-design/cad/export/ELC-PWR.glb, platform/electronics/units/power-safety/02-design/cad/diagrams.py, platform/electronics/units/power-safety/02-design/img/block_diagram.png, platform/electronics/units/power-safety/02-design/img/safety_wiring.png, platform/electronics/units/power-safety/02-design/img/stop_timing.png, platform/electronics/units/power-safety/02-design/img/enclosure_open.png, platform/electronics/units/power-safety/02-design/img/service_slide.gif, platform/electronics/units/power-safety/02-design/img/arm_clearance.png]  # repo paths or URLs proving each exit criterion
---
# Gate 02-design · ELC-PWR

Exit criteria: see plan.md section 12.2 and this folder's README.md.
Passing this gate: fill the front matter, open a PR titled `[MCORE-48] ELC-PWR · design: gate`, then run
`python3 tools/unit.py advance ELC-PWR` in the same PR so `unit.yaml` moves to the next stage.

Design gate passed with open items R08 (SF-13, Q3), R17 at 240 V (Q4) and R20 mass/cost (Q1, owner): they are
recorded in design.md §10/§12 and the 03-review pre-review, for the design review to decide.
