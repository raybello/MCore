# SW-ORC · Cell orchestrator — Design

Plane: [MCORE-54](https://plane.raybello.com/voltpak/browse/MCORE-54/) (SW-ORC). Requirements R01–R36:
`01-requirements/requirements.md`. Code: `02-design/orc/` (Python 3.12 package `mcore_orc`, CI job `code-units`).
It moves to `04-build/src/` after the owner passes 03-review, as FW-IO and FW-MOT did.

SW-ORC is the headless engine on the cell PC. It drives every device, holds the cell model and the authoritative
checks (interlocks with read-back, and motion validation on a digital twin of the cell), walks a PackML state machine,
runs recipes and sequences, records every run, and serves REST + WebSocket to the desktop operator app (SW-UI,
[MCORE-57](https://plane.raybello.com/voltpak/browse/MCORE-57/)) and to scripts. Real and simulated runs use one code
path: only the device transports and the clock differ.

**Key numbers (simulation, this commit):** the full TV-1 flow for one wafer (39 steps: coat, soft bake, scribe with
per-tile read-back, WET etch/strip, inspect, dispense, 8 parts placed, cure with the clean step, probe test, 8 tool
changes) runs to **Complete in 61.1 simulated minutes** (≈ 2.5 min wall time) with every hand-off, tool change and
transit checked on the twin and every interlock read back; the e2e-smoke flow (WIO → PAL → CTS → CUR → PAL → PRS →
WET → back) in 18.4 min. WET shutter window max 12.42 s (shutter open only outside-band to outside-band). Twin vs BRepExtrema: conservative in 17/17 pairs, ≤ 0.37 mm, ~60× faster. Two wafers through TV-1
complete in 101.2 simulated minutes, with the soft bake of W02 before the cure of W01 (R10). Findings F1–F8 from the twin (§8.6).

![PackML state model of the cell unit](img/packml_state_model.png)

## 1. Concept and alternatives

| Choice | Alternatives considered | Decision and reason |
|---|---|---|
| Runtime | ROS 2 + MoveIt 2; a PLC (IEC 61131-3) with a PC HMI; LinuxCNC | **Python 3.12 asyncio service** (plan.md 7.4). Every MCore device is a USB-CDC/USB-CAN peer of one PC (ADR-0014, plan 3.3); safety is in hardware (ELC-PWR, IOB HB1–HB8), so no PLC is needed for it. ROS 2 adds a middleware the cell does not need for one arm and five stations; its strengths (MoveIt planning, URDF) are covered here by the ARM-INT model, the twin and a small planner. |
| One code path real / sim | separate simulator program; mocks in tests | **Same drivers on simulated transports.** The IOB driver speaks ICD-06 JSON-lines to the FW-IO simulator binary over its stdin/stdout exactly as to the board over USB-CDC; the G-code client talks to a kinematic MCB simulator through a line loopback; the arm driver wraps a kinematic simulator with the ARM-INT API. A `SimClock` advances virtual time and steps every simulator together (§3.2). |
| Motion validation | OpenCascade BRepExtrema on STEP; trimesh; python-fcl; Coal (hpp-fcl) | **python-fcl on the units' GLB meshes**, made conservative by the tessellation deviation (§8). Benchmarked against BRepExtrema: conservative in 17/17 pairs, ≤ 0.37 mm from the exact B-rep distance, ~60× faster (`calcs/twin_benchmark.out.md`). |
| State model | home-grown states; ISA-88 procedural model only | **ISA-TR88.00.02 (PackML) base state model and modes** (owner direction 2026-12-15), §2.1. |
| API | gRPC; OPC UA server; MQTT | **REST + WebSocket (FastAPI)** (plan 7.4, ICD-06 §6.7); OPC UA names for the exposed state; an OPC UA endpoint is not in rev 1 (§2.2, Q3). |
| Scripting | embedded Python (RestrictedPython); Lua; Blockly | **MCore Sequence Language (MSL)**: a declarative line language parsed here, no interpreter (§6.3). Node graphs (React Flow) and JSON compile to the same step list. |

## 2. Industry design language (owner direction 2026-12-15)

The names below are the ones people from packaging lines, robot cells and machine shops already use. Sources are
listed in §2.6.

### 2.1 PackML (ISA-TR88.00.02-2022) state model and modes
The cell is one PackML **unit**. All 17 base states are implemented in `mcore_orc/packml.py` with the standard
commands (Reset, Start, Stop, Hold, Unhold, Suspend, Unsuspend, Abort, Clear) and State Complete (SC) for acting
states [S1–S3].

| PackML | MCore meaning |
|---|---|
| Stopped → Reset → **Resetting** → Idle | devices answered `hello`/schema check, faults listed, safety state read |
| Idle → Start → **Starting** → **Execute** | a run (recipe or sequence) was accepted after its dry run; Execute walks the steps |
| **Completing** → Complete | every station process finished; run record closed (Production only) |
| Hold → **Holding** → Held / Unhold | an operator pause, or **any refusal or device fault** (the step is retried after Unhold) |
| Suspend → **Suspending** → Suspended | an upstream/downstream starvation (cassette not loaded, waste full, SF-07); Production only |
| Stop → **Stopping** → Stopped | orderly end at a step boundary |
| Abort → **Aborting** → Aborted / Clear → **Clearing** → Stopped | abort to the safe state (§9.1); the hardware safety chain acts on its own, never through this |

**Modes** [S1, S4]: **Production** = guided (a workflow chosen from the recipes; states walked in order);
**Manual** = advanced (any action, move or sequence, still validated and interlocked); **Maintenance** = SYS-016
development mode (key switch + enabling device read from the IOB, arm ≤ 250 mm/s, no WET). As in the standard's
example modes, Manual and Maintenance have no Suspend and no Complete: a finished manual sequence goes Execute →
Stopping → Stopped. Modes change only in Stopped, Idle or Aborted.

**Deviations** (recorded per R33): (D1) Hold is also entered automatically on a step refusal; PackML leaves the
cause of Hold to the machine. (D2) "Development mode" (SYS-016, ADR-0019) is named Maintenance in the API, with
`development_mode: true` shown alongside (conflict C8). (D3) There is no machine-speed set point; the equivalent is
the arm speed class and, in simulation, the clock speed factor.

### 2.2 OPC UA naming; no OPC UA endpoint in rev 1
Exposed state uses OPC UA companion-spec names where one exists: OPC 40010-1 Robotics `MotionDeviceSystem`,
`MotionDevice`, `Axes/ActualPosition`, `PowerTrains`, `SafetyStates`, `Controllers` [S5]; OPC 40501-1 Machine Tools
`Monitoring`, `Production/ActiveProgram`, `Notification/Messages`, `Equipment/Tools` [S6]; OPC 30050 PackML
`UnitMode`, `UnitState` [S3]. The WebSocket state frame (§10.3) is a flat JSON with these meanings; an OPC UA server
would map 1:1 (`arm.joints_deg` → `MotionDevice/Axes/<n>/ParameterSet/ActualPosition`, `packml.state` →
`PackML/Status/StateCurrent`, `tools` → `Equipment/Tools`). **Rev 1 offers no OPC UA endpoint** (Q3): the only client
is the MCore app, a server adds a stack and a security surface on the cell PC, and the mapping above lets a later
`asyncua` gateway expose it without changing the engine.

### 2.3 Teach-pendant concepts
| Pendant concept [S7–S9] | MCore |
|---|---|
| World frame | bench frame (plan 3.1: origin front-left on the bench top, X right, Y back, Z up, mm) |
| Base frame | arm mount: base axis at bench (480, 400) on the 200 mm riser, yaw 90° (ARM-INT) |
| User frames | station frames: seat poses of `placements.yaml handoffs:`, PRS frame (ICD-08), wafer frame Fw (ICD-03 3.1) |
| Tool frame / TCP | fork: paddle origin Fp at the wafer centre on the pad tops (ICD-03 3.2); changer: interface T (ARM-ATC, 5° wedge); docking tools: T + 100 mm |
| Joint vs Cartesian jog | `move_joints` (PTP) and the Cartesian segments of every path (straight TCP lines, IK every 4 mm) |
| Motion types | PTP (joint) for free transits, linear for every approach / descent / retreat. Circular moves are not used in rev 1 |
| Blending: FINE vs CNT | every hand-off point is FINE (the arm stops: vacuum switching, interlock read-back); transit via points are FINE in rev 1 (simple and checkable); CNT blending is a build-stage option |
| Speed override | speed classes free 250 / corridor 20 / final 5 / dock 2 mm/s (ICD-03 3.4, ICD-02 2.9); development mode caps 250; simulation speed factor |
| Single step, dry run | Hold after a step (PackML Hold), `POST /plan` dry run of any step list with per-step results |
| Home / via positions | the park pose (ARM-INT-R06) is the cell's home and the via point of every free transit (§8.5) |

### 2.4 Offline programming and simulation tools
DELMIA Robotics and Machining, RoboDK, ABB RobotStudio, FANUC ROBOGUIDE and Siemens Process Simulate share a model
[S10–S14]: a **Product-Process-Resource (PPR)** tree, an **activities tree** of operations per resource, **task
sequencing**, **collision and reach checks** along the program, and **signal / IO monitoring** while the program
plays. SW-ORC maps them so SW-UI can show the same tree and players:

| OLP concept | SW-ORC |
|---|---|
| Product | wafer (id, slot, lot diameter, process state) and its job files (SW-CAM: scribe tiles, dispense dots, placement list, probe list) |
| Process / activities tree | recipe flow or compiled step list: each step one activity, tool changes as their own nodes (`couple_tool`, `dock_tool`, `undock_tool`) |
| Resource | the twin's units (placements.yaml) and the devices (arm, stages, stations, IOB) |
| Task sequencing | the scheduler (§6.2): wafer interleave under the one-hotplate rule |
| Collision / reach check | the twin: per step, per pair, per part (§8), `POST /plan` |
| Signal / IO monitoring, watch lists, breakpoints | IOB paths streamed on `/ws` events; breakpoints = Hold after a step id (`/command Hold` from the client when the step event arrives) |
| Simulation player | the same engine at clock speed 1…∞ streaming `/ws/state` (R34) |

### 2.5 CNC conventions (ISO 6983)
| ISO 6983 / machine shop [S15] | SW-ORC |
|---|---|
| Program (O-number), blocks (N) | recipe name + version; step index and id |
| Tool table (T, H/D offsets) | tool table: 5 tools, ICD-02 §2.7 ID codes, rack slots, working-point offsets (WP check, SW-VIS-R01) |
| Work offsets (G54…) | wafer frame from fiducial registration (SW-VIS-R03); per-tile coarse read-back offsets (R09) |
| Cycle start / feed hold / reset | PackML Start / Hold / Reset |
| Dry run, single block | `POST /plan`, Hold after each step |
| G-code itself | stays at the device level (FW-MOT, ICD-06 §6.2); SW-ORC never exposes raw G-code to the app |

### 2.6 Sources
[S1] ISA-TR88.00.02-2022 *Machine and Unit States: an implementation example of ISA-88.00.01*, isa.org/standard/isa-tr88-00-02 (contents: isa.org/getmedia/d185b772-9266-43a4-8f43-31b623c6eb23/tr_880002_toc.pdf).
[S2] Beckhoff SPT PackML reference (states, commands, modes): beckhoff-usa-community.github.io/SPT-Libraries/References/PackML.html.
[S3] OPC 30050 PackML companion specification, §4 PackML overview: reference.opcfoundation.org/specs/OPC-30050/4 (Suspended and Complete absent in maintenance mode).
[S4] Schneider Electric PackML library, operation modes: product-help.schneider-electric.com (Machine Expert, PackMLli).
[S5] OPC 40010-1 OPC UA for Robotics, MotionDeviceSystemType: reference.opcfoundation.org/specs/OPC-40010-1/7.1.
[S6] OPC 40501-1 OPC UA for Machine Tools: reference.opcfoundation.org/specs/OPC-40501-1.
[S7] FANUC Tech Transfer, termination types (FINE / CNT) and user frames: techtransfer.fanucamerica.com/tech-transfer/termination-types, …/introduction-to-user-frames.
[S8] ABB RAPID reference: zonedata (`fine`, `z10`), speeddata, tooldata, wobjdata (ABB 3HAC 050917).
[S9] RoboDK documentation, reference frames and tools: robodk.com/doc/en/Basic-Guide.html.
[S10] DELMIA Robotics: 3ds.com/products/delmia/industrial-engineering/robotics; Process & Resource Editor (PPR) datasheet: 3ds.com/fileadmin/PRODUCTS-SERVICES/DELMIA/PDF/DM-12871-Process-and-Resource-Editor-Datasheet_c03_01.pdf.
[S11] ABB RobotStudio: new.abb.com/products/robotics/software-and-digital/robotstudio.
[S12] FANUC ROBOGUIDE: fanucamerica.com/products/robots/robot-simulation-software-FANUC-ROBOGUIDE.
[S13] Siemens Process Simulate: plm.sw.siemens.com/en-US/tecnomatix/products/process-simulate-software/.
[S14] RoboDK offline programming and simulation: robodk.com/offline-programming.
[S15] ISO 6983-1:2009 *Automation systems and integration — Numerical control of machines — Program format and definitions of address words*: iso.org/standard/34608.html.
[S16] python-fcl 0.7 (FCL 0.7 bindings): pypi.org/project/python-fcl; FCL mesh distance traversal: docs.ros.org/en/api/fcl/html.

The OEM pendant manuals are paywalled or login-gated; the concepts used (frames, FINE/CNT, override) are the common
ones the public pages above describe.

## 3. Architecture

```mermaid
flowchart LR
  subgraph clients[Clients]
    UI[SW-UI desktop app / web] --- SCR[scripts]
  end
  subgraph orc[SW-ORC engine on the cell PC]
    API[api.py REST + WS, auth, control lock]
    ENG[engine.py PackML unit, runs, dry run]
    SCH[recipes_lib.py recipes, scheduler] --> ENG
    SEQ[sequences.py JSON / MSL / graph] --> ENG
    ACT[actions.py action catalogue] --> ENG
    ILK[interlocks.py read-back checks]
    TWN[twin/ geometry, fcl validator, planner]
    MOD[model.py wafers, tools, stations]
    REC[record.py SQLite + PNG]
    CLK[clock.py Real / Sim clock]
    API --> ENG
    ENG --> ILK & TWN & MOD & REC
  end
  subgraph dev[devices/ drivers]
    IOB[iob.py JSON-lines]:::d
    MCB[gcode.py MCB-A/B/C]:::d
    ARM[arm.py ARM-INT API]:::d
    TMB[tmb.py]:::d
    CAM[camera.py]:::d
  end
  ENG --> dev
  IOB -- USB-CDC or FW-IO sim stdin/stdout --> HW1[(ELC-IOB + FW-IO)]
  MCB -- USB-CDC or McbSim --> HW2[(MCB-A/B/C + FW-MOT)]
  ARM -- USB-CAN SDK or ArmSim --> HW3[(reBot B601-DM)]
  classDef d fill:#dbeafe,stroke:#1f2937
```

### 3.1 Modules (`02-design/orc/mcore_orc/`)
| Module | Responsibility | Req |
|---|---|---|
| `clock.py` | RealClock; SimClock virtual-time scheduler (actors, steppers, speed factor) | R34 |
| `devices/iob.py`, `jsonlines.py` | IOB driver, ICD-06 §6.3 transport (stream and loopback), deferred replies, read-back, FW-IO simulator launcher | R01, R26 |
| `devices/gcode.py` | ICD-06 §6.2 G-code client (ok/error/busy, `#T`, `!F`), MCB-A/B/C kinematic simulators | R01, R09 |
| `devices/arm.py`, `kinematics.py` | ARM-INT driver API, speed classes, park/hold; kinematic simulator; port of the ARM-INT URDF model + ATC wedge | R01, R27 |
| `devices/tmb.py`, `camera.py` | TMB JSON-lines driver + DUT simulator; camera frames and SW-VIS call simulator | R01 |
| `model.py` | wafer, tool and station state; ICD-02 ID decoding | R03, R20 |
| `interlocks.py` | 19 named checks, each with its source; read-back mandatory | R03, R08, R10–R14, R17, R22–R26 |
| `actions.py`, `poses.py` | the action catalogue (plan + run), hand-off and tool-change paths | R02, R08–R24 |
| `engine.py` | PackML unit, run walk, hold / abort / resume, dry run | R03, R04, R29, R31, R33 |
| `recipes_lib.py`, `sequences.py`, `schemas/` | recipe schema and loader, scheduler, JSON / MSL / graph compilers, upload checks | R02, R10, R13, R35, R36 |
| `twin/` | geometry from the CAD exports, python-fcl validator, RRT-Connect planner, STEP cache, stored transits | R27, R28 |
| `record.py`, `timeline.py` | SQLite run record, HTML report, Gantt timeline | R05 |
| `api.py`, `auth.py`, `cli.py` | REST + WS, login, roles, control lock, `mcore-orc` CLI | R06, R29–R32 |

### 3.2 One code path, two clocks
The engine and each station process wait only on `clock.sleep()`. `RealClock` sleeps wall time. `SimClock` keeps a
heap of sleepers and a ticker task that advances virtual time **only when every registered actor (the run, each
station process) is asleep**, in steps ≤ 0.5 s, stepping all simulators by the same dt; before every FW-IO `sim
advance` it sends a `ping`, as the FW-IO host watchdog trips after 2 s of silence (FW-IO-R04). With speed 1 it paces
to wall time; with speed ∞ a 75-minute TV-1 run takes about 2–3 minutes of wall time in CI. Station processes (coat,
soft bake, cure, wet) run in the background so the arm works on another wafer meanwhile; the next pick from a busy
station polls its process on the clock (never blocks on it, or virtual time would stop).

## 4. State machines (R03, R33)
* **Cell unit:** PackML, figure above (`img/packml_state_model.png`).
* **Wafer, tool and station** (`img/cell_state_machines.png`):

![Wafer, tool and station state machines](img/cell_state_machines.png)

```mermaid
stateDiagram-v2
  [*] --> Loaded
  Loaded --> Paddle: first pick (to WIO-PAL only, R13)
  Loaded --> EmptySlot: touch check, S5 empty (R16)
  Paddle --> WIO_PAL: place
  WIO_PAL --> Paddle: pick with the measured offset
  Paddle --> Seat: place at CTS / CUR / WET
  Seat --> Paddle: pick after the station process
  Paddle --> PRS: place (flat-critical only from WIO-PAL)
  PRS --> Paddle
  Paddle --> Done: place 3 mm short of the stops
```

Each transition is a step whose plan checks the model (one wafer per seat, through the paddle, routing), whose run
checks the interlocks of §7 with read-back, and whose arm paths pass the twin (§8) before anything moves.

## 5. Devices and simulators (R01)

| Device | Link (ICD-06 §6.1) | Driver | Simulator | What the simulator models / does not |
|---|---|---|---|---|
| IOB (ELC-IOB + FW-IO) | USB-CDC JSON-lines | `IobDriver` on `StreamJsonTransport` | **the FW-IO host simulator** (PR #74: the firmware core + plant models + HB1–HB8 emulation), started as a subprocess; same transport on its stdin/stdout | everything in FW-IO design §3: lids, shutter, spindles, heater plant, WET latches and drains, dock Hall, changer, FFU, safety inputs, read-back incl. "unavailable". Not modelled: wafer presence on the paddle (S5) and tool ID voltages: supplied by SW-ORC's plant model (`SimSensors`, conflict C11) |
| MCB-A fine stage | USB-CDC G-code | `GcodeClient` | `McbSim` X Y Z ±2/±2/±1.5 mm, M100/M101 | straight moves at F, M53/M50/M121/M122, `!F` on enable loss, soft-limit fault 30 |
| MCB-B coarse X, Y, θ | USB-CDC G-code | `GcodeClient` | `McbSim` ±25 mm, θ ±180°, encoder scatter σ 1.5 µm | M122 raw read-back for R09, M124 θ attach |
| MCB-C prealigner (WIO-PAL) | USB-CDC G-code | `GcodeClient` | `McbSim` A axis + `M130` scan result | `M130`/`M131` are this design's proposal for `align/run` (WIO-PAL Q9, design Q4) |
| TMB | USB-CDC JSON-lines | `TmbDriver` | `TmbSim`: ICD-06 TMB tree, DUT netlist | composite tests return value + pass/fail against limits |
| Arm (reBot B601-DM) | USB-CAN (vendor SDK) | `ArmDriver`: ICD-06 §6.5 / ARM-INT §7 API | `ArmSim`: joint-path integrator; ARM-INT URDF FK/IK | speed classes, `parked`, hold, stop; not dynamics (ARM-INT sim.py at build) |
| Cameras ×3 | USB3 vendor SDK | `CameraSim` frames (PNG) | synthetic fiducial cross | SW-VIS calls answered by `VisionSim` with the SW-VIS noise figures |

Devices are opened by serial number (`/dev/mcore/<role>`, ICD-06 §6.1) in 04-build; the real-cell factory
`Cell.real()` is the one 04-build task left for the drivers (Q9).

## 6. Recipes, sequences and the scheduler

### 6.1 Recipes (R02)
YAML, versioned (`name`, `version` semver, `status draft|frozen`, `signed_by` for PRC-RCP-R06), with an optional
`start` list (once per run) and the per-wafer `flow`. Each step: `id`, `action`, `args`, `segment`, `pre`
(interlock names checked before the step) and `post` (checked after). Validated against
`schemas/recipe.schema.json` and then each step against its action's JSON Schema; errors carry the field path
(`flow[3].args.station`). The SHA-256 of the YAML text goes into the run record. Shipped: `tv1.yaml` (plan 3.2 full
flow, 37 steps per wafer) and `e2e-smoke.yaml` (WIO → PAL → CTS → CUR → PAL → PRS → WET → back).

**PRC-RCP process values (PM review 2026-12-21, PRC-RCP `03-review/review.md`; [MCORE-276](https://plane.raybello.com/voltpak/browse/MCORE-276/)).**
* **Q7 scribe force.** `tv1.yaml` 0.2.0 scribes at **3.6 mN** (was 20 mN), and so does the `scribe` default
  (`actions.SCRIBE_FORCE_MN`). Source: PRC-RCP calcs C, R 2 µm tip, 1.25 × the clear force at 0.4 GPa resist
  hardness; window 3.1–4.6 mN (`process-windows.yaml`). 20 mN lay outside the resist window and above the Au plough
  onset of 4.0–11.6 mN (Au 0.3–1.5 GPa); the margin to the lowest onset is 4.0 / 3.6 = 1.11. DOE D3 confirms it.
* **Q8 Au etch.** `tv1.yaml` etches Au for **133 s** (was 60 s), and so does the `wet_process` default. Source:
  PRC-RCP calcs D: 200 nm Au clears in 71 s at 2.8 nm/s; 133 s covers the 70 % rate case with 30 % over-etch
  (window 80–185 s) until DOE D4. Cr stays **30 s** (`cr_etch_s`, calcs D Cr 1020 at 1.3 nm/s, WET-BNC 4.3). Before,
  Cr ran for `etch_s / 2`, which at 133 s would have been 66.5 s. TV-1's WET step is 73 s longer (456 → 529 s estimate).
* **Q12 action arguments.** The arguments and top-level fields of PRC-RCP design §8 are added. Defaults are the values
  SW-ORC commanded before: each default reproduces the old command exactly (`tests/test_recipe_process_args.py`).
  The exceptions are Q7 and Q8, whose defaults are the PRC-RCP values.

  | action | new arguments (default) | source of the default / limit |
  |---|---|---|
  | `coat` | `dispense_ml` (2.0), `spread_rpm` (500), `spread_s` (5), `ebr_ml` (0.5) | CTS-SPN design 4.2; CTS-SPN-R04 1–3 ml |
  | `hotplate` | `offset_c` (calibration file) | PRC-RCP-R07; setpoint ≤ 195 °C refused at plan and run (R11) |
  | `scribe` | `speed_mm_s` (1.0) | the feed SW-ORC used; PRS-T1S-R02 ≤ 5 mm/s |
  | `wet_process` | `au_etch_s` (133, alias `etch_s`), `cr_etch_s` (30), `au_ml`, `cr_ml` (4), `strip_s` (60), `strip_puddles` (2), `ipa_ml` (4) | WET-BNC design 4.3; `ipa_ml` ≤ 4 ml = one 3500 ms FW-IO solvent pulse (WET-BNC-R14) |
  | `dispense` | `pulse_ms` (500), `pressure_bar` (recorded only) | the dwell SW-ORC used; the IR1000 regulator is set by hand (PRS-T3D), so SW-ORC records the pressure but does not command it |

  Volumes become valve pulses through `config/process_cal.yaml` (`status: model`). Its rates are the old pulses over the
  unit design volumes (V9 2.0 ml / 300 ms, V10 0.5 ml / 200 ms, IOD and OX 4 ml / 1000 ms, ACE 3 ml / 3000 ms, IPA
  4 ml / 3500 ms). Gravimetric calibration in 05 replaces them (CTS-SPN-R04 T). The recipe schema gains
  `signed_date`, `data`, `spc` and `materials` (R06, R13).
  *UNVERIFIED:* the dispense pulse is still the SW-ORC placeholder `M3 T1 S1` on MCB-A plus a dwell. PRS-T3D switches
  V2 on the ELC-IOB (`M.DOLS.04`); the command mapping is 04-build work.
* **Q15 plate offsets.** Kept at 2.1 / 2.6 K until DOE D8 (CUR-HOT calcs 2.17 / 2.7 K). They now live in
  `config/process_cal.yaml` `hotplate_offset_k`, which `hotplate` reads (`offset_c` overrides it). D8 writes the
  measured values there.
* `e2e-smoke.yaml` keeps its explicit `etch_s: 60`. It is a flow smoke test, not a process recipe.

### 6.2 Scheduler and the one-hotplate rule (R10, R13)
`schedule(recipe, slots)` expands the flow per wafer. With `pipeline.interleave`, wafer N+1's front segment (load,
prealign, PRS fiducial scan, coat, soft bake, then park back in its own slot) runs after wafer N reaches the WET
station; then wafer N's back half (inspect, dispense, place, **cure**) and wafer N+1's middle (scribe, WET), and so
on. So the **soft bake of wafer N+1 always precedes the cure of wafer N**: the plate goes 115 → 150 °C (2.9 min)
instead of cure → soft bake (11.4 min, CUR-HOT calcs T6). `check_one_hotplate()` proves it on every schedule; a
test swaps the two and expects the refusal. Every wafer's first pick goes to WIO-PAL, and every flat-critical PRS
visit comes straight from WIO-PAL (after the coat and bake: CTS → CUR → WIO-PAL → PRS, R12/R13). Hotplate set points
are recipe temperature + the PRC-RCP-R07 offset (2.1 K soft bake, 2.6 K cure, model values until 05 calibrates
them).

![TV-1, two wafers: the soft bake of W02 runs before the cure of W01](img/gantt_tv1_2wafers.png)

### 6.3 Sequences: JSON, MSL script, node graph (R35, R36)
All three compile to one validated step list, which then goes through the dry run (§10.2):
* **JSON** (`schemas/sequence.schema.json`).
* **MSL** (MCore Sequence Language): one action per line, `key=value` arguments (numbers, booleans, identifiers,
  quoted strings, flat lists), `repeat n { … }` with 1 ≤ n ≤ 100 and nesting ≤ 4, `#` comments, ≤ 10 000 compiled
  steps. It is parsed by a ~70-line tokenizer: **no `eval`, no Python, no shell, no imports**; anything that is not
  an action name or a key=value pair is a syntax error with the line number. Nothing uploaded is executed outside
  this engine (R35).
* **Node graph** (React Flow export, `schemas/graph.schema.json`): one `start` node, acyclic, one outgoing edge per
  node in rev 1 (no branches), every node connected; `data.action`/`data.args` per node.
* **Uploads**: allow-list `.json .msl .yaml .yml`, ≤ 1 MiB, UTF-8 text without NUL, then the schema.

## 7. Interlocks, safety integration and read-back (R03, R08, R11–R14, R17, R22–R26)

Every check reads its hardware in the same call as the step (no cached state), and a value of `"unavailable"`, a
missing key or a device that does not answer is a refusal `ORC_READBACK`, never a pass (R26; the FW-IO simulator
proves it with `readback_valid = false`, test `test_readback_unavailable_is_a_fault`). These checks come in addition
to the hardware barriers; none of them is a barrier, and no API, mode or script can switch a barrier off.

| Check | Reads | Refuses when | Source |
|---|---|---|---|
| `safety_ok` | `safety/inputs` | MAIN, ARM STOP, either e-stop off, or state ≠ ok | R25, ICD-09 §9.6 |
| `readback_ok` | `hw/readback` | any HB bit unavailable; HB8 WD_OK false | R26, FW-IO §5 |
| `arm_parked` | arm state | not within 0.5° of park or moving | ARM-INT-R06 |
| `coater_slow` | `spin/0/state` | CTS > 1000 rpm during a PRS fine step | R12 |
| `cur_lid_closed` | `heater/1/lid` | not `closed` during a WIO move | R14 |
| `air_ok` | `ain/2/kpa` (S2) | < 400 kPa: arm stays out of CUR (threshold Q8) | R10 |
| `carrier_ok` | `din/wio_carrier_seated`, `din/wio_bar_parked` | either false | R17 |
| `cts_ready` | `spin/0/lid`, `spin/0/state.zero_hw` | lid not open or spindle not at zero (HB2) | R22 |
| `wet_ready` | `wet/0/lid`, `wet/shutter`, `airflow`, `wet_permit` | lid/shutter not open, extraction not proven, Maintenance mode | R11, R22, R23 |
| `wet_closed_for_dispense` | `wet/shutter` | shutter not closed | R11 |
| `dock_empty` | `dock/state`, dock ID voltage | not EMPTY or an ID present | R08 |
| `paddle_vacuum` | S5 (`ain/5/kpa`) | > −50 kPa after a pick | ICD-03 3.2 |
| `cur_pick_cool` | `heater/1/state` | plate > 60 °C for a cured pick | CUR-HOT-R04 |
| `cur_lid_open` | `heater/1/lid` | not open at a CUR hand-off | ICD-03 3.4 |
| `not_maintenance`, `di_checked`, `flat_aligned` | mode, run flags, model | chemistry in development mode; no DI check this run; PRS fine step without a wafer straight from WIO-PAL | R23, R13 |

**Sequences that the engine owns:**
* **WET hand-off (R11; PM review round 1, Q11, F5, F7):** the shutter is open only while it must be. FW-IO keeps its
  20 s auto-close.
  1. The free transit to the WET entry pose is planned whole and split at the **shutter band** (x 285–304 grown by
     10 mm, and the closed shutter's y/z extent + 10 mm; `config/twin.yaml shutter_band`): the arm stops at the last
     sample where arm, fork and wafer are all outside it (**staging pose**); the stretch up to it is re-checked with the
     shutter closed.
  2. Only then: FFU high, shutter open (deferred until `shutter_open`), `wet_ready`.
  3. The rest of the transit, the WET-BNC path (straight entry and exit through the opening at 100 mm/s, the
     designed corridor and final speeds inside), and the exit along the transit toward park up to the first sample
     after which arm, fork and wafer stay outside the band (**exit staging pose**); the exit leg is planned before the
     shutter opens.
  4. Shutter close at the exit staging pose, `shutter_closed` read back, FFU normal, then on to park.
  5. The **window** (shutter-open command → closed read-back) is recorded per hand-off (`shutter_window_s`, event
     `wet_window`). A **15 s guard**: before every in-band move (and before a retry such as a vacuum retry) the engine
     checks elapsed + the planned time to finish; if that passes 15 s it retracts along the executed path to the
     staging pose, closes the shutter and refuses the step (`ORC_WET_WINDOW`). An auto-close during a hand-off would
     raise `ORC_SHUTTER_AUTOCLOSED` (never seen in simulation).
  A pre-entry pose **on the entry line** at Z_s + 25 outside the band is not reachable: with the ARM-INT fork
  allocation the IK along that line has one branch, and from ≈ 158 mm out link4 comes within 20 mm of the PRS-MFR
  bridge column (contact from ≈ 168 mm; the band needs ≈ 174 mm); every pose 175–200 mm out at headings ±40° and
  0–60 mm higher hits the PRS (twin). The staging pose on the planned transit meets the same rule (outside the band
  with the shutter closed) off the line. Measured in simulation: 12.40 s (place) and 12.42 s (pick) for every WET hand-off of e2e-smoke and TV-1 with 1 and 2 wafers (max 12.42 s; planned in-band motion 11.3 s + 2 × 0.5 s shutter strokes): 0.4 s over the 12 s target, 2.6 s under the 15 s guard, 7.6 s inside the 20 s auto-close.
* **Daily proof test (R11):** fan off 10 s, `airflow` and `wet_permit` must drop, fan on, 31 s for the hardware
  on-delay; refused run start if it fails.
* **Docking (R08, R19):** rack: latched descent, last 2 mm at 2 mm/s, OPEN only with PRESENT; dock: side slide-in
  (Fz x −34, +X 34 at 4.5 mm, drop 4.5), OPEN only on SEATED (else 1 s, abort and lift), rails on only on SEATED, ID
  check (ARM_E07), WP check after every docking, θ attach (`M124 S1`) only with the nozzle identified, LOCK + ID +
  3° rock + 5 mm tilted lift + ≥ 30 mm vertical at pick-up; straight lifts are never planned.
* **Door request (R25):** the engine holds, the arm parks (≤ 20 s), then drops the ARM OFF request; a guard unlock
  is asked only with `arm_power` false (the IOB refuses otherwise, K5 NC contacts are the barrier). Wired in 04-build
  with the ELC-PWR inputs (the simulator has them; Q9).

**Gates in the arm driver, every move, every mode** (`devices/arm.py`; every motion passes `ArmDriver.move_path`).

* **Roof detector keep-out, ARM_E05 ([MCORE-168](https://plane.raybello.com/voltpak/browse/MCORE-168/)).**
  - *The problem.* The SF-13 B13 smoke detector (Ø110 × 55 at bench (850, 330)) and the B18 heat detector (Ø85 × 45
    at (725, 485)) hang under the roof, z 739–794 above the deck (ELC-PWR `pwr_params.py` DET, DET2, after the MCORE-257
    mirror). In free jog (development mode, 250 mm/s) the arm can reach both: ELC-PWR calc N found the flange can,
    and the twin search below found the elbow (link4) gets there first. The roof keep-out (30 mm to the roof
    underside) does not cover a body hanging 45–55 mm below it.
  - *The boxes.* Each box is the detector cylinder's bounding box + **30 mm** on every side (ICD-09 §9.7): B13 x 765–935,
    y 245–415, z 894.98–1009.98; B18 x 652.5–797.5, y 412.5–557.5, z 904.98–1009.98 (bench mm). They are defined once,
    in `config/twin.yaml` `keepout:`, and `tests/test_keepout.py` checks them against `pwr_params.py` and the ELC-PWR
    CAD (≥ 29 mm on every side).
  - *Layer 1, the driver.* `twin/keepout.py` `KeepOut.check_path` walks the joint path from the measured joints. No
    point of any arm body moves more than 4 mm between two samples: each step is bounded by Σ|Δq| × 1341 mm, where
    1341 mm bounds every body point's lever. At every sample it tests every body against every box grown by
    the body's mesh deviation + 2 mm: the link check hulls, the changer or docking tool, the ARM-WEE fork, the tines
    and the wafer (always counted with the fork). Any contact refuses the whole move with **ARM_E05**, and the arm
    does not start. A point stays within 2 mm of a passing sample, so between two passing samples no body enters the
    box. The 30 mm detector margin is therefore kept in full; the 2 mm and the deviation are added on top of it.
    The walk is adaptive, with the same guarantee: a segment whose two ends both keep more than half its swept
    length from every grown box is clear, since every point of it lies within that distance of one end. The gap
    used is the bounding-box gap, a lower bound. Any other segment is halved down to the 4 mm step. Park → hub takes
    28 ms instead of 0.42 s, so the gate does not stall the control loop (MCORE-248).
  - *Layer 2, the twin.* The boxes are static bodies of group `KEEPOUT` with rule 0 mm: touching one is red. Plans,
    dry runs and the engine's motion check refuse such a path. That includes `POST /manual/jog` (`move_joints`).
    The detectors themselves keep their 20 mm ELC rule.
  - *Native checker fix found by the rule-0 boxes.* The native path check skipped a contact sample as "already
    recorded this deep" when the pair's recorded row was a near miss that rounds to 0.00 mm but is not a contact
    (status ok). The pruned and unpruned runs then disagreed (`twin-native/tests/test_safety.py`
    `test_early_exit_never_changes_a_result`). Now it skips only when that row is already red; the pose-level skip
    needs a value below 0. The Python checker never had this skip. The change can only report more contacts.
  - *What it found.* One stored wafer leg (CUR-HOT exit → wafer hub) took link4 into the B18 box: it passed within
    30 mm of the heat detector, although it kept the 20 mm ELC rule. It is re-planned (§8.5). Every taught hand-off
    and tool path, park and both hubs clear the boxes. Park keeps 232 mm to the B13 box and 136 mm to the B18 box.
  - *Tests* (`tests/test_keepout.py`). A free jog toward each detector, in development mode, is refused before the
    arm moves. Jogging in 1° steps toward each detector, every accepted step leaves the arm outside the box, and the
    refusal comes with the last accepted pose 2.6 mm (B13) and 2.3 mm (B18) outside the box. A pose inside a box is red in the twin.
* **Holding torque at park ([MCORE-250](https://plane.raybello.com/voltpak/browse/MCORE-250/); ARM-INT calcs L,
  review.md item 32).**
  - *Why.* Seated on the cradle columns, the arm and the columns share a sideways mode of **≥ 23 Hz** (a lower bound).
    That is close to a likely position-loop bandwidth (UNVERIFIED), so servo holding could excite it. The cradle
    carries every joint at park: the ARM-INT LP residual is 0.000 N·m. Unpowered on the seat, the arm moves
    ≤ 0.11° (ARM-INT R06).
  - *When the torque drops.* `release_on_cradle()` runs at the end of every move. It disables the servos only if every
    condition holds: the rule is on; the arm is parked (all joints within 0.5° of park, speed 0); it is not held for
    a PRS fine step (ARM-INT-R06 asks for torque-held there); it has no fault and was not stopped; and the ELC-IOB
    seat input `din/arm_park_seated` reads true (ICD-06, ICD-09 §9.5, MCORE-245). An unreadable input keeps the torque.
  - *When it comes back.* Before any move, and before a PRS hold, `restore_torque()` re-enables the servos with the
    command set to the measured joints, so there is no step to an old setpoint. It holds for **1.0 s** (`LEAD_IN_S`)
    and then checks that the arm is still parked, moved ≤ **0.1°** during the hold (2.5 × the ±0.04° repeatability),
    and has no fault. Anything else refuses with **ARM_E08**, and the arm stays on the cradle. This is the
    SW-ORC-R37 power-restore rule: hold position first.
  - *Safety.* Torque-off at park is not a safety function, and nothing in the safety chain depends on it. E-stop,
    ARM STOP (Cat 1), K5 and the guard locks are hardware and behave exactly as before. The keep-out gate runs
    first, and a refused move leaves the servos off. A Cat 1 stop with the servos off has nothing to decelerate,
    so K5 opens on a seated arm, the same end state as before.
  - *The drive (UNVERIFIED), and the safe default.* The B601-DM has no brakes (ADR-0019: Seeed BOM DM4310 × 4,
    DM4340P × 3; Damiao catalogue and the DM-J4340P-2EC manual list no brake). Seeed documents a slow return to a
    rest pose before disabling. The repo has no vendor statement on what the drives do at servo disable: coast,
    brake dynamically or fault. It also has none on whether re-enable steps to the last setpoint. The shipped
    config therefore **holds torque** (`config/arm.yaml` `park_torque.off_when_seated: false`). The simulator and
    the tests run the rule switched on.
  - *Bench check B-250 (requested on MCORE-250).* On the seated arm:
    1. Log all six encoders for 10 s with the torque on.
    2. Disable the servos through the rebot_driver and log 60 s: every joint ≤ 0.11°, no drive fault. Record what
       the drive does (coast, damping current) and the phase currents.
    3. Re-enable with the command set to the measured joints and log 1 s: ≤ 0.1° per joint, following error inside
       the driver limit, no fault.
    4. Press the e-stop with the servos off, then reset: the arm is still seated, and the restore succeeds after the
       reset.
    5. ARM-INT 05 tap test, torque on and off: the seated mode frequency (≥ 23 Hz predicted) and its damping.

    Only then set `off_when_seated: true`.
  - *Tests* (`tests/test_park_torque.py`).
    - The default holds torque.
    - The torque drops only when parked, seated and confirmed; it stays on when the input is false or unreadable, when
      the arm is held for a PRS fine step, and when there is a fault.
    - Unparking re-enables the servos and holds before moving. A drift beyond the tolerance, or a jump at re-enable,
      refuses with ARM_E08.
    - Stop and keep-out behave the same with the torque off.
    - The simulated cell reads the seat input from the FW-IO simulator.
* **Speed-class clamp on every arm timing ([MCORE-261](https://plane.raybello.com/voltpak/browse/MCORE-261/),
  PM-approved 2026-12-24; slow-zone joint cap enforced 2026-12-27).** The arm timing (§8.11: "classic" today, a trained
  speed controller later) decides only how long each segment of a validated path takes. Whatever a timing returns,
  `timing.segment_durations` raises every segment to at least its classic duration, i.e. TCP length / the segment's
  speed-class cap (ICD-03 §3.4: `free` 250, `opening` 100, `slow_zone` 100, `corridor` 20, `final` 5, `dock` 2 mm/s)
  and largest joint angle / its joint-speed cap (`SLOW_ZONE_V_RAD_S` = **0.12 rad/s** = 6.88°/s on `SLOW_ZONE_CLASSES`
  = `lead-in`, `slow_zone`, `corridor`, `final`, `dock`; `JOINT_SPEED_DEG_S` = 60°/s on `free` and `opening`).
    - So no timing can move the TCP faster than its cap or a joint faster than its joint-speed cap.
    - A duration that is not finite or not positive, or the wrong number of durations, refuses the move
      (`TimingError`).
    - The clamp sits in the arm driver path (`timing.segment_durations`, `ArmSim.plan`, `ArmDriver.move_path`,
      `ArmDriver.estimate_s`), not in the timing, so it holds on both simulated and real backends in every mode. The
      twin check of every move and the keep-outs run before it, unchanged: a timing changes when the arm is on the
      validated path, never the path.
    - **Class split (`slow_zone` vs WET `opening`, MCORE-261 2026-12-27):** transit slow zones (`Cell.move_transit`:
      park cradle `ARM-INT-P09` and the flange tool's own rack slot) use their own speed class `slow_zone` (100 mm/s
      TCP, 0.12 rad/s joint cap) after a 1.0 s `lead-in` rest both on zone entry (`free -> slow_zone`) and on
      departure from rest inside a slow zone (`s = 0`). WET shutter `opening` stays at 100 mm/s / 60°/s and is
      checked in `Cell.validate_plan` against the full `20-100 mm/s` DR variation table (passing by **+1.06 to
      +1.40 mm**, 0 violations), keeping the WET shutter window at **10.74 s** (pick, `band_plan_s` 9.63 s) and
      **10.80 s** (place, `band_plan_s` 9.70 s) inside the 12 s target, 15 s guard and 20 s FW-IO auto-close (capping
      `opening` at 0.12 rad/s pushed `band_plan_s` to 19.7 s / 19.6 s and triggered `ORC_WET_WINDOW`).
    - The cap in development mode (250 mm/s, SYS-016) and every hardware stop (E-stop, ARM STOP, K5) are unchanged.
    - Tests (`tests/test_timing_perf.py`, `tests/test_slow_zone.py`): a policy stub asking for 10× speed runs at
      classic durations with TCP ≤ speed cap and joint speed ≤ 0.12 rad/s in `SLOW_ZONE_CLASSES`; `ArmDriver.move_path`
      enforces 0.12 rad/s even against a legacy 2-arg backend; `Cell.move_transit` emits the 1.0 s `lead-in` on both
      park departure (`s = 0`) and entry; WET `opening` is asserted to hold positive margin under the 20–100 mm/s table.

## 8. Digital twin and motion validation (R27, R28)

### 8.1 Geometry
`twin/geometry.py` reads exactly what `tools/assemble_cell.py` reads: `00-program/units.yaml`,
`00-program/layout/placements.yaml` (frames, positions, rotations, excludes, envelopes) and each unit's
`02-design/cad/export/<UNIT>.glb` (glTF metres Y-up converted back to bench millimetres Z-up). Units that still map
a STEP (the PRS units, pre-ADR-0018) come from `twin/data/step_cache.npz` (0.58 MB, 89 122 triangles at 0.3 mm,
made by `calcs/twin_cache.py` with the shared renderer, with a hash of the STEP files: a stale cache is reported).
Units without CAD are their envelope boxes. Part names are kept, so every result names the part. Moving station
parts are articulations (`config/twin.yaml`): CTS lid +55 mm, WET lid +65 mm, CUR lid 85° about its −X hinge at
deck z 156.9, WET-EXH shutter. Parked tools are drawn only where the cell model has them (fork on the flange → no
ARM-WEE in the rack; dock EMPTY → no PRS-T1S).

### 8.2 Moving bodies
Arm links: convex hull of the ARM-INT collision points grown by the voxel radius (fast stage), refined by the union
of circumscribed spheres at the ARM-INT points (the same point model ARM-INT and the station path checks used) when
the hull is below its rule. Changer: Ø60 cylinder on the 5° wedge axis (ARM-ATC). Fork: **the ARM-WEE fork as designed** (every part of its export: neck M01, paddle M02, pads, film, fittings, tube,
screws, ATC-TP plate), tessellated from the export STEP at 0.1 mm (`calcs/fork_cache.py` → `twin/data/fork_cache.npz`,
hash-checked against the STEP) and placed in the flange frame by `kinematics.fork_fm_to_flange()` (Fm → flange; equal
to ARM-WEE `wee_params.fp_from_fm()` to 1e-14, `tests/test_fork_geometry.py`); its 0.1 mm bound is subtracted from
every distance (finding F3, Q5, [MCORE-38](https://plane.raybello.com/voltpak/browse/MCORE-38/); it replaces the ARM-INT neck/root points, r 4 mm). ICD-03 tines (x ±43…53,
y −44…+28, 3 mm) stay as the ICD envelope; the wafer as a circumscribed Ø100 prism
with the SEMI flat at 47.29 mm.

### 8.3 Rules and results
Pair rules (ICD-03 §3.4 path rule, ARM-INT-R02, WET-BNC / CTS-SPN pair classes): arm and tool 20 mm to other
stations, 10 mm to their own station, 30 mm to the enclosure inner faces, 10 mm to the deck, joint margin ≥ 10°
(planning enforces an additional `Twin.JOINT_PLAN_MARGIN_DEG = 1.0°` tracking buffer → ≥ 11.0° during planning,
`PLAN_RULES_VERSION = "5"`, PM-approved 2026-12-29 on [MCORE-268](https://plane.raybello.com/voltpak/browse/MCORE-268/),
sized at 2.25× the 0.4439° worst joint-margin drop and 1.78× the 0.5610° worst per-joint tracking error measured across
20,198 Phase 6 PhysX episodes while keeping the runtime 10.0° rule unchanged),
fork/wafer ≥ 3 mm to the station it serves, ≥ 10 mm to a raised overhead lid, 2 mm under the PRS dock bar (ICD-03
3.2). Designed fits are excluded only where the unit designs exclude them (the wafer on its seat parts; a tool in
its cradle or dock; the fork as below). A distance below the rule is **amber**, a contact **red**; either refuses the
move in every mode. Paths are sampled in straight TCP steps ≤ 4 mm and ≤ 1° per joint (ICD-03 path rule).
The detector keep-out boxes (§7, MCORE-168) are static bodies of group `KEEPOUT` at rule 0 mm.

**Every hand-off approach, release and retreat is checked along its whole path ([MCORE-150](https://plane.raybello.com/voltpak/browse/MCORE-150/), found by CTS-SPN [MCORE-38](https://plane.raybello.com/voltpak/browse/MCORE-38/)).**
* **How the legs are built.** `poses.wafer_path` and `tool_path` build every Cartesian segment (approach, entry,
  release, retreat, lift) as a straight TCP line, with continuous IK at every ≤ 4 mm.
* **How they are checked.** `Cell.validate_plan` gives every segment, with all its points, to `Twin.check_path`. That
  splits it again to ≤ 4 mm of TCP and ≤ 1° per joint, and checks every sample against every rule.
* **When.** The engine runs this check for every motion of every step, in every mode, before it moves.
* **So.** No hand-off leg is judged by its end points alone.
* **Tests** (`tests/test_handoff_path_check.py`).
  - The CTS coater case from the item, in a twin scene that holds only the ARM-INT allocation's WET sub-enclosure box
    (x ≤ 300, y 550–850, z 0–400 above the deck). The ARM-INT allocation (510, 775, 120), heading 70.4°, A 40, straight
    130 mm retreat, clears the box by 31.3 and 20.3 mm at the two retreat end points, so an end-point check passes
    it. The whole-path check finds **contact (red)** mid-retreat, around 70 mm into it, where link3 and link4 touch the box.
    ARM-INT's point model gave 8.4 mm into it.
  - The coater as designed then (535, 728, 125), heading 68°, A 20, 60 mm retreat turned 4°, then lift, with the
    WET wall at x ≤ 285: **≥ 20.3 mm** to the wall on every segment (rule 20; CTS-SPN measured 20.5 mm).
  - Every hand-off and tool segment is sampled at ≤ 4 mm (to within 0.05 mm of IK tolerance) and ≤ 1°.
  - `validate_plan` hands every segment of the CTS place plan to the whole-path check.
* **Note.** On today's vendor meshes, both historical poses also self-collide (base_link to link5 / link6) on the
  retreat; the point model had no such check. The coater has since moved (layout E, ADR-0023), so this is a record,
  not a cell path.

**The seat-contact excuse is the wafer's, not the paddle's (2026-12-22, [MCORE-266](https://plane.raybello.com/voltpak/browse/MCORE-266/), ADR-0025).**
* **The gap.** A fork (neck, tines) contact whose triangles were all seat faces was excused like the wafer's. So the
  CUR 72° check put the fork 0.97 mm into the M02 hotplate tine channels, and the twin passed it.
* **The rule now** (`validator.fork_seat_faces`, `Static.seat` level 2 in the native core):
  - the wafer on its seat parts: excused, at every station;
  - the fork on a fork-seat face: excused. These are every seat face of its own rack cradle (ARM-RCK slot 5, the
    rck_lift_check fit), and a wafer modelled in a station's CAD (the PRS-CHK "WAFER" stand-in: the paddle under the
    wafer it carries);
  - the fork against any other seat part (hotplate, chucks, pins, guides, shelves, nests): **rule 0**. A contact is
    red. In plan mode the need is 0 + 0.5 + D_slow (fork-tines 1.16 mm, fork-neck 1.20 mm).
* **Tests.** `tests/test_seat_rule.py` pushes the fork 0.5 mm into each station's wafer-seat parts (red; all 7 cases
  fail under the old rule). `twin-native/tests/test_seat_rule_parity.py` checks the same poses, every hand-off and the
  slot-5 cradle against the native checker.
* **Re-check** (`twin-native/bench/seat_rule_check.py`, `.md`):
  - every station hand-off, main's teach and this branch's, passes the base rules;
  - the fork clears its seat parts by ≥ 1.2 mm everywhere but CUR-HOT: 0.52 mm to the M02 channel walls (the twin's
    bound), 0.68 mm short;
  - the branch's earlier CUR approach −4 mm put the fork 0.97 mm into the channel and is withdrawn.

**Every reported distance is a lower bound of the exact one (2026-12-22, [MCORE-266](https://plane.raybello.com/voltpak/browse/MCORE-266/)).**
* **Bound rows.** The far-field rows (the box gap beyond rule + 25 mm; for self pairs the box gap and the convex-hull row)
  were reported raw, without the tessellation deviations the exact value subtracts (link6 to the ARM-INT P01 riser
  plate: 38.22 reported, 37.84 exact). They are now reported less both deviations, in `validator._check_pose`,
  `selfcol.SelfCheck._check` and the native pose and path checks.
  - Verdicts could not change: these rows only exist far beyond the rule.
  - The plan-clearance margin and the path pruning memo read the value.
  - Main re-checked: 62 stored legs and every hand-off and tool plan, 195 items, no verdict changed.
* **Link deviations (L1a).** A link's `dev` / `cdev` is the rigorous one-sided Hausdorff bound from the full-resolution
  vendor mesh to the decimated / coarse mesh (`calcs/arm_link_hausdorff.py`; the per-triangle vertex maximum plus the
  longest edge / √3, subdivided to 0.02 mm). The sampled maximum it replaces (20 000 points) was below the true value:
  link2 2.492 vs 2.626, base_link 0.968 vs 1.360.
* **Exact refinement (L1b).** An exact link distance below `selfcol.REFINE_MM` (30 mm) on the decimated mesh less that
  bound is re-measured on the full-resolution vendor mesh, deviation 0, for link to static (`Twin._vendor_distance`,
  `link_value`, the cradle floors) and self pairs. Python and native are identical.
  - The full meshes come from the fetched vendor cache (`calcs/arm_selfcol_cache.py`, pinned SHA, not committed) or
    `MCORE_VENDOR_MESHES`. Without them the decimated mesh and its bound decide, which is conservative.
  - The vendor mesh is taken as the nominal part. The arm's manufacturing tolerance sits in the tracking and
    repeatability terms (D, ICD-03 ±0.2 mm), not in the mesh.
* **Plan-mode refinement.** A link-to-static pair below rule + need on its check-hull bound is re-measured with
  `link_value`, its minimum over all the samples, before it counts as a miss (`Twin._refine_link_pairs`).
* **Tests:**
  - `tests/test_bounds_conservative.py`: 300 random poses, every link, tool and self row ≤ its exact value; it fails
    on the old code.
  - `tests/test_plan_link_refine.py`.
  - `twin-native/tests/test_seat_rule_parity.py`.

**Self pairs in plan mode (coordinator 2026-12-22, [MCORE-266](https://plane.raybello.com/voltpak/browse/MCORE-266/)).**
* **Near pairs are contact only.** The near pairs are links i and i+2, joined through one joint: base_link–link2,
  link1–link3, link2–link4, link3–link5, link4–link6 (`selfcol.NEAR_PAIRS`, explicit; the native index rule gives the
  same five).
  - They keep rule 0, with no plan margin and no tracking D.
  - On the real arm the joint limits keep them apart, not clearance. Their closest approach is structural, set by
    the two joints between the links (certificate below).
  - The first-order lever overstates their displacement near the joint axis.
* **The joint-limit guard holds them.** Every pose, planned or checked, keeps ≥ 10° from the URDF (vendor) joint limits
  (`rules.joint_margin_deg`, Python and native with parity). The largest measured tracking error under drive mode (c)
  is 0.160 / 0.175 / 0.143 / 0.180 / 0.153 / 0.165° for J1–J6 (`calcs/self_pair_lever.json`).
* **The near pairs are proven by a static certificate, not by the interval proof (coordinator 2026-12-23).**
  - Why: the interval proof bisects a pair until its arc bound per interval is below its distance, and gives up at
    0.05 mm of arc. The near pairs' rows are bound rows close to 0, so under N2 the proof left intervals unresolved.
    That refused 94 of the first 137 held-out random references, every case link4–link6.
  - What is certified: the pose of link i+2 in link i's frame depends only on joints i+1 and i+2. Over that 2-D box
    (URDF limits less the 10° guard), branch and bound on the full vendor meshes gives a certified minimum. Each cell's
    bound is its centre distance less R1·h1 + R2·h2, where R are the arc radii about the two axes and h the
    half-widths in rad.
  - Result (`calcs/near_pair_certificate.py` → `orc/mcore_orc/config/near_pair_certificate.yaml`, with the mesh
    SHA-256s, the guard and the URDF hash):

    | near pair | joints | certified min | sampled min (at) |
    |---|---|---:|---:|
    | base_link–link2 | J1, J2 | 12.62 mm | 24.17 mm (60.4°, −63.0°) |
    | link1–link3 | J2, J3 | 11.66 mm | 21.74 mm (−169.4°, −10.5°) |
    | link2–link4 | J3, J4 | 6.20 mm | 10.98 mm (−10.5°, 79.5°) |
    | link3–link5 | J4, J5 | 2.04 mm | 4.07 mm (69.9°, −57.2°) |
    | link4–link6 | J5, J6 | 0.75 mm | 1.50 mm (53.7°, −169.2°) |

    The true minimum lies between the two columns. The split stops once the certified value is within
    max(0.05 mm, 50 %) of the sampled one: a certificate needs a positive bound, not the exact minimum. No near pair
    can touch inside the guarded range.
  - The proof (`twin-native/bench/policy_eval.prove`, `sampling_gap.interval`) does not bisect near pairs. It refuses
    a leg on them only if the certificate is missing, stale (mesh, guard or URDF changed) or not positive
    (`selfcol.near_pair_certificate`), or if a sample leaves the guarded box. The box is convex, so the straight
    segments between samples stay inside it.
  - Tests: `tests/test_near_pair_certificate.py`. The calc matches the twin's exact full-mesh distance at the twin's
    own link poses (≤ 4 × 10⁻¹³ mm over 200 poses), and no guarded pose falls below the certified minimum.
* **Every other self pair keeps rule + 0.5 + its D.** The planner now applies the same per-pair need
  (`Twin.self_margin_table`; native `Model.self_margins`), instead of the plain 0.5 mm scalar. RRT paths therefore meet
  the whole-path check by construction.
* **The whole-path check measures a short self pair at its need** (`Twin._refine_self_pairs`). Without a margin the
  self check stops at the first bound that clears the plain 5 mm rule, and it reports that lower bound. The planner
  checks the same pair at rule + need and so reaches the exact vendor-mesh distance. A self pair below rule + need on
  its bound row is therefore re-checked over the same samples at that need, and only its exact minimum counts as a
  miss. This changes the measurement, not a rule. First seen on e2e-smoke under the table: in the transit to pick
  WIO-CAS slot 1 the link3–link6 bound was 6.03 mm, the exact value was ≥ 6.74 mm, and the need was 1.74 mm.
  Test: `tests/test_plan_link_refine.py::test_self_pair_bound_row_is_refined_at_its_need`.
* **A link-to-structure pair is refined per sample at that sample's own rule** (`Twin._exact_link_slack`). The park
  cradle's rules depend on the pose: fit floor, approach floor, and the seated link on its own head, which is skipped.
  Plan mode therefore takes the smallest (exact − rule) over the samples and leaves out the samples where the base
  check skips the pair. First seen on e2e-smoke run 2: on the park exit, link6 rests on its P09 head at park
  (−0.30 mm, the designed fit), and that pose had counted as a miss of the 5 mm approach floor + 1.10 mm.
  Test: `test_park_exit_seated_fit_is_not_a_plan_clearance_miss`.
* Plan rules version 4.

**The rules apply to the executed arm (owner decision 2026-12-21, [MCORE-266](https://plane.raybello.com/voltpak/browse/MCORE-266/), Q18).**
* **The rule.**
  - Every rule above holds for the arm as it actually moves, not only for the commanded path; ICD-03 and ICD-10 say the
    same (wording PR #115).
  - The planner therefore keeps the commanded path at **rule + 0.5 mm + D(body, speed class)** in plan mode:
    `Cell.plan_transit`, and `Cell.validate_plan` with each segment's speed class. A self pair takes D_rel(a, b).
  - D is the measured largest executed-vs-reference displacement of the body: over its bounding-box corners, so it
    bounds the closest point.
  - D_rel is the measured relative displacement of the two bodies (the joints between them only).
* **Where D comes from.**
  - The Isaac Lab DR runs (`p4_eval.py --track-stats`), per TCP speed class; a motion takes the classes up to its own.
  - `02-design/calcs/plan_clearance_margin.py` writes `config/plan_clearance.yaml` and the table
    `calcs/plan_clearance_margin.out.md`.
  - `Twin._with_clearance` applies it for both checkers. `Twin.rrt_margin_mm` widens the RRT's uniform margin to the
    largest D, so RRT paths meet it.
* **The bound not used.** The joint-max bound sum_j e_j l_j (each joint's largest error times its lever) is kept in the
  calc as an upper bound only: it is 2x the measured fork displacement and 3.4x the native clearance loss.
* **Tracking assumption (Q13, [MCORE-273](https://plane.raybello.com/voltpak/browse/MCORE-273/)).**
  - The PhysX drive model under the Phase 4 DR (feedforward error +-15 %).
  - The error is gravity sag from that model error; it does not fall with speed.
  - The measured B601-DM drive replaces it.
* **Plan-rules hash.** A change to the plan rules (`validator.plan_rules_hash`: the tilt and clearance margins and
  their code version) invalidates `transits.json` and the recipe-path cache even when the geometry hash is the same.
  Tests: `tests/test_plan_clearance_margin.py`.
* **Drive mode (c)** (coordinator 2026-12-21, the default; bench confirmation MCORE-273): the drive's integral on at
  every speed with a leak, plus an online per-joint gravity scale. Under the DR it cut D from 10.8 to 2.4 mm.
* **Self pairs** take the smaller of the measured corner bound and the normal-projected lever at the closest point
  (`calcs/self_pair_lever.py`). The planner's RRT keeps the plain plan margin on self pairs
  (`Model.self_plan_margin`); the whole-path check applies each pair's need.
* **Status.** The table is shipped (2026-12-22, coordinator, after CUR was cleared): `config/plan_clearance.yaml` is the
  calc's output (`calcs/plan_clearance_margin.proposed.yaml`, drive mode (c)). It is in the plan-rules hash, so
  `transits.json` and the recipe-path cache are re-planned under it.
* **Slow-zone class split and enforcement ([MCORE-261](https://plane.raybello.com/voltpak/browse/MCORE-261/), 2026-12-27;
  `04-build/src/twin-native/bench/slow_zone_verify.json`).**
  - `slow_zone_mm` (measured under drive mode (c) at `settle_v_rad_s` = 0.12 rad/s after `lead_in_s` = 1.0 s) applies
    only to `SLOW_ZONE_CLASSES` = `("lead-in", "slow_zone", "corridor", "final", "dock")`, where `0.12 rad/s` is now
    enforced in `timing.classic_durations`, `timing.segment_durations`, `ArmSim.plan`, `ArmDriver.move_path` and
    `ArmDriver.estimate_s`, and `Cell.move_transit` emits the 1.0 s `lead-in` both on zone entry and on departure from
    rest inside a slow zone (`s = 0`).
  - WET shutter `opening` (100 mm/s, 60°/s joint cap) is excluded from `SLOW_ZONE_CLASSES` and checked in
    `Cell.validate_plan` against the full `20-100 mm/s` variation table, where both WET place and pick `opening`
    segments pass with **+1.06 to +1.40 mm** margin (0 violations; asserted by
    `tests/test_slow_zone.py::test_wet_opening_passes_full_20_100_variation_table_with_positive_margin`).
  - **PhysX + `mcore_twin_native` verification (10 draws/leg on park legs `0000`, `0008`, `0009`, drive mode (c)):**
    before this fix, classic park departures ran at 0.355 rad/s with no `s = 0` lead-in, causing 7/10 amber on `0000`
    (min −3.91 mm) and 8/10 amber on `0009` (min −3.90 mm) against `ARM-INT-P09` (and still 1/10 / 2/10 amber down to
    −4.26 mm even with a 1.0 s dwell at 0.355 rad/s). With `0.12 rad/s` + `1.0 s` settle: **30/30 completed, 0 amber,
    0 red, 0 interval misses/breaches** both at ±15 % FF DR (`link6` vs `ARM-INT-P09` min/median `+0.130/+0.150 mm` on
    `0000`, `+0.050/+0.060 mm` on `0008`, `+0.150/+0.195 mm` on `0009`) and with no FF/plant variation
    (`+0.150/+0.150 mm`, `+0.060/+0.060 mm`, `+0.200/+0.200 mm`).
  - **Cradle-departure speed sweep (`s ∈ [0, 0.112 rad]`, ±15 % FF DR):** slowing the departure start to 0.06 rad/s
    (`+1.00 s`/leg) gave `P09` min/median `+0.100/+0.125 mm` (`0000`) and `+0.150/+0.175 mm` (`0009`); 0.03 rad/s
    (`+2.85..+2.90 s`/leg) dropped to `+0.010/+0.040 mm` and `+0.020/+0.035 mm` (integral leak 0.5/s during the slower
    crawl). `0.12 rad/s` is kept (best margin, within 0.02–0.05 mm of the zero-DR baseline).
  - **Thin near-pair self margin noted for later path work:** on these legs `link4` vs `link6` (`SELF`, near-pair
    contact-only rule `0.0 mm`, statically certified ≥ 0.75 mm on full vendor meshes) reports a conservative decimated
    bound of `+0.010 mm` (`0000`, `0009`) and `+0.000 mm` (`0008`) on the nominal and executed paths alike, never going
    below the `0.0 mm` rule across all 100 graded draws.
  - **Why the nominal twin check passed pre-fix departures (proposal only):** `Twin.check_path` checks only the nominal
    commanded path and assumed `slow_zone_mm` (`0.12 rad/s` + `1.0 s` settle) without checking that the executor
    honoured that timing or simulating dynamic tracking lag. Proposal for future work: optionally evaluate a small
    pose-perturbation envelope (`±0.25°` joint lag along gravity-loaded joints J2–J4) on cradle exit/entry legs in
    `Twin.check_path` or couple plan-mode `slow_zone_mm` checks to the executor's actual segment joint speed.

**GPU copy for RL training only (Isaac Sim Phase 3, [MCORE-265](https://plane.raybello.com/voltpak/browse/MCORE-265/), ADR-0025).**
`04-build/src/isaac-rl/mcore_isaac_rl` evaluates these rules for thousands of simulated states at once on the RBPC GPU
(torch + NVIDIA Warp). It reads every rule from `config/twin.yaml` (and `selfcol.py`) at run time, takes its geometry
from a live `Twin` (`scripts/export_twin_pack.py`, refused when the geometry hash or twin.yaml changes), refuses a
twin.yaml with provisional exclusions, and returns lower bounds of the distances, so it is stricter than the twin,
never laxer: 0 false negatives against `mcore_twin_native` on 500 boundary-weighted states
(`isaac-rl/benchmarks/p3_clearance_parity.md`). It is a training aid: nothing in it is on the path to the arm,
which stays this twin (shield) and the hardware chain.

**Line ends in hashes (MCORE-265).** On a Windows checkout (`core.autocrlf=true`) the ARM-WEE STEP and the YAML inputs
have CRLF line ends, so the raw-byte hashes missed: the twin silently fell back to the coarser GLB fork and the stored
transits looked stale. `paths.text_bytes` hashes text inputs with LF line ends (`twin/validator.py` fork cache,
`cell.geometry_hash`); `tests/test_text_hash.py`. No change on Linux or macOS.

**Link check model: the vendor mesh on every link pair ([MCORE-271](https://plane.raybello.com/voltpak/browse/MCORE-271/), found in MCORE-265).**
The ARM-INT point model does not enclose the B601-DM vendor collision meshes: vendor vertices of link2–link5 lie up to
6.3 mm outside every point sphere, and over the whole surface up to 28.8 mm (link2: the spheres sit at the two joint
ends, the vendor mesh is a full box between them; `calcs/link_model_render.py`, `04-build/img/twin_link_model_link2.png`).
The twin's first link check was a hull grown radially from the centroid, which enclosed neither model, and the vendor
mesh was measured only at the park cradle once the spheres were already under the rule. On the 500 Phase 3 parity
states the twin passed 15 link pairs whose exact vendor mesh was under the rule, worst 13.7 mm under (link2 to the
C13 tie rod: spheres 10.88 mm, vendor −3.67 mm).

Now, for every link and static body, in `twin/validator.py` (`_link_pair`, `link_value`, `pose_ok`) and the native
checker alike:
1. **Check hull** (`twin/linkmodel.py`, cached in `twin/data/link_model.npz` with a hash of its inputs): the convex hull
   of the point model's icospheres and the vendor-mesh vertices. Its distance minus the vendor decimation deviation is
   a lower bound of both models; where it clears the rule, that value is the result (the old pre-check's speed).
2. Otherwise the **point model and the vendor mesh are both measured** (vendor minus its decimation deviation and the
   part's tessellation bound) and the smaller is the result; at the park cradle the vendor mesh alone decides (the
   SW-ORC-R37 exact floor, as before, but now also when the spheres pass). A link's wall and deck distances subtract
   the vendor deviation too.

Options weighed: (1) regenerate the ARM-INT point model to enclose the vendor mesh: an ARM-INT data change, and
spheres covering a 28.8 mm surface gap inflate the link by up to a sphere radius everywhere (refusals, not accuracy);
(2) query the vendor mesh only where the spheres are within rule + the measured gap: the surface gap (14–32 mm per
link) puts nearly every hull failure inside the band, so it saves nothing; (3, chosen) the enclosing check hull +
both models: exact to the vendor mesh where it matters, no new model to maintain, and the same speed (below).
Result: 0 of 4,271 passed link pairs on the 500 parity states have the vendor mesh under the rule (tightest +0.019 mm,
`isaac-rl/benchmarks/p3_vendor_exact.json`); Python and native agree on every call (617-call TV-1 corpus, 0
mismatches; native parity, safety and shadow tests). Timing (RBPC WSL2, one thread): TV-1 corpus `check_path` Python
188.2 → 184.1 s, native 41.4 → 40.3 s; RRT-Connect on 12 stored legs (same seeds, same paths) native 49.0 → 53.0 s
(+8 %), Python 310 → 319 s (+3 %). Stored transits re-planned (`PLANNER_VERSION` 2, geometry 87b42ae1a08aacc7 →
d2d25f07ba6c1e75; empty store, then e2e-smoke slot 1, TV-1 slots 1,2, TV-1 slot 1: all Complete; 39 contexts, 62 legs,
all passing Python and native). Of the 54 old legs one now fails (fork leg to the park cradle: link6 to P09 at 4.77 mm,
approach-zone floor 5 mm); the planner re-planned it.

### 8.4 Why python-fcl, and the benchmark (R28)
* **BRepExtrema (OCP)** is exact on the B-rep and is what the merged unit checks used, but takes 7–306 ms per pair
  (median 47 ms) and needs OpenCascade on the cell PC; a 500 mm path is ~125 samples × ~25 body pairs.
* **trimesh** has no mesh-to-mesh distance (point-to-mesh only; its collision manager wraps python-fcl).
* **python-fcl** (FCL 0.7: OBB-RSS BVH, GJK on triangle pairs) gives the exact distance between the tessellated
  meshes in ~0.8 ms per pair. Conservative by construction: the reported value subtracts the tessellation deviation
  of both bodies (the true surface lies within it), and moving bodies are built outside the geometry they stand for.

`calcs/twin_benchmark.out.md` (17 pairs on the committed CTS-SPN, WET-BNC, CUR-HOT and WIO-CAS CAD, incl. the
closed-lid gaps the CTS-SPN (2.0 mm) and WET-BNC (4.0 mm) checks published): **conservative in 17/17, max
|d_fcl − d_BRep| 0.37 mm below 50 mm, ~60× faster.** Moving bodies (PM round 1): the twin's link6 hull and changer cylinder, built as
solids from the same points, against the ARM-RCK slot-5 cradle STEP at the worst CTS and WET poses: BRepExtrema and
fcl agree to 0.000 mm and show the F1 contact on exact geometry (3.5 mm³ common volume at the CTS pose). One full pose (6 links + tool + wafer vs the cell, near a station) takes
10 ms on the development workstation and a 156 mm hand-off path (67 samples) 0.69 s, so a 500 mm path ≈ 2.2 s
(R28: ≤ 50 ms and ≤ 5 s on the N100 class); the planner's yes/no test 1–5 ms.

### 8.5 Free transits
Hand-off and tool-change paths are the unit-designed ones (§7, `poses.py`). The moves *between* them were never
planned by any unit. The engine first tries the direct joint move; if it fails the twin, it goes through the park
pose (the cell's home position), each leg found by lift / retract / swing / extend candidates or, failing those, by a
seeded RRT-Connect in joint space (up to five seeds) with the twin's rules + 0.5 mm as the validity test, then
shortcut-smoothed and re-checked with the full whole-path check (the margin keeps a planned path from failing the full
check on FCL's numerical tolerance). Planned legs are stored (`twin/data/transits.json`, keyed by the geometry hash) and
re-checked on load, the software equivalent of taught via points; a changed placement or rule invalidates them.

**Re-plan for the ARM-ATC placement and the detector keep-out (2026-12-23, [MCORE-54](https://plane.raybello.com/voltpak/browse/MCORE-54/); MCORE-246, MCORE-168).**
* **Why.** The ARM-ATC entry in `placements.yaml` and the `keepout:` block in `twin.yaml` change the geometry hash
  from `a4c935d2cd3b07d5` to `fbef6b459b9172db`. The plan rules are unchanged (`dede1cecd902ca7a`: rules v4,
  the shipped clearance table, the near-pair certificate).
* **Carry-over.** `twin-native/bench/carry_transits.py` re-checks every stored leg in its context in plan mode,
  as `Cell._plan_leg` does before it uses one (`bench/carry_transits.json`). **59 of 60 legs pass.** The one that
  fails is a wafer leg, CUR-HOT exit → wafer hub: link4 enters the B18 keep-out box (red), with a paddle tilt of
  24.3°. It had kept the 20 mm ELC rule to the detector itself.
* **Re-plan.** Each recipe was then re-planned with `mcore-orc plan-transits` on this machine (Python checker,
  `nice 10`, vendor meshes fetched), and `bench/store_test_legs.py` ran after it. Result: **43 contexts, 68 legs**.
  A last plan-mode pass over the whole store keeps 68 of 68.

  | run | plan | virtual cycle, this PR | main @ f5f57e1 | Δ | wall time |
  |---|---|---:|---:|---:|---:|
  | e2e-smoke slot 1 | ok, Complete | 1,185.0 s | 1,185.4 s | −0.4 s | 12.4 min |
  | TV-1 slots 1, 2 | ok, Complete | 7,130.3 s | 7,118.5 s | +11.8 s | 60.9 min |
  | TV-1 slot 1 | ok, Complete | 4,307.5 s | 4,228.3 s | +79.2 s | 5.5 min |

* **Reading the deltas.** TV-1 0.2.0 etches Au for 133 s instead of 60 s (+73 s on one wafer, PRC-RCP Q8, §6.1);
  the rest is the re-planned leg. With two wafers the longer etch overlaps the other wafer's steps, so the run
  grows by only 11.8 s. The torque-at-park rule is off by default, so it adds nothing here.
* **Downstream.** The Isaac Sim Phase 1 manifests (`isaac-rl/benchmarks/p1_usd_manifest.json`, `p1_fk_parity.json`,
  `.md`) were regenerated on the RBPC at the new geometry (FK parity 100 / 100, max 0.000847 mm).
* **Classic cycle times after MCORE-261 slow-zone joint cap and departure settle (2026-12-27, same `transits.json`
  paths, `geometry fbef6b459b9172db`, `plan_rules dede1cecd902ca7a`):**

  | run | state | `cycle_s` (old → new) | clock at end (old → new) | Δ | amber / red |
  |---|---|---:|---:|---:|---:|
  | e2e-smoke slot 1 | ok, Complete | 1,184.4 → **1,256.6 s** | 1,185.0 → **1,257.2 s** | +72.2 s (+6.1 %) | 0 / 0 |
  | TV-1 slot 1 | ok, Complete | 4,306.9 → **4,567.1 s** | 4,307.5 → **4,567.7 s** | +260.2 s (+6.0 %) | 0 / 0 |
  | TV-1 slots 1, 2 | ok, Complete | 7,129.7 → **7,582.0 s** | 7,130.3 → **7,582.6 s** | +452.3 s (+6.3 %) | 0 / 0 |

  WET-BNC shutter window (with WET `opening` kept at 100 mm/s / 60°/s and `corridor`/`final` capped at 0.12 rad/s):
  pick **9.63 s** planned / **10.74 s** window (was 9.51 / 10.62 s, +0.12 s), place **9.70 s** planned / **10.80 s**
  window (was 9.58 / 10.68 s, +0.12 s) — both inside the 12 s target, 15 s guard and 20 s FW-IO auto-close.

### 8.6 Findings from the twin (intakes filed)
| # | Finding | Owner | Effect here |
|---|---|---|---|
| F1 | The ARM-RCK slot-5 fork cradle at (440, 580) lies under the wrist on the CTS and WET hand-off paths (link6 / changer in contact, red); ARM-RCK Q2b (fork cradle position) is open. **On exact geometry** (`calcs/twin_benchmark.out.md`, moving bodies): the twin's changer cylinder intersects the slot-5 cradle STEP at the worst CTS pose (BRepExtrema 0.000 mm, 3.5 mm³ common volume) and its link6 body touches it at the worst WET pose; fcl and BRepExtrema agree to 0.000 mm | ARM-RCK, ARM-INT | **Closed by ARM-RCK PM round 3 ([MCORE-226](https://plane.raybello.com/voltpak/browse/MCORE-226/)):** cradle moved to (720, 410); the exclusion `rck-slot5-fork-cradle` is removed and the default and simulation configs both check the cradle (CTS 28.0 mm, WET 45.0 mm to the rack); the slot 5 cradle is the fork's seat at RCK (designed fit, ARM-RCK exact lift check) |
| F2 | WIO-CAS pick: with the wafer on the paddle the 90 mm exit leaves the wafer under the carrier top plate (−0.8 mm); 125 mm clears it | WIO-CAS, ARM-WEE | SW-ORC exits 125 mm on picks (place keeps 90 mm). With the real fork ([MCORE-38](https://plane.raybello.com/voltpak/browse/MCORE-38/)) slot 5 passes (the 0.2 mm neck pair was the ARM-INT allocation), and from slot 1 the exit rises 10 mm between 70 and 125 mm so the fork keeps 20.6 mm from the closed CUR-HOT lid (PM-approved re-teach) |
| F3 | The ARM-INT fork-neck allocation passes 7.4 mm under the raised CTS lid (rule 10); CTS-SPN measured 12.0 mm with the ARM-WEE fork STEP | ARM-WEE / ARM-INT (fork model for the twin) | **Closed ([MCORE-38](https://plane.raybello.com/voltpak/browse/MCORE-38/)):** the twin carries the ARM-WEE fork; fork → raised CTS lid **11.2 mm** (rule 10); `cts-lid-arm-int-neck` removed. Loading it found three real pairs the allocation hid, all fixed by PM-approved re-teaches in the same PR (§8.9) |
| F4 | The CTS hand-off needs a horizontal entry under the raised lid (140 mm at Z_s + A); a vertical descent to the approach point hits the lid | CTS-SPN, ARM-INT | entry/exit added to the CTS path |
| F5 | At the end of the WET-BNC 143 mm exit the wafer edge is in the shutter plane (x 285–304): the shutter must not close until the arm has moved on; a straight extension of the exit cannot reach outside the band (link4 meets the PRS-MFR column) | WET-BNC, WET-EXH | the arm follows the exit transit until arm, fork and wafer are ≥ 10 mm outside the band, then the shutter closes (§7) |
| F6 | PRS dock: with the 5° wedge, changer yaw −140° gives 14.7° joint margin along the side slide-in (ARM-ATC: ≥ 14.5°); other yaws fall below 10° | ARM-INT (teach) | dock pose uses yaw −140° |
| F7 | WET shutter timing: FW-IO closes the shutter by itself 20 s after it opens, but the first sequence kept it open from before the transit to the WET entry until after the return to park: 30.7–34.2 s in the TV-1 simulation; the shutter would have closed onto the paddle | WET-BNC, WET-EXH, FW-IO, ARM-INT | **Resolved in the engine (PM round 1):** staging poses outside the band, shutter open only for the in-band part, 100 mm/s through the opening, 15 s guard with retract; window 12.40 s (place) and 12.42 s (pick) for every WET hand-off of e2e-smoke and TV-1 with 1 and 2 wafers (max 12.42 s; planned in-band motion 11.3 s + 2 × 0.5 s shutter strokes): 0.4 s over the 12 s target, 2.6 s under the 15 s guard, 7.6 s inside the 20 s auto-close (target 12 s, FW-IO 20 s unchanged) |
| F8 | Generic pick paths ended at the approach point above the seat; the CUR lid then closes with the wafer under it. Every pick now leaves the station horizontally at Z_s + A before the station closes | ARM-INT (teach) | pick paths retreat out of the station |

### 8.7 Arm self-collision (R37; owner direction 2026-12-15, added in the SW-UI PR)
`twin/selfcol.py`. Geometry: the vendor collision meshes of the reBot B601-DM (Seeed-Projects/reBot-DevArm @ 99255f66,
`Rebot_Arm_description/DM/meshes/collision`, CERN-OHL-W-2.0), decimated by `calcs/arm_selfcol_cache.py` to 16 000
triangles per link with a measured conservative deviation of 0.4-2.5 mm (subtracted), a 1 500-triangle screening level
and the convex hull per link; posed by `kinematics.fk_frames` exactly as the twin's link bodies. Pairs: every
non-adjacent link pair; the changer, fork neck, tines and wafer against every link except the one they are mounted on.
Rule: contact red, below 5 mm amber; links one link apart (e.g. link4-link6 across link5, 1.6 mm structural at J5 = 0)
contact-only. Part of `check_pose` (dry run, paths; violations `b = "SELF"`, `b_part` = the other body) and `pose_ok`
(planner, + 0.5 mm). 3.8 ms per pose on the development workstation (hull and coarse screening, exact BVH distance
only for close pairs). Start-up: park (fork with and without wafer, bare changer, docking tool) and every stored
transit waypoint; a failure raises `TaughtPoseError`.

**Finding F9 (owner decision 2026-12-15):** the ARM-INT park [0, -75, -10, 70, 0, 0] deg self-collides on the vendor
meshes (link2-link6, link1-link6, base_link-link6, link2-link5, link1-link5 in contact; the changer and fork neck hang
into the arm's own base) and so do many stored transit waypoints through it; the CTS-SPN hand-off brings link4 to
1.0 mm (conservative) from base_link. Simulation-only named exclusions, logged on every run: `arm-self-fold-arm-int-r06`
(the fold family: base_link, link1, link2 against link5, link6 and the tool bodies) and `cts-handoff-link4-base`
(base_link-link4 down to 0.5 mm). The real cell refuses. Proposed park [0, -62.5, -45, 70, 0, 0] deg (SW-UI
`calcs/park_search.out.md`) is routed to ARM-INT with its passive J3 drop and P04 checks; after it merges the stored
transits are re-planned and the exclusions deleted. **Decided (PM, 2026-12-15):** both exclusions accepted as scoped (simulation only, logged on every run, the real cell refuses); the CTS hand-off re-teach is routed with the ARM-INT park task; the exclusions are deleted once that change merges.

### 8.8 Fixed structure as hard bodies (R38; owner direction 2026-12-15, added in the SW-UI PR)
**Owner report:** a held object (wafer, fork, tool) passed through the arm riser in the 3D view. **Cause:** `twin.yaml`
ignored ARM-INT (riser tube C01, plates P01 / P02, park rest P04), FRM-BAS (pedestal, deck plates), FRM-ENC and the
ELC units; the enclosure and deck were only planes (AABB against x 30-970, y 30-820, roof 980 at 30 mm, deck 10 mm for
links only), so the CUR canopy (z 826-980) and deck contact of tools and wafer were never checked. It was not a sampling
gap: `check_path` samples every motion type at 4 mm TCP / 1 deg per joint (ICD-03), and the UI draws ArmSim frames on
the same joint interpolation between the same validated waypoints.

**Now:** every part of ARM-INT, FRM-BAS, FRM-ENC and ELC-PWR / IOB / MCB / TMB is a static body of its own (key
`<unit>|part:<name>`), loaded by name from the unit export, so a new part (e.g. a future "ARM-INT-P07 park cradle") is
picked up with no code change (`test_structure.py`). Only the arm's own bodies in the ARM-INT export (the simplified
"B601-DM *" links and "ARM-ATC master*") are left out: the arm is the moving bodies. ARM-ATC is ignored as a *static*
unit only; the changer is the moving bodies `tool-none`, `tool-fork`, `tool-docking`, checked against everything.

| Structure (station) | Parts | Rule for every moving body (link1-6, changer, fork neck, tines, wafer) | Source |
|---|---|---|---|
| ARM: ARM-INT riser C01, P01, P02, P04 and the FRM-BAS `arm_pedestal` | 5 | 10 mm | ICD-03 §3.4 / ARM-INT-R02 |
| ENC: FRM-ENC inner panels, posts, doors (closed), FFU, guard locks, CUR canopy | 71 | 30 mm | ICD-03 §3.4 walls rule (`arm_walls`) |
| DECK: FRM-BAS deck plates | 2 | 10 mm | `arm_deck` (assumption, no ICD-03 number; ARM-INT reports the deck plane) |
| ELC: ELC parts within reach | 4 | 20 mm | ICD-03 §3.4 other-station rule (`arm_other_station`) |

The only excluded contact is the arm mount: `link1` on "ARM-INT-P01 riser top plate" (`structure.mount_contact`).
**Reach test:** 4 000 random joint vectors with the fork + wafer and with the docking tool give the swept envelope
r ≤ 902 mm about the J1 axis and z -21 to 1 366 mm (deck frame); a part is skipped only if it lies wholly under the deck
top (z max < deck - 1 mm) or outside that cylinder + 30 mm. 442 parts are skipped, all under the deck (frame members
and electronics below the deck plates).

**Findings and named simulation-only exclusions (PM decisions 2026-12-15; F10 closed by the ARM-INT park cradle (`arm-self-fold-arm-int-r06` stays for the F9 CTS-SPN hand-off fold only), [MCORE-240](https://plane.raybello.com/voltpak/browse/MCORE-240/): `park-rest-p04-arm-int-r06`, `park-departure-arm-int` and `wet-handoff-link3-p04` removed; the cradle floors are SW-ORC-R37 rules of the default twin, `twin.yaml structure.cradle`).** All are applied only by the simulated
cell (`cli.SIM_EXCLUSIONS`), logged on every run and listed by `/status twin_exclusions`; the default twin and the real
cell apply none and refuse these moves.

| Exclusion | Finding | Scope | Removed by |
|---|---|---|---|
| `cts-handoff-riser-arm-int` | F11: the taught CTS-SPN hand-off puts link6 and the fork into C01 (-0.7 mm) and P01 (-0.39 mm), the fork into P04 (-0.32 mm); fork neck 5.75 mm from C01; link3 / link4 1.8-5.3 mm from P04 | link6, tool-fork, fork-neck, link3, link4 against ARM-INT C01 / P01 / P04 only: on the CTS-SPN hand-off segments, within 3 deg of their end poses, and on the **fixed straight CTS staging leg** CTS_STAGE <-> CTS approach (CTS_STAGE = approach + [-6.1, 8.0, -5.6, 1.1, 7.5, 0.6] deg; transits plan to / from CTS_STAGE); worst on the leg -0.70 mm (link6 vs C01), bounded at 1.0 mm, checked at start-up and logged; the wafer keeps the full rule (102.4 mm from C01 on the leg, place and pick) | CTS-SPN layout change (PGM-REQ, after F9 study [MCORE-240](https://plane.raybello.com/voltpak/browse/MCORE-240/); candidate swap with CUR-HOT) |

**Park cradle (ARM-INT MCORE-240, 2026-12-16; supersedes the paragraph below).** `PARK_DEG` = [−147.5, −80, −30, −8, −8, −90]° seated on the ARM-INT park cradle; `PARK_EXIT` = the cradle pre-seat (park + [0, 3.828, −1.241, 3.659, 0, 0]°, both seats lifted 15 mm), so the park leg is the cradle's fixed final leg (≤ 20 mm/s, 1.0 mm designed fit, the seating links link3 / link6 on their own heads; `twin.yaml structure.cradle`). Station-to-station transits pass through the transit hub `HUB_DEG` = [0, −70, −35, 60, 0, 0]° (the former park exit, clear in every tool state); with a wafer on the fork through the level wafer hub `HUB_WAFER_DEG`, also the hold pose with a wafer (`park_hold`; MCORE-266 paddle tilt bound, §8.10); the park is reached hub → PARK_EXIT (planned) → park (the fixed leg). Inside the cradle approach zone (flange within 60 mm of its PARK_EXIT position) the cradle floor is 5 mm, elsewhere 10 mm (SW-ORC-R37). The cradle floors measure the links with the vendor B601-DM meshes (decimation deviation subtracted) instead of the point model (`Twin._vendor_distance`).

**Park exit leg (PM decision 2026-12-15).** The PM proposed PARK_EXIT = park + [0, 0, -20, -20, 0, 0]; on that leg the
fork tines pass 14.7 mm from the PRS-T4N envelope (other-station rule 20 mm), so the nearest leg that violates nothing
outside the excused pairs for the fork, the docking tool and the bare changer is used: park + [0, 5, -25, -10, 0, 0]
(`kinematics.PARK_EXIT_DELTA`; grid search over J2-J4 in 5-10 deg steps, worst -0.70 mm). `Cell.plan_transit` leaves
and enters park only on that leg and plans every transit from PARK_EXIT. The docking tool is 8.94 mm from P01 at park
(amber); it is inside the leg allowance in simulation; on the real cell parking is unusable until the park cradle PR.

**CTS staging leg (PM decision 2026-12-15).** The taught CTS-SPN approach sits in a pocket inside the riser: poses within
2.5-4 deg are clear under the end-pose allowance, but from 6 deg out no straight line back is clear (150 random directions
per radius), so no transit can connect to it. Transits now end and start at CTS_STAGE = approach + [-6.1, 8.0, -5.6,
1.1, 7.5, 0.6] deg (clear, open to free space) and the arm moves the fixed straight leg CTS_STAGE <-> approach, folded
into `cts-handoff-riser-arm-int` (bounded 1.0 mm, worst -0.70 mm). On the real cell CTS-SPN hand-offs are refused until
the CTS-SPN layout change.

**Parking with a wafer.** The wafer is never excused on the park leg (0.7 mm into C01 at park), so an exit "to park"
with a wafer on the fork ends at PARK_EXIT (`kinematics.park_hold`): the WET-BNC exit after a pick (F5) holds there
with the wafer and the next transit starts from it.

**Stored paths re-planned (`twin/data/transits.json`).** Geometry hash 1eed1565b1 -> 3708937f1f (structure bodies, new
`twin.yaml`). All 63 stored legs changed (every one went through park); 57 new legs through PARK_EXIT and CTS_STAGE,
19 contexts (fork with and without a wafer, bare changer, dispense, nozzle, probe and scribe tools; own stations RCK,
WIO, CTS-SPN, CUR-HOT, PRS, WET-BNC). e2e-smoke (slot 1), TV-1 (slots 1,2) and TV-1 (slot 1) run to Complete on the
simulated cell. The planner now also reuses a stored leg driven the other way (same context, re-checked in full): RRT
found RCK:5 dock -> PARK_EXIT but not the reverse in five seeds.

**Cost.** Checking every moving body against 82 more bodies raised a pose check from ~25 to ~48 ms (Python loop
overhead, not geometry). One vectorized AABB test per moving body now drops the structure bodies that cannot be within
the largest structure rule + 25 mm (+ 1.5 mm in the planner test); results are identical (200 random poses, every
violation and status) and the check is ~29 ms. A full e2e-smoke dry run still takes ~270 s on a loaded workstation
(about 6 000 poses; 18 ms of each is the R37 self-collision check). `POST /plan` therefore runs the dry run in a worker
thread so status, the stream and other clients stay served; the twin keeps one user: no dry run while a run executes and
no run or manual action while a dry run is in progress (409 with the reason). Further speed-up (self-check caching,
parallel sampling) is a 04-build item. The planted riser arc (`[0, -120, -30, 30, 0, 0]` with a held
wafer) is refused with `wafer` / "ARM-INT-C01 riser tube" named, on a pose, a joint path and a dry run (`test_structure.py`).

### 8.9 Layout E: no allowance left (placement PR [MCORE-38](https://plane.raybello.com/voltpak/browse/MCORE-38/), 2026-12-16)

ADR-0023 (layout E) is placed: CTS-SPN at (528, 140) turned −90° (hand-off heading −22°, the retreat turn now stated
in the coater frame, `poses.CTS_TURN_DEG`), ARM-RCK plate C +125/+475 (slot 3 at (485, 675), `poses.RACK[3]`), the
CTS-SPN and RCK:3 seeds re-taught. **All four simulation allowances are removed** (`cli.SIM_EXCLUSIONS = ()`;
`selfcol.PROVISIONAL`, `exclusions.CELL_PROVISIONAL` and `twin.yaml provisional_exclusions` empty; the CTS staging leg
is gone, park is the only fixed leg): `cts-handoff-link4-base`, `cts-handoff-riser-arm-int`,
`arm-self-fold-arm-int-r06` and `cts-lid-arm-int-neck`. The simulated cell is the real-cell twin.

**F3 by option (a):** the fork body is the ARM-WEE fork (§8.2). CTS place / pick on the strict twin: self 6.5 / 5,
fork → raised lid **11.2 / 10**, fork → motor C01 3.6 / 3, other 22.5 / 20, structure 48.4 / 30, walls 50.4 / 30, joint
margin 27.7°; RCK:3 couple / release jm 29.5°, own 26.2 / 10. Loading the real fork exposed three pairs the allocation
hid; each fixed by a PM-approved change in the same PR (intakes [MCORE-253](https://plane.raybello.com/voltpak/browse/MCORE-253/),
[MCORE-254](https://plane.raybello.com/voltpak/browse/MCORE-254/), [MCORE-255](https://plane.raybello.com/voltpak/browse/MCORE-255/)):

| Hand-off | Pair, before | Fix | After |
|---|---|---|---|
| CUR-HOT place / pick | paddle root 0.97 mm into M02, touching heater C01 (excused as a seat fit; only the heater showed) | CUR-HOT root cut y_p < −42.5 (ICD-03 §3.3 sign error), guides and heaters moved | fork ↔ M02 0.5, C01 2.0, guides 2.7 mm (no excuse) |
| WET-BNC place / pick | neck → WET-EXH shutter 2.32 / 3 | heading 166 → 169° | 3.57 / 3; other 21.9 / 20; jm 14.9° |
| WIO-CAS slot 1 pick | fork → closed CUR lid 11.3 / 20 | exit rises 10 mm from 70 mm out (`WIO_PICK_RISE_AT`) | 20.6 / 20 |

**Stored transits re-planned on the strict twin** (`twin/data/transits.json`, geometry hash e1bd9539bfb72341: 33
contexts, 53 legs; empty store, then e2e-smoke slot 1, TV-1 slots 1,2, TV-1 slot 1). **e2e-smoke (15/15 steps), TV-1
slots 1,2 (77/77) and TV-1 slot 1 (39/39) plan ok and run to Complete with no allowance**; start-up re-checks park and
every stored leg (SW-ORC-R37) and accepts them all (`tests/test_selfcol.py`). RRT legs take 35–230 s each with the real
fork mesh (11 070 triangles against 960 for the old neck spheres); stored legs make later runs fast.

**Native checker parity:** `pose_ok` in `04-build/src/twin-native` subtracts the moving body's deviation as the Python
planner now does (0 for every body but the fork, 0.1 mm). CI runs shadow mode (`MCORE_ORC_TWIN_CHECKER=shadow`) over
e2e-smoke and TV-1 (`code-units.yml`, twin-native job).

### 8.10 Tool changes, hull containment and the paddle frame ([MCORE-266](https://plane.raybello.com/voltpak/browse/MCORE-266/) Step 0b, 2026-12-19)

Three gaps in the shield, found by the Isaac Sim Phase 3 parity rerun at the PR #109 cradle (geometry 879845c513873fb6)
and by the PR #109 review. Each is fixed in `mcore_orc.twin` and `mcore_twin_native` alike, with a regression test;
`PLANNER_VERSION` 3 (geometry 03a7f9e29e99968e). Final store: 39 contexts, 62 legs (16 with a wafer); every one of
the 22 hand-off and tool plans and the 62 legs passes in Python and native (`bench/revalidate_stored.py`).

**1. The carried tool on rack and dock couple / release.** `Cell.validate_plan` checked a tool path
(`poses.tool_path`) in its starting state throughout: a couple with the flange empty and the tool in the rack, so the
tool lifted out of the rack was never checked (PR #109: a cradle column at (626, 312) left the carried fork at 0 mm on
the couple lift, rule 10, and every plan passed). Now `cell.tool_change_phases` splits the plan at its "dock" segment:
up to it the starting state, after it the state after the change (couple: the tool on the flange, its racked copy
gone; release: the flange empty, the tool standing in its place). A couple at an empty place or with a tool already on
the flange, and a release with nothing on the flange or onto an occupied place, are refused. The halves the engine
runs at run time (`actions._validated_move`) keep their own state. `tests/test_tool_change_check.py`: a block only the
carried tool can reach is invisible to the old check and red now, at RCK:5, RCK:2 and the PRS dock, Python and native.
On main's geometry no stored plan changes verdict (the carried tools clear the rack by ≥ 19.2 mm, PR #109).

**2. A part wholly inside a convex hull.** The twin's distances are surface to surface (fcl, Coal). Where a convex
hull is used as a lower bound (a link's check hull, §8.3; a tool's broadphase hull; the self-check hulls), a small part
lying wholly inside the hull reads a positive hull distance while the body itself may be in contact. Parity state 313:
all 390 vertices of the ARM-INT C15 spigot under the link6 head lie inside the link3 check hull; the hull read
12.85 mm, the twin passed the pair at 11.91 mm, the vendor link mesh was at 2.56 mm (rule 10). Now one vertex of every
connected component of each static body (`validator.component_reps`, 627 over 117 bodies, at most 71 per body) is
tested against the hull's half-spaces (`validator.inside_hull`, `core.cpp inside_hull`); inside means the hull is no
bound and the exact models decide. For two hulls (self-check) one vertex of each is tested in the other.
`tests/test_hull_containment.py` (state 313: 2.56 mm, amber, Python and native).

**3. The wafer and the tine boxes on the paddle frame.** `Twin._placed_with_frames` drew the wafer prism and the
ICD-03 tine boxes level at the fork TCP with the heading of the flange axis. That is the ARM-WEE paddle frame Fp only
in the hand-off orientation (`R_flange_fork`: flange axis 30° below horizontal); the paddle is rigid on the flange.
On the stored transits the paddle tilted up to 69.8° with a wafer (100.5° without) and, with the flange axis near
vertical, the level heading was ill-conditioned (a tine point moved 126 mm in one 0.4° sample step); between the two
models the wafer moved up to 100.1 mm and the tines 137.8 mm. Now `Fp = R_flange · kinematics.R_FLANGE_PADDLE`
(`R_flange_fork(0)ᵀ · Rp0`; identical to the old frame at every hand-off seat, 0.0 difference).
`tests/test_paddle_frame.py` checks it against ARM-WEE's own `wee_params.flange_in_fp` at the stored wafer-transit
pose with the largest tilt, and native against Python there. With the true frame 9 of the 62 stored legs failed
(`04-build/src/twin-native/bench/paddle_frame.py`, `carry_transits.json`): **two in contact** (fork with a wafer to
CUR-HOT: wafer −0.36 mm into PRS-T3D T3D-AIRCAP, rule 3; fork with a wafer to WET-BNC: wafer −0.73 mm into the ARM-RCK
RCK-C10 nozzle brush, rule 3) and seven under the rule (wafer to the FRM-ENC H13 filter 22.55–28.02 mm, rule 30;
tines to the walls 28.97 / 29.82 mm, rule 30; tines to the ARM-INT C12 column 9.01 mm, rule 10). The 53 passing legs
were carried over and the 9 re-planned (then all wafer legs again under the tilt bound, item 4). The Phase 3 GPU evaluator and the CMDP wafer physics used the same level frame and follow the fix
(isaac-rl `benchmarks/p3_paddle_frame.json`). The stored wafer transits carry the wafer with the paddle tilted up to
about 65° (vacuum-assisted; ARM-INT: the wafer never slips); the owner decided to bound it (item 4).

**4. Paddle tilt bound with a wafer (owner decision 2026-12-19).** With the true paddle frame the stored wafer
transits carried the wafer tilted up to 105.7° (65° at the transit hub, where the arm also holds a wafer). SW-ORC now
bounds the paddle tilt from level while a wafer is on the fork: `rules.wafer_paddle_tilt_deg` = **30°** in
`twin.yaml` (the owner's start value; the final number follows the cost below). The rule is a function of the joint
angles only, so `Twin.check_path` / `check_pose` add it for the Python and the native checker alike on the same
samples (violation `wafer → paddle-tilt`, amber; `Cell.validate_plan` refuses); the planners keep 1° below it
(`Twin.pose_ok`, `core.cpp pose_ok`, `Twin.TILT_PLAN_MARGIN_DEG`). The Phase 3 GPU evaluator and the CMDP take the same
setting (rule class `PADDLE_TILT`, a CMDP cost and a barrier). `tests/test_paddle_frame.py`: a wafer leg into
`HUB_DEG` is refused, the same leg without a wafer passes, both checkers, and both planners refuse the pose.

Planning under the bound needed three changes in `cell.py`:
* **Level wafer hub** `kinematics.HUB_WAFER_DEG` = [−23.921, −91.366, −41.676, 29.918, −59.447, −77.978]°
  (`bench/wafer_hub.py`: IK search around the hub's TCP, hand-off orientation; paddle level; smallest
  clearance margin **27.96 mm**, strict twin on exact meshes: link6 to the fork neck, 32.96 mm against the 5 mm self
  rule; every pair the twin reports as a lower bound lies above it (`wafer_hub.json` `exact_margin`). The GPU
  evaluator gives 8.76 mm there: its lower bound for link4 to the fork neck, a pair beyond its 5 mm refine band and
  so not refined (`isaac-rl/benchmarks/p3_wafer_hub.json`); the search ranked candidates on the twin's reported values,
  hull lower bounds included (14.82 mm here). Joint margin 30.5°, σ_min 0.128 m/rad). Wafer transits pass through it (`K.hub(wafer)`)
  and the arm holds a wafer there (`park_hold`). An ARM-INT pose: PM review in the MCORE-266 Step 0b PR; ARM-INT
  design R04.
* **Level-paddle swing candidates** (`Cell._level_arc`): lift, retract, a swing about the arm axis with the
  orientation `R_flange_fork(heading)` at every sample, extend, lower; tried before RRT for every wafer leg.
* **Via pose and RRT effort.** A wafer leg to or from the hub that does not plan directly is retried through the
  nearest taught place entry within 45° (`Cell._plan_leg_via`; the WIO-CAS pick exit reaches the hub only through
  the WIO-CAS place entry); RRT-Connect runs 16,000 iterations per seed for wafer legs (8,000 otherwise, 5 seeds).
  - A leg found through its via is also stored under the direct leg's context. The next plan then finds it before
    RRT; it is re-checked whole on use.
  - Under the plan clearance table the direct hub → WIO-CAS place entry RRT fails after its 5 seeds (1,005–1,061 s
    native, MCORE-266, 2026-12-23). Without this, every recipe run and every cell start-up repeated that.

Cost (`bench/wafer_legs_<bound>.json`: the 12 wafer legs the recipes need through the wafer hub, the cell's
candidates then RRT 3 × 16,000; `bench/tilt_bound.json`: the stored legs; the recipes from
`mcore-orc plan-transits`):

| | 90° (level hub, no bound) | **30°** | 6.84° (atan μs 0.12) |
|---|---|---|---|
| wafer legs planned | 11 / 12 | 11 / 12, the 12th (WIO-CAS pick) through the via pose | 2 / 12 (PRS-CHK only) |
| largest tilt on a planned leg | 28.97° | 28.97° (WIO-CAS pick via: 28.61°) | 0.32° |
| move time per leg (ArmSim) | 0.59–5.98 s | 0.59–5.98 s; WIO-CAS pick 5.45 s via | – |
| e2e-smoke slot 1 / TV-1 slots 1,2 / TV-1 slot 1 | – | **ok / ok / ok**: 1,175.3 / 6,965.5 / 4,142.7 s virtual (unbounded, through `HUB_DEG`: 1,199.8 / 7,035.0 / 4,181.7 s) | infeasible |
| re-planning the store (legs carried over) | – | 17.5 min after a 32 min failed attempt (unbounded: 8 min) | – |

Through the level hub the 30° bound costs nothing on any leg that plans (the same paths as at 90°); the WIO-CAS pick
leg is hard because of the hub geometry, not the bound. 6.84° is infeasible with this layout and planner.

**Cold planning at 30°** (each recipe alone from an empty transit store, `mcore-orc plan-transits`, native checker,
plan cache off; RBPC: Ryzen 5 2600X, WSL2, one process at `nice 10`; geometry 03a7f9e29e99968e; logs of every leg with
its RRT time):

| Recipe | wall time | plan | legs stored | RRT legs: total / with a wafer / slowest wafer leg | via pose used | virtual cycle |
|---|---:|---|---:|---|---|---:|
| e2e-smoke slot 1 | 1,003 s (16.7 min) | ok | 17 | 734 s / 707 s (10 legs) / 160.4 s | – | 1,145.9 s |
| TV-1 slots 1,2 | 1,786 s (29.8 min) | ok | 61 | 1,305 s / 1,006 s (12) / 188.2 s | 1 leg | 6,958.9 s |
| TV-1 slot 1 | 1,220 s (20.3 min) | ok | 53 | 849 s / 658 s (9) / 159.0 s | – | 4,156.7 s |

**Under the plan clearance table** (plan rules version 4, rules hash `dede1cecd902ca7a`, geometry
`a4c935d2cd3b07d5`, 2026-12-23, the same machine; e2e-smoke cold, then TV-1 on its store):

| Recipe | wall time | plan | RRT legs | direct RRT not found → via | virtual cycle (vs above) |
|---|---:|---|---:|---|---:|
| e2e-smoke slot 1 | 4,654 s (77.6 min) | ok | 14 found, 1.5–451 s | 1 (1,005 s, then the via in 147 s) | 1,185.4 s (+3.4 %) |
| TV-1 slot 1 | 2,926 s (48.8 min) | ok | 15 more | 1 (1,006 s, then the via) | 4,228.3 s (+1.7 %) |

`transits.json` holds 60 legs, including the three contexts the slow tests use (`bench/store_test_legs.py`). Getting
there took two measurement fixes in the plan clearance check, not rule changes (8.3): the self-pair bound row, and the
cradle refinement per sample.

No leg was declared unplannable. The WIO-CAS pick exit to the wafer hub planned directly (153 s, the cell's seeds at
16,000 iterations); the via pose served one leg, the wafer hub to the WIO-CAS slot-2 place entry: the direct RRT path
(81.1 s) failed the whole-leg check, then hub → WIO-CAS place entry took 88.3 s and the short place entry → target leg
needed no RRT, about 170 s for the leg (the 386 s of the standalone study was other seeds). Wafer legs take 77–96 % of
the RRT time. On a warm store (the committed one) the same recipes plan in minutes. Not measured on the Mac (no access
from RBPC).

**Sampling between path samples** (`bench/sampling_gap.py`). A path is checked at samples (4 mm of TCP chord, 1° per
joint). An interval is proven contact-free when every moving-body point travels less than the clearance measured at
its start (L = largest arc of a convex-hull vertex over 16 sub-steps × 1.02; distance is 1-Lipschitz in rigid motion,
so by induction from a verified start neither contact nor containment can arise in a proven interval); intervals
not proven are bisected and re-checked by the native twin down to 0.05 mm of arc. Every stored path on the final twin
and store (195: hand-offs, tool couple / release per phase, the 62 transit legs; 16,634 intervals, 14,541 bisected,
78,526 sub-samples): **0 contacts and 0 dips under a rule between samples, 0 unresolved, 0 paths failing at their
samples**. Largest arc per interval: links 8.30 mm, tines 7.08 mm, wafer 7.18 mm (with the level-drawn paddle a tine
point had moved 126 mm in one interval, item 3). The
smallest static parts: the PRS-T2P probe needles (32, 0.09 × 0.09 × 0.9 mm), the PRS-T1S balls and magnet (2 mm), the
T1S-MOV parts (0.71 × 1.2 × 3.0 mm), the ARM-RCK PEEK balls (3.97 mm); static parts that would fit inside a closed
moving piece: 35 (the 0.6 mm wafer prism), 85 (a 3 × 10 × 72 mm tine box), 383 (the tool cylinders), 384 (the docking
nose). A part inside a closed non-convex mesh is not detectable by distance; the sampling proof is what excludes it on
the stored paths.

### 8.11 Run performance read-out, arm timing selector and run trajectory ([MCORE-261](https://plane.raybello.com/voltpak/browse/MCORE-261/), 2026-12-24)
Goal: run any test-vehicle (TV-1) or e2e recipe from SW-UI or the API / CLI, end to end on the simulated cell, and see
how it performed. Nothing new is checked: the read-out is what the twin already measured on every move (8.3), kept
per step and summed per run. PM-approved interface additions (§10.2, §16 Q20).

**Read-out** (`performance.py`; `POST /plan` per motion, per step `perf` and a run `summary`; `GET /runs/{id}/performance`):
* **Virtual cycle time** `cycle_s`: the run's first step start to its end, on the cell clock. A simulated cell
  started by `mcore-orc run` reads 0.6 s at the first step (IOB settle, `IobSim.start`), so the clock at the end
  (`virtual_end_s`, what 8.5 quotes as "virtual cycle") is `cycle_s` + 0.6 s there. On a served cell the clock keeps
  running between runs; `cycle_s` is the number to compare.
* **Tightest clearance (least slack to its rule)** (API field `min_clearance`, name kept for compatibility): over
  the closest approach of every pair of a moving body with the cell (stations, fixed structure, walls, deck, detector
  keep-outs), the pair with the least slack = distance − rule; per motion, then per step (with the motion it is on),
  then per run (with its step). Designed fits (no rule) are left out; a far-field bound row is marked `bound` (the
  true distance is at least that). It is **not the smallest distance**: on TV-1 the run's tightest pair is the wafer
  at 11.24 mm from the raised CTS lid (rule 10, slack 1.24 mm), while step W01.to_pal2 has the fork 1.25 mm from the
  CUR-HOT M02 plate (rule 0, slack 1.25 mm): closer, but with more slack. Label changed from "Smallest clearance"
  after the PM review of PR #131 (2026-12-24).
* **Arm self clearance** (`min_self`): the same over the SELF pairs, without the near pairs (links i, i+2: contact
  only, proven by the static certificate of 8.3). The self check stops at the first lower bound that clears its rule,
  so a SELF value is a lower bound. Without this split the near pairs (bound rows at 0.00 mm, rule 0) were always
  the "smallest".
* **Tilt**: the largest paddle tilt from level on the checked samples while a wafer is on the fork
  (`CheckResult.tilt_max_deg`, Python and native through `Twin._with_tilt`), against `rules.wafer_paddle_tilt_deg`.
* **Slip: null, never 0.** The SW-ORC twin has no wafer slip model (slip needs the friction cone with the path's
  accelerations; only the Isaac Sim training package evaluates it). The tilt bound is the twin's retention rule.
* **Amber and red**: counts of motions and steps. Every amber or red still refuses the move (8.3); in a completed run
  both are 0 by construction, so a non-zero count can only come from a dry run or a refused step.
* At run time the engine keeps every twin check of a step (`Cell.motion_log`: station plans in `validate_plan`, every
  transit in `plan_transit`) and stores the read-out with the step (`steps.motion_json`); a refused step keeps the
  failing check as before.

**Arm timing selector** (`timing.py`; owner decision 2026-12-23):
* **classic** is the default and the only working option: every segment at its speed-class cap or the joint-speed
  cap, whichever is slower, i.e. the fastest timing the caps allow and exactly the simulator's earlier law
  (`test_classic_is_the_old_timing_law`). The baseline the trained speed controller is measured against.
* **Hook for the trained policy** (the RL training PR, done last; the Gen 2/3 checkpoints are not used, they predate
  the geometry change of #129): any object with `name`, `description` and
  `durations(points_rad, speed_mm_s, tool_model) -> list[float]`, registered with `timing.register()`. The slot
  `rl-policy` is listed by `GET /timings` as unavailable until a policy registers under it.
* `POST /plan`, `POST /runs` `{"timing": name}`, `mcore-orc run|plan --timing name`, `mcore-orc timings`. An unknown
  or unavailable name is refused (400, with the valid names); it is never replaced by classic. The run record keeps
  the timing (`run_meta`); a resumed run keeps its timing.
* Safety: the speed-class clamp (§7) holds for every timing.
* The dry-run estimate `est_s` stays the serial plan estimate at the caps (classic); a slower timing only adds to it.

**Run trajectory for 3D playback** (`trajectory.py`; `GET /runs/{id}/trajectory?max_frames=`):
* While a simulated run executes, `TrajectoryRecorder` (a clock stepper) samples `Cell.snapshot()` on the virtual
  clock: at most 10 frames per virtual second, and only when something changed (a joint by > 0.01°, a tool, a wafer,
  a lid or the shutter, the PackML state, an alarm). Lids and shutter are read back from the IOB every virtual second.
  The engine stores the frames at the end of the run (`frames` table).
* The endpoint adds `arm.bodies` (the bench 4×4 of every moving body, `twin.export.body_poses`, as `/ws/state`) and
  thins to `max_frames` keeping every frame where a tool, wafer, lid or state changes. SW-UI asks for 8,000.
* Size: e2e-smoke 3,650 frames (3.2 MB run record), TV-1 slot 1 16,034 frames (13.9 MB), **TV-1 slots 1-2
  33,121 frames (28.8 MB run record)**, about 0.9 kB per stored frame; wall time of the 2-wafer run 6 min 19 s.
* Real (wall-clock) runs record no trajectory; the live stream and its replay buffer show them. Run records written
  before MCORE-261 load unchanged (no frames, timing classic, steps without a read-out).

**Verified on the three runs of the #129 re-plan** (this machine, Python checker, stored transits, `mcore-orc run
--report`; `tests/test_e2e.py` and the SW-UI Playwright project `recipes` assert the same numbers):

| run | state | clock at end (8.5) | `cycle_s` | plan est. | tightest clearance to the cell, least slack to its rule (rule) | arm self (rule) | max tilt / bound | amber / red | frames |
|---|---|---:|---:|---:|---|---|---:|---:|---:|
| e2e-smoke slot 1 | Complete | 1,185.0 s | 1,184.4 s | 1,204.3 s | wafer to CTS-SPN lid (M07), 11.24 mm (10), step W01.to_cts, place CTS-SPN | base_link to fork-tines ≥ 5.04 mm (5) | 28.9° / 30° | 0 / 0 | 3,650 |
| TV-1 slot 1 | Complete | 4,307.5 s | 4,306.9 s | 4,038.8 s | the same pair, 11.24 mm (10) | ≥ 5.04 mm (5) | 28.9° / 30° | 0 / 0 | 16,034 |
| TV-1 slots 1-2 | Complete | 7,130.3 s | 7,129.7 s | 8,052.4 s | the same pair, 11.24 mm (10) | ≥ 5.04 mm (5) | 28.9° / 30° | 0 / 0 | 33,121 |

The clock at the end matches 8.5 exactly for all three; `cycle_s` is 0.6 s less for the reason above. The timing
change is a refactor of the same law, so no cycle time moved.

## 9. Recovery and the run record (R04, R05)

### 9.1 Recovery
* **Pause / resume:** PackML Hold → Held → Unhold. A refused or failed step holds the run with an alarm; Unhold
  retries that step after the operator has fixed the cause.
* **Abort to a safe state:** the arm stops (Cat 1 itself is hardware), station processes are cancelled, both
  spindles get a controlled stop (`rpm_set 0`), the heater set point goes to 0, the WET shutter closes, the FFU goes
  back to normal; each command that the IOB refuses is logged, nothing is forced. Aborting → Aborted, Clear →
  Stopped.
* **Resume from the last completed step:** after each step the run record stores the cell-model snapshot and
  `last_done`; `resume_from_record()` (API `POST /runs/{id}/resume` when not Held) restores the model and continues at
  `last_done + 1`.

### 9.2 Run record (SYS-019)
SQLite `runs.db` (tables `runs`, `steps`, `setpoints`, `measurements`, `images`, `events`, `devmode`) + PNG images
under `data/runs/<run_id>/`. A run row carries the recipe name, version and SHA-256, mode, operator, simulated flag,
lot diameter and slots; each step row its arguments, result, refusals and twin result; events include every PackML
transition, alarm, station process (start/end) and safe-state action. `GET /runs/{id}/report` gives the HTML report
(SW-UI renders its own, SW-UI-R02). MCORE-261 (§8.11) adds `run_meta` (per run: timing, dry-run summary, trajectory
size) and `frames` (the simulated run on the virtual clock); both are created on open, so older `runs.db` files load,
and a done step's `motion_json` now holds its twin read-out (`{"motions": [...], "perf": {...}}`).

## 10. Interface for SW-UI (ICD-06 §6.7 successor, R06, R29–R32)

### 10.1 Transport and access (R32)
* REST + WebSocket on the cell PC, `http://<cell>:8000/api/v1`, bound to all interfaces: Ethernet, Wi-Fi, and a
  **direct USB-C cable as a network link**. An N100-class PC is a USB host only, so a host-to-host link needs either
  USB4/Thunderbolt networking on both ends or a USB-C Ethernet adapter on the cell PC giving a dedicated wired link
  with a fixed link-local address; recommendation in Q2.
* Login `POST /auth/login` → bearer token (256-bit random, 12 h, revoked at logout); PBKDF2-SHA256 240 000 iterations
  with a per-user salt (`users.yaml`, `mcore-orc add-user`); roles viewer < operator < engineer. WebSockets take the
  token as `?token=`. TLS: Q2.
* **Control lock:** one controlling session, viewers unlimited; take-over as R31 (10 s to refuse, ≥ 5 s disconnected
  holder, engineer force), every event logged and broadcast on `/ws` (`type: control`).

### 10.2 REST resources
| Method | Path | Purpose | Role / lock |
|---|---|---|---|
| GET | `/health`, `/openapi.json` | liveness, the authoritative API description | none |
| POST | `/auth/login`, `/auth/logout` | session | none / any |
| GET, POST | `/control`, `/control/acquire {force}`, `/control/respond {allow}`, `/control/release` | control lock | operator |
| GET | `/status` | `packml.state`, `packml.mode`, allowed commands, safety inputs, active run, alarms, twin warnings | viewer |
| GET | `/stations`, `/stations/{id}` | station state, wafer and tool locations | viewer |
| GET | `/schemas`, `/schemas/{name}` | published JSON Schemas (recipe, sequence, graph) | viewer |
| GET | `/actions` | action catalogue with each action's JSON Schema and allowed modes | viewer |
| GET, POST | `/recipes`, `/recipes/{name}?version=`, `POST /recipes` (upload) | versioned recipes; an upload with a built-in's name and version but other content is refused (409: upload it under a new version) | viewer / operator |
| POST | `/sequences/compile {kind: json\|script\|graph, source}`, `/sequences/upload` | compile to a step list, errors with field paths; `.yaml` / `.yml` uploads are parsed as YAML (a recipe there is refused with "upload it with POST /recipes") | viewer |
| POST | **`/plan`** `{steps}` or `{recipe, version?, cassette_slots, wafer_d_mm}` | **dry run**: per step `status` ok/amber/red, `errors`, `checks`, `motions[]` with `violations[]` (pair, part, distance, rule, status) and `parts[]` to colour, `est_s`; nothing moves (R29) | viewer |
| POST | `/runs` `{recipe, version, cassette_slots, wafer_d_mm}` (Production) or `{steps}` (Manual/Maintenance) | start; a free sequence must pass the dry run first | operator + lock |
| GET | `/runs`, `/runs/{id}`, `/runs/{id}/report` | record, steps, HTML report | viewer |
| POST | `/runs/{id}/pause`, `/resume`, `/abort`, `/command {Hold\|Unhold\|Abort\|Clear\|Reset\|Stop}` | PackML commands; resume = Unhold or resume from the record | operator + lock |
| POST | `/mode {Production\|Manual\|Maintenance}` | unit mode; Maintenance only with the key switch (IOB) | operator + lock |
| POST | `/manual/action {action, args}`, `/manual/jog` | one validated, interlocked action (Manual/Maintenance) | operator + lock |
| GET, POST | `/alarms`, `/alarms/ack` | active and history | viewer / operator |
| GET | `/cameras/{role}/frame` | latest PNG | viewer |
| GET | `/cameras/stats` | `{source: isaac\|synthetic, roles: {role: {frames, fps, bridge_to_orc_ms_p50}}}` while the Isaac Sim camera bridge runs ([MCORE-270](https://plane.raybello.com/voltpak/browse/MCORE-270/)) | viewer |
| GET | **`/twin/scene`**, `/twin/assets/{UNIT}.glb` | the app's 3D scene: per unit the 4×4 placement, GLB URL (same files as assemble_cell), envelope, articulations, tool units, rules | viewer |
| POST | `/sim/speed?speed=` | simulated cells only: clock speed factor (≥ 1e6 = as fast as it computes) | operator + lock |
| GET | **`/timings`** | the arm timings: `classic` (default, the only working one), `rl-policy` listed unavailable (schema `timings`; §8.11) | viewer |
| GET | **`/runs/{id}/performance`** | the run's read-out: `cycle_s`, plan estimate, timing, per step the tightest clearance to the cell and to the arm itself against its rule, tilt / bound, slip (null), amber / red; `summary` (schema `performance`) | viewer |
| GET | **`/runs/{id}/trajectory?max_frames=`** | the simulated run as `/ws/state` frames with `arm.bodies`, for 3D playback; every hand-off frame kept (schema `trajectory`) | viewer |

**Recipe versions on `/plan` (MCORE-261, PM-approved 2026-12-25).** `POST /plan` takes an optional `"version"`
(schema `plan-request`): an upload of that version (`POST /recipes`), else the built-in if it has that version, else
404 naming the versions the cell has. Without `version` it plans the built-in, as before. Every recipe plan answers
`recipe: {name, version, sha256, source: built-in | upload}` (schema `plan-result`), and `POST /runs` answers the same
`recipe`, so nothing is planned or run silently; the run record keeps name, version and SHA-256 as before. The plan a
run reuses is keyed by the resolved recipe content (name, version, SHA-256, slots, diameter), not by the name. Recipe
names and versions are checked against the recipe schema patterns (name `^[a-z0-9][a-z0-9_-]{1,40}$`, at most 60
characters; version `^\d+\.\d+\.\d+$`, at most 20) on `/plan`, `/runs` and `GET /recipes/{name}?version=` before
they reach a file path: anything else answers 422. plan-request and run-request publish the same rules, and a test
keeps the pydantic models and the schemas in step. This is
what the SW-UI recipe builder uses to dry run and run a recipe it saved (`docs/software/recipe-builder.md`); tests
`tests/test_recipe_versions.py`. No requirement or ICD-06 text changed.

`POST /plan` and `POST /runs` take an optional `"timing"` (default classic; an unknown or unavailable name: 400 with
`valid`); the plan answers with `timing`, a `summary` and per step `perf`, per motion `min_clearance`, `min_self`,
`tilt_deg`, `tilt_bound_deg` (schemas `plan-request`, `run-request`, `plan-result`). Added for
[MCORE-261](https://plane.raybello.com/voltpak/browse/MCORE-261/), PM-approved 2026-12-24 (§16 Q20); all optional and
backward compatible, no requirement or ICD-06 text changed.

### 10.3 WebSockets
* **`/ws/state?hz=30..60`** (R30): one JSON frame per tick, `{"type":"state","hz":..,"data":{t, seq,
  packml:{state, mode}, arm:{joints_deg, tcp_mm, tool, parked, moving, speed_class, fault},
  stages:{fine_mm, coarse_mm}, stations:{<id>.lid, <id>.lid_state, CUR-HOT.temp_c, CTS-SPN.rpm, WET-EXH.shutter,…},
  wafers:{id: location}, tools:{name: location}, alarms:[…]}}`. The same frame for real and simulated runs; a slow
  client drops frames. The test asserts > 25 Hz delivered with 60 Hz requested over 30 frames.
* **`/ws`** events: `step` (start/done/refused with index, id, action, wafer, t0, t1), `process` (station, name,
  wafer, t0, t1), `packml`, `alarm`, `control`, `wafer`, `tool`, `safe_state`.
* **`/ws/camera/{role}`** ([MCORE-270](https://plane.raybello.com/voltpak/browse/MCORE-270/)): every new frame of one
  ICD-06 camera as one binary message, `uint32 BE header length | JSON header | gray8 pixels`; the header carries
  `frame_id`, `w`, `h`, `t_glass_ns` (when the renderer or camera delivered the frame), `t_orc_ns`, `t_send_ns`. Live
  frames come from the Isaac Sim bridge (`serve --sim --isaac-cameras HOST:PORT`, `devices/isaac_camera.py`); without
  it the synthetic `CameraSim` frame is sent at 2 Hz in the same format (`synthetic: true`). `tests/test_isaac_camera.py`.
  `serve` runs uvicorn without WebSocket per-message deflate: compressing the noisy camera frames cost ~40 ms per
  frame (measured, MCORE-270), more than the < 50 ms glass-to-UI budget allows.

### 10.4 What the app needs that it gets here
Guided mode = `POST /runs {recipe}` in Production and the step/packml events; advanced mode = Manual + `/plan` +
`/runs {steps}` or `/manual/action`; highlighting = `/plan` `status` per step and `parts[]` per motion (red contact,
amber below rule); 3D twin = `/twin/scene` + `/ws/state`; signal monitoring = events + `/stations`; simulation =
the same endpoints on a simulated cell (`mcore-orc serve --sim`), clock speed from `/sim/speed`; how a run performed =
`/runs/{id}/performance`, and its playback in the 3D view = `/runs/{id}/trajectory` (§8.11).

## 11. Requirement trace

| Req | How it is met | Evidence |
|---|---|---|
| SW-ORC-R01 | async drivers for IOB, MCB-A/B/C, TMB, arm, cameras; simulators for each; the IOB one is the FW-IO simulator | §5; `tests/test_devices.py`, `test_interlocks.py` |
| SW-ORC-R02 | versioned YAML recipes with step, station, args, pre, post; schema + per-action schema | §6.1; `test_recipes.py` |
| SW-ORC-R03 | PackML unit + wafer/tool/station machines; every step re-planned, twin-checked and interlocked before it runs | §4, §7; `test_engine.py`, `test_interlocks.py` |
| SW-ORC-R04 | Hold/Unhold, Abort to a safe state, resume from the last completed step | §9.1; `test_engine.py` |
| SW-ORC-R05 | SQLite + PNG run record with recipe hash, set points, measurements, images, events | §9.2; `test_e2e.py` |
| SW-ORC-R06 | REST + WebSocket (FastAPI), OpenAPI at `/api/v1/openapi.json` | §10; `test_api.py` |
| SW-ORC-R07 | ruff + pytest + coverage ≥ 80 % in `code-units`; e2e-smoke and the full TV-1 flow run in simulation in CI | §12; 49 tests pass, line coverage 92.0 % (CI gate 80 %), TV-1 and e2e-smoke complete in simulation |
| SW-ORC-R08 | dock rules incl. side slide-in, OPEN on SEATED, 1 s NOT SEATED abort, rails, WP check, EMPTY + no ID for wafer hand-off | §7; `test_twin.py::test_dock_path_margin`, `test_e2e.py::test_tv1_full_run_one_wafer` |
| SW-ORC-R09 | per tile: coarse move, `M122` read-back, (target − actual) added to every board-A XY of the tile | `actions.Scribe`; TV-1 e2e asserts offsets |
| SW-ORC-R10 | soft bake N+1 before cure N (scheduler + check); air S2 check for CUR moves; set point = recipe + offset | §6.2, §7; `test_recipes.py` |
| SW-ORC-R11 | WET hand-off: shutter open only between the staging poses outside the band, window 12.40 s (place) and 12.42 s (pick) for every WET hand-off of e2e-smoke and TV-1 with 1 and 2 wafers (max 12.42 s; planned in-band motion 11.3 s + 2 × 0.5 s shutter strokes): 0.4 s over the 12 s target, 2.6 s under the 15 s guard, 7.6 s inside the 20 s auto-close ≤ 20 s (15 s guard with retract, target 12 s), dispense interlock, daily proof test | §7; `test_interlocks.py::test_wet_ready_and_fan_proof`, `test_wet_window.py` (window, band, forced slow hand-off retracts before the auto-close), `test_e2e.py` |
| SW-ORC-R12 | re-prealign after the bake (flow), no PRS fine step > 1000 rpm (`coater_slow`) | §6.2, §7; `test_interlocks.py` |
| SW-ORC-R13 | first pick → WIO-PAL (plan refuses otherwise); flat-critical PRS steps need a wafer straight from WIO-PAL; `pick(offset)` | §6.2; `test_engine.py::test_dry_run…`, `test_recipes.py` |
| SW-ORC-R14 | `cur_lid_closed` before every WIO move; the WIO prep closes the lid | §7; `test_interlocks.py` |
| SW-ORC-R15 | `wafer_d_mm` required; `seat_shift` (+0.306 / −0.305 mm); \|R − R_lot\| > 0.1 holds | `actions.seat_shift`, `Prealign`; `test_recipes.py`, `test_api.py` |
| SW-ORC-R16 | touch check at the first pick (S5), empty slot recorded; returns 3 mm short | `actions.handoff`, `poses.wafer_path` |
| SW-ORC-R17 | `carrier_ok` | `test_interlocks.py` |
| SW-ORC-R18 | local fiducial re-acquired after the last coarse move in dispense, place, probe | `actions._reacquire` |
| SW-ORC-R19 | tool change sequence and side slide-in, rock mandatory | §7; `poses.tool_path`, `actions.DockTool/UndockTool` |
| SW-ORC-R20 | 5 tools / 5 slots; ID decode; teach tool code 6 refused in Production | `model.py`, `actions.CoupleTool`; `test_model.py` |
| SW-ORC-R21 | hand-off paths from placements `handoffs:` with WET A 25 / 143 mm, CTS A 20 / 68° / turned retreat, CUR 135° / 90 mm, WIO retreats | `poses.wafer_path`; `test_twin.py` |
| SW-ORC-R22 | station preparation + `cts_ready`, `wet_ready`, `cur_lid_open`, `cur_pick_cool`, `dock_empty`, `arm_parked` | §7 |
| SW-ORC-R23 | DI check before wet steps; drains/dispense refusals raise alarms; no WET in Maintenance | §7; `test_interlocks.py` |
| SW-ORC-R24 | cure process with the clean step (lid open, purge, 2 min) and cool to ≤ 58 °C | `actions.Cure` |
| SW-ORC-R25 | safety inputs in every step; hold on trip; door-request sequence (04-build wiring) | §7; `test_engine.py` (e-stop hold) |
| SW-ORC-R26 | read-back mandatory, `"unavailable"` = `ORC_READBACK` | §7; `test_interlocks.py::test_readback_unavailable_is_a_fault` |
| SW-ORC-R27 | twin from the same CAD exports + placements + ARM-INT model; pair rules; refusals in every mode | §8; `test_twin.py` |
| SW-ORC-R28 | python-fcl benchmarked vs BRepExtrema: conservative, ≤ 0.37 mm, 60×; 10 ms per pose, ≈ 2.2 s per 500 mm path | §8.4; `calcs/twin_benchmark.out.md` |
| SW-ORC-R29 | `POST /plan` per-step result with pairs, distances, parts | §10.2; `test_api.py`, `test_engine.py` |
| SW-ORC-R30 | `/ws/state` 30–60 Hz | §10.3; `test_api.py` (rate asserted > 25 Hz at 60 requested) |
| SW-ORC-R31 | PackML modes; control lock with take-over rules | §2.1, §10.1; `test_packml.py`, `test_api.py::test_control_lock_takeover` |
| SW-ORC-R32 | REST + WS on all interfaces; login, roles, tokens, PBKDF2; no override of hardware | §10.1; `test_api.py` |
| SW-ORC-R33 | PackML states, commands, modes; OPC UA names; deviations D1–D3 | §2 |
| SW-ORC-R34 | SimClock + simulators; the same engine and record; streamed on the same WS | §3.2; `test_e2e.py` |
| SW-ORC-R35 | published JSON Schemas; errors with field path; upload type/size/content checks | §6.3; `test_sequences.py`, `test_api.py` |
| SW-ORC-R36 | JSON, MSL, node graph → one step list → dry run | §6.3; `test_sequences.py` |
| SW-ORC-R38 | fixed structure (ARM-INT, FRM-BAS, FRM-ENC, ELC in reach) as hard bodies by part name, rule per station, only the link1 mount contact excluded | §8.8; `test_structure.py` |
| SW-ORC-R37 | arm self-collision on the vendor B601-DM meshes in every pose, path, dry run and planner query; start-up validation of park and stored transits | §8.7; `test_selfcol.py` |

## 12. Test strategy and CI (R07)
`02-design/orc` is a pyproject package with `tests/`, so the repo-level `code-units` workflow runs `ruff`, `pytest`
and `--cov-fail-under=80` on every PR (as for FW-IO and SW-VIS). The FW-IO simulator is compiled from the firmware
sources by its own `build_host()` on the CI runner (g++), exactly as the FW-IO tests do. Suites: unit
(`test_packml`, `test_model`, `test_sequences`, `test_recipes`, `test_devices`), simulator integration
(`test_interlocks`, `test_engine`), twin (`test_twin`), API (`test_api`, FastAPI TestClient incl. WebSockets), and
end to end (`test_e2e`: e2e-smoke and the full TV-1 flow for one wafer on the simulators), and the WET shutter window
(`test_wet_window`: window and band on a WET pick, and a forced slow hand-off that retracts before the 20 s auto-close).
Result at this commit (local, Python 3.12): **49 passed, line coverage 92.0 %**, ruff clean, 5 min 40 s including
the e2e-smoke and the full TV-1 runs (free-transit legs loaded from `twin/data/transits.json`; without it the planner
re-plans them, ≈ 10–15 min once).

MCORE-261 (§8.11) adds `tests/test_timing_perf.py` (classic = the earlier timing law for every speed class, the
catalogue and the 400-style refusals, the speed-class clamp against a policy stub that asks for 10×, a 2× slower stub,
NaN and wrong-length outputs refused, the read-out helpers, the shared schema definitions, a manual run with its
read-out and bounded trajectory checked against the schemas, an old run record without frames, the trajectory
thinning), `test_api.py::test_timings_performance_and_trajectory`, and in `test_e2e.py` the cycle-time checks of
e2e-smoke, TV-1 slot 1 and a new TV-1 slots 1-2 run (`CLOCK_END_S`: 1,185.0 / 4,307.5 / 7,130.3 s at the end, the
#129 re-plan; ≈ 2, 5 and 6 min wall time here).

## 13. Visuals
* `img/packml_state_model.png`, `img/cell_state_machines.png`: state machines (§2.1, §4).
* `img/wafer_sequence.png`: sequence of one wafer through the e2e-smoke flow.
* `img/gantt_e2e_smoke.png`, `img/gantt_tv1_1wafer.png`, `img/gantt_tv1_2wafers.png`: timelines of the simulated
  runs, drawn from their run records (`calcs/diagrams.py --runs`).
* `calcs/intake_visuals.py` (MCORE-54 intake PR, from the twin bodies, `config/twin.yaml` and the cell CAD) writes:
  - `04-build/img/keepout_detectors.png`: the jog refusal at each detector box;
  - `04-build/img/handoff_retreat_check.gif`: the CTS coater retreat walked sample by sample against the WET wall;
  - `04-build/img/arm_atc_park_twin.png`: the ARM-ATC export on the twin arm at park, before and after MCORE-246.

* MCORE-261: the runbook [Run a test vehicle or e2e recipe](../../../../../docs/software/run-a-recipe.md) shows the
  flow and the read-out from the live app and the recorded runs (`docs/software/tools/runbook_visuals.sh`:
  `docs/software/img/runbook/rb-01` … `rb-06`).

![Performance read-out of TV-1 slot 1 in SW-UI](../../../../../docs/software/img/runbook/rb-03-performance-readout.png)

![Tightest clearance per step (least slack to its rule)](../../../../../docs/software/img/runbook/rb-06-clearance.png)

![Detector keep-out: free jog refused before the box](../04-build/img/keepout_detectors.png)

![Hand-off retreat, whole-path check](../04-build/img/handoff_retreat_check.gif)

![ARM-ATC at the seated park on the twin arm](../04-build/img/arm_atc_park_twin.png)

![One wafer, sequence](img/wafer_sequence.png)

![e2e-smoke timeline](img/gantt_e2e_smoke.png)

![TV-1, one wafer](img/gantt_tv1_1wafer.png)

## 14. Cost, fabrication, Carvera
Code unit: **BOM $0 vs allocation $0** (`00-program/bom/cost-allocations.md`); no bom.csv, no made parts, no
Carvera-milled parts. The USB-C link option of Q2 may add a ≈ $20 adapter to the cell PC (ELC-PWR / PGM-BOM).

## 15. Intakes and changes asked of other units
* PGM-REQ (MCORE-168): ICD-09 §9.7 "Arm keep-out" now gives the taught-path distances of ELC-PWR calc N after the
  MCORE-257 mirror, 140.2 / 88.6 mm (were 127.6 / 165.7 mm). This was a text-only refresh, approved by the owner
  2026-12-23 and made in this PR. The keep-out boxes follow §9.7 (detector + 30 mm), unchanged.
* PGM-REQ ([MCORE-61](https://plane.raybello.com/voltpak/browse/MCORE-61/)): ICD-06 §6.7 replaced by §10 of this
  design (C9: `wafer_d_mm`); ICD-03 §3.4 WET A 25 and WIO retreats (C1, C2); ICD-02 §2.9 rule 6 rock mandatory and
  side slide-in (C5, C6); ICD-01 §1.3 rack slots (C3); plan v1.2 row 48 code 6 (C4).
* ARM-RCK / ARM-INT: F1 (slot-5 cradle in the CTS/WET paths), F6 (dock yaw).
* WIO-CAS / ARM-WEE: F2; ARM-WEE: F3 (fork STEP for the twin); CTS-SPN: F4; WET-BNC / WET-EXH: F5.
* PRS units (PRS-MFR, CXY, FST, CHK, OPT, DCK, T1S): write `cad/export/<UNIT>.glb` per ADR-0018 so the twin's STEP
  cache can go (Q7).
* ARM-INT (for information, [MCORE-271](https://plane.raybello.com/voltpak/browse/MCORE-271/)): the link point model
  (`calcs/data/b601dm_collision_points.csv`) does not enclose the vendor link meshes (up to 28.8 mm on link2). The twin
  no longer relies on it alone (§8.3); ARM-INT's own checks that use it should know.
* ARM-INT / CTS-SPN / PGM-REQ ([MCORE-265](https://plane.raybello.com/voltpak/browse/MCORE-265/) Step 0): the park
  cradle P07–P09 sits inside the ICD-01 §1.7 CTS zone and overlaps the coater (base plates 45,785 mm³, lid arm M08 on
  the link3 column); ICD-01 has no cradle allocation. Options with the owner (PM, 2026-12-19).

## 16. Questions and PM decisions

| # | Question | Recommendation | PM decision 2026-12-15 (review round 1) |
|---|---|---|---|
| Q1 | Free transits between stations were never planned by a unit; the twin plans them through the park pose (RRT, stored and re-checked). Accept this, or ask ARM-INT to teach a fixed via-point set? | Accept for rev 1: the stored legs are reviewable data, re-checked on every load; ARM-INT teaches the end points in 04-build and the planner keeps the transits valid when a placement changes | Accepted: transits planned through park, stored as reviewable data and re-checked on load; ARM-INT teaches the end points in 04-build |
| Q2 | USB-C link: an N100 PC is a USB host only. USB4/Thunderbolt networking needs it on both ends; else a USB-C Ethernet adapter (~$20) on the cell PC as a dedicated wired link. TLS on the LAN? | USB-C Ethernet adapter on the cell PC (works with any laptop), fixed link-local 169.254.42.1; TLS with a self-signed cell certificate pinned by the app in 04-build | Accepted: USB-C Ethernet adapter on the cell PC, fixed link-local address, program BOM line ~$20 (no order; PGM-BOM intake [MCORE-231](https://plane.raybello.com/voltpak/browse/MCORE-231/), the master BOM is generated); TLS with a pinned self-signed cell certificate in 04-build |
| Q3 | Offer an OPC UA endpoint in rev 1? | No (§2.2); keep the OPC UA names so an `asyncua` gateway can follow without engine changes | Accepted: no OPC UA endpoint in rev 1; OPC UA names kept |
| Q4 | MCB-C prealign call: WIO-PAL Q9 names `align/run`, `align/state` (JSON-style paths) on a G-code board | FW-MOT adds `M130` (scan, report `R DX DY FLAT`) / `M131` (state); SW-ORC already speaks it | Accepted: FW-MOT adds M130/M131 ([MCORE-230](https://plane.raybello.com/voltpak/browse/MCORE-230/)) |
| Q5 | The twin's fork is the ARM-INT allocation (finding F3) | ARM-WEE exports the fork in the flange frame (`ARM-WEE_flange.glb`); the twin loads it and the `cts-lid-arm-int-neck` allowance is removed | Accepted: ARM-WEE exports the fork in the flange frame; `cts-lid-arm-int-neck` stays only until then and is logged on every run. **Done ([MCORE-38](https://plane.raybello.com/voltpak/browse/MCORE-38/)):** SW-ORC tessellates the ARM-WEE export STEP (Fm) itself and places it with the ARM-WEE frame definitions (no new ARM-WEE file); allowance removed |
| Q6 | Amber (below rule, no contact) refuses the move in every mode. Allow an engineer override in Maintenance? | No: an amber move is re-taught or the rule changed by ADR; Maintenance keeps the same refusals | Accepted: no override of amber or red in any mode; re-teach or change the rule by ADR |
| Q7 | The PRS units have no GLB export yet; the twin uses a committed tessellation cache (0.58 MB) | PRS units write `cad/export/*.glb` at their next design change (ADR-0018); the cache stays until then, checked by hash | Accepted as recommended |
| Q8 | S2 "air low" threshold for keeping the arm out of CUR (ICD-07 gives the 5 bar supply, no threshold) | 400 kPa (4.0 bar) until FRM-BAS/ICD-07 states the S2 switching point | Accepted: 400 kPa until ICD-07 states it |
| Q9 | Real-cell device factory (`Cell.real()`: serial ports by udev role, vendor SDKs) and the SF-11 door-request wiring are 04-build work | Accept: they are the build-stage tasks, the drivers and checks are done | Accepted: `Cell.real()` and SF-11 wiring are 04-build tasks |
| Q10 | units.yaml gives SW-ORC gate M4; the dispatch said M3 (C10) | Keep M4; the M3 interlock matrix (SAF-HAZ-R03) can already run on the simulator | Accepted: keep M4 |
| Q11 | WET hand-off ≤ 20 s vs the FW-IO 20 s shutter auto-close (F7). With the shutter opened before the transit to the 143 mm entry point (the wafer is in the shutter band there) and closed after the return to park, the simulated hand-off takes ≈ 33 s even at 100 mm/s through the opening | (a) ARM-INT teaches a **pre-entry pose outside the shutter band** (wafer edge x ≥ 307) reached by a non-straight approach: the straight extension of the WET-BNC line beyond ≈ 158 mm swings link4 within 20 mm of the PRS-MFR column (twin); the shutter then opens only for the straight in/out (≈ 10 s); (b) 100 mm/s through the opening (`opening` speed class, implemented; clearance 6.2 mm, ARM-INT stop distance ≈ 4.5 mm at 100 mm/s, confirm in 05); (c) FW-IO auto-close 30 s as a backstop. Until then the engine detects an auto-close during a hand-off and raises `ORC_SHUTTER_AUTOCLOSED` | Changed by the PM: FW-IO stays at 20 s; staging poses outside the band, 100 mm/s through the opening, window timed from the open command to the closed read-back, target ≤ 12 s, 15 s guard with retract (implemented, §7) |
| Q12 ([MCORE-266](https://plane.raybello.com/voltpak/browse/MCORE-266/)) | With the true paddle frame (§8.10) the stored wafer transits tilted the paddle up to 105.7° (65° at the hub; vacuum-assisted hold). Should SW-ORC transits with a wafer bound the paddle tilt? ARM-INT: the wafer never slips on the paddle | Bound at 30°: every recipe plans, cycle times 1–2 % shorter (§8.10 cost table); 6.84° (friction-only) is infeasible with this layout | **Owner decision 2026-12-19:** bound the paddle tilt on every transit with a wafer, `rules.wafer_paddle_tilt_deg`, start at 30°; the final number from the cost table (coordinator, before merge) |
| Q13 ([MCORE-266](https://plane.raybello.com/voltpak/browse/MCORE-266/), open interface item, 2026-12-20; tracked in [MCORE-273](https://plane.raybello.com/voltpak/browse/MCORE-273/)) | **Path execution vs the 0.5 mm plan margin.** `ArmDriver.move_path` sends a waypoint path with a speed class; `ArmSim` executes it at constant segment speed with instantaneous corners (no dynamics). The twin proves that polyline, and `Twin.PLAN_MARGIN` (0.5 mm) is a sampling margin, not a tracking budget. In simulation (isaac-rl Phase 4, PhysX), a drive given 50 ms step targets left the polyline by up to 8 mm. With a 240 Hz target ramp, a velocity target and an inverse-dynamics feedforward it stayed within 0.03 mm (exact model). With the feedforward model wrong by ±15 % (masses / inertias) / ±10 % (payload) it was 5.9 mm. How the real B601-DM is commanded at that rate is not specified (ARM-INT design §10 Q10: the drives run MIT / position mode, the SDK holds a 2 ms loop; no setpoint streaming, velocity target or torque feedforward call in ICD-06 §6.5) | Raise with ARM-INT (Q10) and PGM-REQ (an ICD-06 §6.5 streaming call). Until the bench measures the real tracking error (04-build, `isaac-rl/scripts/p4_tracking.py` on the encoder log), treat every Phase 4 tracking number as simulation. If the real error exceeds 0.5 mm, either widen the planner margin to the measured tracking budget (`twin.yaml` `rules.plan_margin_mm`, read by the Python and the native planner; its share of usable references and planner failure rate at 1, 2 and 6 mm is in isaac-rl `runs/p4/studies/margin_study.json`) or execute paths with the streaming interface | Open: [MCORE-273](https://plane.raybello.com/voltpak/browse/MCORE-273/) (bench tracking, gravity model, drive interface spec, plan margin from measured data) |
| Q14 ([MCORE-266](https://plane.raybello.com/voltpak/browse/MCORE-266/), 2026-12-20) | **Arm motion: what the learned policy may change.** The Phase 4 policy with a position residual about the planned reference was gated by offset <= margin / S, a bound at the sampled profile points only (every 1.5°; recipe-0018 counterexample: exact static margin 3.4 to 2.2 mm within 0.2°, worst −0.91 mm on 7 episodes at refine 100 mm). The Gen 1 / 2 safety results rest on the native grading with the interval proof. With the measured margins the gate was active on 100 % of steps and the cycle did not move (4.82 s against 4.75 s at zero offset) | A speed-only policy (timing along the planned, twin-checked path) against a classic time-optimal parameterization (TOPP-RA) of the same references under the same limits (joint speed, path acceleration, corner jump, TCP cap, B601-DM torques through inverse dynamics, wafer no-slip cone, 30° paddle tilt); isaac-rl `mcore_isaac_rl/topp.py`, `scripts/p4_baseline.py` | **Owner decision 2026-12-20:** speed only from Gen 3; Gen 4 must be at least as fast as the baseline on the same held-out legs with 0 red, 0 drop and slip within the limit under DR, else the runtime uses the baseline (ADR-0025 amendment). **Policy contract (2026-12-21):** the speed has a floor of 0.05 x the joint cap until the end of the leg (a Gen 4 policy stalled at rest on one leg), applied before every limit; after a vacuum loss a safe stop on the path |
| Q15 ([MCORE-266](https://plane.raybello.com/voltpak/browse/MCORE-266/), 2026-12-20) | **Paddle tilt margin on direct and candidate legs.** `Twin.pose_ok` (RRT, shortcut) keeps the paddle tilt 1° under the 30° bound (`TILT_PLAN_MARGIN_DEG`), but `Cell.plan_transit` accepts direct and lift / retract / swing candidates with `check_path`, which applies the 30° rule at its samples. 7 of 116 Gen 2 held-out wafer references reach 29.2-29.97° (native, dense 0.05° sampling) | Apply the plan margin to candidates too, then re-validate the stored transits | **Closed 2026-12-20 (coordinator):** `Cell.plan_transit` runs every check of a plan in plan mode (`Twin._tilt_plan`): the paddle tilt must stay at or under bound − `TILT_PLAN_MARGIN_DEG` (29°) on dense 0.05° samples, for direct moves, probes, lift / retract / swing candidates, stored-leg re-checks and RRT results (the native checker reaches the same rule through `_with_tilt`; test `tests/test_tilt_plan_margin.py`). Stored transits: all 16 stored wafer legs were already at or under 29° (worst 28.98°), so `transits.json` is unchanged and the 22 plans and 62 legs re-validate on both checkers (`bench/revalidate_stored.json`). Recipes: both dry-run with 0 failed transits (e2e-smoke 19 calls in 29 s, tv1 63 calls in 20 s; `bench/replan_tilt.json`). The isaac-rl held-out and training references above 29° were re-planned. |
| Q16 ([MCORE-266](https://plane.raybello.com/voltpak/browse/MCORE-266/), 2026-12-20) | **Planner gap on three stored WIO legs.** Stored transit legs 30, 31 and 34 of `twin/data/transits.json` (WIO → wafer hub with a wafer, fork, own RCK + WIO, lids closed) are valid: `check_path` passes, plan mode passes (29° tilt margin, dense samples) and `pose_ok` holds at every sample (0.5 mm plan margin). But `Cell.plan_transit` cannot find a path for them from an empty store (direct, lift / retract / swing candidates, then RRT-Connect, 5 seeds × 16,000 iterations). Recipes run today because `_plan_leg` uses the stored leg first: e2e-smoke and tv1 dry-run with 0 failed transits; legs 30 and 31 start at the WIO poses of e2e-smoke's slot-1 calls, and no slot-1 call reaches leg 34. A store regenerated from scratch would lose these legs | Options: a larger RRT budget or bias for wafer legs near WIO, seeding RRT from the stored path's waypoints, or keeping these legs as taught paths (like the park cradle leg) | Open |
| Q17 ([MCORE-266](https://plane.raybello.com/voltpak/browse/MCORE-266/), 2026-12-21) | **Recovery after a vacuum loss in transit.** The Gen 2 policy levelled the paddle off the proven path after a detected loss: 0/63 legs inside the vacuum envelope kept the slip within 0.25 mm, and 8 ended in a native collision (fork neck into the PRS-MFR column, wafer into PRS-T1S). The response is now a safe stop on the path (decelerate along the reference at <= 2 rad/s² and a TCP deceleration of mu_min g, hold; no off-path motion). On the Gen 2 wafer legs the paddle spends 54-85 % of transit time above the friction angle (mu 0.12-0.35), where a loss slides the wafer whatever the arm does (isaac-rl `img/p4_tilt_exposure.png`); the no-slip tilt after the 50 ms detection is 7-19° (`benchmarks/p4_vacuum_envelope.json`). The SAF-HAZ FMEA has no row for the wafer leaving the paddle in transit | (a) a twin-checked recovery path planned by SW-ORC (level the paddle along a path the twin proves), (b) a lower transit tilt bound (Q12: 6.84° is infeasible with this layout) | **Owner decision 2026-12-21:** vacuum loss is a failure mode prevented by a more robust vacuum supply (a check valve near the tool, a local reservoir, the paddle valve holding on de-energise; a separate change after PR #112); the fork is not redesigned, and the results above are the unmitigated case. (a) stays open; the coordinator sends the FMEA gap to the hazard analysis |
| Q18 ([MCORE-266](https://plane.raybello.com/voltpak/browse/MCORE-266/), 2026-12-21) | **The tracking margin on the commanded path.** The owner ruled (2026-12-21) that the clearance rules apply to the executed arm. <br><br>**Margin and drive.** The planner keeps rule + 0.5 mm + D (§8.3). Measured D under the Phase 4 DR (feedforward ±15 %): 10.8 mm with the earlier drive; 2.4 mm with drive mode (c), now the default (integral always with a leak, plus an online gravity scale). In hand-off slow zones (≤ 100 mm/s, 1 s lead-in) D is ≤ 0.7 mm; 0.5 s and 0.3 s lead-ins do not hold (2.1 / 2.2 mm). Self pairs take the normal-projected lever at the closest point (link4-link6 0.06 mm). <br><br>**Held-out set under (c)** (295 references; `twin-native/bench/replan_clearance_c_*`): 146 pass as planned, 57 re-plan, 73 cannot be re-planned, 19 miss at an end pose. Recipe and stored legs (96): 45 pass, 17 re-plan, 30 cannot, 4 miss at an end pose. <br><br>**Causes of the unplannable legs:** the park cradle approach (7), the rack yokes (7), the enclosure columns, roof and walls (13), the WIO-CAS bottom plate (3), base / link1 to the fork neck (3), the PRS-T3D syringe (1). Station hand-off plans: 10 of 12 miss inside the slow zone by 0.12-0.68 mm (WET shutter 3.78 against 4.20 mm; CTS C01 motor; CUR park cradle head; PRS dock bar; WIO-CAS nest). Cycle: +1 s per hand-off (TV-1 +34 s per wafer); the WET window is unchanged at 12.2 s. | For the owner: re-teach the listed approaches and hand-off poses, or make the park, rack and enclosure-near approaches slow zones too; re-derive D when MCORE-273 measures the drive | **Open (owner).** The table (`calcs/plan_clearance_margin.proposed.yaml`) is not shipped; plan mode applies the tilt margin only until the owner decides. No training until then. |

| Q19 ([MCORE-250](https://plane.raybello.com/voltpak/browse/MCORE-250/), 2026-12-23) | **Torque-off at park vs ARM-INT-R06.** R06 asks for the arm "parked and torque-held (or brakes)" during PRS fine operations, so SW-ORC keeps the torque on while a PRS fine step holds the arm. Yet the seated mode near the loop bandwidth matters most during those steps. | Keep R06 as written for rev 1. After bench check B-250 and the tap test, the owner decides whether "seated on the cradle, torque off" may count as the R06 hold. That would be a requirement change for ARM-INT. | **Open (owner): decide after B-250** (owner, 2026-12-23). R06 stays as written, and the shipped default stays torque-held (`config/arm.yaml` `off_when_seated: false`). |
| Q20 ([MCORE-261](https://plane.raybello.com/voltpak/browse/MCORE-261/), 2026-12-24) | **Interface additions for "run a recipe and see how it performed".** §10 is the normative API reference of ICD-06 §6.7, so the additions were asked first: `GET /timings`, an optional `timing` on `POST /plan` and `POST /runs` (CLI `--timing`), the per-motion / per-step read-out in `POST /plan`, `GET /runs/{id}/performance`, `GET /runs/{id}/trajectory`, and the run-record tables `run_meta`, `frames` | Add them, all optional and backward compatible; no requirement or ICD text changes | **PM-approved 2026-12-24 (change log entry for MCORE-261)** with five conditions, all met: (1) a JSON Schema for every new input and output (`plan-request`, `run-request`, `plan-result`, `performance`, `timings`, `trajectory`) and the SW-UI types regenerated; (2) an unknown or unavailable timing is refused with 400 and the valid names, never replaced by classic, and `GET /timings` marks the unavailable one; (3) slip is null with a documented reason, never 0; (4) the trajectory is decimated to a fixed rate on the virtual clock (10 Hz, on change), its TV-1 slots 1-2 size is stated (§8.11), old run records load; (5) the speed-class clamp is a safety rule in §7, tested with a policy stub that asks for more than the cap |

## 17. Build stage plan (04-build, after 03-review)
1. Move `orc/` to `04-build/src/`; `Cell.real()` with udev roles, pyserial-asyncio transports, the ARM-INT driver.
2. Door request (SF-11), development-mode entry/exit logging from the IOB key/enable inputs.
3. Twin: ARM-WEE fork geometry (Q5), PRS GLBs (Q7), taught poses from ARM-INT; re-plan and review the stored transits.
4. Hardware-in-the-loop on the bench: IOB first (interlock matrix, SAF-HAZ-R03), then MCB-B (R09), then the arm.
