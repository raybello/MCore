---
gate: 02-design
status: passed        # open | passed
approved_by: agent:claude-fw-mot   # agent:<name> for agent gates; a human id from 00-program/people.yaml for review/release
date: 2026-12-13       # YYYY-MM-DD
evidence:              # repo paths or URLs proving each exit criterion
  - platform/firmware/units/motion-firmware/02-design/design.md          # traces R01-R19; architecture, modules, ICD-06 table, test strategy
  - platform/firmware/units/motion-firmware/02-design/fork-plan.md       # vendored-copy fork, upstream edit list, re-sync, task breakdown
  - platform/firmware/units/motion-firmware/02-design/calcs/fw_mot_calcs.py
  - platform/firmware/units/motion-firmware/02-design/calcs/fw_mot_calcs.out.md
  - platform/firmware/units/motion-firmware/02-design/calcs/upstream_build_check.md
  - platform/firmware/units/motion-firmware/02-design/skeleton/mcore/    # interface headers (code skeleton)
  - platform/firmware/units/motion-firmware/02-design/ci/platformio.ini
  - platform/firmware/units/motion-firmware/02-design/ci/firmware-ci.yml
---
# Gate 02-design · FW-MOT

Exit criteria: see plan.md section 12.2 and this folder's README.md.
Passing this gate: fill the front matter, open a PR titled `[MCORE-52] FW-MOT · design: gate`, then run
`python3 tools/unit.py advance FW-MOT` in the same PR so `unit.yaml` moves to the next stage.

Scope note (agent): no bom.csv — a code unit makes and buys no parts (gate_check requires it only for hardware and
electronics units). Implementation goes to 04-build/src after the owner passes 03-review.
