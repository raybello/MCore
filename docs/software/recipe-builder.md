---
title: Build a recipe or sequence
description: Build, edit and dry run a recipe or a free sequence with nodes, save it to the cell under a version and run it in simulation.
---

# Build a recipe or sequence

Plane: [MCORE-261](https://plane.raybello.com/voltpak/browse/MCORE-261/) (SW-ORC),
[MCORE-57](https://plane.raybello.com/voltpak/browse/MCORE-57/) (SW-UI).

The **Sequence editor** tab of the operator app is a node builder. You can:

* build a **recipe** or a free **sequence** from nodes;
* open a recipe stored on the cell, such as `tv1` or `e2e-smoke`, without changing it;
* save a recipe to the cell under a new version, dry run it there, and run it in simulation with the 3D view.

SW-ORC stays in charge of every check. The builder checks each node against the SW-ORC schemas as you type, so you
see mistakes early. SW-ORC checks the recipe again when you save it, and it checks every step and every move on the
cell twin in the dry run.

Every screenshot and the animation on this page come from the Playwright project `builder` driving a simulated
SW-ORC (section 11). Nothing is drawn by hand.

![Building e2e-smoke node by node, dry run, then the run played back in the 3D view](img/builder/builder-flow.gif)

## Before you start

* Start a simulated cell and open the app: [Simulation setup](simulation-setup.md), sections 3 and 4.
* Log in as an **operator** to save recipes to the cell. A **viewer** can open recipes, but cannot save or run them.
* To run what you build, you also need the **control lock** (**Take control** in the top bar).

!!! note "Simulation first"
    A dry run that passes in simulation does not authorize a run on the real cell. The real cell checks every move
    again, and the hardware safety chain cannot be overridden from software.

## 1. The builder window

| Area | What it holds |
|---|---|
| **Action catalogue** (left) | Every SW-ORC action, by category. Click one to insert it after the selected node, or at the end of the chain. |
| **Toolbar** (top) | **New sequence**, **New recipe**, **Open** a recipe on the cell, **Import** a file, **Undo**, **Redo**, **Move up**, **Move down**, **Delete**. On the right: the document kind, name, version and step count. |
| **Canvas** (centre) | The chain of nodes from **Start**. Zoom, fit and pan with the controls at the bottom left, or with the mouse. |
| **Recipe** or **Sequence** (right, top) | The document fields, **Validate**, **Save to cell**, **Dry run**, the run buttons and the exports. Errors appear here with their field path. |
| **Node inspector** (right, bottom) | The selected node: label, step id, segment, the action's parameters and its arguments. Or the selected connection, with **Disconnect**. |

A recipe has two parts, split by the **Per wafer** node:

* steps **above** Per wafer run **once per run**, before the first wafer (the recipe's `start` list);
* steps **below** it run **for every wafer** in the cassette slots you choose (the recipe's `flow` list).

Start and Per wafer cannot be deleted.

## 2. Create a recipe from scratch

1. Press **New recipe**. The canvas shows **Start** and **Per wafer**.
2. Fill in **Name**, **Version** and **Title** in the Recipe panel.
3. To add a step that runs once per run, select **Start**, then click the action in the catalogue.
4. To add per-wafer steps, select **Per wafer**, then click the actions in order. Each new node is inserted after
   the selected node and becomes the selection, so the next click continues the chain.
5. Set each node's **Step id** (for example `load`). The plan names per-wafer steps after it (`W01.load`).

![A new recipe: Start and Per wafer, with name, version and title](img/builder/builder-01-new-recipe.png)

## 3. Edit a node

Select a node. The inspector shows the following:

* **Label**: the name on the canvas.
* **Step id** (recipes): letters, digits, `_ . -`, at most 40 characters. A step id used twice is an error.
* **Segment** (recipes): `front`, `mid`, `back1` or `back2`. The scheduler uses segments to interleave wafers
  (SW-ORC-R10).
* **Parameters**: the action's schema as a table. It lists each parameter with its type or allowed values and its
  range. A `*` marks a required parameter.
* **Arguments**: the JSON the step sends to SW-ORC. In a recipe, `"{slot}"` (the wafer's cassette slot) and
  `"@current"` (where the wafer is now) are allowed where SW-ORC allows them.

The arguments are checked against the action schema **as you type**:

* Each error shows its path, for example `$.nodes[wait_2].data.args.s must be >= 0`.
* **Apply** stays disabled until the arguments are valid.
* **Revert** brings back the values the node has now.

![An invalid argument: the error names the field, Apply is disabled](img/builder/builder-02-parameters-invalid.png)

## 4. Connect, disconnect, move and delete

* **Connect**: drag from the bottom handle of a node to the top handle of the next one.
* **Disconnect**: click a connection, then press **Disconnect** in the inspector, or press Delete.
* **Move**: select a node and press **Move up** or **Move down** to swap it with its neighbour.
* **Delete**: select a node and press Delete, or use the toolbar or inspector bin. The chain is re-linked across the
  deleted node.

A connection that breaks the rules is refused as soon as you draw it, and the error says why:

| Refused | Why |
|---|---|
| A second connection out of a node | No branches in rev 1: a node has one next step. |
| A second connection into a node | A node has one previous step. |
| A connection that closes a loop | No cycles: the chain must end. |
| A connection into Start, or a node to itself | Start is always first. |

**Validate** also reports nodes left loose (not connected to Start).

![A connection that would close a cycle is refused with a clear error](img/builder/builder-03-connection-refused.png)

## 5. Undo and redo

Every change can be undone: adding, deleting, moving, connecting, applying arguments, and editing labels or recipe
fields.

| Action | Keys | Toolbar |
|---|---|---|
| Undo | Ctrl+Z (Cmd+Z on a Mac) | Undo |
| Redo | Ctrl+Shift+Z or Ctrl+Y | Redo |
| Delete the selection | Delete or Backspace | Delete |

The shortcuts do not act while you type in a field. The open document and its undo history stay when you switch to
another tab and come back.

## 6. Open an existing recipe

* **From the cell**: pick the recipe in the toolbar list (for example `tv1 0.2.0`) and press **Open**. Uploads saved
  from the builder are marked "(saved)".
* **From a file**: press **Import** and choose a `.yaml`, `.yml` or `.json` recipe.

The recipe opens **unchanged**. The Recipe panel reads "from the cell · unchanged" until you edit it.

* Exporting it unchanged (**YAML** or **JSON**) gives the same recipe data: the Playwright test checks this for
  `tv1` and `e2e-smoke`.
* `{slot}` and `@current` placeholders, `segment`, `pre`, `post`, `args` and `pipeline.interleave` are all kept.

Some things are kept but not edited in the node view. The panel lists them instead of dropping them:

* `description`, `sources`, `signed_by`, `signed_date`, `data`, `spc` and `materials` are kept unchanged. Edit them in
  the file.
* The interlocks `pre` and `post` are shown on the node and kept unchanged.
* YAML comments are not kept: the export holds the same data without them.
* YAML anchors and aliases are expanded: each step gets its own copy of the values.

A frozen recipe that you change is saved as a draft, without the owner signature (PRC-RCP-R06).

![TV-1 opened from the cell, unchanged](img/builder/builder-07-tv1-opened.png)

## 7. Save to the cell, versions and the dry run

1. Press **Validate**. The builder checks the recipe against the SW-ORC recipe schema and each step against its action
   schema.
2. Press **Save to cell**. SW-ORC checks the recipe again and stores it under its name and version
   (`POST /recipes`).
3. Type the cassette **Slots** (for example `1` or `1,2`) and press **Dry run**. The builder saves the recipe first if
   it changed, then SW-ORC plans it under its version (`POST /plan {recipe, version}`). It checks every step and every
   move on the twin; nothing moves.

**Versions never replace each other.**

* A built-in recipe keeps its version: saving `tv1 0.2.0` with other content is refused ("upload it under a new
  version").
* Press **+0.0.1** to bump the patch version.
* The panel warns you when the name and version already exist on the cell.

**The dry run names the recipe it planned.** The line under the buttons reads, for example, `planned e2e-smoke 0.1.1
(upload) · 15 steps · 1204.3 s`.

* Each node shows its status: ok, amber or red.
* A per-wafer node takes the worst status of its wafers.

![e2e-smoke rebuilt with nodes](img/builder/builder-04-e2e-smoke-built.png)

![The dry run on the cell: every node ok, the planned recipe and version named](img/builder/builder-05-dry-run.png)

## 8. Run it in simulation

* **A recipe** runs in **Production**. After a dry run that passes, press **Run in Production**. The Production
  (guided) tab opens with the recipe and its version selected. Then:
    1. Press **Reset**.
    2. Pick the simulation speed in the player bar.
    3. Press **Start**.
    4. Read the result and play it back, as in [Run a test vehicle or e2e recipe](run-a-recipe.md), steps 4 and 5.
* **A sequence** runs in **Manual**. After a dry run that passes, press **Run in Manual**. Then:
    1. Choose **Manual** mode.
    2. Dry run the sequence again: in Manual the run must match a dry run made in Manual.
    3. Press **Reset**. The PackML commands are under the sequence in Manual too.
    4. Press **Start sequence**.

    In Manual a finished sequence ends in **Stopped**: PackML has no Complete state outside Production.

![The rebuilt e2e-smoke run in Production, played back in the 3D view](img/builder/builder-06-production-playback.png)

## 9. Sequences

**New sequence** gives a Start node only. It has no Per wafer node: a sequence is one step list.

* **Import** accepts the following:
    * a sequence or graph in `.json`;
    * a sequence or graph in `.yaml` or `.yml`, compiled by SW-ORC;
    * an MSL script (`.msl`), compiled by SW-ORC.
* **Export** gives a sequence (`JSON`), a node graph (`Graph`) or an MSL script (`MSL`).

## 10. What an upload must pass

Each import is checked as follows, and each refusal names the field:

1. The file type is on the allow-list (`.json .msl .yaml .yml`), the file is at most 1 MiB, and it is UTF-8 text
   without NUL bytes.
2. YAML and JSON are parsed as data only. A syntax error gives its line.
3. A recipe is checked against the SW-ORC recipe schema, then each step against its action schema, for example
   `$.flow[0].args.station must be one of ...`. A missing version gives `$.version is required`.
4. SW-ORC checks everything again when it saves, compiles or plans. Nothing imported runs in the app.

## 11. Regenerating the visuals

```bash
cd platform/software/units/operator-ui/02-design/app && pnpm build      # the app the simulator serves
MCORE_ORC_PY=/path/to/python docs/software/tools/builder_visuals.sh    # screenshots and builder-flow.gif
```

The script runs the Playwright project `builder` with `BUILDER_VISUALS=1` on a fresh simulated cell. That is the same
test CI runs. Then it assembles the GIF from the frames the test took.

To check that TV-1 saved as a new version plans and runs like the built-in, use the following. It plans both, then
runs the upload for slot 1 and for slots 1-2:

```bash
python docs/software/tools/builder_version_check.py .work/builder-tv1-0.2.1.yaml --out .work/builder-version.json
```

Result on 2026-12-27 (classic timing, with the MCORE-261 slow-zone 0.12 rad/s cap and departure settle):

* the plan of `tv1 0.2.1` equals the built-in's step by step;
* the cycle times equal the built-in's: 4,567.1 s for slot 1 and 7,582.0 s for slots 1-2, which is 4,567.7 s and
  7,582.6 s on the cell clock (up from 4,307.5 s and 7,130.3 s before the slow-zone cap);
* 0 amber, 0 red.

Continue to [Run a test vehicle or e2e recipe](run-a-recipe.md).
