---
gate: 02-design
status: passed        # open | passed
approved_by: agent:claude-prs-dck  # agent:<name> for agent gates; a human id from 00-program/people.yaml for review/release
date: 2026-12-14      # YYYY-MM-DD
evidence: [stations/precision-station/units/tool-dock/02-design/design.md, stations/precision-station/units/tool-dock/02-design/bom.csv, stations/precision-station/units/tool-dock/02-design/calcs/dck_params.py, stations/precision-station/units/tool-dock/02-design/calcs/dck_calcs.py, stations/precision-station/units/tool-dock/02-design/calcs/dck_calcs_output.txt, stations/precision-station/units/tool-dock/02-design/cad/dck_cad.py, stations/precision-station/units/tool-dock/02-design/cad/dck_cad_output.txt, stations/precision-station/units/tool-dock/02-design/cad/PRS-DCK_assembly.step]  # repo paths or URLs proving each exit criterion
---
# Gate 02-design · PRS-DCK

Exit criteria: see plan.md section 12.2 and this folder's README.md.
Passing this gate: fill the front matter, open a PR titled `[MCORE-27] PRS-DCK · design: gate`, then run
`python3 tools/unit.py advance PRS-DCK` in the same PR so `unit.yaml` moves to the next stage.
