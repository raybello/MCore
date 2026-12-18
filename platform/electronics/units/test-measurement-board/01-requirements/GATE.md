---
gate: 01-requirements
status: passed        # open | passed
approved_by: agent:gemini-elc-tmb  # agent:<name> for agent gates; a human id from 00-program/people.yaml for review/release
date: 2026-12-17      # YYYY-MM-DD
evidence: [platform/electronics/units/test-measurement-board/01-requirements/requirements.md, 00-program/requirements/system-requirements.md, 00-program/interfaces/ICD-01-station-deck.md, 00-program/interfaces/ICD-02-tool-dock.md, 00-program/interfaces/ICD-05-dft-pad-array.md, 00-program/interfaces/ICD-06-device-protocols.md, 00-program/interfaces/ICD-07-utilities.md, platform/software/units/orchestrator/02-design/orc/mcore_orc/devices/tmb.py, stations/precision-station/units/tool-probe/02-design/design.md]  # repo paths or URLs proving each exit criterion
---
# Gate 01-requirements · ELC-TMB

Exit criteria: see plan.md section 12.2 and this folder's README.md.
Passing this gate: fill the front matter, open a PR titled `[MCORE-51] ELC-TMB · requirements: gate`, then run
`python3 tools/unit.py advance ELC-TMB` in the same PR so `unit.yaml` moves to the next stage.

Requirements gate passed 2026-12-17: baseline `ELC-TMB-R01`…`R04` (`plan.md` v1.2, `SYS-009` / `G-06`) and derived `ELC-TMB-R05`…`R14` traced to `ICD-01`/`02`/`05`/`06`/`07`, `PRS-T2P`, `PRS-DCK`, `ELC-PWR`, `SW-ORC` `devices/tmb.py`, `ADR-0018`, `ADR-0024` (`MCORE-257`), and IEC/UL 61010-1.
