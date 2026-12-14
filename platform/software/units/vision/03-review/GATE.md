---
gate: 03-review
status: passed
approved_by: raybello
date: 2026-12-14
evidence:
  - https://github.com/raybello/MCore/pull/22  # design PR; owner approval 2026-12-14
  - platform/software/units/vision/03-review/review.md  # findings F1-F6 and their resolution
---
# Gate 03-review · SW-VIS

Exit criteria: see plan.md section 12.2 and this folder's README.md.
Passing this gate: fill the front matter, open a PR titled `[MCORE-55] SW-VIS · review: gate`, then run
`python3 tools/unit.py advance SW-VIS` in the same PR so `unit.yaml` moves to the next stage.
