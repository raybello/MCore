# MCore `SW-ORC` · Isaac Sim & Isaac Lab RL Arm Motion (`isaac-rl`)

Plane: [MCORE-262](https://plane.raybello.com/voltpak/browse/MCORE-262/) (Phase 0),
[MCORE-263](https://plane.raybello.com/voltpak/browse/MCORE-263/) (Phase 1),
[MCORE-264](https://plane.raybello.com/voltpak/browse/MCORE-264/) (Phase 2) ·
Epic: [MCORE-261](https://plane.raybello.com/voltpak/browse/MCORE-261/) ·
Decision: [ADR-0025](../../../../../../00-program/decisions/ADR-0025-isaac-sim-rl-arm-motion.md)

This package hosts MCore's reproducible NVIDIA Isaac Sim 5.1.0 + Isaac Lab `v2.3.2` workstation setup,
deterministic CAD-to-USD pipeline (`mcore_cell.usd`, `arm_b601dm.usd`, `arm_wee_fork.usd`,
`wafer_100mm.usd`, `prs_tools.usd`), 100-pose FK & articulated mechanism parity verification,
Phase 2 PhysX 5 TGS wafer-on-fork slip/tilt physics, dual-regime vacuum retention, and `reBot B601-DM`
actuator dynamics, plus (in Phases 2b–7) RTX cameras (`PRS-OPT`, `FDR-UPC`, `cam-spare`) and CMDP RL
arm motion training pipelines.

## Hard Safety Invariant (ADR-0025)

**No RL policy ever bypasses `SW-ORC`'s authoritative collision/clearance twin or hardware safety chain:**

1. Every RL-proposed arm action or trajectory is validated by `mcore_orc.twin` / C++ `mcore_twin_native`
   (`SIM_EXCLUSIONS = ()`, `SW-ORC-R37`, `SW-ORC-R38`) before reaching the `reBot B601-DM` arm. Any violation
   falls back to deterministic verified RRT-Connect / taught paths.
2. Hardware safety interlocks (`ELC-PWR` / `SAF-HAZ`, ADR-0014, ADR-0019: Cat 1 arm stop, front-door guard
   locking, key-switched development mode ≤ 250 mm/s with hold-to-run enabling device, hardware `WET PERMIT`)
   remain completely independent of RL policies and `SW-ORC`.

## Phase 1 · Deterministic CAD-to-USD Pipeline (`MCORE-263`)

Generates 5 layered OpenUSD assets (`metersPerUnit = 1.0`, `upAxis = "Z"`, Deck Frame D) into the
gitignored `outputs/usd/` directory (never commit `.usd` binaries to git):

```powershell
$env:CUDA_VISIBLE_DEVICES = "0"
$env:OMNI_KIT_ACCEPT_EULA = "YES"

# 1. Export all 5 layered OpenUSD assets + benchmarks/p1_usd_manifest.json
C:\venvs\mcore-isaac\Scripts\python.exe `
  platform\software\units\orchestrator\04-build\src\isaac-rl\scripts\export_isaac_usd.py

# 2. Verify 100-pose FK parity + all 4 articulated station mechanisms (0.0 -> 1.0)
C:\venvs\mcore-isaac\Scripts\python.exe `
  platform\software\units\orchestrator\04-build\src\isaac-rl\scripts\verify_fk_parity.py

# 3. Render 3 Isaac Sim RTX verification PNG views under img/
C:\venvs\mcore-isaac\Scripts\python.exe `
  platform\software\units\orchestrator\04-build\src\isaac-rl\scripts\render_p1_views.py
```

Phase 1 verification evidence:
- [benchmarks/p1_usd_manifest.json](benchmarks/p1_usd_manifest.json) (embedded `mcore_git_sha` and `transits_geometry_hash` matching `SW-ORC` `transits.json`)
- [benchmarks/p1_fk_parity.md](benchmarks/p1_fk_parity.md) & [benchmarks/p1_fk_parity.json](benchmarks/p1_fk_parity.json) (100/100 FK parity + 4/4 articulated station mechanisms)
- [img/p1_cell_iso_closed.png](img/p1_cell_iso_closed.png), [img/p1_cell_iso_open_lids.png](img/p1_cell_iso_open_lids.png), [img/p1_arm_wee_closeup.png](img/p1_arm_wee_closeup.png)

## Phase 2 · PhysX 5 Wafer-on-Fork Contact, Vacuum Retention & B601-DM Dynamics (`MCORE-264`)

Configures PhysX 5 TGS contact fidelity (`physics_dt = 1/240 s` training / `1/480 s` validation, `substeps = 4`,
`min_position_iteration_count >= 16`, `min_velocity_iteration_count >= 4`, CCD + stabilization, GPU patch +
2 mm torsional patch friction, `restitution = 0.0`, `cfm_scale = 0.0`), dual-regime wafer retention
(friction-only vs `ARM-WEE-R03` `1.59 N` vacuum with `30 ms` `V6` vent, `10 ms` seal collapse, and `8 ms` `S5`
fault detection), and `reBot B601-DM` actuator dynamics (verbatim `[27,27,27,7,7,7] N·m` effort limits, clamped
operational vel/acc/jerk & `<= 250 mm/s` TCP caps, 1-step latency, `5°` soft limits, Jacobian singularity monitor):

```powershell
$env:CUDA_VISIBLE_DEVICES = "0"
$env:OMNI_KIT_ACCEPT_EULA = "YES"

# 1. Run PhysX 5 Tests A (tilt-slide), B (lateral impulse + vacuum fault), and C (5-chuck seating)
C:\venvs\mcore-isaac\Scripts\python.exe `
  platform\software\units\orchestrator\04-build\src\isaac-rl\scripts\verify_p2_physics.py

# 2. Render Isaac Sim RTX closeup of 100 mm Si wafer seated on ARM-WEE ESD-PEEK pads
C:\venvs\mcore-isaac\Scripts\python.exe `
  platform\software\units\orchestrator\04-build\src\isaac-rl\scripts\render_p2_contact.py
```

Phase 2 verification evidence:
- [benchmarks/p2_physics_validation.md](benchmarks/p2_physics_validation.md) & [benchmarks/p2_physics_validation.json](benchmarks/p2_physics_validation.json)
- [img/p2_tilt_slip_validation.png](img/p2_tilt_slip_validation.png) & [img/p2_wafer_fork_contact.png](img/p2_wafer_fork_contact.png)

## Reproducing the RBPC Environment (Native Windows 11 Pro)

> **Native Windows 11 ONLY (not WSL2):** NVIDIA does not support full RTX/Vulkan/D3D12 Isaac Sim in WSL2.
> All virtual environments and Isaac Lab clones live in short paths **outside** the git worktree
> (`C:\venvs\mcore-isaac` and `C:\isaac-lab`).

### 1. Run the idempotent setup script

```powershell
Set-ExecutionPolicy -Scope Process Bypass
.\platform\software\units\orchestrator\04-build\src\isaac-rl\scripts\setup_rbpc.ps1
```

### 2. Run the Phase 0 headless 1,024-env smoke benchmark

```powershell
$env:CUDA_VISIBLE_DEVICES = "0"
$env:OMNI_KIT_ACCEPT_EULA = "YES"
C:\venvs\mcore-isaac\Scripts\python.exe `
  platform\software\units\orchestrator\04-build\src\isaac-rl\scripts\smoke_bench.py `
  --task Isaac-Reach-Franka-v0 --num_envs 1024 --raw_steps 100 --max_iterations 60 --seed 42
```

Baseline results from RBPC:
- [benchmarks/p0_rbpc_baseline.md](benchmarks/p0_rbpc_baseline.md)
- [benchmarks/p0_rbpc_baseline.json](benchmarks/p0_rbpc_baseline.json)

### 3. Run CI-safe unit tests (Linux / macOS / Windows, no GPU required)

```bash
cd platform/software/units/orchestrator/04-build/src/isaac-rl
python -m pip install -e ".[dev]"
python -m ruff check .
python -m pytest --cov --cov-report=term-missing --cov-fail-under=80
```

## Directory Layout

```text
isaac-rl/
├── .gitignore
├── README.md
├── pyproject.toml                       # CI-safe pure-Python package metadata
├── requirements-lock.txt                # Pinned 191-package freeze from C:\venvs\mcore-isaac
├── mcore_isaac_rl/
│   ├── __init__.py
│   ├── actuator_spec.py                 # reBot B601-DM actuator caps, 1-step latency & singularity monitor
│   ├── cell_spec.py                     # 30-unit placements, materials, articulations & drift hashes
│   ├── config.py                        # RBPC runtime config, safety-shield invariant, P0 schema
│   ├── kinematics_ref.py                # reBot B601-DM, ARM-WEE, 100 mm wafer & PRS tool specs/FK
│   ├── manifest.py                      # Epic MCORE-261 roadmap & P0 baseline loader
│   ├── parity.py                        # P1 USD manifest & 100-pose FK parity report validators
│   ├── physics_spec.py                  # P2 PhysX 5 TGS solver, contact material & validation validator
│   └── wafer_physics.py                 # Dual-regime vacuum retention & non-inertial friction-cone model
├── scripts/
│   ├── setup_rbpc.ps1                   # Idempotent native Windows 11 RBPC provisioning script
│   ├── smoke_bench.py                   # Phase 0 headless 1,024-env Isaac Lab + RSL-RL benchmark
│   ├── export_isaac_usd.py              # Phase 1 deterministic CAD-to-USD builder (5 USD assets)
│   ├── verify_fk_parity.py              # Phase 1 100-pose FK & 4-mechanism PhysX parity check
│   ├── render_p1_views.py               # Phase 1 Isaac Sim RTX verification PNG renderer
│   ├── verify_p2_physics.py             # Phase 2 PhysX 5 validation suite (Tests A, B, C + plots)
│   └── render_p2_contact.py             # Phase 2 Isaac Sim RTX wafer-on-fork pad contact renderer
├── benchmarks/
│   ├── p0_rbpc_baseline.{json,md}       # Phase 0 RBPC telemetry & compatibility baseline
│   ├── p1_usd_manifest.json             # Phase 1 USD build manifest + drift hashes
│   ├── p1_fk_parity.{json,md}           # Phase 1 100/100 FK & 4/4 mechanism parity evidence
│   └── p2_physics_validation.{json,md}  # Phase 2 PhysX 5 Tests A, B, C validation evidence
├── img/
│   ├── p1_cell_iso_closed.png           # Isometric USD cell render (lids/shutter closed)
│   ├── p1_cell_iso_open_lids.png        # Isometric USD cell render (all 4 mechanisms open)
│   ├── p1_arm_wee_closeup.png           # Close-up of B601-DM wrist, ARM-ATC, ARM-WEE & wafer
│   ├── p2_tilt_slip_validation.png      # Phase 2 Test A tilt-slip & Test B lateral impulse/fault plots
│   └── p2_wafer_fork_contact.png        # Phase 2 RTX closeup of 100 mm Si wafer on 3 ESD-PEEK pads
└── tests/
    ├── test_manifest_and_config.py      # GPU-free CI tests for config, roadmap & P0 telemetry
    ├── test_cell_spec_and_parity.py     # GPU-free CI tests for 30-unit spec, FK ref & P1 parity
    └── test_physics_and_wafer.py        # GPU-free CI tests for P2 PhysX spec, wafer & actuator models
```
