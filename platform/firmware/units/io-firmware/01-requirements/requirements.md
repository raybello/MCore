# FW-IO · Station I/O firmware — Requirements

Plane: [MCORE-53](https://plane.raybello.com/voltpak/browse/MCORE-53/) (FW-IO). Gate M3. Seeded from plan.md 7.3.2;
this file is now the controlled copy for this unit. Rows R01–R05 are the plan.md targets, word for word. Rows R06–R22
are derived requirements added on 2026-12-15 so that the merged ELC-IOB design (PR #70), ICD-06 §6.3, ICD-07 §7.5,
ICD-09 and the station designs that run on this firmware are testable. Nothing in plan.md is weakened.

Target hardware: **ELC-IOB Rev A** = main board IOB-M (RP2350B, 48 GPIO) + expansion IOB-X (no MCU, on SPI/I²C),
with the hardware safety blocks HB1–HB8 (ELC-IOB design §5,
[MCORE-50](https://plane.raybello.com/voltpak/browse/MCORE-50/) (ELC-IOB)). The I/O list is the ELC-IOB census
`platform/electronics/units/station-io-board/02-design/calcs/io_census.yaml` (146 signals on 194 built channels).

**Rule for every safety-related row:** the hardware is the barrier and the firmware is never the only one. The
firmware commands, reads back, reports a mismatch as a fault and never tries to defeat a hardware block.

## Requirements

| ID | Requirement | Target | Ver. |
|---|---|---|---|
| FW-IO-R01 | Protocol | JSON-lines over USB-CDC: get/set/run/stream/fault, schema in ICD-06 | T |
| FW-IO-R02 | Heaters | PID with auto-tune, profile runner, software limit below the hardware cutoff | T |
| FW-IO-R03 | Spin | closed-loop rpm with ramp tables; refuses to spin without vacuum | T |
| FW-IO-R04 | Watchdog | heater and valve outputs off if host silent > 2 s | T |
| FW-IO-R05 | Feeders | RS-485 master, advance/peel/status | T |
| FW-IO-R06 | Channel table from the census | the firmware drives exactly the ELC-IOB census signals (146 today) and no others; the channel table (`channels_gen.h`, `channels.md`, `channels.json`) is **generated** from `io_census.yaml` + `io_census.csv` by a script, and CI fails when it is stale or when the census and its CSV disagree; a renamed census signal breaks the firmware build | T, I |
| FW-IO-R07 | Power-up and reset state | every output de-energised (DOLS, DOSIG, DOHS, RLY, DOLOG, DOOC enables, PWM 0, AO 0 V) from reset until the host commands it; no output is restored from flash after a reset; `hello` answered ≤ 1.0 s after USB enumeration | T |
| FW-IO-R08 | Hardware safety blocks (HB1–HB8, SF-04/07/08/09/10) | for every block the firmware (a) refuses a request the block would block, before commanding it, (b) reads the block's state back every control tick (1 ms), (c) reports a commanded-vs-read mismatch as an `evt: fault` with a defined code within ≤ 50 ms of its debounce, and (d) never drives a block input to bypass or reset it except where the block's design gives the firmware that role (HB3 reset below the trip, HB5 EC-OK); map in design.md §5 | T, I |
| FW-IO-R09 | Refusals | every refused request answers `ok: false` with a code from ICD-06 §6.3 (`E_INTERLOCK`, `E_NOVAC`, `E_NOTCLEAN`, `E_NODRAIN`, `E_LID`, `E_SAFETY`, `E_WATCHDOG`, `E_OVERTEMP_*`, …) and a reason text; no request is dropped or answered twice | T |
| FW-IO-R10 | Spin stations | `spin/0` CTS-SPN 300–6000 rpm ±1 % (CTS-SPN-R01), `spin/1` WET-BNC 0–3000 rpm (WET-BNC-R03); ramps ≤ 3000 rpm/s; start refused without chuck vacuum (`E_NOVAC`) and without lid closed + locked or with an open drive chain (`E_INTERLOCK`); controlled stop; index stop within ±15° of the load angle (CTS-SPN-R08); lid unlock only requested at zero speed (HB2 decides) | T |
| FW-IO-R11 | WET chemistry limits (WET-BNC R07, R13, R14, R20) | solvent rpm capped at **100 rpm** whenever solvent may be present (hardware trip 117–123 rpm, HB6); solvent dispense pulses ≤ **3.5 s** (hardware limiter 3.6–4.4 s, HB7); drain and dispense requests checked against a firmware model of HB4/HB5 (`E_NOTCLEAN`, `E_NODRAIN`); EC-OK to HB5 only when the temperature-compensated resistivity ≥ 1.2 MΩ·cm for 5 s with the AQ drain open; DI inlet check < 5 MΩ·cm refuses wet steps (`E_DI_QUALITY`); after an airflow loss no spin or dispense for 30 s (WET-BNC-R07) | T |
| FW-IO-R12 | Heater limits (CUR-HOT R01, R02, R04, R05; SF-08) | setpoint ≤ **200 °C** (`E_RANGE` above); software trip at **205 °C** (latched `E_OVERTEMP_SW`, below the HB3 hardware trip 208.1–211.0 °C); SSR time-proportioning at 1 Hz; heater duty forced to 0 while the CUR blowers run; ±2 °C tracking on a 10 °C/min ramp and ±0.5 °C at soak on the CUR-HOT plant model | T, A |
| FW-IO-R13 | Lids and shutter | `run open/close` on the CTS, CUR and WET lids and the WET shutter confirms the sensed end position within its timeout or reports `E_LID`; the WET shutter closes itself after **20 s** open (WET-EXH-R16); no dispense with the shutter open and no shutter open during a dispense (`E_INTERLOCK`) | T |
| FW-IO-R14 | FFU loop (FRM-ENC R03, R16, R18) | PI on `ain/cell_dp/pa` to **+3.5 Pa**; `high` mode for a WET hand-off returns to the loop by itself after ≤ 20 s; alarm when the loop saturates for 10 s or a fan tach is lost | T |
| FW-IO-R15 | PRS-OPT LED | `led/scope/current_a` 0–1.0 A on the DC analog output (12 bit, no PWM, DR-11), held through a host watchdog trip (PRS-OPT-R13) | T |
| FW-IO-R16 | Tools and presence | dock rails on only on SEATED (`E_NOTSEATED`); ARM-ATC OPEN only with the host permit and SEATED or rack PRESENT (`E_NOTPRESENT`, ARM-ATC R16); named presence inputs for WIO-CAS and ARM-RCK (`din/*`) | T |
| FW-IO-R17 | Safety status | `safety/state` and `safety/inputs` per ICD-09 §9.4–9.6, published as `evt: safety` on every change; an `arm_stop` change reaches the host ≤ **20 ms** after its 1 ms filter (ELC-IOB-R08); `fault_arm` reported `not_wired` while it is strapped (ELC-IOB §5) | T |
| FW-IO-R18 | Simulator | a host-side IOB simulator built from the same firmware core, speaking the same JSON-lines protocol, with plant models (heater, spindles, vacuum, lids, latches, Δp) and fault injection, runnable by SW-ORC on a PC without hardware (SW-ORC-R01) | T |
| FW-IO-R19 | Tests in CI | host unit tests for the protocol, the PID and auto-tune, the ramp tables, the latch and interlock logic, the watchdog and the Modbus framing, plus simulator tests, run in CI on every PR | T |
| FW-IO-R20 | Toolchain | the RP2350 SDK as FW-MOT uses it: PlatformIO + arduino-pico (`maxgerhardt/platform-raspberrypi`, pinned), RP2350B target; the portable core builds unchanged for target and host | I, T |
| FW-IO-R21 | Timing | control tick 1 kHz; spin speed loop 1 kHz, heater loop 10 Hz, FFU loop 10 Hz; request lines ≤ 1024 bytes (`E_BADREQ` above); get/set answered ≤ 10 ms; up to 16 streams at ≤ 100 Hz each | T |
| FW-IO-R22 | Identity | `hello` returns firmware version, build id, schema major 1, device `iob` and the board serial (ICD-06 §6.1 identity by serial) | T |

## Dependencies

| Depends on | What this unit needs from it | Interface |
|---|---|---|
| ELC-IOB ([MCORE-50](https://plane.raybello.com/voltpak/browse/MCORE-50/)) | the census, the channel circuits, HB1–HB8, the RP2350B pin budget; the GPIO map and the logic-side read-back bits at schematic capture (04-build) | `io_census.yaml`, design §3–§5 |
| ELC-PWR ([MCORE-48](https://plane.raybello.com/voltpak/browse/MCORE-48/)) | relay status contacts, ARM STOP, ARM OFF request, guard-unlock supply | ICD-09 §9.4–9.6 |
| CTS-SPN ([MCORE-38](https://plane.raybello.com/voltpak/browse/MCORE-38/)), WET-BNC ([MCORE-40](https://plane.raybello.com/voltpak/browse/MCORE-40/)) | spin ranges, ramps, index, tach 35 slots/rev, lid sequence, WET latches and limits, recipes | ICD-06 `spin/*`, `wet/*` |
| CUR-HOT ([MCORE-42](https://plane.raybello.com/voltpak/browse/MCORE-42/)) | thermal plant numbers, profiles, lid, fans, purge, SF-08 | ICD-06 `heater/1/*` |
| WET-EXH ([MCORE-41](https://plane.raybello.com/voltpak/browse/MCORE-41/)), FRM-ENC ([MCORE-47](https://plane.raybello.com/voltpak/browse/MCORE-47/)) | shutter sequence, fan relay, SDP810 Δp, FFU loop | ICD-06 `wet/shutter`, `ffu/speed`, `ain/*_dp` |
| PRS-OPT ([MCORE-26](https://plane.raybello.com/voltpak/browse/MCORE-26/)) | LDD-1000HS DIM range (UNVERIFIED) | ICD-06 `led/scope/current_a` |
| PRS-DCK ([MCORE-27](https://plane.raybello.com/voltpak/browse/MCORE-27/)), ARM-ATC ([MCORE-33](https://plane.raybello.com/voltpak/browse/MCORE-33/)), ARM-RCK ([MCORE-35](https://plane.raybello.com/voltpak/browse/MCORE-35/)), WIO-CAS ([MCORE-36](https://plane.raybello.com/voltpak/browse/MCORE-36/)) | dock SEATED states, ATC open/close rule R16, rack and carrier presence | ICD-02 §2.7, ICD-06 |
| FDR-TAP ([MCORE-43](https://plane.raybello.com/voltpak/browse/MCORE-43/)) | the feeder register map (ICD-06 open item 06-3) | ICD-06 §6.6 |
| SW-ORC ([MCORE-54](https://plane.raybello.com/voltpak/browse/MCORE-54/)) | the host driver; uses the simulator (R18) | ICD-06 §6.3 |
| PGM-REQ ([MCORE-61](https://plane.raybello.com/voltpak/browse/MCORE-61/)) | ICD-06 rows added by this unit (fault codes, `sim` op, `fault` op), separate PR | ICD-06 |
| FW-MOT ([MCORE-52](https://plane.raybello.com/voltpak/browse/MCORE-52/)) | the pinned PlatformIO platform and CI pattern | `firmware-ci.yml` |

## Interfaces (ICD references)

* **ICD-06 §6.3** — JSON-lines framing, resource tree, error codes, watchdog (R01, R04, R09–R17, R22). FW-IO owns the IOB rows.
* **ICD-06 §6.6** — feeders on RS-485 (R05).
* **ICD-07 §7.5** — valve and sensor numbers (R06).
* **ICD-09 §9.4–9.9** — safety status inputs, ARM STOP, ARM OFF request, guard unlock (R08, R17).

## Open questions

Raised in the PR and on Plane ([MCORE-53](https://plane.raybello.com/voltpak/browse/MCORE-53/)); the design-stage
questions are in design.md §13.

| # | Question | Recommendation | Blocks |
|---|---|---|---|
| RQ1 | R04 says "heater and valve outputs off". What does the firmware do with the other outputs when the host is silent? | heaters, valves, locks requests, tool rails and the changer off; spindles to a controlled stop; **keep** the extraction fan relay, the FFU loop, the LED current and the ARM OFF request as they are (turning those off on a host fault creates a hazard or an arm stop the safety chain already owns) | R04, R08 |
| RQ2 | R11/R12 software limits: how far below the hardware? | solvent cap 100 rpm vs trip 117 rpm min; dispense pulse 3.5 s vs limiter 3.6 s min; heater 200 °C setpoint, 205 °C software trip vs 208.1 °C hardware min | R11, R12 |
