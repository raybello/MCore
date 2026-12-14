# CTS-SPN calculations

| Script | Output | Content |
|---|---|---|
| `cts_params.py` | — | every design parameter, shared by the CAD and the calcs |
| `cts_calcs.py` | `cts_calcs_output.txt` | A placement, B speed and drive, C vacuum chuck, D hand-off (ICD-03), E strength and rotating-part safety, F dispense, G vapour/LEL, H power, I mass and cost, J cycle time (27 checks) |
| `cts_arm_check.py` | `cts_arm_check_output.txt` | ARM-INT pose study (PR #34, d656dca) re-run with this unit's bodies: end-point method and a path check every 4 mm |

`cts_calcs.py` needs only Python 3 (reads `../cad/cad_report.json` and `../bom.csv`). `cts_arm_check.py` needs numpy and
the ARM-INT calcs folder (`stations/arm-station/units/arm-integration/02-design/calcs`, on main once PR #34 merges;
pass another path as the first argument).
