# PRS-FST · Fine stage (Open Micro-Manipulator v4, upgraded) — Requirements

Seeded from plan.md 6.1.3 on scaffold. This file is now the controlled copy for this unit.
Refined 2026-12-13 by agent:claude-prs-fst (MCORE-24). **Version v1.2 (2026-12-14)**: R01–R10 match plan.md v1.2
section 6.1.3 word for word, with clarifications in the notes below the table. R11–R15 are added (IDs are never
renumbered). No target is weakened; the change log is at the end.

## Source design

Upstream: Open Micro-Manipulator, hardware v4.0, firmware 1.0.7 (MIT), github.com/0x23/MicroManipulatorStepper,
local clone `/Users/raybello/Github/MicroManipulatorStepper` at commit `552f773`. Files used:

| What | Upstream path |
|---|---|
| Overview, G-code set, hardware/firmware versions | `README.md` |
| Bill of materials (v4) | `documentation/bom/bom.md` |
| Printed parts (v4) | `construction/v4_3dprinting_stl/machine/{BaseBlock,EndEffector,MotorHorn,MotorMount,RubberBandCollet}.stl` |
| FreeCAD assembly and parts | `construction/micro_manipulator/Assembly_MicroManipulator.FCStd` and part files |
| PCBs (Gerber zips) | `construction/v4_PCB_zip/` |
| Kinematic model (geometry constants) | `firmware/MotionControllerRP/src/kinematic_models/kinematic_model_delta3d.cpp` |
| Motor, encoder, homing, servo constants | `firmware/MotionControllerRP/src/hw_config.h` |

Use in MCore: the stage stands with its body diagonal (the upstream "demo" Z axis, `demo_gcode_generator.cpp`
rotation about (−1,1,0) by 0.9553 rad) vertical, and carries the vacuum chuck on top of the end effector. The wafer
moves under the fixed objective and fixed tools. This is the upright version of the right-hand device in upstream
`images/Hardware-v4.0.jpg`.

## Requirements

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
| PRS-FST-R10 | Interface | top plate with a 3-ball kinematic seat for the chuck; bottom plate bolts and dowels to the coarse XY top plate; both per ICD-08 | I |
| PRS-FST-R11 | Mass on the coarse stage | fine stage incl. its base and top plate, excl. chuck payload, ≤ 1.5 kg (allocation inside the PRS-CXY-R03 moving-load limit, ≤ 2.45 kg per carriage in plan.md v1.2) | A, I |
| PRS-FST-R12 | Envelope | height from the bottom interface plane to the chuck seat plane stated in design and agreed with PRS-MFR / PRS-OPT; footprint inside Ø 180 mm; no part of the stage above the chuck seat plane over the full workspace | A, I |
| PRS-FST-R13 | Joint range guard | commanded joint angles stay inside the calibrated range (upstream `CALIBRATION_RANGE` = 83° from home) with ≥ 5° margin at both ends over the whole R01 workspace; firmware rejects targets outside | A, T |
| PRS-FST-R14 | Cable forces | motor and encoder cables leave from the fixed side of the stage only (nothing on the moving end effector except the vacuum spiral of R09); cables follow DR-12 | I |
| PRS-FST-R15 | Control interface | driven by MCB-A over USB-CDC with the upstream G-code set plus MCore additions as defined in ICD-06; workspace transform makes +Z the vertical (away from the base) and X/Y parallel to the coarse stage axes within ±0.5° after calibration | T, D |

### Notes and clarifications (do not change the targets above)

* **R01** — Workspace is the cylinder around the neutral pose. The v4 geometry (kinematic constants from upstream
  `kinematic_model_delta3d.cpp`) is checked in `02-design/calcs/`. "±3 mm X/Y" is read as the 3 mm half-width square,
  i.e. a cylinder of radius ≥ 4.25 mm, inside which the Z band must be ≥ 6 mm.
* **R02** — 50 nm is the commanded step that SW-VIS must resolve as a distinct position: the step is measured as
  the difference of position means over ≤ 25 frames each, whose noise is ≤ 20 nm RMS (SW-VIS-R02, PRS-OPT-R07,
  plan.md v1.2 change 30). Resolution is not accuracy (upstream README).
* **R03** — "Camera-closed" = SW-VIS fiducial tracking closes the outer loop on the wafer position; "open-loop" = the
  stage's own encoder loop only, no camera correction. 3σ over ≥ 30 samples (plan.md section 4).
* **R04** — 150 g is the chuck-side budget (PRS-CHK-R02 ≤ 90 g chuck + 100 mm wafer + fitting). The
  stage's own top plate and adapter are not part of the 150 g; they are inside R11.
* **R05** — Tip load is applied at the wafer surface on the optical axis, lateral = in the XY plane, vertical = along Z.
  Measured with the scribe tool (PRS-T1S) or a calibrated load, deflection read by the camera (lateral) and by
  focus / the scribe tool flexure (vertical). The MVP estimate (0.224 µm lateral) is over the target; the owner
  accepted this as a risk for M1 (design review 2026-12-14): tested at build, an ADR only if the test fails.
* **R06** — "Enclosure stable" = SYS-013 conditions (precision zone within ±0.5 °C over 1 h). Drift is measured
  tip-to-wafer in X, Y and Z. SYS-013 has allocation gap G-09 (no thermal partition from the hotplates); flagged to
  PGM-REQ as intake item [MCORE-117](https://plane.raybello.com/voltpak/browse/MCORE-117/).
* **R07** — MVP = the build for M1. PETG is mandatory for printed parts in the stage (PLA is excluded by plan.md 5.1).
* **R08** — v1.0 = the build for M5 freeze. "Rotor arms" = upstream MotorHorn; "base" = upstream BaseBlock plus the
  MCore base frame. "In loop" = in the metrology loop of DR-01.
* **R09** — Stiffness is the force per mm of stage travel that the vacuum line puts on the end effector, in any
  direction, over the R01 workspace, with the line under vacuum (−70 kPa, ICD-07).
* **R10** — Both interfaces are in ICD-08: bottom 8.4 (3 × M4 + 2 × Ø4 on R 60, interface plane z 70.0, a placeholder
  until the PBC stage is measured), top 8.5 (3 balls Ø6 on Ø40, preload **8 N**, owner decision 32). The seat must
  match PRS-CHK-R06 (re-seat repeat ≤ 5 µm).
* **R11** — Motor fixed: NEMA 17, body ≤ 34 mm, 17HS3401 class (owner decision, design review 2026-12-14).

## Dependencies

| Unit / item | What PRS-FST needs from it | What it needs from PRS-FST |
|---|---|---|
| PRS-CXY (MCORE-23) | top plate per ICD-08 8.4; moving-load budget (PRS-CXY-R03 ≤ 2.45 kg) | bottom bolt pattern (ICD-08 8.4), mass (R11) |
| PRS-CHK (MCORE-25) | chuck mass ≤ 90 g, vee pattern matching the seat, steel disc + shims, vacuum port location (ICD-08 8.5) | seat geometry and 8 N preload (R10), payload limit (R04) |
| PRS-MFR (MCORE-22) | bridge clear height must clear the fine stage stack | stage height (R12), thermal symmetry |
| PRS-OPT (MCORE-26) | focal plane height above granite; autofocus via fine Z (PRS-OPT-R05) | Z travel and resolution (R01, R02) |
| PRS-T1S (MCORE-28) | force signal for the Z force loop | Z stiffness and resolution (R02, R05) |
| ELC-MCB (motion controllers) | MCB-A board (RP2350 + 3 × TB6612 + 3 × MT6835 inputs, upstream PCB v1.3), 5–6 V motor supply | motor and encoder pin-out, current |
| FW-MOT (motion firmware) | delta3d model with MCore workspace transform, soft joint limits (R13), Z force loop | geometry constants, calibration procedure |
| SW-VIS (vision) | sub-pixel fiducial tracking for R02/R03 verification and closed-loop use | stage step/settle behaviour |
| PGM-BOM (MCORE-62) | quotes, long-lead order of MT6835 and fine-stage PCBs | `02-design/bom.csv` |

## Interfaces

| Interface | Reference | Content for PRS-FST |
|---|---|---|
| Device protocol | ICD-06 | G-code/M-code set of MCB-A (upstream set: G0/G1, G4, G24, G28, M3, M17, M18, M50–M58, M204) plus MCore additions (soft limits, force loop, telemetry) |
| Vacuum utility | ICD-07 | −70 kPa supply to the chuck through the R09 spiral; 4 mm OD push-in at the stage base |
| Wafer hand-off | ICD-03 | indirect: chuck seat ≤ Ø 80 mm is PRS-CHK's; PRS-FST keeps the space around the seat free for the fork (nothing above the seat plane, R12) |
| FST ↔ CXY top plate | ICD-08 8.4 | 3 × M4 + 2 × Ø4 on R 60, Ø16 cable hole, interface plane z 70.0 |
| FST ↔ CHK seat | ICD-08 8.5 | 3 × Ø6 balls on Ø40, Ø10 × 3 N52 magnet, preload 8 N |
| Stack heights | ICD-08 8.2 | seat plane 227.4, H_w 240.0 |

## Open questions

| # | Question | Resolution / status |
|---|---|---|
| Q1 | Does the v4 workspace meet R01 when used body-diagonal-vertical? | **Resolved**: computed from the upstream kinematic constants (calc in 02-design). |
| Q2 | Where does the stage mount? The three motors sit against the three back faces of the base block, so there is no free base face. | **Resolved in design** (base frame on the motor rear caps); owner to confirm at design review. |
| Q3 | FST↔CXY and FST↔CHK interfaces have no ICD. | **Closed**: ICD-08 8.4 and 8.5. |
| Q4 | Stage height (≈ 134 mm body diagonal) versus PRS-MFR-R03 bridge clear height 90–140 mm above granite. | **Closed**: bridge raised to 260–310 mm (owner decision 2026-12-13, ICD-08 8.2/8.8). |
| Q5 | Upstream joint end-stop: homing hits a mechanical pin at angle 0; is there a stop at the other end? | Firmware soft limit (R13) covers it; verify on the built stage (05-verification). |

## Change log
| Version | Date | Change | By |
|---|---|---|---|
| v1.0 | 2026-12-13 | R01–R10 from plan.md v1.0, R11–R15 added, Q1–Q5 (PR #10) | agent:claude-prs-fst |
| v1.2 | 2026-12-14 | R10 brought to plan.md v1.2 6.1.3 (3-ball seat, bolts and dowels, per ICD-08); R11 allocation points to PRS-CXY-R03 ≤ 2.45 kg; notes R02 (20 nm RMS on means of ≤ 25 frames), R05 (M1 risk accepted), R06 (G-09), R10 (ICD-08, 8 N), R11 (motor fixed); interfaces to ICD-08; Q3/Q4 closed. No target weakened | agent:claude-prs-fst ([MCORE-24](https://plane.raybello.com/voltpak/browse/MCORE-24/)) |
