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

## 3a. CAD conventions (ADR-0018; gate MV)
* Millimetres, Z up. Global frame = **bench frame** (plan.md 3.1): origin front-left of the deck datum on the bench top, X right, Y back, Z up (deck top Z = 186.2).
* Every hardware/electronics unit exports its assembly **in its own local frame** to `<unit>/02-design/cad/export/<UNIT>.step` (part instances named, colours optional) and `<UNIT>.glb` (`python3 tools/render.py glb <UNIT>.step --unit <UNIT>`).
* Its position/rotation in the bench frame is one entry in `00-program/layout/placements.yaml` (edit only your own unit's entry; shared frames such as `PRS` change through PGM-REQ). Keep its `envelope:` (true outer size) and `status:` (source of the numbers) current.
* Material, colour and finish per part: `00-program/layout/materials.yaml` (patterns on `<UNIT>/<part name>`).
* CAD made before ADR-0018 stays where it is; `step:` in the placement maps it until the unit writes its export.
* Check your unit in the cell: `python3 tools/assemble_cell.py` → `build/cell_report.md` (warnings for overlaps, out-of-envelope parts, parts without materials), `build/cell.step`, `build/cell.glb`, `docs/img/mcore-cell.png`. CI (`cell-render`) does the same on every PR and refreshes the README image on `main`.

## 3b. Carvera-first for rev 1 (owner goal 2026-12-14, PGM-BOM [MCORE-62](https://plane.raybello.com/voltpak/browse/MCORE-62/))
* **Rev-1 designs prefer Carvera-millable parts where that speeds the build** (route `mill-carvera` in
  `00-program/fab-routes.yaml`: 300 × 200 × 130 mm, 1/8 in shank tools, internal radius ≥ 0.8 mm, ≤ 4 × tool
  diameter per setup, dowel or stock-face re-registration for 2-sided parts). Prefer it over an outside order when the
  outside order is long-lead, quote-blocked or would hold up a control-system test; printing still wins where the
  plan.md 5.1 cost rule allows it (not metrology loop, hot or wetted), and big or bent sheet parts stay on SendCutSend.
* **Carvera materials (owner rule 2026-12-14):** aluminium (6061, 7075, other alloys), brass, copper, HDPE, epoxy
  tooling board / cast epoxy, POM, PEEK, PP, acrylic, polycarbonate, nylon. **No fiberglass** (FR4, G10, GFRP): no
  PCB milling, PCBs stay on `jlcpcb`.
* **Every design states which parts are Carvera-milled:** `design.md` has a "Carvera-milled parts" list (part, stock,
  setups, critical tolerance vs what the Carvera holds, estimated machine time) and says why any part that fits the
  envelope and material list goes elsewhere. Tolerances tighter than the machine holds (±0.005 mm, plan.md 5.1; H7
  bores by helical interpolation, flatness < 0.02 mm over 100 mm, features taller than 130 mm minus the tool) are
  flagged with the fallback (hand reamer, lapping, re-route).
* Machine time and the queue order come from `00-program/bom/calcs/carvera_rev1.py`; add the unit's new Carvera parts
  there (priority = the control-system test the part unblocks) and re-run it with the BOM. Survey and queue:
  `00-program/bom/carvera-rev1.md`.

## 4. Pass a gate
1. Meet the stage's exit criteria (stage `README.md`, plan.md 12.2).
2. Fill `GATE.md` front matter: `status: passed`, `approved_by: agent:<your-name>`, `date`, `evidence` (paths).
3. Run `python3 tools/gate_check.py <UNIT>` — must print 0 violations.
4. Run `python3 tools/unit.py advance <UNIT>` in the same PR; move the Plane item to the new state; comment with the PR link.

**You may never:** pass `03-review` or `06-release` gates, sign `00-program/gates/Mx.md`, place or approve an order (`orders/*.md` status stays `draft`), freeze or sign a recipe (`status: frozen` / `signed_by` are the owner's; gate_check rule 8), spend money, merge to `main` without the owner's approval, weaken a requirement without an ADR, or delete another unit's work.

## 4a. Cost against allocation (owner decision 2026-12-14, SYS-022 $12,000 per cell)
* Every unit has a cost allocation in `00-program/bom/cost-allocations.md` (generated by `00-program/bom/calcs/allocations.py`).
* Every design PR (and the unit's `02-design/design.md`) states the unit's BOM cost from its `02-design/bom.csv`
  **against its allocation**: `BOM $X vs allocation $Y (cost-allocations.md)`, with the price basis of the big lines.
* A cost over the allocation is an **open question for the owner** in the design (Q table) and in the PR body, with
  the lever that would bring it back; it is never accepted silently. Re-run `allocations.py` and update
  `cost-allocations.md` in the same PR when your BOM changes.
* The MV gate carries a cost-down study (`00-program/gates/MV.md`): projected one cell ≤ $12,000 or an owner-approved deviation.

## 5. When blocked on the owner — use the owner action track
Anything only the owner can do (order, spend money, send a quote request, call a supplier, print/mill/assemble/measure, sign a review or gate, accept an ADR, approve a go-ahead) goes on the **owner action track**, never only in a comment. Full rules: plan.md section 12.3a. In short:
1. List the Plane module `★ OWNER · My next actions` (id `f183fed4-1898-46c0-842a-a6ec2556a4f6`); if an open item already covers the action, comment on it instead of creating another.
2. Otherwise create a work item titled `[YOU] <verb> <object>`, label `owner-action` (id `953cae9b-f19c-4668-a871-6a643edef8be`), assignee Ray (`2941e479-6ca5-4e7c-8f11-8a6af8c2d34a`), state Ready, a due date, no parent, added to that module. Description: what to do, exact repo paths or links, the choice to make with your recommendation, and "Done when: …".
3. Set your own unit item to **Blocked**, add `agent:needs-human`, and comment `Waiting on owner: MCORE-<n>`.

Prepare everything so the owner can act in one pass: for physical work, the files, build plan and exact procedure; for orders, a complete draft in `04-build/orders/` or `00-program/bom/orders/` with status `draft`.

## 6. Report
Comment on the Plane item at least once per working session: what changed (with commit/PR links), what is next, blockers. At sprint end, unfinished items move to the next cycle.

### 6b. What Plane can do here (self-hosted plane.raybello.com, plane-voltpak MCP, updated 2026-12-14)
* **Relations work.** Dependencies: `blocking`, `blocked_by`, `start_before/after`, `finish_before/after` (relation_type). Typed links: `relates_to`, `duplicate`, `implemented_by` (definition id + label). Record real dependencies as relations, not only in text: a unit blocked by an owner action, by another unit's output or by a part delivery gets `blocked_by`; an intake that a unit resolves gets `implemented_by`; cross-unit questions get `relates_to`. You cannot create your own relation types.
* **Worklogs work** (create, list, update, project summary, delete): log time spent on an item when it helps the owner see effort.
* **Project pages work** (create, retrieve, update, list, archive, delete). Use them as the MCore wiki: the index page is "MCore wiki" in the MCORE project. **Create pages top-level only, named `MCore · <title>`**: the API accepts parent_id, but this Plane UI does not show nested pages, so they are invisible. Link pages from the index by `https://plane.raybello.com/voltpak/projects/0d9b3b81-2fe0-437f-85ee-b8d6bede4d3c/pages/<page_id>`.
* **Keep the wiki current (owner standard, 2026-12-14).** The index is "MCore wiki · Start here". When your work changes something a page states (a unit's stage, design, key numbers, renders, an ICD, a decision, cost or mass), update that page in the same session, with the new render URLs and the "Source: main @ <sha>, <date>" line. Page edits over the API now apply cleanly, also on pages someone has open; if an edit is rejected, report it instead of creating a duplicate page. Workspace-level pages (wiki) and page collections do **not** exist here, and pages cannot be attached to work items: link the work item URL in the page and the page in the item comment instead.
* **Software guide pages are synced by CI, not by hand.** `docs/software/*.md` (architecture, simulation setup, cell
  PC setup, system requirements) is the source of truth; `tools/plane_docs_sync.py` publishes each file to a
  top-level page "MCore · Software · <title>" and links them in the "Software guides" section of "MCore · Software"
  (page ids in `docs/software/plane-pages.yaml`). The workflow `plane-docs-sync` runs on every push to `main` that
  touches `docs/software/**`, `platform/software/**`, `platform/firmware/**` or the tool (never on pull requests: the
  secret `PLANE_API_KEY` must not reach forks) and by hand (`workflow_dispatch`); PRs run the dry-run `docs-check`
  job (broken links, missing images, stale diagram PNGs). Edit the Markdown, never the page. Each page and the guides
  section say "Built from <commit> on <date>": **a commit older than the last `main` change to those paths means the
  CI sync failed**; the 6-hourly wiki sync reports it as a backstop, and the fix is to re-run the workflow (or
  `PLANE_API_KEY=… python3 tools/plane_docs_sync.py`), not to edit the page. If a body edit returns 503 the tool
  creates a new page, renames the old one "(superseded)", archives it and repoints the links.
* **Estimates**: points and categories work; time-based estimates do not.
* **Images in descriptions and pages** render from absolute URLs. Use `https://raw.githubusercontent.com/raybello/MCore/<commit-sha or main>/<path>.png` (as in README.md), never a local path. Pages about physical parts must show their renders this way. **Every image in Plane is full width** (page bodies, work item descriptions, comments; owner rule 2026-12-16): write `<img src="<raw.githubusercontent.com URL>" alt="..." width="100%" height="auto" alignment="center">`, never a px width.
* Intake triage (accept, decline, duplicate) works. Rate limits can show up as auth errors or HTTP 502: wait about 60 s and retry.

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
* Generate them from the CAD with the shared renderer `tools/render.py` (headless, no GPU, deterministic), never by hand,
  so they stay in sync with the design (`pip install -r tools/requirements.txt`):
  ```
  python3 tools/render.py part <part.step> --views iso,front,top -o 02-design/img/<part>.png      # part views + bbox/volume
  python3 tools/render.py assembly <assembly.step> -o 02-design/img/assembly.png                    # iso, front, right, top
  python3 tools/render.py diff <repo/path.step> --before origin/main -o 02-design/img/<x>_diff.png  # before/after, same camera
  python3 tools/render.py gif <assembly.step> --move "x_stage*" --axis x --range -25 25 --collide --pingpong -o 02-design/img/x_travel.gif
  python3 tools/render.py gif --script cad/params_model.py:build --param travel --range 0 50 -o 02-design/img/sweep.gif
  python3 tools/assemble_cell.py --png 02-design/img/cell_context.png                               # the unit in the whole cell
  ```
  `--unit <UNIT>` picks colours from `00-program/layout/materials.yaml`; `--collide` turns moving parts red in frames
  where they interfere (OpenCascade boolean) and prints the count; `--view` / `--views` take iso, iso-left, iso-back,
  front, back, left, right, top, bottom.
* Work with no physical form (software, firmware, docs, process text, plan edits) needs no visuals; charts stay optional.

### 6c. Docs ship with the change — always in the same PR
Every PR that adds or changes process, tooling, or design **must update the docs in the same PR**. A PR whose docs lag its change is not merged. What counts:

* **READMEs and AGENTS.md** — if a workflow step changes, update the paragraph that describes it.
* **Runbooks** — any `docs/software/*.md` guide whose setup or operation steps are affected.
* **MkDocs site pages** — unit docs under `01-requirements/`, `02-design/`, etc.; software guides; ADR index.
* **Plane wiki pages** — the wiki index "MCore wiki · Start here" and any page that states the thing that changed (stage, design numbers, renders, decisions). Update in the same session per §6b.

The PR template has a **Docs** checkbox; leave it unchecked only with `n/a (no process, tooling or design change)` written in the section.

### 6d. Documentation site & keeping docs in sync (MkDocs Material, GTM-DOC [MCORE-258](https://plane.raybello.com/voltpak/browse/MCORE-258/))
* **Single source of truth.** The MkDocs Material site (`mkdocs.yml`, built by `python3 tools/build_docs.py` and deployed by `.github/workflows/docs-site.yml`) assembles every station, unit, recipe, program spec, API reference, and manual directly from the repository. Never copy-paste unit docs into `docs/`; update the unit's own stage Markdown (`01-requirements/`, `02-design/`, `03-review/`, `04-build/`) in the same PR as your change.
* **Keep SW-ORC & SW-UI code comments clean.** Python docstrings in `platform/software/units/orchestrator/02-design/orc/mcore_orc/` bubble straight into the **Code Reference** via `mkdocstrings[python]`; TypeScript JSDoc in `platform/software/units/operator-ui/02-design/app/src/` bubbles straight into it via `TypeDoc` (`pnpm run docs`). Whenever you add or change a public module, class, function, or exported component, keep its docstring/JSDoc accurate and valid so `mkdocs build --strict` passes.
* **Never hard-code doc renders or motion GIFs.** All site renders (`docs/generated/cell_deck_overview.png`, `stations/*.png`, `units/*.png`, `recipes/*_path.png`, `recipes/*_motion.gif`, `handoffs/*.gif`) are generated deterministically from live `00-program/layout/placements.yaml`, unit CAD `.step` exports, and `SW-ORC` recipes/kinematics by `tools/generate_doc_visuals.py` (and refreshed in CI by `.github/workflows/cell-render.yml`). When you change `placements.yaml`, a unit STEP export, or a recipe YAML, re-run `tools/generate_doc_visuals.py` (or the relevant `--only` subset) using `/Users/raybello/.venvs/mcore-cad/bin/python`.
* **SW-UI screenshots and GIFs come from the Playwright e2e run, never by hand.** The runbook (`docs/software/run-a-recipe.md`) and the recipe builder guide (`docs/software/recipe-builder.md`) are regenerated by `docs/software/tools/runbook_visuals.sh` and `docs/software/tools/builder_visuals.sh` (Playwright projects `recipes` and `builder`, each on its own simulated cell; `MCORE_E2E_CELLS=none` skips the two flow cells). Owner UI reference screenshots stay outside the repo (copy them to a git-excluded `.ui-refs/`, never stage them).
* **Manuals stay synced with Plane.** The dedicated **Manuals** tab reflects `docs/software/plane-pages.yaml` and `gtm/docs/plane-manuals.yaml`. Edit the authoritative Markdown source in the repo (never the Plane page directly); CI validates links/images on PRs (`gate-check.yml`) and publishes to Plane on push to `main` (`plane-docs-sync.yml`).

### Adding pages and visuals

Follow [Contributing to the docs](docs/meta/contributing.md) for the page template and checks. Use optional YAML `title` and `description`, one H1, a task introduction, prerequisites, a checkable result and a relative next link. Indent Material admonitions by four spaces. Register each page once in the generated SUMMARY in `tools/build_docs.py`. For Simulation and RL, put new framework pages under `docs/simulation/framework/` and list them in the separate `extra.simulation_nav` block in `mkdocs.yml` under RL training framework.

Use fenced Mermaid with short labels or reproducibly generated SVG. Keep Plane diagram markers in synced sources. Use `![Meaningful caption](relative/path.gif)` for generated media. The shared viewer adds captions and zoom to images and diagrams automatically. Test light, dark, phone, keyboard opening and Escape. Run the strict build and `python3 tools/check_docs.py` before pushing.

Run `bash tools/doc_overviews.sh` after stand STEP, registry or ICD-06 changes and commit both outputs. The cell-render job regenerates them. Keep the ordered TV-1 station routes in `docs/meta/wafer.md` aligned with the recipe. The assembler checks them. The docs-site job runs `node tools/docs_browser.cjs` against the built site and checks Plane stamps only on trusted main pushes. Never expose Plane credentials to PRs. Weekly docs-links owner issues require HTTP 404, HTTP 410 or explicit DNS NXDOMAIN on both GET passes. Keep bot-blocked hosts, throttling, server errors and network failures in the unverifiable job summary. See `docs/meta/contributing.md` for local checks.

### 6e. RL training framework (`mcore-rl`, MCORE-266)
* **Use `mcore-rl`, never ad-hoc `.work/` scripts.** All reference planning, chunked training, gating, publishing, rendering, and SW-ORC timing export run through `python -m mcore_isaac_rl.cli` (console script `mcore-rl`) driven by schema-validated YAMLs under `platform/software/units/orchestrator/04-build/src/isaac-rl/experiments/`.
* **Start with `mcore-rl doctor`** on RBPC before any GPU or WSL run. Never set `PYTHONPATH` to `~/build/p4/site` in WSL; `mcore-rl` verifies the single stamped `~/venvs/mcore-twin` build and refuses any store, model, run, or export whose `(geometry, plan_rules)` hashes do not match the checkout.
* **Framework documentation:** `docs/simulation/framework/` ([index.md](docs/simulation/framework/index.md), [quick-start.md](docs/simulation/framework/quick-start.md), [machine-setup.md](docs/simulation/framework/machine-setup.md), [config-reference.md](docs/simulation/framework/config-reference.md), [cli-reference.md](docs/simulation/framework/cli-reference.md)). Regenerate `config-reference.md`, `cli-reference.md`, and SVG diagrams with `python -m mcore_isaac_rl.cli docs generate` whenever the schema or CLI changes.

## 7. Tooling
* Python 3.12+, `pip install -r tools/requirements.txt`.
* Enable hooks once per clone: `git config core.hooksPath .githooks`.
* `python3 tools/scaffold.py` after adding a unit to `00-program/units.yaml` (and its block to plan.md).
* Never add AI attribution lines to commits or PR descriptions.

### 7b. Worker agent models (updated 2026-12-18)
Use Claude models for all worker agents on this project — one worker at a time:

* **`claude-opus-5-5`** — design work, coding, verification, review, CAD, simulation, anything that requires deep reasoning or multi-file changes.
* **`claude-sonnet-4-6`** — issue running, minor docs edits, upkeep tasks, Plane comments, quick sweeps.

These replace any prior reference to Antigravity or Gemini models in runbooks or agent instructions.

### 7a. Shared workstation rules (owner's Mac; added 2026-12-14 after the disk filled up)
* **One shared CAD/render environment.** Use the virtualenv `/Users/raybello/.venvs/mcore-cad` (CadQuery/OCP, trimesh and the render stack for `tools/render.py` and `tools/assemble_cell.py`). Create it only if it does not exist, then reuse it. **Never install CadQuery/OCP or other large packages into a session temp folder, the repo, or a new venv**: 49 private copies (~1.4 GB each) filled the disk.
* **Check disk before heavy work.** Run `df -h /System/Volumes/Data` before installs, renders, STEP exports or simulations; if less than 5 GB is free, stop and report instead of failing half-way.
* **No big generated files in git.** Assembly STEP files over ~10 MB and render intermediates are regenerated by their scripts and git-ignored; commit the script, the PNG/GIF outputs and small STEPs only.
* **SolidCraft.** The SolidCraft CAD app is installed at `/Applications/SolidCraft.app` and has an MCP server (tools `mcp__solidcraft__*`). When the app is running, its MCP drives it live (the owner can watch the model build); otherwise it runs headless. Use it for parametric modelling, measuring and inspecting parts when it is the better tool; export results to the unit's `02-design/cad/` per ADR-0018 so `tools/assemble_cell.py` and the renders pick them up.
* **Branches and PRs.** Delete a branch only after `gh pr view <n> --json state` says `MERGED`; deleting the branch of an unmerged PR closes it.
* **Work directory.** All work in this worktree's `.work/` directory; set `TMPDIR=$(pwd)/.work/tmp` before every tool run. Nothing in `/tmp`, `/private/tmp` or `/var`.
* **Resource limits.** Run heavy jobs (renders, STEP exports, assembles, simulations) as `nice -n 10 <cmd>`; never taskpolicy -b: background QoS runs only on the 2 efficiency cores of this M1 Pro. Use at most 3 processes at once; run one heavy job at a time; stop idle servers before starting a new heavy job.

## Frame build guide

Use the [2020 frame and enclosure guide](platform/frame-enclosure/units/enclosure/04-build/frame-guide.md) for the machined bench top, base and cage. Run the base calculation in `platform/frame-enclosure/units/base-frame/04-build/calcs/frame2020.py`, regenerate stand CAD, then run `python3 tools/frame_guide.py --build` after any legacy base export. Omit `--build` to refresh pictures and tables from current exports. Run `python3 tools/frame_guide.py --companions` for the base comparison and stand step 10 including drawing B. It requires Matplotlib and the historical STEP at b9651fd. Run `qualification.py` next to the base calculation to regenerate the reserve table.
