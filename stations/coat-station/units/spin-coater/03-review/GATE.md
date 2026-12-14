---
gate: 03-review
status: passed        # open | passed
approved_by: raybello  # agent:<name> for agent gates; a human id from 00-program/people.yaml for review/release
date: 2026-12-14      # YYYY-MM-DD
evidence: [https://github.com/raybello/MCore/pull/51, stations/coat-station/units/spin-coater/03-review/review.md, stations/coat-station/units/spin-coater/02-design/calcs/cts_arm_check_output.txt]  # repo paths or URLs proving each exit criterion
---
# Gate 03-review · CTS-SPN

Exit criteria: see plan.md section 12.2 and this folder's README.md.
Passing this gate: fill the front matter, open a PR titled `[MCORE-38] CTS-SPN · review: gate`, then run
`python3 tools/unit.py advance CTS-SPN` in the same PR so `unit.yaml` moves to the next stage.

Approved by the Project Manager under owner delegation (2026-12-14) after Q1 was fixed (≥ 20 mm along the whole
arm path); decisions Q1–Q10 in `review.md`. Owner item [MCORE-149](https://plane.raybello.com/voltpak/browse/MCORE-149/).
