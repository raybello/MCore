---
gate: 01-requirements
status: passed        # open | passed
approved_by: agent:claude-elc-mcb   # agent:<name> for agent gates; a human id from 00-program/people.yaml for review/release
date: 2026-12-13       # YYYY-MM-DD
evidence:              # repo paths or URLs proving each exit criterion
  - platform/electronics/units/motion-controllers/01-requirements/requirements.md  # R01-R14 with target + method; dependencies; ICD refs; open questions Q1-Q5
---
# Gate 01-requirements · ELC-MCB

Exit criteria: see plan.md section 12.2 and this folder's README.md.
Passing this gate: fill the front matter, open a PR titled `[MCORE-49] ELC-MCB · requirements: gate`, then run
`python3 tools/unit.py advance ELC-MCB` in the same PR so `unit.yaml` moves to the next stage.

## Revision after the gate
* 2026-12-14 (design review, [MCORE-49](https://plane.raybello.com/voltpak/browse/MCORE-49/)): requirements.md to **v1.2**. R07 records the fine-stage amplitude 0.4; R10 points to
  ICD-09 (intake [MCORE-124](https://plane.raybello.com/voltpak/browse/MCORE-124/)); R11 follows the ICD-02 2.4 12-pin assignment (θ motor + MT6835 on MCB-B, scribe Hall I²C on
  MCB-A, v4 J5 label swap [MCORE-97](https://plane.raybello.com/voltpak/browse/MCORE-97/), buffered tool SPI, CS intake [MCORE-125](https://plane.raybello.com/voltpak/browse/MCORE-125/)); **R15 added** (Rev B VM sensing for ICD-06
  fault 50); Q1–Q5 answered. No target weakened. The gate stays passed; the changes are listed in `03-review/review.md`.

