---
gate: 02-design
status: passed        # open | passed
approved_by: agent:claude-cts-spn  # agent:<name> for agent gates; a human id from 00-program/people.yaml for review/release
date: 2026-12-14      # YYYY-MM-DD
evidence: [stations/coat-station/units/spin-coater/02-design/design.md, stations/coat-station/units/spin-coater/02-design/bom.csv, stations/coat-station/units/spin-coater/02-design/calcs/cts_params.py, stations/coat-station/units/spin-coater/02-design/calcs/cts_calcs.py, stations/coat-station/units/spin-coater/02-design/calcs/cts_calcs_output.txt, stations/coat-station/units/spin-coater/02-design/calcs/cts_arm_check.py, stations/coat-station/units/spin-coater/02-design/calcs/cts_arm_check_output.txt, stations/coat-station/units/spin-coater/02-design/cad/cts_cad.py, stations/coat-station/units/spin-coater/02-design/cad/cts_cad_output.txt, stations/coat-station/units/spin-coater/02-design/cad/export/CTS-SPN.step, stations/coat-station/units/spin-coater/02-design/cad/export/CTS-SPN.glb, stations/coat-station/units/spin-coater/02-design/img/handoff.png]  # repo paths or URLs proving each exit criterion
---
# Gate 02-design · CTS-SPN

Exit criteria: see plan.md section 12.2 and this folder's README.md.
Passing this gate: fill the front matter, open a PR titled `[MCORE-38] CTS-SPN · design: gate`, then run
`python3 tools/unit.py advance CTS-SPN` in the same PR so `unit.yaml` moves to the next stage.
