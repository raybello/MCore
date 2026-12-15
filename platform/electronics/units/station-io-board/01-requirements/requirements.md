# ELC-IOB · Station I/O board — Requirements

Plane: [MCORE-50](https://plane.raybello.com/voltpak/browse/MCORE-50/) (ELC-IOB). Gate M3. Seeded from plan.md on scaffold;
this file is the controlled copy for this unit.

PGM-REQ update 2026-12-14 ([MCORE-61](https://plane.raybello.com/voltpak/browse/MCORE-61/), catch-up #2): rows ELC-IOB-R07, ELC-IOB-R08, ELC-IOB-R09 copied from plan.md v1.2 (change log rows 18–47).

Requirements gate 2026-12-15 (agent:claude-elc-iob): R01–R09 unchanged (plan.md 7.2.3 and the PGM-REQ rows). R10–R22 are
**derived** from the merged designs and ICDs that put I/O on this unit; each row names its source. None of them weakens a
plan.md target. The full channel list behind these rows is the I/O census in `../02-design/calcs/io_census.yaml`.

#### 7.2.3 ELC-IOB · Station I/O board — MCORE-50 (plan.md v1.2)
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

#### Derived requirements (sources: merged designs, ICDs and Plane intakes; 2026-12-15)
| ID | Requirement | Target | Source | Ver. |
|---|---|---|---|---|
| ELC-IOB-R10 | Channel capacity | every channel type in the I/O census (`02-design/calcs/io_census.yaml`) has **≥ 20 % spare** over main board + expansion; spin and heater channels as R02/R03 | task scope 2026-12-15; ICD-07 G-17; ICD-09 09-3 | A |
| ELC-IOB-R11 | Hardware safety functions | each function below is implemented in **hardware** (discrete logic, comparators, series switches, external contacts); firmware may command and read back, but is **never the only barrier**: SF-04 lid-lock zero-speed AND (CTS, WET), SF-08 over-temperature comparator per heater channel (latched), SF-09 vacuum + lid contacts in the drive enable, WET-BNC segregation (2-to-4 drain decoder, AQX/SLV latches, waste-full enables), WET-BNC solvent limits (120 rpm overspeed trip latched, 4.5 s dispense limiter, S-BX in the solvent coil feed), WET valve rail switched only by WET PERMIT (K3/K4) | SAF-HAZ `interlocks.md` SF-04/08/09; WET-BNC design §4.2, §6 (PR #67); CTS-SPN design §4.1 | T |
| ELC-IOB-R12 | WET-BNC valve logic | 17 WET-BNC coils + V9/V10 (CTS) on the WET valve rail where the WET-BNC design puts them; one drain coil at a time; dispense pilots behind the lid contact; P-SOL, V14, V15 behind S-BX; power-up state: AQX and SLV **set** | WET-BNC design §4.2; intake [MCORE-213](https://plane.raybello.com/voltpak/browse/MCORE-213/) | T |
| ELC-IOB-R13 | Spin channel I/O | per spin channel: isolated PWM speed out, drive EN through the hardware AND (R11), brake out, spindle tach in, motor speed-pulse (FG) in, lock output with zero-speed AND, chain readback; spindle tach 35 slots/rev resolves ≥ 60 rpm (index creep) | CTS-SPN design §4.1, OI-1; WET-BNC §4.2 | T |
| ELC-IOB-R14 | Tool and rack I/O | dock: tool ID analog (10 kΩ pull-up to 3.3 V, ICD-02 §2.7), +24 V ≤ 1.0 A and +5 V ≤ 0.2 A switched on SEATED, dock Hall on I²C; changer: ID analog, LOCKED/OPEN inputs, IN1/IN2 outputs, 5 V fused 0.75 A, arm tool rails switched only on LOCKED + valid ID; rack: 5 open-drain PRESENT inputs + 5 V ≥ 55 mA | ICD-02 §2.4, §2.7, §2.9; ARM-ATC Q4 ([MCORE-180](https://plane.raybello.com/voltpak/browse/MCORE-180/)); ARM-RCK Q5 ([MCORE-205](https://plane.raybello.com/voltpak/browse/MCORE-205/)); PRS-DCK R13, R15 | T |
| ELC-IOB-R15 | Enclosure and environment I/O | FFU: 2 PWM outputs + 2 tach inputs; cell LED strips 9 W PWM; I²C: 2 × SDP810 (same fixed address, separate segments), 3 × TMP117, SHT45, EZO-EC, TMAG5273; `fan_run` 24 V trigger for the site-fan outlet relay | FRM-ENC design §4, §7, §14; WET-EXH design §4, §13; ICD-06 §6.3 | T |
| ELC-IOB-R16 | Analog sensor inputs | S1–S9 (ICD-07 §7.5) 1–5 V (or 0–10 V) with 24 V sensor supply; resolution ≤ 0.1 kPa over −101…0 kPa; S5 paddle sensor and its Ø0.3 restrictor on this unit's BOM | ICD-07 §7.5; ARM-WEE Q8 ([MCORE-183](https://plane.raybello.com/voltpak/browse/MCORE-183/)) | T |
| ELC-IOB-R17 | Input electrical | 24 V isolated inputs: "on" at ≤ 2 mA, input current ≤ 3 mA at 28.8 V (≤ 10 mA, ICD-09), off below 5 V, reverse-polarity safe; ARM STOP 1 ms filter and ≤ 20 ms input-to-USB event | ICD-09 §9.4–9.6; R05, R08 | T |
| ELC-IOB-R18 | Outputs electrical | valve and coil outputs low-side with clamp (flyback) on the board, ≥ 0.5 A per channel; 24 V signal outputs ≤ 20 mA, short-proof; every 24 V field output group current-limited; outputs off within 2.0 s of host silence (FW-IO-R04) and on MCU reset | R04, R08; FW-IO-R04; ICD-06 §6.3 watchdog | T |
| ELC-IOB-R19 | Power and protection | 24 V input from the ELC-PWR control rail (PS3, fuse F42) at 20–28.8 V; reverse-polarity, TVS and input fuse so every field circuit is a limited-energy circuit (IEC 61010-1 9.4); the WET valve rail enters separately (F47) and is never back-fed | ICD-09 §9.1; ELC-PWR calcs (F42, F47); DR-10 | T, A |
| ELC-IOB-R20 | Isolation and compliance | USB galvanically isolated from the field 0 V; creepage/clearance for 24 V SELV per IEC/UL 61010-1 with stated margins; ESD ±8 kV contact on every field connector pin (IEC 61000-4-2 level 4 target) | SAF-HAZ ADR-0020; plan.md 7.2 | A, T |
| ELC-IOB-R21 | Fabrication | PCBs by JLCPCB PCBA (KiCad 9, basic parts preferred); FR4 never on the Carvera; enclosure or bracket Carvera-milled where it helps rev 1 | plan.md 5.1, 7.2; AGENTS.md 3b | I |
| ELC-IOB-R22 | Space and cost | fits its under-deck placement (`00-program/layout/placements.yaml`) without cell-report warnings; BOM against the allocation in `00-program/bom/cost-allocations.md` ($138 + $18 for S5) | AGENTS.md 3a, 4a | I, A |

## Dependencies
| On | What | Status |
|---|---|---|
| ELC-PWR ([MCORE-48](https://plane.raybello.com/voltpak/browse/MCORE-48/)) | control 24 V (F42), WET valve rail (F47), status contacts, ARM STOP tap, I19 input, lock supply via K5 NC (ICD-09) | design merged (PR #54, #57), build |
| ELC-MCB ([MCORE-49](https://plane.raybello.com/voltpak/browse/MCORE-49/)) | FAULT open-collector outputs (ICD-09 §9.4), MCB-C for WIO-PAL ([MCORE-207](https://plane.raybello.com/voltpak/browse/MCORE-207/)) | build |
| CTS-SPN, WET-BNC, WET-EXH, CUR-HOT, ARM-ATC, ARM-RCK, ARM-WEE, WIO-CAS, WIO-PAL, PRS-DCK, PRS-OPT, FRM-ENC | channel definitions (census sources) | designs merged |
| FW-IO ([MCORE-53](https://plane.raybello.com/voltpak/browse/MCORE-53/)) | firmware on this board; ICD-06 §6.3 resource tree | requirements |
| PGM-REQ ([MCORE-61](https://plane.raybello.com/voltpak/browse/MCORE-61/)) | ICD-06/07/09 updates from this design (separate PR) | intake |

## Open questions
Raised in `../02-design/design.md` §14 (Q1–Q9) with a recommendation each; the cross-unit ones are Plane intakes.
