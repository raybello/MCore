# CTS-SPN deck layout study: calcs

Study: [`../../cts-spn-study.md`](../../cts-spn-study.md). Plane:
[MCORE-247](https://plane.raybello.com/voltpak/browse/MCORE-247/) (PGM-REQ).

Run every script with `./run.sh <script> [args]`. It uses the shared venv `/Users/raybello/.venvs/mcore-cad`, puts the
SW-ORC package (`platform/software/units/orchestrator/02-design/orc`) on `PYTHONPATH`, sets `TMPDIR` to the
worktree's `.work/tmp` and runs at `nice -n 10`. The twin is the SW-ORC strict twin on main (PR #77, #79) with no
exclusion.

| Script | What | Output |
|---|---|---|
| `lib.py` | strict twin on a modified layout (rigid unit and part moves, removals), hand-off and tool-change checks as `Cell.validate_plan`, per-rule minima and every violating pair, plan-view fit | – |
| `baseline.py` | every hand-off on today's layout | `out/baseline.json` |
| `screen.py` | coarse CTS seat / heading screens for the candidates | `out/screen_*.jsonl` |
| `grid.py` + `analyze_grid.py` | CTS-class hand-off at 990 seat / heading cases over the deck; "what would have to move" hypotheses | `out/grid_*.jsonl`, `out/analyze_grid.txt` |
| `grid_e.py` | refinement of the front strip (candidate E) | `out/grid_e_*.jsonl` |
| `swept.py`, `plot_swept.py` | arm swept volume at today's seat, headings 35–48° (candidate B) | `../../img/cts_spn_swept_B.png` (the `.npy` files are not committed) |
| `candidates.py` + `layouts.json` | every ICD-03 hand-off (4 mm / 1°) and tool change per candidate | `out/cand_<name>.json` |
| `scribe_docked.py` | layout E CTS hand-off with the scribe tool docked (pipelined TV-1) | `out/scribe_docked_E.json` |
| `lid_stroke.py` | F3 neck-to-lid pair vs the CTS lid stroke | `out/lid_stroke.json` |
| `exact.py` | BRepExtrema on the governing pairs (STEP parts vs the twin's bodies as solids) | `out/exact_*.json` |
| `transits.py` | strict transits around the CTS hand-off with `Cell.plan_transit` | `out/transits_<name>.json` |
| `door_conditions.py` | front-door deviation condition (b): bowl capture margin and LEL over the branch suction bracket, door-open outflow | `out/door_conditions.json` |
| `effects.py` | TV-1 cycle-time effect; exhaust hose pressure drop | `out/effects.json` |
| `deck_check.py` | layout E on the FRM-BAS rev B deck (grid holes, pass-through member gaps) | `out/deck_check.txt` |
| `renders.py` | before/after deck renders per candidate; GIF of the layout-E hand-off (`tools/render.py`) | `../../img/cts_spn_*.png`, `cts_spn_E_handoff.gif` |
| `footprint.py`, `list_parts.py` | plan-view footprints; part bounding boxes | – |
| `report_tables.py` | markdown tables from the JSON outputs | `out/tables.md` |
| `placement_check.py` | **placement PR (MCORE-38)**: every hand-off and tool change on the strict twin as placed (layout E in placements.yaml, ARM-RCK export re-made, ARM-WEE fork as the fork body, no exclusion, taught seeds only); per-pair detail for CTS and RCK:3; the F3 lid pair | `out/placement_E.json` |
| `seat_parts_check.py` | placement PR: the fork bodies against the seat parts the twin excuses (CUR-HOT M02 / C01 / guides) and the re-taught WET shutter and WIO-CAS / CUR-lid pairs, 1 mm steps, no excuse | `out/seat_parts_E.json` |
| `retaught_sweep.py` | placement PR: WIO-CAS exit and WET-BNC heading sweeps behind the PM-approved re-teaches | stdout (numbers in the unit review.md) |
| `placement_renders.py` | placement PR visuals: deck before/after, hand-off poses, CTS and RCK:3 GIFs, refreshed `cts_spn_E.png` and `cts_spn_E_handoff.gif`, re-taught hand-offs | `../../img/layout_E_*`, unit `04-build/img/` |

Since the placement PR, `lib.H0` (placements.yaml `handoffs`) is layout E, so `layouts.json` (moves relative to the
layout on main before it) and `candidates.py` reproduce the study only on the study's commit (f48d5a1).
