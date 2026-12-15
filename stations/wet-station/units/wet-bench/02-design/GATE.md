---
gate: 02-design
status: passed        # open | passed
approved_by: agent:claude-wet-bnc  # agent:<name> for agent gates; a human id from 00-program/people.yaml for review/release
date: 2026-12-14      # YYYY-MM-DD
evidence: [stations/wet-station/units/wet-bench/02-design/design.md, stations/wet-station/units/wet-bench/02-design/bom.csv, stations/wet-station/units/wet-bench/02-design/calcs/bnc_params.py, stations/wet-station/units/wet-bench/02-design/calcs/bnc_calcs.py, stations/wet-station/units/wet-bench/02-design/calcs/bnc_calcs_output.txt, stations/wet-station/units/wet-bench/02-design/calcs/bnc_arm_check.py, stations/wet-station/units/wet-bench/02-design/calcs/bnc_arm_check_output.txt, stations/wet-station/units/wet-bench/02-design/cad/bnc_cad.py, stations/wet-station/units/wet-bench/02-design/cad/bnc_cad_output.txt, stations/wet-station/units/wet-bench/02-design/cad/export/WET-BNC.step, stations/wet-station/units/wet-bench/02-design/cad/export/WET-BNC.glb, stations/wet-station/units/wet-bench/02-design/img/handoff.gif, stations/wet-station/units/wet-bench/02-design/img/drain_valves.gif, stations/wet-station/units/wet-bench/02-design/img/cycle.gif, stations/wet-station/units/wet-bench/02-design/img/cycle_clearance.png, stations/wet-station/units/wet-bench/02-design/cad/bnc_cycle_gif.py]  # repo paths or URLs proving each exit criterion
---
# Gate 02-design · WET-BNC

Exit criteria: see plan.md section 12.2 and this folder's README.md.
Passing this gate: fill the front matter, open a PR titled `[MCORE-40] WET-BNC · design: gate`, then run
`python3 tools/unit.py advance WET-BNC` in the same PR so `unit.yaml` moves to the next stage.

Evidence: design.md §5 traces R01–R22; calcs 42/42 checks pass; the whole hand-off path passes every ARM-INT/ICD-03
rule with the designed fork; CAD exported per ADR-0018 with a placement entry; bom.csv uses legal routes inside their
envelopes. Open: cost over the allocation (owner, Q1) and the PM questions Q2–Q11 for the 03-review.
