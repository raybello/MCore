---
gate: 01-requirements
status: passed
approved_by: agent:claude-sw-vis
date: 2026-12-13
evidence:
  - platform/software/units/vision/01-requirements/requirements.md  # R01-R14 each with ID, target, method
  - platform/software/units/vision/01-requirements/requirements.md#interfaces  # ICD-02/03/05/06 references
  - platform/software/units/vision/01-requirements/requirements.md#dependencies
  - platform/software/units/vision/01-requirements/requirements.md#open-questions-each-has-a-default-so-design-can-proceed  # Q1-Q6, intake/owner routing
  - platform/software/units/vision/unit.yaml  # depends_on
---
# Gate 01-requirements · SW-VIS

Exit criteria: see plan.md section 12.2 and this folder's README.md.
Passing this gate: fill the front matter, open a PR titled `[MCORE-55] SW-VIS · requirements: gate`, then run
`python3 tools/unit.py advance SW-VIS` in the same PR so `unit.yaml` moves to the next stage.
