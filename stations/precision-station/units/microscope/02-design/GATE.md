---
gate: 02-design
status: passed
approved_by: agent:claude-prs-opt
date: 2026-12-13
evidence:
  - stations/precision-station/units/microscope/02-design/design.md  # every R01-R15 addressed
  - stations/precision-station/units/microscope/02-design/calcs/optics_results.md
  - stations/precision-station/units/microscope/02-design/calcs/mass_heat.md
  - stations/precision-station/units/microscope/02-design/cad/build_cad.py
  - stations/precision-station/units/microscope/02-design/cad/opt_body.step
  - stations/precision-station/units/microscope/02-design/cad/opt_backplate.step
  - stations/precision-station/units/microscope/02-design/cad/opt_bs_insert.step
  - stations/precision-station/units/microscope/02-design/cad/prs_opt_assembly.step
  - stations/precision-station/units/microscope/02-design/bom.csv  # legal routes, sizes within envelopes
---
# Gate 02-design · PRS-OPT

Exit criteria: see plan.md section 12.2 and this folder's README.md.
Passing this gate: fill the front matter, open a PR titled `[MCORE-26] PRS-OPT · design: gate`, then run
`python3 tools/unit.py advance PRS-OPT` in the same PR so `unit.yaml` moves to the next stage.
