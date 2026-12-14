# ARM-INT CAD

`arm_int_cad.py` (CadQuery 2.x, Python 3.12) is the source of truth. The STEP files are its output; regenerate
them, do not edit them.

    python3.12 -m venv .venv && .venv/bin/pip install cadquery numpy
    .venv/bin/python arm_int_cad.py > arm_int_cad_output.txt

It reads `../calcs/data/park.json`, which `../calcs/arm_calcs.py` writes (section F2), for the park-rest position.
It prints the part sizes, volumes and masses (bom.csv sizes come from here), the riser mass against the ADR-0017
cap and the clamping-rod length.

| STEP | Part | Frame |
|---|---|---|
| `ARM-INT-C01_riser-tube.step` | riser tube 90 x 90 x 3, 193.65 long, cable window | part frame: tube axis on Z, bottom at z = 0 |
| `ARM-INT-P01_riser-top-plate.step` | top locating plate 92 sq | same |
| `ARM-INT-P02_riser-bottom-plate.step` | bottom locating plate 100 sq | same |
| `ARM-INT-P03_cable-clip.step` | changer-bundle clip | part frame |
| `ARM-INT-P04_park-rest.step` | park rest post + vee | tube face frame (x out of the +Y face after rotation in the assembly) |
| `ARM-INT-P05_teach-pin-tool.step` | ICD-04 plate blank + Ø3 teach pin | plate top at z = 4 |
| `ARM-INT-P06_din-carrier.step` | DIN-rail carrier, USB-CAN + discharge module | part frame |
| `ARM-INT_riser-assembly.step` | plates, tube and park rest in the deck frame at (480, 400) | deck frame D (ICD-01) |

The B601-DM itself is not modelled here. Its geometry comes from Seeed's published files (URDF and collision meshes;
see `../calcs/README.md`) and is drawn by `../img/render.py`.
