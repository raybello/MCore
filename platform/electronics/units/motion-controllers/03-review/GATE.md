---
gate: 03-review
status: passed        # open | passed
approved_by: raybello  # agent:<name> for agent gates; a human id from 00-program/people.yaml for review/release
date: 2026-12-14      # YYYY-MM-DD
evidence: [https://github.com/raybello/MCore/pull/32, platform/electronics/units/motion-controllers/03-review/review.md]  # repo paths or URLs proving each exit criterion
---
# Gate 03-review · ELC-MCB

Approved by the Project Manager under owner delegation (2026-12-14), recorded on [MCORE-89](https://plane.raybello.com/voltpak/browse/MCORE-89/).

Exit criteria: see plan.md section 12.2 and this folder's README.md.
Passing this gate: fill the front matter, open a PR titled `[MCORE-49] ELC-MCB · review: gate`, then run
`python3 tools/unit.py advance ELC-MCB` in the same PR so `unit.yaml` moves to the next stage.
