# ARM-WEE calcs

| File | What | Run |
|---|---|---|
| `wee_params.py` | every design number and the Fp ↔ Fm transform (ARM-INT fork pose + ARM-ATC 5° wedge) | imported |
| `wee_calcs.py` → `wee_calcs_output.txt` | sections A–P: geometry vs ICD-03, pads, retention, vacuum circuit, strength, sag, wafer, cassette, hot wafers, ESD, mass, retreats, rack, 61010-1, cost | `python3 wee_calcs.py > wee_calcs_output.txt` (numpy; needs `../cad/cad_report.json`) |
| `wee_arm_check.py` → `wee_arm_check_output.txt`, `wee_arm_check_traces.json` | every hand-off path and the rack pick with the designed fork and the wafer on the ARM-INT model, FRM-ENC scene (H, W, V, P, K, K2) | `python3 wee_arm_check.py > wee_arm_check_output.txt` (numpy, matplotlib; ~10 min) |

Order: `../cad/wee_cad.py` (writes `cad_report.json`), then `wee_calcs.py`, `wee_arm_check.py`, `../img/render_wee.py`.
