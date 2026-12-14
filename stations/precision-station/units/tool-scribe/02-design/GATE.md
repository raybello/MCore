---
gate: 02-design
status: passed        # open | passed
approved_by: agent:claude-prs-t1s  # agent:<name> for agent gates; a human id from 00-program/people.yaml for review/release
date: 2026-12-13      # YYYY-MM-DD
evidence: [stations/precision-station/units/tool-scribe/02-design/design.md, stations/precision-station/units/tool-scribe/02-design/bom.csv, stations/precision-station/units/tool-scribe/02-design/scribe-trials.md, stations/precision-station/units/tool-scribe/02-design/stylus-spec.md, stations/precision-station/units/tool-scribe/02-design/calcs/t1s_params.py, stations/precision-station/units/tool-scribe/02-design/calcs/t1s_calcs.py, stations/precision-station/units/tool-scribe/02-design/calcs/t1s_calcs_output.txt, stations/precision-station/units/tool-scribe/02-design/cad/t1s_cad.py, stations/precision-station/units/tool-scribe/02-design/cad/t1s_cad_output.txt, stations/precision-station/units/tool-scribe/02-design/cad/PRS-T1S_assembly.step]  # repo paths or URLs proving each exit criterion
---
# Gate 02-design · PRS-T1S

Exit criteria: see plan.md section 12.2 and this folder's README.md.
Passing this gate: fill the front matter, open a PR titled `[MCORE-28] PRS-T1S · design: gate`, then run
`python3 tools/unit.py advance PRS-T1S` in the same PR so `unit.yaml` moves to the next stage.
