---
gate: 02-design
status: passed        # open | passed
approved_by: agent:claude-prs-mfr
date: 2026-12-13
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

| Criterion | Evidence |
|---|---|
| design.md answers every requirement (R01–R12) with numbers | design.md § 3 |
| CAD committed, STEP for every made part | cad/frame.py → cad/step/MFR-*.step, assembly STEP, SVG views; no interferences at clear height 90 and 140 mm |
| Calcs committed with sources | calcs/params.py (sources per constant), bridge FEA (R04, R09), thermal (R06), budgets (R02, R05, R07, R11) |
| bom.csv valid, legal routes, inside envelopes | bom.csv (22 rows); `python3 tools/gate_check.py PRS-MFR` = 0 violations |

Open items carried to review (UNVERIFIED, listed in design.md § 9): isolator part number, foot-joint stiffness
(R09 sensitivity), Carvera Z clearance for the column setup, granite insert edge distance, sibling payload
allocations, cost quotes. The 03-review gate is human-only.
