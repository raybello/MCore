# MCore `SW-ORC` · Isaac Sim & Isaac Lab RL Arm Motion (`isaac-rl`)

Plane: [MCORE-262](https://plane.raybello.com/voltpak/browse/MCORE-262/) (SW-ORC Phase 0) ·
Epic: [MCORE-261](https://plane.raybello.com/voltpak/browse/MCORE-261/) ·
Decision: [ADR-0025](../../../../../../00-program/decisions/ADR-0025-isaac-sim-rl-arm-motion.md)

This package hosts MCore's reproducible NVIDIA Isaac Sim 5.1.0 + Isaac Lab `v2.3.2` workstation setup,
configuration/manifest schemas, headless benchmark harness, and (in Phases 1–8) CAD-to-USD cell scenes,
PhysX 5 wafer-on-fork environments, RTX camera rigs (`PRS-OPT`, `FDR-UPC`, `cam-spare`), and CMDP RL
arm motion training pipelines.

## Hard Safety Invariant (ADR-0025)

**No RL policy ever bypasses `SW-ORC`'s authoritative collision/clearance twin or hardware safety chain:**

1. Every RL-proposed arm action or trajectory is validated by `mcore_orc.twin` / C++ `mcore_twin_native`
   (`SIM_EXCLUSIONS = ()`, `SW-ORC-R37`, `SW-ORC-R38`) before reaching the `reBot B601-DM` arm. Any violation
   falls back to deterministic verified RRT-Connect / taught paths.
2. Hardware safety interlocks (`ELC-PWR` / `SAF-HAZ`, ADR-0014, ADR-0019: Cat 1 arm stop, front-door guard
   locking, key-switched development mode ≤ 250 mm/s with hold-to-run enabling device, hardware `WET PERMIT`)
   remain completely independent of RL policies and `SW-ORC`.

## Reproducing the RBPC Environment (Native Windows 11 Pro)

> **Native Windows 11 ONLY (not WSL2):** NVIDIA does not support full RTX/Vulkan/D3D12 Isaac Sim in WSL2.
> All virtual environments and Isaac Lab clones live in short paths **outside** the git worktree
> (`C:\venvs\mcore-isaac` and `C:\isaac-lab`).

### 1. Run the idempotent setup script

From an elevated or standard PowerShell 5.1+ prompt on RBPC:

```powershell
Set-ExecutionPolicy -Scope Process Bypass
.\platform\software\units\orchestrator\04-build\src\isaac-rl\scripts\setup_rbpc.ps1
```

What `setup_rbpc.ps1` configures:
- Verifies Windows `LongPathsEnabled = 1` and free disk space on `C:`.
- Pins `$env:CUDA_VISIBLE_DEVICES = "0"` and asserts `nvidia-smi` GPU 0 is `NVIDIA GeForce RTX 5070 Ti`
  (avoiding RBPC's secondary GTX 1080 in Device Manager Code 31).
- Ensures Python `3.11` is installed (`3.11.9`) and creates `C:\venvs\mcore-isaac`.
- Installs `isaacsim[all,extscache]==5.1.0` from `https://pypi.nvidia.com`.
- Pins `setuptools<81`, `flatdict==4.0.1`, `packaging==23.0`, and `tensordict==0.8.3`.
- Clones `https://github.com/isaac-sim/IsaacLab.git` at tag `v2.3.2` into `C:\isaac-lab` and installs all
  Isaac Lab extensions + `rsl_rl` (`rsl-rl-lib==3.1.2`).
- Enforces `torch==2.7.0+cu128`, `torchvision==0.22.0+cu128`, and `torchaudio==2.7.0+cu128` from
  `https://download.pytorch.org/whl/cu128` (Blackwell `sm_120` support).
- Runs NVIDIA's official `isaacsim isaacsim.exp.compatibility_check --no-window --/app/quitAfter=5`.

### 2. Run the Phase 0 headless 1,024-env smoke benchmark

```powershell
$env:CUDA_VISIBLE_DEVICES = "0"
$env:OMNI_KIT_ACCEPT_EULA = "YES"
C:\venvs\mcore-isaac\Scripts\python.exe `
  platform\software\units\orchestrator\04-build\src\isaac-rl\scripts\smoke_bench.py `
  --task Isaac-Reach-Franka-v0 --num_envs 1024 --raw_steps 100 --max_iterations 60 --seed 42
```

Baseline results from RBPC are recorded in:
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
├── pyproject.toml                  # CI-safe pure-Python package metadata
├── requirements-lock.txt           # Pinned 191-package freeze from C:\venvs\mcore-isaac
├── mcore_isaac_rl/
│   ├── __init__.py
│   ├── config.py                   # RBPC runtime config, safety-shield invariant, benchmark schema
│   └── manifest.py                 # Phase 0–8 Plane roadmap & baseline JSON loader
├── scripts/
│   ├── setup_rbpc.ps1              # Idempotent native Windows 11 RBPC provisioning script
│   └── smoke_bench.py              # Headless 1,024-env Isaac Lab + RSL-RL benchmark harness
├── benchmarks/
│   ├── p0_rbpc_baseline.json       # Machine-readable RBPC Phase 0 telemetry
│   └── p0_rbpc_baseline.md         # Human-readable Phase 0 baseline & compatibility report
└── tests/
    └── test_manifest_and_config.py # GPU-free CI tests for config, manifest, lockfile & telemetry
```
