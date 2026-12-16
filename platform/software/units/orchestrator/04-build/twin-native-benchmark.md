# SW-ORC native twin checker: benchmark and verification (MCORE-54)

Code: `src/twin-native/` (C++17, Coal 3.0.3). Raw numbers: `src/twin-native/bench/results.json`.
Reproduce: `python bench/run_bench.py && python bench/plot.py`.

**Machine:** cloud Linux x86_64, Intel Xeon, 2 cores, Python 3.12.3. **Not measured on the owner's M1 MacBook Pro**,
and not built on macOS. One run per figure.

**Workload:** all 531 `check_path` calls (56,232 samples) of one simulated wafer run (`tv1`, slot 1), replayed with
the lid and tool state each call saw.

## check_path

| Checker | Total | Speed-up | Calls that differ from Python |
|---|---|---|---|
| Python + FCL (engine today) | 248 s | 1x | reference |
| C++ + Coal, straight port | 191 s | 1.3x | 0 of 531 |
| C++ + Coal, early exit | 66 s | 3.8x | 0 of 531 |
| C++ + Coal, early exit, 2 threads | 44 s | 5.6x | 0 of 531 |

"Differ" compares verdict, messages, violations, and per pair the status, rule and any positive distance (0.02 mm).
Penetration depth and the triangle named in a penetration are not compared: neither engine defines them.

![check_path totals](img/twin_native_check_path.png)

## Why the straight port gains little

On the same 63,325 distance queries, with no early exit, python-fcl took 17.6 s and Coal 18.5 s. Coal is not the
faster engine here, and distance queries dominate the run, so removing Python alone gives 1.3x. (The queries are
those of the first 60 calls against arm, tool and station meshes; self-collision queries are not in this set.)

![engine only](img/twin_native_engine.png)

The gain comes from asking less of each query. A path reports only the smallest value per pair, so a query stops once
it cannot go below that value; a planner pose only needs "closer than the rule or not". Coal does this when the
result starts at that bound. Results are unchanged.

## Per call

The longest call went from 7.1 s to 1.0 s. 283 calls got faster (195 s saved) and **248 got slower** (12 s lost),
mostly short ones: the Python checker memoises repeated poses and the native one does not. The median call went from
38 ms to 51 ms. A native pose cache is the obvious next step; it is not built or measured.

![per call](img/twin_native_per_call.png)

## Planner (pose_ok, edge check, rrt_connect)

Eight seeded queries, 300 iterations at most, step 10 deg, Python caches cleared before each.

| Checker | Total | Speed-up | Returned path identical to Python |
|---|---|---|---|
| Python + FCL | 40.4 s | 1x | reference |
| C++ + Coal, straight port | 16.6 s | 2.4x | 8 of 8 |
| C++ + Coal, early exit | 8.3 s | 4.9x | 8 of 8 |

![planner](img/twin_native_planner.png)

## What the tests cover (`src/twin-native/tests/`)

* Parity with the Python checker, strict and with the simulation allowances: sampling, single poses (all three
  verdicts), multi-waypoint paths, moved lids and parked tools, `pose_ok`, edges, planner paths.
* Safety: a known colliding path is never `ok`, joint-limit margin, known-distance cubes, bad mesh and empty path
  rejected, early exit on and off give the same results.

## Limits and differences

* **Not wired into the engine.** The Python checker remains the safety gate. No requirement or rule is changed.
* One deliberate difference, stricter: in contact with a seated station, the native checker excuses it only if
  every contacting triangle is a seat face (Python looks at one).
* Carried over unchanged: with a small positive gap, the seat excuse depends on the nearest triangle only.
* Parity is shown on the cases above, not proven for every pose.
* The 10x goal is not met: 3.8x on one core, 5.6x on two.
