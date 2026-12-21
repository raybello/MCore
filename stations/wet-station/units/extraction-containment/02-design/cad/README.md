# WET-EXH CAD

`exh_cad.py` (CadQuery 2.8, `pip install -r tools/requirements.txt`), run from the repo root. Unit frame = bench frame
(ADR-0018; placements.yaml `WET-EXH: position [0, 0, 0]`).

| File | Content |
|---|---|
| `export/WET-EXH.step`, `.glb` | ADR-0018 export: every in-cell part, named instances (materials.yaml `WET-EXH/*`) |
| `step/WET-EXH_cutaway.step` | without roof, front wall, cabinet top and door (renders) |
| `step/WET-EXH_exterior.step` | site duct outside the left panel: wye, orifice holder, airflow switch, blast gate, riser (renders; site part) |
| `step/WET-EXH_context.step` | references, not WET-EXH parts: WET-BNC bowl envelope Ø157, wafer and paddle at the hand-off, deck, left panel |
| `step/WET-EXH_scene.step` | cutaway + context + exterior |
| `exh_cad_output.txt` | part list, bounding boxes, volumes, checks |
| `exh_solvent_jar_render.py` | before/after of the solvent drawer (400 ml bottle → 237 ml jar, owner decision 2026-12-21) → `../../04-build/img/solvent_jar_before_after.png` |
| `exh_handoff_sweep.py`, `handoff_clearance.txt` | paddle + wafer through the opening with the shutter open: 0 mm³ interference, 22–23 mm side clearance |

Renders (`../img/`): `python3 tools/render.py assembly|part|gif ...` as listed in the PR. The flat-pattern DXFs for
SendCutSend come from the STEP faces in 04-build.
