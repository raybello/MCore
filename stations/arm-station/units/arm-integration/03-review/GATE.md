---
gate: 03-review
status: passed        # open | passed
approved_by: raybello
date: 2026-12-14
evidence:
  - https://github.com/raybello/MCore/pull/34
  - stations/arm-station/units/arm-integration/03-review/review.md
---
# Gate 03-review · ARM-INT

Exit criteria: see plan.md section 12.2 and this folder's README.md.
Passing this gate: fill the front matter, open a PR titled `[MCORE-32] ARM-INT · review: gate`, then run
`python3 tools/unit.py advance ARM-INT` in the same PR so `unit.yaml` moves to the next stage.

Approved on 2026-12-14 ([MCORE-32](https://plane.raybello.com/voltpak/browse/MCORE-32/), owner review item
[MCORE-129](https://plane.raybello.com/voltpak/browse/MCORE-129/), PR #34). Q5 (one hotplate: CUR-HOT does soft bake and
cure, CTS-HOT dropped) and Q7 (buy the Seeed discharge module with the first arm order, LL-23 in ORD-001) are owner
decisions; Q1–Q4, Q6 and Q8 were approved by the Project Manager under owner delegation. Decisions and 04-build entry
conditions are in `review.md`; ORD-001 stays draft (placing it is the owner's).
