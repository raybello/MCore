---
gate: 03-review
status: passed        # open | passed
approved_by: raybello  # agent:<name> for agent gates; a human id from 00-program/people.yaml for review/release
date: 2026-12-14       # YYYY-MM-DD
evidence:              # repo paths or URLs proving each exit criterion
  - https://github.com/raybello/MCore/pull/14
  - platform/firmware/units/motion-firmware/03-review/review.md   # findings A1-A8 resolved; owner answers Q1-Q6
  - https://github.com/raybello/MCore/pull/17                     # ICD-06 / ICD-02 changes from Q1, Q3
---
# Gate 03-review · FW-MOT

Exit criteria: see plan.md section 12.2 and this folder's README.md.
Passing this gate: fill the front matter, open a PR titled `[MCORE-52] FW-MOT · review: gate`, then run
`python3 tools/unit.py advance FW-MOT` in the same PR so `unit.yaml` moves to the next stage.

Approved by the owner on 2026-12-14 (Orca item comment "they all look good"); open questions answered by the
Project Manager on the owner's delegation (review.md, "Review outcome").
