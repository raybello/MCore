---
gate: 01-requirements
status: passed        # open | passed
approved_by: agent:claude-elc-iob  # agent:<name> for agent gates; a human id from 00-program/people.yaml for review/release
date: 2026-12-15      # YYYY-MM-DD
evidence: [platform/electronics/units/station-io-board/01-requirements/requirements.md, 00-program/interfaces/ICD-06-device-protocols.md, 00-program/interfaces/ICD-07-utilities.md, 00-program/interfaces/ICD-09-power-safety-signals.md, platform/electronics/units/station-io-board/02-design/calcs/io_census.yaml, https://plane.raybello.com/voltpak/browse/MCORE-50/]  # repo paths or URLs proving each exit criterion
---
# Gate 01-requirements · ELC-IOB

Exit criteria: see plan.md section 12.2 and this folder's README.md.
Passing this gate: fill the front matter, open a PR titled `[MCORE-50] ELC-IOB · requirements: gate`, then run
`python3 tools/unit.py advance ELC-IOB` in the same PR so `unit.yaml` moves to the next stage.

Requirements gate passed 2026-12-15: R01–R09 from plan.md v1.2 unchanged; R10–R22 derived from the merged designs,
ICDs and Plane intakes, each with its source and a verification method. Open questions are raised in the design
(§14) and as Plane intakes.
