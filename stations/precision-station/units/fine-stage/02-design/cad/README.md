# PRS-FST CAD

`fst_cad.py` (CadQuery 2.8, Python 3.12) is the source of truth; the STEP files are its output and are regenerated, not edited.

    python3.12 -m venv .venv && .venv/bin/pip install cadquery numpy
    .venv/bin/python fst_cad.py /path/to/MicroManipulatorStepper   # upstream commit 552f773

The run prints the stack heights, part sizes/volumes/masses and a collision check of every MCore part against the
upstream v4 parts (motor mounts, horns swept over ±45°, motor bodies, base block; the moving parts swept over the
work zone r 4.25 mm × Z ±6 mm). Last output: `fst_cad_output.txt` (0 collision points).

| STEP | Part | Frame |
|---|---|---|
| `FST-BAS_base-frame.step` | base frame | all parts in the stage frame (origin = EE centre at neutral, +Z vertical) |
| `FST-EEA_ee-adapter.step` | end-effector corner socket | |
| `FST-TOP_top-plate.step` | chuck seat plate | |
| `FST-SPA_spiral-anchor.step` | vacuum spiral anchor | |
| `PRS-FST_mcore-parts_assembly.step` | all of the above + the 3 seat balls, in place | |

Upstream parts are not redrawn: open `construction/micro_manipulator/Assembly_MicroManipulator.FCStd` (FreeCAD 1.2)
and import the assembly STEP to see them together; the placement chain is documented in `../calcs/fst_calcs.py` §G.
