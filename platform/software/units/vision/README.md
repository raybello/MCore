# SW-VIS · Vision and metrology

| | |
|---|---|
| Plane | [MCORE-55] |
| Release by gate | M1 |
| Kind | code |

Current stage: see `unit.yaml`. Lifecycle and rules: plan.md section 12.2 and AGENTS.md.
Work only in the folder of the current stage; later stage folders stay empty until `python3 tools/unit.py advance SW-VIS`.

## On Isaac Sim RTX frames ([MCORE-270](https://plane.raybello.com/voltpak/browse/MCORE-270/))

The SW-VIS library (`04-build/src`) runs unmodified on rendered frames: `isaac-rl/scripts/camera_rig.py` provides
an `IsaacCamera` and an `IsaacStage` with the SW-VIS `Camera` and `Stage` protocols, and
`isaac-rl/scripts/verify_p2b_cameras.py` runs `calibrate_stage_mapping`, `register_global` and `autofocus` on the
cam-scope view of the ICD-05 global fiducials. Results: `isaac-rl/benchmarks/p2b_cameras.md`. No SW-VIS code
changed for this.
