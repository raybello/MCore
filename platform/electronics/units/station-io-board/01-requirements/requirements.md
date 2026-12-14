# ELC-IOB · Station I/O board — Requirements

Seeded from plan.md on scaffold. This file is now the controlled copy for this unit.

#### 7.2.3 ELC-IOB · Station I/O board — MCORE-50
| ID | Requirement | Target | Ver. |
|---|---|---|---|
| ELC-IOB-R01 | MCU | RP2350 (shared toolchain with motion firmware) | I |
| ELC-IOB-R02 | Heaters | 3 channels: SSR/MOSFET drive, PT100 via MAX31865, independent comparator over-temp cutoff per channel | T |
| ELC-IOB-R03 | Spin | 2 ESC PWM outputs + tach inputs (coater, spin-etch) | T |
| ELC-IOB-R04 | Pneumatics | 16 × 24 V valve outputs (low-side, flyback), 6 pressure/vacuum sensor inputs | T |
| ELC-IOB-R05 | Inputs | doors, leak, level, airflow, tool presence (16 × 24 V isolated digital); the MCB FAULT inputs (ICD-09 §9.4) read "on" at a sink current **≤ 2 mA** | T |
| ELC-IOB-R06 | Bus | RS-485 to feeders, I²C/SPI expansion, USB-CDC to PC | T |

## Dependencies

## Open questions
