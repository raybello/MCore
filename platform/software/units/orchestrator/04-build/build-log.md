# SW-ORC · Build log

| Date | Who | What | Deviation from design | Evidence |
|---|---|---|---|---|
| 2026-12-16 | agent | Built `src/twin-native/` (C++ / Coal port of the twin checker and planner), opt-in, engine unchanged | Skeleton design keeps the checker in Python; native copy added beside it | `twin-native-benchmark.md`, `src/twin-native/tests/` (30 passed) |
| 2026-12-16 | agent | PR #82 review on macOS (M1 Pro): built, 0 of 531 calls differ, 0 unsafe; native path check rewritten pair by pair with a query memo and threads (10.0x on 1 thread, 20.8x on 3); `MCORE_ORC_TWIN_CHECKER` flag (python default, shadow, native); MCORE-248 dry run and step planning in a separate process, FW-IO heartbeat, load test | Planning moves out of the API process (design §8.8 had a worker thread) | `twin-native-benchmark.md`, `src/twin-native/bench/results_macos.json`, `02-design/orc/tests/test_planproc.py`, `test_loop_load.py` |
| 2026-12-16 | agent | MCORE-249: Python checker excuses seat contact only if every contacting triangle is a seat face (as native); test on the tines-into-J01-spindle path; near-contact study rerun: Python and native agree on all 4,386 paths | None (a checker fix, stricter; no rule value changed) | `twin-native-benchmark.md` §3, `02-design/orc/tests/test_twin.py`, `src/twin-native/bench/results_macos.json` |
