# ARM-WEE CAD

`wee_cad.py` (CadQuery 2.8) builds every part from `../calcs/wee_params.py` and writes:

| File | Frame | What |
|---|---|---|
| `export/ARM-WEE.step`, `export/ARM-WEE.glb` | Fm (ARM-ATC interface T, +Z toward the flange) | the fork + its ATC-TP plate (reference, with the requested U1 bore); placement: rack slot 5 (ADR-0018) |
| `ARM-WEE_handoff.step` | Fp (paddle frame, level) | the fork with a 100 mm wafer (renders) |
| `ARM-WEE-M01.step`, `ARM-WEE-M02.step`, `ARM-WEE-P01.step` | M01 in Fm, M02 / P01 in Fp | made parts for the BOM |
| `cad_report.json`, `wee_cad_output.txt` | — | volumes, masses, bounding boxes, CG, and the ICD checks (thickness, root line, tine tips, keep-out, PRS dock height, key access, rack-post columns) |

`place(s)` is the `tools/render.py gif --script` hook for the hand-off GIF. Run: `python3 wee_cad.py > wee_cad_output.txt`.
