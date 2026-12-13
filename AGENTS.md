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

## 5. When blocked
Set the Plane item to **Blocked**, add `agent:needs-human`, and comment one precise question with the options and your recommendation. Physical work (printing, milling, assembly, measurement) is always `agent:needs-human`: prepare the files, the build plan and the exact procedure so the human can execute in one pass.

## 6. Report
Comment on the Plane item at least once per working session: what changed (with commit/PR links), what is next, blockers. At sprint end, unfinished items move to the next cycle.

## 7. Tooling
* Python 3.12+, `pip install -r tools/requirements.txt`.
* Enable hooks once per clone: `git config core.hooksPath .githooks`.
* `python3 tools/scaffold.py` after adding a unit to `00-program/units.yaml` (and its block to plan.md).
* Never add AI attribution lines to commits or PR descriptions.
