---
gate: 01-requirements
status: passed
approved_by: agent:claude-prs-opt
date: 2026-12-13
evidence:
  - stations/precision-station/units/microscope/01-requirements/requirements.md  # R01-R15 each with ID, target, method
  - stations/precision-station/units/microscope/01-requirements/requirements.md#interfaces  # ICD-02/03/06/07 references
  - stations/precision-station/units/microscope/01-requirements/requirements.md#dependencies
  - stations/precision-station/units/microscope/unit.yaml  # depends_on
---
# Gate 01-requirements · PRS-OPT

Exit criteria: see plan.md section 12.2 and this folder's README.md.
Passing this gate: fill the front matter, open a PR titled `[MCORE-26] PRS-OPT · requirements: gate`, then run
`python3 tools/unit.py advance PRS-OPT` in the same PR so `unit.yaml` moves to the next stage.

## Revision after the gate
* 2026-12-14 (design review, [MCORE-26](https://plane.raybello.com/voltpak/browse/MCORE-26/)): requirements.md to **v1.2**.
  R03 and R07 worded as plan.md v1.2 (R07: 20 nm RMS on means of ≤ 25 frames, change 30); R11 gets the hole positions
  of ICD-08 8.6; R12 (1.5 kg, rev. B) and the camera ≈ 3 W toward SYS-013 accepted; **R16 added** (autofocus flatness
  map of the chuck seat, owner decision 33); LED interface decided (LDD-1000HS on 24 V, analog DIM from ELC-IOB);
  Q1–Q4 closed. No target weakened. The gate stays passed; the changes are listed in `03-review/review.md`.
