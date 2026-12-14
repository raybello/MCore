---
gate: 02-design
status: passed        # open | passed
approved_by: agent:claude-cur-hot  # agent:<name> for agent gates; a human id from 00-program/people.yaml for review/release
date: 2026-12-14      # YYYY-MM-DD
evidence: [stations/cure-station/units/cure-hotplate/02-design/design.md, stations/cure-station/units/cure-hotplate/02-design/bom.csv, stations/cure-station/units/cure-hotplate/02-design/calcs/cur_params.py, stations/cure-station/units/cure-hotplate/02-design/calcs/cur_thermal.py, stations/cure-station/units/cure-hotplate/02-design/calcs/cur_thermal_output.txt, stations/cure-station/units/cure-hotplate/02-design/calcs/cur_calcs.py, stations/cure-station/units/cure-hotplate/02-design/calcs/cur_calcs_output.txt, stations/cure-station/units/cure-hotplate/02-design/calcs/cur_arm_check.py, stations/cure-station/units/cure-hotplate/02-design/calcs/cur_arm_check_output.txt, stations/cure-station/units/cure-hotplate/02-design/cad/cur_cad.py, stations/cure-station/units/cure-hotplate/02-design/cad/cur_cad_output.txt, stations/cure-station/units/cure-hotplate/02-design/cad/export/CUR-HOT.step, stations/cure-station/units/cure-hotplate/02-design/cad/export/CUR-HOT.glb, stations/cure-station/units/cure-hotplate/02-design/img/handoff.png, stations/cure-station/units/cure-hotplate/02-design/img/thermal_uniformity.png]  # repo paths or URLs proving each exit criterion
---
# Gate 02-design · CUR-HOT

Exit criteria: see plan.md section 12.2 and this folder's README.md.
Passing this gate: fill the front matter, open a PR titled `[MCORE-42] CUR-HOT · design: gate`, then run
`python3 tools/unit.py advance CUR-HOT` in the same PR so `unit.yaml` moves to the next stage.
