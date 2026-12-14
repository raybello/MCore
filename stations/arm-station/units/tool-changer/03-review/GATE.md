---
gate: 03-review
status: passed        # open | passed
approved_by: raybello  # Project Manager approval under owner delegation; agent:<name> for agent gates; a human id from 00-program/people.yaml for review/release
date: 2026-12-14      # YYYY-MM-DD
evidence: [stations/arm-station/units/tool-changer/03-review/review.md, stations/arm-station/units/tool-changer/02-design/design.md, stations/arm-station/units/tool-changer/02-design/calcs/atc_arm_check_output.txt, https://plane.raybello.com/voltpak/browse/MCORE-174/, https://github.com/raybello/MCore/pull/58]  # repo paths or URLs proving each exit criterion
---
# Gate 03-review · ARM-ATC

Exit criteria: see plan.md section 12.2 and this folder's README.md.
Passing this gate: fill the front matter, open a PR titled `[MCORE-33] ARM-ATC · review: gate`, then run
`python3 tools/unit.py advance ARM-ATC` in the same PR so `unit.yaml` moves to the next stage.
