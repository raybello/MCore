---
gate: 02-design
status: passed        # open | passed
approved_by: agent:claude-arm-rck  # agent:<name> for agent gates; a human id from 00-program/people.yaml for review/release
date: 2026-12-14      # YYYY-MM-DD
evidence: [stations/arm-station/units/tool-rack/02-design/design.md, stations/arm-station/units/tool-rack/02-design/bom.csv, stations/arm-station/units/tool-rack/02-design/calcs/rck_params.py, stations/arm-station/units/tool-rack/02-design/calcs/rck_calcs_output.txt, stations/arm-station/units/tool-rack/02-design/calcs/rck_layout_output.txt, stations/arm-station/units/tool-rack/02-design/calcs/rck_sweep_output.txt, stations/arm-station/units/tool-rack/02-design/calcs/rck_arm_check_output.txt, stations/arm-station/units/tool-rack/02-design/calcs/rck_wio_clearance_output.txt, stations/arm-station/units/tool-rack/02-design/cad/rck_cad.py, stations/arm-station/units/tool-rack/02-design/cad/rck_cad_output.txt, stations/arm-station/units/tool-rack/02-design/cad/export/ARM-RCK.step, stations/arm-station/units/tool-rack/02-design/cad/export/ARM-RCK.glb, stations/arm-station/units/tool-rack/02-design/img/rck_assembly.png, stations/arm-station/units/tool-rack/02-design/img/layout_before_after.png, stations/arm-station/units/tool-rack/02-design/img/arm_path_clearance.png, stations/arm-station/units/tool-rack/02-design/img/rack_pick_paths.gif, stations/arm-station/units/tool-rack/02-design/img/place_slot1.gif, https://plane.raybello.com/voltpak/browse/MCORE-35/]  # repo paths or URLs proving each exit criterion
---
# Gate 02-design · ARM-RCK

Exit criteria: see plan.md section 12.2 and this folder's README.md.
Passing this gate: fill the front matter, open a PR titled `[MCORE-35] ARM-RCK · design: gate`, then run
`python3 tools/unit.py advance ARM-RCK` in the same PR so `unit.yaml` moves to the next stage.
