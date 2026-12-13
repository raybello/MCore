# SW-CAM · Design-to-toolpath — Requirements

Seeded from plan.md on scaffold. This file is now the controlled copy for this unit.

#### 7.4.3 SW-CAM · Design-to-toolpath — MCORE-56
| ID | Requirement | Target | Ver. |
|---|---|---|---|
| SW-CAM-R01 | Design kit | KiCad template: 4-inch wafer outline, 50 × 50 field, fiducials, DFT pad array footprint (ICD-05), thin-film DRC (min 20/20 µm, power ≥ 200 µm, edge keep-out) | T |
| SW-CAM-R02 | Scribe paths | Gerber/DXF copper → isolation outlines (offset polygons), path ordering, lead-in/out, force/speed per path | T |
| SW-CAM-R03 | Resistance check | computes trace resistance from sheet resistance; warns if a net drops > 5 % of supply | T |
| SW-CAM-R04 | Other jobs | dispense dots from paste layer, placement list from position file, probe test list from netlist + DFT map | T |
| SW-CAM-R05 | Preview | job preview image overlaid on the wafer map | D |

## Dependencies

## Open questions
