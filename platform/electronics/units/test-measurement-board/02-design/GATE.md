---
gate: 02-design
status: passed        # open | passed
approved_by: agent:gemini-elc-tmb  # agent:<name> for agent gates; a human id from 00-program/people.yaml for review/release
date: 2026-12-17      # YYYY-MM-DD
evidence: [platform/electronics/units/test-measurement-board/02-design/design.md, platform/electronics/units/test-measurement-board/02-design/bom.csv, platform/electronics/units/test-measurement-board/02-design/calcs/tmb_params.py, platform/electronics/units/test-measurement-board/02-design/calcs/tmb_calcs.py, platform/electronics/units/test-measurement-board/02-design/calcs/tmb_calcs_output.txt, platform/electronics/units/test-measurement-board/02-design/cad/tmb_cad.py, platform/electronics/units/test-measurement-board/02-design/cad/tmb_cad_output.txt, platform/electronics/units/test-measurement-board/02-design/cad/export/ELC-TMB.step, platform/electronics/units/test-measurement-board/02-design/cad/export/ELC-TMB.glb, platform/electronics/units/test-measurement-board/02-design/cad/export/TMB-BAS.step, platform/electronics/units/test-measurement-board/02-design/cad/export/TMB-COV.step, platform/electronics/units/test-measurement-board/02-design/img/tmb_iso_open.png, platform/electronics/units/test-measurement-board/02-design/img/tmb_assembly.png, platform/electronics/units/test-measurement-board/02-design/img/tmb_cell_context.png, 00-program/layout/placements.yaml, 00-program/layout/materials.yaml, 00-program/bom/cost-allocations.md]  # repo paths or URLs proving each exit criterion
---
# Gate 02-design · ELC-TMB

Exit criteria: see plan.md section 12.2 and this folder's README.md.
Passing this gate: fill the front matter, open a PR titled `[MCORE-51] ELC-TMB · design: gate`, then run
`python3 tools/unit.py advance ELC-TMB` in the same PR so `unit.yaml` moves to the next stage.

Design gate passed 2026-12-17: all 14 requirements (`ELC-TMB-R01`…`R14`) verified by Python calculations `[A]`–`[G]` and CadQuery BRep checks `[CAD]`. Replaces the final `"no CAD"` placeholder in `00-program/layout/placements.yaml` with lean `ELC-TMB.glb` (`82.9 KB`, `2,552 faces`). Open design questions `Q1`–`Q4` (incl. `$234.50` vs `$200` allocation and MV cost-down levers) carried into `03-review/review.md` for PM decision.
