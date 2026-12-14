---
gate: 03-review
status: passed         # open | passed
approved_by: raybello # agent:<name> for agent gates; a human id from 00-program/people.yaml for review/release
date: 2026-12-14      # YYYY-MM-DD
evidence: [platform/electronics/units/power-safety/03-review/review.md, https://github.com/raybello/MCore/pull/54, https://plane.raybello.com/voltpak/browse/MCORE-167/]  # repo paths or URLs proving each exit criterion
---
# Gate 03-review · ELC-PWR

Exit criteria: see plan.md section 12.2 and this folder's README.md.
Passing this gate: fill the front matter, open a PR titled `[MCORE-48] ELC-PWR · review: gate`, then run
`python3 tools/unit.py advance ELC-PWR` in the same PR so `unit.yaml` moves to the next stage.
