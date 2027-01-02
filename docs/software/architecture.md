# MCore software architecture

Plane: [MCORE-54](https://plane.raybello.com/voltpak/browse/MCORE-54/) (SW-ORC),
[MCORE-57](https://plane.raybello.com/voltpak/browse/MCORE-57/) (SW-UI),
[MCORE-55](https://plane.raybello.com/voltpak/browse/MCORE-55/) (SW-VIS),
[MCORE-56](https://plane.raybello.com/voltpak/browse/MCORE-56/) (SW-CAM),
[MCORE-52](https://plane.raybello.com/voltpak/browse/MCORE-52/) (FW-MOT),
[MCORE-53](https://plane.raybello.com/voltpak/browse/MCORE-53/) (FW-IO),
[MCORE-261](https://plane.raybello.com/voltpak/browse/MCORE-261/) (Isaac Sim RL epic).

This page describes the software as the code in this repository runs it today. Every statement links the file, the
requirement or the ICD it comes from. Anything that is designed but not written yet is marked **planned (04-build)**
with the unit that owns it. Companion pages: [simulation setup](simulation-setup.md), [cell PC setup](cell-pc-setup.md),
[system requirements](system-requirements.md), [Isaac Sim & RL arm motion](isaac-sim-rl.md).

## 1. Components

Follow the solid lines from SW-UI through the SW-ORC API to the recipe engine. The engine checks motion with the twin and reads interlocks before sending commands to devices. Dashed lines mark planned connections.

<!-- diagram: components -->
```mermaid
flowchart LR
  subgraph op[Operator machine]
    EL[SW-UI desktop<br/>Electron 45 shell<br/>app://mcore]
    BR[SW-UI web<br/>any browser]
  end
  subgraph pc[Cell PC]
    API[SW-ORC api.py<br/>REST /api/v1 + WS<br/>auth, control lock]
    ENG[engine.py<br/>PackML unit, runs, dry run]
    TWN[twin/<br/>python-fcl validator,<br/>planner, self-collision]
    ILK[interlocks.py<br/>read-back checks]
    REC[record.py<br/>SQLite runs.db + PNG]
    DRV[devices/<br/>iob, gcode, arm, tmb, camera]
    VIS[SW-VIS mcore_vision<br/>library]
    CAM[SW-CAM mcore_cam<br/>library + CLI]
    API --> ENG --> TWN
    ENG --> ILK
    ENG --> REC
    ENG --> DRV
  end
  subgraph boards[Boards and devices]
    IOB[ELC-IOB + FW-IO<br/>RP2350B]
    MCBA[MCB-A + FW-MOT<br/>fine stage]
    MCBB[MCB-B + FW-MOT<br/>coarse X Y θ]
    MCBC[MCB-C<br/>prealigner]
    TMB[ELC-TMB<br/>SMU + matrix]
    ARM[reBot B601-DM<br/>Damiao drives]
    CAMS[Cameras x3<br/>Basler USB3]
  end
  EL -- "app:// proxy → http + ws :8000" --> API
  BR -- "http + ws :8000" --> API
  DRV -- "USB-CDC JSON-lines" --> IOB
  DRV -- "USB-CDC G-code" --> MCBA
  DRV -- "USB-CDC G-code" --> MCBB
  DRV -- "USB-CDC G-code" --> MCBC
  DRV -- "USB-CDC JSON-lines" --> TMB
  DRV -- "USB-CAN vendor SDK" --> ARM
  DRV -. "USB3 vendor SDK (planned)" .-> CAMS
  VIS -. "not yet wired into SW-ORC" .-> DRV
  CAM -. "jobs exposure planned, MCORE-234" .-> ENG
```

Sources: SW-ORC architecture [design §3](../../platform/software/units/orchestrator/02-design/design.md), links
[ICD-06 §6.1](../../00-program/interfaces/ICD-06-device-protocols.md), control architecture
[plan.md §3.3](../../plan.md), SW-UI architecture [design §5](../../platform/software/units/operator-ui/02-design/design.md).

### Component inventory

| Component | Unit | What it is | Runs on | Code today | Status |
|---|---|---|---|---|---|
| **SW-ORC** cell orchestrator | [MCORE-54](https://plane.raybello.com/voltpak/browse/MCORE-54/) | headless Python engine: device drivers and simulators, PackML unit, recipes and sequences, interlocks, digital twin, run record, REST + WebSocket API | cell PC | [`orc/mcore_orc/`](../../platform/software/units/orchestrator/02-design/orc/mcore_orc/) (Python 3.12, FastAPI, python-fcl) | runs the **simulated** cell; `Cell.real()` (serial ports, vendor SDKs) is planned (04-build), [design Q9](../../platform/software/units/orchestrator/02-design/design.md) |
| **SW-UI** operator app | [MCORE-57](https://plane.raybello.com/voltpak/browse/MCORE-57/) | one Next.js 15 static export, shown in an Electron 45 desktop shell or served by SW-ORC as a web app; three.js twin, guided and advanced modes, node editor | operator machine (desktop) or any browser | [`app/`](../../platform/software/units/operator-ui/02-design/app/) (TypeScript, pnpm) | runs against the simulator; installers (electron-builder) planned (04-build), [SW-UI design §15](../../platform/software/units/operator-ui/02-design/design.md) |
| **SW-VIS** vision and metrology | [MCORE-55](https://plane.raybello.com/voltpak/browse/MCORE-55/) | Python library: calibration, fiducial tracking, registration, autofocus, line-width metrology; Basler camera over pypylon | cell PC | [`04-build/src/`](../../platform/software/units/vision/04-build/src/) (`mcore_vision`) | library and simulator runners; **not yet called by SW-ORC**, which answers vision calls with `VisionSim` ([`devices/camera.py`](../../platform/software/units/orchestrator/02-design/orc/mcore_orc/devices/camera.py)) |
| **SW-CAM** design-to-toolpath | [MCORE-56](https://plane.raybello.com/voltpak/browse/MCORE-56/) | Python library + CLI: KiCad Gerber/pos in, `job.yaml`, `scribe.gcode` (ICD-06 G-code), `dft_map.yaml` out | any machine (offline), cell PC | [`02-design/skeleton/`](../../platform/software/units/cam/02-design/skeleton/) (`mcore_cam`) | skeleton with tests; `04-build/src/` empty; SW-ORC job exposure planned ([MCORE-234](https://plane.raybello.com/voltpak/browse/MCORE-234/)) |
| **FW-MOT** motion firmware | [MCORE-52](https://plane.raybello.com/voltpak/browse/MCORE-52/) | upstream Open Micro-Manipulator firmware + MCore additions (M100–M128), G-code over USB-CDC | **ELC-MCB** MCB-A (fine stage) and MCB-B (coarse X, Y, θ): RP2350 (Pico 2 on Rev A, chip-down RP2350A on Rev B) | [`04-build/src/firmware/`](../../platform/firmware/units/motion-firmware/04-build/src/firmware/) (PlatformIO) | builds in CI ([`firmware-ci.yml`](../../.github/workflows/firmware-ci.yml)) |
| **FW-IO** station I/O firmware | [MCORE-53](https://plane.raybello.com/voltpak/browse/MCORE-53/) | JSON-lines resource tree (ICD-06 §6.3), interlocks with hardware read-back, watchdog; host simulator of the same core | **ELC-IOB**: RP2350B | [`02-design/fw/`](../../platform/firmware/units/io-firmware/02-design/fw/) + host simulator [`02-design/sim/`](../../platform/firmware/units/io-firmware/02-design/sim/) | the host simulator is what SW-ORC runs; target build is a skeleton with a provisional `board_map.h` ([FW-IO design Q1](../../platform/firmware/units/io-firmware/02-design/design.md)) |
| MCB-C prealigner (WIO-PAL) | [MCORE-49](https://plane.raybello.com/voltpak/browse/MCORE-49/) (board) | G-code board with `M130`/`M131` prealign calls | ELC-MCB | simulated in SW-ORC only (`mcb_c_sim`, [`devices/gcode.py`](../../platform/software/units/orchestrator/02-design/orc/mcore_orc/devices/gcode.py)) | firmware planned (04-build), [MCORE-230](https://plane.raybello.com/voltpak/browse/MCORE-230/) |
| ELC-TMB test board | [MCORE-51](https://plane.raybello.com/voltpak/browse/MCORE-51/) | SMU + 16-needle relay matrix, JSON-lines | ELC-TMB | simulated in SW-ORC only (`TmbSim`, [`devices/tmb.py`](../../platform/software/units/orchestrator/02-design/orc/mcore_orc/devices/tmb.py)) | unit in requirements; firmware planned |
| reBot B601-DM arm | [MCORE-32](https://plane.raybello.com/voltpak/browse/MCORE-32/) (ARM-INT) | vendor SDK over USB-CAN, wrapped by the ARM-INT `rebot_driver` (ICD-06 §6.5) | Damiao drives in the arm | SW-ORC `ArmDriver` + `ArmSim` ([`devices/arm.py`](../../platform/software/units/orchestrator/02-design/orc/mcore_orc/devices/arm.py)) | `rebot_driver` planned (04-build), [ARM-INT design §7](../../stations/arm-station/units/arm-integration/02-design/design.md) |
| **isaac-rl** (SW-ORC Physics Sim) | [MCORE-261](https://plane.raybello.com/voltpak/browse/MCORE-261/) epic | NVIDIA Isaac Sim 5.1.0 + Isaac Lab v2.3.2 pipeline and `mcore-rl` training framework: CAD-to-USD, PhysX 5 wafer-on-fork physics, RTX cameras, GPU twin clearance, CMDP RL arm motion; pure-Python config/framework package (`mcore_isaac_rl`) in core CI; GPU simulation on RBPC | RBPC (Windows 11 Pro, RTX 5070 Ti); `mcore_isaac_rl` on any Python 3.11+ machine | [`04-build/src/isaac-rl/`](../../platform/software/units/orchestrator/04-build/src/isaac-rl/) | Live phase status generated in [§1.2 below](#12-isaac-sim-rl-phase-status) ([ADR-0025](../../00-program/decisions/ADR-0025-isaac-sim-rl-arm-motion.md)); see [Isaac Sim & RL arm motion](isaac-sim-rl.md) and [Isaac Sim RL training](isaac-sim-rl-training.md) |

### 1.1 SW-ORC modules

| Module | Responsibility | Requirement |
|---|---|---|
| [`clock.py`](../../platform/software/units/orchestrator/02-design/orc/mcore_orc/clock.py) | `RealClock`; `SimClock` virtual-time scheduler (speed factor 1 to ∞) | SW-ORC-R34 |
| [`devices/`](../../platform/software/units/orchestrator/02-design/orc/mcore_orc/devices/) | IOB (JSON-lines), MCB-A/B/C (G-code), arm, TMB, cameras; each with a simulator | SW-ORC-R01 |
| [`engine.py`](../../platform/software/units/orchestrator/02-design/orc/mcore_orc/engine.py), [`packml.py`](../../platform/software/units/orchestrator/02-design/orc/mcore_orc/packml.py) | PackML unit (17 states, modes Production / Manual / Maintenance), run walk, hold, abort, resume, dry run | SW-ORC-R03, R04, R29, R33 |
| [`recipes_lib.py`](../../platform/software/units/orchestrator/02-design/orc/mcore_orc/recipes_lib.py), [`sequences.py`](../../platform/software/units/orchestrator/02-design/orc/mcore_orc/sequences.py), [`schemas/`](../../platform/software/units/orchestrator/02-design/orc/mcore_orc/schemas/) | recipes (`tv1`, `e2e-smoke`), scheduler, JSON / MSL script / node-graph compilers, upload checks | SW-ORC-R02, R35, R36 |
| [`interlocks.py`](../../platform/software/units/orchestrator/02-design/orc/mcore_orc/interlocks.py) | named checks, each with a hardware read-back; "unavailable" or stale is a fault | SW-ORC-R03, R26 |
| [`twin/`](../../platform/software/units/orchestrator/02-design/orc/mcore_orc/twin/) | geometry from the CAD exports, python-fcl validator, self-collision, RRT-Connect planner, stored transits | SW-ORC-R27, R28, R37, R38 |
| [`record.py`](../../platform/software/units/orchestrator/02-design/orc/mcore_orc/record.py), [`timeline.py`](../../platform/software/units/orchestrator/02-design/orc/mcore_orc/timeline.py) | SQLite run record, HTML report, Gantt | SW-ORC-R05, SYS-019 |
| [`api.py`](../../platform/software/units/orchestrator/02-design/orc/mcore_orc/api.py), [`auth.py`](../../platform/software/units/orchestrator/02-design/orc/mcore_orc/auth.py), [`cli.py`](../../platform/software/units/orchestrator/02-design/orc/mcore_orc/cli.py) | REST + WebSocket, login, roles, control lock, `mcore-orc` CLI | SW-ORC-R06, R29–R32 |

One code path serves the real and the simulated cell: the engine and every station process wait only on
`clock.sleep()`, and the simulated clock advances virtual time when every actor is asleep
([design §3.2](../../platform/software/units/orchestrator/02-design/design.md)).

<!-- BEGIN ISAAC_PHASE_STATUS -->
### 1.2 Isaac Sim & RL phase status

Generated from `mcore_isaac_rl.manifest.PHASE_ROADMAP` and live committed evidence by `mcore-rl docs generate` (never hand-edited).

| Phase | Plane | Scope | Status | Latest evidence |
|---|---|---|---|---|
| **P0** | [MCORE-262](https://plane.raybello.com/voltpak/browse/MCORE-262/) | Provisioning & ADR-0025 (RBPC native Windows 11, 1024-env smoke baseline) | verified | [`p0_rbpc_baseline.md`](../../platform/software/units/orchestrator/04-build/src/isaac-rl/benchmarks/p0_rbpc_baseline.md) |
| **P1** | [MCORE-263](https://plane.raybello.com/voltpak/browse/MCORE-263/) | CAD-to-USD pipeline & articulated 30-unit cell | verified | [`p1_fk_parity.md`](../../platform/software/units/orchestrator/04-build/src/isaac-rl/benchmarks/p1_fk_parity.md) |
| **P2** | [MCORE-264](https://plane.raybello.com/voltpak/browse/MCORE-264/) | PhysX 5 wafer-on-fork slip/tilt, vacuum & B601-DM dynamics | verified | [`p2_physics_validation.md`](../../platform/software/units/orchestrator/04-build/src/isaac-rl/benchmarks/p2_physics_validation.md) |
| **P2b** | [MCORE-270](https://plane.raybello.com/voltpak/browse/MCORE-270/) | Realtime RTX camera simulation (PRS-OPT, FDR-UPC, cam-spare) & SW-ORC/SW-VIS bridge | verified | [`p2b_cameras.md`](../../platform/software/units/orchestrator/04-build/src/isaac-rl/benchmarks/p2b_cameras.md) |
| **P3** | [MCORE-265](https://plane.raybello.com/voltpak/browse/MCORE-265/) | Hard safety constraints, GPU clearance engine & CMDP | verified | [`p3_clearance_parity.md`](../../platform/software/units/orchestrator/04-build/src/isaac-rl/benchmarks/p3_clearance_parity.md) |
| **P4** | [MCORE-266](https://plane.raybello.com/voltpak/browse/MCORE-266/) | Isaac Lab training harness, Gen 0-4 curriculum & full DR | in progress (Gen 0, Gen 1, Gen 2, Gen 3, Gen 4 passed; `mcore-rl` framework ready) | [`p4_gates.md`](../../platform/software/units/orchestrator/04-build/src/isaac-rl/benchmarks/p4_gates.md) |
| **P5** | [MCORE-267](https://plane.raybello.com/voltpak/browse/MCORE-267/) | Model registry, generation versioning & reproducibility manifests | verified (schema, promotion/rollback CLI, archive & reproduce) | [`model_manifest.schema.json`](../../platform/software/units/orchestrator/04-build/src/isaac-rl/mcore_isaac_rl/framework/model_manifest.schema.json) |
| **P6** | [MCORE-268](https://plane.raybello.com/voltpak/browse/MCORE-268/) | Independent validation harness, 10k MC stress & C++ twin parity | verified (independent 10k MC stress suite, Option A C++ parity & scorecard) | [`p6_validation_gen4_v1.md`](../../platform/software/units/orchestrator/04-build/src/isaac-rl/benchmarks/p6_validation_gen4_v1.md) |
| **P7** | [MCORE-269](https://plane.raybello.com/voltpak/browse/MCORE-269/) | Runtime safety shield, SW-ORC/SW-UI pure-NumPy integration & sim-to-real commissioning | verified (deterministic runtime shield, pure-NumPy SW-ORC/SW-UI & commissioning) | [`p7_shield_validation.md`](../../platform/software/units/orchestrator/04-build/src/isaac-rl/benchmarks/p7_shield_validation.md) |
<!-- END ISAAC_PHASE_STATUS -->

## 2. Process and deployment view

| Process | Started by | Host / OS | Listens | Notes |
|---|---|---|---|---|
| `mcore-orc serve --sim` (uvicorn + FastAPI, one Python process) | operator or a service manager | cell PC, Ubuntu 24.04, Python 3.12 ([plan.md §3.3](../../plan.md)); any Python 3.12 machine for simulation | TCP `0.0.0.0:8000` by default (`--host`, `--port`, [`cli.py`](../../platform/software/units/orchestrator/02-design/orc/mcore_orc/cli.py)) | `--sim` is **required**: the real cell is planned (04-build). `--ui-dir` mounts the web build at `/` |
| `iob_sim` (FW-IO host simulator, C++) | SW-ORC, as a child process on its stdin/stdout | same machine | none (pipes) | compiled from the FW-IO sources by `mcore_iob_sim.build_host()` with the local C++ compiler on first start ([`devices/iob.py`](../../platform/software/units/orchestrator/02-design/orc/mcore_orc/devices/iob.py), [`sim/mcore_iob_sim/build.py`](../../platform/firmware/units/io-firmware/02-design/sim/mcore_iob_sim/build.py)) |
| `mcore-orc run` / `plan` / `plan-transits` | engineer, CI | any | none | one simulated run or dry run from the command line, exits |
| SW-UI Electron shell (`electron .`) | operator | Windows, macOS, Linux (SW-UI-R04) | none; serves the export on the private `app://mcore` scheme and proxies `app://mcore/api/v1/*` to the chosen cell ([`electron/main.ts`](../../platform/software/units/operator-ui/02-design/app/electron/main.ts)) | WebSockets go direct to the cell (`connect-src` names it) |
| SW-UI web app | browser | any browser with WebGL | none | static files served by SW-ORC from `--ui-dir` (SW-UI-R03) |
| FW-MOT | power-up | RP2350 on MCB-A, MCB-B | USB-CDC | one image per board variant ([FW-MOT README](../../platform/firmware/units/motion-firmware/04-build/src/README.md)) |
| FW-IO | power-up | RP2350B on ELC-IOB | USB-CDC | target skeleton; on the PC today only as the host simulator |

<!-- diagram: deployment -->
```mermaid
flowchart TB
  subgraph opm["Operator machine"]
    E["Electron main process<br/>app:// protocol, CSP, API proxy"]
    R["Renderer: Next.js export<br/>React 19, three.js, zustand"]
    E --- R
  end
  subgraph brw["Any machine with a browser"]
    W["Same Next.js export<br/>loaded from http://cell:8000/"]
  end
  subgraph cpc["Cell PC, Ubuntu 24.04"]
    U["uvicorn :8000<br/>mcore_orc.api FastAPI app"]
    S["iob_sim child process<br/>(simulation only)"]
    D[("data/<br/>users.yaml, runs.db,<br/>recipes/, runs/&lt,id&gt,/")]
    U -- "stdin/stdout JSON-lines" --- S
    U --- D
  end
  subgraph usb["USB devices, planned"]
    B1["/dev/mcore/mcb-a, mcb-b, iob, tmb"]
    B2["/dev/mcore/arm-can"]
    B3["/dev/mcore/cam-scope, cam-up, cam-spare"]
  end
  R -- "REST via app:// proxy, WS direct" --> U
  W -- "REST + WS" --> U
  U -. "Cell.real()" .-> B1
  U -. "rebot_driver" .-> B2
  U -. "pypylon" .-> B3
```

Device roles and the `/dev/mcore/<role>` udev names come from [ICD-06 §6.1](../../00-program/interfaces/ICD-06-device-protocols.md);
the udev rules and `Cell.real()` that open them are planned (04-build) in SW-ORC
([design §17](../../platform/software/units/orchestrator/02-design/design.md)).

Data directory (`--data`, default `./data`): `users.yaml` (written by `mcore-orc add-user`,
[`auth.py`](../../platform/software/units/orchestrator/02-design/orc/mcore_orc/auth.py)), `runs.db` and
`runs/<run_id>/` PNGs ([`record.py`](../../platform/software/units/orchestrator/02-design/orc/mcore_orc/record.py),
ICD-06 §6.7), uploaded recipes as `recipes/<name>@<version>.yaml` ([`api.py`](../../platform/software/units/orchestrator/02-design/orc/mcore_orc/api.py)).

## 3. Network

<!-- diagram: network -->
```mermaid
flowchart LR
  subgraph cell[Cell PC]
    P8000["SW-ORC :8000<br/>all interfaces (0.0.0.0)"]
  end
  LAN["Ethernet LAN<br/>DHCP / site address"] --- P8000
  WIFI["Wi-Fi<br/>DHCP / site address"] --- P8000
  USBC["USB-C Ethernet adapter on the cell PC<br/>direct cable, link-local 169.254.42.1"] --- P8000
  APP["SW-UI desktop / browser"] --> LAN
  APP --> WIFI
  APP --> USBC
  P8000 -- "USB-CDC ×4: MCB-A, MCB-B, IOB, TMB<br/>USB-CAN: arm · USB3 ×3: cameras" --- DEV["Cell devices"]
```

| Link | Ports and protocol | Source |
|---|---|---|
| Operator ↔ cell PC over Ethernet, Wi-Fi or a USB-C network link | HTTP on TCP 8000: REST `/api/v1/*`, WebSocket `/api/v1/ws/state` and `/api/v1/ws`, static web build at `/` | [`cli.py`](../../platform/software/units/orchestrator/02-design/orc/mcore_orc/cli.py) defaults; SW-ORC-R32; [design §10.1](../../platform/software/units/orchestrator/02-design/design.md) |
| USB-C link | an N100 PC is a USB host only, so the cell PC gets a USB-C Ethernet adapter and a fixed link-local address `169.254.42.1` (PM decision Q2). The app probes `http://169.254.42.1:8000`, `http://mcore-cell.local:8000` and `http://localhost:8000` ([`electron/main.ts`](../../platform/software/units/operator-ui/02-design/app/electron/main.ts)) | [SW-ORC design Q2](../../platform/software/units/orchestrator/02-design/design.md), [MCORE-231](https://plane.raybello.com/voltpak/browse/MCORE-231/). Fixing the address and the mDNS name on the cell PC is planned (04-build), [SW-UI design Q5](../../platform/software/units/operator-ui/02-design/design.md) |
| TLS | none today (plain HTTP / WS). A self-signed cell certificate pinned by the app is planned (04-build), PM decision on SW-ORC Q2 | [SW-ORC design Q2](../../platform/software/units/orchestrator/02-design/design.md) |
| `/api/v1/ws/state` | one JSON frame per tick at the client's `?hz=` clamped to 30–60 (default 30); a slow client drops frames | [`api.py`](../../platform/software/units/orchestrator/02-design/orc/mcore_orc/api.py) `STREAM_HZ`; SW-ORC-R30 |
| `/api/v1/ws` | events (`step`, `process`, `packml`, `alarm`, `control`, …) fanned out from the cell's event list, polled every 0.2 s; 500-message queue per client, oldest dropped | [`api.py`](../../platform/software/units/orchestrator/02-design/orc/mcore_orc/api.py) `Hub`, `pump` |
| SW-ORC ↔ MCB-A, MCB-B, MCB-C | USB-CDC, G-code text lines, `ok` / `error:` / `busy`; `#T` telemetry and `!F` faults out of band | [ICD-06 §6.2](../../00-program/interfaces/ICD-06-device-protocols.md) |
| SW-ORC ↔ IOB, TMB | USB-CDC, JSON-lines (`id`, `op`, `path`), deferred replies, `ping` at least every 1.0 s (IOB turns heaters and valves off after 2.0 s silence) | [ICD-06 §6.3](../../00-program/interfaces/ICD-06-device-protocols.md); FW-IO-R04 |
| SW-ORC ↔ arm | USB-CAN 1 Mbit/s, vendor SDK through `rebot_driver` | [ICD-06 §6.5](../../00-program/interfaces/ICD-06-device-protocols.md); [ARM-INT design §7](../../stations/arm-station/units/arm-integration/02-design/design.md) |
| SW-ORC ↔ cameras | USB3, vendor SDK, configuration `config/cameras.yaml` | [ICD-06 §6.4](../../00-program/interfaces/ICD-06-device-protocols.md) |
| IOB ↔ feeders | RS-485, Modbus RTU proposal, IOB is the master | [ICD-06 §6.6](../../00-program/interfaces/ICD-06-device-protocols.md) |

Every device is opened by serial number through `/dev/mcore/<role>` (roles `mcb-a`, `mcb-b`, `iob`, `tmb`,
`cam-scope`, `cam-up`, `cam-spare`, `arm-can`), never by enumeration order ([ICD-06 §6.1](../../00-program/interfaces/ICD-06-device-protocols.md)).

### 3.1 REST resources (summary)

All under `/api/v1`; every route except `/health` and `/auth/login` needs `Authorization: Bearer <token>`;
WebSockets take `?token=`. The authoritative list is the FastAPI schema at `/api/v1/openapi.json`
([ICD-06 §6.7](../../00-program/interfaces/ICD-06-device-protocols.md)); the table is
[SW-ORC design §10.2](../../platform/software/units/orchestrator/02-design/design.md), checked against
[`api.py`](../../platform/software/units/orchestrator/02-design/orc/mcore_orc/api.py).

| Group | Routes | Role / lock |
|---|---|---|
| Session | `GET /health`, `POST /auth/login`, `POST /auth/logout` | none / any |
| Control lock | `GET /control`, `POST /control/acquire {force}`, `/control/respond {allow}`, `/control/release` | operator |
| State | `GET /status`, `/stations`, `/stations/{id}`, `/alarms`, `/cameras/{role}/frame`; `POST /alarms/ack` | viewer; ack operator |
| Catalogue | `GET /schemas`, `/schemas/{name}`, `/actions`, `/recipes`, `/recipes/{name}`; `POST /recipes` (upload) | viewer; upload operator |
| Sequences | `POST /sequences/compile`, `/sequences/upload` | viewer |
| Dry run | `POST /plan` | viewer |
| Runs | `POST /runs`, `/runs/{id}/pause`, `/resume`, `/abort`, `/command`, `/mode`, `/manual/action`, `/manual/jog`, `/sim/speed` | operator + lock |
| Records | `GET /runs`, `/runs/{id}`, `/runs/{id}/report` | viewer |
| Twin | `GET /twin/scene`, `/twin/arm`, `/twin/mesh/{UNIT}.glb`, `/twin/assets/{UNIT}.glb` | viewer |
| Streams | `WS /ws/state?hz=30..60`, `WS /ws` | any session |

## 4. Data flow

### 4.1 A run (guided recipe)

<!-- diagram: run-flow -->
```mermaid
sequenceDiagram
  autonumber
  participant UI as SW-UI
  participant API as api.py
  participant ENG as engine.py
  participant TW as twin (python-fcl)
  participant IL as interlocks.py
  participant DEV as devices (sim or real)
  participant REC as record.py
  UI->>API: POST /control/acquire
  API-->>UI: granted (lock held)
  UI->>API: POST /runs {recipe, version, cassette_slots, wafer_d_mm}
  Note over API: Production mode only, wafer_d_mm 99.5–100.5 required
  API->>ENG: schedule(recipe) → steps, Engine.start()
  API-->>UI: {run_id, steps}
  loop every step
    ENG->>IL: preconditions with hardware read-back
    IL->>DEV: get safety/*, lids, hw/readback
    ENG->>TW: validate the step's arm paths (refuse red / amber)
    ENG->>DEV: execute (G-code, JSON-lines, arm paths)
    ENG->>REC: step row, events, model snapshot
    ENG-->>API: cell.events (step, process, packml, alarm)
    API-->>UI: WS /ws events
  end
  ENG->>REC: run Complete
  UI->>API: GET /runs/{id}/report
```

Sources: `start_run` in [`api.py`](../../platform/software/units/orchestrator/02-design/orc/mcore_orc/api.py)
(Production for recipes; Manual or Maintenance for free step lists, which must pass the dry run first);
[`engine.py`](../../platform/software/units/orchestrator/02-design/orc/mcore_orc/engine.py); recovery and the run record in
[design §9](../../platform/software/units/orchestrator/02-design/design.md). A refused or failed step holds the run with an
alarm; Unhold retries it; resume from the record continues at the last completed step + 1 (SW-ORC-R04).

### 4.2 A dry run

<!-- diagram: dry-run-flow -->
```mermaid
sequenceDiagram
  autonumber
  participant UI as SW-UI
  participant API as api.py
  participant PP as planning process
  participant TW as its twin
  UI->>API: POST /plan {recipe, cassette_slots, wafer_d_mm} or {steps}
  alt a run is executing or another dry run holds the twin
    API-->>UI: 409 with the reason
  else twin free
    API->>PP: dry_run job: snapshot of model, mode, arm pose, stored transits
    loop every step and motion
      PP->>TW: check_path: every pose, 4 mm TCP / 1° steps
      TW-->>PP: violations (pair, part, distance, rule, red/amber)
    end
    PP-->>API: per step status, errors, motions[], parts[], est_s + the twin checks computed
    API-->>UI: plan JSON, the app colours steps and parts
  end
```

Nothing moves during a dry run (SW-ORC-R29). It runs in a separate planning process with its own twin
([`planproc.py`](../../platform/software/units/orchestrator/02-design/orc/mcore_orc/planproc.py),
[MCORE-248](https://plane.raybello.com/voltpak/browse/MCORE-248/)), so `/status`, the streams, the station poll and
the FW-IO heartbeat never wait for it; the twin checks it computed are merged into the live cell, and during a run
each step's checks are computed there before the step runs; the twin has one user at a time, so a dry run is refused while a run executes and a run or manual action
is refused while a dry run is in progress (`twin_busy` lock in [`api.py`](../../platform/software/units/orchestrator/02-design/orc/mcore_orc/api.py);
[design §8.8 "Cost"](../../platform/software/units/orchestrator/02-design/design.md)). The app only colours what the
plan returns: red = contact, amber = below a rule ([`lib/plan.ts`](../../platform/software/units/operator-ui/02-design/app/src/lib/plan.ts)).

### 4.3 A live twin update

<!-- diagram: live-twin-flow -->
```mermaid
sequenceDiagram
  autonumber
  participant UI as SW-UI CellView (three.js)
  participant WS as WS /ws/state
  participant C as Cell.snapshot()
  participant X as twin_export.body_poses
  UI->>WS: connect ?token=…&hz=30
  loop every 1/hz s
    WS->>C: snapshot: packml, arm joints, tcp, tool, stages, stations, wafers, tools, alarms
    WS->>X: bench-frame 4×4 of every moving body (cached per joint vector, tool, wafer-on-paddle, ≤ 256 entries)
    WS-->>UI: state frame: type state, hz, data with arm.bodies and seq
    Note over UI: frame into an 18 000-frame replay ring, the view draws the newest frame on each animation frame,<br/>panels sample at 4–15 Hz, React is not re-rendered at stream rate
  end
```

Sources: `ws_state` in [`api.py`](../../platform/software/units/orchestrator/02-design/orc/mcore_orc/api.py),
`snapshot` in [`cell.py`](../../platform/software/units/orchestrator/02-design/orc/mcore_orc/cell.py),
[`lib/socket.ts`](../../platform/software/units/operator-ui/02-design/app/src/lib/socket.ts) (reconnect back-off 0.5 → 5 s, stale after 500 ms),
[`lib/replay.ts`](../../platform/software/units/operator-ui/02-design/app/src/lib/replay.ts),
[SW-UI design §5, §7](../../platform/software/units/operator-ui/02-design/design.md). Station lids, shutter, heater and spindle
values in the frame come from an IOB poll every 0.2 s (`refresh_station_state`). The app computes no kinematics:
it places the vendor meshes with the link poses SW-ORC sends.

## 5. The collision twin

| Aspect | What the code does | Source |
|---|---|---|
| Geometry | the same inputs as `tools/assemble_cell.py`: `00-program/units.yaml`, `00-program/layout/placements.yaml`, each unit's `02-design/cad/export/<UNIT>.glb` (ADR-0018); PRS units from a committed STEP tessellation cache `twin/data/step_cache.npz`; units without CAD as envelope boxes | [`twin/geometry.py`](../../platform/software/units/orchestrator/02-design/orc/mcore_orc/twin/geometry.py), [design §8.1](../../platform/software/units/orchestrator/02-design/design.md) |
| Distance engine | **python-fcl** (FCL 0.7, OBB-RSS BVH) exact distances on the tessellated meshes, made conservative by subtracting the tessellation deviation; benchmarked against OpenCascade BRepExtrema: conservative in 17/17 pairs, ~60× faster | [`twin/validator.py`](../../platform/software/units/orchestrator/02-design/orc/mcore_orc/twin/validator.py), [`calcs/twin_benchmark.out.md`](../../platform/software/units/orchestrator/02-design/calcs/twin_benchmark.out.md), SW-ORC-R28 |
| Moving bodies | arm link hulls (ARM-INT points), ATC changer Ø60, the ARM-WEE fork (export STEP tessellated at 0.1 mm, `twin/data/fork_cache.npz`, in the flange frame), ICD-03 tines and wafer prism on the ARM-WEE paddle frame, rigid on the flange (`kinematics.R_FLANGE_PADDLE`; MCORE-266 Step 0b) | [design §8.2, §8.10](../../platform/software/units/orchestrator/02-design/design.md) |
| Rules | arm/tool 20 mm to other stations, 10 mm to their own, 30 mm to the enclosure, 10 mm to the deck, ≥ 10° joint margin, fork/wafer ≥ 3 mm to the station served, paddle tilt ≤ 30° from level while a wafer is on the fork (`rules.wafer_paddle_tilt_deg`, owner decision 2026-12-19); contact = **red**, below rule = **amber**; both refuse in every mode (PM Q6: no override). A convex hull counts as a lower bound only when no static part lies inside it (MCORE-266) | [`config/twin.yaml`](../../platform/software/units/orchestrator/02-design/orc/mcore_orc/config/twin.yaml), SW-ORC-R27, [design §8.3](../../platform/software/units/orchestrator/02-design/design.md) |
| Self-collision | vendor collision meshes of the B601-DM (16 000 triangles per link), non-adjacent link pairs and tool bodies; contact red, < 5 mm amber; park and every stored transit checked at start-up, `TaughtPoseError` stops the engine | [`twin/selfcol.py`](../../platform/software/units/orchestrator/02-design/orc/mcore_orc/twin/selfcol.py), SW-ORC-R37 |
| Fixed structure | every part of ARM-INT (riser, plates, park rest), FRM-BAS (pedestal, deck plates), FRM-ENC (panels, posts, doors, FFU, canopy) and ELC parts within reach is a hard body, loaded by part name; parts out of reach skipped by a stated reach test | `structure` in [`config/twin.yaml`](../../platform/software/units/orchestrator/02-design/orc/mcore_orc/config/twin.yaml), SW-ORC-R38, [design §8.8](../../platform/software/units/orchestrator/02-design/design.md) |
| Detector keep-out | the roof SF-13 B13 smoke and B18 heat detectors + 30 mm (ICD-09 §9.7) as boxes: in the twin, static bodies of group `KEEPOUT` at rule 0 (red on contact); in the arm driver, a gate on every move in every mode (free jog included) that refuses with `ARM_E05` before the arm starts, sampled so no body point moves more than 4 mm between checks ([MCORE-168](https://plane.raybello.com/voltpak/browse/MCORE-168/)) | `keepout` in [`config/twin.yaml`](../../platform/software/units/orchestrator/02-design/orc/mcore_orc/config/twin.yaml), [`twin/keepout.py`](../../platform/software/units/orchestrator/02-design/orc/mcore_orc/twin/keepout.py), [design §7](../../platform/software/units/orchestrator/02-design/design.md) |
| Holding torque at park | the driver may disable the servos once the arm is seated on the cradle (parked, still, not held for PRS, no fault, `din/arm_park_seated` true) and re-enables, holds 1 s and verifies before any move (`ARM_E08` otherwise); **off by default** until bench check B-250 confirms the B601-DM behaviour at servo disable ([MCORE-250](https://plane.raybello.com/voltpak/browse/MCORE-250/)) | [`config/arm.yaml`](../../platform/software/units/orchestrator/02-design/orc/mcore_orc/config/arm.yaml), [`devices/arm.py`](../../platform/software/units/orchestrator/02-design/orc/mcore_orc/devices/arm.py), [design §7](../../platform/software/units/orchestrator/02-design/design.md) |
| Path sampling | straight TCP steps ≤ 4 mm and ≤ 1° per joint, for every hand-off approach, release and retreat as for transits ([MCORE-150](https://plane.raybello.com/voltpak/browse/MCORE-150/)); every stored path proven contact-free between its samples (`twin-native/bench/sampling_gap.py`) | ICD-03 §3.4 path rule, SW-ORC-R27, [design §8.10](../../platform/software/units/orchestrator/02-design/design.md) |
| Free transits | direct joint move, else two legs through the transit hub `HUB_DEG` (with a wafer: the level wafer hub `HUB_WAFER_DEG`, level-paddle swing candidates, a taught place entry as via pose where needed), legs by candidates or seeded RRT-Connect, stored in `twin/data/transits.json` keyed by a geometry hash and re-checked on load; tool couple / release checked in the state after the change | [`twin/planner.py`](../../platform/software/units/orchestrator/02-design/orc/mcore_orc/twin/planner.py), [`cell.py`](../../platform/software/units/orchestrator/02-design/orc/mcore_orc/cell.py) `geometry_hash`, [design §8.5](../../platform/software/units/orchestrator/02-design/design.md) |
| Display | the app draws the CAD exports (`/twin/mesh/{UNIT}.glb`, **without** any exclusion) and shows the twin's collision bodies (`/twin/arm`) with a toggle and whenever the dry run flags them | [SW-UI design §7](../../platform/software/units/operator-ui/02-design/design.md) |

### 5.1 Simulation-only exclusions: none left

`mcore-orc serve --sim` and `run` / `plan` build the simulated cell with **no** exclusion: `SIM_EXCLUSIONS = ()` in
[`cli.py`](../../platform/software/units/orchestrator/02-design/orc/mcore_orc/cli.py), so the simulated cell checks
exactly what the real cell checks. The mechanism stays (`twin/exclusions.py`, `GET /status` `twin_exclusions`, the SW-UI
status bar item, shown only when one is in force) for a future named allowance, which needs the owner.

| Former exclusion | Finding | Removed by |
|---|---|---|
| `park-rest-p04-arm-int-r06`, `wet-handoff-link3-p04`, `park-departure-arm-int` | F10: park rest P04 | ARM-INT park cradle ([MCORE-240](https://plane.raybello.com/voltpak/browse/MCORE-240/)) |
| `arm-self-fold-arm-int-r06`, `cts-handoff-link4-base` | F9: the CTS hand-off folds the wrist into the arm base | CTS-SPN layout E, ADR-0023 ([MCORE-38](https://plane.raybello.com/voltpak/browse/MCORE-38/)) |
| `cts-handoff-riser-arm-int` (and the CTS staging leg) | F11: the CTS hand-off enters the riser | CTS-SPN layout E ([MCORE-38](https://plane.raybello.com/voltpak/browse/MCORE-38/)) |
| `cts-lid-arm-int-neck` | F3: the ARM-INT neck allocation under the raised CTS lid | the ARM-WEE fork as the twin's fork body, 11.2 mm to the lid ([MCORE-38](https://plane.raybello.com/voltpak/browse/MCORE-38/)) |

From [SW-ORC design §8.9](../../platform/software/units/orchestrator/02-design/design.md).

## 6. The safety boundary

<!-- diagram: safety-boundary -->
```mermaid
flowchart TB
  subgraph hw["Hardware safety chain, ICD-09"]
    SC["Pilz PNOZmulti 2 safety controller<br/>e-stops, coded door switches, guard locks,<br/>SF-13 smoke/heat, key switch, enabling device"]
    K12["K1/K2 MAIN, Cat 0 ≤ 100 ms<br/>motion rail, spindles, heaters"]
    K5["K5A+K5B arm power, Cat 1<br/>open ≤ 0.5 s even if the driver does nothing"]
    K34["K3/K4 WET PERMIT<br/>airflow 30 s, no leak, lid, door, key not DEV"]
    SOK["SAFETY-OK 24 V → MCB enable<br/>STBY low in hardware ≤ 100 µs"]
    HB["IOB hardware blocks HB1–HB8<br/>drive enable chains, zero-speed lid lock"]
    SC --> K12 & K5 & K34 & SOK
  end
  subgraph sw["Software"]
    ORC["SW-ORC: interlocks with read-back,<br/>twin refusals, PackML, roles, lock"]
    FWIO["FW-IO: software limits, watchdog 2 s"]
    FWMOT["FW-MOT: !F fault ≤ 1 ms, outputs off"]
  end
  UI["SW-UI: display and commands only"] --> ORC
  ORC --> FWIO & FWMOT
  hw -- "status contacts: main_ok, wet_permit, arm_power, doors,<br/>key_dev_mode … (read-only, ICD-09 §9.6)" --> FWIO
  FWIO -- "safety/state, inputs (ICD-06 §6.3)" --> ORC
  ORC -- "requests only: ARM OFF request I19, guard_unlock" --> FWIO
```

* The hardware chain removes motion, arm, heater and WET power on its own inputs; software only reads its state back
  and can only **request** (ARM OFF request to input I19, guard unlock through a supply that passes K5A NC + K5B NC).
  The doors unlock only with K5 open and the MAIN motion and heater rails off ([ICD-09 §9.5](../../00-program/interfaces/ICD-09-power-safety-signals.md)).
* SAFETY-OK forces the motor drivers' STBY low in hardware, independent of firmware ([ICD-09 §9.3](../../00-program/interfaces/ICD-09-power-safety-signals.md)).
  FAULT returns are reported, "not a safety function by itself" ([ICD-09 §9.4](../../00-program/interfaces/ICD-09-power-safety-signals.md)).
* Development (Maintenance) mode needs the hardware key switch: `POST /mode Maintenance` is refused unless the IOB
  reports `key_dev_mode` true ([`api.py`](../../platform/software/units/orchestrator/02-design/orc/mcore_orc/api.py)
  `mode`; [ICD-09 §9.8](../../00-program/interfaces/ICD-09-power-safety-signals.md)). The key's NC contact is in series
  with WET PERMIT, so no chemistry in DEV, in hardware.
* "No endpoint and no mode can override the hardware safety chain or an IOB barrier" (SW-ORC-R32,
  [requirements](../../platform/software/units/orchestrator/01-requirements/requirements.md)); every interlock that relies
  on a hardware barrier reads it back, and "unavailable" or stale (> 500 ms) is a fault (`ORC_READBACK`), never OK
  (SW-ORC-R26). `GET /status` reports the read-back failure instead of hiding it.
* Abort goes to a safe state by commands the IOB may refuse; nothing is forced
  ([design §9.1](../../platform/software/units/orchestrator/02-design/design.md)).
* **Runtime safety shield (`mcore_orc.shield.RuntimeShield`, [MCORE-269](https://plane.raybello.com/voltpak/browse/MCORE-269/)):**
  verifies every policy-proposed trajectory against `mcore_twin_native` / `Twin`, v5 joint limits (`11.0°`),
  singularity (`sigma_min >= 0.01 m/rad`), velocity/accel/jerk caps, wafer tilt & friction cone, and classic duration
  bounds before any command reaches `ARM-INT`, falling back deterministically to `classic` or triggering a Cat 1 safe
  hold (`SHIELD_HOLD`). It is **software only and is NOT a safety function under IEC/UL 61010-1**; the hardware chain
  above (`ELC-PWR`, `SAF-HAZ`, Pilz PNOZmulti 2, K1–K5, ICD-09) stays strictly independent and non-overridable.

## 7. Security

| Control | Implementation | Source |
|---|---|---|
| Login | `POST /auth/login` → random 256-bit bearer token (`secrets.token_urlsafe(32)`), 12 h expiry, revoked at logout; failed logins logged | [`auth.py`](../../platform/software/units/orchestrator/02-design/orc/mcore_orc/auth.py), SW-ORC-R32 |
| Passwords | PBKDF2-SHA256, 240 000 iterations, 16-byte per-user salt, constant-time compare; stored in `data/users.yaml`, written only by `mcore-orc add-user NAME ROLE` | [`auth.py`](../../platform/software/units/orchestrator/02-design/orc/mcore_orc/auth.py), [`cli.py`](../../platform/software/units/orchestrator/02-design/orc/mcore_orc/cli.py) |
| Roles | viewer < operator < engineer; commands need operator; force take-over needs engineer | [`auth.py`](../../platform/software/units/orchestrator/02-design/orc/mcore_orc/auth.py) `ROLES` |
| Control lock | one controlling session, viewers unlimited; a request gives the holder 10 s to refuse; passes if no answer or the holder is unseen ≥ 5 s; engineer force; every event logged and broadcast on `/ws` (`type: control`); commands without the lock → 403 | [`auth.py`](../../platform/software/units/orchestrator/02-design/orc/mcore_orc/auth.py), `controller` dependency in [`api.py`](../../platform/software/units/orchestrator/02-design/orc/mcore_orc/api.py), SW-ORC-R31 |
| Input validation | every API input against a published JSON Schema; uploads: type allow-list, ≤ 1 MiB, UTF-8, parsed as data; MSL compiled by SW-ORC, never evaluated | `check_upload` in [`sequences.py`](../../platform/software/units/orchestrator/02-design/orc/mcore_orc/sequences.py), SW-ORC-R35, R36 |
| Electron CSP | `default-src 'self'`; `script-src 'self'` + the SHA-256 of each inline script of the export (no `'unsafe-inline'` for scripts, **no `'unsafe-eval'`**: validators precompiled at build time); `connect-src` = the app and the connected cell (http + ws); `object-src 'none'`, `base-uri 'none'`, `form-action 'none'`, `frame-ancestors 'none'` | `contentSecurityPolicy` in [`electron/protocol.ts`](../../platform/software/units/operator-ui/02-design/app/electron/protocol.ts), [`scripts/csp.ts`](../../platform/software/units/operator-ui/02-design/app/scripts/csp.ts), [`scripts/gen-validators.ts`](../../platform/software/units/operator-ui/02-design/app/scripts/gen-validators.ts) |
| Electron shell | `contextIsolation`, `sandbox`, no `nodeIntegration`, `webSecurity`; navigation outside `app://mcore` and new windows refused; the preload exposes typed calls only; the proxy forwards only `/api/v1/*` to the chosen cell | [`electron/main.ts`](../../platform/software/units/operator-ui/02-design/app/electron/main.ts), [SW-UI design §8](../../platform/software/units/operator-ui/02-design/design.md) |
| Web build | served by SW-ORC's static mount; FastAPI `StaticFiles` sends **no CSP header** today, so the CSP above applies to the desktop app only | [`api.py`](../../platform/software/units/orchestrator/02-design/orc/mcore_orc/api.py) (`app.mount("/", StaticFiles…)`) |
| Transport | plain HTTP / WS on the cell LAN; TLS with a pinned self-signed cell certificate is planned (04-build) | [SW-ORC design Q2](../../platform/software/units/orchestrator/02-design/design.md) |
| Hardware | the app has no path to hardware except SW-ORC commands; the safety chain is independent of both | §6 above |

## 8. Requirements traced on this page

SW-ORC-R01–R07, R26–R38 ([requirements](../../platform/software/units/orchestrator/01-requirements/requirements.md));
SW-UI-R03, R04 ([plan.md §7.4.4](../../plan.md)); ICD-06 §6.1–6.7; ICD-09 §9.1–9.9; SYS-016, SYS-019.
