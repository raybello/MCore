# SW-UI · Design review

| Field | Value |
|---|---|
| Plane | [MCORE-57](https://plane.raybello.com/voltpak/browse/MCORE-57/) (SW-UI) |
| Design commit | the head of branch `MCORE-57-sw-ui-operator-app` (see the PR) |
| Reviewer | Project Manager under owner delegation (open) |
| Date | |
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
| A10 | (owner review 2026-12-15) No badges or pill elements; touch targets; collapsible side panels; centred icon + text; current CAD with materials; every tool modelled; high-fidelity arm | M | done: design §3, §4, §7 | |

Agent pre-review by agent:claude-sw-ui on 2026-12-15.
