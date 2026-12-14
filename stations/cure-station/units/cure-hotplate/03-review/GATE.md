---
gate: 03-review
status: passed        # open | passed
approved_by: raybello  # agent:<name> for agent gates; a human id from 00-program/people.yaml for review/release
date: 2026-12-14      # YYYY-MM-DD
evidence: [https://github.com/raybello/MCore/pull/53, stations/cure-station/units/cure-hotplate/03-review/review.md, https://plane.raybello.com/voltpak/browse/MCORE-158/, stations/cure-station/units/cure-hotplate/02-design/calcs/cur_arm_check_output.txt, stations/cure-station/units/cure-hotplate/02-design/calcs/cur_thermal_output.txt]  # repo paths or URLs proving each exit criterion
---
# Gate 03-review · CUR-HOT

Exit criteria: see plan.md section 12.2 and this folder's README.md.
Passing this gate: fill the front matter, open a PR titled `[MCORE-42] CUR-HOT · review: gate`, then run
`python3 tools/unit.py advance CUR-HOT` in the same PR so `unit.yaml` moves to the next stage.
