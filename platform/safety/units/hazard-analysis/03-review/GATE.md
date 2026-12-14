---
gate: 03-review
status: passed        # open | passed
approved_by: raybello
date: 2026-12-14
evidence:
  - https://github.com/raybello/MCore/pull/37
  - platform/safety/units/hazard-analysis/03-review/review.md
---
# Gate 03-review · SAF-HAZ

Exit criteria: see plan.md section 12.2 and this folder's README.md.
Passing this gate: fill the front matter, open a PR titled `[MCORE-60] SAF-HAZ · review: gate`, then run
`python3 tools/unit.py advance SAF-HAZ` in the same PR so `unit.yaml` moves to the next stage.

Approved on 2026-12-14 by the Project Manager under owner delegation ([MCORE-60](https://plane.raybello.com/voltpak/browse/MCORE-60/),
owner review item [MCORE-91](https://plane.raybello.com/voltpak/browse/MCORE-91/), PR #37), with two **owner decisions**:
**36** (arm Cat 1 stop, front doors locked until the arm is parked, key-switched development mode ≤ 250 mm/s with
hold-to-run, logged, no wet/chemistry permit; ADR-0019, SYS-016) and **37** (M4 "TV-1 built unattended" = zero touches
with an operator present; no unattended chemistry before the M5 safety sign-off). Residual risks accepted; ADR-0020
(compliance path) filed as proposed for the owner to accept (MCORE-133). Details in `review.md`.
