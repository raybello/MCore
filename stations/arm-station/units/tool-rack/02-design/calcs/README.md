# ARM-RCK calcs

Python 3.12, the shared CAD venv (`/Users/raybello/.venvs/mcore-cad`: numpy, scipy, matplotlib). Run from this folder.

| File | What | Run |
|---|---|---|
| `rck_params.py` | every number of the CAD and the calcs, with its source (collar standard, cradle, magnet, sensor, slots) | imported |
| `rck_model.py` | slot frames, point clouds of the parked tools and cradles, the FRM-ENC scene with ARM-INT's RCK box removed | imported |
| `rck_paths.py` | pick / place path walker on the ARM-INT model with the rack clearance rules (R11) | imported |
| `rck_calcs_lib.py` | magnet pull, vee reactions, tipping, capture (shared with `../img/render_rck.py`) | imported |
| `rck_layout.py` → `rck_layout_output.txt`, `rck_layout_result.json` | slot layout search (design Q2): candidates, tool-to-tool voxels, arm check of the best layouts; the result is frozen in `rck_params.SLOTS` | ~30 min, 8 processes; `rck_layout_cache.pkl` (git-ignored) caches the candidates |
| `rck_calcs.py` → `rck_calcs_output.txt` | sections A–K (seat, retention, forces, contact, strength, repeatability, capture, sensor, mass, safety, cost) | after `../cad/rck_cad.py` |
| `rck_arm_check.py` → `rck_arm_check_output.txt`, `rck_arm_check_traces.json` | sections R, P, H, X, E, B (paths at every slot, parked envelopes, hot surfaces, accessories, every other station's path with the rack present, the ICD-01 baseline) | ~20 min |

Sources: ARM-INT model (`stations/arm-station/units/arm-integration/02-design/calcs`, PR #34), FRM-ENC scene
(`platform/frame-enclosure/units/enclosure/02-design/calcs/enc_arm_check.py`, PR #56), ARM-ATC master and frame
(`stations/arm-station/units/tool-changer/02-design/calcs`, PR #58), ARM-WEE fork (`stations/arm-station/units/
wafer-end-effector/02-design/calcs`, PR #61). Nothing of those is copied: the files are executed up to their first
report section and their functions are used.
