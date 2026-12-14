---
gate: 03-review
status: passed
approved_by: raybello  # Project Manager approval under owner delegation (MCORE-152), 2026-12-14
date: 2026-12-14
evidence:
  - https://github.com/raybello/MCore/pull/52  # design PR; Project Manager review under owner delegation, Q1-Q8 decided
  - platform/software/units/cam/03-review/review.md  # findings F1-F8 and their resolution
  - platform/software/units/cam/02-design/design.md#3-frames-and-conventions  # Q4 placement-field centre derived: (0, +11) mm
---
# Gate 03-review · SW-CAM

Exit criteria: see plan.md section 12.2 and this folder's README.md.
Passing this gate: fill the front matter, open a PR titled `[MCORE-56] SW-CAM · review: gate`, then run
`python3 tools/unit.py advance SW-CAM` in the same PR so `unit.yaml` moves to the next stage.
