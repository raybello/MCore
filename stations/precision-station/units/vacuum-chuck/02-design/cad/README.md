# PRS-CHK CAD

`chk_cad.py` (CadQuery 2.8, Python 3.12) is the source of truth. The STEP files are its output; regenerate them,
do not edit them.

    python3.12 -m venv .venv && .venv/bin/pip install cadquery numpy
    .venv/bin/python chk_cad.py > chk_cad_output.txt

The script reads the PRS-FST seat plate `../../../fine-stage/02-design/cad/FST-TOP_top-plate.step` and checks against it. It prints:
* stack heights;
* part sizes, volumes and masses;
* interference with FST-TOP and its balls;
* interference with the ICD-03 paddle footprint (tines and root, grown by the DR-03 ±1.5 mm paddle error, swept
  from Z_s − 6 to Z_s + 18);
* the wafer against the locators;
* ball–pin tangency.

Last run: `chk_cad_output.txt`, all interference checks 0 mm³.

| STEP | Part | Frame |
|---|---|---|
| `CHK-BOD_chuck-body.step` | chuck body | chuck frame: origin on the axis in the fine-stage seat plane (z = 227.4 mm above the granite), X right, Y back |
| `CHK-LOC_locator.step` | PEEK locator, drawn at azimuth 0° | same |
| `PRS-CHK_assembly.step` | body, 4 locators, 6 vee pins, disc, barb, wafer (Ø100, flat +Y), and for reference FST-TOP + 3 balls | same |
