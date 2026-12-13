---
gate: 02-design
status: passed        # open | passed
approved_by: agent:claude-prs-fst  # agent:<name> for agent gates; a human id from 00-program/people.yaml for review/release
date: 2026-12-13      # YYYY-MM-DD
evidence: [stations/precision-station/units/fine-stage/02-design/design.md, stations/precision-station/units/fine-stage/02-design/bom.csv, stations/precision-station/units/fine-stage/02-design/calcs/fst_calcs.py, stations/precision-station/units/fine-stage/02-design/calcs/fst_calcs_output.txt, stations/precision-station/units/fine-stage/02-design/cad/fst_cad.py, stations/precision-station/units/fine-stage/02-design/cad/fst_cad_output.txt, stations/precision-station/units/fine-stage/02-design/cad/PRS-FST_mcore-parts_assembly.step]  # repo paths or URLs proving each exit criterion
---
# Gate 02-design · PRS-FST

Exit criteria: see plan.md section 12.2 and this folder's README.md.
Passing this gate: fill the front matter, open a PR titled `[MCORE-24] PRS-FST · design: gate`, then run
`python3 tools/unit.py advance PRS-FST` in the same PR so `unit.yaml` moves to the next stage.
