---
gate: 02-design
status: passed        # open | passed
approved_by: agent:claude-wet-exh  # agent:<name> for agent gates; a human id from 00-program/people.yaml for review/release
date: 2026-12-14      # YYYY-MM-DD
evidence: [stations/wet-station/units/extraction-containment/02-design/design.md, stations/wet-station/units/extraction-containment/02-design/bom.csv, stations/wet-station/units/extraction-containment/02-design/fmea.md, stations/wet-station/units/extraction-containment/02-design/calcs/exh_params.py, stations/wet-station/units/extraction-containment/02-design/calcs/exh_calcs.py, stations/wet-station/units/extraction-containment/02-design/calcs/exh_calcs_output.txt, stations/wet-station/units/extraction-containment/02-design/cad/exh_cad.py, stations/wet-station/units/extraction-containment/02-design/cad/exh_cad_output.txt, stations/wet-station/units/extraction-containment/02-design/cad/export/WET-EXH.step, stations/wet-station/units/extraction-containment/02-design/cad/export/WET-EXH.glb, stations/wet-station/units/extraction-containment/02-design/cad/handoff_clearance.txt, stations/wet-station/units/extraction-containment/02-design/img/cutaway_context.png, stations/wet-station/units/extraction-containment/02-design/img/shutter_travel.gif, stations/wet-station/units/extraction-containment/02-design/img/handoff.gif]  # repo paths or URLs proving each exit criterion
---
# Gate 02-design · WET-EXH

Exit criteria: see plan.md section 12.2 and this folder's README.md.
Passing this gate: fill the front matter, open a PR titled `[MCORE-41] WET-EXH · design: gate`, then run
`python3 tools/unit.py advance WET-EXH` in the same PR so `unit.yaml` moves to the next stage.
