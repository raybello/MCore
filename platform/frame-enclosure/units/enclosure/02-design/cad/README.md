# FRM-ENC CAD

`enc_cad.py` builds the enclosure from `../calcs/enc_params.py` (CadQuery) and writes:

| File | Content |
|---|---|
| `export/FRM-ENC.step` | ADR-0018 export, unit frame = bench frame (placement [0, 0, 0]), 75 named parts |
| `export/FRM-ENC.glb` | `python3 tools/render.py glb platform/frame-enclosure/units/enclosure/02-design/cad/export/FRM-ENC.step --unit FRM-ENC -o .../FRM-ENC.glb` |
| `step/FRM-ENC_cutaway.step`, `step/FRM-ENC_context.step`, `step/FRM-ENC_scene.step` | renders only (cutaway, reference envelopes of the neighbours) |
| `enc_parts.json` | per-part mass and its basis (calcs M) |
| `enc_cad_output.txt` | part list with bounding boxes, height stack, footprint check |

Run from this folder: `python3 enc_cad.py > enc_cad_output.txt`. Extrusions are plain 20 × 20 bars; panels are flat
sheets with their cut-outs; COTS parts (switches, fans, hinges, sensors) are envelope boxes.

Images (repo root): `tools/render.py assembly .../export/FRM-ENC.step --unit FRM-ENC -o .../img/assembly.png`;
`tools/render.py part .../step/FRM-ENC_scene.step --unit FRM-ENC --views iso,iso-left,front,top -o .../img/cutaway_context.png`;
door GIFs: `tools/render.py gif .../export/FRM-ENC.step --unit FRM-ENC --move "door_L_*" --exclude "panel_roof*" --axis rz --pivot 10 4 0 --range 0 -105 --frames 16 --pingpong --collide`
and `--move "wet_door_pc,wet_door_grille*,wet_door_handle" --axis rz --pivot 2 820 0 --range 0 -100 --view iso-left`;
cell: `tools/assemble_cell.py --png .../img/cell_context.png`.
