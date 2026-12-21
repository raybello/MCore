---
gate: 03-review
status: passed        # open | passed
approved_by: raybello  # agent:<name> for agent gates; a human id from 00-program/people.yaml for review/release
date: 2026-12-21      # YYYY-MM-DD
evidence: [https://github.com/raybello/MCore/pull/113, platform/process/units/recipes/03-review/review.md, platform/process/units/recipes/02-design/calcs/prc_calcs_output.txt]  # repo paths or URLs proving each exit criterion
---
# Gate 03-review · PRC-RCP

Exit criteria: see plan.md section 12.2 and this folder's README.md.
Passing this gate: fill the front matter, open a PR titled `[MCORE-58] PRC-RCP · review: gate`, then run
`python3 tools/unit.py advance PRC-RCP` in the same PR so `unit.yaml` moves to the next stage.

Approved by the Project Manager under owner delegation (2026-12-21) after F1 was fixed (Au ploughing onset over Au
0.3–1.5 GPa with sources); decisions Q1–Q16 in `review.md`. Owner item
[MCORE-275](https://plane.raybello.com/voltpak/browse/MCORE-275/) keeps the purchase choices Q1, Q2, Q6.
