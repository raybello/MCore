# SW-ORC · Build plan

| Step | Route / tool | Who (agent/human) | Est. hours | Depends on |
|---|---|---|---|---|
| Native (C++ / Coal) twin checker and planner, opt-in, with parity tests and benchmark | `src/twin-native/` | agent | not recorded | Python twin (SW-ORC-R37, R38) |
| Dry run and step planning in a separate process; control-loop load test (MCORE-248) | `02-design/orc/mcore_orc/planproc.py` | agent | not recorded | SW-ORC API, FW-IO watchdog (ICD-06 6.3) |
