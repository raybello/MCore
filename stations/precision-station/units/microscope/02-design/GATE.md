---
gate: 02-design
status: passed
approved_by: agent:claude-prs-opt
date: 2026-12-13
evidence:
  - stations/precision-station/units/microscope/02-design/design.md  # every R01-R15 addressed
  - stations/precision-station/units/microscope/02-design/calcs/optics_results.md
  - stations/precision-station/units/microscope/02-design/calcs/mass_heat.md
  - stations/precision-station/units/microscope/02-design/cad/build_cad.py
  - stations/precision-station/units/microscope/02-design/cad/opt_body.step
  - stations/precision-station/units/microscope/02-design/cad/opt_backplate.step
  - stations/precision-station/units/microscope/02-design/cad/opt_bs_insert.step
  - stations/precision-station/units/microscope/02-design/cad/prs_opt_assembly.step
  - stations/precision-station/units/microscope/02-design/bom.csv  # legal routes, sizes within envelopes
---
# Gate 02-design · PRS-OPT

Exit criteria: see plan.md section 12.2 and this folder's README.md.
Passing this gate: fill the front matter, open a PR titled `[MCORE-26] PRS-OPT · design: gate`, then run
`python3 tools/unit.py advance PRS-OPT` in the same PR so `unit.yaml` moves to the next stage.

## Revision after the gate
* 2026-12-14 (design review, [MCORE-26](https://plane.raybello.com/voltpak/browse/MCORE-26/)): design.md "Changes since the 02-design gate" O1–O11 and new calc
  `calcs/review_checks.py` → `calcs/review_checks_results.md` (face pattern vs PRS-MFR, seat-face fiducials, flatness
  map, tracking wording); R16 section added; `bom.csv` OPT-GRID shortlist and order notes. **No CAD geometry changed.**
  The gate stays passed; decisions in `03-review/review.md`.

