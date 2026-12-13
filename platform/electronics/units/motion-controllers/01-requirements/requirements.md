# ELC-MCB · Motion controller boards — Requirements

Seeded from plan.md on scaffold. This file is now the controlled copy for this unit.

#### 7.2.2 ELC-MCB · Motion controller boards — MCORE-49
| ID | Requirement | Target | Ver. |
|---|---|---|---|
| ELC-MCB-R01 | Baseline | MicroManipulatorStepper v4 PCB (Pico 2/RP2350, 3 × TB6612, 3 × MT6835 on shared SPI) — order 2 now (M0) | I |
| ELC-MCB-R02 | Board A | fine stage, unchanged electrically | T |
| ELC-MCB-R03 | Board B | coarse X, coarse Y (NEMA 11, ≤ 0.6 A) and θ (NEMA 8) with 3 MT6835 linear/rotary encoders | T |
| ELC-MCB-R04 | Rev B (v1.0) | 24 V input + local buck, enable input from the safety chain, fault output, isolated USB, I²C header for the scribe Hall sensor | T |
| ELC-MCB-R05 | PWM jitter | output timing jitter ≤ 10 ns (keep TB6612; never DRV8833-class charge-pump drivers) | T |

## Dependencies

## Open questions
