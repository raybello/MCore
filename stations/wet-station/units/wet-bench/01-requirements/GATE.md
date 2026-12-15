---
gate: 01-requirements
status: passed        # open | passed
approved_by: agent:claude-wet-bnc  # agent:<name> for agent gates; a human id from 00-program/people.yaml for review/release
date: 2026-12-14      # YYYY-MM-DD
evidence: [stations/wet-station/units/wet-bench/01-requirements/requirements.md, https://plane.raybello.com/voltpak/browse/MCORE-40/]  # repo paths or URLs proving each exit criterion
---
# Gate 01-requirements · WET-BNC

Exit criteria: see plan.md section 12.2 and this folder's README.md.
Passing this gate: fill the front matter, open a PR titled `[MCORE-40] WET-BNC · requirements: gate`, then run
`python3 tools/unit.py advance WET-BNC` in the same PR so `unit.yaml` moves to the next stage.

Evidence: R01–R09 word for word from plan.md v1.2 (row 47), R10–R22 added with target and verification method;
every interface names its ICD (ICD-01, -03, -06, -07, -09) or the WET-EXH allocation; dependencies listed; open
questions are in `02-design/design.md` §12 with recommendations (none needs the owner before the design gate except
the cost question, which AGENTS.md 4a routes to the owner).
