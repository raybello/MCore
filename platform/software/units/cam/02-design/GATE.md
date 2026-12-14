---
gate: 02-design
status: passed
approved_by: agent:claude-sw-cam
date: 2026-12-14
evidence:
  - platform/software/units/cam/02-design/design.md  # every R01-R14 addressed, architecture, interfaces (ICD-05/06), test strategy, Q1-Q8
  - platform/software/units/cam/02-design/calcs/cam_calcs.py
  - platform/software/units/cam/02-design/calcs/cam_calcs_results.md  # passes, CAM error 0.05 um, seam 0.82 um, gap budget 1.24/1.49 um, touchdown, cycle time, R03 drop, run time
  - platform/software/units/cam/02-design/skeleton/src/mcore_cam/  # code skeleton
  - platform/software/units/cam/02-design/skeleton/tests/  # 58 tests incl. synthetic TV-0 and TV-1, 98 % coverage, ruff clean
  - platform/software/units/cam/02-design/img/  # toolpath plots (software unit: plots instead of renders)
  - platform/software/units/cam/02-design/bom.csv  # no parts (software unit)
---
# Gate 02-design · SW-CAM

Exit criteria: see plan.md section 12.2 and this folder's README.md.
Passing this gate: fill the front matter, open a PR titled `[MCORE-56] SW-CAM · design: gate`, then run
`python3 tools/unit.py advance SW-CAM` in the same PR so `unit.yaml` moves to the next stage.
