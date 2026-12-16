# System requirements

Plane: [MCORE-54](https://plane.raybello.com/voltpak/browse/MCORE-54/) (SW-ORC),
[MCORE-57](https://plane.raybello.com/voltpak/browse/MCORE-57/) (SW-UI).

Minimum and recommended specifications for the cell PC (SW-ORC) and for an operator machine (desktop app or
browser), derived from measurements of the code in this repository. Every number below comes from a measurement
listed in §4, from a requirement, or is marked as a projection with its basis. Setup: [cell PC setup](cell-pc-setup.md),
[simulation setup](simulation-setup.md).

## 1. Summary

| | Minimum | Recommended | Derived from |
|---|---|---|---|
| **Cell PC CPU** | N100 class, 4 cores (the plan's cell PC, [plan.md §3.3](../../plan.md)) | the same or a CPU with faster single-thread performance | SW-ORC runs on one core (§2.1); a dry run scales with single-thread speed |
| **Cell PC RAM** | 4 GiB | 8 GiB (16 GiB if the operator app also runs on the cell PC's own screen) | SW-ORC peak resident memory 1.36 GiB (§2.2) |
| **Cell PC disk** | SSD with ≥ 2 GiB free after the OS | SSD with ≥ 32 GiB free | software 0.7 GiB (2.6 GiB if the web app is built on the cell PC); run record 128 KiB per simulated TV-1 run (§2.3) |
| **Cell PC network** | 100 Mbit/s Ethernet, or Wi-Fi, or the USB-C link | Gigabit Ethernet or the USB-C link | 0.38 Mbit/s per client at 30 Hz, 0.75 Mbit/s at 60 Hz; 13.8 MiB per first login (§2.4) |
| **Operator machine (desktop)** | 4 GiB RAM, a GPU with WebGL 2, Windows / macOS / Linux | 8 GiB RAM, a GPU with WebGL 2, 1600 × 960 or larger display | Electron 0.49 GiB resident with the twin, 0.49 GiB peak during a run; 558 226 triangles at 60 fps on an integrated GPU (§3) |
| **Operator machine (browser)** | a current Chromium, Firefox or Safari with hardware WebGL 2 | the same, with a GPU | the same scene; software GL (no GPU) renders 2 fps (§3) |

## 2. Cell PC (SW-ORC)

### 2.1 CPU

| Measurement | Result | Note |
|---|---|---|
| Start-up to `/health` (twin build, self-collision validation of park and stored transits, FW-IO simulator start; simulator already compiled) | **11 s** | 9 CPU-s; peak 100 % of one core |
| Idle, twin loaded, one or two clients streaming | **3 %** of one core (p95 4 %) | |
| **TV-1 dry run** (`POST /plan`, 39 steps, every hand-off and transit checked against the twin) | **207 s**, mean **101 %**, max 113 % of one core, 202 CPU-s | result ok, estimated duration 65.2 min |
| **TV-1 simulated run at 50×** (65.2 min of cell time) | **164 s**, mean **39 %**, p95 99 % of one core, 61 CPU-s | completed, 39 steps |
| e2e-smoke dry run with the process forced onto the 2 efficiency cores (macOS background QoS) and a load average of 7–12 | 977 s; four `ORC_READBACK … ORC_TIMEOUT get heater/1/lid` alarms | the dry-run thread starved the 0.2 s station poll (fixed: [MCORE-248](https://plane.raybello.com/voltpak/browse/MCORE-248/), next rows) |
| TV-1 dry run in the old worker thread, control loop measured ([`test_loop_load.py`](../../platform/software/units/orchestrator/02-design/orc/tests/test_loop_load.py), load average 4–6) | 182.6 s; station poll gap p99 0.552 s, max 0.760 s; FW-IO ping gap max **1.041 s** | the ping missed the 1.0 s watchdog deadline |
| TV-1 dry run in the **planning process** (default since [MCORE-248](https://plane.raybello.com/voltpak/browse/MCORE-248/)) | 184.0 s; poll gap p99 0.203 s, max 0.207 s; ping gap max 0.502 s; no alarms | the control loop is unaffected |
| 531 twin path checks of one TV-1 wafer run: Python + FCL / native C++ + Coal on 1 / 3 threads ([benchmark](../../platform/software/units/orchestrator/04-build/twin-native-benchmark.md); native not the default) | 222.9 s / 22.2 s / 10.7 s | identical results on all 531 calls |

What this means:
* The dry run and the planning of each run step run in **a second process** with its own twin, at a lower priority
  ([`planproc.py`](../../platform/software/units/orchestrator/02-design/orc/mcore_orc/planproc.py),
  [MCORE-248](https://plane.raybello.com/voltpak/browse/MCORE-248/)); the API process keeps the station poll, the
  FW-IO heartbeat (a `ping` every 0.5 s) and the clients. With the default Python checker each process uses at most
  one core, so more cores do not shorten a dry run; single-thread speed does. `/status` reports the poll and ping
  gaps (`loop`).
* The development workstation (Apple M1 Pro) is the reference. SW-ORC-R28 assumes the N100 is **≤ 2.5× slower**
  (UNVERIFIED until measured in 04-build, [requirements](../../platform/software/units/orchestrator/01-requirements/requirements.md));
  on that basis a TV-1 dry run takes about **520 s** (207 s × 2.5) on the cell PC, start-up about 30 s.
  **Projection, to be measured on the N100 in 04-build** (also SW-UI pre-review item A6,
  [SW-UI design §12](../../platform/software/units/operator-ui/02-design/design.md)).
* A starved SW-ORC raised read-back alarms during a dry run (the old worker thread, rows above). The cell PC must
  still not share its CPU with other
  heavy work: keep the other cores free for the OS, the FW-IO link (`ping` at least every 1.0 s or the IOB drops its
  outputs after 2.0 s, [ICD-06 §6.3](../../00-program/interfaces/ICD-06-device-protocols.md)) and the web server.
  Four cores (the N100 class) is the minimum for that reason.

### 2.2 Memory

| Phase | SW-ORC resident memory (mean / peak) |
|---|---|
| Start-up and login | 369 / 596 MiB |
| Idle, twin loaded | 124 / 324 MiB |
| TV-1 dry run | 394 / 1 150 MiB |
| TV-1 run at 50× | 210 / **1 391 MiB** |
| Whole session (451 s) | 291 / 1 391 MiB |

macOS compresses idle pages, so the resident value moves a lot between samples; the **peak 1 391 MiB (1.36 GiB)** is
the number to size for. Minimum 4 GiB leaves the OS about 2.6 GiB; recommended 8 GiB, plus 0.5 GiB per operator app
running on the cell PC itself (§3.1).

### 2.3 Disk

| Item | Size | Source |
|---|---|---|
| Repository clone (git objects 227 MiB + checked-out files 253 MiB) | 480 MiB | `git count-objects -vH`; sum of tracked file sizes |
| SW-ORC Python dependencies (NumPy 31 MiB, SciPy 93 MiB, python-fcl 9 MiB, trimesh, FastAPI, pydantic, uvicorn, websockets, …) | ~160 MiB + the Python 3.12 interpreter | installed package files ([`pyproject.toml`](../../platform/software/units/orchestrator/02-design/orc/pyproject.toml) dependency set) |
| FW-IO host simulator binary | 0.1 MiB | `02-design/build/` |
| Web app export (`out/`) | 5.2 MiB | `pnpm build` |
| App build toolchain (`node_modules`, incl. Electron 269 MiB) — only if the web app is built on the cell PC | 856 MiB | `du` after `pnpm install` |
| Run record of one simulated TV-1 run (`runs.db` rows + simulated camera PNGs) | 128 KiB + 16 KiB | `data/` after the measured run |

Software total: about **0.7 GiB**, **1.6 GiB** with the app toolchain, plus the Ubuntu installation. The run record
on the real cell also stores camera images per run ([ICD-06 §6.7](../../00-program/interfaces/ICD-06-device-protocols.md),
SYS-019); their size is not measurable until the real cameras run (04-build), which is why the recommendation keeps
≥ 32 GiB free.

### 2.4 Network

`/api/v1/ws/state` (one JSON frame per tick, [`api.py`](../../platform/software/units/orchestrator/02-design/orc/mcore_orc/api.py) `ws_state`), measured payload per client:

| Condition | Requested | Delivered | Frame size (mean / max) | Payload |
|---|---|---|---|---|
| Idle, arm parked | 30 Hz | 29.2 fps | 1 625 / 1 625 B | 47.4 kB/s = **0.38 Mbit/s** |
| Idle, arm parked | 60 Hz | 57.6 fps | 1 625 / 1 625 B | 93.7 kB/s = **0.75 Mbit/s** |
| TV-1 run at 50×, arm moving | 30 Hz | 23.4 fps | 1 736 / 1 862 B | 40.6 kB/s = 0.33 Mbit/s |
| TV-1 run at 50×, arm moving | 60 Hz | 40.6 fps | 1 727 / 1 864 B | 70.1 kB/s = 0.56 Mbit/s |

* WebSocket and TCP/IP framing add a few bytes per frame. Ten clients at 60 Hz need under 10 Mbit/s: any Ethernet,
  Wi-Fi or the USB-C link is enough for the stream.
* During the 50× run the delivered rate fell below the request: the stream shares SW-ORC's one Python event loop with
  the simulation running 50 times faster than real time. SW-ORC drops frames rather than delaying the engine
  (SW-ORC-R30); at real-time speed the cell does far less work per second.
* **First login** downloads the twin: `/twin/scene` 0.02 MiB, `/twin/arm` 0.05 MiB, `/twin/mesh/{UNIT}.glb` for 29 units
  9.69 MiB, and (web app only) the export 4.04 MiB: **13.8 MiB**, 0.8 s on localhost. Over a 20 Mbit/s Wi-Fi link that
  is about 6 s.
* `/ws` events are small and rare (one per step, process, alarm or control change).

## 3. Operator machine (SW-UI)

### 3.1 Desktop app (Electron 45)

| Measurement | Result |
|---|---|
| Resident memory, all Electron processes, at the login screen | 411 MiB |
| … logged in, full twin loaded | **487 MiB** |
| … during the TV-1 run (mean / peak) | 470 / **505 MiB** |
| JavaScript heap (renderer) | 50–69 MiB |
| Scene | **943 parts, 558 226 triangles**, 12 collision bodies, 978 geometries; vertex and index buffers **17 MiB** |
| GPU used | ANGLE Metal on Apple M1 Pro (integrated GPU), WebGL 2 |
| Frame rate, 1600 × 960 window, full cell, idle and during the 50× run | **60 fps** (display cap) |
| Display latency, frame received → drawn, p95 over 600 frames | **16.6 ms** idle, 16.2 ms during the run (SW-UI-R26 requires ≤ 100 ms) |

The GPU work is modest (17 MiB of geometry, one texture), so any GPU with hardware WebGL 2 should hold the frame rate;
the measured one is an integrated GPU. The app has not been measured on the N100's integrated GPU or on a low-end
Windows laptop yet (SW-UI design §12, "to measure in 04-build").

### 3.2 Web app (browser)

| Measurement | Result |
|---|---|
| Same scene (943 parts, 558 226 triangles, 17 MiB of buffers), WebGL 2 | loads |
| Headless Chromium with **software GL** (SwiftShader, no GPU) | **2 fps**: unusable for watching a run; a hardware GPU is required |
| JavaScript heap | 58 MiB |

A browser needs the same GPU as the desktop app. The same software-GL figure (2–6 fps) appears in CI
([SW-UI design §12](../../platform/software/units/operator-ui/02-design/design.md)); the e2e suite does not assert fps.

## 4. How each number was measured

All on 2026-12-16 on the development workstation: Apple M1 Pro (8 performance + 2 efficiency cores), 16 GiB, macOS,
Python 3.12.16, Node 22.23.2, the shared CAD environment, the simulated cell started by
[`tools/capture.sh`](tools/capture.sh) at `--speed 1` with the web build mounted, under `nice -n 10`, while other
agents used the machine (load average 7–10). Results are committed in [`measure/results/`](measure/results/).

| What | How | File |
|---|---|---|
| SW-ORC CPU and memory per phase | [`measure/sample_proc.py`](measure/sample_proc.py) wraps `mcore-orc serve` and samples `ps` (%CPU, RSS) of the process tree (SW-ORC + the FW-IO simulator) once a second; the phases (start-up, idle, TV-1 dry run, TV-1 run, collision checks) are the timestamps the capture script records | [`orc_server.csv`](measure/results/orc_server.csv), phases in [`app.json`](measure/results/app.json) |
| TV-1 dry run and run | the operator app, driven by [`tools/capture_guide.mjs`](tools/capture_guide.mjs) (Playwright + Electron): Reset, Dry run on `tv1`, then Start at 50× until Complete | [`app.json`](measure/results/app.json) |
| E-core starvation case | an earlier run of the same script with the whole job under macOS `taskpolicy -b` (background QoS: efficiency cores only) and the e2e-smoke dry run | this page (not repeated) |
| `/ws/state` bandwidth | [`measure/ws_bandwidth.py`](measure/ws_bandwidth.py) logs in as a second client and reads the stream for 15 s (idle) or 20 s (during the run) at 30 and 60 Hz; bytes are the JSON text of each frame | [`ws_state_idle.json`](measure/results/ws_state_idle.json), [`ws_state_tv1_run.json`](measure/results/ws_state_tv1_run.json) |
| First-login download | one client fetches `/twin/scene`, `/twin/arm` and every `/twin/mesh/{UNIT}.glb` the scene lists; the export size is the `out/` folder | [`login_download_bytes.json`](measure/results/login_download_bytes.json) |
| Electron memory | `ps` RSS of the Electron process and all its children (main, GPU, renderer, utility) at login, with the twin, and every 2 s during the run | [`app.json`](measure/results/app.json) |
| Scene and GPU | in the page: `CellView.stats()` (parts, triangles, fps, display latency, the same numbers the SW-UI e2e uses) and a walk over the three.js scene summing every geometry's vertex and index buffer bytes; the renderer string from `WEBGL_debug_renderer_info` | [`app.json`](measure/results/app.json) |
| Disk | `du`, `git count-objects -vH`, installed package file sizes from `importlib.metadata`, `runs.db` after the run | this page |

Re-run: `MCORE_ORC_PY=<python with SW-ORC> MCORE_CAPTURE_SAMPLE=docs/software/measure/results/orc_server
nice -n 10 docs/software/tools/capture.sh` after `pnpm build` in the app folder (see [simulation setup](simulation-setup.md)).
