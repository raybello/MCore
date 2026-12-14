---
gate: 02-design
status: passed        # open | passed
approved_by: agent:claude-prs-fst  # agent:<name> for agent gates; a human id from 00-program/people.yaml for review/release
date: 2026-12-13      # YYYY-MM-DD
evidence: [stations/precision-station/units/fine-stage/02-design/design.md, stations/precision-station/units/fine-stage/02-design/bom.csv, stations/precision-station/units/fine-stage/02-design/calcs/fst_calcs.py, stations/precision-station/units/fine-stage/02-design/calcs/fst_calcs_output.txt, stations/precision-station/units/fine-stage/02-design/cad/fst_cad.py, stations/precision-station/units/fine-stage/02-design/cad/fst_cad_output.txt, stations/precision-station/units/fine-stage/02-design/cad/PRS-FST_mcore-parts_assembly.step]  # repo paths or URLs proving each exit criterion
---
# Gate 02-design · PRS-FST

Exit criteria: see plan.md section 12.2 and this folder's README.md.
Passing this gate: fill the front matter, open a PR titled `[MCORE-24] PRS-FST · design: gate`, then run
`python3 tools/unit.py advance PRS-FST` in the same PR so `unit.yaml` moves to the next stage.

## Revision after the gate
* 2026-12-14 (design review, [MCORE-24](https://plane.raybello.com/voltpak/browse/MCORE-24/)): design.md "Changes since
  the 02-design gate" F1–F8. Seat preload 8 N (ICD-08 8.5): new calc §K, the Ø10 × 3 magnet reaches 8 N at a 0.45 mm
  gap (0.5 knock-down), kept; seat re-run (1225 MPa, slip margin 34×); moving mass 273 g and sag 5.99 µm unchanged;
  §G aligned with the CAD (interface z 70.0 → seat 227.37, H_w 239.97); R02 test wording; motor fixed (≤ 34 mm,
  17HS3401 class, collar-clamp fallback); R05 M1 risk accepted. CAD geometry unchanged, STEP files not regenerated.
  The gate stays passed; the changes are listed in `03-review/review.md`.
