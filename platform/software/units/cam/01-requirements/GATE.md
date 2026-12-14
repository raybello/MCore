---
gate: 01-requirements
status: passed
approved_by: agent:claude-sw-cam
date: 2026-12-14
evidence:
  - platform/software/units/cam/01-requirements/requirements.md  # R01-R14 each with ID, target, method; R01-R05 word for word from plan.md 7.4.3
  - platform/software/units/cam/01-requirements/requirements.md#dependencies  # ICD-03/05/06/08, SW-VIS, SW-ORC, FW-MOT, PRS-T1S, PRC-RCP, PRC-TVY
  - platform/software/units/cam/01-requirements/requirements.md#open-questions-each-with-the-recommended-answer-full-list-in-the-pr-and-designmd  # Q1-Q4 with defaults; ICD changes go to PGM-REQ
  - platform/software/units/cam/unit.yaml  # depends_on
---
# Gate 01-requirements · SW-CAM

Exit criteria: see plan.md section 12.2 and this folder's README.md.
Passing this gate: fill the front matter, open a PR titled `[MCORE-56] SW-CAM · requirements: gate`, then run
`python3 tools/unit.py advance SW-CAM` in the same PR so `unit.yaml` moves to the next stage.
