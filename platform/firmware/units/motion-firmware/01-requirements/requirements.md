# FW-MOT · Motion firmware — Requirements

Seeded from plan.md on scaffold. This file is now the controlled copy for this unit.

#### 7.3.1 FW-MOT · Motion firmware — MCORE-52
Fork `MicroManipulatorStepper/firmware/MotionControllerRP` into `platform/firmware/units/motion-firmware/04-build/src`
(keep upstream history as a git subtree or vendored copy with its LICENSE).

| ID | Requirement | Target | Ver. |
|---|---|---|---|
| FW-MOT-R01 | Compatibility | board A runs upstream behaviour (delta kinematics, 30 kHz servo on core 1, G-code) | T |
| FW-MOT-R02 | Cartesian model | new `kinematic_model_cartesian` for X, Y (linear, mm) and θ (deg) on board B | T |
| FW-MOT-R03 | Linear encoders | calibration routine and lookup table for the linear magnet arrays vs. glass scale input | T |
| FW-MOT-R04 | Force loop | M-code to enable Z force control from the scribe Hall sensor (≥ 2 kHz loop), set-point and limits | T |
| FW-MOT-R05 | Safety | enable input disables output stages ≤ 1 ms; fault reported on USB | T |
| FW-MOT-R06 | Telemetry | position, following error and force streamed at ≥ 200 Hz | T |
| FW-MOT-R07 | CI | builds in GitHub Actions (PlatformIO) on every PR | T |

## Dependencies

## Open questions
