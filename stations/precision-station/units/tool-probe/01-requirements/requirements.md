# PRS-T2P · Probe tool (16-needle probe card) — Requirements

Seeded from plan.md on scaffold. This file is now the controlled copy for this unit.

#### 6.1.8 PRS-T2P · Probe tool (probe card) — MCORE-29
Because the tool is fixed and the wafer moves, independent "flying" probes are not possible. Every
design therefore routes its nets to a **standard DFT pad array** (ICD-05: 2 × 8 pads, 300 µm pitch,
150 × 150 µm), and the probe tool carries a matching **16-needle cantilever probe card** (JLCPCB PCB,
tungsten needles Ø 0.25 mm tapered to ≤ 10 µm tip). A single extra roaming needle is optional (v1.1).

| ID | Requirement | Target | Ver. |
|---|---|---|---|
| PRS-T2P-R01 | Needles | 16 needles, 2 × 8 at 300 µm pitch, tip radius ≤ 10 µm | I |
| PRS-T2P-R02 | Planarity / alignment | all tips within ±10 µm Z and ±10 µm XY of nominal | T |
| PRS-T2P-R03 | Contact | 50 µm over-travel gives < 1 Ω contact on Au over 100 touchdowns, 100 % first-touch | T |
| PRS-T2P-R04 | Wiring | 16 lines to the dock connector + via TMB relay matrix; guard on 2 lines for > 1 GΩ tests | T |
| PRS-T2P-R05 | Visibility | needle tips within the microscope FOV edge for alignment (card at 10–15° tilt) | I |
| PRS-T2P-R06 | Wear | ≥ 5 000 touchdowns before re-tipping | T |

## Dependencies

## Open questions
