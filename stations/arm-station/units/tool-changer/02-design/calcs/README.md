# ARM-ATC calcs

| File | What | Run |
|---|---|---|
| `atc_params.py` | every design number (shared with `../cad/atc_cad.py`) | imported |
| `atc_calcs.py` → `atc_calcs_output.txt` | A loads, B clamp, C strength, D drive torque, E fail-safe, F repeatability, G capture, H life, I mass, J electrical, K pneumatics, L 61010-1 | `python3 atc_calcs.py > atc_calcs_output.txt` (numpy; reads `../cad/cad_report.json`) |
| `atc_arm_check.py` → `atc_arm_check_output.txt`, `atc_arm_check_traces.json` | ARM-INT pose study with the designed master: L stack length, R rack couple/decouple paths, D PRS dock with the 3° rock, E every other hand-off vs ARM-INT's allocation | `python3 atc_arm_check.py > atc_arm_check_output.txt` (numpy, ~3 min; uses the ARM-INT and CUR-HOT calcs on main) |
