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
             PSU 24 V control (PS3) ── K3/K4 (WET PERMIT, 30 s on-delay) ── WET valve rail (24 V) ──► wet valves, V9/V10, pot supply; pot vent (normally open)
             PSU 24 V control (PS3) unswitched ──────────── safety controller, SAFETY-OK, IOB, sensors, guard locks, V22
             PS1 tap before K1/K2 (F16) ─────────────────── FRM-ENC FFU 24 V DC
             PSU 12 V / 5 V unswitched ──────────────────── cell PC (12 V), fans, logic, USB, cameras
             SAFETY-OK (§9.3) ──► MCB-A, MCB-B enable inputs        relay status contacts (§9.6) ──► IOB inputs
             FAULT (§9.4) ◄── MCB-A, MCB-B, arm driver              ARM STOP (§9.5) ──► IOB ──► arm driver
 safety inputs: e-stops, coded door switches, guard locks, SF-13 heat/smoke (§9.7), key switch + enabling device (§9.8)
```
All signals outside the power enclosure are ≤ 24 V DC (DR-10). Rail sizes: ELC-PWR-R02. **As designed** (ELC-PWR
design §2, §8, PR #54 and #57; [MCORE-162](https://plane.raybello.com/voltpak/browse/MCORE-162/)): PS1 HRP-600-24 motion + arm + FFU tap, PS2 HRP-600-24 heaters,
PS3 HDR-150-24 control, PS4 HDR-150-12, PS5 MDR-60-5; safety controller **Pilz PNOZmulti 2 m B0 (772100)** with an
EF 8DI expansion. The WET valve rail is **24 V** (was written 12 V here; every merged valve is 24 V).

## 9.2 Safety-gated 24 V motion rail
| Item | Value | Source |
|---|---|---|
| Nominal / range at the board connector | 24 V; **20–28 V** including ripple, cable drop and the PSU adjustment | ELC-MCB revb_power_io §1 |
| Load per board | **MCB-B ≤ 0.66 A**, **MCB-A ≤ 0.27 A** (Rev B, 90 % buck efficiency UNVERIFIED; 15.8 W and 6.4 W) | ELC-MCB revb_power_io §1 |
| Board input protection | 2 A PTC, TVS (SMBJ28A class), reverse-polarity FET on each board | ELC-MCB revb_power_io §1 |
| Switching | removed by MAIN (K1/K2) ≤ 100 ms after e-stop, door open, SF-13 (SYS-016, ELC-PWR-R04); Cat 0 | ELC-PWR-R03, R04 |
| Tool port | +24 V on ICD-02 §2.4 pin 1 is taken from this rail, ≤ 1.0 A, fused on the source board; switched on only on SEATED | ICD-02 §2.4, §2.9 |
| Rev A | Rev A boards take 12 V / 6 V from a 24 V → 12 V and 24 V → 6 V conversion behind the safety relay. SAFETY-OK (§9.3) and FAULT (§9.4) reach a Rev A board through the **EA rev A safety enable adapter** ([MCORE-101](https://plane.raybello.com/voltpak/browse/MCORE-101/)), a Pico 2 interposer: `platform/electronics/units/motion-controllers/04-build/jlcpcb/enable-adapter/` (README, design-notes) | ELC-MCB requirements (dependencies); EA design-notes §1 |
| Rail at the board | PS1 set to 24.5 V; drop at 0.66 A over 2 m AWG 18 = 0.06 V: 20–28 V met | ELC-PWR design §8 |
| Connector | **Phoenix MSTB 2.5/2-STF-5.08** (12 A): pin 1 +24 V motion (after F11/F12), pin 2 0 V | ELC-PWR design §8 |

## 9.3 SAFETY-OK signal (ELC-PWR → MCB-A, MCB-B; second, faster channel)
| Item | Value | Source |
|---|---|---|
| Meaning | **24 V high = motion allowed**; 0 V or open = stop | ELC-MCB revb_power_io §2 |
| Source | **K1 aux NO + K2 aux NO in series** from PS3 via F41 0.5 A; **4 branches × 50 mA PTC** (≥ 32 mA met, ELC-PWR calc E) | ELC-PWR design §8 |
| Load | **≤ 8 mA per consumer** over 20–28 V (Rev B opto I_F = (24 − 1.2) V / 4.7 kΩ = 4.9 mA nominal; Rev A adapter 5.0–7.6 mA incl. its status LED); source sized for **≥ 32 mA** = 4 consumers × 8 mA (MCB-A, MCB-B, spare × 2) | ELC-MCB revb_power_io §2; EA design-notes §3.1 |
| Effect on the board | opto output AND firmware MotorEN → TB6612 STBY; removing 24 V forces STBY low in hardware within **Rev A adapter ≤ 100 µs** (≈ 63 µs calc at 70 °C with R8 fitted, ≈ 35–40 µs at 25 °C; bench test T-EA-03) and **Rev B ≈ 20 µs** (PC817 t_off ≈ 18 µs typ, UNVERIFIED) | ELC-MCB revb_power_io §2; EA design-notes §3.3; FW-MOT-R05 |
| Readback | opto output also to a GPIO; firmware reports "safety stop" over ICD-06 | ELC-MCB revb_power_io §2 |
| Connector | MCB safety I/O connector **Phoenix MC 1.5/4-STF-3.81**: 1 SAFETY-OK +, 2 SAFETY-OK 0 V, 3 FAULT collector, 4 FAULT emitter; reverse-polarity protected on the board | ELC-MCB revb_power_io §2; ELC-PWR design §8 |

## 9.4 FAULT return (MCB-A, MCB-B, MCB-C, arm driver → ELC-IOB)
| Item | Value | Source |
|---|---|---|
| Form | opto-isolated **open collector**, **closed = healthy** (unpowered or hung board reads as fault) | ELC-MCB revb_power_io §3 |
| Rating | ≤ **30 V**, ≤ **10 mA** sink | ELC-MCB revb_power_io §3 |
| Consumer | one ELC-IOB 24 V isolated digital input per board (ELC-IOB-R05), with the IOB's pull-up to 24 V; **input "on" current ≤ 2 mA** (the Rev A adapter sinks ≥ 2.57 mA at end of life with 330 Ω and GPIO27 at 12 mA drive) | ELC-IOB-R05; EA design-notes §3.5 |
| Asserted on | encoder loss/CRC, following error, over-temperature, VM undervoltage (ICD-06 fault 50), watchdog reset, PGOOD low | ELC-MCB revb_power_io §3, §6 |
| Action | IOB reports it to SW-ORC (ICD-06 safety-state message); not a safety function by itself (the hardware chain acts on its own inputs) | SAF-HAZ interlocks §1 |
| **4 FAULT return lines** | MCB-A (fine stage), MCB-B (coarse X/Y/θ), **MCB-C (WIO-PAL motor driver)** ([MCORE-231](https://plane.raybello.com/voltpak/browse/MCORE-231/)), arm driver (strapped to 24 V on no-fault — open collector held high through external pull-up) | §9.4 |

## 9.5 Arm power and Cat 1 stop (ADR-0019, owner decision 36)
| Item | Value | Source |
|---|---|---|
| Arm rail | 24 V from PS1 (4700 µF ahead of K5) through **K5 = two contactors K5A + K5B** on safety output SO2 with a **400 ms off-delay: K5 open 403–448 ms** after the trigger; fuse **F20 ATO 15 A** after K5, AWG 14; arm connector MSTB 2.5/2 to the vendor's power lead (vendor plug UNVERIFIED); arm peak 240 W | ADR-0019; ARM-INT design §6.1; ELC-PWR design §8 |
| Stop sequence | trigger → MAIN opens K1/K2 (stages, spin, heaters) ≤ 100 ms **and** asserts ARM STOP; the arm driver makes a controlled stop (2 m/s², 1 m/s² with a wafer); **K5 opens ≤ 0.5 s after the trigger even if the driver did nothing** | ARM-INT design §6.1 (PR #34); SAF-HAZ SF-01 |
| ARM STOP signal | the MAIN output SO1 tapped through a diode and 2.2 kΩ to an ELC-IOB isolated input (24 V = run, ≤ 10 mA, 1 ms filter, ≤ 20 ms to the driver); IOB → `rebot_driver` stop (ICD-06 §6.5). A hardware stop input on the arm controller, if the B601-DM has one, is preferred (UNVERIFIED, 09-2) | ARM-INT design §6.1; ELC-PWR design §8 |
| **ARM OFF request** (new) | ELC-IOB output → safety-controller input **I19**, 24 V = keep the arm on. For an SF-11 door request SW-ORC parks the arm, then the IOB drops the request and K5 opens; the doors unlock only after that (below) | ELC-PWR design §3, §8 |
| Arm-power state | an auxiliary contact of K5 to an IOB input (`arm_power`); the front-door guard locks release only with K5 open (SF-11) | ADR-0019; SAF-HAZ SF-11 |
| Guard locks | front-door coded guard-locking switches, **power-to-unlock**, OSSD pair = door closed **and** locked, chainable L + R, PL d class (FRM-ENC: Pilz PSENmlock mini; coil ≤ 4 W each). Lock supply: **PS3 → F43 2 A → K5A NC → K5B NC → IOB unlock relay → coils**. **Unlock rule (SF-11, Project Manager decision Q2 on the FRM-ENC design, PR #56, [MCORE-173](https://plane.raybello.com/voltpak/browse/MCORE-173/)):** the front doors unlock only with K5 (arm power) open **and** the MAIN motion and heater rails off, and the IOB requesting the unlock. With control power lost the doors stay locked (tool-operated auxiliary release on each switch). In development mode (§9.8) the doors may unlock with the arm powered under the key + enabling device | FRM-ENC-R02, R15; SAF-HAZ SF-11; ELC-PWR-R12 |
| No brake | the B601-DM has no joint brakes (ADR-0019); after K5 opens a parked arm rests seated on the park cradle P07–P11 (ARM-INT, [MCORE-240](https://plane.raybello.com/voltpak/browse/MCORE-240/)); away from the cradle it sags under gravity | ADR-0019; ARM-INT design §6.2 |
| **Hold time vs ramp** ([MCORE-244](https://plane.raybello.com/voltpak/browse/MCORE-244/)) | safety-relay trip with mains present: detection ≤ 50 ms + ramp from 250 mm/s = **175 ms** (2 m/s²) / **300 ms** (1 m/s², wafer) vs K5 open ≥ 403 ms: margin 228 / 103 ms, ADR-0019 rule K5 ≥ stop + 100 ms met. **Condition:** the Cat 1 stop ramp is a constant-deceleration ramp; it must not reuse the 100 ms jerk ramp of ordinary moves (that gives 366 / 400 ms and fails the rule). Rail rise from the stop energy 27.36 V ≤ 28 V; the Seeed discharge module LL-23 is not credited and is fitted for IT-11 | `00-program/requirements/calcs/arm_cat1_holdtime.py` A; ARM-INT calcs F1, E; ELC-PWR calcs D1–D3 |
| **Mains drop** ([MCORE-243](https://plane.raybello.com/voltpak/browse/MCORE-243/)) | no controlled stop: PS1 hold-up + bus capacitance give the arm ≤ 40 ms of drive power (HRP-600 16 ms at full load, UNVERIFIED) and the safety controller (PS3, 12 ms at 115 VAC) drops every output without the 400 ms off-delay; the arm coasts and sags from wherever it is. The guard locks are power-to-unlock, so the doors stay locked. SAF-HAZ M-11 (medium after mitigation) stays **open to M5** (**owner decision 2026-12-21**): the owner decides at M5 from the IT-11 sag and hold-up data whether to add a ≈ 0.5 F 24 V buffer on the arm rail + a mains-fail input that starts the Cat 1 stop (45–72 J for 300 ms); no buffer in the rev-1 BOM (`00-program/gates/M5.md`) | `arm_cat1_holdtime.py` B; SAF-HAZ FMEA M-11 |
| **Park seated input** ([MCORE-245](https://plane.raybello.com/voltpak/browse/MCORE-245/)) | `arm_park_seated`: diffuse optical sensor in the ARM-INT P09 cradle head looking at link6, 24 V PNP, on ELC-IOB X-J6.11 (DI24, spare until now). SW-ORC reports `parked` only when the joints are within 0.5° of the park pose **and** this input is on; the SF-11 unlock rule below uses that `parked` | ARM-INT design §6.2; ELC-IOB census #147 |

## 9.6 Relay status to ELC-IOB (ELC-PWR-R05)
**Connectors (ELC-PWR side):** Phoenix MC 1.5/10-ST-3.81 × 2. Besides the list below the IOB takes (ELC-PWR design §11,
[MCORE-166](https://plane.raybello.com/voltpak/browse/MCORE-166/)): 24 V isolated inputs (≤ 10 mA) `arm_stop` (1 ms filter), `main_ok`, `wet_permit`, `arm_power`, `heat_ok`,
`enclosure_thermostat` (55 °C); outputs ARM OFF request (I19), guard-unlock relay contact, heater SSR drive (24 V,
≤ 20 mA PWM, the SSR is on CUR-HOT).

Each of these is a potential-free status contact (or a 24 V signal) to an ELC-IOB 24 V isolated input; the IOB
publishes them in the ICD-06 safety-state message (which relay is open, which input tripped, reset state):
`main_ok`, `wet_permit`, `arm_power` (K5), `estop_front`, `estop_wet`, `door_L`, `door_R`, `door_wet`, `guard_lock_L/R`,
`smoke_B13`, `heat_B18` ([MCORE-232](https://plane.raybello.com/voltpak/browse/MCORE-232/)), `key_dev_mode`, `enable_device`, `airflow`, `leak_1`, `leak_2`. Count: 16 inputs (ELC-IOB-R05 has 16;
with the 2 MCB faults, the arm fault and the inputs above the IOB needs ≥ 25; allocated to the ELC-IOB expansion
board, ELC-IOB-R08, open item 09-3).

## 9.7 SF-13 heat/smoke input (ELC-PWR-R03)
| Item | Value | Source |
|---|---|---|
| Sensors | **two diverse detectors** (Project Manager Q3 on ELC-PWR: PL c not accepted): **B13** 4-wire 24 V photoelectric smoke detector with Form C (System Sensor 4WT-B class), Ø110 × 55, under the roof at bench **(150, 330)**; **B18** 57 °C + rate-of-rise heat detector, NC, Ø85 × 45, under the roof at **(275, 485)** (moved from (125, 465) out of the CUR canopy, FRM-ENC Q10, PR #57). FRM-ENC mounts them | ELC-PWR design §8; FRM-ENC design §2 |
| Wiring | B13 NC → I6, B18 NC → I20 on the EF 8DI expansion: 2-channel input with discrepancy monitoring; monthly test-button proof test; PFHd 6.8e-8 → **PL d** (ELC-PWR calc I). Each status also to the IOB | ELC-PWR design §8 |
| Arm keep-out | both detectors + 30 mm are keep-out boxes in ARM-INT `safety.py` (free jog can reach them; taught paths stay ≥ 140.2 / 88.6 mm away; ELC-PWR calc N `pwr_arm_check_output.txt`, re-run 2026-12-23 after the MCORE-257 mirror) | [MCORE-168](https://plane.raybello.com/voltpak/browse/MCORE-168/) (ARM-INT) |
| Action | MAIN opens: **all rails off** (motion, arm via the Cat 1 sequence, heaters, WET PERMIT), alarm, notify; ≤ 100 ms after the detector trips | ELC-PWR-R03; SAF-HAZ SF-13 |
| Status | `smoke_B13` and `heat_B18` to the IOB (§9.6; [MCORE-232](https://plane.raybello.com/voltpak/browse/MCORE-232/)) | ELC-PWR-R05 |

## 9.8 Development (keyed maintenance) mode: key switch and enabling device (ADR-0019, SF-14)
The key switch and the enabling device are **ELC-PWR hardware and in the ELC-PWR BOM** (Project Manager decision on
ARM-INT Q6, PR #34); ARM-INT keeps the specification.

| Item | Value | Source |
|---|---|---|
| Key switch | 2-channel, key removable only in AUTO; contacts: 2 NO (DEV) into MAIN's door-bypass logic, 1 NC **in series with the WET PERMIT chain** (DEV ⇒ no chemistry, in hardware), 1 NO to the IOB (`key_dev_mode`) | ADR-0019; ARM-INT design §6.3 |
| Enabling device | 3-position, 2-channel hold-to-run (release or panic position = off) | ADR-0019; SAF-HAZ SF-14 |
| Logic | arm rail (K5) may stay closed with a front door open **only if** key = DEV **and** enabling device in position 2 on both channels; otherwise the door opening runs the normal SF-02 stop. Stages, spin and heaters stay off with a door open in either mode | ARM-INT design §6.3; SAF-HAZ SF-02, SF-14 |
| Enabling release | releasing (or panic-squeezing) the enabling device runs a **Cat 1** stop of the arm (ARM STOP ≤ 20 ms, K5 open ≤ 0.5 s), **not Cat 0**: the B601-DM has no brakes and would fall next to a hand (Project Manager Q2 on ELC-PWR, PR #54; was Cat 0 in ARM-INT design §6.3, change filed on [MCORE-163](https://plane.raybello.com/voltpak/browse/MCORE-163/)) | ELC-PWR-R13; ADR-0019 |
| Wiring | key S10: 2 NO to I7/I8, NC in series with the airflow switch B14 on I11 (WET PERMIT), 4th NO to the IOB; enabling device S11: 2 ch to I9/I10, monitor to the IOB; pendant on M12 8-pin X10 (1-2 ch A, 3-4 ch B, 5-6 monitor, 7 24 V, 8 shield) | ELC-PWR design §8 |
| Speed | arm TCP ≤ 250 mm/s, enforced by the arm driver (no hardware speed monitor on the B601-DM); the enabling device is the hardware limit | ADR-0019; ARM-INT design §6.3 |
| Software | SW-UI selects the mode; `set_mode("maintenance")` is refused unless the IOB reports the key in DEV; every entry and exit logged (SYS-019) | ADR-0019 |

## 9.9 WET PERMIT and heater rail (summary; owner of the logic: ELC-PWR-R03)
WET PERMIT (relay #2) = MAIN ok AND extraction airflow proven AND no leak AND WET lid closed AND wet door closed AND
key not in DEV. It enables the WET valve rail and closes the normally-open pressure-pot vent; its loss also opens the
heater rail (ignition removal). Response ≤ 1 s for airflow and leak (SAF-HAZ SF-05, SF-06).

**As designed** (ELC-PWR R14, WET-EXH design §4; [MCORE-148](https://plane.raybello.com/voltpak/browse/MCORE-148/),
checked against the ELC-IOB census 2026-12-21: `airflow`, `leak_1`, `leak_2` on M-J4.14–16; `shutter_open`,
`shutter_closed`, `level_OX/IOD/SOL/AQ` on X-J7; shutter valve **V22** (WET-EXH's "V20", renumbered in ICD-07 §7.5) on
M-J6.7, unswitched 24 V; `fan_run` to the site-fan outlet relay on M-J16.10; SDP810 Δp on X-J11):
* `airflow` = WET-EXH **Dwyer 1910-00 NO contact** on the Ø80 orifice (closed = flow ≥ 100 m³/h), 24 V, ≥ 10 mA
  wetting, in series with the key NC (B14 on I11).
* `leak_1` = 1 optical sensor in the sub-enclosure; `leak_2` = 3 optical sensors in series in the cabinet; sensors
  24 V ≤ 25 mA, current-limited.
* WET PERMIT returns only after `airflow` has been closed **continuously for 30 s** (PNOZ timer in SO3, hardware
  on-delay; WET-EXH-R09, WET-BNC-R07); it opens ≤ 20 ms after the contact opens.
* Heater rail = SO4 = SO1 ∧ SO3 (MAIN and WET PERMIT); separate RESET WET.

## 9.10 Verification
| Item | Method |
|---|---|
| Rail range 20–28 V at full load | T: DMM at each MCB connector with all axes holding (ELC-PWR 05) |
| SAFETY-OK removal → STBY low | T: oscilloscope, enable input vs STBY, ≤ 100 µs (ELC-MCB 05) |
| FAULT closed = healthy | T: unpower and hang each board, IOB reads fault (ELC-MCB, ELC-IOB 05) |
| Cat 1 sequence, K5 ≤ 0.5 s | T: oscilloscope on ARM STOP and K5 with the arm at 250 mm/s (SAF-HAZ IT-01, IT-11) |
| Ramp inside the hold time | T: same capture with a wafer on the paddle: arm at rest ≤ 303 ms (K5 − 100 ms) after the trigger; record the ramp shape (constant deceleration) and the rail with LL-23 fitted (SAF-HAZ IT-11) |
| Park seated input | T: seat / lift the arm by 1° on J2 at the cradle, `arm_park_seated` follows; door unlock refused when off (SAF-HAZ IT-11) |
| SF-13 | T: detector test button opens MAIN (SAF-HAZ IT-13) |
| Development mode | T: SAF-HAZ IT-14 (key, enabling device, WET PERMIT forced off) |

## 9.11 Open items
| # | Item | Owner |
|---|---|---|
| 09-1 | Connector types and pin-outs: **closed on the ELC-PWR side** 2026-12-14 (§9.2, §9.3, §9.6); ELC-MCB and ELC-IOB confirm the mating halves | ELC-MCB, ELC-IOB |
| 09-2 | Does the B601-DM controller have a hardware stop input? If yes, ARM STOP goes there directly (UNVERIFIED) | ARM-INT |
| 09-3 | ELC-IOB isolated input count: **closed** 2026-12-21: 66 DI24 built (IOB-M 34, IOB-X 32), 51 used, 15 spare (29 %), all 25 safety-chain inputs on M-J2…J4 (ELC-IOB design §2, census) | — |
| 09-4 | Heat/smoke detector part and rating: **closed** (§9.7: B13 photoelectric + B18 heat, Form C / NC, 24 V) | — |
| 09-5 | Safety-relay part: **closed** (Pilz PNOZmulti 2 m B0 772100 + EF 8DI; PL d per function, ELC-PWR calc I) | — |
| 09-6 | SAFETY-OK source ≥ 32 mA: **met** (ELC-PWR calc E); FAULT input "on" current ≤ 2 mA stays with ELC-IOB-R05 | ELC-IOB |

## Change log
| Date | Change | By |
|---|---|---|
| 2026-12-23 | §9.7 "Arm keep-out": the taught-path distances to the detectors refreshed from 127.6 / 165.7 mm to **140.2 / 88.6 mm** (smoke / heat; ELC-PWR calc N, `platform/electronics/units/power-safety/02-design/calcs/pwr_arm_check_output.txt`, re-run after the MCORE-257 mirror, [MCORE-277](https://plane.raybello.com/voltpak/browse/MCORE-277/)). Text only: no other ICD text and no keep-out size changed. **Approved by the owner 2026-12-23** (text-only refresh, [MCORE-168](https://plane.raybello.com/voltpak/browse/MCORE-168/), PR #129). | agent:claude-swor-intakes for PGM-REQ ([MCORE-61](https://plane.raybello.com/voltpak/browse/MCORE-61/)) |
| 2026-12-21 | PGM-REQ catch-up (M3/M4 intakes): §9.5 hold time vs Cat 1 ramp with the constant-deceleration condition ([MCORE-244](https://plane.raybello.com/voltpak/browse/MCORE-244/)), mains-drop behaviour ([MCORE-243](https://plane.raybello.com/voltpak/browse/MCORE-243/)), park seated input `arm_park_seated` ([MCORE-245](https://plane.raybello.com/voltpak/browse/MCORE-245/)), no-brake row points at the park cradle; §9.9 WET-EXH signals checked against the ELC-IOB census ([MCORE-148](https://plane.raybello.com/voltpak/browse/MCORE-148/)); §9.10 two tests; 09-3 closed **Accepted by the owner 2026-12-21** (owner decision on PR #114, all 12 rows of its acceptance table). | agent:claude-pgm-req ([MCORE-61](https://plane.raybello.com/voltpak/browse/MCORE-61/)) |
| 2026-12-15 | PGM-REQ catch-up #3 (MCORE-61 PR #79): §9.4 heading and table: MCB-C added, 4 FAULT return lines named ([MCORE-231](https://plane.raybello.com/voltpak/browse/MCORE-231/)). §9.6/§9.7: `heat_smoke` split into `smoke_B13` and `heat_B18` ([MCORE-232](https://plane.raybello.com/voltpak/browse/MCORE-232/)). | agent:claude-pgm-req ([MCORE-61](https://plane.raybello.com/voltpak/browse/MCORE-61/)) |
| 2026-12-14 | PGM-REQ catch-up #2, ELC-PWR as designed (PR #54, #57): §9.1 rails and PSUs, WET valve rail **24 V**, FFU tap; §9.2 connector MSTB 2.5/2, 24.5 V set point; §9.3 SAFETY-OK from K1 + K2 aux, 4 × 50 mA PTC, MC 1.5/4 connector; §9.5 K5A/K5B 403–448 ms, F20 15 A, ARM STOP tap, new **ARM OFF request** (I19), guard-lock supply and **unlock rule: K5 open and MAIN motion + heater rails off** (FRM-ENC Q2); §9.6 IOB connectors and added inputs/outputs; §9.7 two diverse detectors B13 (150, 330) + B18 (275, 485), PL d; §9.8 **Cat 1 on enabling release**, wiring; §9.9 airflow/leak contacts, 30 s on-delay; 09-1/09-4/09-5 closed, 09-3 allocated ([MCORE-162](https://plane.raybello.com/voltpak/browse/MCORE-162/), [MCORE-163](https://plane.raybello.com/voltpak/browse/MCORE-163/), [MCORE-166](https://plane.raybello.com/voltpak/browse/MCORE-166/), [MCORE-168](https://plane.raybello.com/voltpak/browse/MCORE-168/), [MCORE-148](https://plane.raybello.com/voltpak/browse/MCORE-148/), [MCORE-173](https://plane.raybello.com/voltpak/browse/MCORE-173/)) | agent:claude-pgm-req ([MCORE-61](https://plane.raybello.com/voltpak/browse/MCORE-61/)) |
| 2026-12-14 | One hotplate (owner decision 38, ADR-0021): §9.1 heater rail feeds the one CUR-HOT SSR | agent:claude-arm-int for PGM-REQ ([MCORE-61](https://plane.raybello.com/voltpak/browse/MCORE-61/)) |
| 2026-12-14 | §9.2 Rev A row → EA rev A adapter; §9.3 load ≤ 8 mA per consumer, source ≥ 32 mA, STBY effect Rev A ≤ 100 µs / Rev B ≈ 20 µs; §9.4 consumer "on" current ≤ 2 mA (ELC-IOB-R05); open item 09-6. Rev A STBY time updated for R8 fitted (EA PRD D6). From the EA rev A design review (PR #43, [MCORE-101](https://plane.raybello.com/voltpak/browse/MCORE-101/)) | agent:claude-elc-mcb ([MCORE-101](https://plane.raybello.com/voltpak/browse/MCORE-101/)) |
| 2026-12-14 | First draft from ELC-MCB revb_power_io (PR #33, [MCORE-124](https://plane.raybello.com/voltpak/browse/MCORE-124/)), SAF-HAZ interlocks (PR #37), ADR-0019 and ARM-INT design §6 (PR #34, PM decision Q6) | agent:claude-pgm-req ([MCORE-61](https://plane.raybello.com/voltpak/browse/MCORE-61/)) |
