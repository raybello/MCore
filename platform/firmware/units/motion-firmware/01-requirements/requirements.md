# FW-MOT · Motion firmware — Requirements

Seeded from plan.md 7.3.1 (v1.1) on scaffold. This file is now the controlled copy for this unit.
Rows R01–R07 are the plan.md targets, unchanged. Rows R08–R19 are derived requirements added in S01
(2026-12-13) so that every interface, request from another unit and M1 evidence item is testable. Nothing
in plan.md is weakened.

Upstream baseline: Open Micro-Manipulator firmware `v1.0.7`
(`firmware/MotionControllerRP`, github.com/0x23/MicroManipulatorStepper commit `552f773`, MIT licence),
called "upstream" below. Fork target (plan.md): `platform/firmware/units/motion-firmware/04-build/src`.
Nothing is ever pushed to the upstream repository.

Boards (ELC-MCB, ICD-06): **MCB-A** = fine stage (3 delta joints, PRS-FST); **MCB-B** = coarse X, Y
(PRS-CXY, linear magnet encoders) and nozzle θ (PRS-T4N, shaft encoder). Rev A = upstream v4 PCB v1.3
(M1); Rev B = ELC-MCB v1.0 board with enable/fault I/O (same GPIO map + GPIO26/27/28).

## Requirements

| ID | Requirement | Target | Ver. |
|---|---|---|---|
| FW-MOT-R01 | Compatibility | board A runs upstream behaviour (delta kinematics, 30 kHz servo on core 1, G-code) | T |
| FW-MOT-R02 | Cartesian model | new `kinematic_model_cartesian` for X, Y (linear, mm) and θ (deg) on board B | T |
| FW-MOT-R03 | Linear encoders | calibration routine and lookup table for the linear magnet arrays vs. glass scale input | T |
| FW-MOT-R04 | Force loop | M-code to enable Z force control from the scribe Hall sensor (≥ 2 kHz loop), set-point and limits | T |
| FW-MOT-R05 | Safety | enable input disables output stages ≤ 1 ms; fault reported on USB | T |
| FW-MOT-R06 | Telemetry | position, following error and force streamed at ≥ 200 Hz | T |
| FW-MOT-R07 | CI | builds in GitHub Actions (PlatformIO) on every PR | T |
| FW-MOT-R08 | Fork structure | one source tree builds both boards from PlatformIO environments `mcb_a` and `mcb_b`; upstream LICENSE kept verbatim; upstream commit SHA recorded in `UPSTREAM.md`; MCore code in its own directory so the upstream diff is reviewable; no push to upstream | I |
| FW-MOT-R09 | Encoder integrity | MT6835 CRC checked on every linear-encoder read on board B; a bad or WEAKFIELD sample is discarded (last good value held); 3 consecutive bad samples on an axis → motors off + `!F`; CRC error counts reported by `M57` (supports ELC-MCB-R08: 0 errors in 10⁶ reads) | T |
| FW-MOT-R10 | Linear-axis homing | home by hard stop + encoder phase; home repeatability ≤ 2 µm range over 20 cycles (PRS-CXY-R08) | T |
| FW-MOT-R11 | Coarse closed loop | closed on the linear encoder: at 10 mm/s, settle to ±2 µm in ≤ 300 ms (PRS-CXY-R06); servo in-position window settable, default ±0.25 µm; optional same-direction final approach (PRS-CXY budget); loop rate ≥ 25 kHz reported by `M57` | T |
| FW-MOT-R12 | Soft limits | board B: X/Y travel limits (default ±25.5 mm, inside the ±26.5 mm hard stops, PRS-CXY-R01); board A: joint guard 5°–78° (PRS-FST-R13); a command outside the limits returns `error: limit` and causes no motion | T |
| FW-MOT-R13 | Workspace transform | board A applies a stored rigid transform (rotation z ↦ (1,1,1)/√3 plus a calibrated yaw, PRS-FST-R15) so G-code X/Y/Z are MCore stage axes; set, saved and reported by M-code | T |
| FW-MOT-R14 | Calibration persistence | linear-encoder LUT, workspace transform and home phase stored in flash with metadata (date, scale serial, temperature T₀, firmware version, CRC32); loaded at boot; a corrupt or missing file leaves the axis uncalibrated and motion refused with `error: not calibrated` | T |
| FW-MOT-R15 | Command resolution | position commands quantised ≤ 5 nm over the whole workspace of both boards; a 50 nm step sequence (`G1` or `G24`) executes on board A with telemetry recorded for the M1 "50 nm step plot" | T |
| FW-MOT-R16 | Protocol | ICD-06 framing preserved (one reply per command, `ok` / `error: …` / `busy`); asynchronous lines start with `#` (telemetry) or `!` (fault) only; every new M-code is outside the upstream set (M3, M17, M18, M50–M59, M204) and listed in ICD-06 | T |
| FW-MOT-R17 | θ axis attach/detach | board B runs with the θ axis absent (nozzle tool not docked) without faults; `M124 S1` attaches, checks the encoder, and requires θ homing before θ motion; `M124 S0` detaches with the motor de-energised | T |
| FW-MOT-R18 | Current limits | per-axis motor amplitude cap configurable and stored: fine stage 0.4 (PRS-FST request), coarse X/Y and θ from ELC-MCB `calcs/motor_current.py` (0.467 / 0.412 until coil R is measured) | T |
| FW-MOT-R19 | Host tests | kinematic models, encoder unwrap/LUT, force controller and protocol parser have host unit tests (PlatformIO `native` env) run in CI with R07 | T |

## Dependencies

| Depends on | What this unit needs from it | Interface |
|---|---|---|
| ELC-MCB (MCORE-49) | Rev A boards (v4 GPIO map); Rev B enable input GPIO26, fault output GPIO27, VM sense GPIO28; I²C header for the Hall sensor; amplitude caps from coil R | `v4_board_facts.md`, `revb_power_io.md`; proposed ICD-09 |
| PRS-FST (MCORE-24) | delta geometry constants of the built stage, joint guard 5°–78°, workspace rotation, current factor 0.4 | ICD-08, PRS-FST design R13/R15 |
| PRS-CXY (MCORE-23) | lead 1 mm, 50 pole pairs, 6 mm encoder period, hard stops ±26.5 mm, glass-scale procedure | PRS-CXY `calibration-procedure.md`, ICD-06 |
| PRS-T1S (MCORE-28) | Hall sensor (TMAG5273 class) address, axis, force calibration k·δ, flexure stiffness | ICD-02 SIG pins, ICD-06 `M100` |
| PRS-T4N (MCORE-31) | θ motor (NEMA 8) pole pairs and shaft encoder | ICD-02 / ICD-04 12-pin connector |
| ELC-PWR (MCORE-48) | safety-OK signal level/timing to the enable input | proposed ICD-09 |
| SW-ORC (MCORE-54), SW-VIS (MCORE-55) | host drivers that speak ICD-06; camera line finder feeding the LUT upload | ICD-06 |
| PGM-REQ (MCORE-61) | ICD-06 updates for the M-codes defined here (separate PR) | ICD-06 |

## Interfaces (ICD references)

* **ICD-06 Device protocols** — G-code/M-code set and async lines (R01–R06, R12–R17). FW-MOT owns the MCB rows.
* **ICD-02 / ICD-04** — dock and changer connectors carry the θ motor/encoder (to MCB-B) and the Hall I²C (to MCB-A) (R04, R17).
* **ICD-08** — stage stack; defines the frames that R13 maps.
* **Proposed ICD-09** (power and safety signals, plan.md 8) — enable input and fault output (R05).

## Open questions

Raised in the PR and on Plane (MCORE-52); the ones that touch another unit go to Intake.

| # | Question | Options | Recommendation | Blocks |
|---|---|---|---|---|
| Q1 | Rev A (v4) has no enable input; GPIO26 is free on the Pico header but not routed. R05 on Rev A needs a wire from the safety chain. | (a) small opto adapter from the 24 V safety-OK to Pico GPIO26, firmware forces STBY low; (b) accept that on Rev A only the VM cut by the safety relay (ELC-MCB-R10) protects, and test R05 on Rev B only | **Owner 2026-12-13: (a) adapter** | R05 test on Rev A |
| Q2 | Coarse-axis control: the ballscrew sits between the motor and the linear encoder, so upstream single-loop commutation from the carriage encoder breaks if backlash > 5 µm (90° electrical) | (a) dual loop: open-loop field + linear-encoder outer loop; (b) upstream single loop (needs a preloaded nut, < 5 µm backlash) | **Owner 2026-12-13: (a) dual loop** | R02, R11 |
| Q3 | ICD-06 proposed M100/M101/M110/M111/M120/M121; this design also needs M122–M126 | accept the table in design §4.4 into ICD-06 (PGM-REQ PR) | **Owner 2026-12-13: accepted into ICD-06** | R16 |
| Q4 | Fork method | (a) vendored copy of `firmware/MotionControllerRP` at `552f773` + `UPSTREAM.md` + scripted re-sync; (b) `git subtree` of the whole upstream repo (71 MB incl. CAD) | **Owner 2026-12-13: (a) vendored copy** | build stage |

Resolved in this stage: ICD-06 open item 06-1 (feed units) — upstream feed `F` is **mm/s** and `R` rad/s
(motion profile time base in seconds, `path_segment.cpp`; default 10 mm/s, robot.cpp:54); board B defines
`R` in deg/s to match `A` in degrees.
