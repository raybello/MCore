---
gate: 02-design
status: passed        # open | passed
approved_by: agent:claude-arm-atc  # agent:<name> for agent gates; a human id from 00-program/people.yaml for review/release
date: 2026-12-14      # YYYY-MM-DD
evidence: [stations/arm-station/units/tool-changer/02-design/design.md, stations/arm-station/units/tool-changer/02-design/bom.csv, stations/arm-station/units/tool-changer/02-design/calcs/atc_params.py, stations/arm-station/units/tool-changer/02-design/calcs/atc_calcs.py, stations/arm-station/units/tool-changer/02-design/calcs/atc_calcs_output.txt, stations/arm-station/units/tool-changer/02-design/calcs/atc_arm_check.py, stations/arm-station/units/tool-changer/02-design/calcs/atc_arm_check_output.txt, stations/arm-station/units/tool-changer/02-design/cad/atc_cad.py, stations/arm-station/units/tool-changer/02-design/cad/atc_cad_output.txt, stations/arm-station/units/tool-changer/02-design/cad/export/ARM-ATC.step, stations/arm-station/units/tool-changer/02-design/cad/export/ARM-ATC.glb, stations/arm-station/units/tool-changer/02-design/img/atc_assembly.png, stations/arm-station/units/tool-changer/02-design/img/latch_travel.gif, stations/arm-station/units/tool-changer/02-design/img/couple_descent.gif, stations/arm-station/units/tool-changer/02-design/img/arm_path_clearance.png, stations/arm-station/units/tool-changer/02-design/img/dock_release.png]  # repo paths or URLs proving each exit criterion
---
# Gate 02-design · ARM-ATC

Exit criteria: see plan.md section 12.2 and this folder's README.md.
Passing this gate: fill the front matter, open a PR titled `[MCORE-33] ARM-ATC · design: gate`, then run
`python3 tools/unit.py advance ARM-ATC` in the same PR so `unit.yaml` moves to the next stage.
