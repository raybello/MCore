# SW-UI · Operator app — Design

Plane: [MCORE-57](https://plane.raybello.com/voltpak/browse/MCORE-57/) (SW-UI). Requirements: `01-requirements/requirements.md`
(R01–R15 from plan.md 7.4.4 as rewritten by PR #75, R16–R33 derived, owner directions of 2026-12-15). Interface:
SW-ORC design §10 (`platform/software/units/orchestrator/02-design/design.md`) and the SW-ORC JSON Schemas
(`orchestrator/02-design/orc/mcore_orc/schemas/`).

**BOM $0 vs allocation $0 (`00-program/bom/cost-allocations.md`).** A code unit: no hardware, no Carvera parts, no
order. The USB-C Ethernet adapter on the cell PC is SW-ORC's (PGM-BOM intake [MCORE-231](https://plane.raybello.com/voltpak/browse/MCORE-231/)).

**Working skeleton:** `02-design/app/` (TypeScript, pnpm, Next.js static export + Electron + three.js + React Flow).
It runs against the SW-ORC simulator today (`mcore-orc serve --sim --ui-dir app/out`) and is tested in CI
(`code-units` job `operator-ui`). It moves to `04-build/src/` after the owner passes 03-review, as SW-ORC's did.

![Main layout, light theme: activities tree, 3D cell, joint values, signals, player](img/ui_main_light.png)

## 1. Concept and alternatives

The app is a **client** of SW-ORC. Every authoritative check (interlocks, twin collision and clearance rules, the
dry run, PackML transitions, roles and the control lock) lives in SW-ORC on the cell PC. The app shows the engine's
state and results, sends commands only on an operator action, validates inputs early for fast feedback, and never
decides that a move is safe (owner decision 2026-12-15).

| Decision | Chosen | Alternatives and why not |
|---|---|---|
| UI framework | **Next.js 15 (App Router), React 19, static export** (owner direction 2026-12-15, R33) | Vite SPA: equivalent output, but the owner fixed Next.js; server-rendered Next: would need Node on the cell PC |
| Desktop shell | **Electron 45**, loads the export through `app://mcore` | Tauri: smaller, but a second language (Rust) and WebKit/WebView2 differences in WebGL; `file://`: no origin, CSP and fetch rules break (R33 forbids it) |
| 3D | **three.js 0.187**, plain (one `CellView` class) | react-three-fiber: adds a reconciler for a scene that changes only by matrices; Babylon.js: heavier, owner named three.js |
| Node editor | **React Flow (@xyflow/react 13)** | owner named it; rete.js / litegraph: less TS-native |
| State | **zustand vanilla store** (`src/state/store.ts`) | Redux: more ceremony; React context only: the 60 Hz stream must not re-render React |
| Validation | **ajv 8 (draft 2020-12)** on the schemas SW-ORC publishes | hand-written checks would drift from the engine |
| Types | **json-schema-to-typescript** from the SW-ORC schemas, CI drift check (R18) | hand-written types drift |
| Icons | **lucide-react** only (R10) | |

Geometry: the app draws **exactly the bodies the SW-ORC twin checks** (§7): every unit's parts from the twin
(`/twin/mesh/{UNIT}.glb`) and the arm's moving bodies (`/twin/arm`), posed by the engine in every state frame. So a
red part in the dry run is the same named mesh in the app, and the app needs no kinematics of its own.

## 2. Industry design language (R16; extends SW-ORC design §2)

The names below are those of PackML, OPC UA, teach pendants, offline-programming (OLP) tools and ISO 6983; sources are
SW-ORC design §2.6 [S1]–[S15] plus [U1]–[U4] below. Every screen, panel, control and state of the app uses them.

| App element | Name in the app | Industry term and source |
|---|---|---|
| Workspaces (top tabs) | **Production (guided)**, **Manual (advanced)**, Sequence editor, Runs and reports | PackML unit modes Production / Manual / Maintenance [S1, S3, S4] |
| Unit state chip (always visible) | `Stopped`, `Resetting`, `Idle`, `Starting`, `Execute`, `Completing`, `Complete`, `Holding`, `Held`, `Unholding`, `Suspending`, `Suspended`, `Unsuspending`, `Stopping`, `Aborting`, `Aborted`, `Clearing` | PackML base states, `UnitState` [S1, S3] |
| Mode chip | `Production (guided)`, `Manual (advanced)`, `Maintenance (development mode)` | PackML `UnitMode`; SYS-016 development mode = Maintenance (SW-ORC D2) |
| Command buttons | **Reset, Start, Hold, Unhold, Stop, Abort, Clear** | PackML commands [S1, S2]; CNC cycle start / feed hold / reset [S15] |
| Left panel | **Activities process tree**, tabs **Process / Product / Resource** | DELMIA PPR model and activities tree [S10]; Process Simulate, RobotStudio [S11, S13] |
| Tree nodes | program (recipe name + version), **Part operation W01**, **Tool change.n (tool)** with its operations, steps | DELMIA "Part Operation", "Tool Change" [S10]; ISO 6983 program / blocks [S15] |
| Step readout | **Step information**: block `N<index>`, action, arguments, interlocks checked, motions, joint margin, failing pairs | OLP "Tool path information" [S10]; ISO 6983 block number [S15] |
| Second tab | **Machine position**: fine stage (MCB-A) X/Y/Z, coarse stage (MCB-B) X/Y/θ, lids, shutter, spindle, hotplate | OLP "Machine position" [S10]; OPC 40501 Monitoring [S6] |
| Right panel | **Joint values and TCP**: J1…J6 with limit bars and the 10° joint-margin band, TCP X/Y/Z in **World**, tool on flange, speed class | teach pendant joint / TCP views, world/base/tool frames [S7–S9]; OPC 40010 `Axes/ActualPosition` [S5] |
| Jog | **Joint jog (PTP)** with increment 0.5/1/5/10 deg, "Dry run move", "Move" | PTP vs Cartesian jog, increment jog [S7–S9] |
| Signals | **Signals monitoring**: Signals, **Watch list**, **Breakpoints**, Alarms; columns Signal, Type (Bool/Real/Int/String), Status, Value | DELMIA "Signals Monitoring … Simulation, Breakpoints, Watchlist" [S10], RobotStudio I/O simulator [S11] |
| Player | go to start, frame back, **Play** (Start / Unhold), **Pause** (Hold), **Stop**, **Step** (single step), **Live**; timeline scrubber; replay speed; simulation speed | OLP simulation player [S10–S14]; single block [S15]; speed override (SW-ORC D3) |
| Validation | **Dry run**; statuses **ok / amber / red** per step, per part and per moving body | CNC dry run [S15]; OLP collision and reach checks [S10–S14] |
| 3D view | **Cell twin**; named views **Iso, Front, Top, Right**, Fit all; enclosure toggle; camera viewer inset | OLP 3D views and "Camera Viewer" [S10] |
| Control | **Control lock**: Take control / Request control / Release / Force (engineer); take-over prompt with 10 s | SW-ORC-R31; one active pendant / master control [U2] |
| Frames and units | "Bench frame, mm, Z up"; World / Base / Tool(TCP) | teach-pendant frames [S7–S9]; ADR-0018 |

Additional sources for the UI: [U1] WCAG 2.2, w3.org/TR/WCAG22 (contrast 1.4.3 / 1.4.11, use of colour 1.4.1, target
size 2.5.8). [U2] ABB / FANUC / KUKA controller "write access / master control" concept, as RobotStudio's "Request
write access" (new.abb.com/products/robotics/software-and-digital/robotstudio). [U3] Electron security checklist,
electronjs.org/docs/latest/tutorial/security. [U4] Next.js static exports, nextjs.org/docs/app/guides/static-exports.

**Status colours** (R17, the owner rule): **red = collision / contact / refused**, **amber = below a rule**, green = ok,
blue = active / selected. The same tokens colour the 3D parts, the tree nodes, the editor nodes, the step strip of the
player and the chips; every status also has an icon and a word (OctagonX "red", TriangleAlert "amber", CircleCheck
"ok"), never colour alone.

## 3. Layout (R09)

Described in words and with screenshots of this app (the reference screenshots of the owner are not reproduced).

```
+--------------------------------------------------------------------------------------------------+
| MCore Cell | (o) Execute | Production (guided) |           Live 30 Hz | Control: op | op . operator |
+--------------------------------------------------------------------------------------------------+
| Production (guided) | Manual (advanced) | Sequence editor | Runs and reports     PPR context: e2e-smoke 0.1.0 |
+---------------------+------------------------------------------------+---------------------------+
| Activities process  |                                                | Production (guided)       |
| tree  [Process|     |  legend: Cell twin | 3 collision | 2 below rule|  recipe, slots, wafer     |
| Product|Resource]   |                                       [Iso]    |  Dry run  Start  [chip]   |
|  e2e-smoke 0.1.0    |            3D cell twin (three.js)    [Front]  |  Reset Hold Unhold Stop   |
|   Cell operation    |                                       [Top]    |  Abort Clear              |
|    di_check         |                                       [Right]  |  PackML ladder            |
|   Part operation W01|                                       [Fit]    +---------------------------+
|    load ...         |                                                | Joint values and TCP      |
|    Tool change.1    |                            +----------------+  |  J1 [====|======] 0.00 deg|
+---------------------+                            | Camera  [role] |  |  TCP X/Y/Z (World)        |
| Step information |  |                            |   2 Hz frame   |  +---------------------------+
| Machine position    |  X right . Y back . Z up   +----------------+  | Signals monitoring        |
|  N3 to_cts transfer |                                                |  Signals|Watch|Breakpoints|
|  dry run ok ...     |                                                |  Signal Type Status Value |
+---------------------+------------------------------------------------+---------------------------+
| |< <| > || [] |> >|  [==== steps strip / timeline scrubber ===========]  Live 00:12:31.4 / 00:19:51 sim 10x |
+--------------------------------------------------------------------------------------------------+
| http://cell:8000 | Bench frame, mm, Z up | Alarms 0 | Safety ok | Twin: 2 named simulation exclusions |
+--------------------------------------------------------------------------------------------------+
```

* **Top bar:** product name, PackML state (icon + word, tone by state), unit mode, key-switch indicator when the IOB
  reads MAINT, link state (Live n Hz / Stale / Disconnected), control-lock holder and the Take / Request / Release /
  Force buttons, user and role, theme toggle, log out.
* **Context bar:** the four workspaces and the PPR context (the open program), "Simulated cell" when SW-ORC runs
  simulated.
* **Left:** activities process tree (Process / Product / Resource), with per-step status icons, run state, and a
  breakpoint dot per step; below it Step information and Machine position.
* **Centre:** the 3D cell twin with legend, view toolbar, stale overlay and the camera viewer inset.
* **Right:** the workspace's control panel (guided or advanced), Joint values and TCP, Signals monitoring.
* **Bottom:** the player and timeline with the step strip (one cell per step, coloured by dry-run status, then by run
  state), and the status bar.
* **Sequence editor:** action catalogue (left), React Flow canvas (centre), Sequence and Node inspector (right).
* **Runs and reports:** run record table and steps (left), the SW-ORC report in a sandboxed frame with Export HTML /
  Export PDF (right).

| Light | Dark |
|---|---|
| ![main light](img/ui_main_light.png) | ![main dark](img/ui_main_dark.png) |

## 4. Visual standard and tokens (R10, R17, R27)

`src/lib/tokens.ts` is the single token file: 24 colour tokens per theme (bg, surface 1–3, border, text, text-muted,
accent, status ok / amber / red with their soft backgrounds, viewport, grid, part greys, arm, stale), 3D status fills,
spacing (4–32 px), radii (4 / 6 / 8 px), a type scale (11–18 px; Inter / system UI; tabular monospace for numbers),
motion (80 / 160 ms) and the 24 px minimum control size. `tokensCss()` turns it into CSS custom properties: light on
`:root`, dark on `:root[data-theme=dark]`; the 3D view reads the same tokens. Flat design: no gradients (a unit test
scans every source and the generated CSS), 1 px borders, no shadows; Lucide icons only; no emoji (a unit test scans
every source, style and test file for pictographic code points).

Contrast, checked by `tests/unit/misc.test.ts` for both themes: text, muted text, red, amber, ok and accent ≥ 4.5:1 on
every surface, status text on its soft background ≥ 4.5:1, strong borders ≥ 3:1 (WCAG 2.2 SC 1.4.3, 1.4.11).

## 5. Architecture

```
            cell PC (N100)                                        operator PC / tablet / cell screen
+------------------------------------+        Ethernet / Wi-Fi /   +-----------------------------------------+
| SW-ORC  mcore-orc serve            |        USB-C network link   | Electron shell (main.ts)                |
|  REST /api/v1  (design §10.2)      |<--- app://mcore/api/v1 ---->|  app:// protocol: export files + CSP    |
|  WS   /api/v1/ws/state 30-60 Hz    |<-------- ws:// direct ------|  API proxy to the connected cell        |
|  WS   /api/v1/ws (events)          |                             |  preload bridge (cell, discover, files) |
|  static web build at /  (--ui-dir) |---- http://cell:8000/ ----->|  renderer = the same Next.js export     |
+------------------------------------+    (web build, browser)     +-----------------------------------------+
```

Renderer modules (`app/src/`):

| Module | Role | Tested by |
|---|---|---|
| `lib/api.ts` | REST client for every §10.2 resource; FastAPI error bodies → `ApiError {status, message, errors[path, reason]}`; 401 → logout | unit |
| `lib/socket.ts` | reconnecting WebSocket: back-off 0.5 → 5 s, stale after 500 ms, read-only | unit |
| `lib/packml.ts` | the 17 states, guided path, tones; **command / start / mode gates** (online, role, lock, `allowed_commands`, mode, key switch) | unit |
| `lib/validate.ts` | ajv 2020 on the published schemas and each action's schema; SW-ORC path format `$.steps[3].args.station`; upload checks | unit |
| `lib/sequence.ts` | graph ↔ steps (mirror of SW-ORC `from_graph`), JSON documents, MSL export | unit |
| `lib/plan.ts` | dry-run result → highlights per part and per moving body (red wins), failing pairs, step-list key | unit |
| `lib/activities.ts` | the activities tree (operations per wafer, tool changes as nodes, status roll-up), Product rows | unit |
| `lib/replay.ts` | 18 000-frame ring buffer (10 min at 30 Hz), replay cursor | unit |
| `lib/signals.ts` | signal rows with type and status, watch lists, breakpoint rule | unit |
| `lib/tokens.ts`, `lib/format.ts`, `lib/control.ts` | tokens and contrast, readouts with units, control-lock view and the 10 s countdown | unit |
| `state/store.ts` | the app state and actions (login, bootstrap, polling 1 Hz, sockets, dry runs, start, commands, mode, manual actions, breakpoints, step-through, single step) | unit (fake SW-ORC) + e2e |
| `twin/math.ts` | row-major poses, lid / shutter articulation (same rule as the SW-ORC twin), wafer poses on seats and paddle | unit |
| `twin/CellView.ts` | three.js scene, materials from tokens, highlights, stats (fps, triangles, display latency) | e2e |
| `components/*.tsx` | the panels of §3 | e2e |
| `electron/main.ts`, `preload.ts`, `protocol.ts` | shell, proxy, CSP, navigation lock, bridge; `protocol.ts` pure helpers | unit (`protocol.ts`) + e2e |

Data flow: the state frames go into the replay buffer, not into React state; the 3D view reads the newest (or the
replayed) frame on every animation frame, panels sample it at 4–15 Hz. `/status` and `/control` are polled at 1 Hz
and refreshed after every command; events (`step`, `control`, `alarm`) update the run state of the tree at once.

## 6. Modes and editors

**Production (guided), R06.** Recipe from `GET /recipes`, cassette slots (1–5) and lot wafer diameter
(99.5–100.5 mm, SW-ORC-R15) → **Dry run** (`POST /plan {recipe}`): the scheduled step list (per wafer, e.g.
`W01.load`) replaces the outline in the tree with a status per step. The PackML ladder lists Stopped → … → Complete
with the current state highlighted (exception states shown below it). Only the commands SW-ORC lists in
`allowed_commands` are enabled, and only for the lock holder with the operator role. **Start** is enabled in Idle,
Production mode, after a dry run. **Step-through** holds before every step (PackML Hold at the step boundary) and the
operator confirms each one ("Confirm and continue" = Unhold), which is how "the operator confirms where the recipe
asks" is done until recipes carry explicit confirmation steps (Q4).

![Guided mode during a simulated run](img/ui_guided_mode.png)

**Manual (advanced), R07.** Unit mode buttons (Manual; Maintenance only with the key switch; Production). Any action
of the catalogue (`GET /actions`) with JSON arguments validated against its schema as you type; **Dry run**
(`POST /plan`) or **Execute** (`POST /manual/action`, which SW-ORC plans again before it moves). **Joint jog (PTP)**
with limits from `/twin/arm` and "Dry run move" / "Move". A sequence from the editor is shown with its plan chip and
can start only if exactly that step list passed its dry run (`stepsKey`), and SW-ORC checks again.

![Advanced mode: a planted collision, step and parts red](img/ui_advanced_collision.png)

**Validation display, R08.** The dry run's `motions[].violations[]` give pair, body (`a`), part (`b`, `b_part`),
distance and rule. The app colours the part `UNIT/part` and the moving body red (contact) or amber (below rule), marks
the step red in the tree and the step strip, auto-selects the first problem step, and lists the failing pairs worst
first (Step information). Selecting a step narrows the highlights to that step.

**Sequence editor, R11.** React Flow canvas with Start and action nodes (tool changes drawn with the wrench icon),
action catalogue by category, node inspector with argument JSON checked against the action schema, **Validate**
(local graph rules + ajv on the `graph` and `sequence` schemas, then `POST /sequences/compile {kind: graph}`),
**Dry run** (node statuses red / amber / ok on the canvas), **Import** (`.json` sequence or graph, `.msl`, `.yaml`) and
**Export** (sequence JSON, graph JSON, MSL). Imports: extension allow-list, ≤ 1 MiB, UTF-8 without NUL (R23); JSON is
parsed as data and validated in the app; MSL and YAML go to `POST /sequences/upload`, so SW-ORC compiles them; nothing
imported runs in the app.

![Node editor with a red node from the dry run](img/ui_node_editor.png)

**Signals monitoring, R21.** All safety inputs from `/status` (with healthy polarity: `door_L false` is an alarm,
`fault_arm not_wired` is "unavailable") and every value of the state frame grouped as PackML, Arm (MotionDevice),
Stages, Station …, Wafers (Product), Tools (Equipment/Tools); a filter, a watch list (add with +), breakpoints and
alarms with acknowledge. Breakpoint = Hold before the step: the app sends Hold when the step before it starts and the
engine holds at the boundary (C5; server-side breakpoints asked in [MCORE-233](https://plane.raybello.com/voltpak/browse/MCORE-233/)).

![Signals monitoring with a watch list](img/ui_signals_panel.png)

**Player and replay, R22.** Live: Play = Start (or Unhold when Held), Pause = Hold, Stop = Stop, Step = single step
(Unhold, then Hold when the next step starts), each enabled only when SW-ORC allows it. Replay: the scrubber covers the
buffered frames (10 min at 30 Hz); play at 0.25–4×, frame step, Live returns to the stream; nothing is sent to the
cell. Simulated cells: the simulation speed (1–50×, `POST /sim/speed`).

**Runs and reports, R02, R31.** `GET /runs`, `/runs/{id}`, `/runs/{id}/report` (SW-ORC HTML in a sandboxed iframe,
no scripts), Export HTML (file save) and Export PDF (Electron `printToPDF` of the report in a script-disabled hidden
window; web: the browser's print). Images, metrology and probe results appear as SW-ORC adds them to the run record.

## 7. 3D twin (R05, R12, R26)

* **Scene:** `GET /twin/scene` (units, articulations resolved to their parts and pivot, tool units, seats, rules,
  warnings) and `GET /twin/arm` (the twin's 12 moving bodies: link1–6 hulls, changer / tool bodies, fork neck, tines,
  wafer prism, in their body frames). Unit geometry: `GET /twin/mesh/{UNIT}.glb`, the twin's own parts per unit
  (bench mm, Z up, already placed, one node per part with the part name), for every unit including the PRS units that
  only have a STEP cache and the units that are envelope boxes (drawn translucent). Measured on main: **937 parts,
  428 982 triangles** for the whole cell (`viewStats()` in the e2e suite).
* **Live:** each `/ws/state` frame carries `arm.bodies` (the bench-frame 4×4 of every moving body for the current
  joints, tool and wafer-on-paddle, computed by the engine with `Twin.placed_moving`), lids and shutter (0..1, applied
  with the twin's articulation rule: translate × value, or rotate about Y through the hinge), tool locations (a tool
  unit in the rack is hidden when its tool is elsewhere, as the twin's `sync_tools`) and wafer locations (a Ø100 disc on
  its seat from `seats`, or on the paddle following the wafer body).
* **Simulation:** SW-ORC runs it; the app shows it through the same stream (R12). The e2e suite runs e2e-smoke at 50×
  and asserts that link2 moves and the run completes.
* **Performance (R26):** see §12 for the measured frame rate and display latency. The view renders on demand of the
  browser's animation frame; React does not re-render at the stream rate.
* **Display only:** colours come from the dry run; the app computes no distance and no kinematics.

![Simulated e2e-smoke run playing in the 3D view](img/ui_sim_run.gif)

## 8. Security (R15, R23, R24, R30)

* The app has no path to the hardware except SW-ORC commands; SW-ORC enforces roles, the lock, the dry run and the
  interlocks, and the hardware chain (ELC-PWR, IOB HB1–HB8) is independent of both. Development mode is shown from the
  IOB key-switch input and requested through `POST /mode Maintenance`, which SW-ORC refuses without the key.
* **Electron (R24, [U3]):** `contextIsolation`, `sandbox`, no `nodeIntegration`, `webSecurity`; the renderer is
  served from `app://mcore` with a CSP (`script-src 'self'` + the SHA-256 of each inline bootstrap script of the
  export, computed by `scripts/csp.ts`, + `'unsafe-eval'` for ajv only, C7; `connect-src` = the app and the connected
  cell; `object-src 'none'`, `base-uri 'none'`, `frame-ancestors 'none'`); navigation outside `app://mcore` and new
  windows are refused; permission requests denied; `<webview>` blocked; static files only inside the export (no `..`,
  no NUL, no backslash; unit tested); the preload exposes five typed calls (cell get / set / discover, save text,
  print PDF). The API proxy forwards only `/api/v1/*` and only to the cell the operator chose.
* **Sessions (R30):** a 401 from any request logs out; logout and window close release the lock; the take-over prompt
  shows the 10 s countdown with Refuse / Hand over now.
* **Uploads (R23):** checked before parsing (type, 1 MiB, UTF-8, NUL), JSON parsed as data, MSL / YAML compiled only by
  SW-ORC; nothing is executed. The report frame is `sandbox=""` (no scripts, no same-origin).

## 9. Interface (ICD: SW-ORC design §10, successor of ICD-06 §6.7)

Used as specified: `/health`, `/auth/login|logout`, `/control` (+ acquire, respond, release), `/status`, `/stations`,
`/schemas`, `/schemas/{name}`, `/actions`, `/recipes`, `/recipes/{name}`, `/sequences/compile`, `/sequences/upload`,
`/plan`, `/runs` (+ `{id}`, report, resume), `/command`, `/mode`, `/manual/action`, `/manual/jog`, `/alarms` (+ ack),
`/cameras/{role}/frame`, `/twin/scene`, `/sim/speed`, `/ws/state?hz=30`, `/ws`.

**Additive display endpoints added to SW-ORC in this PR (R29, C3, C4; SW-ORC tests green: 53 passed, 92 % coverage,
ruff clean; new `tests/test_api_ui.py`):**

| Change | File | Why |
|---|---|---|
| `GET /twin/arm` | `mcore_orc/api.py`, `twin/export.py` | the moving bodies as meshes, so the app draws what the twin checks and a violation's body name is a mesh name |
| `arm.bodies` in every `/ws/state` frame (cached per joint vector) | `api.py` | the engine's poses; the app needs no kinematics |
| `GET /twin/mesh/{UNIT}.glb` | `api.py`, `twin/export.py` | the twin's parts per unit, incl. STEP-cache and envelope units (the PRS units have no GLB) |
| `seats`, `articulations_resolved` in `/twin/scene` | `api.py`, `twin/export.py` | wafer positions; lids and shutter without pattern matching in the app |
| `mcore-orc serve --ui-dir <dist>` (static mount after the API routes) | `api.py`, `cli.py` | R03: the web app served from the cell PC |
| `MovingBody.local_faces` | `twin/validator.py` | keeps the triangles the hulls are built from (no behaviour change) |

**Intakes filed to SW-ORC:** [MCORE-232](https://plane.raybello.com/voltpak/browse/MCORE-232/) valves and vacuum in the
stream (C1); [MCORE-233](https://plane.raybello.com/voltpak/browse/MCORE-233/) server-side breakpoints (C5);
[MCORE-234](https://plane.raybello.com/voltpak/browse/MCORE-234/) camera stream and SW-CAM job exposure (C2, C6);
[MCORE-235](https://plane.raybello.com/voltpak/browse/MCORE-235/) **bugs found by the e2e suite**: a client Hold racing
a step refusal kills the run task (unit stuck in Holding), and a completed e2e-smoke leaves the WET lid open so the next
run's `di_check` is refused. The e2e flow runs one recipe per simulated cell until that is fixed.

## 10. Requirement trace

| Req | How it is met | Evidence |
|---|---|---|
| R01 | live camera inset (2 Hz poll, C2), job queue = recipe and program in the tree, run progress (tree run states, step strip, player clock), station status (Machine position, signals), alarms (signals tab, status bar, toasts), manual jog with limits (Joint jog, limits from `/twin/arm`, 10° band) | screenshots; e2e |
| R02 | Runs and reports: SW-ORC report, export HTML / PDF | `RunsView.tsx` |
| R03 | login, roles, same app on the web (served by SW-ORC `--ui-dir`) and desktop; cell address over Ethernet / Wi-Fi / USB-C link, discovery in the desktop app | e2e web + Electron projects |
| R04 | Electron + React + three.js; one codebase; Windows / macOS / Linux builds of the same shell (packaging in 04-build, Q1) | `app/` |
| R05 | §7; 30 Hz stream; display latency measured (§12) | e2e (`link2` moves), `viewStats()` |
| R06 | §6 guided; ladder; gated commands; step-through | e2e "guided" |
| R07 | §6 advanced; `/plan` before every move; Start only after the exact list passed | unit (`canStartSequence`), e2e "advanced" |
| R08 | §6 validation display | e2e: tree step red, legend, `fork-tines` and a cell part red, pair table |
| R09 | §3 layout | screenshots |
| R10 | §4; tests for gradients, emoji, icon library | `visual-rules.test.ts` |
| R11 | §6 editor; ajv; field paths | unit `validate.test.ts`, e2e "editor", "uploads" |
| R12 | simulation through the same screens and stream; speed 1–50× | e2e at 50× |
| R13 | control lock: take, request, release, force, take-over prompt, read-only otherwise | e2e "take-over" |
| R14 | Playwright e2e on Electron (and web): login, guided run, advanced with a refused step, take-over, editor, uploads; unit tests for every validator | `e2e/flows.spec.ts`, `tests/unit/` |
| R15 | §8 | design review (I) |
| R16 | §2 | this document |
| R17 | §4; contrast test | `misc.test.ts` |
| R18 | TypeScript everywhere (strict, `noUncheckedIndexedAccess`, `noImplicitOverride`), ESLint + typescript-eslint, generated schema types with `--check` in CI | `tsconfig.json`, `eslint.config.ts`, `scripts/gen-types.ts` |
| R19 | `lib/packml.ts` gates; every refusal shown with paths | unit |
| R20 | link chip, stale overlay, back-off, no queued commands | unit `socket-replay.test.ts` |
| R21 | §6 signals | unit `misc.test.ts` |
| R22 | §6 player | unit |
| R23 | §8 | unit + e2e "uploads" |
| R24 | §8 | unit `math-protocol.test.ts`; Electron e2e |
| R25 | readouts with frame and unit (`lib/format.ts`), status bar "Bench frame, mm, Z up" | unit |
| R26 | §12 measurement | visuals run |
| R27 | keyboard reachable (native buttons, tabs, selects), player keys (Space replay play / pause, `.` `,` frame step, Home, End = Live; no cell command on a key), named views, 24 px minimum | design review (I) |
| R28 | §11 | CI job `operator-ui` |
| R29 | §9 | this document |
| R30 | §8 | unit (401 logout, countdown), e2e (take-over) |
| R31 | §6 runs | |
| R32 | pnpm 12.8.1 pinned in `packageManager`, `pnpm-lock.yaml`, `--frozen-lockfile` in CI | `app/package.json` |
| R33 | Next.js static export; `app://` protocol; web build served by SW-ORC; Playwright on both | `next.config.ts`, `electron/main.ts`, `playwright.config.ts` |

## 11. Test strategy and CI (R14, R28)

* **Unit (Vitest):** `tests/unit/*.test.ts`, 91 tests: every validator (sequence / graph / recipe schemas from the
  repository, action arguments, upload checks, JSON parsing), gating, store against a fake SW-ORC (login, catalogue,
  sockets, frames, step events, breakpoints, step-through, single step, dry runs, refusals with plans, control lock,
  401 logout), sockets with fake timers, replay, plan highlights, activities, signals, tokens and contrast, pose math,
  Electron protocol helpers, visual rules. Coverage scope: `src/lib`, `src/state`, `src/twin/math.ts`,
  `electron/protocol.ts`; components and the three.js class are covered by e2e. Threshold 80 % lines.
* **E2E (Playwright):** `e2e/flows.spec.ts`, two projects, each against its own `mcore-orc serve --sim` started by
  `e2e/global-setup.ts` with test users: **web** (headless Chromium on the export served by SW-ORC) and **electron**
  (the Electron build, `app://`). Flows: login and twin loaded, take control; guided e2e-smoke dry run, step-through
  with confirmation, run to Complete with the twin moving; planted collision (step and parts red, Start refused);
  node graph build, dry run (red node) and export JSON / MSL; rejected uploads (schema path, file type, SW-ORC script
  error); take-over refused then handed over (app read-only).
* **CI:** `code-units.yml` job `operator-ui`: pnpm (frozen lockfile, store cached), Electron and Playwright downloads
  cached, `gen:types --check`, `tsc --noEmit`, ESLint, Vitest with coverage, build, `xvfb-run pnpm e2e`. Electron runs
  with `--no-sandbox` only on CI runners (no SUID sandbox helper there); locally the Chromium sandbox stays on.

## 12. Visuals and measurements

Screenshots and the animation are taken from the app itself by `app/e2e/visuals.spec.ts` (Electron, against the
simulator); `calcs/make_gif.py` assembles the GIF. Frames are not committed.

## 13. Cost, fabrication, Carvera

BOM $0 vs allocation $0. No parts, no fabrication route, no Carvera-milled parts (a code unit). Possible owner cost:
code-signing for distributable desktop installers (Q1); not needed for rev 1.

## 14. Questions for the Project Manager (recommended answers)

| # | Question | Recommendation |
|---|---|---|
| Q1 | Code signing (Apple Developer Program $99/yr; a Windows code-signing certificate) for desktop installers? | not in rev 1: unsigned internal builds and the web build; decide before shipping to customers |
| Q2 | Accept the additive SW-ORC display endpoints of §9 in this PR? | accept; the SW-ORC owner reviews `orchestrator/02-design/orc/` (tests green) |
| Q3 | `'unsafe-eval'` for ajv in the desktop CSP (C7)? | accept for rev 1; precompile the validators at build time in 04-build and drop it |
| Q4 | Operator confirmations inside recipes: rev 1 offers step-through (confirm every step). Should recipes carry explicit `confirm` steps? | yes, a PRC-RCP / SW-ORC change: an action `confirm {prompt}` that holds until the operator acknowledges, shown as a dialog in guided mode |
| Q5 | Fixed link-local address for the USB-C link: the app probes `169.254.42.1:8000` and `mcore-cell.local:8000` | SW-ORC 04-build fixes the address and the mDNS name; the app takes them from there |
| Q6 | Web build from another host than the cell would need CORS on SW-ORC | not needed: serve the web build from the cell (`--ui-dir`) |
| Q7 | The e2e flow runs one recipe per simulated cell until [MCORE-235](https://plane.raybello.com/voltpak/browse/MCORE-235/) is fixed | accept; SW-ORC fixes the Hold race (H) in its 04-build |

## 15. Build stage plan (04-build, after 03-review)

Move `02-design/app/` to `04-build/src/app/`; packaging (electron-builder) for Windows / macOS / Linux; precompiled
validators and a CSP without `'unsafe-eval'`; camera stream, valves, breakpoints and SW-CAM tool paths as the SW-ORC
intakes land; measure R26 on the N100 cell PC; report export checks with
real run images.
