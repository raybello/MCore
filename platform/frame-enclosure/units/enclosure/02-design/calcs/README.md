# FRM-ENC calcs

| File | What | Run |
|---|---|---|
| `enc_params.py` | every dimension and input, cited (single source for CAD, calcs and the arm check) | — |
| `enc_calcs.py` → `enc_calcs_output.txt` | A air, B heat load, C noise, D fragments, E strength, F timing, G height, M mass, K cost, L light | `python3 enc_calcs.py > enc_calcs_output.txt` (stdlib; reads `../cad/enc_parts.json` and `../bom.csv`) |
| `enc_arm_check.py` → `enc_arm_check_output.txt`, `enc_arm_check_traces.json` | calc R: every ARM-INT hand-off path with the enclosure bodies (R10) | `python3 enc_arm_check.py > enc_arm_check_output.txt` (numpy; ~2 min; uses the ARM-INT, CUR-HOT and WET-EXH calcs on main) |
| `enc_plots.py` | `../img/arm_clearance.png`, `../img/air_balance.png` | `python3 enc_plots.py` (matplotlib) |

Order: `../cad/enc_cad.py` first (writes `enc_parts.json`), then `enc_calcs.py`, `enc_arm_check.py`, `enc_plots.py`.
Python env: `pip install -r tools/requirements.txt matplotlib`.
