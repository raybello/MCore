# PRC-RCP · Process recipes

| | |
|---|---|
| Plane | [MCORE-58](https://plane.raybello.com/voltpak/browse/MCORE-58/) |
| Release by gate | M4 |
| Kind | process |

Current stage: see `unit.yaml`. Lifecycle and rules: plan.md section 12.2 and AGENTS.md.
Work only in the folder of the current stage; later stage folders stay empty until `python3 tools/unit.py advance PRC-RCP`.

## What is here
* `01-requirements/requirements.md` — R01–R07 (plan.md 7.5.1) made verifiable, R08–R14 derived; trace to SYS and the
  station units.
* `02-design/design.md` — starting windows per step, DOE plan, SPC plan, acceptance criteria, freeze and signing,
  SW-ORC alignment, safety, cost, Q table.
* `02-design/recipes/prc-tv1.yaml` — draft TV-1 recipe in the SW-ORC format (validated, dry-run on the twin);
  `process-windows.yaml` — every process parameter with nominal, window, source and how it reaches SW-ORC.
* `02-design/doe/doe-matrix.csv` — every DOE run (generated); `02-design/calcs/` — scripts and outputs; `02-design/img/`
  — generated visuals.

![PRC-RCP process flow](02-design/img/process_flow.png)
