# SW-ORC native twin checker: benchmark and verification (MCORE-54, MCORE-248)

Plane: [MCORE-54](https://plane.raybello.com/voltpak/browse/MCORE-54/) (SW-ORC),
[MCORE-248](https://plane.raybello.com/voltpak/browse/MCORE-248/) (SW-ORC). PR #82.

Code: `src/twin-native/` (C++17, Coal 3.0.3, pybind11). Raw numbers: `src/twin-native/bench/results_macos.json`
(Apple M1 Pro, this page) and `src/twin-native/bench/results.json` (first measurement, 2-core Linux).

**The Python checker stays the authoritative safety checker.** The engine uses the native checker only through
`MCORE_ORC_TWIN_CHECKER` (default `python`; see "Engine flag" below), and switching it to `native` needs its own owner
review.

## 1. check_path on macOS (the reference workstation)

**Machine:** Apple M1 Pro (8 performance + 2 efficiency cores), macOS, Python 3.12.16, Coal 3.0.3 from the `libcoal`
wheel, built with Apple clang `-O3`. Shared workstation: 1-minute load 4 to 8 from other jobs during every run, every
run under `nice -n 10`. One run per figure.

**Workload:** all 531 `check_path` calls (56,232 samples) of one simulated TV-1 wafer run (slot 1), replayed with the
lid and tool state each call saw (`bench/reference.py` records it once; `bench/compare.py` times a variant and compares
every call). Python + FCL is timed with a fresh twin whose memo fills as in a real run.

| Checker | Total | vs Python | Calls that differ from Python | Calls where native reports less |
|---|---|---|---|---|
| Python + FCL (engine today) | 222.9 s | 1x | reference | reference |
| C++ + Coal, straight port | 157.9 s | 1.4x | 0 of 531 | 0 |
| pose by pose, early exit (PR #82 as opened) | 55.4 s | 4.0x | 0 of 531 | 0 |
| same, faster rounding (below) | 51.5 s | 4.3x | 0 of 531 | 0 |
| **pair by pair**, early exit | 42.2 s | 5.3x | 0 of 531 | 0 |
| pair by pair + **query memo**, 1 thread | 22.2 s | **10.0x** | 0 of 531 | 0 |
| pair by pair + memo, 2 threads | 12.9 s | 17.3x | 0 of 531 | 0 |
| pair by pair + memo, 3 threads (the default on a 4-core cell PC) | 10.7 s | **20.8x** | 0 of 531 | 0 |

"Differ" (`mcore_twin_native.differences`): verdict, status, messages; per pair the status, the rule and any positive
distance (0.021 mm, the rounding of both); the violation keys. "Reports less" (`never_less`): the native verdict is
better than Python's or a Python violation is missing. Penetration depth and the triangle named in a penetration are
not compared: neither engine defines them.

![check_path on macOS](img/twin_native_macos.png)

### What each change bought (profiled with macOS `sample`)

| Change | Profile before it | Effect |
|---|---|---|
| Faster `round(x, n)` (exact `x·10ⁿ` rounding away from a decimal tie, the decimal string route only near one) | `snprintf`/`strtod` 3 % of the time | 55.4 → 51.5 s |
| **Pair by pair**: each pair (body, static part) and self pair walks the whole path with its own early-exit bound; the rows are merged in Python's insertion order | 91 % in Coal distance queries (static pairs 58 %, self pairs 40 %), map and sort overhead 3 % | 51.5 → 42.2 s |
| **Query memo**: the answer of each distance query, keyed by pair, stage (hull, coarse, exact, point model), the static part's articulation transform and the sample pose (integer millidegrees, exact). An exact distance is reused; a "not below this limit" answer is reused only for a query whose limit is at or below it, which Coal would answer the same way. Every exact distance still comes from Coal. Persistent across calls, capped at 3 M entries. | 36 % of the samples repeat (151 calls are fully repeated: a stored leg, then the whole transit, then the fixed-leg wrapper) | 42.2 → 22.2 s; 137,436 exact and 184,185 bound answers from the memo, 263,790 Coal queries |
| **Threads sized to the cores** (`default_threads()`: cores this process may use, minus one, at most 4; `taskset` is honoured on Linux). Pairs are scheduled dynamically, so the early exit is unchanged | after the memo, 97 % in Coal | 22.2 → 12.9 s (2) → 10.7 s (3) |
| GIL released around every native call (`check_path`, `check_pose`, `pose_ok`, `edge_ok`, `rrt_connect`) | `check_path` and `rrt_connect` already released it | other Python threads (the API loop) run during a check |
| BVHs persistent | already: built once per `NativeTwin` | none |
| Motion bound (distance at the last sample minus the largest rigid displacement of a ball holding the body since): **measured and dropped** | | answered 10,285 queries of 585,000, all cheap, 0.1 s of 22 s; not worth its extra safety argument |
| Swept-AABB broad phase | the box-gap pre-filters run per sample and cost < 1 % after the memo | not built: nothing left to gain |

No rule, tolerance, margin or sampling step was changed for any of this; every variant gives the same answer on all
531 calls (and on the near-contact set, section 3).

### Ratio on the cell PC class (projected)

The ratio is of two CPU-bound programs on the same machine, so it carries over to the N100 if both slow down alike.
SW-ORC-R28 assumes the N100 is at most 2.5x slower per core than the M1 Pro (UNVERIFIED). On that basis: Python + FCL
about 560 s, native on 1 thread about 55 s (10x), on 3 threads about 30 s (about 18x: the N100's 4 cores share one
cache and the scaling from 2 to 3 threads was already sub-linear here). **Projection, to be measured on the N100.**
The first measurement of PR #82 on a 2-core x86-64 Linux box gave 3.8x for the pose-by-pose early exit, against 4.0x
here, which supports carrying the ratio over.

## 2. Parity on the corpus

All 531 calls, every variant in the table: 0 differences and 0 calls where native reports less (`bench/compare.py`
exits 2 on any such call). The tests (`src/twin-native/tests/`) also check every variant on random multi-waypoint
paths on both twins, twice (the second time from the memo), the insertion order of violations and pairs, single
poses (all three verdicts), moved lids and absent tools, `pose_ok`, edges, and identical `rrt_connect` paths.

## 3. Randomised set near contacts (`bench/near_contacts.py`)

Short paths (three waypoints, perturbed by 0.3, 1 and 3 deg) around every hand-off and tool-change waypoint (own
station, lid open, seat or tool contact allowed, as the engine checks them) and around random poses whose smallest
slack to a rule is within -3 to +5 mm; strict twin (the real cell) and simulation twin; native on 1 and on 4 threads.

**After the MCORE-249 fix (the result that counts):**

| Twin | Paths | Samples | Python verdicts ok / amber / red | Differ (1 thread / 4 threads) | Native reports less |
|---|---|---|---|---|---|
| strict | 2,193 | 25,660 | 1,164 / 579 / 450 | **0 / 0** | **0** |
| sim | 2,193 | 25,541 | 1,316 / 542 / 335 | **0 / 0** | **0** |

Python and native now agree on all 4,386 paths, verdicts, messages and every pair.

**Before the fix** (PR #82 as reviewed): the same paths gave 17 (strict) and 15 (sim) differences, identical on 1 and
4 threads, none where native reported less. Every one came from the seat excuse: in contact (distance ≤ 0) with its
own station, a wafer, the tines or the neck was excused as designed seat contact if the **first** contact FCL returned
was on a seat face (`num_max_contacts=1`), while native required **every** contacting triangle to be a seat face.
Each difference was checked pose by pose (`seat_only` in the script classified 28 directly; in the other 4 the path
aggregate hid it, and per pose every differing pair was a Python-excused seat contact, rule -inf, that native reported
red). Example (CTS-SPN hand-off waypoint perturbed by 3 deg, lid open): at sample 10 the fork tines penetrate the
**CTS J01 spindle shaft by 0.91 mm** and Python excused it; at PRS-CHK the tines went 0.3 mm into a barb and a pin.
One call differed only in the joint-margin message (8.5 against 8.9 deg), because the first red pose moved.

**The fix** ([MCORE-249](https://plane.raybello.com/voltpak/browse/MCORE-249/), `mcore_orc/twin/validator.py`
`_check_pose`): where the contact can be excused (own station, contact allowed, wafer / tines / neck, or a tool in its
cradle), FCL returns every contact (`num_max_contacts` = the station's triangle count); the seat excuse holds only if
all of them are seat faces, and the part named is the first non-seat triangle. Test:
`02-design/orc/tests/test_twin.py::test_seat_contact_is_excused_only_if_every_contact_is_a_seat_face` (the example
pose is red on the J01 spindle shaft at -0.91 mm on both twins; the real CTS place hand-off still passes). What it
changes in the verdicts above: 6 strict and 3 sim paths that Python passed as amber or ok are now red.

**Runs after the fix:** the TV-1 corpus re-recorded with the fixed checker is the same 531 calls with the same Python
results on every call (0 differences to before); TV-1 and e2e-smoke in shadow mode complete exactly as before
(39 / 39 and 15 / 15 steps, dry run ok, 531 and 136 calls compared, 0 disagreements). No taught or stored path
touches a non-seat part while seated, so no new red appears in them. Python + FCL on the corpus: 217.6 s after the fix
(222.9 s before, same machine, within the run-to-run spread under shared load); native 22.5 s on 1 thread, 0 of 531
calls differ.

## 4. Engine flag and shadow mode

`MCORE_ORC_TWIN_CHECKER` (`mcore_orc.twin.validator.CHECKER_ENV`) selects who answers `Twin.check_path` and the
transit planner `rrt_connect`:

| Value | check_path | rrt_connect | Use |
|---|---|---|---|
| `python` (**default**) | Python | Python | the safety checker, unchanged |
| `shadow` | Python answers; native runs the same call; any difference (`differences`) is logged and the call returns **red** (the motion is refused) | Python answers; a different native path is logged and the leg is refused | proving the native checker on real runs |
| `native` | native | native | only after its own owner review; not used by default anywhere |

A twin that is not `python` builds the native checker at start-up (a missing module fails the start, not the first
motion). The simulation-only exclusions and the strict real-cell refusals go through the same rule table in both
checkers; `tests/test_shadow.py` checks the CTS riser hand-off (refused strict, allowed in simulation) and park
departure the same way in shadow and native mode. `check_pose` and `pose_ok` stay Python in every mode.

**Shadow results over whole simulated runs** (`bench/shadow_runs.py`, every dry-run and run check):

| Run | Steps | check_path calls compared | Disagreements | Result |
|---|---|---|---|---|
| e2e-smoke | 15 / 15 | 136 | **0** | Complete, dry run ok |
| TV-1 (slot 1) | 39 / 39 | 531 | **0** | Complete, dry run ok |

No transit needed RRT in either run (all legs came from the stored transits), so `rrt_connect` was compared only in
the tests (`test_shadow_planner`, `test_planner_returns_the_same_path`).

## 5. MCORE-248: the dry run never delays the control loop

Before: `POST /plan` ran the dry run in a worker thread of the API process. Python threads share the GIL, handed over
in 5 ms slices, so the station poll (eight IOB requests every 0.2 s) waited behind it; on a loaded machine it raised
`ORC_READBACK … ORC_TIMEOUT` ([system requirements 2.1](../../../../../docs/software/system-requirements.md)).

After (`02-design/orc/mcore_orc/planproc.py`):
* The dry run, `/plan` and the planning of each run step run in **a separate process** with its own twin (same
  exclusions, same checker flag), at nice +5. Each job carries a snapshot of what planning reads (model, mode, arm
  pose, last station, run flags, stored transits) and returns its result plus the twin checks it computed; the API
  merges those into the live cell's cache, as an in-process dry run did. `tests/test_planproc.py`: the e2e-smoke dry
  run in the child equals the in-process one, every cached check is identical, and the run that follows completes
  with every step prefetched in the child (so a run never plans RRT transits on the loop either).
* A dedicated **FW-IO heartbeat** pings the IOB every 0.5 s, independent of the poll (ICD-06 6.3: a request at least
  every 1.0 s). `/status` reports the gaps (`loop`: p50, p99, max for the poll and the ping), the planner
  (`process` / `thread`) and the twin checker.
* `MCORE_ORC_PLAN_PROCESS=0` keeps the old thread (for measurement only).
* The native calls release the GIL as well.

**Load test** (`02-design/orc/tests/test_loop_load.py`, `MCORE_LOAD_TEST=1`): a TV-1 dry run through the API while
the poll and the ping run, gaps logged and asserted (poll p99 < 0.40 s, poll max < 1.0 s, ping max < 1.0 s, no
`ORC_READBACK` or `ORC_TIMEOUT`, dry run ok). On this Mac (all 10 cores; macOS has no CPU affinity, load 4 to 6 from
other jobs):

| Dry run in | Dry run | Poll gap p50 / p99 / max | Ping gap p50 / p99 / max | ORC_READBACK / ORC_TIMEOUT |
|---|---|---|---|---|
| a thread (before) | 182.6 s | 0.252 / 0.552 / 0.760 s | 0.512 / 0.828 / **1.041 s** (over the 1.0 s watchdog limit) | none in this run |
| the planning process (after) | 184.0 s | 0.203 / 0.203 / 0.207 s | 0.502 / 0.502 / 0.502 s | none |

![control loop during a TV-1 dry run](img/loop_during_dry_run.png)

CI runs the same test on Linux restricted to 4 cores (`taskset -c 0-3`, the N100 class) on every PR; the numbers are
in the job summary of `code-units / twin-native (ubuntu-latest)`. First run (GitHub `ubuntu-latest`, 4 cores, planning
process): dry run 233.5 s, poll gap p50 / p99 / max 0.201 / 0.202 / 0.208 s, ping gap p99 / max 0.502 / 0.513 s, no
`ORC_READBACK` or `ORC_TIMEOUT`, dry run ok.

## 5b. MCORE-271: the link check model (vendor mesh on every link pair)

The twin's link check changed in both checkers ([MCORE-271](https://plane.raybello.com/voltpak/browse/MCORE-271/),
design §8.3): an enclosing check hull (point-model icospheres + vendor vertices), then the point model and the vendor
mesh where that hull is under the rule. Same 617-call TV-1 corpus and the same 12 stored legs, before and after
(`bench/results_mcore271.json`, RBPC WSL2, one thread):

| | before | after |
|---|---:|---:|
| corpus check_path, Python | 188.18 s | 184.07 s |
| corpus check_path, native | 41.37 s | 40.32 s |
| corpus Python / native mismatches | 0 | 0 |
| RRT-Connect, 12 legs, native | 48.95 s | 53.0 s |
| RRT-Connect, 12 legs, Python | 310.38 s | 319.34 s |
| legs solved (native = Python path) | 9 / 12 | 9 / 12 |

check_path is no slower: the enclosing hull prunes at least as well as the old radially grown hull, and the vendor
mesh is measured only where the hull is under the rule. The planner pays about 8 % (native) for the extra vendor query
near obstacles.

## 6. CI

Job `code-units / twin-native` on `ubuntu-latest` and `macos-latest`: build the module, ruff, the parity / safety / shadow
tests with coverage (≥ 80 %), a shadow-mode e2e-smoke run (exits non-zero on any disagreement), and on Linux the load
test on 4 cores.

## 7. Limits

* Parity is shown on the corpus, the near-contact set and the tests, not proven for every pose. Shadow mode is the
  way to gather more evidence before any switch.
* Not measured on the N100 (section 1 projection).
* The memo holds up to 3 M query answers (about 200 MB at the cap) per twin; it starts again empty when full.
* The macOS load test cannot pin cores; the 4-core condition is the Linux CI run.

## 8. First measurement (PR #82 as opened, 2-core x86-64 Linux, Python 3.12.3)

| Checker | Total | Speed-up |
|---|---|---|
| Python + FCL | 248 s | 1x |
| C++ + Coal, straight port | 191 s | 1.3x |
| C++ + Coal, early exit | 66 s | 3.8x |
| C++ + Coal, early exit, 2 threads | 44 s | 5.6x |

On 63,325 distance queries with no early exit, python-fcl took 17.6 s and Coal 18.5 s: Coal is not the faster engine;
the gain comes from asking less of each query. `rrt_connect`: identical paths on 8 of 8 queries, 40.4 s to 8.3 s.

![check_path totals (Linux)](img/twin_native_check_path.png)
![time per call (Linux)](img/twin_native_per_call.png)
![engine only (Linux)](img/twin_native_engine.png)
![planner (Linux)](img/twin_native_planner.png)
