# CUR-HOT calculations

| Script | Output | Content |
|---|---|---|
| `cur_params.py` | — | every design parameter, shared by the CAD, the calcs and the renders |
| `cur_thermal.py` | `cur_thermal_output.txt`, `../img/thermal_*.png` | T1 thermal mass, T2 2-D uniformity (plate + wafer, heater scan), T3 heat-up, T4 jet cooling (Martin 1977), T5 wafer on the pins, T6 profiles and changeovers, T7 housing and lid temperatures, T8 over-temperature chain, T9 heater sheath, T10 cycle time (13 checks) |
| `cur_calcs.py` | `cur_calcs_output.txt` | A placement and zone proof, D hand-off geometry (ICD-03), S strength and mechanisms, E electrical, F chemicals/purge, I mass and cost (21 checks) |
| `cur_arm_check.py` | `cur_arm_check_output.txt`, `cur_arm_check_traces.json` | ARM-INT pose study (PR #34) re-run with this unit's bodies: CUR path scan (C), moved rack slots (S), CTS-SPN path (K), WIO paths past CUR (W), every target (E/P) |

`cur_calcs.py` needs only Python 3 (reads `../cad/cad_report.json` and `../bom.csv`). `cur_thermal.py` needs numpy,
scipy and matplotlib. `cur_arm_check.py` needs numpy and the ARM-INT calcs folder
(`stations/arm-station/units/arm-integration/02-design/calcs`; pass another path as the first argument), ~3 min.
