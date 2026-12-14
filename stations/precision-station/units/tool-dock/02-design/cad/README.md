# PRS-DCK CAD

`dck_cad.py` (CadQuery 2.x) builds every part from `../calcs/dck_params.py` and writes the STEP files and
`dck_cad_output.txt` (masses, clearance checks, key heights). Re-run after any parameter change:

    python3.12 -m venv .venv && .venv/bin/pip install cadquery numpy scipy
    .venv/bin/python dck_cad.py > dck_cad_output.txt

| File | Content |
|---|---|
| DCK-BAR.step | dock bar (made, Carvera) |
| DCK-CUP.step | magnet cup (made, Carvera) |
| PRS-DCK_assembly.step | bar, cup, pins, magnet, spring-pin blocks, Hall PCB, plus reference balls and the 56 × 56 tool ball plate |

Frame: station X, Y (origin on the optical axis), z above the focal plane (H_w). Units mm.
