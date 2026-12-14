---
gate: 02-design
status: passed
approved_by: agent:claude-sw-vis
date: 2026-12-13
evidence:
  - platform/software/units/vision/02-design/design.md  # every R01-R14 addressed, architecture, interfaces, test strategy, M1 evidence plan
  - platform/software/units/vision/02-design/calcs/vis_calcs.py
  - platform/software/units/vision/02-design/calcs/vis_calcs_results.md  # tracking, calibration, registration (G-04), autofocus, metrology budgets
  - platform/software/units/vision/02-design/skeleton/src/mcore_vision/  # code skeleton
  - platform/software/units/vision/02-design/skeleton/tests/  # 45 tests on synthetic images, 99 % coverage
  - platform/software/units/vision/02-design/bom.csv  # no parts (software unit; camera and micrometer belong to PRS-OPT / PRS-CXY)
---
# Gate 02-design · SW-VIS

Exit criteria: see plan.md section 12.2 and this folder's README.md.
Passing this gate: fill the front matter, open a PR titled `[MCORE-55] SW-VIS · design: gate`, then run
`python3 tools/unit.py advance SW-VIS` in the same PR so `unit.yaml` moves to the next stage.
