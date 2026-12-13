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
