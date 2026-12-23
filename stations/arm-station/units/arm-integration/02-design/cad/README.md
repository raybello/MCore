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
| `ARM-INT-P05_teach-pin-tool.step` | ICD-04 plate blank + Ø3 teach pin | plate top at z = 4 |
| `ARM-INT-P06_din-carrier.step` | DIN-rail carrier, USB-CAN + discharge module | part frame |
| `ARM-INT-P07_park-cradle-base.step` | park cradle base plate, 3/8 in L 64 × 88 | deck frame D |
| `ARM-INT-P08_park-cradle-head-link3.step`, `ARM-INT-P09_park-cradle-head-link6.step` | TPU heads (vees) | seat frame (origin at the pad-surface apex, x along the link) |
| `ARM-INT-P10_park-cradle-cantilever-link3.step`, `ARM-INT-P11_park-cradle-cantilever-link6.step` | Carvera cantilevers of the outboard column (Step 0 option A′; dimensions from `../calcs/cradle_support.py`) | deck frame D |
| `ARM-INT_riser-assembly.step` | plates, tube and park rest in the deck frame at (480, 400) | deck frame D (ICD-01) |

The B601-DM itself is not modelled here. Its geometry comes from Seeed's published files (URDF and collision meshes;
see `../calcs/README.md`) and is drawn by `../img/render.py`, which takes the riser and the park cradle from
`export/ARM-INT.step` and the seated park pose from `../calcs/data/park.json`.

## ADR-0018 export
`export/ARM-INT.step` (+ `export/ARM-INT.glb` from `python3 tools/render.py glb ... --unit ARM-INT`) is written by
the same script. Local frame: origin on the arm axis at the FRM-BAS pedestal top (bench z 192.53, placement in
`00-program/layout/placements.yaml`). It holds the riser parts, the park cradle (column, cantilevers, heads, base plate), the B601-DM as one oriented box per
link (bounding box of each vendor collision mesh) in the park pose of calcs F2, and the ARM-ATC master envelope.
The boxes are a visual stand-in for the cell render, not the vendor CAD. Views: `../img/arm-int_export_views.png`.
