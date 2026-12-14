# PRS-DCK · Build log

| Date | Who | What | Deviation from design | Evidence |
|---|---|---|---|---|
| 2026-12-14 | agent:claude-pgm-bom | DCK-BAR JLCPCB CNC package (STEP, drawing PDF, renders) in `jlcpcb/`; `bom-changes.csv`; order draft ORD-018 (owner places it by 2026-12-18) | Route mill-carvera → jlcpcb. JLC STEP differs from `02-design/cad/DCK-BAR.step`: the 6 lead-in posts are rebuilt as `design.md` 2 states (straight to z 41.5, 45° × 3 chamfer to 44.5; the design STEP chamfered the whole 4 mm post and topped out at 42.5), and 2 × M2 holes for the DCK-CUP flange screws (cup Ø2.2 at R9, bom C-SCR M2 × 6 × 2) are added; still inside the design's clearance checks (inner faces 0.5 mm off the 56 × 56 ball plate, post top 0.96 mm under the ICD-04 tool plate). | `jlcpcb/DCK-BAR.step`, `jlcpcb/DCK-BAR.pdf`, `jlcpcb/DCK-BAR_renders.png`, `bom-changes.csv` |
