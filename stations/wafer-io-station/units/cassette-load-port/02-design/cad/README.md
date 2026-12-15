# WIO-CAS CAD

`cas_cad.py` (CadQuery 2.8) builds every part from `../calcs/cas_params.py` and writes:

| File | Frame | What |
|---|---|---|
| `export/WIO-CAS.step` (+ `.glb`) | Fu: slot-1 wafer centre on the deck top, bench axes | carrier, nest, WIO base plate, bar parked (ADR-0018 export, placement in `placements.yaml`) |
| `WIO-CAS_loaded.step` | Fu | the same with 5 wafers and the retaining bar in (renders) |
| `WIO-CAS-M01/M02/M03/M04/M06/P01/P02/B01.step` | Fu / Fc | made parts for the BOM |
| `cad_report.json`, `cas_cad_output.txt` | — | masses, placement checks (C), ICD-03 §3.3 proud check (I), hand-off sweep with the ARM-WEE fork (H) |

`wio_clearance.py`: surface-sample + KD-tree screening and the exact BRepExtrema value, shared with WIO-PAL.
`place(s)` is the `tools/render.py gif --script` hook. Run: `python3 cas_cad.py > cas_cad_output.txt` (~30 min with H).
