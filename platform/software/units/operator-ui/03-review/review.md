# SW-UI · Design review

| Field | Value |
|---|---|
| Plane | [MCORE-57](https://plane.raybello.com/voltpak/browse/MCORE-57/) (SW-UI) |
| Design commit | the head of branch `MCORE-57-sw-ui-operator-app` (see the PR) |
| Reviewer | Project Manager under owner delegation (review round 1 on PR #77, 2026-12-15) |
| Date | 2026-12-15 (round 1) |
| Agent pre-review | agent:claude-sw-ui, 2026-12-15 (A1–A8 below); not an approval |

What to review: `02-design/design.md` (§2 industry design language, §3 layout, §4 tokens, §8 security, §9 interface
and the additive SW-ORC endpoints, §14 questions Q1–Q7), `01-requirements/requirements.md` (R16–R33, conflicts
C1–C9), the app in `02-design/app/` and the screenshots in `02-design/img/`.

How to check it yourself (no hardware): in `orchestrator/02-design/orc`: `pip install -e .` and
`mcore-orc add-user op operator`; in `operator-ui/02-design/app`: `pnpm install && pnpm build`; then
`mcore-orc serve --sim --ui-dir ../../../operator-ui/02-design/app/out` and open http://localhost:8000 (web) or
`MCORE_CELL_URL=http://localhost:8000 pnpm electron` (desktop). `pnpm test:coverage` and `pnpm e2e` run the tests.

| # | Finding | Severity (H/M/L) | Resolution | Commit |
|---|---|---|---|---|
| A1 | (agent pre-review) A client Hold that races a step refusal kills the SW-ORC run task (unit stuck in Holding); a completed e2e-smoke leaves the WET lid open | H | SW-ORC fix, intake [MCORE-235](https://plane.raybello.com/voltpak/browse/MCORE-235/); the app sends Hold only on its own run's step events; e2e runs one recipe per cell | |
| A2 | (agent pre-review) Breakpoints are client-side: at simulation speed > 1 a short step can pass before Hold lands | M | server-side breakpoints, intake [MCORE-233](https://plane.raybello.com/voltpak/browse/MCORE-233/) | |
| A3 | (agent pre-review) The desktop CSP allows `'unsafe-eval'` for ajv | M | Q3: precompiled validators in 04-build | |
| A4 | (agent pre-review) Valves and vacuum are not in the state stream (R05 "valves") | M | intake [MCORE-232](https://plane.raybello.com/voltpak/browse/MCORE-232/) | |
| A5 | (agent pre-review) The camera inset polls a PNG at 2 Hz; no tool paths (SW-CAM jobs) through the API yet | L | intake [MCORE-234](https://plane.raybello.com/voltpak/browse/MCORE-234/) | |
| A6 | (agent pre-review) R26 frame rate is measured on the development Mac, not on the N100 cell PC | M | 04-build measurement on the cell PC (design §15) | |
| A7 | (agent pre-review) The app adds endpoints to SW-ORC (`/twin/arm`, `/twin/mesh`, `arm.bodies`, `seats`, `articulations_resolved`, `--ui-dir`) | M | Q2: SW-ORC owner review; additive, SW-ORC tests green | |
| A8 | (agent pre-review) Recipes have no explicit operator-confirmation step; guided mode offers step-through instead | L | Q4: a `confirm` action in SW-ORC / PRC-RCP | |
| A9 | (owner report 2026-12-15) The arm at rest collided with itself in the 3D view: the ARM-INT park self-collides on the vendor meshes; the twin had no self-collision check | H | SW-ORC-R37 self-collision in the twin (PM decided the rule, TaughtPoseError, and two simulation-only exclusions); proposed park and CTS hand-off re-teach routed to ARM-INT; SW-UI draws the vendor arm on SW-ORC kinematics (0.1 mm test), idle cell clean (e2e) | |
| A10 | (owner report 2026-12-15) A held wafer / fork / tool passed through the arm riser in the 3D view: `twin.yaml` ignored ARM-INT, FRM-BAS, FRM-ENC and ELC; walls and deck were planes only | H | SW-ORC-R38: every ARM-INT / FRM-BAS / FRM-ENC / ELC part in reach is a hard body by part name (ARM 10, ENC 30, DECK 10, ELC 20 mm; only the link1 mount contact excluded; reach test r 902 mm, z -21 to 1 366 mm); planted riser arc refused with the pair named (SW-ORC `test_structure.py`); the UI animates the validated stream; e2e: dry run with a held wafer shows no structure highlight, planted riser jog is red on the riser and the fork; transits re-planned; exclusions F10 / F11 below | |
| A10 | (owner review 2026-12-15) No badges or pill elements; touch targets; collapsible side panels; centred icon + text; current CAD with materials; every tool modelled; high-fidelity arm | M | done: design §3, §4, §7 | |

Agent pre-review by agent:claude-sw-ui on 2026-12-15.

## PM decisions, review round 1 (2026-12-15)

**UI/UX standard (PM verdict, recorded on the owner's behalf):** compared with the owner's reference layouts
(screenshots `ui_main_light.png`, `ui_advanced_collision.png`, `ui_node_editor.png`), the app **meets the industry
standard the owner set**: activities process tree with Process / Product / Resource tabs; central 3D twin with view
presets; player and timeline bar; joint and TCP, signals monitoring with watch lists, breakpoints and alarms; camera
inset; PackML state and mode always visible and the control lock shown; Lucide icons, no emoji, no gradients;
collision highlighting by part and by step. The local reference screenshots (`.ui-refs/`) are deleted in the final
commit of this PR; none was ever tracked (`git log --all -- .ui-refs` is empty).

| # | Question | Decision | Applied in |
|---|---|---|---|
| Q1 | Code signing for desktop installers | Accepted as recommended: unsigned internal builds and the web build in rev 1 | design §14 |
| Q2 | Additive SW-ORC display endpoints | Accepted | design §9 |
| Q3 | `'unsafe-eval'` for ajv in the desktop CSP | **Not accepted.** Validators precompiled now with ajv standalone code at build time from the SW-ORC schemas and action catalogue (`scripts/gen-validators.ts`, `pnpm gen:validators`); `'unsafe-eval'` removed; a schema SW-ORC publishes that differs from the compiled one is reported as drift and left to SW-ORC | `src/lib/validate.ts`, `electron/protocol.ts`, `tests/unit/validate.test.ts`, `math-protocol.test.ts` |
| Q4 | Explicit operator-confirmation steps in recipes | Accepted: a `confirm` action in SW-ORC / PRC-RCP; step-through until then | design §6 |
| Q5 | USB-C link discovery addresses | Accepted: SW-ORC 04-build fixes the address | design §14 |
| Q6 | Web build from another host | Accepted: served from the cell, no CORS | design §14 |
| Q7 | One recipe per simulated cell until MCORE-235 | Accepted | e2e |

| # | Fix asked (round 1) | Resolution |
|---|---|---|
| R1-1 | Timeline mixed the cell clock (00:18:24.4) with the dry-run total (00:00:05.0) | One pair on the cell clock: run elapsed since its first step event (stops at Complete / Stopped / Aborted) against the same program's dry-run estimate; blank elapsed without a run (`src/lib/timeline.ts`, `tests/unit/timeline.test.ts`) |
| R1-2 | "Twin: 4 named simulation exclusions" not explained | The count was taken before the rebase on ARM-RCK #78 (F1 `rck-slot5-fork-cradle` removed). The status bar button now opens a list of each exclusion as SW-ORC reports it (`/status twin_exclusions`: name, finding, reason, what removes it, simulation-only, real cell refuses); e2e checks all seven. Each is applied only by the simulated cell (`cli.SIM_EXCLUSIONS`), logged on every run; the default twin applies none and the real cell refuses (SW-ORC `test_api_ui.py`, `test_structure.py`). Table below |
| R1-3 | Maintenance mode is hardware-keyed | The button only sends `POST /mode`; it is disabled with the reason as a tooltip unless SW-ORC reports the key switch in MAINT; the mode shown is always the one SW-ORC reports. e2e: the button is disabled, and a direct request is refused by SW-ORC (409 "key switch") while the app keeps showing Manual |
| R1-4 | PM decisions in review.md | this section |

**Named simulation-only exclusions in force (7), with scope:**

| Exclusion | Finding | Scope | Removed by |
|---|---|---|---|
| `cts-lid-arm-int-neck` | F3 | the ARM-INT fork-neck allocation under the raised CTS lid only, down to 7.0 mm (rule 10) | the twin carrying the ARM-WEE fork geometry (SW-ORC Q5) |
| `arm-self-fold-arm-int-r06` | F9 | self-collision of base_link / link1 / link2 against link5, link6 and the tool bodies (the park fold family) | the ARM-INT park re-teach, then the transit re-plan |
| `cts-handoff-link4-base` | F9 | self pair base_link-link4 down to 0.5 mm, on the CTS hand-off | the ARM-INT / CTS-SPN re-teach routed with the park change |
| `park-rest-p04-arm-int-r06` | F10 | link4 against ARM-INT-P04 only, within 3 deg of park (designed rest) | park cradle PR (new PARK_DEG clear of the riser) |
| `cts-handoff-riser-arm-int` | F11 | link6, tool-fork, fork-neck, link3, link4 against ARM-INT C01 / P01 / P04 only: on the CTS-SPN hand-off segments, within 3 deg of their end poses, and on the **fixed straight CTS staging leg** CTS_STAGE <-> CTS approach (CTS_STAGE = approach + [-6.1, 8.0, -5.6, 1.1, 7.5, 0.6] deg; transits plan to / from CTS_STAGE); worst on the leg -0.70 mm (link6 vs C01), bounded at 1.0 mm, checked at start-up and logged; the wafer keeps the full rule (102.4 mm from C01 on the leg, place and pick) | CTS-SPN layout change (PGM-REQ, after F9 study [MCORE-240](https://plane.raybello.com/voltpak/browse/MCORE-240/)) |
| `wet-handoff-link3-p04` | F10 | link3 against ARM-INT-P04 only, on the WET-BNC hand-off segments | park cradle PR (P04 removed) |
| `park-departure-arm-int` | F10: at park the changer, fork neck and tines hang 1-9 mm beside C01 / P01 and link4 rests on P04; every way off park enters them until ~20-25 deg away | link4, link5, link6, tool-none / fork / docking, fork-neck, fork-tines vs C01 / P01 / P04 only, **only on the fixed straight joint leg park <-> PARK_EXIT** (park + [0, 5, -25, -10, 0, 0] deg); worst penetration bounded at 1.0 mm, measured at start-up and logged (-0.70 mm, fork tines vs C01; the PM's [0, 0, -20, -20] leg passed 14.7 mm from PRS, rule 20); the wafer is never excused; every transit is planned from PARK_EXIT | park cradle PR (new PARK_DEG clear of the riser) |

**Known limits (PM decision 2026-12-15):** on the real cell parking is unusable until the park cradle PR lands (the
default twin refuses the park exit / entry leg and the park rest contact). The docking tool is amber at park, 8.94 mm
from the riser top plate P01 (rule 10). On the real cell CTS-SPN hand-offs are refused until the CTS-SPN layout change
(PGM-REQ, after the F9 study [MCORE-240](https://plane.raybello.com/voltpak/browse/MCORE-240/)).

**Stored paths:** all 63 stored transit legs changed (each went through park); 57 re-planned legs go through PARK_EXIT
and CTS_STAGE; e2e-smoke and TV-1 (slots 1,2 and 1) run to Complete on the simulated cell (SW-ORC design 8.8).

**PARK_EXIT (PM decision 2026-12-15):** the PM-proposed leg to park + [0, 0, -20, -20, 0, 0] took the fork tines 14.7 mm
from the PRS-T4N envelope (other-station rule 20 mm); the leg used is park + [0, 5, -25, -10, 0, 0] (nearest leg with no
violation outside the excused pairs for the fork, docking tool and bare changer; J2-J4 grid search), worst -0.70 mm
(fork tines vs C01), bounded at 1.0 mm, checked at start-up and logged. Accepted by the PM: it keeps the 20 mm rule
against the other stations.

## PM sign-off (2026-12-16)

Signed by the Project Manager under the owner's delegation (approved_by raybello). Head checked: 3eb459e, all CI green.

What I checked:
- PM round 1: there is no `'unsafe-eval'` anywhere. The ajv validators are precompiled, and a unit test asserts the CSP. Fixes 1-4 are in. The UI/UX meets the industry reference standard (recorded in round 1), and the reference screenshots are deleted and were never tracked.
- Riser fix (SW-ORC-R38): twin.yaml ignores only ARM-ATC, the moving changer. ARM-INT (riser, plates, park rest), FRM-BAS, FRM-ENC and ELC-* are hard bodies. The tests show that the strict twin (the real cell) refuses the park-exit and CTS legs.
- 7 named simulation-only exclusions, each logged, scoped and shown in the UI, and the real cell refuses all of them. Removal conditions: the park cradle PR (MCORE-240) removes the 3 park/P04 exclusions, and the CTS-SPN layout change removes the CTS ones.
- The wafer is never excused. Its minimum clearance to the riser on the CTS staging leg is 102.44 mm.
- Known limits, accepted for rev 1 design: on the real cell, parking and CTS-SPN hand-offs are refused until those two changes land. The docking tool is amber at park (8.94 mm from P01).
