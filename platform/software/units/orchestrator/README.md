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
