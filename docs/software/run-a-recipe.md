# Run a test vehicle or e2e recipe

Plane: [MCORE-261](https://plane.raybello.com/voltpak/browse/MCORE-261/) (SW-ORC),
[MCORE-54](https://plane.raybello.com/voltpak/browse/MCORE-54/) (SW-ORC),
[MCORE-57](https://plane.raybello.com/voltpak/browse/MCORE-57/) (SW-UI).

Run the test-vehicle recipe TV-1 (`tv1`) or the e2e recipe (`e2e-smoke`) on a simulated cell, from the operator
app or from the SW-ORC API and command line, and read how the run performed:

* the **virtual cycle time**;
* the **tightest clearance per step (least slack to its rule)**, and the closest pair;
* the **paddle tilt** against its bound;
* **slip**, which the twin does not model, so it reads "not modelled", never 0;
* every **amber or red** motion.

Then **play the run back** in the 3D view.

Every screenshot and the animation on this page come from the app driving a simulated SW-ORC, and from the run SW-ORC
recorded. `docs/software/tools/runbook_visuals.sh` takes them (section 6). Nothing is drawn by hand.

Set up the simulated cell first: [Simulation setup](simulation-setup.md). How the pieces fit:
[Architecture](architecture.md). The numbers and rules behind the read-out are in
[SW-ORC design §8.11](../../platform/software/units/orchestrator/02-design/design.md).

## 1. What runs, and what is checked

| Recipe | What it does | Slots |
|---|---|---|
| `e2e-smoke` 0.1.0 | one wafer WIO → PAL → CTS (coat) → CUR (soft bake) → PAL → PRS (scan) → WET → back | 1 |
| `tv1` 0.2.0 | the full TV-1 flow per wafer: coat, soft bake, scribe, WET etch and strip, inspect, dispense, 8 parts placed, cure, probe test, 8 tool changes | 1, or 1-2 |

* **Every move is checked on the twin, in every mode.** SW-ORC checks each step and each move against the cell
  twin before it moves: every hand-off, tool change and transit, along its whole path. It also applies the roof
  detector keep-out boxes ([MCORE-168](https://plane.raybello.com/voltpak/browse/MCORE-168/)).
* **What refuses a move.** A distance below its rule is amber, a contact is red. Either one refuses the move, in
  every mode. No software setting turns this off, and the hardware safety chain is never overridable from software.
* **Timing.** The arm timing is **classic** (the default, and today the only working option). Every segment runs
  at its speed-class cap: free 250, opening 100 (WET shutter, 60°/s joint cap), slow_zone 100 (park cradle and rack
  slot, 0.12 rad/s joint cap after 1.0 s settle on entry and departure), corridor 20, final 5, dock 2 mm/s (all
  slow-zone classes capped at 0.12 rad/s).
* **The trained timing comes later.** The trained speed controller arrives with the RL training work. Until then
  `rl-policy` is listed but cannot be chosen.
* **No timing can beat the caps.** Whatever a timing asks for, SW-ORC clamps every segment to its speed-class cap
  ([SW-ORC design §7](../../platform/software/units/orchestrator/02-design/design.md)).

## 2. From the operator app

Start a simulated cell and open the app ([Simulation setup](simulation-setup.md), sections 3 and 4). Log in as an
operator and take control.

**1. Pick the recipe, its slots and the timing.** Use **Production (guided)** on the right. Choose the recipe, type
the cassette slots (`1`, or `1,2`) and keep the wafer diameter at 100 mm. **Timing** reads `classic (default)`, and
`rl-policy (unavailable)` is greyed out.

![Recipe tv1, slot 1, timing classic](img/runbook/rb-01-recipe-slots-timing.png)

**2. Dry run.** Press **Dry run**. SW-ORC plans every step and checks every move on the twin; nothing moves.

* The **activities tree** on the left shows a status per step.
* The **step strip** at the bottom colours each step.
* The **chip** next to Start reads `Dry run OK`, with the estimate. Hover over it to see the tightest clearance of
  the whole recipe.
* **Select a step** in the tree. **Step information** then shows the step's tightest clearance (least slack to its rule)
  (with the closest pair), the arm's self clearance, the paddle tilt against its 30° bound, and "Slip: not
  modelled".

![TV-1 dry run: a step's tightest clearance, tilt and slip](img/runbook/rb-02-dry-run-step-clearance.png)

**3. Run.** Press **Reset**: the unit goes to Idle. Pick the simulation speed in the player bar:

* **1–50×** to watch the run live;
* **max** to let SW-ORC run the clock as fast as it computes.

Then press **Start**. Same speed or not, the result is the same, because one clock drives the whole cell
(SW-ORC-R34). At max, TV-1 with two wafers takes about 6–10 min of wall time, for 2 h 06 min of cell time.

**4. Read the result.** When the run ends, a line under the PackML commands gives the virtual cycle time, the
tightest clearance and the tilt. Press **Read-out** (or open **Runs and reports**, select the run and the
**Performance** tab). It shows:

* the virtual cycle time and the dry-run estimate;
* the timing;
* the state and the twin result, with the amber and red motion counts;
* the tightest clearance of the run, with its pair and step;
* the arm's self clearance;
* the largest tilt, with its step;
* slip, as not modelled;
* per step: start, time, tightest clearance / rule, closest pair, tilt / bound and status.

![Performance read-out of TV-1 slot 1](img/runbook/rb-03-performance-readout.png)

**5. Play it back.** Press **Play in 3D**. The app loads the run SW-ORC recorded and plays it in the 3D view.

* The player reads `Playback <run>`.
* The scrubber spans the whole run, and the time is elapsed against the run's own cycle time.
* Speeds go from 0.25× to 100×.
* **Live** (the last player button) returns to the live stream.
* Nothing is sent to the cell.

![Playback of the recorded TV-1 run in the 3D view](img/runbook/rb-04-playback.png)

![TV-1 slot 1 played back at 100x](img/runbook/rb-05-playback.gif)

## 3. From the API and the command line

The same flow without the app. Everything is on `http://<cell>:8000/api/v1` with a bearer token
([SW-ORC design §10](../../platform/software/units/orchestrator/02-design/design.md)). The request and answer
schemas are published at `GET /schemas/<name>`: `plan-request`, `run-request`, `plan-result`, `performance`,
`timings`, `trajectory`.

```bash
CELL=http://127.0.0.1:8000/api/v1
TOK=$(curl -s -X POST $CELL/auth/login -H 'content-type: application/json' \
      -d '{"username":"op","password":"..."}' | python3 -c 'import json,sys; print(json.load(sys.stdin)["token"])')
H="Authorization: Bearer $TOK"
curl -s -H "$H" $CELL/timings                                            # classic (default); rl-policy unavailable
curl -s -X POST -H "$H" -H 'content-type: application/json' $CELL/plan \
     -d '{"recipe":"tv1","cassette_slots":[1,2],"wafer_d_mm":100,"timing":"classic"}' > plan.json
curl -s -X POST -H "$H" $CELL/control/acquire -H 'content-type: application/json' -d '{"force":false}'
curl -s -X POST -H "$H" -H 'content-type: application/json' $CELL/command -d '{"command":"Reset"}'
curl -s -X POST -H "$H" "$CELL/sim/speed?speed=1000000"                  # simulated cell: as fast as it computes
curl -s -X POST -H "$H" -H 'content-type: application/json' $CELL/runs \
     -d '{"recipe":"tv1","cassette_slots":[1,2],"wafer_d_mm":100,"timing":"classic"}'   # -> {"run_id": ...}
curl -s -H "$H" $CELL/runs/<run_id>/performance                          # after the run: the read-out
curl -s -H "$H" "$CELL/runs/<run_id>/trajectory?max_frames=8000"         # the recorded run, for playback
```

A recipe saved from the recipe builder ([Build a recipe or sequence](recipe-builder.md)) or uploaded with
`POST /recipes` is planned and run by its version:

```bash
curl -s -X POST -H "$H" -F file=@tv1-0.2.1.yaml $CELL/recipes                      # SW-ORC validates and stores it
curl -s -X POST -H "$H" -H 'content-type: application/json' $CELL/plan \
     -d '{"recipe":"tv1","version":"0.2.1","cassette_slots":[1],"wafer_d_mm":100}'
```

* Without `version`, `/plan` plans the built-in recipe, as before.
* Every recipe plan and every run answer names the recipe it resolved, in `"recipe": {"name", "version", "sha256",
  "source": "built-in" | "upload"}`.

What SW-ORC refuses:

* An unknown or unavailable `timing`, such as `"rl-policy"` today, answers **400** with the valid names. It is
  never replaced by classic.
* A recipe runs only in Production mode, and only for the session that holds the control lock.
* A `version` the cell does not have answers **404** with the versions it has.
* An upload with a built-in's name and version but other content answers **409**: upload it under a new version.

One command does a dry run, the run and the read-out on a fresh simulated cell, with no server and no app:

```bash
cd platform/software/units/orchestrator/02-design/orc
python3 -m mcore_orc.cli timings
python3 -m mcore_orc.cli plan --recipe tv1 --slots 1 --timing classic          # dry run, per step status and read-out
python3 -m mcore_orc.cli run  --recipe tv1 --slots 1,2 --timing classic --report tv1_perf.json
```

`run` prints one line per step: start, time, tightest clearance (rule, slack) and pair, tilt / bound, amber and red.
Then it prints the run summary as JSON (`virtual_s`, `cycle_s`, `timing`, `summary`, `frames`). `--report` writes the
full read-out, the same JSON as `GET /runs/{id}/performance`.

## 4. Reading the read-out

| Field | Meaning |
|---|---|
| `cycle_s`, "Virtual cycle time" | The run's own duration on the cell clock: first step start to the end of the run. |
| `virtual_end_s` | The cell clock at the end of the run. In `mcore-orc run` the clock already reads 0.6 s at the first step (IOB settle at cell start), so this is `cycle_s` + 0.6 s there. Earlier records (SW-ORC design 8.5) quote this one. |
| `plan_est_s` | The dry-run estimate: steps one after another at the speed-class caps. The run overlaps station processes, so it can be shorter or longer. |
| `min_clearance`, "Tightest clearance" | The least slack to its rule: each moving body (links, tool, fork, wafer) against the cell (stations, fixed structure, walls, deck, keep-outs), the pair with the least slack = distance − rule. It is **not the smallest distance**: on TV-1 the fork passes 1.25 mm from the CUR-HOT plate (rule 0, slack 1.25 mm), closer than the tightest pair (the wafer 11.24 mm from the CTS lid, rule 10, slack 1.24 mm) but with more slack. `≥` marks a lower bound (the twin reports a bound far from the rule). The field name is kept for compatibility. |
| `min_self` | The same for the arm against itself. It leaves out the near pairs: those are proven by the static certificate of SW-ORC design 8.3. SELF values are lower bounds. |
| `tilt_deg` / `tilt_bound_deg` | The largest paddle tilt from level while a wafer is on the fork, against the 30° bound (`config/twin.yaml`). |
| `slip` | Always null, with `slip_reason`: the SW-ORC twin has no wafer slip model. The tilt bound is its retention rule. |
| amber / red | Counts of motions below their rule or in contact. Both refuse the move, so a completed run has 0 of each; a dry run can show them. |

## 5. Expected results (classic timing, MCORE-261 slow-zone cap & departure settle)

Updated on 2026-12-27 after enforcing the `SLOW_ZONE_V_RAD_S` = 0.12 rad/s joint-speed cap on `slow_zone`, `corridor`,
`final` and `dock` and adding the 1.0 s `lead-in` settle on departure from rest inside a slow zone (park cradle and
rack slot; WET `opening` stays at 100 mm/s / 60°/s so the WET shutter window remains 10.74–10.80 s inside the 12 s
target and 15 s guard). `mcore-orc run`, the API and the app give the same numbers, to 0.1 s.

* TV-1 saved from the builder as `0.2.1` and run with that version gives the same plan and the same cycle times
  (`docs/software/tools/builder_version_check.py`).
* e2e-smoke rebuilt node by node in the builder gives the same plan and cycle time (Playwright project `builder`).

| Run | State | `cycle_s` | clock at end | Tightest clearance (least slack to its rule) | Arm self (rule) | Max tilt / bound | Amber / red | Frames |
|---|---|---:|---:|---|---|---:|---:|---:|
| e2e-smoke slot 1 | Complete | 1,256.6 s | 1,257.2 s | wafer to the CTS-SPN lid (M07), 11.24 mm (10 mm) | ≥ 5.04 mm (5 mm) | 28.9° / 30° | 0 / 0 | 4,345 |
| TV-1 slot 1 | Complete | 4,567.1 s | 4,567.7 s | the same pair, 11.24 mm (10 mm) | ≥ 5.04 mm (5 mm) | 28.9° / 30° | 0 / 0 | 18,483 |
| TV-1 slots 1-2 | Complete | 7,582.0 s | 7,582.6 s | the same pair, 11.24 mm (10 mm) | ≥ 5.04 mm (5 mm) | 28.9° / 30° | 0 / 0 | 37,896 |

* **Clock at end.** With the MCORE-261 slow-zone joint cap and departure settle (SW-ORC design 8.5): 1,257.2 / 4,567.7 /
  7,582.6 s (up +72.2 / +260.2 / +452.3 s from the pre-fix #129 runs at 1,185.0 / 4,307.5 / 7,130.3 s).
* **Who checks these numbers.** `tests/test_e2e.py` (SW-ORC) and the Playwright projects `recipes` and `builder`
  (SW-UI) assert them on every pull request.
* **Tightest clearance.** It is the place on the CTS-SPN coater under the raised lid: SW-ORC finding F3 gives the
  fork 11.2 mm there.

![Tightest clearance per step (least slack to its rule)](img/runbook/rb-06-clearance.png)

## 6. Regenerating the visuals

```bash
cd platform/software/units/operator-ui/02-design/app && pnpm build      # the app the simulator serves
MCORE_ORC_PY=/path/to/python docs/software/tools/runbook_visuals.sh     # all three cases, or "TV-1 slot 1"
```

The script does three things:

1. It runs the Playwright project `recipes` with `RUNBOOK_VISUALS=1`. That is the same end-to-end test CI runs, on
   a fresh simulated cell per case.
2. The test writes `rb-01` to `rb-04` from the TV-1 slot 1 case, plus the 3D view frames of the playback.
3. `docs/software/tools/runbook_charts.py` assembles `rb-05-playback.gif` from those frames, and `rb-06-clearance.png`
   from the runs' `GET /runs/{id}/performance`.

## 7. Troubleshooting

* **Start stays disabled.** You need the control lock, Production mode, PackML Idle (press **Reset**) and a dry run
  of the same recipe and slots.
* **A second run on the same simulated cell is refused at `di_check`.** A completed run leaves the WET lid open on
  the simulator ([MCORE-235](https://plane.raybello.com/voltpak/browse/MCORE-235/)). Restart the simulated cell
  between runs; the tests use one fresh cell per run.
* **"Run has no recorded trajectory".** Only simulated runs record one. A run on the real cell is shown live and in
  the replay buffer. Runs recorded before MCORE-261 load without one.
* **400 on `timing`.** Only `classic` works today; `GET /timings` lists the names.
