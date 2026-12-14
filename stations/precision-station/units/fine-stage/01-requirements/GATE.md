---
gate: 01-requirements
status: passed        # open | passed
approved_by: agent:claude-prs-fst  # agent:<name> for agent gates; a human id from 00-program/people.yaml for review/release
date: 2026-12-13      # YYYY-MM-DD
evidence: [stations/precision-station/units/fine-stage/01-requirements/requirements.md]  # repo paths or URLs proving each exit criterion
---
# Gate 01-requirements · PRS-FST

Exit criteria: see plan.md section 12.2 and this folder's README.md.
Passing this gate: fill the front matter, open a PR titled `[MCORE-24] PRS-FST · requirements: gate`, then run
`python3 tools/unit.py advance PRS-FST` in the same PR so `unit.yaml` moves to the next stage.

## Revision after the gate
* 2026-12-14 (design review, [MCORE-24](https://plane.raybello.com/voltpak/browse/MCORE-24/)): requirements.md to **v1.2**.
  R10 matches plan.md v1.2 6.1.3 (3-ball seat, bolts and dowels per ICD-08); R11 allocation refers to PRS-CXY-R03
  ≤ 2.45 kg; notes for R02 (20 nm RMS on means of ≤ 25 frames), R05 (M1 risk accepted), R06 (G-09, intake
  [MCORE-117](https://plane.raybello.com/voltpak/browse/MCORE-117/)), R10 (ICD-08, 8 N), R11 (motor fixed); Q3/Q4 closed.
  No target weakened. The gate stays passed; the changes are listed in `03-review/review.md`.
