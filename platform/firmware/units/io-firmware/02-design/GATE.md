---
gate: 02-design
status: passed        # open | passed
approved_by: agent:claude-fw-io   # agent:<name> for agent gates; a human id from 00-program/people.yaml for review/release
date: 2026-12-15       # YYYY-MM-DD
evidence:              # repo paths or URLs proving each exit criterion
  - platform/firmware/units/io-firmware/02-design/design.md            # traces R01-R22; architecture, protocol table, HB/SF map, state machines, test strategy, Q1-Q9
  - platform/firmware/units/io-firmware/02-design/channels.md          # channel table generated from the ELC-IOB census (146 signals)
  - platform/firmware/units/io-firmware/02-design/fw/                  # code skeleton: portable core, RP2350B target, host simulator, C++ tests
  - platform/firmware/units/io-firmware/02-design/sim/                 # generator, simulator client, pytest suite (CI: code-units)
  - platform/firmware/units/io-firmware/02-design/calcs/fw_io_calcs.py
  - platform/firmware/units/io-firmware/02-design/calcs/fw_io_calcs.out.md   # calcs A-K, 0 failed checks
  - platform/firmware/units/io-firmware/02-design/calcs/target_build_check.md  # pio run -e iob SUCCESS
  - platform/firmware/units/io-firmware/02-design/ci/fw-io-ci.yml       # target-build CI draft (build stage, Q6)
---
# Gate 02-design · FW-IO

Exit criteria: see plan.md section 12.2 and this folder's README.md.
Passing this gate: fill the front matter, open a PR titled `[MCORE-53] FW-IO · design: gate`, then run
`python3 tools/unit.py advance FW-IO` in the same PR so `unit.yaml` moves to the next stage.

Scope note (agent): no bom.csv — a code unit makes and buys no parts (gate_check requires it only for hardware and
electronics units; allocation $0). The skeleton lives in 02-design as FW-MOT's did; it moves to 04-build/src after
the owner passes 03-review (design.md §9).
