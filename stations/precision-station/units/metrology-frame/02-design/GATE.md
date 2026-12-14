---
gate: 02-design
status: passed        # open | passed
approved_by: agent:claude-prs-mfr
date: 2026-12-14
evidence:
  - stations/precision-station/units/metrology-frame/02-design/design.md
  - stations/precision-station/units/metrology-frame/02-design/bom.csv
  - stations/precision-station/units/metrology-frame/02-design/calcs/README.md
  - stations/precision-station/units/metrology-frame/02-design/calcs/bridge_fea_results.md
  - stations/precision-station/units/metrology-frame/02-design/calcs/thermal_drift_results.md
  - stations/precision-station/units/metrology-frame/02-design/calcs/budgets_results.md
  - stations/precision-station/units/metrology-frame/02-design/cad/frame.py
  - stations/precision-station/units/metrology-frame/02-design/cad/step/parts_report.md
---
# Gate 02-design · PRS-MFR

Re-passed 2026-12-14 for design rev. B (plan v1.2); rev. A passed 2026-12-13 (PR #7).

| Criterion | Evidence |
|---|---|
| design.md answers every requirement (R01–R12) with numbers | design.md § 3 |
| CAD committed, STEP for every made part | cad/frame.py → cad/step/MFR-*.step, assembly STEP at the nominal 272.5 mm setting, SVG views, clearance checks |
| Calcs committed with sources | calcs/params.py (sources per constant), bridge FEA (R04, R09), thermal (R06), budgets (R02, R05, R07, R11, SYS-001 height) |
| bom.csv valid, legal routes, inside envelopes | bom.csv (18 rows, routes incl. `jlcpcb` for the columns); `python3 tools/gate_check.py PRS-MFR` = 0 violations |

Carried to review (design.md § 9, review.md): f1 196 Hz at the 310 mm setting, foot-joint stiffness (tap test),
isolator calculator run, PRS-FST envelope vs the 210 mm span, granite insert installation, column quotes, PBC
stage mass and geometry. The 03-review gate is human-only.
