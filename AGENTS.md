# MCore — rules for every agent

Read `plan.md` (at least sections 1, 4, 5, 12 and your unit's section) before doing anything.
The repository structure **is** the workflow; `tools/gate_check.py` enforces it in pre-commit and CI.

## 1. Find work
* Plane project **MCORE**: https://plane.raybello.com/voltpak/projects/0d9b3b81-2fe0-437f-85ee-b8d6bede4d3c/issues/
* Claim only items labelled `agent:ready` with no assignee, in the active cycle, preferring `critical-path`.
* Each `type:unit` item maps to exactly one folder (`00-program/units.yaml`). Its Plane **state = the unit's stage**.

## 2. Claim it
1. Assign yourself; move the item to the state matching `unit.yaml` `stage`; comment: `Claimed by <agent>. Branch MCORE-<n>-<slug>.`
2. Branch `MCORE-<n>-<slug>`; every commit subject starts with `[MCORE-<n>]`; PR title `[MCORE-<n>] <UNIT> · <stage>: <summary>` and the PR body links the Plane item. This is how Plane's GitHub integration links your work.
   **Plane links always go to the work item itself, never to the project's issue list:** write
   `Plane: [MCORE-<n>](https://plane.raybello.com/voltpak/browse/MCORE-<n>/) (<UNIT>)`, e.g.
   `Plane: [MCORE-55](https://plane.raybello.com/voltpak/browse/MCORE-55/) (SW-VIS)`. Same rule in commits,
   GATE.md evidence, docs and Plane comments: every MCORE id you cite gets its own browse URL.
3. Large stage work → create child items under the unit (label `type:task`, same cycle), each ≤ 1 day.

## 3. Do the work — only in the current stage folder
* `python3 tools/unit.py show <UNIT>` tells you the stage. Write only in that stage's folder (and `unit.yaml`).
* Later stage folders must stay empty; gate_check fails the commit otherwise.
* Every number needs a source (datasheet link, measurement, or a calc in `02-design/calcs/`). No unsupported claims.
* Respect section 5 of plan.md: legal fab routes and envelopes (`00-program/fab-routes.yaml`), design rules DR-01…DR-12.
* Cross-unit changes (ICDs in `00-program/interfaces/`, requirements of another unit) go in a separate PR against `PGM-REQ` (MCORE-61) and need the owner's review.
* Anything you notice outside your task → a Plane **Intake** item, not a drive-by change.

## 4. Pass a gate
1. Meet the stage's exit criteria (stage `README.md`, plan.md 12.2).
2. Fill `GATE.md` front matter: `status: passed`, `approved_by: agent:<your-name>`, `date`, `evidence` (paths).
3. Run `python3 tools/gate_check.py <UNIT>` — must print 0 violations.
4. Run `python3 tools/unit.py advance <UNIT>` in the same PR; move the Plane item to the new state; comment with the PR link.

**You may never:** pass `03-review` or `06-release` gates, sign `00-program/gates/Mx.md`, place or approve an order (`orders/*.md` status stays `draft`), spend money, merge to `main` without the owner's approval, weaken a requirement without an ADR, or delete another unit's work.

## 5. When blocked on the owner — use the owner action track
Anything only the owner can do (order, spend money, send a quote request, call a supplier, print/mill/assemble/measure, sign a review or gate, accept an ADR, approve a go-ahead) goes on the **owner action track**, never only in a comment. Full rules: plan.md section 12.3a. In short:
1. List the Plane module `★ OWNER · My next actions` (id `f183fed4-1898-46c0-842a-a6ec2556a4f6`); if an open item already covers the action, comment on it instead of creating another.
2. Otherwise create a work item titled `[YOU] <verb> <object>`, label `owner-action` (id `953cae9b-f19c-4668-a871-6a643edef8be`), assignee Ray (`2941e479-6ca5-4e7c-8f11-8a6af8c2d34a`), state Ready, a due date, no parent, added to that module. Description: what to do, exact repo paths or links, the choice to make with your recommendation, and "Done when: …".
3. Set your own unit item to **Blocked**, add `agent:needs-human`, and comment `Waiting on owner: MCORE-<n>`.

Prepare everything so the owner can act in one pass: for physical work, the files, build plan and exact procedure; for orders, a complete draft in `04-build/orders/` or `00-program/bom/orders/` with status `draft`.

## 6. Report
Comment on the Plane item at least once per working session: what changed (with commit/PR links), what is next, blockers. At sprint end, unfinished items move to the next cycle.

### 6a. Visuals are mandatory for anything physical (owner standard, 2026-12-14)
Every PR and every Plane item update about a physical thing (part, assembly, mechanism, PCB, fixture, layout, enclosure)
shows it, so the owner sees what is going on without opening CAD:
* **Renders** of each new or changed part and its assembly in context: at least one isometric view, plus the views that
  show what changed (before/after side by side when a design changes). PCBs: 3D board render and the layout.
* **Motion** for anything that moves (stages, flexures, arm poses and paths, dock/tool changes, doors, valves): an
  animated GIF or short MP4 of the movement through its range, with clearances or collisions highlighted.
* **Key numbers on the image or in its caption** (dimension, travel, clearance, mass) when they are the point.
* Store images in the unit's current stage folder under `img/` (e.g. `02-design/img/`, `04-build/img/`), commit them,
  and embed them in the PR body with
  `![caption](https://raw.githubusercontent.com/raybello/MCore/<commit-sha>/<path>)`. Attach or embed the same images in
  the Plane item comment.
* Generate them from the CAD (CadQuery/OCP export plus the shared renderer in `tools/` once it exists), never by hand,
  so they stay in sync with the design.
* Work with no physical form (software, firmware, docs, process text, plan edits) needs no visuals; charts stay optional.

## 7. Tooling
* Python 3.12+, `pip install -r tools/requirements.txt`.
* Enable hooks once per clone: `git config core.hooksPath .githooks`.
* `python3 tools/scaffold.py` after adding a unit to `00-program/units.yaml` (and its block to plan.md).
* Never add AI attribution lines to commits or PR descriptions.
