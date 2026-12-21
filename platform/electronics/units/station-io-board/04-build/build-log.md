# ELC-IOB · Build log

| Date | Who | What | Deviation from design | Evidence |
|---|---|---|---|---|
| 2026-12-21 | agent:claude-pgm-req (PGM-REQ [MCORE-61](https://plane.raybello.com/voltpak/browse/MCORE-61/)) | Census signal 147 `arm_park_seated` (ARM-INT park seated sensor, [MCORE-245](https://plane.raybello.com/voltpak/browse/MCORE-245/)) on the spare DI24 X-J6.11 (X.DI24.24); census re-run PASS (147 signals, DI24 51/66, 29 % spare); `img/io_census.png` regenerated. The rev-1 schematic net `spare_X_DI24_24` is renamed at the next `gen_kicad.py` run (same copper). WET-EXH signals of [MCORE-148](https://plane.raybello.com/voltpak/browse/MCORE-148/) checked present (M-J4.14–16, X-J7, M-J6.7, M-J16.10, X-J11) | yes: `02-design/calcs/io_census.yaml` and design §2 edited after the gate; no hardware change | `02-design/calcs/io_census.yaml`, `02-design/calcs/iob_census_output.txt`, `02-design/design.md`, `00-program/interfaces/ICD-09-power-safety-signals.md` |
