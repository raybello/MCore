---
gate: 02-design
status: passed        # open | passed
approved_by: agent:claude-saf-haz  # agent:<name> for agent gates; a human id from 00-program/people.yaml for review/release
date: 2026-12-13      # YYYY-MM-DD
evidence: [platform/safety/units/hazard-analysis/02-design/design.md, platform/safety/units/hazard-analysis/02-design/fmea.md, platform/safety/units/hazard-analysis/02-design/fmea.csv, platform/safety/units/hazard-analysis/02-design/interlocks.md, platform/safety/units/hazard-analysis/02-design/sds-library.md, platform/safety/units/hazard-analysis/02-design/ppe.md, platform/safety/units/hazard-analysis/02-design/sops.md, platform/safety/units/hazard-analysis/02-design/compliance-path.md, platform/safety/units/hazard-analysis/02-design/calcs/README.md, platform/safety/units/hazard-analysis/02-design/calcs/safety_calcs.py, platform/safety/units/hazard-analysis/02-design/calcs/fmea_build.py, platform/safety/units/hazard-analysis/02-design/bom.csv]  # repo paths or URLs proving each exit criterion
---
# Gate 02-design · SAF-HAZ

Exit criteria: see plan.md section 12.2 and this folder's README.md.
Passing this gate: fill the front matter, open a PR titled `[MCORE-60] SAF-HAZ · design: gate`, then run
`python3 tools/unit.py advance SAF-HAZ` in the same PR so `unit.yaml` moves to the next stage.
