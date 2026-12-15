---
gate: 03-review
status: passed        # open | passed
approved_by: raybello  # agent:<name> for agent gates; a human id from 00-program/people.yaml for review/release
date: 2026-12-15      # YYYY-MM-DD
evidence: [https://github.com/raybello/MCore/pull/67, stations/wet-station/units/wet-bench/03-review/review.md, https://plane.raybello.com/voltpak/browse/MCORE-40/]          # repo paths or URLs proving each exit criterion
---
# Gate 03-review · WET-BNC

Exit criteria: see plan.md section 12.2 and this folder's README.md.
Passing this gate: fill the front matter, open a PR titled `[MCORE-40] WET-BNC · review: gate`, then run
`python3 tools/unit.py advance WET-BNC` in the same PR so `unit.yaml` moves to the next stage.
