---
gate: 02-design
status: passed
approved_by: agent:claude-arm-int
date: 2026-12-14
evidence: [stations/arm-station/units/arm-integration/02-design/design.md, stations/arm-station/units/arm-integration/02-design/calcs/arm_calcs_output.txt, stations/arm-station/units/arm-integration/02-design/cad/arm_int_cad_output.txt, stations/arm-station/units/arm-integration/02-design/bom.csv, stations/arm-station/units/arm-integration/02-design/img/bench_top.png]
---
# Gate 02-design · ARM-INT

Exit criteria: see plan.md section 12.2 and this folder's README.md.
Passing this gate: fill the front matter, open a PR titled `[MCORE-32] ARM-INT · design: gate`, then run
`python3 tools/unit.py advance ARM-INT` in the same PR so `unit.yaml` moves to the next stage.
