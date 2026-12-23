# Simulation setup

Plane: [MCORE-54](https://plane.raybello.com/voltpak/browse/MCORE-54/) (SW-ORC),
[MCORE-57](https://plane.raybello.com/voltpak/browse/MCORE-57/) (SW-UI).

From a clean machine to a running simulated MCore cell, driven from the desktop app (Electron) or the web app. The
simulated cell is the real engine with every device simulated: the FW-IO firmware core as a host simulator, the
MCB-A/B/C, TMB, arm and camera simulators, the same checks, run record and live stream as a real run (SW-ORC-R34,
[SW-ORC design §5](../../platform/software/units/orchestrator/02-design/design.md)). All screenshots below are taken
from the real app against the simulator by [`tools/capture_guide.mjs`](tools/capture_guide.mjs) (CI takes them again
when the app or the orchestrator changes). How the pieces fit: [architecture](architecture.md).

## 1. Prerequisites

| Tool | Version | Why | Source |
|---|---|---|---|
| OS | SW-ORC: Linux (CI: Ubuntu; the native twin checker also on macOS arm64) or macOS (this guide: macOS on Apple silicon); Windows is not tested for SW-ORC. The app: Windows, macOS, Linux (SW-UI-R04) | SW-ORC needs Python 3.12, python-fcl wheels and a C++ compiler | CI runs `ubuntu-latest` ([`code-units.yml`](../../.github/workflows/code-units.yml)) |
| Git | any recent | clone | |
| Python | **3.12** (`requires-python >= 3.12`) | SW-ORC | [`pyproject.toml`](../../platform/software/units/orchestrator/02-design/orc/pyproject.toml); CI `python-version: "3.12"` |
| C++17 compiler | g++ (Linux) or Apple clang (Xcode command line tools) | SW-ORC compiles the FW-IO host simulator on its first start | [`build.py`](../../platform/firmware/units/io-firmware/02-design/sim/mcore_iob_sim/build.py) (`-std=c++17`) |
| Node.js | **24** (CI); 22 works for the build and the app (this guide was captured with 22.23.2) | the app build | [`code-units.yml`](../../.github/workflows/code-units.yml) `node-version: "24"` |
| pnpm | **12.8.1** (`packageManager`) | the app's package manager; `corepack` installs the exact version | [`package.json`](../../platform/software/units/operator-ui/02-design/app/package.json) |
| uv (optional) | any | a fast Python venv | |
| Browser (web app) | a current Chromium, Firefox or Safari with WebGL 2 | three.js twin | [system requirements](system-requirements.md) |

Resolved app versions (lockfile): Next.js 15.5.29, React 19.3.1, three.js 0.187.0, Electron 45.7.0, Playwright 1.66.0
([`pnpm-lock.yaml`](../../platform/software/units/operator-ui/02-design/app/pnpm-lock.yaml)). Disk and memory:
[system requirements](system-requirements.md).

## 2. Install

```sh
git clone https://github.com/raybello/MCore.git && cd MCore
```

**SW-ORC (Python).** One virtual environment for the orchestrator; it reads the cell layout and CAD exports from this
checkout ([`paths.py`](../../platform/software/units/orchestrator/02-design/orc/mcore_orc/paths.py)):

```sh
uv venv -p 3.12 .venv                       # or: python3.12 -m venv .venv
uv pip install -p .venv/bin/python -e platform/software/units/orchestrator/02-design/orc
.venv/bin/mcore-orc --help
```

**SW-UI (Node).**

```sh
cd platform/software/units/operator-ui/02-design/app
corepack enable && corepack prepare pnpm@12.8.1 --activate
pnpm install --frozen-lockfile
pnpm electron:install                        # the Electron binary (desktop app only)
MCORE_ORC_PY=../../../../../../.venv/bin/python pnpm build   # out/ (web export) + dist-electron/ (desktop shell)
cd -
```

`pnpm build` runs `gen:validators` (precompiled JSON-Schema validators from the SW-ORC schemas and action catalogue;
it imports SW-ORC, so `MCORE_ORC_PY` must name the Python of the SW-ORC environment, here the repository's `.venv`,
[`gen-validators.ts`](../../platform/software/units/operator-ui/02-design/app/scripts/gen-validators.ts)), `next build`, the
CSP hash step and the Electron bundle ([`package.json`](../../platform/software/units/operator-ui/02-design/app/package.json)).

## 3. Start the simulated cell

Create a login (the command asks for the password; roles `viewer`, `operator`, `engineer`,
[`auth.py`](../../platform/software/units/orchestrator/02-design/orc/mcore_orc/auth.py)), then start the server with the
web build mounted at `/`:

```sh
mkdir -p sim-data
.venv/bin/mcore-orc add-user op operator --data sim-data
.venv/bin/mcore-orc serve --sim --host 127.0.0.1 --port 8000 --speed 1 --data sim-data \
    --ui-dir platform/software/units/operator-ui/02-design/app/out
```

* `--sim` is required: only the simulated cell exists today ([`cli.py`](../../platform/software/units/orchestrator/02-design/orc/mcore_orc/cli.py)).
* `--speed` is the simulation clock factor (1 = real time); the app changes it per run (1× to 50×) through
  `POST /sim/speed`.
* `--host 0.0.0.0` makes it reachable from other machines (Ethernet, Wi-Fi, USB-C link).
* Start-up builds the twin, validates park and every stored transit against self-collision and compiles the FW-IO
  simulator the first time. Wait until `curl -s http://127.0.0.1:8000/api/v1/health` answers `{"ok":true,…}`;
  measured start-up times are in [system requirements](system-requirements.md).

## 4. Connect the app

**Desktop (Electron):**

```sh
cd platform/software/units/operator-ui/02-design/app
MCORE_CELL_URL=http://127.0.0.1:8000 pnpm electron
```

Without `MCORE_CELL_URL`, type the cell address on the login screen or press "Find cell on USB-C / LAN", which probes
the saved cell, `169.254.42.1:8000`, `mcore-cell.local:8000` and `localhost:8000`
([`electron/main.ts`](../../platform/software/units/operator-ui/02-design/app/electron/main.ts)).

**Web:** open `http://127.0.0.1:8000/` (or `http://<cell>:8000/`). It is the same export, served by SW-ORC.

![Login, desktop app](img/screens/sim-01-login.png)

![Login, web app served by the simulated cell](img/screens/web-01-login.png)

Log in as `op`. The workbench opens: activities on the left, the 3D cell in the middle (every unit from its CAD
export, the arm from the vendor model posed by SW-ORC), joints and signals on the right, the player at the bottom.
The status bar shows **Live** once the state stream runs.

![Workbench with the twin loaded](img/screens/sim-02-workbench.png)

## 5. Take control and load a recipe

Commands need the **control lock**: press **Take control** (the status bar shows `Control: op`). Viewers can watch
without it; a second operator asking for control gives you 10 s to refuse
([`auth.py`](../../platform/software/units/orchestrator/02-design/orc/mcore_orc/auth.py), SW-ORC-R31). In the guided
panel pick a recipe: `e2e-smoke` (one wafer, every station once) or `tv1` (test vehicle 1, the full process flow), both
from [`recipes/`](../../platform/software/units/orchestrator/02-design/orc/mcore_orc/recipes/). Recipes run in PackML
**Production** mode (guided); free sequences in **Manual** (advanced).

![Control taken, recipe tv1 selected](img/screens/sim-03-control-recipe.png)

The unit starts in PackML **Stopped**: press **Reset** to go to **Idle**. In the app, **Start** stays disabled until
the unit is Idle and the loaded recipe has a dry-run result ("Reset to Idle and dry run first",
[`GuidedPanel.tsx`](../../platform/software/units/operator-ui/02-design/app/src/components/GuidedPanel.tsx)).

## 6. Dry run

Press **Dry run** (with the recipe loaded; the screenshots use `tv1`). SW-ORC schedules the recipe on a shadow copy of the cell model and checks every step's interlocks
and every arm path against the twin (`POST /plan`, SW-ORC-R29); nothing moves. Each step in the activities tree turns
green (ok), amber (below a clearance rule) or red (contact or refused), and the plan status reads ok when all pass.
The dry run runs in a separate planning process, so the station poll and the FW-IO heartbeat are never held up
([MCORE-248](https://plane.raybello.com/voltpak/browse/MCORE-248/)); while it runs, starting a run or a manual action is refused with 409
([`api.py`](../../platform/software/units/orchestrator/02-design/orc/mcore_orc/api.py)). Measured duration:
[system requirements](system-requirements.md).

![TV-1 dry run: every step ok, estimated duration](img/screens/sim-04-dryrun-ok.png)

From the command line the same dry run prints one line per step:

```sh
.venv/bin/mcore-orc plan --recipe e2e-smoke --slots 1     # or --recipe tv1 --slots 1,2
```

## 7. A full TV-1 simulated run

With `tv1` dry-run and the unit Idle, set the speed (the `sim` box in the player: 1×, 2×, 5×, 10×, 20×, 50×) and
press **Start**. The
PackML state goes Idle → Starting → Execute; the arm, lids and shutter move in the 3D view from the `/ws/state`
stream, and the activities tree follows the step events. At the end the state is **Complete** and the run is in
**Runs** with its HTML report (`GET /runs/{id}/report`).

![TV-1 executing at 50×](img/screens/sim-05-tv1-running.png)

![TV-1 complete](img/screens/sim-06-tv1-complete.png)

Without the app:

```sh
.venv/bin/mcore-orc run --recipe tv1 --slots 1 --data sim-data --gantt tv1.png   # JSON summary + Gantt timeline
```

SW-ORC itself validates every step with the twin and the interlocks as it executes, and a refused step holds the run
with an alarm; the API accepts a recipe run without a prior dry run (the app asks for one, `mcore-orc run` does one
first), while a free sequence (Manual mode) must pass the dry run on the server before it starts
([`api.py`](../../platform/software/units/orchestrator/02-design/orc/mcore_orc/api.py) `start_run`,
[`cli.py`](../../platform/software/units/orchestrator/02-design/orc/mcore_orc/cli.py) `simulate`).

## 8. Reading collisions: red, amber, and the exclusion list

* **Red** = contact (distance ≤ 0); **amber** = closer than the pair's rule (for example 20 mm arm to another
  station, 10 mm to its own, 30 mm to the enclosure, 5 mm arm to itself). Both refuse the move in every mode; there is
  no override (SW-ORC Q6, [design §8.3](../../platform/software/units/orchestrator/02-design/design.md)).
* The dry-run result names each failing pair, its distance and rule; the app colours the same named parts and the
  arm's collision bodies (shown automatically when flagged; "Collision bodies" toggles them otherwise).
* Try it: **Advanced** tab, mode **Manual**, type joint angles `0, 40, 60, 0, 0, 0` and press dry run: the step and
  the parts turn red and Start is refused.

![A planted collision in advanced mode: red parts and failing pairs](img/screens/sim-07-collision-red.png)

The fixed structure (arm riser, deck, enclosure, electronics) is a hard body too (SW-ORC-R38): a jog to
`0, -110, -20, 40, 0, 0` is red on the riser and the held fork.

![A jog through the arm riser: 17 red pairs (riser, fork) and 2 amber (below rule) listed with body and part](img/screens/sim-08-riser-red.png)

**No exclusion.** The simulated cell applies no simulation-only exclusion: since the layout-E placement PR
([MCORE-38](https://plane.raybello.com/voltpak/browse/MCORE-38/)) it checks exactly what the real cell checks, and the
status bar shows no exclusion item. `GET /status` still reports `twin_exclusions` (empty). The former exclusions and
what removed them: [architecture §5.1](architecture.md).

## 9. Stop

Release control (or close the app: logout and window close release it), then stop the server with Ctrl-C. uvicorn
with open WebSocket streams can ignore one SIGTERM; if it does, stop it again or kill it after 5 s (as the e2e
harness does, [`orc-server.ts`](../../platform/software/units/operator-ui/02-design/app/e2e/orc-server.ts)). The FW-IO
simulator is a child process and exits with it.

## 10. Troubleshooting

| Symptom | Cause | Fix |
|---|---|---|
| `error: the following arguments are required: --sim` | only the simulated cell exists | add `--sim` (the real cell is planned (04-build)) |
| `ModuleNotFoundError: websockets` or WebSockets refused (no `Live`) | an old environment without the WebSocket extra | `pip install -e …/orc` again (`websockets>=12` is a dependency, [`pyproject.toml`](../../platform/software/units/orchestrator/02-design/orc/pyproject.toml)) |
| start-up fails compiling `iob_sim` | no C++17 compiler | install `build-essential` (Linux) or `xcode-select --install` (macOS) |
| start-up fails with `TaughtPoseError` | a taught or stored pose self-collides with the current geometry (SW-ORC-R37) | a CAD or placement change made a pose collide: check the message, re-plan transits (`mcore-orc plan-transits`), or go back to the last good commit |
| `/health` takes minutes | twin build and start-up validation | wait; the e2e harness allows 300 s. Times: [system requirements](system-requirements.md) |
| login works, nothing in 3D, "stale" overlay | `/ws/state` not reaching the app (proxy, firewall) | open TCP 8000 for WebSockets; the desktop app connects WebSockets straight to the cell |
| 401 then back at login | token expired (12 h) or the server restarted (sessions are in memory) | log in again |
| 403 "this session does not hold the control lock" | commands need the lock | Take control |
| 409 "recipes run in Production mode (guided)" / "free sequences run in Manual or Maintenance mode" | wrong PackML mode for the request | switch mode (guided tab = Production, advanced tab = Manual) |
| 409 "a dry run is already in progress" / "a run is executing" | the twin has one user at a time | wait for it to finish |
| Start greyed out, "Reset to Idle and dry run first" | guided Start needs Idle and a dry run of the loaded recipe | press Reset, then Dry run |
| `ORC_READBACK … ORC_TIMEOUT get heater/1/lid` alarms during a dry run | a busy CPU starved the station poll (seen with the old dry-run thread, fixed by the planning process, [MCORE-248](https://plane.raybello.com/voltpak/browse/MCORE-248/)); check `/status` `planner` is `process` and `MCORE_ORC_PLAN_PROCESS` is not `0` | acknowledge; give SW-ORC the CPU headroom of [system requirements](system-requirements.md) |
| `pnpm build` fails: "cannot import the SW-ORC package" | `gen:validators` imports SW-ORC | set `MCORE_ORC_PY` to the SW-ORC environment's Python |
| 409 "development (Maintenance) mode needs the key switch in MAINT" | Maintenance needs the hardware key (simulated input off) | use Manual for advanced work in simulation |
| a second recipe on the same simulated cell is refused at `di_check` | known bug: a completed e2e-smoke leaves the WET lid open ([MCORE-235](https://plane.raybello.com/voltpak/browse/MCORE-235/)) | restart the simulator between recipe runs until it is fixed |
| a client Hold during a refused step leaves the unit in Holding | known bug [MCORE-235](https://plane.raybello.com/voltpak/browse/MCORE-235/) | Abort, Clear, Reset; or restart the simulator |
| 3D view at a few fps | software GL (no GPU, VM, remote desktop) | use a machine with a GPU; see [system requirements](system-requirements.md) |
| Electron does not start on Linux CI | no SUID sandbox helper | pass `--no-sandbox` only there (as CI does) |
| CI `twin-native (macos-latest)` cancelled after 15 min with 0 steps, annotation "The job was not acquired by Runner of type hosted even after multiple attempts" | GitHub's hosted macOS arm64 pool gave the job no runner; GitHub cancels it itself at 900 s and `timeout-minutes` does not count that wait ([MCORE-261](https://plane.raybello.com/voltpak/browse/MCORE-261/)) | nothing to fix in the code: `code-units.yml` retries the leg once (`twin-native (macos-latest, retry)`) and `twin-native (macos-latest) verdict` passes only if an attempt ran and passed; when it says "Did not run", re-run the failed jobs before merging a twin-checker or SW-ORC change |
| port 8000 in use | another server | `--port 8001` and the same address in the app |

## 11. RBPC self-hosted GPU runner

RBPC is the self-hosted Windows GPU runner (Windows 11 Pro, RTX 5070 Ti) used by GPU-intensive CI
tasks (Isaac Sim, reinforcement-learning training). It is registered with the labels
`[self-hosted, windows, rbpc, gpu]`.

**Smoke test.** A manual-only workflow verifies the runner is healthy — `nvidia-smi` present and
responsive — and prints GPU numbers only: name, driver version, memory used/total, utilisation and
temperature. It prints no process table, no process names, and no personal data. It cleans up
its own workspace and old runner `_diag` logs (files older than 14 days).

**Log privacy.** This repository is public. Runner logs on `raybello/MCore` must never list desktop
programs, usernames in process names, or other personal data. The smoke job enforces this by using
`nvidia-smi --query-gpu=...` (never bare `nvidia-smi`). The `check_rbpc_smi` test in `gate-check.yml`
fails any PR that introduces a bare `nvidia-smi` call without `--query-gpu` on an rbpc runner.
`rbpc-smoke.yml` is the only RBPC workflow on `main` until PR #112 lands.

```sh
gh workflow run rbpc-smoke.yml -R raybello/MCore --ref main
```

The workflow writes a summary table to the GitHub Actions step summary. It never loads models or
starts Isaac Sim; it is read-only except for the cleanup step.

**Concurrency.** The workflow uses `concurrency: { group: rbpc-gpu, cancel-in-progress: false }` —
the same group as the `isaac-rl-visuals` job in PR #112 — so GPU-using jobs never overlap.

**Security.** The workflow is `workflow_dispatch` only. It does not run on push or pull requests,
which could allow untrusted code to run on the self-hosted machine (public-repo rule).

**ASCII rule for PowerShell scripts.** PowerShell 5.1 on Windows reads runner-generated `.ps1` files
without a BOM as ANSI. Non-ASCII characters (em dashes, curly quotes, etc.) become garbled bytes that
break string parsing with errors such as "An empty pipe element is not allowed". Every
`shell: powershell` run block in `.github/workflows/` must be pure ASCII. The
`.github/scripts/check_ps_ascii.py` lint step in `gate-check.yml` enforces this on every PR.

See [`.github/workflows/rbpc-smoke.yml`](../../.github/workflows/rbpc-smoke.yml) for the full source.
The runbook for configuring and re-registering the runner will be in `docs/operations/rbpc-actions-runner.md`
once PR #112 lands.
