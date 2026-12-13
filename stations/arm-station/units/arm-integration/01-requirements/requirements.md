# ARM-INT · reBot B601-DM integration — Requirements

Seeded from plan.md on scaffold. This file is now the controlled copy for this unit.

#### 6.2.1 ARM-INT · Arm integration — MCORE-32
| ID | Requirement | Target | Ver. |
|---|---|---|---|
| ARM-INT-R01 | Mount | milled riser at (480, 400) on the deck grid; base stiffness so arm motion causes ≤ 0.05 µm RMS at the PRS (verify) | T |
| ARM-INT-R02 | Workspace limits | joint and Cartesian soft limits keep every link ≥ 30 mm inside the enclosure walls and ≥ 20 mm above station tops except at taught approach corridors | T |
| ARM-INT-R03 | Speeds | ≤ 250 mm/s in free space, ≤ 20 mm/s in approach corridors; acceleration limits set so a 100 g wafer never slips on the paddle | T |
| ARM-INT-R04 | Poses | every station has a taught approach, hand-off and retreat pose, stored in `config/poses.yaml`, re-teachable in ≤ 10 min | D |
| ARM-INT-R05 | Collision | current-based collision detection stops the arm in ≤ 50 ms; arm power is in the safety chain | T |
| ARM-INT-R06 | Precision interlock | arm parked and torque-held (or brakes) during PRS fine operations | T |
| ARM-INT-R07 | Driver | Python driver exposing move_to_pose, pick/place primitives, state, faults for SW-ORC | T |
| ARM-INT-R08 | Payload | heaviest tool + changer ≤ 0.6 kg (40 % of rated) | A |

## Dependencies

## Open questions
