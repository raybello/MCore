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

**MCore additions (proposed numbers; FW-MOT confirms and must avoid upstream collisions):**
| Command | Board | Meaning | Req |
|---|---|---|---|
| `G0/G1 X Y A F R` | B | Cartesian model: X, Y in mm; A = θ in degrees | FW-MOT-R02 |
| `M100 S<mN> L<mN> K<N/m>` | A | enable Z force control from the scribe Hall sensor: set-point S, limit L, flexure stiffness K; ≥ 2 kHz loop | FW-MOT-R04 |
| `M101` | A | disable force control; hold the current Z | FW-MOT-R04 |
| `M110 R<Hz> [P F E]` | A, B | start the telemetry stream at R Hz (≥ 200), fields P = position, F = force, E = following error | FW-MOT-R06 |
| `M111` | A, B | stop telemetry | FW-MOT-R06 |
| `M120 J<axis> [S]` | B | linear-encoder calibration against glass-scale input; S = save LUT | FW-MOT-R03 |
| `M121` | A, B | report safety-enable input and fault state | FW-MOT-R05 |

**Asynchronous lines** (new; they must never be confused with replies):
* Telemetry: `#T t=<µs> x=<mm> y=<mm> z=<mm> a=<deg> f=<mN> ex=<µm> ey=<µm> ez=<µm>`. Only the selected fields are sent.
* Fault: `!F code=<int> msg=<text>`. Sent ≤ 1 ms after the safety-enable input drops (FW-MOT-R05). After a fault, every motion command returns `error: fault <code>` until `M17`.
* The host parser treats lines starting with `#` or `!` as out-of-band and everything else as the reply to the pending command.

### 6.3 IOB and TMB (JSON-lines)
One JSON object per line, UTF-8, `\n`-terminated, ≤ 1024 bytes per line (proposal). Host → device requests
carry an integer `id`. The device answers each `id` exactly once.

```jsonc
// request
{"id": 42, "op": "get",    "path": "heater/0/temp_c"}
{"id": 43, "op": "set",    "path": "heater/0/setpoint_c", "value": 115.0}
{"id": 44, "op": "run",    "path": "heater/0/profile", "args": {"steps": [[115, 60, 90]]}}   // [°C, s ramp, s soak]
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
* **Error codes (common):** `E_BADREQ`, `E_PATH`, `E_RANGE`, `E_INTERLOCK`, `E_BUSY`, `E_OVERTEMP_HW`, `E_OVERTEMP_SW`, `E_NOVAC`, `E_WATCHDOG`, `E_SAFETY`.
* **Schema version:** `hello` returns `schema`. The host refuses to run with an unknown major version.

**IOB resource tree (ELC-IOB-R02…R06; counts per ELC-IOB, see ICD-07 for the count conflict):**
| Path | Ops | Notes |
|---|---|---|
| `heater/{0..2}/setpoint_c, temp_c, state, profile, autotune` | get/set/run/stream | 0 = CTS-HOT, 1 = CUR-HOT, 2 = spare; software limit below the HW cutoff (FW-IO-R02) |
| `spin/{0..1}/rpm_set, rpm, ramp_rpm_s, state` | get/set/run/stream | 0 = CTS-SPN, 1 = WET-BNC; refuses with `E_NOVAC` (FW-IO-R03) |
| `valve/{0..N}/on, pulse_ms` | get/set/run | the valve map is maintained in ICD-07 §7.5 |
| `ain/{0..M}/kpa` | get/stream | pressure/vacuum sensors |
| `din/{name}` | get/stream | doors, leak, level, airflow, tool presence (named, not numbered) |
| `safety/state, inputs` | get/stream | ELC-PWR-R05 |
| `feeder/{addr}/advance, peel, status, count` | get/run | proxy to RS-485, §6.6 |
| `env/{name}/temp_c, rh_pct` | get/stream | FRM-ENC-R04 sensors, if wired to IOB (TBD-FRM-ENC) |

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
cam-up:   {pixel_size_um: TBD-FDR-UPC, object_um_per_px: "≤ 5", fps: 30, ...}   # FDR-UPC-R01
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
Base `http://<cell>:8000/api/v1`. Authentication: session login (SW-UI-R03), bearer token. FastAPI-generated
OpenAPI at `/api/v1/openapi.json` is authoritative once SW-ORC exists; this table is the M0 contract.

| Method | Path | Purpose |
|---|---|---|
| GET | `/status` | cell state, safety state, active run |
| GET | `/stations`, `/stations/{id}` | station state, set-points, interlocks |
| GET | `/recipes`, `/recipes/{name}/{version}` | versioned recipes (SW-ORC-R02) |
| POST | `/runs` | start: `{recipe, version, cassette_slots:[…]}` |
| GET | `/runs/{id}` | progress, step log |
| POST | `/runs/{id}/pause`, `/resume`, `/abort` | SW-ORC-R04 |
| GET | `/runs/{id}/report` | HTML/PDF report (SW-UI-R02) |
| GET | `/alarms` | active and history |
| POST | `/manual/jog` | manual mode only, limits enforced (SW-UI-R01) |
| GET | `/cameras/{role}/frame` | latest PNG |
| WS | `/ws` | events `run.progress`, `station.state`, `alarm`, `safety`, `camera.frame` (throttled) |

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
| 06-1 | Confirm the feed-rate units and the M-code numbers vs upstream | FW-MOT |
| 06-2 | Camera vendors and SDKs | PRS-OPT, FDR-UPC, SW-VIS |
| 06-3 | Feeder register map | FDR-TAP |

## Change log
| Date | Change | By |
|---|---|---|
| 2026-12-13 | First full draft: links, upstream G-code set, additions, JSON-lines schema, REST API | agent:claude-pgm-req (MCORE-61) |
