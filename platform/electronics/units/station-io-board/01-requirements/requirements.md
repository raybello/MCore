# ELC-IOB · Station I/O board — Requirements

Seeded from plan.md on scaffold. This file is now the controlled copy for this unit.

PGM-REQ update 2026-12-14 ([MCORE-61](https://plane.raybello.com/voltpak/browse/MCORE-61/), catch-up #2): rows ELC-IOB-R07, ELC-IOB-R08, ELC-IOB-R09 copied from plan.md v1.2 (change log rows 18–47; this unit is still at the requirements stage).

#### 7.2.3 ELC-IOB · Station I/O board — MCORE-50
| ID | Requirement | Target | Ver. |
|---|---|---|---|
| ELC-IOB-R01 | MCU | RP2350 (shared toolchain with motion firmware) | I |
| ELC-IOB-R02 | Heaters | 3 channels: SSR/MOSFET drive, PT100 via MAX31865, independent comparator over-temp cutoff per channel | T |
| ELC-IOB-R03 | Spin | 2 ESC PWM outputs + tach inputs (coater, spin-etch) | T |
| ELC-IOB-R04 | Pneumatics | 16 × 24 V valve outputs (low-side, flyback), 6 pressure/vacuum sensor inputs | T |
| ELC-IOB-R05 | Inputs | doors, leak, level, airflow, tool presence (16 × 24 V isolated digital); the MCB FAULT inputs (ICD-09 §9.4) read "on" at a sink current **≤ 2 mA** | T |
| ELC-IOB-R06 | Bus | RS-485 to feeders, I²C/SPI expansion, USB-CDC to PC | T |
| ELC-IOB-R07 | Analog output | 1 DC analog output (no PWM, DR-11) for the PRS-OPT microscope LED driver DIM input (Mean Well LDD-1000HS on 24 V), referenced to the LDD −Vin, range per the LDD-H datasheet (≈ 0–6 V, UNVERIFIED); LED current 0–1.0 A, operating point 0.30 A held constant (PRS-OPT-R13); ICD-06 §6.3 `led/scope/current_a`; 24 V ≤ 0.5 A for the LDD from the station I/O side | T |
| ELC-IOB-R08 | Safety-chain I/O | 24 V isolated inputs (≤ 10 mA): ARM STOP (24 V = run, 1 ms filter, ≤ 20 ms to the arm driver), `main_ok`, `wet_permit`, `arm_power`, `heat_ok`, enclosure thermostat 55 °C, on top of the ICD-09 §9.6 contacts and the 3 FAULT returns (≥ 25 isolated inputs in total, ICD-09 09-3); outputs: ARM OFF request (24 V = keep the arm on, to safety-controller input I19), guard-unlock relay contact (lock supply passes K5A/K5B NC first), CUR-HOT heater SSR drive (24 V, ≤ 20 mA PWM); mating connectors to ELC-PWR Phoenix MC 1.5/10-ST-3.81 × 2 (v1.2 row 41) | T |
| ELC-IOB-R09 | Station I/O expansion | an expansion board on the I²C/SPI header (R06) carries what the M2/M3 designs added beyond R04/R05 (G-17): valve outputs V20 (CTS lid), V21 (CUR lid), V22 (WET shutter, unswitched 24 V); CTS lid-lock output with a **hardware zero-speed AND** (tach zero and ESC disabled), CTS lid/level/bolt inputs; CUR 2 × 24 V blower outputs (≈ 6 W each) and 2 lid reed inputs; WET `shutter_open`, `shutter_closed`, levels OX/IOD/SOL/AQ, `fan_run` relay output; 2 × SDP810 Δp on I²C (WET-EXH, FRM-ENC FFU loop) and the FFU fan PWM; final map in ICD-07 §7.5 and ICD-06 §6.3 (v1.2 row 41) | T |

## Dependencies

## Open questions
