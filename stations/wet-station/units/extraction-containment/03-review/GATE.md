---
gate: 03-review
status: passed        # open | passed
approved_by: raybello  # agent:<name> for agent gates; a human id from 00-program/people.yaml for review/release
date: 2026-12-14      # YYYY-MM-DD
evidence: [https://github.com/raybello/MCore/pull/50, stations/wet-station/units/extraction-containment/03-review/review.md, 00-program/decisions/ADR-0022-site-supplied-wet-extraction-prototype-fan.md]  # repo paths or URLs proving each exit criterion
---
# Gate 03-review · WET-EXH

Exit criteria: see plan.md section 12.2 and this folder's README.md.
Passing this gate: fill the front matter, open a PR titled `[MCORE-41] WET-EXH · review: gate`, then run
`python3 tools/unit.py advance WET-EXH` in the same PR so `unit.yaml` moves to the next stage.

Approval record (2026-12-14): owner Ray Bello (raybello) decided Q3: site-supplied extraction for buyers (ADR-0022) and an AC Infinity Cloudline PRO S4 prototype fan, accepting its unstated housing plastic and IP44 rating as a prototype risk with the mitigations in ADR-0022. Q1 (corrected to option (a)), Q2, Q4, Q5 and Q6 were approved by the Project Manager under owner delegation. Details: `review.md`.
