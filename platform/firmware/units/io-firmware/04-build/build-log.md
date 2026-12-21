# FW-IO · Build log

| Date | Who | What | Deviation from design | Evidence |
|---|---|---|---|---|
| 2026-12-21 | agent:claude-pgm-req (PGM-REQ [MCORE-61](https://plane.raybello.com/voltpak/browse/MCORE-61/)) | Channel tables regenerated (`python3 -m mcore_iob_sim.gen_channels`) after ELC-IOB census #147 `arm_park_seated` ([MCORE-245](https://plane.raybello.com/voltpak/browse/MCORE-245/)): `channels_gen.h`, `channels.json`, `channels.md`; `test_channels.py` count 146 → 147 | yes: generated `02-design` files refreshed after the gate; no hand-written code changed | `02-design/sim/mcore_iob_sim/channels.json`, `02-design/fw/lib/iobcore/channels_gen.h` |
