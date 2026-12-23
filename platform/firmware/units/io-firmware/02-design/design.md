# FW-IO · Station I/O firmware — Design

Plane: [MCORE-53](https://plane.raybello.com/voltpak/browse/MCORE-53/) (FW-IO). Gate M3. Requirements:
`../01-requirements/requirements.md` (R01–R05 plan.md 7.3.2, R06–R22 derived). Interfaces: ICD-06 §6.3, §6.6,
ICD-07 §7.5, ICD-09 §9.4–9.9 (all DRAFT). Pattern: FW-MOT ([MCORE-52](https://plane.raybello.com/voltpak/browse/MCORE-52/), PR #14).
Hardware: the merged ELC-IOB design ([MCORE-50](https://plane.raybello.com/voltpak/browse/MCORE-50/), PR #70).

| What | File |
|---|---|
| Portable firmware core (C++17, no heap) | `fw/lib/iobcore/` — `device.*` (control), `protocol.cpp` (ICD-06), `interlock.*` (interlocks, HB4/HB5 model, EC rule), `pid.*`, `profile.*`, `ramp.*`, `modbus.*`, `json.*`, `hal.h`, `errors.h` |
| Channel table, **generated from the census** | `fw/lib/iobcore/channels_gen.h`, `channels.md`, `sim/mcore_iob_sim/channels.json` ← `sim/mcore_iob_sim/gen_channels.py` |
| RP2350B target (skeleton, builds) | `fw/platformio.ini`, `fw/src/main.cpp`, `fw/src/hal_rp2350.*`, `fw/src/board_map.h` (PROVISIONAL, Q1) |
| Host simulator (same core + plant + HB model) | `fw/host/sim_hal.*`, `fw/host/sim_main.cpp` → `build/iob_sim`; Python client `sim/mcore_iob_sim/client.py` |
| Tests | C++ `fw/test/` (46 tests, 332 checks) → `build/iob_tests`; Python `sim/tests/` (46 tests, runs the C++ suite too) |
| Calculations A–K | `calcs/fw_io_calcs.py` → `calcs/fw_io_calcs.out.md` (0 failed checks); `calcs/target_build_check.md` |
| CI | host tests: repo `code-units` workflow (now); target build: `ci/fw-io-ci.yml` draft (build stage, Q6) |

No bom.csv and no Carvera-milled parts: a code unit makes and buys nothing (gate_check requires bom.csv only for
hardware and electronics units; allocation $0 in `00-program/bom/cost-allocations.md`). AGENTS.md 6a is exempt
(software); the state machines are drawn in §6 and the protocol table is §3.

## 1. Concept and alternatives

| Option | For | Against | Result |
|---|---|---|---|
| A. arduino-pico super-loop, portable core behind a small HAL, 1 kHz tick | FW-MOT toolchain (R20); no RTOS to qualify; the core compiles unchanged for the PC, so the simulator **is** the firmware | one core does all; blocking I/O must be avoided by design (I²C, RS-485 as state machines) | **chosen** |
| B. FreeRTOS tasks per station | natural concurrency | timing harder to reason about and to test on the host; nothing here needs it (tick ~ 93 µs of 1 ms, calc I) | rejected |
| C. Bare Pico SDK (CMake) | full control | diverges from FW-MOT's PlatformIO tool chain and CI | rejected |
| Simulator: separate Python model of the IOB | SW-ORC-friendly | two implementations of every interlock drift apart | rejected: the C++ core is built for the host and a Python client wraps it |

## 2. Architecture

```
 USB-CDC lines ──► feed_line() ─► JSON parse ─► dispatch(op) ─► do_get / do_set / do_run ─► (refuse with a code)
                                                        │                                  └─ deferred replies
 1 kHz tick():  read_all (chains, tach, RTD, I²C) → host_watchdog → safety_monitor (inputs + HB read-backs)
                → spin ×2 → actuators ×4 (lids, shutter) → wet (latch model, EC rule, drain, dispense)
                → heaters ×3 (10 Hz PI, 1 Hz SSR) → FFU (10 Hz PI) → feeders (Modbus) → ATC
                → timed pulses → write_all → fault sweep → streams → kick HB8
 Hal (hal.h):   Rp2350Hal (target) | SimHal (host: plant + HB1–HB8 emulated independently)
```

* **Module boundaries.** `interlock.*` holds every refusal rule as a pure function of the inputs and the read-backs
  (tested without the device). `device.cpp` owns the state machines and the safety monitor; `protocol.cpp` the
  ICD-06 resource tree; `hal.h` is the only board contact. Channels are named by the census (`Ch::cts_vac_ok`), so a
  census rename breaks the build (R06).
* **No heap, no RTOS.** Fixed pools (JSON 96 nodes, 24 faults, 16 streams, 8 feeder requests). RAM 25.6 kB of 512 kB
  (calc K).
* **Core 1** is unused and reserved (e.g. PIO tach service in 04-build).
* **Deferred replies.** Lids, shutter, index, changer and feeder requests answer when the action completes (or
  fails), still exactly once per `id` (R09).

## 3. Protocol (R01, R09, R17, R21, R22)

Framing per ICD-06 §6.3: one JSON object per line, ≤ 1024 bytes, integer `id`, one reply per `id`.

| Op | Path | Meaning | Reply |
|---|---|---|---|
| `hello` | – | identity | `{fw, schema: 1, device: "iob", serial, build}` (R22) |
| `ping` | – | heartbeat (any request also feeds the watchdog) | `"pong"` |
| `get` | any readable path | read | value |
| `set` | settable path, `value` | command | the new value read back |
| `run` | runnable path, `args` | start an action | at once, or **deferred** until it finishes |
| `stream` | readable path, `rate_hz` 0.1–100 | periodic `evt: stream`; ≤ 16 streams, ≤ 400 lines/s in total (calc H) | the granted rate |
| `stop` | streamed path | stop a stream | `true` |
| `fault` | `list` \| `clear` | active and latched faults; `clear` forgets those whose cause is gone, resets HB3/HB6 latches when safe, ends a watchdog trip | the list |
| `sim` | `advance`, `input`, `release`, `param`, `state` | **simulator only** (unknown op on the target); never feeds the watchdog | – |

**Resource tree (ICD-06 §6.3 plus the rows this unit proposes, Q3):**

| Path | Ops | Firmware rule | Req |
|---|---|---|---|
| `heater/{0..2}/setpoint_c` | get/set | 0 = off; 30–200 °C; spare channels 0, 2 refuse (`E_RANGE`); refused with `E_SAFETY` (HEAT off), `E_OVERTEMP_*` latched, `E_SENSOR` | R02, R12 |
| `heater/{n}/temp_c`, `state` | get/stream | state: off/hold/profile/autotune, duty, `ot_hw`, `ot_sw` | R02 |
| `heater/{n}/profile` | run `{steps: [[°C, ramp s, soak s], …]}` | ≤ 16 steps, each ≤ 200 °C | R02 |
| `heater/{n}/autotune` | run `{setpoint_c, hyst_c, cycles}` / get | relay test, Tyreus–Luyben PI, keeps the 3 K integral band | R02 |
| `heater/1/lid` | run open/close, get | V21 (de-energised = OPEN), 2 reeds, `E_LID` after 3 s | R13 |
| `heater/1/fans`, `heater/1/purge` | set | blowers (heater duty forced 0 while on), V19 | R12 |
| `spin/{0,1}/rpm_set`, `ramp_rpm_s` | get/set | 0 = controlled stop; CTS 300–6000, WET 0–3000 rpm, ≤ 3000 rpm/s; start refused `E_NOVAC`, `E_INTERLOCK`, `E_SAFETY`, `E_OVERSPEED_HW`; WET capped at 100 rpm with solvent | R03, R10, R11 |
| `spin/{n}/rpm`, `state` | get/stream | rpm, cmd, EN, vac, `zero_hw` (HB2) | R03 |
| `spin/{n}/recipe` | set `[[rpm, ramp, hold, "V9"\|"V10"\|null, pulse_ms], …]`, run | ≤ 16 steps; dispense only with WET PERMIT and the lid closed | R10 |
| `spin/0/index` | run (deferred) | creep 60 rpm, brake on the index slot | R10 |
| `spin/0/lid`, `wet/0/lid` (= `spin/1/lid`) | run open/close (deferred), get | unlock request only at firmware zero AND HB2 ZERO; bolt confirm 1 s, lid 3 s, else `E_LID` | R10, R13 |
| `wet/0/{rpm, rpm_set, ramp_rpm_s, state, recipe}` | alias of `spin/1/…` | WET-BNC R22 | R10 |
| `wet/0/drain` | set `none\|OX\|IOD\|SOL\|AQ`, get | HB4 model + read-back; `E_NOTCLEAN` (AQX/SLV), `E_NODRAIN` (waste full, S-BX) | R11 |
| `wet/0/dispense` | run `{line: OX\|IOD\|ACE\|IPA\|DI, ms}` | its drain open; lid, shutter, bowl level, WET PERMIT, S-BX; solvent ≤ 3500 ms; `E_DI_QUALITY` until a DI check passes | R11, R13 |
| `wet/0/rinse` | run `{ms}` | DI to the AQ drain (resets SLV, and AQX with EC-OK) | R11 |
| `wet/0/dry` | run `{ms}` | knife V16 | R11 |
| `wet/0/di_check` | run | during a rinse to AQ: ≥ 5 MΩ·cm or `E_DI_QUALITY` | R11 |
| `wet/0/latch` | get | `aqx`, `slv` (model OR hardware), `aqx_hw`, `slv_hw` (`"unavailable"` without the read-back bits), `di_timer_s`, `ec_mohm_cm`, `ec_ok` | R11 |
| `hw/readback` | get/stream | every HB read-back bit, or `"unavailable"` until ELC-IOB fits them (Q2) | R08 |
| `wet/shutter` | run open/close (deferred), get | refused during a dispense; closes itself after 20 s | R13 |
| `wet/fan_run` | set/get | kept on through a host watchdog trip | R04 |
| `ffu/speed` | set `{on, setpoint_pa, high}`, get | PI to +3.5 Pa; `high` returns after 20 s; alarms on saturation (10 s) and tach loss (2 s) | R14 |
| `ain/{1..9}/kpa`, `ain/wet_dp/pa`, `ain/cell_dp/pa` | get/stream | S1–S9, SDP810 | R06 |
| `valve/{1..11}/on`, `valve/{n}/pulse_ms` | get/set/run | only V1–V11 directly; V8/V11 (energise = release) refused while spinning; V9/V10 need WET PERMIT + CTS lid; every other coil only through its station resource (`E_PATH`) | R06 |
| `din/{census name}` (or the census `din/…` alias) | get/stream | every DI24/DIOD input by name | R06, R16 |
| `safety/state`, `safety/inputs` | get/stream, `evt: safety` on change | `fault_arm` = `"not_wired"` | R17 |
| `safety/arm_off_request` | set (`true` = drop the request) | power-up = dropped (fail safe) | R07, R17 |
| `safety/guard_unlock` | run `{side: L\|R, s ≤ 30}` | refused while `arm_power` (K5 NC contacts are the barrier) | SF-11 |
| `dock/state`, `dock/rails` | get / set | rails on only on SEATED (`E_NOTSEATED`) | R16 |
| `atc/state`, `atc/run` | get / run `{action, permit, slot}` (deferred) | OPEN needs permit and SEATED (slot 0) or rack PRESENT (`E_NOTPRESENT`); end Hall in 2 s | R16 |
| `feeder/{1..6}/advance`, `peel`, `status`, `count` | run/set/get (deferred) | Modbus RTU, 20 ms timeout, 2 retries, `E_FEEDER` | R05 |
| `led/scope/current_a` | get/set | 0–1.0 A → 0–6 V DIM (UNVERIFIED), kept through a watchdog trip | R15 |
| `env/{T1,T2,T3}/temp_c`, `env/rh_pct`, `env/light` | get / set | FRM-ENC sensors, cell LED | R06 |

**Error codes:** ICD-06 common (`E_BADREQ`, `E_PATH`, `E_RANGE`, `E_INTERLOCK`, `E_BUSY`, `E_OVERTEMP_HW`,
`E_OVERTEMP_SW`, `E_NOVAC`, `E_WATCHDOG`, `E_SAFETY`, `E_LID`), WET-BNC (`E_NOTCLEAN`, `E_NODRAIN`, `E_DI_QUALITY`)
and **new here** (Q3): `E_HWMISMATCH`, `E_OVERSPEED_HW`, `E_SENSOR`, `E_NOTSEATED`, `E_NOTPRESENT`, `E_FEEDER`,
`E_STALL`. Events: `evt: fault {path, code, msg, t_ms}` when a fault appears (again), `evt: safety`, `evt: stream`.

## 4. Channel table from the census (R06)

`gen_channels.py` reads `io_census.yaml` (signals, `hw_blocks`) and `io_census.csv` (board resource and pins that
`iob_census.py` assigned), checks they agree (same live signals, order, type, board) and writes the C++ table, the
markdown table (`channels.md`) and JSON for SW-ORC. **147 live signals** (the 141 channels + the 6 spare-heater
channels the census lists), each with its type, board, 0-based index within (board, type), HB blocks, ICD path and
connector pins. CI (`code-units`) runs `gen_channels --check`: a hand edit or a census change without regeneration
fails (`tests/test_channels.py`). `fw/src/board_map.h` maps (board, type, index) to the 74HC165/595 chain bits and
GPIO; that map is **provisional** until ELC-IOB fixes it at schematic capture (Q1).

## 5. Hardware safety blocks and safety functions: what the firmware does

The firmware never is the only barrier. For each block: it **refuses** before commanding, **reads back** every
1 ms tick, **reports** a disagreement, and **never defeats** it (it does not toggle inputs to reset latches, except
where the block gives it that role).

| Block / SF | Hardware barrier (ELC-IOB §5, SAF-HAZ) | Firmware command | Firmware read-back | Mismatch / fault reported | Never |
|---|---|---|---|---|---|
| HB1 drive enable ×2 (SF-04, SF-09) | EN opto fed only through vacuum switch → lid closed+locked (→ WET PERMIT) → overspeed-OK → MCU FET | `cts_en` / `wet_en` only after `check_spin_start` | `*_chain` input, `drive_en_*` status bit | chain opens while running → `E_INTERLOCK` (latched), stop; EN commanded but driver not enabled 50 ms → `E_HWMISMATCH`; no tach 2 s → `E_STALL` | restart by itself when the chain closes again |
| HB2 lid-lock zero-speed AND ×2 (SF-04) | lock coil needs FET A (tach quiet 0.5 s ∧ FG quiet 0.5 s ∧ EN off ≥ 0.5 s) AND FET B (MCU) | `cts_lock` / `wet_lock_V26` only at firmware zero AND `zero_*` | `cts_lock_bolt`, `wet_lock_pin`, `zero_*` bits | bolt not released in 1 s → `E_LID`; motor FG turns while the spindle tach is zero 1 s → `E_HWMISMATCH` (belt) | request the unlock while it measures speed |
| HB3 SF-08 comparator ×3 (latched, 208.1–211 °C) | own PT100 → window comparator → latch → series FET in the SSR drive; bimetals | SSR PWM; setpoint ≤ 200 °C; software trip 205 °C (`E_OVERTEMP_SW`) | `heaterN_ot` (OTC latch) | latch set → heater off, `E_OVERTEMP_HW` (latched) | reset the latch above 195 °C; resume heating after a reset without a new host command |
| HB4 drain decoder (WET-BNC R13, SF-07) | 74HC139 one-of-four + enables (OX/IOD ¬SLV ∧ ¬full; SOL ¬AQX ∧ S-BX ∧ ¬full; AQ ¬full) | one drain at a time, after `check_drain` (`E_NOTCLEAN`, `E_NODRAIN`) | the 4 drain reeds | commanded drain not open in 1 s → `E_HWMISMATCH`; enable lost → drain dropped, `E_NODRAIN` | select two drains; select a drain its enable forbids |
| HB5 AQX/SLV latches + 24 s DI timer | power-up SET; set by the drain reeds; SLV reset by the timer; AQX reset by the timer AND EC-OK | `EC_OK` output: ≥ 1.2 MΩ·cm (25 °C) for 5 s with the AQ drain open | `aqx`, `slv`, `di_timer` bits; firmware model of the same logic | model ≠ hardware for > 3 s → `E_HWMISMATCH` (latched); refusals use model OR hardware (the stricter wins) | drive EC-OK from anything but the measured resistivity |
| HB6 solvent overspeed (latched, 117–123 rpm) | LM2907 on the WET tach, in series with the WET EN opto | rpm cap 100 rpm whenever SLV, SOL drain or a solvent pilot is on | `overspeed_trip` bit | trip → `E_OVERSPEED_HW` (latched), stop; starts refused until cleared | reset while the spindle turns |
| HB7 solvent dispense limiter (3.6–4.4 s) + bowl level | monostable blocks P-SOL/V14/V15; `bowl_level_high` blocks every dispense coil; S-BX in the solvent feed | solvent pulses ≤ 3.5 s; refuse with bowl high or S-BX open | `limiter_tripped` bit, `bowl_level_high`, `sbx_flow` | limiter acted → `E_HWMISMATCH` (latched); condition drops during a dispense → dispense ended, code reported | hold a solvent pilot past 3.5 s |
| HB8 output watchdog (SF-10 hardware half) | TPS3431: WD_OK gates every DOLS/DOSIG/DOHS/RLY driver; 595s clear on reset | kick only at the end of a completed 1 ms tick | `wd_ok` bit | WD_OK low while running → `E_HWMISMATCH` (latched) | kick from an interrupt or a timer (a hung loop must drop the outputs) |
| SF-10 host watchdog (R04) | – (firmware function, PLr a) | > 2.0 s silent → heaters, valves, lock requests, tool rails, changer, unlock relays off; spindles to a controlled stop | – | `E_WATCHDOG` (latched); set/run refused until `fault clear` | – |
| SF-01/02/03/13 MAIN | ELC-PWR relay removes motion and heater power | spin commands dropped to idle | `main_ok` | `E_SAFETY` while off; `evt: safety` | restart on the relay's reset |
| SF-05/06 WET PERMIT, airflow, leaks | WET valve rail off (K3/K4) | WET drain/dispense dropped; 30 s hold-off after an airflow loss | `wet_permit`, `airflow`, `leak_*` | `E_SAFETY` / `E_INTERLOCK` refusals | – |
| SF-08 HEAT | heater rail off | heater commands dropped | `heat_ok` | `E_SAFETY` | restart on its return |
| SF-09 vacuum | vacuum switch in the EN chain | start refused; loss while spinning → stop | `cts_vac_ok`, `wet_vac_ok` | `E_NOVAC` (latched) | release the chuck while spinning (V8/V11) |
| SF-11 guard locking | lock supply only through K5A/K5B NC | unlock relay only with `arm_power` off; ARM OFF request on demand | `arm_power`, `guard_lock_*` | `E_INTERLOCK` | – |
| ARM STOP (ELC-IOB-R08) | ELC-PWR | – | `arm_stop` (IRQ, 1 ms filter) | `evt: safety` ≤ 3 ms (calc H) | – |

**What the host watchdog keeps running, and why (RQ1; PM decision Q8 on PR #74):**

* **Extraction fan relay and FFU loop:** a host failure can come in the middle of a wet step. Solvent vapour is
  still in the bowl and the sub-enclosure. Keeping the exhaust fan and the FFU loop running keeps that vapour being
  extracted and keeps the cell at positive pressure. Turning the fan off would only drop WET PERMIT (airflow lost).
  That is no safer, and it leaves the vapour where it is.
* **ARM OFF request:** the B601-DM has no brakes. Dropping the request opens K5 400 ms later. The arm drives then
  lose power and an unbraked arm sags onto whatever is below it. Kept on, the arm holds its position. ARM STOP and the
  Cat 1 chain stay in hardware (ELC-PWR), so the arm can still be stopped at any time.
* **LED current:** a stable LED keeps the microscope's thermal state steady (PRS-OPT-R13).

**When the read-back bits are missing (PM decision Q2 on PR #74):** `HwStatus::valid` stays false until ELC-IOB fits
the status bits ([MCORE-222](https://plane.raybello.com/voltpak/browse/MCORE-222/); `kReadbackFitted` in
`board_map.h`). While it is false:

* The firmware reports every read-back as `"unavailable"`: in `hw/readback`, in `zero_hw` in the spin state and in
  `aqx_hw`/`slv_hw` in `wet/0/latch`.
* A fault `E_SENSOR hw/readback` stays listed while the bits are missing.
* Every comparison that needs a read-back bit is skipped. The firmware never counts a missing bit as OK.
* The early refusals use the firmware's own state instead: the WET latch model, and a firmware zero-speed rule that
  copies HB2 (tach and FG quiet 0.5 s, EN off 0.5 s). The hardware blocks still gate the outputs either way.
* Tests: `readback_unavailable_*` (C++) and `test_readback_unavailable` (sim).

## 6. State machines

**Spin station (`spin/0` CTS, `spin/1` WET):**

```mermaid
stateDiagram-v2
    [*] --> Idle : power-up (EN off, PWM 0)
    Idle --> Run : set rpm_set > 0 / check_spin_start OK
    Idle --> Recipe : run recipe / check_spin_start OK
    Idle --> Index : run index / check_spin_start OK
    Run --> Stopping : rpm_set 0, watchdog, vacuum or chain lost, stall
    Recipe --> Run : last step rpm > 0
    Recipe --> Stopping : last step rpm 0, any stop cause
    Index --> Brake : index slot seen at creep
    Brake --> Idle : 1 s brake
    Stopping --> Idle : cmd 0 and rpm < 30 (or 2 s) / EN off, coast
    Run --> Idle : MAIN off (no restart)
    note right of Run : WET with solvent: cmd <= 100 rpm
```

**Lid / shutter actuator (CTS, WET lids with lock; CUR lid and WET shutter without):**

```mermaid
stateDiagram-v2
    [*] --> Closed
    Closed --> Unlocking : run open / zero speed, EN off
    Unlocking --> Opening : bolt released (HB2 agreed)
    Unlocking --> Fault : 1 s / E_LID
    Opening --> Open : open sensor (or not closed)
    Opening --> Fault : 3 s (shutter 2 s) / E_LID
    Open --> Closing : run close; shutter after 20 s
    Closing --> Locking : closed sensor
    Closing --> Fault : timeout / E_LID
    Locking --> Closed : bolt engaged
    Locking --> Fault : 1 s / E_LID
```

**Heater channel:**

```mermaid
stateDiagram-v2
    [*] --> Off
    Off --> Hold : set setpoint 30-200 (HEAT ok, no latch, RTD ok)
    Off --> Profile : run profile
    Off --> Autotune : run autotune
    Profile --> Hold : last step done
    Autotune --> Hold : Ku, Pu found / new PI
    Autotune --> Off : no oscillation / E_RANGE
    Hold --> Off : setpoint 0
    Hold --> Off : T >= 205 E_OVERTEMP_SW, HB3 latch E_OVERTEMP_HW, RTD fault, HEAT off, watchdog
    Profile --> Off : same causes
```

**WET latches (HB5, firmware model = hardware logic):**

```mermaid
stateDiagram-v2
    [*] --> Dirty : power-up AQX=1 SLV=1
    Dirty --> SolventClean : DI to AQ drain 24 s (timer) / SLV=0
    SolventClean --> Clean : + EC >= 1.2 MOhm cm 5 s / AQX=0
    Dirty --> Clean : timer AND EC-OK / AQX=0 SLV=0
    Clean --> AqxSet : OX or IOD drain opened / AQX=1
    Clean --> SlvSet : SOL drain opened / SLV=1
    AqxSet --> Clean : rinse (timer AND EC-OK)
    SlvSet --> Clean : rinse (timer)
    note right of Clean : OX/IOD drain needs SLV=0; SOL drain needs AQX=0
```

**Faults and the host watchdog:** a fault is *active* while its cause is asserted (re-asserted at least every
250 ms), *latched* faults stay listed after the cause is gone until `fault clear`; non-latched ones disappear with
their cause. A watchdog trip is latched; set/run answer `E_WATCHDOG` until `fault clear`.

## 7. Requirement trace

| ID | How it is met | Evidence |
|---|---|---|
| FW-IO-R01 Protocol | §3; parser/writer with fixed pools; one reply per id (deferred where the action takes time) | `test_protocol.py` (12 tests), `json_*` C++ tests |
| FW-IO-R02 Heaters | PI (Kc 0.074 /K, Ti 132 s, SIMC) + model feedforward + 3 K integral band; relay auto-tune (Tyreus–Luyben); profile runner ≤ 16 steps; SSR 1 Hz | calcs C: ramp error 0.09–0.28 K, soak 0.03–0.04 K; `heater_tracks_profile_on_cur_hot_plant` 0.27 / 0.04 K; `autotune_on_hotplate_model` |
| FW-IO-R03 Spin | speed PI (Kc 1.0e-4 duty/rpm, Ti 0.25 s) + feedforward on the tach period; ramp tables; `E_NOVAC` without vacuum | calcs B; `spin_regulation_and_ramp` (300 ± 3, 6000 ± 60 rpm), `spin_refused_without_vacuum_and_stops_on_loss` |
| FW-IO-R04 Watchdog | > 2.0 s silent → off in the same tick (2.000–2.001 s ≤ 2.1 s SF-10) | calcs A; `watchdog_trips_after_two_seconds_not_before`, `test_watchdog` |
| FW-IO-R05 Feeders | Modbus RTU master, one transaction at a time, 20 ms timeout, 2 retries; advance/peel/status/count | calcs G (8.4 ms per transaction); `modbus_*`, `test_feeders` |
| FW-IO-R06 Census | generated table, 147 signals (146 + `arm_park_seated`, 2026-12-21), stale check in CI | §4; `test_channels.py` (7 tests) |
| FW-IO-R07 Power-up | `power_up()` clears every output; 595 OE held high until the chains are cleared; ARM OFF request dropped | `power_up_every_output_off` |
| FW-IO-R08 HB blocks | §5 table: refuse, read back every tick, report within the tick (≤ 50 ms debounce where a block has a time constant), never defeat | `hb1_*`, `hb3_*`, `hb8_*`, `lid_lock_stuck_reports_e_lid`, `wet_*`, `test_hb_mismatch_reported` |
| FW-IO-R09 Refusals | every refusal has a code and a text (§3) | refusal assertions throughout `test_scenarios.py` |
| FW-IO-R10 Spin stations | limits `kCtsLimits` / `kWetLimits`; controlled stop at 3000 rpm/s; index scatter ±4.0° after the offset trim | calcs B; `spin_step_limits`, `test_cts_default_recipe_cycle` |
| FW-IO-R11 WET limits | cap 100 rpm (trip ≥ 117); pulse ≤ 3.5 s (limiter ≥ 3.6 s); HB4/HB5 model; EC rule; DI check; 30 s hold-off | calcs D; `wet_*`, `drain_*`, `dispense_rules`, `ec_rule_needs_five_seconds`, `test_wet_*` |
| FW-IO-R12 Heater limits | 200 °C setpoint, 205 °C trip (3.1 K below HB3), blowers force duty 0 | calcs C; `heater_limits_and_software_trip`, `heater_off_while_blowers_run` |
| FW-IO-R13 Lids, shutter | actuator machine §6; shutter 20 s auto-close; dispense/shutter mutual refusal | calcs E; `lid_cycle_with_lock_and_hb2`, `test_shutter_handoff_sequence` |
| FW-IO-R14 FFU | PI (Kc 0.09 /Pa, Ti 2 s) to 3.5 Pa; high ≤ 20 s; saturation 10 s / tach 2 s alarms | calcs F; `test_shutter_handoff_sequence` (3.5 ± 0.3 Pa), `test_ffu_saturation_alarm` |
| FW-IO-R15 LED | 0–1.0 A → DIM 0–6 V (UNVERIFIED), held through a watchdog trip | `test_led_analog_out`, watchdog tests |
| FW-IO-R16 Tools | `check_dock_rails`, `check_atc_open`; `din/*` presence | `tool_rules`, `test_dock_and_changer_rules` |
| FW-IO-R17 Safety status | `evt: safety` on every change, `arm_stop` ≤ 3 ms; `fault_arm` `not_wired` | calcs H; `test_safety_event_on_input_change` |
| FW-IO-R18 Simulator | `iob_sim` = same core + SimHal; virtual or real time; Python `IobSim` client | §8; all of `sim/tests` |
| FW-IO-R19 Tests in CI | C++ suite built and run by pytest; `code-units` runs ruff + pytest + coverage (93 %) on every PR | §8 |
| FW-IO-R20 Toolchain | PlatformIO + arduino-pico, FW-MOT's pinned platform; `generic_rp2350` + `-D__PICO_RP2350A=0` | `calcs/target_build_check.md` (SUCCESS, RAM 4.9 %, flash 0.7 %) |
| FW-IO-R21 Timing | 1 kHz tick (~ 93 µs used, calc I), 10 Hz heater/FFU, 1024-byte lines, ≤ 16 streams / 400 lines/s | calcs H, I; `test_line_longer_than_1024_bytes_refused`, `test_stream_rate_cap` |
| FW-IO-R22 Identity | `hello` with fw, build, schema 1, device, RP2350 unique id | `test_hello_identity` |

## 8. Simulator and test strategy (R18, R19)

* **Simulator.** `iob_sim` links the unchanged core with `SimHal`: plant models (spindles with ramp and coast,
  lids and shutter with travel times, the CUR-HOT one-node thermal model of calc C, the FFU Δp curve, conductivity
  rinse-out τ 2.7 s matching WET-BNC F1's 19 s to 1.2 MΩ·cm, feeders 1–3 on Modbus) and an **independent emulation
  of HB1–HB8** (chain AND, zero-speed AND, SF-08 latch, decoder + enables, AQX/SLV + timer, overspeed latch,
  dispense limiter, WD_OK). Fault injection by `sim` op: force any census input, plant parameters (belt broken,
  WD fault, feeder offline, DI quality, leakage, dock state). SW-ORC uses `IobSim` (Python) or runs
  `iob_sim --realtime` behind a pty as its IOB device (SW-ORC-R01).
* **Tests.** C++ (`fw/test`, 46 tests, 332 checks): JSON, PID/anti-windup/feedforward, auto-tune, profile, ramp
  tables and recipe timeline, Modbus CRC/parse, every interlock rule, the WET model, the EC rule, and device-level
  watchdog timing, spin, lids, heater, HB read-backs. Python (`sim/tests`, 46 tests): census generator, the C++ suite
  as one test, the protocol and 20 station scenarios written as SW-ORC call sequences. Coverage of the Python package
  93 % (CI gate 80 %).
* **CI.** `02-design/sim` is a pyproject package with `tests/`, so the repo's `code-units` workflow runs ruff,
  pytest and coverage on every PR (it compiles the C++ with the runner's g++). The RP2350B target build joins CI in
  the build stage (`ci/fw-io-ci.yml`, Q6).
  `build_host()` compiles on first use (or when any source/header is newer than the binary) and is safe to call
  concurrently: it compiles to a temp file in `build/` and `os.replace()`s it atomically, so a running binary is
  never interrupted.  A `threading.Lock` + POSIX `flock` serialise calls within and across processes.
* **05-verification (draft):** bring-up on ELC-IOB Rev A with every HB fault injection of ELC-IOB §15 repeated with
  the firmware running (it must report each one with its code), the watchdog kill test of ICD-06 §7 (scope on a
  valve and the SSR), speed regulation ±1 % at 300/3000/6000 rpm on the CTS drive, CUR-HOT tracking with a
  thermocouple wafer, FFU loop step response, feeder loopback.

## 9. Build stage plan (04-build, after 03-review)

1. Move `fw/` and `sim/` to `04-build/src/` (paths in `gen_channels.py` and `build.py` are relative), install
   `ci/fw-io-ci.yml` (Q6).
2. Fix `board_map.h` with the ELC-IOB schematic (Q1); PIO period counters for the tach; non-blocking I²C state
   machine (TCA9548A, SDP810 ×2, TMP117 ×2, SHT45, EZO-EC, dock Hall); MAX31865 setup and fault decode.
3. Measure and set: BLD-305S speed-input scale and PWM frequency, LDD-1000HS DIM range, sensor ranges (S1–S9),
   lock solenoid timing; re-run calcs B, F.
4. Bring-up procedure and 05 test plan with the owner (physical work → owner action track).

## 10. UNVERIFIED values (and where they are fixed)

BLD-305S speed-input full scale and PWM frequency (CTS-SPN OI-1), motor FG pole pairs, LDD-1000HS DIM 0–6 V,
AIP sensor ranges, TPS3431 timeout 1.6 s, lock bolt timing, feeder register map (ICD-06 06-3, FDR-TAP), USB CDC
practical throughput, tick CPU time on the target. Each is a `Config` field or a `board_map.h` constant: 04-build
sets it from the datasheet or a measurement.

## 11. Changes requested from other units (intakes, owners review)

| To | Change |
|---|---|
| PGM-REQ ([MCORE-61](https://plane.raybello.com/voltpak/browse/MCORE-61/)), intake [MCORE-223](https://plane.raybello.com/voltpak/browse/MCORE-223/) | ICD-06 §6.3: the new error codes, the `fault` and `sim` ops, `stream` limits (16, 400 lines/s), deferred replies, the resource rows of §3 (`wet/0/*`, `dock/*`, `atc/*`, `env/light`, `safety/arm_off_request` power-up state, `fault_arm` `not_wired`) (Q3) |
| ELC-IOB ([MCORE-50](https://plane.raybello.com/voltpak/browse/MCORE-50/)), intake [MCORE-222](https://plane.raybello.com/voltpak/browse/MCORE-222/) | read-back bits on the 165 chains (HB1 EN, HB2 ZERO ×2, HB5 AQX/SLV/timer, HB6, HB7, HB8 WD_OK, DOHS fault ×4), the `EC_OK` output to HB5 and the `LATCH_RESET` line for HB3/HB6, the GPIO map of `board_map.h` (Q1, Q2) |
| FDR-TAP ([MCORE-43](https://plane.raybello.com/voltpak/browse/MCORE-43/)) | the register map; this firmware uses the ICD-06 §6.6 proposal (Q4) |
| CTS-SPN ([MCORE-38](https://plane.raybello.com/voltpak/browse/MCORE-38/)) | BLD-305S speed input: PWM frequency and the rpm at 100 % (OI-1), used for the feedforward (Q7) |

## 12. Questions and decisions (PM review on PR #74, 2026-12-15: Q1–Q9 approved as recommended, notes on Q2 and Q8)

| # | Question | Recommendation |
|---|---|---|
| Q1 | `board_map.h` (GPIO numbers, chain lengths, bit order) is the firmware's proposal; ELC-IOB fixes it at schematic capture. | Accept as provisional; ELC-IOB 04-build adopts or changes it and FW-IO changes only `board_map.h`. **PM: approved.** |
| Q2 | "Reads back every block" needs logic-side status bits (HB1 EN, HB2 ZERO, HB5 AQX/SLV/timer, HB6, HB7, HB8 WD_OK, DOHS faults) and two firmware outputs (EC_OK, LATCH_RESET) that the census does not list as channels. | Add them to the ELC-IOB 04-build schematic on the spare 165/595 bits (8 + 9 status bits, 2 outputs fit the chains sized in `board_map.h`); intake to ELC-IOB. **PM: approved ([MCORE-222](https://plane.raybello.com/voltpak/browse/MCORE-222/)); until the bits exist the read-back is reported as unavailable, never assumed OK (implemented, §5).** |
| Q3 | New ICD-06 rows: 7 error codes, `fault` op, `sim` op, stream limits, deferred replies, resource rows of §3. | Accept into ICD-06 §6.3 through a PGM-REQ PR after this review. **PM: [MCORE-223](https://plane.raybello.com/voltpak/browse/MCORE-223/) at the next PGM-REQ catch-up.** |
| Q4 | Feeder register map is TBD-FDR-TAP. | Build on the ICD-06 §6.6 proposal (0 status, 1 advance, 2 peel, 3–4 count, 5 id); FDR-TAP confirms or changes it before 04-build. **PM: approved.** |
| Q5 | Worst-case stream load (16 × 100 Hz) exceeds the guaranteed USB FS CDC floor (calc H). | Cap the total at 400 lines/s (implemented, `E_BUSY`); measure the real CDC rate at bring-up and raise the cap if it holds. **PM: approved.** |
| Q6 | The target build needs a repo-level workflow (`ci/fw-io-ci.yml`). | Install it in the build-stage PR, as FW-MOT did (its Q6); until then the host tests run in `code-units` on every PR. **PM: approved.** |
| Q7 | Spin feedforward and gains assume 8000 spindle rpm at 100 % PWM and τ 0.25 s (UNVERIFIED). | Keep as config; CTS-SPN OI-1 and a step test at bring-up set them; ±1 % is met by the integral regardless. **PM: approved.** |
| Q8 | RQ1: outputs kept through a host watchdog trip (fan relay, FFU loop, LED, ARM OFF request). | Approve as listed (§5). **PM: approved; reasoning (extraction, unbraked arm sag) recorded in §5.** |
| Q9 | Heater channels 0 and 2 are spare (ICD-06): the firmware refuses them (`E_RANGE`). | Approve; a future heater sets `heater_fitted` in config and needs no protocol change. **PM: approved.** |
