# ICD-09 · Power and safety signals: ELC-PWR ↔ ELC-MCB, ELC-IOB, arm, heaters, wet rail

| | |
|---|---|
| Status | **DRAFT** (PGM-REQ, [MCORE-61](https://plane.raybello.com/voltpak/browse/MCORE-61/)), first draft 2026-12-14. Owner signs with the ELC-PWR 03-review. Needed before the ELC-MCB Rev B schematic (v1.0 task, before M3). |
| Sides | Source: ELC-PWR ([MCORE-48](https://plane.raybello.com/voltpak/browse/MCORE-48/)). Consumers: ELC-MCB ([MCORE-49](https://plane.raybello.com/voltpak/browse/MCORE-49/)), ELC-IOB ([MCORE-50](https://plane.raybello.com/voltpak/browse/MCORE-50/)), ARM-INT ([MCORE-32](https://plane.raybello.com/voltpak/browse/MCORE-32/)), FRM-ENC ([MCORE-47](https://plane.raybello.com/voltpak/browse/MCORE-47/)) door switches and guard locks, CUR-HOT heater rail (one hotplate, ADR-0021), WET valve rail. Firmware: FW-MOT, FW-IO. Software: SW-ORC, SW-UI |
| Satisfies | SYS-016, SYS-018; DR-10; ELC-PWR-R02…R05; ELC-MCB-R04; ELC-IOB-R05; FRM-ENC-R02; ARM-INT-R05; SAF-HAZ SF-01…SF-14 |
| Sources | ELC-MCB `02-design/calcs/revb_power_io.md` §1–3 (PR #33, intake [MCORE-124](https://plane.raybello.com/voltpak/browse/MCORE-124/)); SAF-HAZ `02-design/interlocks.md` §1–2 (PR #37); ADR-0019 (owner decision 36); ARM-INT `02-design/design.md` §6 (PR #34, not merged; Project Manager decision Q6) |

"UNVERIFIED" means the value waits for a datasheet or a measurement; the line says which. "TBD-<unit>" is set by that
unit's design and comes back here in a PGM-REQ PR.

## 9.1 Overview
```
 AC inlet ─ ELC-PWR ────────────────────────────────────────────────────────────────────────────────
             PSU 24 V/600 W ── K1/K2 (MAIN, Cat 0) ─────── MOTION rail ──► MCB-A, MCB-B (§9.2), spin ESCs
                           └── K5 (MAIN, delayed ≤ 0.5 s, Cat 1) ── ARM rail ──► B601-DM (§9.5)
             PSU 24 V/500 W ── MAIN ───────────────────── HEATER rail ──► CUR-HOT SSR (one hotplate, ADR-0021; also off on WET PERMIT loss)
             PSU 12 V/100 W ── K3/K4 (WET PERMIT) ──────── WET valve rail ──► wet valves, pot vent (normally open)
             PSU 5 V / 12 V unswitched ──────────────────── logic, fans, IOB, sensors
             SAFETY-OK (§9.3) ──► MCB-A, MCB-B enable inputs        relay status contacts (§9.6) ──► IOB inputs
             FAULT (§9.4) ◄── MCB-A, MCB-B, arm driver              ARM STOP (§9.5) ──► IOB ──► arm driver
 safety inputs: e-stops, coded door switches, guard locks, SF-13 heat/smoke (§9.7), key switch + enabling device (§9.8)
```
All signals outside the power enclosure are ≤ 24 V DC (DR-10). Rail sizes: ELC-PWR-R02.

## 9.2 Safety-gated 24 V motion rail
| Item | Value | Source |
|---|---|---|
| Nominal / range at the board connector | 24 V; **20–28 V** including ripple, cable drop and the PSU adjustment | ELC-MCB revb_power_io §1 |
| Load per board | **MCB-B ≤ 0.66 A**, **MCB-A ≤ 0.27 A** (Rev B, 90 % buck efficiency UNVERIFIED; 15.8 W and 6.4 W) | ELC-MCB revb_power_io §1 |
| Board input protection | 2 A PTC, TVS (SMBJ28A class), reverse-polarity FET on each board | ELC-MCB revb_power_io §1 |
| Switching | removed by MAIN (K1/K2) ≤ 100 ms after e-stop, door open, SF-13 (SYS-016, ELC-PWR-R04); Cat 0 | ELC-PWR-R03, R04 |
| Tool port | +24 V on ICD-02 §2.4 pin 1 is taken from this rail, ≤ 1.0 A, fused on the source board; switched on only on SEATED | ICD-02 §2.4, §2.9 |
| Rev A | Rev A boards take 12 V / 6 V from a 24 V → 12 V and 24 V → 6 V conversion behind the safety relay. SAFETY-OK (§9.3) and FAULT (§9.4) reach a Rev A board through the **EA rev A safety enable adapter** ([MCORE-101](https://plane.raybello.com/voltpak/browse/MCORE-101/)), a Pico 2 interposer: `platform/electronics/units/motion-controllers/04-build/jlcpcb/enable-adapter/` (README, design-notes) | ELC-MCB requirements (dependencies); EA design-notes §1 |
| Connector | 2-pin power on the MCB tray; part TBD-ELC-PWR | TBD-ELC-PWR |

## 9.3 SAFETY-OK signal (ELC-PWR → MCB-A, MCB-B; second, faster channel)
| Item | Value | Source |
|---|---|---|
| Meaning | **24 V high = motion allowed**; 0 V or open = stop | ELC-MCB revb_power_io §2 |
| Source | a safety-relay output contact of MAIN, switched with K1/K2, fed from the unswitched 24 V | TBD-ELC-PWR |
| Load | **≤ 8 mA per consumer** over 20–28 V (Rev B opto I_F = (24 − 1.2) V / 4.7 kΩ = 4.9 mA nominal; Rev A adapter 5.0–7.6 mA incl. its status LED); source sized for **≥ 32 mA** = 4 consumers × 8 mA (MCB-A, MCB-B, spare × 2) | ELC-MCB revb_power_io §2; EA design-notes §3.1 |
| Effect on the board | opto output AND firmware MotorEN → TB6612 STBY; removing 24 V forces STBY low in hardware within **Rev A adapter ≤ 100 µs** (≈ 63 µs calc at 70 °C with R8 fitted, ≈ 35–40 µs at 25 °C; bench test T-EA-03) and **Rev B ≈ 20 µs** (PC817 t_off ≈ 18 µs typ, UNVERIFIED) | ELC-MCB revb_power_io §2; EA design-notes §3.3; FW-MOT-R05 |
| Readback | opto output also to a GPIO; firmware reports "safety stop" over ICD-06 | ELC-MCB revb_power_io §2 |
| Connector | 2-pin on the MCB safety I/O connector, reverse-polarity protected | ELC-MCB revb_power_io §2 |

## 9.4 FAULT return (MCB-A, MCB-B, arm driver → ELC-IOB)
| Item | Value | Source |
|---|---|---|
| Form | opto-isolated **open collector**, **closed = healthy** (unpowered or hung board reads as fault) | ELC-MCB revb_power_io §3 |
| Rating | ≤ **30 V**, ≤ **10 mA** sink | ELC-MCB revb_power_io §3 |
| Consumer | one ELC-IOB 24 V isolated digital input per board (ELC-IOB-R05), with the IOB's pull-up to 24 V; **input "on" current ≤ 2 mA** (the Rev A adapter sinks ≥ 2.57 mA at end of life with 330 Ω and GPIO27 at 12 mA drive) | ELC-IOB-R05; EA design-notes §3.5 |
| Asserted on | encoder loss/CRC, following error, over-temperature, VM undervoltage (ICD-06 fault 50), watchdog reset, PGOOD low | ELC-MCB revb_power_io §3, §6 |
| Action | IOB reports it to SW-ORC (ICD-06 safety-state message); not a safety function by itself (the hardware chain acts on its own inputs) | SAF-HAZ interlocks §1 |

## 9.5 Arm power and Cat 1 stop (ADR-0019, owner decision 36)
| Item | Value | Source |
|---|---|---|
| Arm rail | 24 V from the 600 W motion PSU through **K5**, a **delayed** safety output of MAIN; own branch fuse **15 A** (TBD-ELC-PWR confirms; arm peak 240 W) | ADR-0019; ARM-INT design §6.1, R13 (PR #34) |
| Stop sequence | trigger → MAIN opens K1/K2 (stages, spin, heaters) ≤ 100 ms **and** asserts ARM STOP; the arm driver makes a controlled stop (2 m/s², 1 m/s² with a wafer); **K5 opens ≤ 0.5 s after the trigger even if the driver did nothing** | ARM-INT design §6.1 (PR #34); SAF-HAZ SF-01 |
| ARM STOP signal | 24 V signal from a MAIN contact to an ELC-IOB isolated input; IOB → `rebot_driver` stop (ICD-06 §6.5). Level as §9.3 (high = run). A hardware stop input on the arm controller, if the B601-DM has one, is preferred (UNVERIFIED) | ARM-INT design §6.1; TBD-ARM-INT |
| Arm-power state | an auxiliary contact of K5 to an IOB input (`arm_power`); the front-door guard locks release only with K5 open (SF-11) | ADR-0019; SAF-HAZ SF-11 |
| Guard locks | front-door guard-locking switches (FRM-ENC-R02): lock solenoid supply from ELC-PWR, released only when K5 is open **and** the IOB requests the unlock; lock-monitoring contact in MAIN | FRM-ENC-R02; SAF-HAZ SF-11 |
| No brake | the B601-DM has no joint brakes (ADR-0019); after K5 opens the arm rests on its park rest (ARM-INT P04) | ADR-0019; ARM-INT design §6.2 |

## 9.6 Relay status to ELC-IOB (ELC-PWR-R05)
Each of these is a potential-free status contact (or a 24 V signal) to an ELC-IOB 24 V isolated input; the IOB
publishes them in the ICD-06 safety-state message (which relay is open, which input tripped, reset state):
`main_ok`, `wet_permit`, `arm_power` (K5), `estop_front`, `estop_wet`, `door_L`, `door_R`, `door_wet`, `guard_lock_L/R`,
`heat_smoke`, `key_dev_mode`, `enable_device`, `airflow`, `leak_1`, `leak_2`. Count: 16 inputs (ELC-IOB-R05 has 16;
with the 2 MCB faults and the arm fault the IOB needs ≥ 19, see open item 09-3).

## 9.7 SF-13 heat/smoke input (ELC-PWR-R03)
| Item | Value | Source |
|---|---|---|
| Sensor | heat/smoke detector with a potential-free relay output, 24 V DC supplied; part TBD-FRM-ENC (rating UNVERIFIED) | SAF-HAZ SF-13 |
| Wiring | detector relay contact (closed = no alarm) in series in the MAIN input loop, the same channel type as the e-stop | SAF-HAZ interlocks §1 |
| Action | MAIN opens: **all rails off** (motion, arm via the Cat 1 sequence, heaters, WET PERMIT), alarm, notify; ≤ 100 ms after the detector trips | ELC-PWR-R03; SAF-HAZ SF-13 |
| Status | `heat_smoke` to the IOB (§9.6) | ELC-PWR-R05 |

## 9.8 Development (keyed maintenance) mode: key switch and enabling device (ADR-0019, SF-14)
The key switch and the enabling device are **ELC-PWR hardware and in the ELC-PWR BOM** (Project Manager decision on
ARM-INT Q6, PR #34); ARM-INT keeps the specification.

| Item | Value | Source |
|---|---|---|
| Key switch | 2-channel, key removable only in AUTO; contacts: 2 NO (DEV) into MAIN's door-bypass logic, 1 NC **in series with the WET PERMIT chain** (DEV ⇒ no chemistry, in hardware), 1 NO to the IOB (`key_dev_mode`) | ADR-0019; ARM-INT design §6.3 |
| Enabling device | 3-position, 2-channel hold-to-run (release or panic position = off) | ADR-0019; SAF-HAZ SF-14 |
| Logic | arm rail (K5) may stay closed with a front door open **only if** key = DEV **and** enabling device in position 2 on both channels; otherwise the door opening runs the normal SF-02 stop. Stages, spin and heaters stay off with a door open in either mode | ARM-INT design §6.3; SAF-HAZ SF-02, SF-14 |
| Speed | arm TCP ≤ 250 mm/s, enforced by the arm driver (no hardware speed monitor on the B601-DM); the enabling device is the hardware limit | ADR-0019; ARM-INT design §6.3 |
| Software | SW-UI selects the mode; `set_mode("maintenance")` is refused unless the IOB reports the key in DEV; every entry and exit logged (SYS-019) | ADR-0019 |

## 9.9 WET PERMIT and heater rail (summary; owner of the logic: ELC-PWR-R03)
WET PERMIT (relay #2) = MAIN ok AND extraction airflow proven AND no leak AND WET lid closed AND key not in DEV. It
enables the WET valve rail and closes the normally-open pressure-pot vent; its loss also opens the heater rail
(ignition removal). Response ≤ 1 s for airflow and leak (SAF-HAZ SF-05, SF-06).

## 9.10 Verification
| Item | Method |
|---|---|
| Rail range 20–28 V at full load | T: DMM at each MCB connector with all axes holding (ELC-PWR 05) |
| SAFETY-OK removal → STBY low | T: oscilloscope, enable input vs STBY, ≤ 100 µs (ELC-MCB 05) |
| FAULT closed = healthy | T: unpower and hang each board, IOB reads fault (ELC-MCB, ELC-IOB 05) |
| Cat 1 sequence, K5 ≤ 0.5 s | T: oscilloscope on ARM STOP and K5 with the arm at 250 mm/s (SAF-HAZ IT-01, IT-11) |
| SF-13 | T: detector test button opens MAIN (SAF-HAZ IT-13) |
| Development mode | T: SAF-HAZ IT-14 (key, enabling device, WET PERMIT forced off) |

## 9.11 Open items
| # | Item | Owner |
|---|---|---|
| 09-1 | Connector types and pin-outs of the MCB power + safety I/O connectors and the IOB status inputs | ELC-PWR, ELC-MCB, ELC-IOB |
| 09-2 | Does the B601-DM controller have a hardware stop input? If yes, ARM STOP goes there directly (UNVERIFIED) | ARM-INT |
| 09-3 | ELC-IOB isolated input count: 16 (R05) vs ≥ 19 needed by §9.4 + §9.6 | ELC-IOB |
| 09-4 | Heat/smoke detector part and rating | FRM-ENC, ELC-PWR |
| 09-5 | Safety-relay part (dual channel, delayed output for K5, manual reset) and PL d evidence | ELC-PWR, SAF-HAZ |
| 09-6 | SAFETY-OK source ≥ 32 mA (§9.3) and FAULT input "on" current ≤ 2 mA (§9.4) to be confirmed by the ELC-PWR and ELC-IOB designs; the ≤ 2 mA is allocated to ELC-IOB-R05 | ELC-PWR, ELC-IOB |

## Change log
| Date | Change | By |
|---|---|---|
| 2026-12-14 | One hotplate (owner decision 38, ADR-0021): §9.1 heater rail feeds the one CUR-HOT SSR | agent:claude-arm-int for PGM-REQ ([MCORE-61](https://plane.raybello.com/voltpak/browse/MCORE-61/)) |
| 2026-12-14 | §9.2 Rev A row → EA rev A adapter; §9.3 load ≤ 8 mA per consumer, source ≥ 32 mA, STBY effect Rev A ≤ 100 µs / Rev B ≈ 20 µs; §9.4 consumer "on" current ≤ 2 mA (ELC-IOB-R05); open item 09-6. Rev A STBY time updated for R8 fitted (EA PRD D6). From the EA rev A design review (PR #43, [MCORE-101](https://plane.raybello.com/voltpak/browse/MCORE-101/)) | agent:claude-elc-mcb ([MCORE-101](https://plane.raybello.com/voltpak/browse/MCORE-101/)) |
| 2026-12-14 | First draft from ELC-MCB revb_power_io (PR #33, [MCORE-124](https://plane.raybello.com/voltpak/browse/MCORE-124/)), SAF-HAZ interlocks (PR #37), ADR-0019 and ARM-INT design §6 (PR #34, PM decision Q6) | agent:claude-pgm-req ([MCORE-61](https://plane.raybello.com/voltpak/browse/MCORE-61/)) |
