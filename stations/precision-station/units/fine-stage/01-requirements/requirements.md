# PRS-FST · Fine stage (Open Micro-Manipulator v4, upgraded) — Requirements

Seeded from plan.md on scaffold. This file is now the controlled copy for this unit.

#### 6.1.3 PRS-FST · Fine stage (Open Micro-Manipulator v4, upgraded) — MCORE-24
Source: `/Users/raybello/Github/MicroManipulatorStepper` (v4 hardware, RP2350 controller, MT6835 arc
magnet encoders, TB6612 drivers, ball-joint delta kinematics). It carries the chuck, inverted relative to
the microscope demo in the video (the sample on the end effector moving under a fixed objective).

| ID | Requirement | Target | Ver. |
|---|---|---|---|
| PRS-FST-R01 | Workspace | ≥ ±3 mm X/Y, ≥ 6 mm Z (verify in v4 CAD; Z covers focus + tool touchdown + 3 mm retract) | T |
| PRS-FST-R02 | Resolution | 50 nm steps resolved by sub-pixel tracking | T |
| PRS-FST-R03 | Repeatability (bidirectional, camera-closed) | ≤ 0.5 µm (3σ); open-loop ≤ 2 µm | T |
| PRS-FST-R04 | Payload | chuck + wafer + vacuum fitting ≤ 150 g; position error under payload ≤ 0.2 µm vs. unloaded after calibration | T |
| PRS-FST-R05 | Stiffness under tool load | lateral deflection ≤ 0.2 µm and vertical ≤ 0.5 µm at 100 mN tip load | T |
| PRS-FST-R06 | Thermal | after 60 min warm-up, drift ≤ 1 µm / 10 min (with enclosure stable) | T |
| PRS-FST-R07 | MVP build | v4 parts printed in PETG (not PLA), v4 ball joints and polyurethane preload bands | I |
| PRS-FST-R08 | v1.0 build | base and rotor arms milled 6061 on Carvera; ceramic (Si₃N₄) motor bearings; printed parts only where not in loop | I |
| PRS-FST-R09 | Vacuum | chuck vacuum line routed through a low-stiffness spiral (≤ 0.05 N/mm) | T |
| PRS-FST-R10 | Interface | top plate with 3-pin kinematic seat for the chuck; bottom plate bolts to the coarse XY adapter | I |

## Dependencies

## Open questions
