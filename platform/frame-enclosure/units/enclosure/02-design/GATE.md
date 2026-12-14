---
gate: 02-design
status: passed        # open | passed
approved_by: agent:claude-frm-enc  # agent:<name> for agent gates; a human id from 00-program/people.yaml for review/release
date: 2026-12-14      # YYYY-MM-DD
evidence: [platform/frame-enclosure/units/enclosure/02-design/design.md, platform/frame-enclosure/units/enclosure/02-design/bom.csv, platform/frame-enclosure/units/enclosure/02-design/calcs/enc_params.py, platform/frame-enclosure/units/enclosure/02-design/calcs/enc_calcs.py, platform/frame-enclosure/units/enclosure/02-design/calcs/enc_calcs_output.txt, platform/frame-enclosure/units/enclosure/02-design/calcs/enc_arm_check.py, platform/frame-enclosure/units/enclosure/02-design/calcs/enc_arm_check_output.txt, platform/frame-enclosure/units/enclosure/02-design/cad/enc_cad.py, platform/frame-enclosure/units/enclosure/02-design/cad/enc_cad_output.txt, platform/frame-enclosure/units/enclosure/02-design/cad/export/FRM-ENC.step, platform/frame-enclosure/units/enclosure/02-design/cad/export/FRM-ENC.glb, platform/frame-enclosure/units/enclosure/02-design/img/cutaway_context.png, platform/frame-enclosure/units/enclosure/02-design/img/door_swing.gif, platform/frame-enclosure/units/enclosure/02-design/img/arm_clearance.png]  # repo paths or URLs proving each exit criterion
---
# Gate 02-design · FRM-ENC

Exit criteria: see plan.md section 12.2 and this folder's README.md.
design.md traces R01–R19 (R11 not met by 2.1 kg: open question Q1 to the Project Manager; R19 overrun flagged to the
owner, Q3). bom.csv valid (gate_check). Calcs committed with outputs.
Passing this gate: fill the front matter, open a PR titled `[MCORE-47] FRM-ENC · design: gate`, then run
`python3 tools/unit.py advance FRM-ENC` in the same PR so `unit.yaml` moves to the next stage.
