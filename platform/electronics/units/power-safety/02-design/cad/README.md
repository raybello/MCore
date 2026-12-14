# ELC-PWR CAD

* `pwr_cad.py` (CadQuery 2.8) → `export/ELC-PWR.step` (ADR-0018 export; unit frame = bench frame, placement [0, 0, 0]),
  `step/ELC-PWR_open.step` (no lid), `step/ELC-PWR_underdeck*.step` (enclosure + operator panel, renders),
  `pwr_cad_output.txt` (part list, interference check, mains spacing check for R17).
* `export/ELC-PWR.glb`: `python3 tools/render.py glb .../export/ELC-PWR.step --unit ELC-PWR`.
* `diagrams.py` → `../img/block_diagram.png`, `../img/safety_wiring.png`, `../img/stop_timing.png`.
* Part names: `pwr_*` power enclosure and contents (move together, service slide-out), `op_*` operator panel,
  `es2_*` wet-side e-stop, `det_*` SF-13 detector.
* Renders (`../img/`): `assembly.png`, `enclosure_open.png`, `cell_context.png` (`tools/assemble_cell.py --png`),
  `service_slide.gif` (`tools/render.py gif ... FRM-BAS.step --move "ELC-PWR:pwr_*" --axis x --range 0 -470 --collide`).

Purchased parts are envelope boxes at datasheet sizes (pwr_params.py; UNVERIFIED ones marked there).
