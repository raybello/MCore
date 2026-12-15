# SW-ORC · Design review

| Field | Value |
|---|---|
| Plane | [MCORE-54](https://plane.raybello.com/voltpak/browse/MCORE-54/) (SW-ORC) |
| Design commit | the head of branch `MCORE-54-sw-orc-orchestrator` (see the PR) |
| Reviewer | Project Manager under owner delegation (pending) |
| Date | pending |
| Agent pre-review | agent:claude-sw-orc, 2026-12-15 (A1–A10 below); not an approval |

What to review: `02-design/design.md` (§2 industry design language and PackML mapping, §7 interlocks and read-back,
§8 twin and findings F1–F7, §10 the interface for SW-UI, §16 questions Q1–Q11), `01-requirements/requirements.md`
(R13–R36 with sources, conflicts C1–C11), `02-design/orc/` (package, tests), `02-design/calcs/twin_benchmark.out.md`,
`02-design/img/`.

How to check it yourself (no hardware): `cd 02-design/orc && pip install -e ".[dev]" && pytest` (the FW-IO simulator
is compiled from the firmware sources on first use, C++17); `mcore-orc run --recipe e2e-smoke --slots 1 --gantt
gantt.png` runs one simulated wafer; `mcore-orc serve --sim` starts the API on :8000 (`mcore-orc add-user` first).

| # | Finding | Severity (H/M/L) | Resolution | Commit |
|---|---|---|---|---|
| A1 | (agent pre-review) The ARM-RCK slot-5 fork cradle at (440, 580) lies under the wrist on the CTS and WET hand-off paths (finding F1); the default twin refuses both hand-offs, the simulation runs with a named exclusion | H | ARM-RCK Q2b decides the fork cradle position; intake to ARM-RCK / ARM-INT | |
| A2 | (agent pre-review) WET shutter: FW-IO closes it by itself after 20 s, but the WET-BNC hand-off at the ICD-03 corridor speed takes longer, and at the end of the 143 mm exit the wafer is still in the shutter plane (F5, F7) | H | Q11: 100 mm/s through the opening and park before closing (implemented); WET-EXH/FW-IO confirm the auto-close time; intake | |
| A3 | (agent pre-review) Free transits between stations were never designed by a unit; the twin plans them (RRT through park) and stores them | M | Q1; stored legs are reviewable data, re-checked on load | |
| A4 | (agent pre-review) The twin's fork is the ARM-INT allocation; under the raised CTS lid it is 4.6 mm more pessimistic than the ARM-WEE STEP (F3) | M | Q5: ARM-WEE flange-frame export; simulation allowance until then | |
| A5 | (agent pre-review) The FW-IO simulator does not model the paddle vacuum or tool ID voltages; SW-ORC's plant model supplies them in simulation (C11) | L | accepted; the real driver reads `ain/5/kpa`, `dock/state.id_v`, `atc/state.id_v` | |
| A6 | (agent pre-review) PRS units have no GLB export; a 0.58 MB tessellation cache with a source hash stands in (Q7) | L | PRS units export per ADR-0018 at their next change | |
| A7 | (agent pre-review) `Cell.real()` (serial ports, vendor SDKs) and the SF-11 door-request wiring are not in this skeleton (Q9) | M | 04-build tasks | |
| A8 | (agent pre-review) The S2 "air low" threshold (400 kPa) has no source (Q8) | L | ICD-07 / FRM-BAS to state the switching point | |
| A9 | (agent pre-review) USB-C network link needs a host-to-host path the N100 PC lacks (Q2) | M | USB-C Ethernet adapter on the cell PC (~$20, PGM-BOM) | |
| A10 | (agent pre-review) ICD-06 §6.7 is superseded by design §10; ICD-03/02/01 values differ from the later unit designs (C1–C6, C9) | M | PGM-REQ catch-up PR (intake) | |

Agent pre-review by agent:claude-sw-orc on 2026-12-15.
