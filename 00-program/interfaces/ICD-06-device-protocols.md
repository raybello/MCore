# ICD-06 · Device protocols

| | |
|---|---|
| Status | **DRAFT for M0** (PGM-REQ, MCORE-61). Owner signs at M0. |
| Sides | Host: SW-ORC (MCORE-54), SW-VIS, SW-UI. Devices: FW-MOT on ELC-MCB A/B, FW-IO on ELC-IOB, ELC-TMB firmware, cameras, reBot arm, FDR-TAP feeders |
| Satisfies | plan.md 3.3; FW-MOT-R01…R06; FW-IO-R01…R05; SW-ORC-R01, R05, R06; SW-UI-R03; SYS-016, SYS-019 |
| Upstream reference | Open Micro-Manipulator firmware `v1.0.7`, github.com/0x23/MicroManipulatorStepper commit `552f773` (2026-11-14): README "G-Code Interface" and `firmware/MotionControllerRP/src/robot.cpp` |

## 6. Definition

### 6.1 Link summary (plan.md 3.3)
| Device | Physical link | Protocol | Owner of the definition |
|---|---|---|---|
| MCB-A (fine stage) | USB-CDC | G-code text lines, §6.2 | FW-MOT |
| MCB-B (coarse X, Y, θ) | USB-CDC | G-code text lines, §6.2 (+ Cartesian) | FW-MOT |
| IOB | USB-CDC | JSON-lines, §6.3 | FW-IO |
| TMB | USB-CDC | JSON-lines, §6.3 | ELC-TMB |
| reBot B601-DM | USB-CAN | vendor Python SDK (not defined here); wrapped by the ARM-INT driver API, §6.5 | ARM-INT |
| Cameras ×3 | USB3 | vendor SDK; configuration schema §6.4 | SW-VIS |
| Feeders | RS-485 from IOB | §6.6 | FDR-TAP / FW-IO |
| Operator UI, scripts | Ethernet/LAN | REST + WebSocket, §6.7 | SW-ORC |

Device identity: every USB device is opened by **serial number** (udev rule `/dev/mcore/<role>`), never by
enumeration order. The role names are `mcb-a`, `mcb-b`, `iob`, `tmb`, `cam-scope`, `cam-up`, `cam-spare`, `arm-can`.

### 6.2 Motion controllers (G-code)
**Framing (upstream, binding):** ASCII lines terminated by `\n`. The host sends one command and waits for the reply.
The reply is either data lines followed by `ok`, or a single `error: <text>` line. A `busy` reply means the
planner queue is full: retry. The host must not send the next command before the acknowledgement
(upstream README: "otherwise behavior is undefined").

**Upstream commands (both boards, unchanged):**
| Command | Meaning |
|---|---|
| `G0/G1 X Y Z F` | linear move. Units: mm and mm/s. Upstream default feed is 10 (linear) / 1 (angular, `R`), robot.cpp:54; the unit statement is **UNVERIFIED**, confirm in FW-MOT design |
| `G4 S/P` | dwell s / ms |
| `G24 X Y Z A B C` | set the current pose |
| `G28 [A–F]` | home joints |
| `M3 T S` | tool output T = 0…1 (applied with the next motion) |
| `M17` / `M18` | enable / disable motors |
| `M50` | internal pose → `X.. Y.. Z..` |
| `M51` | encoder angles |
| `M52` | planner queue size |
| `M53` | `1` when all motions are finished |
| `M55 A B C D F` | servo gains |
| `M56 J S` | calibrate joint J (S = save) |
| `M57` | status / info dump |
| `M58` | firmware version |
| `M59 J` | print the encoder LUT |
| `M204 L A` | linear / angular acceleration |

**MCore additions (owner decision 2026-12-13, FW-MOT design §4.1, PR #14).** Units: upstream feed `F` is **mm/s**
and `R` rad/s (motion-profile time base in seconds, `path_segment.cpp`; default F 10, robot.cpp:54). Board B takes
`A` in degrees and `R` in deg/s. Words in brackets are optional. None of these codes collides with the upstream set
(M3, M17, M18, M50–M59, M204).
| Command | Board | Meaning | Req |
|---|---|---|---|
| `G0/G1 X<mm> Y<mm> A<deg> F<mm/s> R<deg/s>` | B | Cartesian model; `A` alone = θ (board A keeps the upstream `A B C` rotation vector) | FW-MOT-R02 |
| `G28 [A] [B] [C]` | B | home X / Y / θ (upstream letters = joint index); X, Y by hard stop + encoder phase | FW-MOT-R10 |
| `M100 S<mN> L<mN> K<N/m>` | A | enable Z force control from the scribe Hall sensor: set-point S, limit L, flexure stiffness K; 4 kHz loop (≥ 2 kHz); switches J5 from PWM tool output to I²C | FW-MOT-R04 |
| `M101` | A | disable force control and **fold the accumulated force-loop Δz into the commanded pose**, then hold the current Z: after `M101`, `M50` and the next absolute `G1 Z` refer to where the tip actually is, so `A M101` + `A G1 Z<lift>` lifts the wafer away from the tip (SW-CAM design 4.4, review Q5; [MCORE-155](https://plane.raybello.com/voltpak/browse/MCORE-155/); **confirmed** 2026-12-21 in the FW-MOT build: `McoreRobot::fold_force_offset()` in `04-build/src/firmware/mcore/mcore_robot.cpp` adds Δz to the planner pose, zeroes Δz and returns J5 to the PWM tool outputs. Replies: `busy` while queued motion has not finished (send `M101` after the path, as SW-CAM does), `error: limit` if the folded pose has no IK solution (Z unchanged, force loop off). `M17` after a force fault folds the same way. The SW-CAM `M50` fallback is not needed) | FW-MOT-R04 |
| `M110 R<Hz> [P] [F] [E]` | A, B | start the telemetry stream at R Hz (1–1000, ≥ 200 required), fields P = position, F = force, E = following error | FW-MOT-R06 |
| `M111` | A, B | stop telemetry | FW-MOT-R06 |
| `M120 J<0\|1> B` · `M120 J P<raw mm> Q<true mm>` · `M120 J C [S] [N<scale serial>] [T<°C>] [D<unix s>]` · `M120 J` | B | linear-encoder calibration: begin, add a glass-scale point, commit to the 0.1 mm LUT (S = save with metadata), report | FW-MOT-R03, R14 |
| `M121` | A, B | report `enable=<0\|1> fault=<code> crc=<x,y,θ>` | FW-MOT-R05, R09 |
| `M122 J<0\|1> [N<samples>]` | B | raw unwrapped linear-encoder position in mm (mean of N) | FW-MOT-R03 |
| `M123 J<0\|1> [S]` | B | commission (S) or report the homing phase | FW-MOT-R10 |
| `M124 S<0\|1>` | B | detach / attach the θ axis (nozzle tool docked); θ must be homed after attach | FW-MOT-R17 |
| `M125 [Q<yaw deg>] [S]` | A | set (and save) the workspace yaw after the fixed (1,1,1)/√3 rotation; report | FW-MOT-R13 |
| `M126 …` [S] | A, B | soft limits: B `X<min> U<max> Y<min> V<max>`, A joint guard `L<deg> H<deg>`; report | FW-MOT-R12 |
| `M127 J<n> A<0..1> [S]` | A, B | per-axis motor amplitude cap; report | FW-MOT-R18 |
| `M128 [K<rad/(µm·s)>] [W<µm>] [D<0\|1>] [S]` | B | coarse outer-loop gain, in-position window, same-direction final approach | FW-MOT-R11 |

**Asynchronous lines** (they must never be confused with replies):
* Telemetry: `#T t=<µs> x=<mm> y=<mm> z=<mm>|a=<deg> f=<mN> ex=<µm> ey=<µm> ez=<µm>|ea=<deg>`. Only the selected fields are sent.
* Fault: `!F code=<int> msg=<text>`. **Queued ≤ 1 ms** after the safety-enable input drops and delivered to the host ≤ 2 ms (one USB full-speed frame); output stages are off ≤ 1 ms (FW-MOT-R05). After a fault, every motion command returns `error: fault <code>` until `M17`.
* Fault codes: 1 enable lost, 10 encoder CRC, 11 encoder weak field, 12 following error, 20 force limit, 30 soft limit, 40 calibration missing, 50 VM undervoltage (Rev B). Code 50 needs VM sensing: ELC-MCB Rev B divides VM into GPIO28 (ADC2) and trips below 80 % of nominal (9.6 V on MCB-B, 4.8 V on MCB-A); Rev A has no VM sense and never sends 50 (ELC-MCB review 2026-12-14, `revb_power_io.md` §6).
* The host parser treats lines starting with `#` or `!` as out-of-band and everything else as the reply to the pending command.
* Rev A boards get the safety-enable input through an opto adapter on Pico GPIO26 (owner decision 2026-12-13); Rev B has it on board (ELC-MCB-R04).

### 6.3 IOB and TMB (JSON-lines)
One JSON object per line, UTF-8, `\n`-terminated, ≤ 1024 bytes per line (proposal). Host → device requests
carry an integer `id`. The device answers each `id` exactly once.

```jsonc
// request
{"id": 42, "op": "get",    "path": "heater/1/temp_c"}
{"id": 43, "op": "set",    "path": "heater/1/setpoint_c", "value": 115.0}
{"id": 44, "op": "run",    "path": "heater/1/profile", "args": {"steps": [[115, 60, 90]]}}   // [°C, s ramp, s soak]
{"id": 45, "op": "stream", "path": "spin/0/rpm", "rate_hz": 10}
{"id": 46, "op": "stop",   "path": "spin/0/rpm"}
{"id": 47, "op": "ping"}                                    // heartbeat
{"id": 1,  "op": "hello"}                                   // → {"fw":"1.0.0","schema":1,"device":"iob","serial":"..."}
// response
{"id": 43, "ok": true, "value": 115.0}
{"id": 43, "ok": false, "err": {"code": "E_INTERLOCK", "msg": "lid open"}}
// asynchronous (no id)
{"evt": "stream", "path": "spin/0/rpm", "t_ms": 123456, "v": 2999.5}
{"evt": "fault",  "path": "heater/1", "code": "E_OVERTEMP_HW", "t_ms": 123460}
{"evt": "safety", "state": "tripped", "inputs": {"estop": false, "door_front_l": true}}
```

* **Watchdog:** the host sends `ping` (or any request) at least every **1.0 s**. The device turns heater and valve outputs off when the host has been silent for > 2.0 s (FW-IO-R04).
* **Units in path names:** `_c` °C, `_kpa` kPa, `_rpm`, `_v`, `_a`, `_ohm`, `_s`. Booleans are true/false.
* **Error codes (common):** `E_BADREQ`, `E_PATH`, `E_RANGE`, `E_INTERLOCK`, `E_BUSY`, `E_OVERTEMP_HW`, `E_OVERTEMP_SW`, `E_NOVAC`, `E_WATCHDOG`, `E_SAFETY`, `E_LID` (a lid or shutter did not reach its sensed position in time), `E_SENSOR` (sensor read failed or out of range), `E_NOTCLEAN` (cleanliness check failed; [MCORE-213](https://plane.raybello.com/voltpak/browse/MCORE-213/)), `E_NODRAIN` (drain not confirmed within timeout; [MCORE-213](https://plane.raybello.com/voltpak/browse/MCORE-213/)), `E_DI_QUALITY` (DI water quality out of spec; [MCORE-213](https://plane.raybello.com/voltpak/browse/MCORE-213/), [MCORE-223](https://plane.raybello.com/voltpak/browse/MCORE-223/)).
* **Fault/stop/sim operations:** `fault_clear` (acknowledge and reset faults); `e_stop` (immediate halt all axes); `sim_enable` / `sim_disable` (simulation mode toggle — exclusions are logged per run; the real cell refuses all of them per SW-ORC-R37).
* **Stream limits:** max 16 concurrent streams, ≤ 400 lines/s total ([MCORE-223](https://plane.raybello.com/voltpak/browse/MCORE-223/)).
* **Deferred replies:** long-running operations (lids, shutter, chuck index, tool changer, feeders) return `{"id": N, "ok": true, "deferred": true, "ref": "<uuid>"}` and complete on the stream as `{"evt": "done", "ref": "<uuid>", …}`.
* **Schema version:** `hello` returns `schema`. The host refuses to run with an unknown major version.

**IOB resource tree (ELC-IOB-R02…R06; counts per ELC-IOB, see ICD-07 for the count conflict):**
| Path | Ops | Notes |
|---|---|---|
| `heater/{0..2}/setpoint_c, temp_c, state, profile, autotune` | get/set/run/stream | 0 = spare (was CTS-HOT, dropped by ADR-0021; index kept so firmware paths do not move), 1 = CUR-HOT (soft bake and cure), 2 = spare; software limit below the HW cutoff (FW-IO-R02) |
| `heater/1/lid` | run (`open`/`close`) / get `state` | CUR-HOT lid through V21 (ICD-07 §7.5); 2 reed switches (open, closed); `E_LID` when the reed does not confirm within its timeout (CUR-HOT design §8, Q6, [MCORE-159](https://plane.raybello.com/voltpak/browse/MCORE-159/)) |
| `heater/1/fans` | set `on` | 2 × 24 V blowers (≈ 6 W each) for the fan-assisted cool-down (CUR-HOT-R04) |
| `heater/1/purge` | set `on`, `lpm` | N₂/air purge through V19 (CUR-HOT-R03, R09 clean step) |
| `spin/{0..1}/rpm_set, rpm, ramp_rpm_s, state` | get/set/run/stream | 0 = CTS-SPN, 1 = WET-BNC; refuses with `E_NOVAC` (FW-IO-R03) |
| `spin/0/lid` | run (`open`/`close`) / get `state` | CTS-SPN lid through V20 (lid **down** when de-energised); lid lock output; the lock releases only on the **hardware zero-speed AND** (tach zero AND the ESC disabled) on ELC-IOB, not on firmware alone (CTS-SPN design §6, Q6, [MCORE-151](https://plane.raybello.com/voltpak/browse/MCORE-151/)) |
| `spin/0/index` | run / get `state` | index the chuck so the flat returns within ±15° (paddle-safe); the ±0.5° the PRS needs comes from re-prealigning at WIO-PAL (CTS-SPN Q2) |
| `spin/0/recipe` | set / run | list of steps: rpm, ramp, time, dispense (`valve/V9` resist, `valve/V10` EBR `pulse_ms`) |
| `wet/shutter` | run (`open`/`close`) / get `state` | WET-EXH arm shutter through V22 (ICD-07 §7.5); inputs `shutter_open`, `shutter_closed`; opened only for a hand-off (≤ **30 s** backstop auto-close, [MCORE-227](https://plane.raybello.com/voltpak/browse/MCORE-227/)) and refused with `E_INTERLOCK` while a dispense runs ([MCORE-148](https://plane.raybello.com/voltpak/browse/MCORE-148/)) |
| `wet/fan_run` | set `on` | 24 V relay for the site extraction fan's room outlet (ADR-0022; or the fan runs always on) |
| `ain/wet_dp/pa`, `ain/cell_dp/pa` | get/stream | Sensirion SDP810 on I²C: WET-EXH plenum/sub-enclosure Δp and the FRM-ENC cell Δp for the FFU loop (FRM-ENC-R03, R18) |
| `ffu/speed` | set (`setpoint_pa`, `high`) / get | FRM-ENC FFU closed loop on `cell_dp` (+3.5 Pa set point); `high` (0.3 m/s) during each WET hand-off (≤ **30 s**, [MCORE-227](https://plane.raybello.com/voltpak/browse/MCORE-227/), FRM-ENC-R16, [MCORE-147](https://plane.raybello.com/voltpak/browse/MCORE-147/)) |
| `wet/0/drain-latch` | get/set | WET drain latch state (locked/unlocked) |
| `dock/state` | get/stream | Dock state (open/locked/error) |
| `dock/rails` | get/stream | Rail position (mm) |
| `atc/state` | get/stream | ATC state (idle/docked/error) |
| `atc/run` | run | ATC run command |
| `env/light` | get/set | Enclosure light level |
| `din/wio_flow`, `din/wio_resist`, `din/wio_temp` | get/stream | DI water quality streams (flow, resistivity, temperature) |
| `valve/{0..N}/on, pulse_ms` | get/set/run | the valve map is maintained in ICD-07 §7.5 |
| `ain/{0..M}/kpa` | get/stream | pressure/vacuum sensors |
| `din/{name}` | get/stream | doors, leak, level, airflow, tool presence (named, not numbered); `din/arm_park_seated` = ARM-INT park cradle seated sensor (ICD-09 §9.5, [MCORE-245](https://plane.raybello.com/voltpak/browse/MCORE-245/)) |
| `safety/state, inputs` | get/stream | ELC-PWR-R05; inputs per ICD-09 §9.6 incl. `arm_stop` (24 V = run, ≤ 20 ms), `main_ok`, `wet_permit`, `arm_power`, `heat_ok`, `enclosure_thermostat` |
| `safety/arm_off_request` | set (`true` = drop the request) | IOB output to safety-controller input I19 (24 V = keep the arm on); SW-ORC parks the arm, then drops it so K5 opens for the SF-11 door request (ICD-09 §9.5, [MCORE-162](https://plane.raybello.com/voltpak/browse/MCORE-162/)) |
| `safety/guard_unlock` | run (`L`, `R`) | IOB unlock relay; the lock supply passes K5A NC + K5B NC first, so it unlocks only with the arm power and the MAIN rails off (ICD-09 §9.5) |
| `feeder/{addr}/advance, peel, status, count` | get/run | proxy to RS-485, §6.6 |
| `env/{name}/temp_c, rh_pct` | get/stream | FRM-ENC-R04 sensors, if wired to IOB (TBD-FRM-ENC) |
| `led/scope/current_a` | get/set | PRS-OPT microscope LED (M590L4). IOB drives one **analog DC voltage** (no PWM, DR-11) into the DIM pin of a local Mean Well LDD-1000HS on 24 V; 0–1.0 A, operating point 0.30 A, held constant whenever the cell runs (PRS-OPT-R13). DIM voltage range and the 0 A level per the LDD-H data sheet (UNVERIFIED); ELC-IOB input, PRS-OPT review 2026-12-14 |

**TMB resource tree (ELC-TMB-R01…R04):**
| Path | Ops | Notes |
|---|---|---|
| `smu/mode` | set | `fv` (force V) / `fi` (force I) / `off` |
| `smu/level, compliance, range` | set | V or A; ranges 1 µA / 100 µA / 10 mA / 100 mA |
| `smu/measure` | get | `{"v":…, "i":…, "t_ms":…}` |
| `matrix/connect` | run | `{"needle": 1..16, "bus": "FH|FL|SH|SL|G"}`; `matrix/clear` |
| `test/r4w, test/r2w, test/iso, test/vf` | run | composite tests; return value + pass/fail against `limits` args |
| `selftest/run` | run | on-board reference resistors (ELC-TMB-R04) |

### 6.4 Camera configuration (SW-VIS)
`config/cameras.yaml`, one entry per role:
```yaml
cam-scope:
  serial: "TBD"            # vendor serial number
  sdk: TBD-PRS-OPT         # vendor SDK or GenICam / USB3 Vision
  pixel_size_um: 3.45      # PRS-OPT-R02
  magnification: 10.0      # 200 mm tube lens with a Mitutoyo-type 10× (PRS-OPT-R01/R02)
  bit_depth: 12            # mono; TBD by the camera chosen
  fps: 30                  # ≥ 30 (PRS-OPT-R02)
  exposure_us: 2000        # start value
  gain_db: 0
  roi: [0, 0, 2448, 2048]  # full frame for a 5 MP 3.45 µm sensor (UNVERIFIED: depends on the sensor chosen)
  trigger: free-run        # or hardware, TBD-SW-VIS
  calibration: calib/cam-scope.yaml   # px scale, rotation, distortion (SW-VIS-R01)
cam-up:   {pixel_size_um: 3.45, object_um_per_px: "≤ 5", fps: 30, ...}   # FDR-UPC-R01: Sony IMX296, 3.45 µm (FDR-UPC requirements.md:14)
```

### 6.5 Arm driver API (ARM-INT-R07, Python, used by SW-ORC)
`move_to_pose(name | pose, speed_class={"free","corridor","final"})`, `pick(station)`, `place(station)`,
`couple_tool(id)`, `release_tool()`, `park()`, `hold()` (torque hold for PRS fine operations, ARM-INT-R06),
`state()`, `faults()`, `clear_faults()`. Speed classes map to ICD-03 §3.4 limits. Poses are loaded from
`config/poses.yaml` (ARM-INT-R04).

### 6.6 Feeders (RS-485, FDR-TAP-R03, FW-IO-R05)
Proposal: **Modbus RTU**, 115 200 Bd 8N1, half duplex, 120 Ω termination at both ends, addresses 1–6 (lane
number), IOB is the only master. Registers: 0 = status bits, 1 = advance (write number of pockets),
2 = peel tension, 3–4 = part count (32-bit), 5 = feeder ID / pitch. The register map is TBD-FDR-TAP.

### 6.7 Orchestrator API (SW-ORC-R06)
The M0 device API is fully specified in **SW-ORC design §10** (`platform/software/units/orchestrator/02-design/design.md`). That section is the normative reference; this ICD records only the protocol-layer rules above. The SW-ORC FastAPI-generated OpenAPI at `/api/v1/openapi.json` is authoritative once SW-ORC exists.

Run record (SYS-019): SQLite `runs.db` (run, step, setpoint, measurement, image tables) plus PNG files under
`data/runs/<run_id>/`. The schema is owned by SW-ORC (SW-ORC-R05).

## 7. Verification
| Item | Method |
|---|---|
| G-code compatibility | T: upstream command set replayed against board A (FW-MOT-R01) |
| JSON-lines schema | T: SW-ORC simulators and firmware share one JSON-Schema file; CI validates both (SW-ORC-R07) |
| Watchdog | T: kill the host process; heater/valve outputs off ≤ 2 s (FW-IO-R04) |
| REST API | T: SW-ORC contract tests |

## 8. Open items
| # | Item | Owner |
|---|---|---|
| 06-1 | ~~Confirm the feed-rate units and the M-code numbers vs upstream~~ **Closed 2026-12-13:** F in mm/s; M100–M128 fixed (§6.2) | FW-MOT |
| 06-2 | Camera vendors and SDKs | PRS-OPT, FDR-UPC, SW-VIS |
| 06-3 | Feeder register map | FDR-TAP |

## Change log
| Date | Change | By |
|---|---|---|
| 2026-12-21 | PGM-REQ catch-up (M3/M4 intakes): §6.2 `M101` fold confirmed against the FW-MOT build, replies `busy` / `error: limit` defined, SW-CAM fallback dropped ([MCORE-155](https://plane.raybello.com/voltpak/browse/MCORE-155/)); §6.3 `din/arm_park_seated` ([MCORE-245](https://plane.raybello.com/voltpak/browse/MCORE-245/)) **Accepted by the owner 2026-12-21** (owner decision on PR #114, all 12 rows of its acceptance table). | agent:claude-pgm-req ([MCORE-61](https://plane.raybello.com/voltpak/browse/MCORE-61/)) |
| 2026-12-19 | §6.4 `cam-up` `pixel_size_um` TBD-FDR-UPC → **3.45** (Sony IMX296, FDR-UPC-R01, `stations/feeder-station/units/up-camera/01-requirements/requirements.md:14`); found by the Isaac Sim camera source check ([MCORE-270](https://plane.raybello.com/voltpak/browse/MCORE-270/)) | agent:claude-isaac-p2b ([MCORE-270](https://plane.raybello.com/voltpak/browse/MCORE-270/)) |
| 2026-12-15 | PGM-REQ catch-up #3 (MCORE-61 PR #79): §6.3 error codes E_LID, E_SENSOR, E_NOTCLEAN ([MCORE-213](https://plane.raybello.com/voltpak/browse/MCORE-213/)), E_NODRAIN ([MCORE-213](https://plane.raybello.com/voltpak/browse/MCORE-213/)), E_DI_QUALITY ([MCORE-213](https://plane.raybello.com/voltpak/browse/MCORE-213/), [MCORE-223](https://plane.raybello.com/voltpak/browse/MCORE-223/)) added. §6.3 fault/stop/sim ops added. §6.3 stream limits: max 16 concurrent, ≤ 400 lines/s total ([MCORE-223](https://plane.raybello.com/voltpak/browse/MCORE-223/)). §6.3 deferred replies for long-running ops (lids, shutter, chuck index, ATC, feeders). §6.3 wet/shutter backstop 20→30 s ([MCORE-227](https://plane.raybello.com/voltpak/browse/MCORE-227/)), ffu/speed ≤ 20→30 s. §6.3 resource rows added: wet/0/drain-latch, dock/*, atc/*, env/light, din/wio_*. §6.7 path corrected to platform/software/units/orchestrator/02-design/design.md. | agent:claude-pgm-req ([MCORE-61](https://plane.raybello.com/voltpak/browse/MCORE-61/)) |
| 2026-12-14 | PGM-REQ catch-up #2: §6.2 `M101` folds the force-loop Δz into the commanded pose ([MCORE-155](https://plane.raybello.com/voltpak/browse/MCORE-155/)); §6.3 CUR-HOT lid/fans/purge and `E_LID` ([MCORE-159](https://plane.raybello.com/voltpak/browse/MCORE-159/)); CTS-SPN lid, lock with hardware zero-speed AND, index, recipe ([MCORE-151](https://plane.raybello.com/voltpak/browse/MCORE-151/)); WET shutter, fan relay, Δp sensors, FFU speed ([MCORE-147](https://plane.raybello.com/voltpak/browse/MCORE-147/), [MCORE-148](https://plane.raybello.com/voltpak/browse/MCORE-148/)); safety inputs, ARM OFF request and guard unlock ([MCORE-162](https://plane.raybello.com/voltpak/browse/MCORE-162/), [MCORE-166](https://plane.raybello.com/voltpak/browse/MCORE-166/)) | agent:claude-pgm-req ([MCORE-61](https://plane.raybello.com/voltpak/browse/MCORE-61/)) |
| 2026-12-14 | One hotplate (owner decision 38, ADR-0021): §6.3 heater/0 spare (was CTS-HOT), heater/1 = CUR-HOT for soft bake and cure; examples use heater/1 | agent:claude-arm-int for PGM-REQ ([MCORE-61](https://plane.raybello.com/voltpak/browse/MCORE-61/)) |
| 2026-12-14 | §6.3 `led/scope/current_a` (PRS-OPT LED on an LDD-1000HS, analog DIM from IOB); §6.2 fault 50 VM sensing on ELC-MCB Rev B | agent:claude-prs-opt / agent:claude-elc-mcb ([MCORE-26](https://plane.raybello.com/voltpak/browse/MCORE-26/), [MCORE-49](https://plane.raybello.com/voltpak/browse/MCORE-49/)), PM under owner delegation |
| 2026-12-13 | First full draft: links, upstream G-code set, additions, JSON-lines schema, REST API | agent:claude-pgm-req (MCORE-61) |
| 2026-12-13 | §6.2 MCore additions fixed as M100–M128 (FW-MOT design, owner decision Q3); feed units; `!F` timing "queued ≤ 1 ms, at host ≤ 2 ms"; fault codes; Rev A enable adapter; 06-1 closed | agent:claude-fw-mot (MCORE-52) |
