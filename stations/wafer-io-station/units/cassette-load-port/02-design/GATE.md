---
gate: 02-design
status: passed        # open | passed
approved_by: agent:claude-wio  # agent:<name> for agent gates; a human id from 00-program/people.yaml for review/release
date: 2026-12-14      # YYYY-MM-DD
evidence: [stations/wafer-io-station/units/cassette-load-port/02-design/design.md, stations/wafer-io-station/units/cassette-load-port/02-design/bom.csv, stations/wafer-io-station/units/cassette-load-port/02-design/calcs/cas_params.py, stations/wafer-io-station/units/cassette-load-port/02-design/calcs/cas_calcs.py, stations/wafer-io-station/units/cassette-load-port/02-design/calcs/cas_calcs_output.txt, stations/wafer-io-station/units/cassette-load-port/02-design/calcs/wio_arm_check.py, stations/wafer-io-station/units/cassette-load-port/02-design/calcs/wio_arm_check_output.txt, stations/wafer-io-station/units/cassette-load-port/02-design/cad/cas_cad.py, stations/wafer-io-station/units/cassette-load-port/02-design/cad/cas_cad_output.txt, stations/wafer-io-station/units/cassette-load-port/02-design/cad/export/WIO-CAS.step, stations/wafer-io-station/units/cassette-load-port/02-design/cad/export/WIO-CAS.glb, stations/wafer-io-station/units/cassette-load-port/02-design/img/wio-cas_assembly.png, stations/wafer-io-station/units/cassette-load-port/02-design/img/arm_path_clearance.png, stations/wafer-io-station/units/cassette-load-port/02-design/img/handoff_place.gif]  # repo paths or URLs proving each exit criterion
---
# Gate 02-design · WIO-CAS

Exit criteria: see plan.md section 12.2 and this folder's README.md.
Passing this gate: fill the front matter, open a PR titled `[MCORE-36] WIO-CAS · design: gate`, then run
`python3 tools/unit.py advance WIO-CAS` in the same PR so `unit.yaml` moves to the next stage.

design.md traces every requirement (§8/§10 tables), bom.csv uses legal routes inside their envelopes, and every
calculation, the CAD with its hand-off sweep and the arm check are committed with their outputs. Requirement changes
(R01, R03, R05 and the ICD-01 zone) are open questions for the design review, not accepted here.
