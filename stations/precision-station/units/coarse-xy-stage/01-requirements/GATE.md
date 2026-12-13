---
gate: 01-requirements
status: passed        # open | passed
approved_by: agent:claude-prs-cxy   # agent:<name> for agent gates; a human id from 00-program/people.yaml for review/release
date: 2026-12-13       # YYYY-MM-DD
evidence:              # repo paths or URLs proving each exit criterion
  - stations/precision-station/units/coarse-xy-stage/01-requirements/requirements.md  # R01-R13: ID, target, method
  - stations/precision-station/units/coarse-xy-stage/01-requirements/requirements.md#dependencies
  - stations/precision-station/units/coarse-xy-stage/01-requirements/requirements.md#interfaces  # ICD-01, ICD-06, proposed ICD-08
  - https://plane.raybello.com/voltpak/projects/0d9b3b81-2fe0-437f-85ee-b8d6bede4d3c/issues/  # MCORE-23, open questions Q1-Q5
---
# Gate 01-requirements · PRS-CXY

Exit criteria: see plan.md section 12.2 and this folder's README.md.
Passing this gate: fill the front matter, open a PR titled `[MCORE-23] PRS-CXY · requirements: gate`, then run
`python3 tools/unit.py advance PRS-CXY` in the same PR so `unit.yaml` moves to the next stage.

## Exit criteria check
| Criterion | Evidence |
|---|---|
| every requirement has ID, target and verification method | requirements.md R01–R13 (gate_check passes) |
| dependencies listed | requirements.md "Dependencies" |
| interfaces reference an ICD | requirements.md "Interfaces": ICD-01, ICD-06; station-internal interfaces proposed as ICD-08 (PR description) |
| open questions resolved or raised | Q1–Q5 raised to the owner on MCORE-23 and in the PR; none block design |
