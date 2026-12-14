# ADR-0018 · CAD conventions and the automatic cell assembly

* Status: accepted (owner decision 35, 2026-12-14: visual mock-up phase and gate MV). Recorded by agent:claude-pgm-req; the owner's merge of this PR confirms the record.
* Date: 2026-12-14
* Plane: [MCORE-61](https://plane.raybello.com/voltpak/browse/MCORE-61/) (PGM-REQ), gate MV [MCORE-122](https://plane.raybello.com/voltpak/browse/MCORE-122/)
* Related: plan.md 3.1, 10.2 (MV), 12.2; AGENTS.md 3a and 6a; ICD-01 (station ↔ deck), ICD-08 8.1 (PRS station frame); FRM-BAS `02-design/cad/layout.py`

## Context
The owner wants the whole cell as an accurate 3D model by the end of S06 (gate MV, 2027-03-07) so marketing renders
can be made in Blender or SolidCraft while development continues, and the assembled model shown at the top of
`README.md`. On 2026-12-14 nine units have CAD, each in its own frame and folder layout:

| Unit | Where the STEP is | Frame |
|---|---|---|
| PRS-MFR | `02-design/cad/step/PRS-MFR_assembly_h272p5.step` | ICD-08 station frame (optical axis at the granite top) |
| PRS-CXY | `02-design/cad/step/cxy_assembly.step` | same |
| PRS-FST | `02-design/cad/PRS-FST_mcore-parts_assembly.step` | end-effector centre at neutral (seat plane at z 38.54) |
| PRS-CHK | `02-design/cad/PRS-CHK_assembly.step` | seat plane (z 227.4 in the station frame) |
| PRS-OPT, PRS-DCK, PRS-T1S | `02-design/cad/*.step` | focal plane H_w = 240.0 on the optical axis |
| FRM-BAS | `02-design/cad/step/frm_bas_assembly.step` | bench frame (layout.py) |
| ELC-MCB | `02-design/cad/mcb_tray.step` | tray local frame |

No file says where a unit sits in the cell, nothing joins the parts, and colours exist only in some STEP files.
Seven of the nine units are past their design gate, so their `02-design/` folders are frozen (AGENTS.md 3).

## Decision
1. **Units and axes.** Millimetres; Z up; right-handed.
2. **Bench frame** (the cell's global frame, plan.md 3.1): origin at the front-left corner of the deck datum on the
   bench top, X right, Y back (away from the operator), Z up from the bench top (Z = 0 is the bench, deck top
   Z = 186.2, FRM-BAS-R07). FRM-BAS `layout.py` already uses it.
3. **Per-unit export.** Each hardware or electronics unit exports its assembly in its **own local frame** to
   `<unit>/02-design/cad/export/<UNIT>.step` (STEP AP214 with instance names and colours, one sub-shape per part)
   and `<UNIT>.glb` (`python3 tools/render.py glb <UNIT>.step --unit <UNIT>`). Instance names are stable part names
   (the BOM `part_id` where there is one); reference copies of another unit's parts are named `... (ref)` or listed
   under `exclude:` in the placement.
4. **Placement.** One file, `00-program/layout/placements.yaml`, holds every unit's position and rotation in the
   bench frame (rotation about fixed X, then Y, then Z, degrees, then translation). Named intermediate frames
   (`frames:`, e.g. `PRS` = ICD-08 station frame, `PRS-HW` = focal plane) let a station's units share one datum.
   Each entry also carries an `envelope:` box in bench coordinates (true outer size once known) used while the unit
   has no CAD, a `group:` for the overlap check and a `status:` naming the source of the numbers.
5. **Materials.** One file, `00-program/layout/materials.yaml`: fnmatch patterns on `<UNIT>/<part name>` → material,
   colour (sRGB hex), finish, and optional opacity / metallic / roughness for glTF PBR. First match wins.
6. **Existing CAD is mapped, not moved.** A placement may give `step:` (a repo path) when the export does not exist
   yet; the export path wins as soon as it exists. Units past their design gate keep their files; they write
   `cad/export/` at their next design change (re-entering 02-design through a review PR) or during MV preparation
   through a PGM-REQ PR. Nothing is copied, so there is a single source per STEP.
7. **Assembly.** `tools/assemble_cell.py` reads `00-program/units.yaml`, `placements.yaml`, `materials.yaml` and
   each unit's STEP (CadQuery 2.8 / OCP 7.9), and writes `build/cell.step` (one sub-assembly per unit at its
   placement, part colours), `build/cell.glb` (glTF 2.0 PBR materials; glTF is metres and Y up, Blender's importer
   restores Z up and metres, so the model opens the right way up) and `docs/img/mcore-cell.png` (fixed isometric
   camera, the bench box framed so the image does not move between runs). Units without CAD are labelled
   translucent envelope boxes. It warns (does not fail) on: missing placement or STEP, a unit outside the SYS-001
   envelope, bounding-box overlap between different groups, and parts with no materials entry.
8. **Renderer.** `tools/render.py` is the shared, headless renderer for every unit (AGENTS.md 6a): part and
   assembly views, before/after from two git refs, motion GIFs from a placement or CadQuery-parameter sweep with
   collision highlighting, and GLB export. It is a numpy z-buffer rasteriser (supersampled, outlines,
   order-independent transparency) with Pillow for text: no GPU, OpenGL, OSMesa or Blender is needed in CI and the
   same inputs give the same PNG, so CI commits the README image only when the model really changed.
9. **CI.** `.github/workflows/cell-render.yml` builds the assembly on every PR (artifacts `cell.step`, `cell.glb`,
   PNG, report) and on push to `main` regenerates `docs/img/mcore-cell.png`, updating the README caption and
   committing only when the PNG changed (`[MCORE-61] Update cell render [skip ci]`).

## Consequences
* Every hardware unit's 02-design gate now includes the export (plan 12.2 tree), and gate MV checks it for all 30.
* Placements are a program file (PGM-REQ). A unit agent edits only its own entry, in its own PR; a change to a
  shared frame (`PRS`) is a cross-unit change and goes through a PGM-REQ PR.
* The PRS station position on the deck (810, 575) is provisional (zone centre of plan 3.1) until FRM-BAS / ICD-01
  fix the PRS seats on the grid; one number in `frames: PRS` moves all seven PRS units.
* The first run (2026-12-14) found one real problem: FRM-BAS foot brackets reach y −4.8 … 854.8, 4.8 mm outside the
  850 mm SYS-001 footprint (Intake [MCORE-127](https://plane.raybello.com/voltpak/browse/MCORE-127/)). The shared renderer's interference check also found PRS-T1S overlapping PRS-DCK parts at the docked pose (Intake [MCORE-128](https://plane.raybello.com/voltpak/browse/MCORE-128/)).
* Envelope heights for units without CAD are placeholders; they are replaced by the unit's export, not edited by hand
  for looks.
* Alternatives considered: pyrender with OSMesa/EGL (needs system GL libraries and a PyOpenGL pin that conflicts with
  pyrender's, and differs between macOS and Linux), Blender in background mode (≈ 300 MB download per CI run,
  another toolchain for agents to install locally). Both rejected for the in-repo renderer; Blender stays the tool for
  marketing renders from `cell.glb`.
