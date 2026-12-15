---
gate: 03-review
status: passed        # open | passed
approved_by: raybello  # agent:<name> for agent gates; a human id from 00-program/people.yaml for review/release
date: 2026-12-15      # YYYY-MM-DD
evidence: [https://github.com/raybello/MCore/pull/76, platform/frame-enclosure/units/cell-stand/03-review/review.md, https://plane.raybello.com/voltpak/browse/MCORE-236/]          # repo paths or URLs proving each exit criterion
---
# Gate 03-review · FRM-STD

Exit criteria: see plan.md section 12.2 and this folder's README.md.
Passing this gate: fill the front matter, open a PR titled `[MCORE-236] FRM-STD · review: gate`, then run
`python3 tools/unit.py advance FRM-STD` in the same PR so `unit.yaml` moves to the next stage.
