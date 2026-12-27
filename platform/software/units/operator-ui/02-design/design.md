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
| MCore Cell | UNIT STATE (o) Execute | UNIT MODE Production (guided) |   [Release control] [theme] [logout] |
+--------------------------------------------------------------------------------------------------+
| Production (guided) | Manual (advanced) | Sequence editor | Runs and reports     PPR context: e2e-smoke 0.1.0 |
+---------------------+------------------------------------------------+---------------------------+
| Activities process  |                                                | Production (guided)       |
| tree  [Process|     |  3 collision / contact   2 below rule        |  recipe, slots, wafer     |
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
| |< <| > || [] |> >|  [==== steps strip / timeline scrubber ==========]  Live  00:12:31.4 / 00:19:51  sim 10x |
+--------------------------------------------------------------------------------------------------+
| Live 30 Hz  http://cell:8000  Simulated cell  Control: op  User op (operator)  Alarms 0  Safety ok  ...  |
+--------------------------------------------------------------------------------------------------+
```

* **Top bar:** product name, then labelled fields **Unit state** (icon + word, tone by state) and **Unit mode**, and
  **Key switch MAINT** when the IOB reads it; on the right only buttons: Take / Request / Release control, Force
  take-over (engineer), theme, log out.
* **Context bar:** the four workspaces and the PPR context (the open program).
* **Footer (status bar):** link state (Live n Hz / Stale / Disconnected), cell address, "Simulated cell", control-lock
  holder, user and role, alarms, safety state, twin simulation exclusions, frame and units.
* **No badges or pill-shaped elements** (owner UI review 2026-12-15): every element is a button, label text, a form
  field or footer information; status is coloured label text with an icon. Buttons are squared (2–4 px radius) as in
  the reference tools.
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
spacing (4–32 px), radii (2 / 3 / 4 px, squared as the reference tools), a type scale (11–18 px; Inter / system UI; tabular monospace for numbers),
motion (80 / 160 ms) and the 24 px minimum control size. `tokensCss()` turns it into CSS custom properties: light on
`:root`, dark on `:root[data-theme=dark]`; the 3D view reads the same tokens. Flat design: no gradients (a unit test
scans every source and the generated CSS), 1 px borders, no shadows; Lucide icons only; no emoji (a unit test scans
every source, style and test file for pictographic code points).

**Touch and tablets (owner review 2026-12-15):** on a coarse pointer (iPad, touch screen on the cell) every control
is ≥ 44 × 44 px (Apple HIG 44 pt; WCAG 2.2 SC 2.5.5), tree rows, table rows, tabs and panel headers grow to 40–44 px,
type steps up one size; with a mouse controls are ≥ 32 px (WCAG 2.2 SC 2.5.8 needs 24). Side panels narrow at
≤ 1400 px and ≤ 1100 px wide; sub-tab rows scroll instead of clipping. Icon + text pairs are centred on one axis
everywhere.

**Collapsible side panels (owner review 2026-12-15):** the left and right panels hide independently, or both at once
("3D only"), from the view toolbar or the keys `[`, `]` and `\`, so the 3D view can use the whole width while a
device or a simulation runs; the canvas resizes with the grid.

![3D only: both side panels collapsed](img/ui_3d_only.png)

| iPad landscape (1180 × 820, touch) |
|---|
| ![iPad touch layout](img/ui_ipad_touch.png) |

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

**Recipe builder (MCORE-261, PM-approved 2026-12-25).** The same canvas edits **recipes**: Start, the `start` steps,
a **Per wafer** marker, then the `flow` steps. A recipe opens from the cell (`GET /recipes/{name}?version=`) or a
`.yaml` / `.json` file (YAML 1.1, as SW-ORC's PyYAML reads it) and exports unchanged (canonical-equal; `{slot}` /
`@current`, `segment`, `pre`, `post`, `args`, `pipeline` kept; comments and aliases reported, read-only header fields
listed). **Save to cell** = `POST /recipes` (SW-ORC validates); **Dry run** = save if changed, then `POST /plan
{recipe, version}`; **Run in Production** opens the guided workspace with that version (Start = `POST /runs {recipe,
version}`). Operator expectations from RobotStudio / DELMIA program editors: insert after the selection, move up /
down, delete with the chain re-linked, undo / redo (Ctrl+Z, Ctrl+Shift+Z / Ctrl+Y), connections refused as they are
drawn (branch, merge, cycle, into Start) with the reason, the action's parameters as a table, arguments checked as
you type with Apply disabled while invalid, an editable step id, and the document kept across workspace switches.
Manual (advanced) shows the PackML commands under the sequence, so a sequence can be Reset and started there.
Logic: `src/lib/builder.ts` (unit tests `tests/unit/builder.test.ts`); e2e: `e2e/builder.spec.ts`; guide:
`docs/software/recipe-builder.md`.

![Node editor with a red node from the dry run](img/ui_node_editor.png)

**Signals monitoring, R21.** All safety inputs from `/status` (with healthy polarity: `door_L false` is an alarm,
`fault_arm not_wired` is "unavailable") and every value of the state frame grouped as PackML, Arm (MotionDevice),
Stages, Station …, Wafers (Product), Tools (Equipment/Tools); a filter, a watch list (add with +), breakpoints and
alarms with acknowledge. Breakpoint = Hold before the step: the app sends Hold when the step before it starts and the
engine holds at the boundary (C5; server-side breakpoints asked in [MCORE-233](https://plane.raybello.com/voltpak/browse/MCORE-233/)).

![Signals monitoring with a watch list](img/ui_signals_panel.png)

**Time readout (PM review fix 1).** One pair on the cell clock: the current program's run elapsed (from its first
step event to Complete / Stopped / Aborted) against the same program's dry-run estimate; without a run the elapsed side
is blank, never the cell's uptime (`src/lib/timeline.ts`).

**Twin exclusions (PM review fix 2).** The status bar count opens the list SW-ORC reports in `/status twin_exclusions`
(name, finding, reason, what removes it; simulation only, the real cell refuses). Seven are in force (03-review
table): F3, two for F9, `park-rest-p04-arm-int-r06`, `park-departure-arm-int` and `wet-handoff-link3-p04` (F10),
`cts-handoff-riser-arm-int` (F11).

**Fixed structure (owner report 2026-12-15: a held object passed through the arm riser).** SW-ORC now checks every
ARM-INT, FRM-BAS, FRM-ENC and in-reach ELC part as a hard body by part name (SW-ORC-R38, SW-ORC design 8.8); the app
animates exactly the validated stream and highlights the named part. e2e: a dry run with a held wafer shows no
structure highlight; a planted jog through the riser is red on the riser part and on the fork.

**Polling and long dry runs.** The 1 Hz status poll and the 2 Hz camera poll never stack requests (one in flight at a
time): during a long dry run Chromium had run out of sockets. Side panels collapse without a CSS transition (a busy
renderer stalled it and left the 3D view narrow).

**Development mode (PM review fix 3).** Maintenance is hardware-keyed (ARM-INT 6.3, ADR-0014): its button only sends
`POST /mode` and is disabled, with the reason as tooltip, unless SW-ORC reports the key switch in MAINT; the mode shown
is always SW-ORC's.

**Player and replay, R22.** Live: Play = Start (or Unhold when Held), Pause = Hold, Stop = Stop, Step = single step
(Unhold, then Hold when the next step starts), each enabled only when SW-ORC allows it. Replay: the scrubber covers the
buffered frames (10 min at 30 Hz); play at 0.25–4×, frame step, Live returns to the stream; nothing is sent to the
cell. Simulated cells: the simulation speed (1–50×, `POST /sim/speed`).

**Run a recipe and see how it performed ([MCORE-261](https://plane.raybello.com/voltpak/browse/MCORE-261/), SW-ORC
design 8.11).** The guided panel has a **Timing** field next to recipe, slots and wafer: the list is `GET /timings`
(schema-checked); `classic` is the default and the only selectable option, and the trained-policy slot `rl-policy`
is shown disabled with "(unavailable)" until SW-ORC registers it. The timing goes with the dry run and the start
(`POST /plan`, `POST /runs` `{timing}`); both request bodies are checked against the SW-ORC schemas `plan-request` /
`run-request` before they are sent. The flow:
1. recipe, slots, timing; **Dry run**: every move checked on the twin; Step information shows, for the selected step,
   the tightest clearance to the cell against its rule (and the closest pair), the arm's self clearance, the paddle
   tilt against its bound, and "Slip: not modelled" (SW-ORC reports null with its reason); the plan chip's tooltip
   names the run's tightest clearance;
2. **Reset**, simulation speed (1–50×, or **max**: SW-ORC runs the clock as fast as it computes), **Start**;
3. when the run ends the app loads `GET /runs/{id}/performance` (schema-checked) and shows one line under the
   commands: virtual cycle time, tightest clearance, tilt, with **Read-out**;
4. **Runs and reports → Performance**: virtual cycle time and the dry-run estimate, timing, state and twin result with
   the amber / red motion counts, tightest clearance (pair, step), arm self clearance, largest tilt (step), slip, and
   per step start, time, tightest clearance / rule, closest pair, tilt / bound and status;
5. **Play in 3D** loads `GET /runs/{id}/trajectory` (8,000 frames at most, every hand-off frame kept) into the player:
   the 3D view plays the recorded run on the cell clock at 0.25–100× (the player reads "Playback <run>", the time
   readout is elapsed / the run's own cycle time); **Live** returns to the stream. Nothing is sent to the cell.

The cycle times (with the MCORE-261 slow-zone 0.12 rad/s joint cap and departure settle) are asserted end to end by the
Playwright project `recipes` (§11): e2e-smoke 1,256.6 s, TV-1 slot 1 4,567.1 s, TV-1 slots 1-2 7,582.0 s of run time,
i.e. the cell clock at 1,257.2 / 4,567.7 / 7,582.6 s at the end of a `mcore-orc run` (its first step starts at 0.6 s).
Runbook with the screenshots and the playback:
[Run a test vehicle or e2e recipe](../../../../../docs/software/run-a-recipe.md).

**Runs and reports, R02, R31.** `GET /runs`, `/runs/{id}`, `/runs/{id}/report` (SW-ORC HTML in a sandboxed iframe,
no scripts), Export HTML (file save) and Export PDF (Electron `printToPDF` of the report in a script-disabled hidden
window; web: the browser's print). Images, metrology and probe results appear as SW-ORC adds them to the run record.

## 7. 3D twin (R05, R12, R26)

* **Models:** every unit is drawn from its **current CAD export** on the cell PC (`<unit>/02-design/cad/export/<UNIT>.glb`,
  the PRS units from SW-ORC's STEP cache of their mapped STEP, which SW-ORC flags when stale), loaded by SW-ORC exactly
  as the twin and `tools/assemble_cell.py` load them and served per unit as `GET /twin/mesh/{UNIT}.glb` (bench mm,
  Z up, placed, one node per part with its part name, **PBR colour and finish from `00-program/layout/materials.yaml`**).
  The view loads them without any simulation exclusion, so a part excluded from the checks is still drawn.
  Units without CAD yet are their envelope boxes in the translucent `envelope` look of materials.yaml. Measured on main:
  **943 parts, 435 298 triangles**.
* **Arm (R34):** the reBot B601-DM is drawn from the **vendor visual meshes** (Seeed-Projects/reBot-DevArm @ 99255f66,
  the commit SW-ORC's URDF joints come from; CERN-OHL-W-2.0, licence in `app/public/models/REBOT-LICENSE.txt`),
  decimated by `calcs/arm_visual.py` from 409 526 to 122 928 triangles (2.2 MB GLB, vendor materials: Seeed yellow,
  matte black, hardware black, anodised grey, silver trim). Each mesh is in its URDF link frame, so the view poses it
  with the `arm.bodies` link pose SW-ORC streams (base_link from link1 and J1); `tests/unit/fk.test.ts` proves the UI
  link transforms equal SW-ORC `fk_frames` within 0.1 mm at park and five random poses (fixture
  `calcs/fk_fixture.py`). ARM-INT's simplified link boxes are hidden when the vendor model loads.
* **Moving CAD:** the ARM-ATC changer is modelled in the park pose; it follows the flange (`rigid_followers`: link pose(t) × inv(link pose at park), the changer on the flange).
  **Tools:** each tool's own model is drawn where the cell model has it: parked as exported (rack slot or PRS dock), or
  **on the flange while coupled** (`tool_mounts`: flange(t) × inv(flange pose at its parking place, from the coupling
  path SW-ORC uses)). Fork = ARM-WEE CAD, scribe = PRS-T1S CAD (rev B); the probe (PRS-T2P), dispense (PRS-T3D) and
  nozzle (PRS-T4N) tools have **no CAD yet** in any branch (their units are not designed), so they show as their
  envelopes until those units export a GLB (ADR-0018), with no app change.
* **Collision bodies:** the twin's own simplified bodies (`GET /twin/arm`: link hulls, changer, fork neck, tines, wafer
  prism) are hidden behind the CAD models and shown with the "Collision bodies" toggle, and always when the dry run
  flags one red or amber.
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

### 7.1 Arm self-collision at rest (owner report 2026-12-15)

Root cause (`calcs/self_collision.py`, python-fcl exact distances, SW-ORC kinematics): **the ARM-INT park
[0, -75, -10, 70, 0, 0] deg itself self-collides** on the vendor collision meshes (non-adjacent link2-link6 -7.6 mm,
link1-link6 -2.4 mm, base_link-link6 -0.6 mm, link2-link5 -0.4 mm; the changer and fork neck hang into the arm's own
base). The rendering was not at fault: the UI pose equals SW-ORC forward kinematics within 0.1 mm. What the old view
showed on top: ARM-INT's simplified link boxes (drawn static at park) overlap each other by up to 76.7 mm, and the
twin's grown link hulls by up to 43.3 mm; neither is used for drawing any more (hulls only with the "Collision bodies"
toggle or when flagged). The twin had no self-collision check: SW-ORC-R37 adds it (SW-ORC design §8.7), and the dry run
reports self pairs (`b = "SELF"`) which the view colours on both bodies. Proposed park [0, -62.5, -45, 70, 0, 0] deg
(`calcs/park_search.out.md`: self ≥ 29.6 mm on the 5 mm pairs, ≥ 20.1 mm above every ICD-03 cell rule for every tool
state) is routed to ARM-INT (the passive J3 drop onto P04 and the parked envelope still to check). Until then the
simulation runs with two named, logged exclusions (SW-ORC finding F9).

![The idle arm, vendor model on SW-ORC kinematics, nothing highlighted](img/ui_idle_arm.png)

## 8. Security (R15, R23, R24, R30)

* The app has no path to the hardware except SW-ORC commands; SW-ORC enforces roles, the lock, the dry run and the
  interlocks, and the hardware chain (ELC-PWR, IOB HB1–HB8) is independent of both. Development mode is shown from the
  IOB key-switch input and requested through `POST /mode Maintenance`, which SW-ORC refuses without the key.
* **Electron (R24, [U3]):** `contextIsolation`, `sandbox`, no `nodeIntegration`, `webSecurity`; the renderer is
  served from `app://mcore` with a CSP (`script-src 'self'` + the SHA-256 of each inline bootstrap script of the
  export, computed by `scripts/csp.ts`; **no `'unsafe-eval'`** (PM review Q3: the validators are precompiled at build time by `scripts/gen-validators.ts`, ajv standalone code from the SW-ORC schemas and action catalogue; a schema SW-ORC publishes that differs from the compiled one is reported as drift and left to SW-ORC); `connect-src` = the app and the connected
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
| `GET /twin/mesh/{UNIT}.glb` | `api.py`, `twin/export.py` | every unit's current export per unit (incl. STEP-cache and envelope units; the PRS units have no GLB), without the simulation exclusions, with materials.yaml PBR colours |
| self-collision (SW-ORC-R37): `twin/selfcol.py`, `data/b601dm_collision.npz`, `calcs/arm_selfcol_cache.py`, `TaughtPoseError` at start-up, `check_path` keys self pairs per body pair, sim exclusions `arm-self-fold-arm-int-r06`, `cts-handoff-link4-base` | `twin/`, `cell.py`, `cli.py`, `tests/test_selfcol.py` | owner direction 2026-12-15 (the arm at rest collided with itself) |
| fixed structure as hard bodies (SW-ORC-R38): `config/twin.yaml` `structure`, `twin/exclusions.py`, per-part static bodies, reach test, `/status twin_exclusions`, transits re-planned | `config/twin.yaml`, `twin/validator.py`, `twin/exclusions.py`, `api.py`, `cli.py`, `twin/data/transits.json`, `tests/test_structure.py` | owner direction 2026-12-15 (a held object passed through the riser) |
| `tool_mounts`, `rigid_followers` in `/twin/scene` | `api.py`, `twin/export.py` | tool models on the flange while coupled; B601-DM links and the ARM-ATC changer follow their bodies |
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
| SW-UI-R01 | live camera inset (2 Hz poll, C2), job queue = recipe and program in the tree, run progress (tree run states, step strip, player clock), station status (Machine position, signals), alarms (signals tab, status bar, toasts), manual jog with limits (Joint jog, limits from `/twin/arm`, 10° band) | screenshots; e2e |
| SW-UI-R02 | Runs and reports: SW-ORC report, export HTML / PDF | `RunsView.tsx` |
| SW-UI-R03 | login, roles, same app on the web (served by SW-ORC `--ui-dir`) and desktop; cell address over Ethernet / Wi-Fi / USB-C link, discovery in the desktop app | e2e web + Electron projects |
| SW-UI-R04 | Electron + React + three.js; one codebase; Windows / macOS / Linux builds of the same shell (packaging in 04-build, Q1) | `app/` |
| SW-UI-R05 | §7; 30 Hz stream; display latency measured (§12) | e2e (`link2` moves), `viewStats()` |
| SW-UI-R06 | §6 guided; ladder; gated commands; step-through | e2e "guided" |
| SW-UI-R07 | §6 advanced; `/plan` before every move; Start only after the exact list passed | unit (`canStartSequence`), e2e "advanced" |
| SW-UI-R08 | §6 validation display | e2e: tree step red, legend, `fork-tines` and a cell part red, pair table |
| SW-UI-R09 | §3 layout | screenshots |
| SW-UI-R10 | §4; tests for gradients, emoji, icon library | `visual-rules.test.ts` |
| SW-UI-R11 | §6 editor and recipe builder; ajv; field paths | unit `validate.test.ts`, `builder.test.ts`; e2e "editor", "uploads", project `builder` |
| SW-UI-R12 | simulation through the same screens and stream; speed 1–50× | e2e at 50× |
| SW-UI-R13 | control lock: take, request, release, force, take-over prompt, read-only otherwise | e2e "take-over" |
| SW-UI-R14 | Playwright e2e on Electron (and web): login, guided run, advanced with a refused step, take-over, editor, uploads; unit tests for every validator | `e2e/flows.spec.ts`, `tests/unit/` |
| SW-UI-R15 | §8 | design review (I) |
| SW-UI-R16 | §2 | this document |
| SW-UI-R17 | §4; contrast test | `misc.test.ts` |
| SW-UI-R18 | TypeScript everywhere (strict, `noUncheckedIndexedAccess`, `noImplicitOverride`), ESLint + typescript-eslint, generated schema types with `--check` in CI | `tsconfig.json`, `eslint.config.ts`, `scripts/gen-types.ts` |
| SW-UI-R19 | `lib/packml.ts` gates; every refusal shown with paths | unit |
| SW-UI-R20 | link chip, stale overlay, back-off, no queued commands | unit `socket-replay.test.ts` |
| SW-UI-R21 | §6 signals | unit `misc.test.ts` |
| SW-UI-R22 | §6 player | unit |
| SW-UI-R23 | §8 | unit + e2e "uploads" |
| SW-UI-R24 | §8 | unit `math-protocol.test.ts`; Electron e2e |
| SW-UI-R25 | readouts with frame and unit (`lib/format.ts`), status bar "Bench frame, mm, Z up" | unit |
| SW-UI-R26 | §12 measurement | visuals run |
| SW-UI-R27 | keyboard reachable (native buttons, tabs, selects), player keys (Space replay play / pause, `.` `,` frame step, Home, End = Live; no cell command on a key), named views, 24 px minimum | design review (I) |
| SW-UI-R28 | §11 | CI job `operator-ui` |
| SW-UI-R29 | §9 | this document |
| SW-UI-R30 | §8 | unit (401 logout, countdown), e2e (take-over) |
| SW-UI-R31 | §6 runs | |
| SW-UI-R32 | pnpm 12.8.1 pinned in `packageManager`, `pnpm-lock.yaml`, `--frozen-lockfile` in CI | `app/package.json` |
| SW-UI-R33 | Next.js static export; `app://` protocol; web build served by SW-ORC; Playwright on both | `next.config.ts`, `electron/main.ts`, `playwright.config.ts` |
| SW-UI-R34 | vendor arm on SW-ORC link poses; self pairs highlighted; idle cell clean; current CAD exports with materials; tool models on rack / dock / flange | `fk.test.ts`, `plan-activities.test.ts`, e2e flows 1 and 3 |

## 11. Test strategy and CI (R14, R28)

* **Unit (Vitest):** `tests/unit/*.test.ts`, 117 tests (MCORE-261 added the timing selector, the read-out and the playback against the SW-ORC schemas): every validator (sequence / graph / recipe schemas from the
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
  error); take-over refused then handed over (app read-only). Each attempt starts from a clean cell state
  (`resetCell`: an engineer session forces the lock, aborts a run, sets Production and releases), and the take-over
  dialog may take up to 30 s to show: the request only passes when the requester asks again after 10 s (SW-ORC-R31),
  and on CI the software-GL renderer delayed the page's 1 Hz poll by 3–7 s (main @ 6ac393d) while SW-ORC answered in
  5–25 ms.
* **E2E, recipes ([MCORE-261](https://plane.raybello.com/voltpak/browse/MCORE-261/)):** `e2e/recipes.spec.ts`, the
  Playwright project `recipes` (headless Chromium, after `web` and `electron`), one fresh simulated cell per case:
  e2e-smoke slot 1, TV-1 slot 1, TV-1 slots 1-2. Each: timing classic (rl-policy disabled), dry run ok, a step's
  tightest clearance shown, Reset, run at max speed to Complete, the read-out (cycle time equal to the #129 re-plan,
  twin result ok, no amber or red step, tilt against 30°, the same numbers from the API, slip null), then playback:
  link2 moves in the 3D view, Live returns. With `RUNBOOK_VISUALS=1` the same test writes the runbook images
  (`docs/software/tools/runbook_visuals.sh`).
* **CI:** `code-units.yml` job `operator-ui`: pnpm (frozen lockfile, store cached), Electron and Playwright downloads
  cached, `gen:types --check`, `tsc --noEmit`, ESLint, Vitest with coverage, build, `xvfb-run pnpm e2e`. Electron runs
  with `--no-sandbox` only on CI runners (no SUID sandbox helper there); locally the Chromium sandbox stays on.

## 12. Visuals and measurements

Screenshots and the animation are taken from the app itself by `app/e2e/visuals.spec.ts` (Electron, against the
simulator); `calcs/make_gif.py` assembles the GIF. Frames are not committed.

| Measurement (R05, R26) | Value | Where |
|---|---|---|
| Scene size | 943 unit parts (435 298 triangles) + vendor arm (122 928 triangles) = 558 226 triangles, 12 collision bodies | `viewStats()`, e2e and visuals run |
| Frame rate, Electron, development Mac (Apple GPU), 1600 × 960, full cell, simulated run at 10× | **60 fps** (display refresh cap) | `img/frames/meta.json` of the visuals run |
| Display latency, frame received → drawn, p95 over 600 frames | **16.6 ms** (≤ 100 ms required; network excluded, localhost) | same |
| Headless CI (SwiftShader software GL) | 2–6 fps, not representative; the e2e suite does not assert fps | |
| N100 cell PC | to measure in 04-build (pre-review A6) | |

## 13. Cost, fabrication, Carvera

BOM $0 vs allocation $0. No parts, no fabrication route, no Carvera-milled parts (a code unit). Possible owner cost:
code-signing for distributable desktop installers (Q1); not needed for rev 1.

## 14. Questions for the Project Manager (recommended answers)

| # | Question | Recommendation |
|---|---|---|
| Q1 | Code signing (Apple Developer Program $99/yr; a Windows code-signing certificate) for desktop installers? | not in rev 1: unsigned internal builds and the web build; decide before shipping to customers |
| Q2 | Accept the additive SW-ORC display endpoints of §9 in this PR? | accept; the SW-ORC owner reviews `orchestrator/02-design/orc/` (tests green) |
| Q3 | `'unsafe-eval'` for ajv in the desktop CSP (C7)? | **PM: not accepted.** Done in this PR: precompiled validators, no `'unsafe-eval'` |
| Q4 | Operator confirmations inside recipes: rev 1 offers step-through (confirm every step). Should recipes carry explicit `confirm` steps? | yes, a PRC-RCP / SW-ORC change: an action `confirm {prompt}` that holds until the operator acknowledges, shown as a dialog in guided mode |
| Q5 | Fixed link-local address for the USB-C link: the app probes `169.254.42.1:8000` and `mcore-cell.local:8000` | SW-ORC 04-build fixes the address and the mDNS name; the app takes them from there |
| Q6 | Web build from another host than the cell would need CORS on SW-ORC | not needed: serve the web build from the cell (`--ui-dir`) |
| Q7 | The e2e flow runs one recipe per simulated cell until [MCORE-235](https://plane.raybello.com/voltpak/browse/MCORE-235/) is fixed | accept; SW-ORC fixes the Hold race (H) in its 04-build |

## 15. Build stage plan (04-build, after 03-review)

Move `02-design/app/` to `04-build/src/app/`; packaging (electron-builder) for Windows / macOS / Linux; precompiled
camera stream, valves, breakpoints and SW-CAM tool paths as the SW-ORC
intakes land; measure R26 on the N100 cell PC; report export checks with
real run images.
