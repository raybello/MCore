# WIO-PAL CAD

`pal_cad.py` (CadQuery 2.8) builds every part from `../calcs/pal_params.py` and writes:

| File | Frame | What |
|---|---|---|
| `export/WIO-PAL.step` (+ `.glb`) | Fu: spindle axis on the deck top, bench axes | the prealigner (ADR-0018 export) |
| `WIO-PAL_loaded.step` | Fu | with a wafer on the chuck |
| `WIO-PAL-M01…M07.step` | Fu | made parts for the BOM |
| `cad_report.json`, `pal_cad_output.txt` | — | masses, placement (C), ICD-03 §3.3 (I), hand-off sweep with the ARM-WEE fork incl. WIO-CAS (H) |

`place(s)` is the `tools/render.py gif --script` hook. Run: `python3 pal_cad.py > pal_cad_output.txt`.
