# ELC-IOB · Station I/O board — Design (Rev A)

Plane: [MCORE-50](https://plane.raybello.com/voltpak/browse/MCORE-50/) (ELC-IOB). Gate M3. Requirements:
`../01-requirements/requirements.md` (R01–R09 plan.md v1.2, R10–R22 derived). Interfaces: ICD-06 §6.3, ICD-07 §7.5,
ICD-09 §9.4–9.9 (all DRAFT). Follows the electronics pattern of ELC-MCB (PR #33) and ELC-PWR (PR #54, #57).

| What | File |
|---|---|
| **I/O census** (the one machine-readable I/O list) | `calcs/io_census.yaml` → `python3 calcs/iob_census.py` → `calcs/io_census.csv`, `calcs/io_census_table.md`, `calcs/iob_census_output.txt` |
| Electrical calcs A–O | `calcs/iob_calcs.py` → `calcs/iob_calcs_output.txt` |
| Schematic skeleton (KiCad 9) | `cad/gen_kicad.py` → `cad/kicad/iob_main.kicad_sch`, `cad/kicad/iob_exp.kicad_sch`, `cad/kicad/expected_nets.csv` |
| Placement study, 3D, JLC files | `cad/iob_cad.py` → `cad/export/ELC-IOB.step` + `.glb`, `cad/jlc/IOB-{M,X}_bom_jlc.csv`, `_cpl_placement.csv`, `_bom_full.csv`, `cad/iob_cad_output.txt` |
| Diagrams | `cad/diagrams.py` → `img/block_diagram.png`, `img/safety_logic.png`, `img/io_census.png` |
| BOM | `bom.csv` (cost against the allocation: §12) |

Every number below comes from those files. "UNVERIFIED" marks a value that waits for a datasheet or a measurement;
"ASSUMPTION" marks an engineering choice.

![ELC-IOB, cover off](img/assembly.png)
*ELC-IOB with the cover off: main board IOB-M (bottom, 8 mm standoffs) and expansion IOB-X (30 mm above it) on the
Carvera-milled 6061 base plate IOB-M01, 282 × 190 × 71 mm. Green blocks = 3.81 mm pluggable field terminals on all
four board edges.*

## 1. What this unit is, and the chosen concept

ELC-IOB is the one controller for everything in the cell that is not motion: heaters, both spin drives, 31 valve coils,
2 lid locks, 50 isolated inputs, 9 pressure sensors, the PRS LED, the FFU, the tool dock and changer, the rack, the
I²C sensors, the feeders on RS-485, and the status side of the ELC-PWR safety chain. Since plan.md v1.0 the merged
designs added 2–3 times the channels of R04/R05 (ICD-07 G-17, ICD-09 09-3); R09 put the extra on an expansion board.
This design starts from a census of every merged design and ICD (§2), then sizes the boards to it.

| Option | For | Against | Result |
|---|---|---|---|
| A. One large board (R01–R09 on 350 × 220) | one PCBA order, no ribbon | larger than the 160 × 140 placeholder and than any route-friendly panel; one fault = whole board swap; R09 asks for an expansion board | rejected |
| **B. Main board (R01–R08) + one expansion (R09) on the I²C/SPI header, stacked** | follows R06/R09 as written; the WET logic sits on one board that WET-BNC can bring up alone; 2 × 260 × 170 fits a Carvera base plate | two PCBA setups (§12); a ribbon in the path of the WET safety lines (made fail-safe, §5) | **chosen** |
| C. Distributed remote I/O per station (CAN or RS-485 nodes) | short harnesses | 5–6 more boards and firmwares; every hardware safety AND would cross a bus or need its own local logic; SYS-021 one connector per station still holds with B | rejected for rev 1 (v1.1 candidate) |

## 2. I/O census (step 1, R10)

![I/O census](img/io_census.png)

**Totals: 147 census signals (141 live channels + 6 built-in spare heater channels), 194 channels built, 53 spare
(37 %); every channel type ≥ 20 % spare** (`calcs/iob_census_output.txt`, RESULT: PASS).

| Type | Description | Main IOB-M | Expansion IOB-X | Built | Used | Spare |
|---|---|---|---|---|---|---|
| DI24 | 24 V isolated input, 1.35–2.37 mA | 34 | 32 | 66 | 51 | 15 (29 %) |
| DIOD | open-drain 5 V input (rack, changer Halls) | – | 10 | 10 | 7 | 3 |
| DOLS | 24 V low-side coil/valve driver | 18 | 28 | 46 | 35 | 11 (31 %) |
| DOSIG | 24 V signal out ≤ 20 mA (SSR × 3, ARM OFF, fan_run) | 6 | – | 6 | 3 | 3 |
| RLY | dry contact (guard unlock L/R) | 3 | – | 3 | 2 | 1 |
| DOOC | isolated open collector (EN, PWM, BRK, FFU PWM) | 10 | – | 10 | 8 | 2 (25 %) |
| TACH | frequency input | 8 | – | 8 | 6 | 2 |
| DOHS | switched supply (dock, changer rails) | – | 6 | 6 | 4 | 2 |
| DOLOG | 5 V logic out (changer H-bridge) | – | 4 | 4 | 2 | 2 |
| AIP | pressure sensor 0–10 V | 8 | 4 | 12 | 9 | 3 |
| AIID | tool ID analog | – | 3 | 3 | 2 | 1 |
| RTD | MAX31865 | 3 | 1 | 4 | 2 | 2 |
| OTC | SF-08 comparator channel | 3 | – | 3 | 1 | 2 |
| AO | DC analog out | 2 | – | 2 | 1 | 1 |
| I2C | mux segment | – | 8 | 8 | 6 | 2 |
| RS485 | port | 2 | – | 2 | 1 | 1 |
| USB | host link | 1 | – | 1 | 1 | 0 (one host link by architecture) |

**Channels per far-end unit:** WET-BNC 36, CTS-SPN 16, FRM-ENC 15, ELC-PWR 14, WET-EXH 12, CUR-HOT 9, ARM-ATC 7,
ARM-RCK 5, PRS-DCK 4, ELC-MCB 3, PRS-T4N 3, PRS-CHK 2, PRS-T3D 2, ARM-WEE 2, WIO-PAL 2, WIO-CAS 2, FRM-BAS 2, ARM-INT 2,
PRS-OPT 1, FDR-TAP 1, SW-ORC 1, spare (R02 heater channels 0 and 2) 6.

**2026-12-21, PGM-REQ catch-up ([MCORE-245](https://plane.raybello.com/voltpak/browse/MCORE-245/)):** signal 147
`arm_park_seated` (ARM-INT park "seated" sensor, a diffuse optical sensor in the P09 head, ARM-INT design §6.2) takes
the spare DI24 on X-J6.11 (resource X.DI24.24, net `spare_X_DI24_24` in the rev-1 schematic; the net is renamed at the
next `cad/gen_kicad.py` run, the copper does not change). X-J6 contact supply after it: 9 inputs × 2.3 mA + the
CTS waste capacitive sensor and the new optical sensor at ≤ 25 mA each (ZSE10-class allocation, UNVERIFIED) = 71 mA
≤ the 0.2 A PTC per connector (`power_out` contact_24v). DI24 spare 15 of 66 (29 %) ≥ 20 % (R10).

**Sources read** (not plan.md alone): ICD-06 §6.3, ICD-07 §7.1–7.5, ICD-09 §9.1–9.9; ELC-PWR design §2–§11 (PR #54,
#57); CTS-SPN §4.1, §6; CUR-HOT §4.1, bom; WET-EXH §4, §6, §13 and bom; WET-BNC §4.2, §6 and bom (PR #67); ARM-WEE Q7/Q8;
WIO-PAL §3, Q9 and bom; WIO-CAS R11, Q9; ARM-RCK R10, Q5; ARM-ATC §4, §7, Q4; PRS-DCK R13, R15; PRS-OPT O1; FRM-ENC §4,
§7, §14; SAF-HAZ `interlocks.md`; Plane intakes [MCORE-123](https://plane.raybello.com/voltpak/browse/MCORE-123/), [MCORE-148](https://plane.raybello.com/voltpak/browse/MCORE-148/), [MCORE-166](https://plane.raybello.com/voltpak/browse/MCORE-166/), [MCORE-180](https://plane.raybello.com/voltpak/browse/MCORE-180/), [MCORE-205](https://plane.raybello.com/voltpak/browse/MCORE-205/), [MCORE-213](https://plane.raybello.com/voltpak/browse/MCORE-213/), [MCORE-186](https://plane.raybello.com/voltpak/browse/MCORE-186/), [MCORE-207](https://plane.raybello.com/voltpak/browse/MCORE-207/), [MCORE-209](https://plane.raybello.com/voltpak/browse/MCORE-209/).
([MCORE-211](https://plane.raybello.com/voltpak/browse/MCORE-211/) and [MCORE-212](https://plane.raybello.com/voltpak/browse/MCORE-212/) were checked: they carry no IOB channel; 211's pulley ratio 2 is used in calc C.)

**Conflicts between sources, with the recommended answer** (each is a question in §14):

| # | Conflict | Recommendation |
|---|---|---|
| C1 | WET-BNC asks for a hardware "1.2 MΩ·cm comparator" to reset AQX, but its conductivity sensor is the EZO-EC, a digital I²C module | AQX reset = hardware DI-flow timer (24 s, AQ drain open) **AND** firmware EC ≥ 1.2 MΩ·cm for 5 s: firmware is never the only barrier (Q1) |
| C2 | CUR-HOT puts the SF-08 comparator on "its own sensor", but no BOM has that sensor | ELC-IOB buys it (IOB-C04, $10); CUR-HOT adds a Ø4 probe hole in CUR-M02 next to the PT100 (Q2, intake) |
| C3 | ICD-09 §9.4: 3 FAULT returns (MCB-A, MCB-B, arm driver). MCB-C exists since WIO-PAL Q7 ([MCORE-207](https://plane.raybello.com/voltpak/browse/MCORE-207/)); the B601-DM runs over USB-CAN and no hardware FAULT output is identified | 4 FAULT inputs; the arm one is kept, strapped closed until ARM-INT names a source (Q3) |
| C4 | ELC-PWR has one guard-unlock relay; ICD-06 has `guard_unlock` L and R | 2 relays (+1 spare) (Q4) |
| C5 | ICD-09 §9.6 lists one `heat_smoke`; there are two diverse detectors (B13 Form C, B18 single NC on I20) | 2 inputs; B18 needs a second contact (Q5, ELC-PWR) |
| C6 | ELC-PWR calls the door-request button "S5"; ICD-07 S5 is the ARM-WEE paddle sensor | rename the button S12 (Q6) |
| C7 | WET-BNC's lid 5/2 and the 4 pot valves have no numbers; WET-EXH's bom calls the shutter "V20" (ICD-07: V22) | V27 WET lid, V28–V31 P-OX/P-IOD/P-SOL/P-AQ (Q7) |
| C8 | Sensors S1–S4, S8 have no owner BOM; PAL-S06 is listed with a switch output, ICD-06 wants `ain/6/kpa` | each station keeps its sensor (S6, S7 already do); IOB carries S5 only (PM Q8 on ARM-WEE); order S6 as the analog variant (Q8) |
| C9 | [MCORE-205](https://plane.raybello.com/voltpak/browse/MCORE-205/) asks for 6 rack inputs / 66 mA; the merged ARM-RCK design has 5 / 55 mA (spare tool removed, [MCORE-201](https://plane.raybello.com/voltpak/browse/MCORE-201/)) | 5 used + the 6th header as a spare (Q9) |

The full table (every signal: board resource, connector pins, direction, level, current, ICD path, hardware block) is
in §16 and in `calcs/io_census.csv`.

## 3. Architecture (step 2)

![Block diagram](img/block_diagram.png)

* **IOB-M main board (R01–R08):** RP2350B (QFN-80, 48 GPIO, R01: shared toolchain with FW-MOT) + 16 MB flash; USB-CDC
  through a USB isolator (R06, R20); 2 × RS-485 (feeders + spare); 34 isolated inputs (all safety-chain I/O of R08 +
  the 2 spin chain read-backs); 16 valve outputs + 2 lock drivers (R04); 3 heater channels (R02); 2 spin channels
  (R03); 8 pressure inputs (R04 ≥ 6); the LED DC output (R07); 3 relays; the watchdog.
* **IOB-X expansion (R09–R16):** no MCU. It hangs on the main board's SPI (shift-register chains) and I²C (ADC,
  MAX31865 #4, TCA9548A mux) through a 20-way ribbon (M-J18 ↔ X-J2). It carries the WET valve rail coils and their
  discrete safety logic, the station inputs, the tool/rack I/O, the I²C segments and S9. It has its **own 24 V feed**
  from F42 and the **WET valve rail feed** from F47 (X-J1).
* **Ground and isolation:** the MCU logic sits on the field 0 V (one star point, bonded to PE in ELC-PWR only). The
  USB isolator separates the PC; the input optos and the output optos (EN, PWM) separate the field loops and the
  BLD-305S driver commons. All circuits are SELV ≤ 30 V (§10).

**MCU pin budget (RP2350B, 48 GPIO; functions checked against the RP2350 GPIO table at schematic capture in 04-build,
UNVERIFIED here):**

| Function | GPIO |
|---|---|
| SPI0: 74HC165 input chain (5), 74HC595 output chain (3), MAX31865 × 3 (SCK, MOSI, MISO, 2 latches, OE, 3 CS) | 9 |
| SPI1 to IOB-X (SCK, MOSI, MISO, 3 CS) | 6 |
| I²C0 on board (ADS7828, MCP4728), I²C1 to IOB-X | 4 |
| UART0/1 + DE for 2 × RS-485 | 6 |
| PWM: CTS speed, WET speed, FFU 1, FFU 2 | 4 |
| drive EN × 2 (series FET of HB1) | 2 |
| tach inputs (PIO period counters): 2 spindle, 2 FG, 2 FFU, 2 spare | 8 |
| `arm_stop` (IRQ), IOB-X INT, watchdog kick, latch reset | 4 |
| ADC: 24 V in, 5 V, board temperature | 3 |
| **Total / spare** | **46 / 2** |

SSR PWM (1 Hz), brakes, lock requests, relays, ARM OFF and `fan_run` sit on the 74HC595 chain: none needs better than
1 ms timing.

## 4. Channel circuits (templates; transistor-level sheets in 04-build)

| Type | Circuit | Key numbers (calc) |
|---|---|---|
| DI24 | 24 V → BZT52C8V2 → 8.2 kΩ → TLP291-4 LED (reverse diode across); logic side 47 kΩ pull-up + 22 nF → 74HC165 | 1.35 / 1.79 / 2.37 mA at 20.4 / 24 / 28.8 V; off below 9.3 V, on above 11.3 V worst CTR; 5.8× CTR margin; 1.03 ms filter (A) |
| FAULT (DI24) | same input, the IOB's 24 V feeds the MCB open collector through the opto LED | draws ≤ 2.37 mA < 2.57 mA the EA adapter sinks; "on" from 0.23 mA ≤ 2 mA (R05) (B) |
| DOLS | 74HC595 → AND with WD_OK → TPL7407L (40 V, 0.6 A, clamp diode to the group rail); PTC per group | 1.5 W coil = 62.5 mA; clamp energy ≤ 0.6 mJ (L) |
| Locks | 2 × AO3422 (60 V) in series: FET A gate = hardware ZERO (HB2), FET B gate = MCU request; SS16 clamp | lock solenoid ≈ 0.42 A UNVERIFIED, FETs sized 1 A |
| DOSIG | P-FET DMP3099L high-side + 470 Ω + TVS, short-proof; SSR channels have a second series FET from the SF-08 latch (HB3) | ≤ 20 mA (R08) |
| RLY | HF46F 24 V coil via 595 + NPN; contacts carry the K5-NC lock supply (2 A contact, lock 0.17 A) | – |
| DOOC | TLP291-4 output transistor to the BLD-305S input common (EN, PWM, BRK) or the San Ace PWM input | ≤ 30 V, ≤ 10 mA |
| TACH | 74HC14 Schmitt, 10 kΩ pull-up to 5 V, RC 10 µs, TPD4E05 ESD; PIO period counter | 3500 Hz max (6000 rpm × 35) (C) |
| AIP | 39 k / 13 k 0.1 % divider (0–10 V) → ADS7828, sensor 24 V from a PTC group | 0.062 kPa/LSB on vacuum (R16 ≤ 0.1) (F) |
| AIID | 10 kΩ to 3.3 V, read ratiometric by the IOB-X ADS7828 | 23× margin on the 0.295 V code step (G) |
| RTD | MAX31865, 430 Ω 0.1 % (PT100) / 4.3 kΩ (PT1000), 3-wire | – |
| OTC | own PT100 + 179.5 Ω 0.1 % bridge, zero-drift amp × 100, LMV393 window (> 210 °C, < −20 °C, open), 74HC74 latch | trip 208.1–211.0 °C ≤ 215 °C (D) |
| AO | MCP4728 (4.096 V) → LM358 difference amp × 2.5 on 24 V, referenced to the LDD −Vin wire (remote sense) | 0–10.24 V, 2.5 mV LSB = 0.14 % of 0.30 A (E) |
| DOHS | TPS1H100 (24 V, current limit set to 1.2 A) / TPS2553 (5 V, 0.25 A); fault flag into the 165 chain | ICD-02 §2.4 1.0 A / 0.2 A |

## 5. Hardware safety functions (R11) and their place in the ELC-PWR safety analysis

![Hardware safety blocks](img/safety_logic.png)

| Block | Function | Hardware barrier (works with the MCU dead or wrong) | Firmware role | SAF-HAZ SF / PLr | Category reached here |
|---|---|---|---|---|---|
| HB1 ×2 | drive enable | EN opto LED current flows only through the external chain (24 V motion rail → vacuum switch → lid closed+locked → WET PERMIT contact for WET) **and** the overspeed-OK FET **and** the MCU FET | may enable only if the chain is closed; reads `*_chain` | SF-04 (ESC off ≤ 100 ms on lid open), SF-09; PLr c / b | chain contacts are CTS/WET parts; IOB adds no single point that can enable: Cat 1-like for the IOB part |
| HB2 ×2 | lid-lock zero-speed AND | lock coil needs FET A (ZERO = spindle tach quiet 0.5 s ∧ motor FG quiet 0.5 s ∧ EN off ≥ 0.5 s) **and** FET B (MCU) | requests the unlock | SF-04, PLr c | 2 diverse speed channels + EN-off timer: an open tach, a broken belt or an open FG keeps the lid locked (calc C); Cat 2-like with the daily open/close as the test |
| HB3 ×3 | SF-08 over-temperature | own PT100 → bridge → window comparator → set-dominant latch → series FET in the SSR drive | PI control below 200 °C; reads the latch; may reset it only below the trip | SF-08, PLr c | two diverse layers with the CUR-HOT bimetals (ELC-PWR R15, "3-like", PL c) |
| HB4 | drain decoder | 74HC139 one-of-four + per-drain enable (OX/IOD: ¬SLV ∧ ¬full; SOL: ¬AQX ∧ S-BX ∧ ¬full; AQ: ¬full) | selects the drain | WET-BNC R13 segregation; SF-07 waste full (PLr a) | WET-BNC calc E1: 0 failing sequences of 1.74 M |
| HB5 | AQX / SLV latches | 74HC74, preset (SET) at power-up; set by drain reeds; SLV reset only by the DI-flow timer; AQX reset by the timer **and** firmware EC OK | EC reading (EZO-EC) | WET-BNC R13 | firmware alone cannot reset (Q1, PM approved). WET-BNC calc E1a/E1b re-run: 0 failing of 3.49 M sequences with the EC check and **without** it (hardware-only guarantee: timer ≥ 21.6 s vs 19 s modelled rinse, ×1.14); E1c: 1152 would fail only if the rinse model F1 were wrong (WET-BNC design §4.2) |
| HB6 | solvent overspeed | LM2907 F-V on the WET spindle tach, trip 117–123 rpm, latched, in series with the WET EN opto; armed by SOLV_ARMED (IOB-X, pulled to "armed" on IOB-M: a missing expansion keeps it armed) | caps at 100 rpm | WET-BNC R14 (22.5 % LEL rests on it) | – |
| HB7 | solvent dispense limiter + bowl level | continuous-on timer 3.6–4.4 s (≤ 4.5 s) blocks P-SOL/V14/V15; `bowl_level_high` blocks every dispense coil; S-BX contact in the solvent coil feed (wiring) | times the dispense | WET-BNC R14, R15 | – |
| HB8 | output watchdog | TPS3431 window watchdog: WD_OK gates every output driver enable; the 595 chain clears on reset | kicks it; host watchdog 2.0 s (FW-IO-R04) | SF-10, PLr a | – |

**What stays in ELC-PWR and is only read here:** MAIN, WET PERMIT, HEAT, the arm Cat 1 sequence, guard locking power
through K5A/K5B NC, SF-13 (PL d per ELC-PWR calc I). The WET valve rail reaches IOB-X only through K3/K4 (F47): **no
IOB output can energise a WET coil without WET PERMIT**, and the rail is never back-fed (it enters on its own pins and
its own fuse; the control 24 V and the WET rail share only 0 V). The IOB is not in any ELC-PWR PL d path: every
ELC-PWR function works with the IOB unplugged. The ARM OFF request fails safe (dropped on reset or watchdog → K5
opens 400 ms later), the guard-unlock relays only pass a supply that ELC-PWR has already gated.

**Known gap in the safety mapping (PM Q3 on PR #70, [MCORE-218](https://plane.raybello.com/voltpak/browse/MCORE-218/)):**
the arm FAULT input `fault_arm` (M-J3) is **not used, strapped to no-fault** at the connector until ARM-INT names a
hardware fault source on the B601-DM side (or confirms there is none and PGM-REQ drops it from ICD-09 §9.4). Until
then a hung or faulted arm driver is **not** reported to the IOB in hardware; the arm is covered only by the SW-ORC
driver state over USB-CAN and by the ELC-PWR chain (K5, Cat 1), which does not depend on this input. The strap is a
labelled link in the M-J3 plug (not a hidden jumper on the board), listed in the 04-build harness table, and FW-IO
reports `fault_arm` as "not wired" in the ICD-06 safety-state message instead of "healthy".

**Single faults checked (05 repeats them as tests):** MCU stuck high on any output → WD_OK low in ≤ 1.6 s (TPS3431,
UNVERIFIED) and HB1–HB7 still gate; ribbon unplugged → IOB-X outputs lose SPI and latch off (595 OE pulled high
on IOB-X), SOLV_ARMED reads armed; 5 V logic lost → every gate output low = every enable off; one opto failed short →
at worst a false "closed" status (status inputs are not safety functions, ICD-09 §9.4).

## 6. Power budget and protection (R18, R19)

| Feed | Plausible / worst | Fuse on the board | Limited-energy (61010-1 9.4) |
|---|---|---|---|
| IOB-M, control 24 V via F42 (M-J1) | 19.0 / 45.7 W = 0.79 / 2.24 A | F1 3.15 A T (OMNI-BLOK) | ≤ 100/Uo = 3.45 A: met (9 % margin) |
| IOB-X, control 24 V via F42 (X-J1) | 27.1 / 56.9 W = 1.13 / 2.79 A | F1 3.15 A T | met |
| IOB-X, WET valve rail via F47 (X-J1) | 9.0 / 15.0 W = 0.38 / 0.74 A | F2 2.0 A T | met |

* **Control rail total 46.2 W plausible** against the 40 W ELC-PWR allocated to IOB logic + valves + fans
  (`pwr_params.py`): **+6.2 W** on PS3 (84 → 90 W of 150 W, 60 %). F42 (5 A) carries 1.92 A plausible; the 5.03 A
  "worst" is every load at once (1 A tool on the dock, both blowers, all valves, the CTS lock), not credible. Reported to
  ELC-PWR (intake): F42 needs **two terminal outputs** (IOB-M and IOB-X), no new fuse.
* Reverse polarity: P-FET (AO4407A); TVS SMBJ33A on every 24 V input (stand-off 33 V > 29 V PSU ceiling).
* Every field output group behind its own PTC (0.5 A valve groups, 1.2 A TPS1H100 limit, 0.75 A ATC fuse, 0.1 A rack
  5 V): a short in one harness opens only its group.
* PRS-OPT LDD 24 V comes from ELC-PWR F45 (1 A) and passes M-J15 unswitched (R07 "24 V ≤ 0.5 A from the station I/O
  side").

## 7. Thermal (R19)

Board dissipation 1.9 W (IOB-M) + 1.7 W (IOB-X), mostly the input resistors and zeners. The 282 × 190 × 72 mm
aluminium stack (base plate + cover, open sides) sheds it at +4.3 K: about 39 °C at a 35 °C under-deck air
(ASSUMPTION: 30 °C room + 5 K next to ELC-PWR, whose inside is 46.5 °C behind its own wall). Parts are rated ≥ 85 °C;
margin > 25 K (calc K).

## 8. Connector plan and harness table

Field terminals are 3.81 mm pluggable headers, pin- and profile-compatible with Phoenix MC 1.5 (the ELC-PWR side
uses Phoenix MC 1.5/10-ST-3.81 plugs, R08): KF2EDG/15EDG-class headers and plugs at ≈ $0.10 per position against
≈ $0.30 for Phoenix (fit of a genuine Phoenix plug in the clone header: Q10). Pin-outs: `calcs/io_census.csv`
(every signal) and `cad/kicad/expected_nets.csv` (every pin incl. supplies).

| Board connector | Pos. | Mates / far end | Cable (proposal) | Length |
|---|---|---|---|---|
| M-J1 | MSTB 2 | ELC-PWR F42 output 1 | 2 × 0.75 mm² | 0.4 m |
| M-J2, M-J3 | MC 10 + 10 | ELC-PWR X3 terminals (status contacts, ARM STOP, FAULT ×4, ARM OFF, lock supply/L/R): mates the MC 1.5/10-ST-3.81 × 2 of R08 | 2 × 12-core 0.25 mm² | 0.4 m |
| M-J4 | MC 18 | safety field devices (aux contacts straight, ELC-PWR R05): e-stops, doors, locks, B13/B18, key, enabling, airflow, leaks, door request | 20-core 0.25 mm² + branches | 1.5 m |
| M-J5, M-J6 | MC 12 + 12 | under-deck valve manifold (ICD-07 §7.5: V1–V8, V11, V19–V22, V27) | 12-core 0.34 mm² | 1.0 m |
| M-J7, M-J8 | MC 14 + 14 | CTS / WET BLD-305S drivers (under deck) + station signal connectors (tach, FG, lock, chain) | 2 × 8-core shielded | 1.5 m |
| M-J9–J11 | MC 8 × 3 | heaters 0–2: CUR-HOT station connector CUR-C08 (RTD, OT PT100, SSR) | 6-core shielded | 1.5 m |
| M-J12, M-J13 | MC 12 + 12 | S1–S8 (3-wire each) | 3-core 0.25 mm² per sensor | 0.5–2 m |
| M-J14 | MC 8 | FDR-TAP feeder bus (A, B, 0 V, shield) + spare port | twisted pair 120 Ω | 1.5 m |
| M-J15 | MC 6 | PRS-OPT LDD-1000HS (24 V, 0 V, DIM, DIM ref) | 4-core | 1.5 m |
| M-J16 | MC 12 | FRM-ENC FFU fans (PWM, tach ×2), `fan_run` to the outlet relay | 6-core | 2.0 m |
| M-J17 | USB-B | cell PC | USB 2.0 | 1.0 m |
| X-J1 | MSTB 4 | ELC-PWR F42 output 2, WET rail F47 | 4 × 0.75 mm² | 0.4 m |
| X-J3, X-J4 | MC 16 + 16 | WET valve manifold under the deck (WET-BNC, CTS V9/V10), lid and S-BX loops | 2 × 20-core | 1.5 m |
| X-J5 | MC 10 | CUR blowers, cell LED strips | 4-core 0.5 mm² | 2.0 m |
| X-J6, X-J7 | MC 16 + 20 | station inputs (CTS, CUR, WIO; WET-EXH, WET-BNC) | per-station multicore via the SYS-021 signal connectors | 1–2 m |
| X-J8 | MC 10 | ARM-ATC changer cable (the 20-core arm cable, [MCORE-181](https://plane.raybello.com/voltpak/browse/MCORE-181/)) | – | 2.5 m |
| X-J9 | MC 8 | PRS-DCK harness split (ID, rails, Hall I²C) | shielded 8-core | 1.5 m |
| X-J10 | JST SH 3 × 6 | ARM-RCK presence boards (RCK-C12) | 3-core 28 AWG | 0.8 m |
| X-J11 | JST GH 4 × 8 | I²C segments: wet Δp, cell Δp, PRS env, roof env, EZO-EC, + 2 spare (dock Hall on X-J9) | 4-core shielded | ≤ 2 m at 100 kHz |
| X-J12, X-J13 | MC 12, MC 4 | S9 + 3 spare AI; WET PT1000 | – | 2 m |

## 9. Placement study and the unit in the cell (R22)

![IOB-M](img/iob_main_board.png)
![IOB-X](img/iob_expansion_board.png)
*Placement study (shelf-packed by functional block; the routed KiCad PCB in 04-build replaces the coordinates).
Edge budget (`cad/iob_cad_output.txt`): IOB-M S 238.7/260, N 233.5/260, W 149.9/170, E 167.8/170 mm; IOB-X S 196/260,
N 211.6/260, W 168.2/170, E 117.3/170. 0 interferences over 346 bodies.*

![Cell context](img/cell_context.png)

* Placement (`00-program/layout/placements.yaml`): bench (255, 15, 0) … (537, 205, 71), on the bench under the deck,
  in front of the ELC-PWR enclosure (y ≥ 215), right of the operator panel (x ≤ 225), left of the ELC-TMB placeholder
  (x ≥ 540). `tools/assemble_cell.py`: **0 warnings for ELC-IOB** (the 9 warnings in `build/cell_report.md` are other
  units' pre-existing ones).
* The back (N) edge faces the ELC-PWR enclosure 10 mm behind the base plate edge: its plugs leave upward between the
  boards. The front (S) edge faces the cell front, reachable after removing the front under-deck skirt.
* Mass: ≈ 1.6 kg (base plate 0.91 kg + cover 0.22 kg + 2 PCBA ≈ 0.35 kg + standoffs, plugs), against no allocation
  in ADR-0017 (the ELC line covers it, ELC-PWR 9.50 kg ≤ 10 kg is separate): reported to PGM-REQ for the roll-up.

## 10. IEC/UL 61010-1 (R20; compliance path ADR-0020)

| Clause (61010-1:2010+A1) | How it is met | Margin / evidence |
|---|---|---|
| 6.3 hazardous live | every IOB circuit is SELV ≤ 29 V DC (< 60 V DC); no mains on or through the IOB (the site-fan AC is switched by the outlet relay on a 24 V trigger, ADR-0022) | – |
| 6.7 clearance / creepage | no requirement between SELV circuits (functional insulation). Design rules: ≥ 0.5 mm 24 V nets to logic, ≥ 2.0 mm across the USB isolator and the optos, ≥ 1.0 mm to the mounting holes (not bonded; 0 V–PE bond at ELC-PWR only) | design ≥ requirement (0.0 mm) everywhere; JLC minimum 0.1 mm |
| 9.4 limited-energy circuits | each feed fused ≤ 3.15 A T ≤ 100/Uo = 3.45 A at Uo 29 V → every field output and harness is limited-energy: no fire enclosure needed for the wiring | 9 % (thin: a 3.5 A fuse would fail it; note on the board silk) |
| 9.6 overcurrent | board fuses + group PTCs + ELC-PWR F42/F47 upstream | calc J |
| 10 temperature | +4.3 K enclosure rise | calc K |
| 5.1 marking | silk: input voltage/current, fuse ratings at each holder, connector names matching the harness table | 04-build |
| IEC 61000-4-2 (ESD, by reference) | TVS on every 24 V input, the 8.2 k + zener inherently protects DI24, TPD4E05 on tach, I²C, RS-485 (SM712), logic headers; ±8 kV contact target | T in 05 |

Clause numbers and the 9.4 table values are UNVERIFIED until checked against the purchased standard text (same status
as ELC-PWR design §9).

## 11. Fabrication routes and Carvera-milled parts (R21; AGENTS.md 3b)

* **PCBs: JLCPCB PCBA** (FR4 is excluded from the Carvera by the owner rule). 4 layers (signal / 0 V / 24 V + 5 V
  pours / signal) for the return paths of 46 coil outputs. JLC files: `cad/jlc/IOB-{M,X}_bom_jlc.csv` and
  `_cpl_placement.csv` from the placement study; LCSC codes are filled only where an earlier MCore JLC order used them
  (EA rev A), the rest are matched at the JLC BOM upload (04-build) — **the CPL coordinates are placeholders until the
  routed PCB exists** (04-build exports the real CPL with kicad-cli). THT headers, relays and film capacitors are owner
  hand-soldered (`_bom_full.csv`, "owner/THT").

**Carvera-milled parts**

| Part | Stock | Setups | Critical tolerance vs Carvera | Machine time (`carvera_rev1.py`) |
|---|---|---|---|---|
| IOB-M01 base plate 282 × 190 × 6.35 | 6061 1/4 in plate (near-net, 12 × 8 in) | 1 | none tighter than ±0.1 mm (M3 tapped bosses, foot holes) vs ±0.005 mm held: met | 0.93 h (queue #88, P7, gate M3) |

Why the others go elsewhere: the cover IOB-S01 (5052 1.5 mm, 282 × 190) fits the Carvera, but ~60 louvre slots cut
faster on the laser and it rides the next SendCutSend order (`carvera_rev1.py` REVIEW class C); standoffs are COTS.

## 12. Cost against the allocation (AGENTS.md 4a)

**BOM $300 vs allocation $156 (`cost-allocations.md`: $138 + $18 for S5 moved from ARM-WEE): +$144 — accepted for
rev 1 by the owner (Q11, MCORE-220); levers below are MV-study candidates.** Per cell, with the PCBA fixed costs of a 2-set build (cell 1 + bring-up spare) split over 2:

| Line | $ | Basis |
|---|---|---|
| IOB-M PCB + PCBA | 102.80 | 4-layer 260 × 170 5 pcs $52 (ESTIMATE); SMT parts $40.60; setup + stencil + engineering $34.50 + 23 extended types × $3, over 2 builds |
| IOB-M headers, plugs, relays | 19.55 | 164 positions × $0.10, 3 relays |
| IOB-X PCB + PCBA | 77.90 | as above; SMT parts $27.13, 15 extended types |
| IOB-X headers, plugs, film caps | 17.37 | 128 positions + JST |
| Base plate (Carvera stock), cover (SendCutSend), standoffs, ribbon | 53.60 | ESTIMATE |
| S5 + restrictor (moved from ARM-WEE), SF-08 PT100 (C2), dummy resistors | 28.50 | PM Q8 on ARM-WEE; C2 |
| **Total** | **299.72** | `bom.csv` |

Price basis: LCSC/JLC class prices (ESTIMATE, UNVERIFIED until the JLC BOM upload and a live quote). The $138 was sized
for R04/R05 (16 valves, 16 inputs on one ELC-MCB-class board); the census has 140 channels on two boards (G-17).
Levers (MV cost-down study if the owner accepts the overrun for rev 1):
1. build 5 sets instead of 2 (one PCBA setup per board, the spares serve later cells): fixed costs $288 over 5 instead of 2, −$86 per cell;
2. replace extended parts by JLC basic ones where they exist (e.g. ADuM3160 → CH340 + basic digital isolator, OPA2333 →
   basic zero-drift): −$25 per cell (fees) to −$30;
3. one 4-layer board instead of two at the MV respin, once the channel list is frozen (one setup, no ribbon): −$40;
4. Phoenix-compatible plugs only where they mate ELC-PWR (already the case).
Levers 1–3 overlap (3 removes one of the setups that 1 spreads): together ≈ −$120 → ≈ $180 per cell.

`cost-allocations.md` and `cost-rollup.md` are re-run in this PR: projected cell $20,855 → $21,017.

## 13. Requirement trace

| Req | How it is met | Status / verification |
|---|---|---|
| ELC-IOB-R01 MCU | RP2350B, same SDK and toolchain as FW-MOT | met; I |
| ELC-IOB-R02 heaters | 3 channels: MAX31865 PT100 + independent OT comparator (own PT100, 208.1–211.0 °C, latched) + SSR drive AND-ed with the latch (HB3) | met by design; T (SAF-HAZ IT-08) |
| ELC-IOB-R03 spin | 2 channels: isolated PWM, EN (HB1), BRK, spindle tach + FG | met; T |
| ELC-IOB-R04 pneumatics | 16 valve outputs on IOB-M (14 used) + 2 lock drivers; 8 pressure inputs (≥ 6) | met; T |
| ELC-IOB-R05 inputs | 34 isolated inputs on IOB-M (16 required); FAULT "on" at ≤ 2 mA (0.23 mA LED threshold) | met; T |
| ELC-IOB-R06 bus | RS-485 × 2, I²C/SPI expansion header (M-J18), isolated USB-CDC | met; T |
| ELC-IOB-R07 analog out | MCP4728 + remote-sense difference amp, 0–10.24 V DC, no PWM; LDD 24 V passes from F45 | met; T (LDD-H DIM range UNVERIFIED) |
| ELC-IOB-R08 safety-chain I/O | 25 isolated safety inputs (≥ 25); ARM STOP on IRQ with 1.03 ms filter, ≤ 2.2 ms to the PC; ARM OFF request, 2 unlock relays, SSR drives ≤ 20 mA; M-J2/J3 mate MC 1.5/10-ST-3.81 × 2 | met (fit Q10); T |
| ELC-IOB-R09 expansion | IOB-X carries every R09 channel (census check "all present") | met; T |
| ELC-IOB-R10 capacity | ≥ 20 % spare per type (§2) | met; A |
| ELC-IOB-R11 hardware safety | HB1–HB8 (§5) | met by design; T |
| ELC-IOB-R12 WET valve logic | §5 HB4/HB5/HB7, coil commons on X-J3/X-J4, latches preset at power-up | met (Q1); T |
| ELC-IOB-R13 spin I/O | §4, HB1/HB2; 35 p/rev resolves 60 rpm creep at 35 Hz | met; T |
| ELC-IOB-R14 tools, rack | dock/changer/rack channels on IOB-X | met (Q9); T |
| ELC-IOB-R15 enclosure/env | FFU PWM/tach, LED PWM, 8 I²C segments (SDP810 × 2 on their own) | met; T |
| ELC-IOB-R16 analog sensors | 12 AIP, 0.062 kPa/LSB; S5 on this BOM | met (Q8); T |
| ELC-IOB-R17 input electrical | 2.37 mA max ≤ 3 mA; off < 9.3 V | met; T |
| ELC-IOB-R18 outputs | TPL7407L 0.6 A with clamps; PTC groups; WD_OK + reset-safe 595 | met; T |
| ELC-IOB-R19 power, protection | §6 | met, thin (9 %); A, T |
| ELC-IOB-R20 isolation, compliance | §10 | met by design; A, T |
| ELC-IOB-R21 fabrication | JLC PCBA; Carvera base plate | met; I |
| ELC-IOB-R22 space, cost | 0 cell warnings; cost +$144 over the allocation | met under owner decision Q11 (rev 1) |

## 14. Questions and decisions (PM review round 1 on PR #70, 2026-12-15: Q1–Q10, Q12 approved as recommended; owner Q11 accepted)

| # | Question | Recommendation (decision: approved as recommended unless noted) |
|---|---|---|
| Q1 | WET-BNC wants a hardware 1.2 MΩ·cm comparator for the AQX reset, but the EZO-EC is digital (C1). | AQX reset = hardware DI-flow timer (24 s with the AQ drain open) **AND** firmware EC ≥ 1.2 MΩ·cm for 5 s. Alternative: an analog conductivity front end on IOB-X (+$15, second cell electrode pair). **PM: approved**, condition met: WET-BNC calc E1a/E1b re-run, guarantee recorded in WET-BNC design §4.2. |
| Q2 | The SF-08 "own sensor" is in no BOM (C2). | IOB-C04 PT100 on this BOM ($10); CUR-HOT adds a second Ø4 hole in CUR-M02 (intake). |
| Q3 | FAULT returns: MCB-C missing in ICD-09; the arm "driver FAULT" has no identified hardware source (C3). | 4 inputs; arm input strapped until ARM-INT names a source; ICD-09 §9.4 updated by PGM-REQ. **PM: approved**, condition met: known gap in §5. |
| Q4 | One or two guard-unlock relays (C4)? | Two (L, R) per ICD-06, + 1 spare. |
| Q5 | `heat_smoke` status: B18 has only one contact (C5). | ELC-PWR picks a B18 with a second NC/NO contact (or reads the PNOZ status of I20); 2 IOB inputs. |
| Q6 | "S5" names both the door-request button and the paddle sensor (C6). | Button → S12 in ELC-PWR and ICD-09. |
| Q7 | Numbers for the WET lid 5/2 and the 4 pot valves (C7). | V27 WET lid; V28 P-OX, V29 P-IOD, V30 P-SOL, V31 P-AQ in ICD-07 §7.5. |
| Q8 | S1–S4, S8 have no BOM owner; PAL-S06 is a switch-output part (C8). | Each station's BOM carries its sensor (S1/S2 in the utilities allowance, S3 PRS-CHK, S4 PRS-T4N, S8/S9 WET-BNC); only S5 here (ARM-WEE Q8); S6 ordered as the 1–5 V variant. |
| Q9 | Rack inputs 6 / 66 mA ([MCORE-205](https://plane.raybello.com/voltpak/browse/MCORE-205/)) vs 5 / 55 mA (ARM-RCK design) (C9). | 5 used + a 6th spare header; close MCORE-205 against the merged design. |
| Q10 | R08 names Phoenix MC 1.5/10-ST-3.81 plugs; the IOB uses Phoenix-compatible clone headers ($0.04 vs ~$0.25 per position). | Keep the clones; check the fit of one Phoenix plug at bring-up; fall back to genuine Phoenix headers for M-J2/J3 only (+$5). |
| Q11 (**owner, cost**) | ELC-IOB BOM **$300 vs $156** allocation (+$144): 140 channels on two PCBAs against an allocation sized for R04/R05. | Accept ≈ $300 for rev 1 (2-set build); levers 1–3 (§12) to ≈ $180 in the MV cost-down study. **Owner: accepted** about $300 for rev 1, levers to the MV study ([MCORE-220](https://plane.raybello.com/voltpak/browse/MCORE-220/), 2026-12-15). |
| Q12 | ELC-PWR F42 now feeds two boards (+6.2 W on PS3, 90 W of 150 W). | Two terminal outputs on F42 (5 A, 1.92 A plausible); no new fuse; ELC-PWR notes it in 04-build (intake). |

## 15. UNVERIFIED and verification approach

* Datasheet values: TLP291-4 CTR at 1 mA, TPL7407L R_on and thermal limits, LM2907 accuracy, TPS3431 timeout, MCP4728,
  ADS7828 timing, ADuM3160 creepage, BLD-305S EN/PWM/BRK/speed-pulse inputs (CTS-SPN OI-1), 42BLR83 pole pairs (FG),
  LDD-1000HS DIM range, coil powers (1.5 W allocation) and the CTS lock solenoid current, ZSE10 sensor supply.
* Prices: every line is an ESTIMATE until the JLC BOM upload and quotes (04-build).
* ERC/DRC: kicad-cli is not installed on the design workstation; the generated `.kicad_sch` files were checked for
  balanced S-expressions and their connector nets against `expected_nets.csv` only. 04-build captures the
  transistor-level sheets, runs ERC/DRC with kicad-cli and exports the real CPL.
* **05 test plan (draft):** input thresholds and currents at 20.4/24/28.8 V; FAULT with the EA adapter; every output
  into its real coil with scope on release time; HB1–HB8 fault-injection (pull the tach, short the FG, unplug the
  ribbon, kill 5 V, force the MCU high) — each must leave the hazard off; SF-08 trip with a decade box (208–211 °C
  equivalent) and with a heated probe; overspeed trip with a signal generator 65–75 Hz; DI-flow and dispense timers
  with a stopwatch; LED DIM linearity 0–0.5 A; ESD ±8 kV on each connector; thermal at 30 °C room.

## 16. Changes requested from other units (intakes; owners review)

| To | Change |
|---|---|
| PGM-REQ (ICD-06/07/09), [MCORE-215](https://plane.raybello.com/voltpak/browse/MCORE-215/) | ICD-09 §9.4 4 FAULT returns (MCB-C); §9.6 IOB pin-outs M-J2/J3/J4, `heat_smoke` → `smoke_B13` + `heat_B18`, door-request button S12; ICD-07 §7.5 V27–V31, WET-EXH "V20" = V22; ICD-06 §6.3 `env/light`, `din/*` names of the census, `dock/*`, `atc/*`, `wet/0/latch`; F42 two feeds |
| CUR-HOT, [MCORE-216](https://plane.raybello.com/voltpak/browse/MCORE-216/) | second Ø4 probe hole in CUR-M02 for the SF-08 PT100 (IOB-C04) |
| ELC-PWR, [MCORE-217](https://plane.raybello.com/voltpak/browse/MCORE-217/) | B18 with a status contact (Q5); button S12 (Q6); F42 two terminal outputs, +6.2 W on PS3 (Q12) |
| ARM-INT, [MCORE-218](https://plane.raybello.com/voltpak/browse/MCORE-218/) | name the arm FAULT source, or confirm none (Q3) |
| WIO-PAL, [MCORE-219](https://plane.raybello.com/voltpak/browse/MCORE-219/) | PAL-S06 analog-output variant (Q8) |
| CTS-SPN / WET-BNC, [MCORE-219](https://plane.raybello.com/voltpak/browse/MCORE-219/) | tach slot sensor with a built-in amplifier (EE-SX67x class, 3 wires 5–24 V) instead of the bare EE-SX1041 (no LED resistor in the harness); the BLD-305S speed-pulse output wired to the IOB (FG, HB2 channel B) |

## 17. Full I/O census table

Generated from `calcs/io_census.yaml` by `calcs/iob_census.py` (do not edit here; edit the YAML and re-run).

| # | Name | Unit | Type | Board resource | Pins | Dir | Level | mA | ICD path | HW block |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | `arm_stop` | ELC-PWR | DI24 | M.DI24.01 | M-J2.3 | in | 24 V = run | 2.3 | `safety/inputs.arm_stop; ICD-09 9.5` |  |
| 2 | `main_ok` | ELC-PWR | DI24 | M.DI24.02 | M-J2.4 | in | 24 V contact | 2.3 | `safety/inputs.main_ok; ICD-09 9.6` |  |
| 3 | `wet_permit` | ELC-PWR | DI24 | M.DI24.03 | M-J2.5 | in | 24 V contact | 2.3 | `safety/inputs.wet_permit; ICD-09 9.6` |  |
| 4 | `arm_power` | ELC-PWR | DI24 | M.DI24.04 | M-J2.6 | in | 24 V contact | 2.3 | `safety/inputs.arm_power; ICD-09 9.5` |  |
| 5 | `heat_ok` | ELC-PWR | DI24 | M.DI24.05 | M-J2.7 | in | 24 V contact | 2.3 | `safety/inputs.heat_ok; ICD-09 9.6` |  |
| 6 | `enclosure_thermostat` | ELC-PWR | DI24 | M.DI24.06 | M-J2.8 | in | 24 V contact | 2.3 | `safety/inputs.enclosure_thermostat` |  |
| 7 | `fault_mcb_a` | ELC-MCB | DI24 | M.DI24.07 | M-J2.9 | in | OC closed = healthy | 1.9 | `safety/inputs.fault_mcb_a; ICD-09 9.4` |  |
| 8 | `fault_mcb_b` | ELC-MCB | DI24 | M.DI24.08 | M-J2.10 | in | OC closed = healthy | 1.9 | `safety/inputs.fault_mcb_b; ICD-09 9.4` |  |
| 9 | `fault_mcb_c` | ELC-MCB | DI24 | M.DI24.09 | M-J3.4 | in | OC closed = healthy | 1.9 | `safety/inputs.fault_mcb_c` |  |
| 10 | `fault_arm` | ARM-INT | DI24 | M.DI24.10 | M-J3.5 | in | OC closed = healthy | 1.9 | `safety/inputs.fault_arm; ICD-09 9.4` |  |
| 11 | `arm_off_request` | ELC-PWR | DOSIG | M.DOSIG.01 | M-J3.6 | out | 24 V = keep arm on | 10 | `safety/arm_off_request; ICD-09 9.5` |  |
| 12 | `guard_unlock_L` | FRM-ENC | RLY | M.RLY.01 | M-J3.7 | out | 24 V lock coil | 170 | `safety/guard_unlock L` | SF-11 |
| 13 | `guard_unlock_R` | FRM-ENC | RLY | M.RLY.02 | M-J3.8 | out | 24 V lock coil | 170 | `safety/guard_unlock R` | SF-11 |
| 14 | `estop_front` | ELC-PWR | DI24 | M.DI24.11 | M-J4.3 | in | 24 V contact | 2.3 | `safety/inputs.estop_front` |  |
| 15 | `estop_wet` | ELC-PWR | DI24 | M.DI24.12 | M-J4.4 | in | 24 V contact | 2.3 | `safety/inputs.estop_wet` |  |
| 16 | `door_L` | FRM-ENC | DI24 | M.DI24.13 | M-J4.5 | in | 24 V signal | 2.3 | `safety/inputs.door_L` |  |
| 17 | `door_R` | FRM-ENC | DI24 | M.DI24.14 | M-J4.6 | in | 24 V signal | 2.3 | `safety/inputs.door_R` |  |
| 18 | `door_wet` | FRM-ENC | DI24 | M.DI24.15 | M-J4.7 | in | 24 V contact | 2.3 | `safety/inputs.door_wet` |  |
| 19 | `guard_lock_L` | FRM-ENC | DI24 | M.DI24.16 | M-J4.8 | in | 24 V signal | 2.3 | `safety/inputs.guard_lock_L` |  |
| 20 | `guard_lock_R` | FRM-ENC | DI24 | M.DI24.17 | M-J4.9 | in | 24 V signal | 2.3 | `safety/inputs.guard_lock_R` |  |
| 21 | `smoke_B13` | ELC-PWR | DI24 | M.DI24.18 | M-J4.10 | in | 24 V contact (Form C NO) | 2.3 | `safety/inputs.heat_smoke` |  |
| 22 | `heat_B18` | ELC-PWR | DI24 | M.DI24.19 | M-J4.11 | in | 24 V contact | 2.3 | `safety/inputs.heat_smoke` |  |
| 23 | `key_dev_mode` | ELC-PWR | DI24 | M.DI24.20 | M-J4.12 | in | 24 V contact | 2.3 | `safety/inputs.key_dev_mode` |  |
| 24 | `enable_device` | ELC-PWR | DI24 | M.DI24.21 | M-J4.13 | in | 24 V contact | 2.3 | `safety/inputs.enable_device` |  |
| 25 | `airflow` | WET-EXH | DI24 | M.DI24.22 | M-J4.14 | in | 24 V contact | 2.3 | `safety/inputs.airflow` |  |
| 26 | `leak_1` | WET-EXH | DI24 | M.DI24.23 | M-J4.15 | in | 24 V signal | 2.3 | `safety/inputs.leak_1` |  |
| 27 | `leak_2` | WET-EXH | DI24 | M.DI24.24 | M-J4.16 | in | 24 V signal | 2.3 | `safety/inputs.leak_2` |  |
| 28 | `door_request` | ELC-PWR | DI24 | M.DI24.25 | M-J4.17 | in | 24 V contact (button) | 2.3 | `safety/inputs.door_request` |  |
| 29 | `cts_pwm` | CTS-SPN | DOOC | M.DOOC.01 | M-J7.3,M-J7.4 | out | driver 5 V side | 5 | `spin/0/rpm_set` |  |
| 30 | `cts_en` | CTS-SPN | DOOC | M.DOOC.02 | M-J7.5,M-J7.6 | out | driver EN to COM | 5 | `spin/0/state` | SF-04/SF-09 drive enable AND (chain 24 V AND MCU EN) |
| 31 | `cts_brk` | CTS-SPN | DOOC | M.DOOC.03 | M-J7.7,M-J7.8 | out | driver BRK to COM | 5 | `spin/0/index` |  |
| 32 | `cts_tach` | CTS-SPN | TACH | M.TACH.01 | M-J7.9,M-J7.10 | in | EE-SX1041 OC, 5 V pull-up | 10 | `spin/0/rpm` | SF-04 zero-speed channel A |
| 33 | `cts_fg` | CTS-SPN | TACH | M.TACH.02 | M-J7.11,M-J7.12 | in | BLD-305S speed pulse OC | 2 | `spin/0/rpm` | SF-04 zero-speed channel B (diverse: motor halls) |
| 34 | `cts_lock` | CTS-SPN | DOLS | M.DOLS.01 | M-J7.13 | out | 24 V solenoid, energised = unlocked | 420 | `spin/0/lid` | SF-04 zero-speed AND (MCU request AND zero speed A AND B AND EN off >= 0.5 s) |
| 35 | `cts_chain` | CTS-SPN | DI24 | M.DI24.26 | M-J7.14 | in | 24 V after S-VAC + lid switch | 6 | `spin/0/state` | SF-04/SF-09 (feeds the EN opto) |
| 36 | `wet_pwm` | WET-BNC | DOOC | M.DOOC.04 | M-J8.3,M-J8.4 | out | driver 5 V side | 5 | `spin/1/rpm_set` |  |
| 37 | `wet_en` | WET-BNC | DOOC | M.DOOC.05 | M-J8.5,M-J8.6 | out | driver EN to COM | 5 | `spin/1/state` | SF-04/SF-09 + solvent overspeed trip (EN opto LED in series with the trip switch) |
| 38 | `wet_brk` | WET-BNC | DOOC | M.DOOC.06 | M-J8.7,M-J8.8 | out | driver BRK to COM | 5 | `spin/1/state` |  |
| 39 | `wet_tach` | WET-BNC | TACH | M.TACH.03 | M-J8.9,M-J8.10 | in | EE-SX1041 OC, 5 V pull-up | 10 | `spin/1/rpm` | SF-04 zero-speed A; solvent overspeed comparator (120 rpm) |
| 40 | `wet_fg` | WET-BNC | TACH | M.TACH.04 | M-J8.11,M-J8.12 | in | BLD-305S speed pulse OC | 2 | `spin/1/rpm` | SF-04 zero-speed B |
| 41 | `wet_lock_V26` | WET-BNC | DOLS | M.DOLS.02 | M-J8.13 | out | 24 V pilot coil | 60 | `spin/1/lid` | SF-04 zero-speed AND |
| 42 | `wet_chain` | WET-BNC | DI24 | M.DI24.27 | M-J8.14 | in | 24 V after vac + lid + WET PERMIT | 6 | `spin/1/state` | SF-04/SF-09 |
| 43 | `heater0_rtd` | spare | RTD | M.RTD.01 | M-J9.2,M-J9.3,M-J9.4 | in | PT100 3-wire | 1 | `heater/0/temp_c` |  |
| 44 | `heater0_ot` | spare | OTC | M.OTC.01 | M-J9.5,M-J9.6 | in | PT100 2-wire 1 mA | 1 | `heater/0/state` | SF-08 |
| 45 | `heater0_ssr` | spare | DOSIG | M.DOSIG.02 | M-J9.7 | out | 24 V SSR input | 15 | `heater/0/setpoint_c` | SF-08 (series switch from the comparator latch) |
| 46 | `heater1_rtd` | CUR-HOT | RTD | M.RTD.02 | M-J10.2,M-J10.3,M-J10.4 | in | PT100 3-wire class A | 1 | `heater/1/temp_c` |  |
| 47 | `heater1_ot` | CUR-HOT | OTC | M.OTC.02 | M-J10.5,M-J10.6 | in | PT100 2-wire 1 mA, independent | 1 | `heater/1/state (E_OVERTEMP_HW)` | SF-08 210 C latched |
| 48 | `heater1_ssr` | CUR-HOT | DOSIG | M.DOSIG.03 | M-J10.7 | out | 24 V SSR input, 1 Hz PWM | 15 | `heater/1/setpoint_c` | SF-08 |
| 49 | `heater2_rtd` | spare | RTD | M.RTD.03 | M-J11.2,M-J11.3,M-J11.4 | in | PT100 3-wire | 1 | `heater/2/temp_c` |  |
| 50 | `heater2_ot` | spare | OTC | M.OTC.03 | M-J11.5,M-J11.6 | in | PT100 | 1 | `heater/2/state` | SF-08 |
| 51 | `heater2_ssr` | spare | DOSIG | M.DOSIG.04 | M-J11.7 | out | 24 V SSR input | 15 | `heater/2/setpoint_c` | SF-08 |
| 52 | `V1_prs_chuck` | PRS-CHK | DOLS | M.DOLS.03 | M-J5.3 | out | 24 V 3/2 exhausting | 60 | `valve/1` |  |
| 53 | `V2_dispense` | PRS-T3D | DOLS | M.DOLS.04 | M-J5.4 | out | 24 V | 60 | `valve/2` |  |
| 54 | `V3_suckback` | PRS-T3D | DOLS | M.DOLS.05 | M-J5.5 | out | 24 V | 60 | `valve/3` |  |
| 55 | `V4_nozzle_vac` | PRS-T4N | DOLS | M.DOLS.06 | M-J5.6 | out | 24 V | 60 | `valve/4` |  |
| 56 | `V5_nozzle_blow` | PRS-T4N | DOLS | M.DOLS.07 | M-J5.7 | out | 24 V | 60 | `valve/5` |  |
| 57 | `V6_paddle_vac` | ARM-WEE | DOLS | M.DOLS.08 | M-J5.8 | out | 24 V 3/2 exhausting | 60 | `valve/6` |  |
| 58 | `V7_prealign_vac` | WIO-PAL | DOLS | M.DOLS.09 | M-J5.9 | out | 24 V 3/2 exhausting | 60 | `valve/7` |  |
| 59 | `V8_coater_chuck` | CTS-SPN | DOLS | M.DOLS.10 | M-J5.10 | out | 24 V 3/2, vacuum when de-energised | 60 | `valve/8` |  |
| 60 | `V11_wet_chuck` | WET-BNC | DOLS | M.DOLS.11 | M-J6.3 | out | 24 V 3/2, vacuum when de-energised | 60 | `valve/11` |  |
| 61 | `V19_cur_purge` | CUR-HOT | DOLS | M.DOLS.12 | M-J6.4 | out | 24 V | 60 | `heater/1/purge` |  |
| 62 | `V20_cts_lid` | CTS-SPN | DOLS | M.DOLS.13 | M-J6.5 | out | 24 V 5/2, lid down de-energised | 60 | `spin/0/lid` |  |
| 63 | `V21_cur_lid` | CUR-HOT | DOLS | M.DOLS.14 | M-J6.6 | out | 24 V 5/2, open de-energised | 60 | `heater/1/lid` |  |
| 64 | `V22_wet_shutter` | WET-EXH | DOLS | M.DOLS.15 | M-J6.7 | out | 24 V 5/2 SY3120, unswitched | 60 | `wet/shutter` |  |
| 65 | `V27_wet_lid` | WET-BNC | DOLS | M.DOLS.16 | M-J6.8 | out | 24 V 5/2, lid down de-energised | 60 | `wet/0/lid` |  |
| 66 | `V9_resist` | CTS-SPN | DOLS | X.DOLS.01 | X-J3.4 | out | WET rail via CTS lid switch | 60 | `valve/9` | WET PERMIT rail + CTS lid contact in the coil feed (external) |
| 67 | `V10_ebr` | CTS-SPN | DOLS | X.DOLS.02 | X-J3.5 | out | WET rail via CTS lid switch | 60 | `valve/10` | as V9 |
| 68 | `P_OX` | WET-BNC | DOLS | X.DOLS.03 | X-J3.6 | out | WET rail, 3/2 exhausting pot | 60 | `wet/0/dispense` | WET PERMIT rail |
| 69 | `P_IOD` | WET-BNC | DOLS | X.DOLS.04 | X-J3.7 | out | WET rail | 60 | `wet/0/dispense` | WET PERMIT rail |
| 70 | `P_AQ` | WET-BNC | DOLS | X.DOLS.05 | X-J3.8 | out | WET rail | 60 | `wet/0/rinse` | WET PERMIT rail |
| 71 | `V16_knife` | WET-BNC | DOLS | X.DOLS.06 | X-J3.9 | out | WET rail | 60 | `wet/0/dry` | WET PERMIT rail |
| 72 | `V17_drain_OX` | WET-BNC | DOLS | X.DOLS.07 | X-J3.10 | out | WET rail | 60 | `wet/0/drain OX` | drain decoder (one at a time); enable NOT SLV AND NOT level_OX |
| 73 | `V18_drain_IOD` | WET-BNC | DOLS | X.DOLS.08 | X-J3.11 | out | WET rail | 60 | `wet/0/drain IOD` | decoder; NOT SLV AND NOT level_IOD |
| 74 | `V24_drain_SOL` | WET-BNC | DOLS | X.DOLS.09 | X-J3.12 | out | WET rail | 60 | `wet/0/drain SOL` | decoder; NOT AQX AND S-BX AND NOT level_SOL |
| 75 | `V25_drain_AQ` | WET-BNC | DOLS | X.DOLS.10 | X-J3.13 | out | WET rail | 60 | `wet/0/drain AQ` | decoder; NOT level_AQ |
| 76 | `V12_disp_OX` | WET-BNC | DOLS | X.DOLS.11 | X-J4.7 | out | WET rail via WET lid (COM_WL) | 60 | `wet/0/dispense OX` | lid contact in coil feed; bowl_level_high blocks; air only from the OX drain pilot |
| 77 | `V13_disp_IOD` | WET-BNC | DOLS | X.DOLS.12 | X-J4.8 | out | COM_WL | 60 | `wet/0/dispense IOD` | as V12 |
| 78 | `V23_disp_DI` | WET-BNC | DOLS | X.DOLS.13 | X-J4.9 | out | COM_WL | 60 | `wet/0/rinse` | as V12; DI-flow timer for the SLV reset |
| 79 | `V14_disp_ACE` | WET-BNC | DOLS | X.DOLS.14 | X-J4.10 | out | WET rail via lid + S-BX (COM_WLS) | 60 | `wet/0/dispense ACE` | S-BX in feed; 4.5 s dispense limiter; bowl level |
| 80 | `V15_disp_IPA` | WET-BNC | DOLS | X.DOLS.15 | X-J4.11 | out | COM_WLS | 60 | `wet/0/dispense IPA` | as V14 |
| 81 | `P_SOL` | WET-BNC | DOLS | X.DOLS.16 | X-J4.12 | out | WET rail via S-BX (COM_WS) | 60 | `wet/0/dispense` | S-BX in feed; 4.5 s dispense limiter |
| 82 | `cur_blower_1` | CUR-HOT | DOLS | X.DOLS.17 | X-J5.3 | out | 24 V radial blower | 250 | `heater/1/fans` |  |
| 83 | `cur_blower_2` | CUR-HOT | DOLS | X.DOLS.18 | X-J5.4 | out | 24 V radial blower | 250 | `heater/1/fans` |  |
| 84 | `cell_led` | FRM-ENC | DOLS | X.DOLS.19 | X-J5.5 | out | 24 V amber strips, PWM 1 kHz | 375 | `env/light (new)` |  |
| 85 | `cts_lid_closed` | CTS-SPN | DI24 | X.DI24.01 | X-J6.3 | in | 24 V signal (coded switch aux) | 2.3 | `spin/0/lid state` |  |
| 86 | `cts_lock_bolt` | CTS-SPN | DI24 | X.DI24.02 | X-J6.4 | in | 24 V contact | 2.3 | `spin/0/lid state` |  |
| 87 | `cts_waste_level` | CTS-SPN | DI24 | X.DI24.03 | X-J6.5 | in | 24 V capacitive PNP | 2.3 | `din/cts_waste_full` |  |
| 88 | `cts_vac_ok` | CTS-SPN | DI24 | X.DI24.04 | X-J6.6 | in | 24 V contact | 2.3 | `din/cts_vac_ok` |  |
| 89 | `cur_lid_open` | CUR-HOT | DI24 | X.DI24.05 | X-J6.7 | in | 24 V reed | 2.3 | `heater/1/lid state` |  |
| 90 | `cur_lid_closed` | CUR-HOT | DI24 | X.DI24.06 | X-J6.8 | in | 24 V reed | 2.3 | `heater/1/lid state` |  |
| 91 | `wio_carrier_seated` | WIO-CAS | DI24 | X.DI24.07 | X-J6.9 | in | 24 V snap switch | 2.3 | `din/wio_carrier_seated` |  |
| 92 | `wio_bar_parked` | WIO-CAS | DI24 | X.DI24.08 | X-J6.10 | in | 24 V reed | 2.3 | `din/wio_bar_parked` |  |
| 93 | `shutter_open` | WET-EXH | DI24 | X.DI24.09 | X-J7.3 | in | 24 V reed | 2.3 | `wet/shutter state` |  |
| 94 | `shutter_closed` | WET-EXH | DI24 | X.DI24.10 | X-J7.4 | in | 24 V reed | 2.3 | `wet/shutter state` |  |
| 95 | `level_OX` | WET-EXH | DI24 | X.DI24.11 | X-J7.5 | in | 24 V float reed, <= 2 mA | 1.9 | `din/level_OX` | drain enable OX (waste full) |
| 96 | `level_IOD` | WET-EXH | DI24 | X.DI24.12 | X-J7.6 | in | 24 V float reed | 1.9 | `din/level_IOD` | drain enable IOD |
| 97 | `level_SOL` | WET-EXH | DI24 | X.DI24.13 | X-J7.7 | in | 24 V float reed | 1.9 | `din/level_SOL` | drain enable SOL |
| 98 | `level_AQ` | WET-EXH | DI24 | X.DI24.14 | X-J7.8 | in | 24 V float reed | 1.9 | `din/level_AQ` | drain enable AQ (rinse inhibit) |
| 99 | `drain_OX_open` | WET-BNC | DI24 | X.DI24.15 | X-J7.9 | in | 24 V reed | 2.3 | `wet/0/latch` | AQX set |
| 100 | `drain_IOD_open` | WET-BNC | DI24 | X.DI24.16 | X-J7.10 | in | 24 V reed | 2.3 | `wet/0/latch` | AQX set |
| 101 | `drain_SOL_open` | WET-BNC | DI24 | X.DI24.17 | X-J7.11 | in | 24 V reed | 2.3 | `wet/0/latch` | SLV set; overspeed arm |
| 102 | `drain_AQ_open` | WET-BNC | DI24 | X.DI24.18 | X-J7.12 | in | 24 V reed | 2.3 | `wet/0/latch` | AQX/SLV reset qualifier |
| 103 | `bowl_level_high` | WET-BNC | DI24 | X.DI24.19 | X-J7.13 | in | 24 V sealed sensor | 2.3 | `din/wet_bowl_high` | blocks every dispense coil |
| 104 | `wet_lock_pin` | WET-BNC | DI24 | X.DI24.20 | X-J7.14 | in | 24 V reed | 2.3 | `wet/0/lid state` |  |
| 105 | `wet_lid_closed` | WET-BNC | DI24 | X.DI24.21 | X-J7.15 | in | 24 V signal (IP67 coded switch) | 2.3 | `wet/0/lid state` |  |
| 106 | `sbx_flow` | WET-BNC | DI24 | X.DI24.22 | X-J7.16 | in | 24 V (S-BX loop return) | 2.3 | `wet/0/latch` | SOL drain enable; solvent coil feed |
| 107 | `wet_vac_ok` | WET-BNC | DI24 | X.DI24.23 | X-J7.17 | in | 24 V contact | 2.3 | `din/wet_vac_ok` |  |
| 108 | `S1_vac_supply` | FRM-BAS | AIP | M.AIP.01 | M-J12.1,M-J12.2,M-J12.3 | in | 1-5 V | 25 | `ain/1/kpa` |  |
| 109 | `S2_air_supply` | FRM-BAS | AIP | M.AIP.02 | M-J12.4,M-J12.5,M-J12.6 | in | 1-5 V (0-1 MPa) | 25 | `ain/2/kpa` |  |
| 110 | `S3_prs_chuck` | PRS-CHK | AIP | M.AIP.03 | M-J12.7,M-J12.8,M-J12.9 | in | 1-5 V | 25 | `ain/3/kpa` |  |
| 111 | `S4_nozzle` | PRS-T4N | AIP | M.AIP.04 | M-J12.10,M-J12.11,M-J12.12 | in | 1-5 V | 25 | `ain/4/kpa` |  |
| 112 | `S5_paddle` | ARM-WEE | AIP | M.AIP.05 | M-J13.1,M-J13.2,M-J13.3 | in | 1-5 V | 25 | `ain/5/kpa` |  |
| 113 | `S6_prealign` | WIO-PAL | AIP | M.AIP.06 | M-J13.4,M-J13.5,M-J13.6 | in | 1-5 V | 25 | `ain/6/kpa` |  |
| 114 | `S7_coater` | CTS-SPN | AIP | M.AIP.07 | M-J13.7,M-J13.8,M-J13.9 | in | 1-5 V | 25 | `ain/7/kpa` |  |
| 115 | `S8_wet_chuck` | WET-BNC | AIP | M.AIP.08 | M-J13.10,M-J13.11,M-J13.12 | in | 1-5 V | 25 | `ain/8/kpa` |  |
| 116 | `S9_wet_pot` | WET-BNC | AIP | X.AIP.01 | X-J12.1,X-J12.2,X-J12.3 | in | 1-5 V (0-100 kPa g) | 25 | `ain/9/kpa` |  |
| 117 | `dock_id` | PRS-DCK | AIID | X.AIID.01 | X-J9.2 | in | 0-3.3 V, 10 k pull-up | 0.33 | `dock/state` |  |
| 118 | `dock_24v` | PRS-DCK | DOHS | X.DOHS.01 | X-J9.3 | out | 24 V <= 1.0 A | 1000 | `dock/rails` |  |
| 119 | `dock_5v` | PRS-DCK | DOHS | X.DOHS.02 | X-J9.4 | out | 5 V <= 0.2 A | 200 | `dock/rails` |  |
| 120 | `atc_id` | ARM-ATC | AIID | X.AIID.02 | X-J8.3 | in | 0-3.3 V, 10 k pull-up | 0.33 | `atc/state` |  |
| 121 | `atc_locked` | ARM-ATC | DIOD | X.DIOD.01 | X-J8.4 | in | open-drain Hall | 1 | `atc/state` |  |
| 122 | `atc_open` | ARM-ATC | DIOD | X.DIOD.02 | X-J8.5 | in | open-drain Hall | 1 | `atc/state` |  |
| 123 | `atc_in1` | ARM-ATC | DOLOG | X.DOLOG.01 | X-J8.6 | out | 5 V logic to DRV8837 | 1 | `atc/run` |  |
| 124 | `atc_in2` | ARM-ATC | DOLOG | X.DOLOG.02 | X-J8.7 | out | 5 V logic | 1 | `atc/run` |  |
| 125 | `atc_tool_24v` | ARM-ATC | DOHS | X.DOHS.03 | X-J8.8 | out | 24 V <= 1.0 A | 1000 | `atc/rails` |  |
| 126 | `atc_tool_5v` | ARM-ATC | DOHS | X.DOHS.04 | X-J8.9 | out | 5 V <= 0.2 A | 200 | `atc/rails` |  |
| 127 | `rck_present_1` | ARM-RCK | DIOD | X.DIOD.03 | X-J10.1,X-J10.2,X-J10.3 | in | open-drain LMV331 | 1 | `din/rck_present_1` |  |
| 128 | `rck_present_2` | ARM-RCK | DIOD | X.DIOD.04 | X-J10.4,X-J10.5,X-J10.6 | in | open-drain | 1 | `din/rck_present_2` |  |
| 129 | `rck_present_3` | ARM-RCK | DIOD | X.DIOD.05 | X-J10.7,X-J10.8,X-J10.9 | in | open-drain | 1 | `din/rck_present_3` |  |
| 130 | `rck_present_4` | ARM-RCK | DIOD | X.DIOD.06 | X-J10.10,X-J10.11,X-J10.12 | in | open-drain | 1 | `din/rck_present_4` |  |
| 131 | `rck_present_5` | ARM-RCK | DIOD | X.DIOD.07 | X-J10.13,X-J10.14,X-J10.15 | in | open-drain | 1 | `din/rck_present_5` |  |
| 132 | `ffu_pwm_1` | FRM-ENC | DOOC | M.DOOC.07 | M-J16.2,M-J16.3 | out | San Ace PWM input, 25 kHz | 5 | `ffu/speed` |  |
| 133 | `ffu_pwm_2` | FRM-ENC | DOOC | M.DOOC.08 | M-J16.4,M-J16.5 | out | PWM | 5 | `ffu/speed` |  |
| 134 | `ffu_tach_1` | FRM-ENC | TACH | M.TACH.05 | M-J16.6,M-J16.7 | in | OC tach | 2 | `ffu/speed` |  |
| 135 | `ffu_tach_2` | FRM-ENC | TACH | M.TACH.06 | M-J16.8,M-J16.9 | in | OC tach | 2 | `ffu/speed` |  |
| 136 | `fan_run` | WET-EXH | DOSIG | M.DOSIG.05 | M-J16.10 | out | 24 V trigger to the outlet relay | 15 | `wet/fan_run` |  |
| 137 | `i2c_wet_dp` | WET-EXH | I2C | X.I2C.01 | X-J11.1,X-J11.2,X-J11.3,X-J11.4 | io | 3.3 V | 5 | `ain/wet_dp/pa` |  |
| 138 | `i2c_cell_dp` | FRM-ENC | I2C | X.I2C.02 | X-J11.5,X-J11.6,X-J11.7,X-J11.8 | io | 3.3 V | 5 | `ain/cell_dp/pa` |  |
| 139 | `i2c_env_prs` | FRM-ENC | I2C | X.I2C.03 | X-J11.9,X-J11.10,X-J11.11,X-J11.12 | io | 3.3 V | 2 | `env/T1,T2/temp_c` |  |
| 140 | `i2c_env_roof` | FRM-ENC | I2C | X.I2C.04 | X-J11.13,X-J11.14,X-J11.15,X-J11.16 | io | 3.3 V | 2 | `env/T3, env/rh_pct` |  |
| 141 | `i2c_wet_ec` | WET-BNC | I2C | X.I2C.05 | X-J11.17,X-J11.18,X-J11.19,X-J11.20 | io | 3.3 V | 50 | `wet/0/latch (conductivity)` | AQX reset qualifier (firmware half) |
| 142 | `i2c_dock_hall` | PRS-DCK | I2C | X.I2C.06 | X-J9.5,X-J9.6,X-J9.7,X-J9.8 | io | 3.3 V | 3 | `dock/state` |  |
| 143 | `wet_pt1000` | WET-BNC | RTD | X.RTD.01 | X-J13.1,X-J13.2,X-J13.3 | in | PT1000 3-wire | 0.3 | `wet/0/latch (temp comp)` |  |
| 144 | `led_scope_dim` | PRS-OPT | AO | M.AO.01 | M-J15.3,M-J15.4 | out | 0-6 V DC (0-10 V capable), ref LDD -Vin | 1 | `led/scope/current_a` |  |
| 145 | `rs485_feeders` | FDR-TAP | RS485 | M.RS485.01 | M-J14.1,M-J14.2,M-J14.3,M-J14.4 | io | RS-485 | 60 | `feeder/{addr}; ICD-06 6.6` |  |
| 146 | `usb_host` | SW-ORC | USB | M.USB.01 | M-J17 | io | USB FS | 0 | `ICD-06 6.1 role iob` |  |
| 147 | `arm_park_seated` | ARM-INT | DI24 | X.DI24.24 | X-J6.11 | in | 24 V PNP diffuse optical sensor (supply from X-J6 +24V_CONTACT, <= 25 mA) | 2.3 | `din/arm_park_seated` |  |

