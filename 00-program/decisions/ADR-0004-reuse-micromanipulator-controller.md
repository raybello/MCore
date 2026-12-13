# ADR-0004 · Reuse the Open Micro-Manipulator controller for the coarse stage

* Status: proposed (accept at M0)
* Date: 2026-12-13
* Plane: MCORE-63

## Context
The v4 controller (RP2350, TB6612, 3 × MT6835) already provides jitter-free PWM, 30 kHz closed loop and G-code.

## Decision
Board B (same PCB) drives coarse X, Y and the nozzle/probe θ, with a new Cartesian kinematic model and linear magnet-array encoders.

## Consequences
One firmware codebase, one toolchain, shared spares.
