# ADR-0004 · Reuse the Open Micro-Manipulator controller for the coarse stage

* Status: accepted (owner, 2026-12-14)
* Date: 2026-12-13 (revised 2026-12-13, MCORE-63 review)
* Plane: MCORE-63
* Related: ELC-MCB-R01…R05, FW-MOT-R01…R07, PRS-CXY; ADR-0013

## Context
The upstream v4 controller (https://github.com/0x23/MicroManipulatorStepper) provides, per its README and electronics files: an RP2350
(Pico 2), TB6612FNG H-bridge drivers, MT6835 magnetic angle encoders on shared SPI, a 30 kHz closed
loop with a precise PWM, G-code over USB serial, and steps down to 50 nm; the upstream README warns
that "absolute accuracy is significantly worse" than resolution. Licence: MIT.
TB6612FNG limits: VM ≤ 15 V absolute, 1.2 A average / 3.2 A peak per channel
(Toshiba datasheet, https://www.sparkfun.com/datasheets/Robotics/TB6612FNG.pdf).

## Decision
Board B (same PCB, ELC-MCB-R03) drives coarse X, Y (NEMA 11, ≤ 0.6 A, within the 1.2 A rating) and
the nozzle θ (NEMA 8), with a new Cartesian kinematic model (FW-MOT-R02) and linear magnet-array
encoders (ADR-0013). Rev B (ELC-MCB-R04) takes 24 V through a local buck because the TB6612 cannot
see 24 V directly.

## Consequences
* One firmware codebase, one toolchain (PlatformIO, RP2350, shared with ELC-IOB), shared spares.
* The fork must keep the upstream LICENSE (ADR-0007).
* Accuracy comes from calibration against a glass scale (FW-MOT-R03) and from vision, never from the
  encoder resolution figure.
* "Probe θ" in plan 3.3 is not needed: the scribed pattern is written in stage axes after the wafer
  rotation is measured, so the DFT array (ICD-05) is always aligned with the stage; only the nozzle
  needs θ. Board B's third channel is the nozzle θ.
* Rev A boards run at ≤ 13.5 V motor supply until Rev B exists; the 24 V bus must not reach them.
