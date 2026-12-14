---
gate: 02-design
status: passed        # open | passed
approved_by: agent:claude-prs-cxy   # agent:<name> for agent gates; a human id from 00-program/people.yaml for review/release
date: 2026-12-13       # YYYY-MM-DD
evidence:              # repo paths or URLs proving each exit criterion
  - stations/precision-station/units/coarse-xy-stage/02-design/design.md                      # section 5 traces R01-R13
  - stations/precision-station/units/coarse-xy-stage/02-design/cad/cxy_parts.py               # parametric CAD -> cad/step/*.step
  - stations/precision-station/units/coarse-xy-stage/02-design/cad/check_clearance.py         # 0 interferences at 9 travel corners
  - stations/precision-station/units/coarse-xy-stage/02-design/calcs/encoder_field_results.md
  - stations/precision-station/units/coarse-xy-stage/02-design/calcs/cxy_budgets_results.md
  - stations/precision-station/units/coarse-xy-stage/02-design/calibration-procedure.md
  - stations/precision-station/units/coarse-xy-stage/02-design/bom.csv                        # legal routes, inside envelopes (gate_check)
---
# Gate 02-design · PRS-CXY

Exit criteria: see plan.md section 12.2 and this folder's README.md.
Passing this gate: fill the front matter, open a PR titled `[MCORE-23] PRS-CXY · design: gate`, then run
`python3 tools/unit.py advance PRS-CXY` in the same PR so `unit.yaml` moves to the next stage.

## Exit criteria check
| Criterion | Evidence |
|---|---|
| design.md answers every requirement | design.md section 5, R01–R13 (gate_check: none missing) |
| CAD committed | `cad/cxy_parts.py` + 9 part STEPs + assembly STEP; clearance check 0 |
| bom.csv valid, legal routes, inside envelopes | gate_check 0 violations |
| calcs committed | `calcs/` (2 scripts + generated results) |

## Carried into the design review (owner decides)
* **R03 50 % rule not met** with 2.5–3 kg-rated stages (Q2) — design answers it with numbers but cannot meet it
  without a different stage or an ADR.
* Stage dimensions UNVERIFIED (placeholders): regenerate CAD after receipt before any milling.
* Q1 (over-travel reading), Q3 (ballscrew vs T6), Q4 (encoder board), Q5 (glass scale certificate).

## Revision after the gate
* 2026-12-14 (design review, [MCORE-23](https://plane.raybello.com/voltpak/browse/MCORE-23/)): design.md section 0,
  changes C1–C12. Stage = PBC BE111S-B0601-50, `stage_params.yaml` placeholders redone; MGN rail add-on designed as a
  ready option (`guide: mgn_addon`, flagged: seat z 70 → 86); base plate to ICD-08 8.3, top plate to ICD-08 8.4 (Ø140,
  144 g); X stop dog; clearance check 0 interferences for both options (`cad/check_clearance_output.txt`); budgets
  re-run (R03 met for M1, v1.0 depends on the weighed stage; R04 1.36 µm, R05 ±2.05 µm); encoder gap 0.95 mm
  (37–46 mT over the band). The gate stays passed; the changes are listed in `03-review/review.md`.
