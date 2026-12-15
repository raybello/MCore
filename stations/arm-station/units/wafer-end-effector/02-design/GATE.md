---
gate: 02-design
status: passed        # open | passed
approved_by: agent:claude-arm-wee  # agent:<name> for agent gates; a human id from 00-program/people.yaml for review/release
date: 2026-12-14      # YYYY-MM-DD
evidence: [stations/arm-station/units/wafer-end-effector/02-design/design.md, stations/arm-station/units/wafer-end-effector/02-design/bom.csv, stations/arm-station/units/wafer-end-effector/02-design/calcs/wee_params.py, stations/arm-station/units/wafer-end-effector/02-design/calcs/wee_calcs.py, stations/arm-station/units/wafer-end-effector/02-design/calcs/wee_calcs_output.txt, stations/arm-station/units/wafer-end-effector/02-design/calcs/wee_arm_check.py, stations/arm-station/units/wafer-end-effector/02-design/calcs/wee_arm_check_output.txt, stations/arm-station/units/wafer-end-effector/02-design/cad/wee_cad.py, stations/arm-station/units/wafer-end-effector/02-design/cad/wee_cad_output.txt, stations/arm-station/units/wafer-end-effector/02-design/cad/export/ARM-WEE.step, stations/arm-station/units/wafer-end-effector/02-design/cad/export/ARM-WEE.glb, stations/arm-station/units/wafer-end-effector/02-design/img/wee_assembly.png, stations/arm-station/units/wafer-end-effector/02-design/img/handoff_place.gif, stations/arm-station/units/wafer-end-effector/02-design/img/arm_path_clearance.png, stations/arm-station/units/wafer-end-effector/02-design/img/handoff_summary.png, stations/arm-station/units/wafer-end-effector/02-design/img/wee_rack_pose.png]  # repo paths or URLs proving each exit criterion
---
# Gate 02-design · ARM-WEE

Exit criteria: see plan.md section 12.2 and this folder's README.md.
Passing this gate: fill the front matter, open a PR titled `[MCORE-34] ARM-WEE · design: gate`, then run
`python3 tools/unit.py advance ARM-WEE` in the same PR so `unit.yaml` moves to the next stage.
