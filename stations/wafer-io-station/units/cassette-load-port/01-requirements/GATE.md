---
gate: 01-requirements
status: passed        # open | passed
approved_by: agent:claude-wio  # agent:<name> for agent gates; a human id from 00-program/people.yaml for review/release
date: 2026-12-14      # YYYY-MM-DD
evidence: [stations/wafer-io-station/units/cassette-load-port/01-requirements/requirements.md, https://plane.raybello.com/voltpak/browse/MCORE-188/, https://plane.raybello.com/voltpak/browse/MCORE-36/]  # repo paths or URLs proving each exit criterion
---
# Gate 01-requirements · WIO-CAS

Exit criteria: see plan.md section 12.2 and this folder's README.md.
Passing this gate: fill the front matter, open a PR titled `[MCORE-36] WIO-CAS · requirements: gate`, then run
`python3 tools/unit.py advance WIO-CAS` in the same PR so `unit.yaml` moves to the next stage.

Every row has an ID, a target and a method; each interface references its ICD; the open questions are raised in the
design (§12) with recommendations, and the WIO intakes [MCORE-188](https://plane.raybello.com/voltpak/browse/MCORE-188/) and
[MCORE-160](https://plane.raybello.com/voltpak/browse/MCORE-160/) are taken in (R06/R07, R05).
