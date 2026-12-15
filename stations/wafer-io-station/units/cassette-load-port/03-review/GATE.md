---
gate: 03-review
status: passed        # open | passed
approved_by: raybello  # agent:<name> for agent gates; a human id from 00-program/people.yaml for review/release
date: 2026-12-14      # YYYY-MM-DD
evidence: [https://github.com/raybello/MCore/pull/66, stations/wafer-io-station/units/cassette-load-port/03-review/review.md, https://plane.raybello.com/voltpak/browse/MCORE-36/]          # repo paths or URLs proving each exit criterion
---
# Gate 03-review · WIO-CAS

Exit criteria: see plan.md section 12.2 and this folder's README.md.
Passing this gate: fill the front matter, open a PR titled `[MCORE-36] WIO-CAS · review: gate`, then run
`python3 tools/unit.py advance WIO-CAS` in the same PR so `unit.yaml` moves to the next stage.
