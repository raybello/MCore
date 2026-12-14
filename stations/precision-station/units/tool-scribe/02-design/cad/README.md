# PRS-T1S CAD

`t1s_cad.py` (CadQuery 2.8, Python 3.12) is the source of truth; the STEP files are its output and are regenerated,
not edited. All dimensions come from `../calcs/t1s_params.py`.

    python3.12 -m venv .venv && .venv/bin/pip install cadquery numpy
    .venv/bin/python t1s_cad.py > t1s_cad_output.txt

The run prints part sizes, volumes and masses (R09), and the clearance checks: lowest parts above the wafer, nothing
inside the objective keep-out, no moving/fixed interference between the stops, and both stops engaging. Last output:
`t1s_cad_output.txt` (all checks OK, 100.1 g).

| STEP | Part |
|---|---|
| `T1S-BPL.step` | ball plate |
| `T1S-FRM.step` | fixed frame (column + stop arms) |
| `T1S-MOV.step` | moving block |
| `T1S-CLP.step` | 4 blade clamp bars, in place |
| `T1S-CRT.step` | stylus cartridge |
| `T1S-SBK.step` | sensor bracket |
| `T1S-CAP.step` | tip guard (printed) |
| `PRS-T1S_assembly.step` | everything in place, including blades, stylus, magnet, PCBs, balls and the ICD-04 tool plate placeholder |

Frame: tool frame Tt (origin = stylus tip on the focal plane, +Z up, +Y from the dock toward the optical axis).
Detail features not modelled yet (04-build): thread forms, the vee-groove chamfer profile (modelled as slots), PCB
footprints, the Cu damper plate (reserved option).
