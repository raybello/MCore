# ELC-PWR calcs

| File | What | Run |
|---|---|---|
| `pwr_params.py` | every input number with its source (DS / ICD / unit / ASSUMPTION; UNVERIFIED marked) | imported |
| `pwr_calcs.py` → `pwr_calcs_output.txt` | A power budget, B fusing and coordination, C response time, D arm Cat 1 timing, E SAFETY-OK and status, F thermal, G clearance/creepage and PE, H leakage, I PL/PFHd, J heater cutoff, K space, L mass, M cost; flags list at the end | `python3 pwr_calcs.py > pwr_calcs_output.txt` |
| `pwr_arm_check.py` → `pwr_arm_check_output.txt`, `../img/arm_clearance.png` | N: ARM-INT pose study on main walked on every path vs the ELC-PWR bodies in the cell; free-jog reach; park | from the repo root, numpy + matplotlib, ~5 min |

Python 3.12 with `tools/requirements.txt` (+ matplotlib for the plot).
