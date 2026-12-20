# SW-ORC · Cell orchestrator

| | |
|---|---|
| Plane | [MCORE-54] |
| Release by gate | M4 |
| Kind | code |

Current stage: see `unit.yaml`. Lifecycle and rules: plan.md section 12.2 and AGENTS.md.
Work only in the folder of the current stage; later stage folders stay empty until `python3 tools/unit.py advance SW-ORC`.

## Live Isaac Sim cameras ([MCORE-270](https://plane.raybello.com/voltpak/browse/MCORE-270/))

The simulated cell can show rendered RTX frames instead of the synthetic `CameraSim` cross. Start SW-ORC with the
frame hub, then start the bridge on the RTX workstation (RBPC):

```sh
mcore-orc serve --sim --isaac-cameras 0.0.0.0:5571 --ui-dir <SW-UI web build>     # SW-ORC (Linux, WSL or cell PC)
C:\venvs\mcore-isaac\Scripts\python.exe platform\software\units\orchestrator\04-build\src\isaac-rl\scripts\camera_bridge.py --hub 127.0.0.1:5571 --seconds 600
```

`devices/isaac_camera.py` keeps the latest frame per ICD-06 role; `GET /cameras/{role}/frame` serves it as PNG,
`/ws/camera/{role}` streams every frame with its glass time, `GET /cameras/stats` reports rate and latency
(design §10.2, §10.3). Without `--isaac-cameras` nothing changes. Isaac Sim setup, camera models and measured
numbers: `platform/software/units/orchestrator/04-build/src/isaac-rl/README.md` and `docs/software/isaac-sim-rl.md`.

## GPU twin-rule evaluator for RL training ([MCORE-265](https://plane.raybello.com/voltpak/browse/MCORE-265/))

Isaac Sim Phase 3 evaluates the twin rules of design §8.3 on the RBPC GPU for RL training
(`04-build/src/isaac-rl/mcore_isaac_rl/twin_rules.py`, `gpu/clearance.py`). Rules are read from `config/twin.yaml` at
run time; geometry comes from this twin (`isaac-rl/scripts/export_twin_pack.py`, run where `mcore_orc` runs). It is a
**training aid**: the twin here (and `mcore_twin_native`) stays the only check between any policy and the arm
(ADR-0025). Parity, throughput and the open point-model finding: `isaac-rl/benchmarks/p3_clearance_parity.md`.

## Link check model: vendor mesh on every link pair ([MCORE-271](https://plane.raybello.com/voltpak/browse/MCORE-271/))

The twin (`mcore_orc.twin` and `mcore_twin_native`) measures a link with a check hull that encloses both the ARM-INT
point model and the B601-DM vendor mesh, and wherever that hull is under a rule it measures both models and takes the
smaller. So no pair passes whose vendor mesh is under its rule (0 of 4,271 on the Phase 3 parity states, 15 before).
The hull and the measured gaps are cached in `twin/data/link_model.npz`; refresh with
`python -m mcore_orc.twin.linkmodel` when the point model or the vendor meshes change (a stale cache is rebuilt in
memory). Stored transits were re-planned (`PLANNER_VERSION` 2). Design §8.3.

## Tool changes, hull containment, paddle frame ([MCORE-266](https://plane.raybello.com/voltpak/browse/MCORE-266/) Step 0b)

Three shield fixes, in `mcore_orc.twin` and `mcore_twin_native` alike (design §8.10, `PLANNER_VERSION` 3):

* **Rack and dock tool changes.** `Cell.validate_plan` checks the segments after a tool path's "dock" segment in the
  state after the change (couple: the tool carried; release: the flange empty, the tool in its place). Before, the
  whole plan was checked in its starting state, so a tool lifted out of the rack was never checked.
* **Hull containment.** Where a convex hull bounds a distance from below, a static part lying wholly inside it now
  counts as distance 0 (one vertex per connected component against the hull's half-spaces), so the exact models
  decide. Parity state 313 (link3 vs the C15 cradle spigot): 11.91 mm passed before, 2.56 mm amber now.
* **Paddle frame.** The wafer and the ICD-03 tine boxes sit on the ARM-WEE paddle frame, rigid on the flange
  (`kinematics.R_FLANGE_PADDLE`), instead of level at the TCP. Two stored wafer legs were in contact with the true
  frame and seven under the rule; they were re-planned.

Studies, all re-runnable (`04-build/src/twin-native/bench/`): `sampling_gap.py` (every stored path proven contact-free
between its samples), `paddle_frame.py` (level vs true paddle on every stored path), `carry_transits.py` (store carried
over to the new planner version), `revalidate_stored.py` (every plan and leg, Python and native), `tilt_bound.py` (paddle
tilt of the wafer transits and the cost of a tilt bound, owner question design §16 Q12). Regression tests:
`tests/test_tool_change_check.py`, `tests/test_hull_containment.py`, `tests/test_paddle_frame.py`.
