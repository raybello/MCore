# WIO-CAS calcs

| File | What | Run |
|---|---|---|
| `cas_params.py` | every number of the design (imported by the CAD, the calcs and the arm check) | — |
| `cas_calcs.py` → `cas_calcs_output.txt` | A standard cassette vs the fork, B pitch, C retreat, D kinematic seat and CG, E shelf strength, F first-pick budget, G mass/ESD/61010-1 | `python3 cas_calcs.py > cas_calcs_output.txt` |
| `wio_arm_check.py` → `wio_arm_check_output.txt`, `wio_arm_check_traces.json` | ARM-INT model with the designed fork and wafer: every WIO-CAS slot and the WIO-PAL path (V), neighbours with the WIO bodies (N). Shared by WIO-PAL | `python3 wio_arm_check.py > wio_arm_check_output.txt` (~10 min) |

Use the shared CAD venv `/Users/raybello/.venvs/mcore-cad` (AGENTS.md 7a).
