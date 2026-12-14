---
gate: 03-review
status: passed        # open | passed
approved_by: raybello  # Project Manager approval under owner delegation; agent:<name> for agent gates; a human id from 00-program/people.yaml for review/release
date: 2026-12-14      # YYYY-MM-DD
evidence: [stations/arm-station/units/wafer-end-effector/03-review/review.md, stations/arm-station/units/wafer-end-effector/02-design/design.md, stations/arm-station/units/wafer-end-effector/02-design/calcs/wee_arm_check_output.txt, https://plane.raybello.com/voltpak/browse/MCORE-183/, https://github.com/raybello/MCore/pull/61]  # repo paths or URLs proving each exit criterion
---
# Gate 03-review · ARM-WEE

Exit criteria: see plan.md section 12.2 and this folder's README.md.
Passing this gate: fill the front matter, open a PR titled `[MCORE-34] ARM-WEE · review: gate`, then run
`python3 tools/unit.py advance ARM-WEE` in the same PR so `unit.yaml` moves to the next stage.
