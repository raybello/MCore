# WIO-PAL calcs

| File | What | Run |
|---|---|---|
| `pal_params.py` | every number of the design | — |
| `pal_calcs.py` → `pal_calcs_output.txt` | A optics, B Monte Carlo centre/flat fit, C orientation chain, D cycle time, E spindle and vacuum, F clearance to WIO-CAS, G safety and mass | `python3 pal_calcs.py > pal_calcs_output.txt` |

The arm check is shared with WIO-CAS: `../../../cassette-load-port/02-design/calcs/wio_arm_check.py`.
