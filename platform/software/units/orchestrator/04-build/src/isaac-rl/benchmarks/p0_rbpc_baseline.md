# Phase 0 RBPC Baseline & Compatibility Report (`MCORE-262`)

Plane: [MCORE-262](https://plane.raybello.com/voltpak/browse/MCORE-262/) (SW-ORC) ·
Epic: [MCORE-261](https://plane.raybello.com/voltpak/browse/MCORE-261/) ·
Raw JSON: [`p0_rbpc_baseline.json`](p0_rbpc_baseline.json)

## 1. Host & Software Baseline

Measured natively on **RBPC** (Windows 11 Pro, non-WSL2) on **2026-12-18**:

| Component | Measured Value |
|---|---|
| Hostname / OS | `RBPC` · Windows 11 Pro 26H2 (`10.0.26300`, Kernel `10.0.26100.10248`) |
| CPU | AMD Ryzen 5 2600X Six-Core Processor (6 physical cores / 12 logical threads) |
| System RAM | `81,866 MiB` (~80 GiB installed; ~65 GiB free) |
| Storage (`C:`) | `94.26 GB` free pre-install → `79.24 GB` free post-install (net ~15.0 GB for venv + Isaac Lab) |
| Windows Long Paths | `LongPathsEnabled = 1` |
| GPU 0 (`CUDA_VISIBLE_DEVICES=0`) | `NVIDIA GeForce RTX 5070 Ti` · `16,303 MiB` (`15.894 GiB`) · Blackwell `sm_120` |
| NVIDIA Driver / CUDA UMD | Driver `621.24` (WDDM / D3D12) · CUDA UMD `13.5` |
| Python | `3.11.9` (`C:\venvs\mcore-isaac`) |
| PyTorch / CUDA | `torch 2.7.0+cu128` · `torchvision 0.22.0+cu128` · `torchaudio 2.7.0+cu128` · CUDA `12.8` |
| NVIDIA Isaac Sim | `isaacsim 5.1.0.0` (`isaacsim[all,extscache]==5.1.0`) |
| NVIDIA Isaac Lab | `v2.3.2` (`37ddf626871758333d6ed89cf64ad702aef127d0`, `isaaclab 0.54.2`, `isaaclab_tasks 0.11.12`) |
| RL / Physics Libraries | `rsl-rl-lib 3.1.2` · `tensordict 0.8.3` · `warp-lang 1.20.1` · `numpy 1.26.0` |

### Pinning Notes Discovered on Windows 11 (2026-12-18)
Three upstream packaging conflicts were resolved and captured in `scripts/setup_rbpc.ps1` and `requirements-lock.txt`:
1. `setuptools>=81` removes `pkg_resources`, breaking `flatdict==4.0.1` wheel builds — fixed by pinning `setuptools<81` and building `flatdict` with `--no-build-isolation`.
2. `isaaclab_rl[rsl_rl]` pulls latest CPU PyPI `torch`/`torchvision` and `tensordict` (`0.15.7`, which imports `is_structseq_instance` absent in PyTorch 2.7.0) — fixed by pinning `tensordict==0.8.3` and re-enforcing `torch==2.7.0+cu128`, `torchvision==0.22.0+cu128`, and `torchaudio==2.7.0+cu128` at the end of installation.
3. `isaacsim-core 5.1.0` pins `packaging==23.0` — restored explicitly after `wheel`.

## 2. Official Isaac Sim 5.1.0 Compatibility Check

Command:
```powershell
$env:CUDA_VISIBLE_DEVICES = "0"
$env:OMNI_KIT_ACCEPT_EULA = "YES"
C:\venvs\mcore-isaac\Scripts\isaacsim.exe isaacsim.exp.compatibility_check --no-window --/app/quitAfter=5
```

Result: **`System checking result: PASSED`** (exit code `0`, app ready in `5.016 s`):

```text
NVIDIA GPU(s)
  |-- Driver version [supported]          installed: 621.24 (minimum: 537.58)
  |-- GPU 0 [supported]                   name: NVIDIA GeForce RTX 5070 Ti
  |-- GPU 0: VRAM [good]                  total: 17.09 GB (minimum: 10 GB)

CPU, RAM and Storage
  |-- CPU processor [supported]           AMD Ryzen 5 2600X Six-Core Processor
  |-- CPU cores [good]                    total: 12 (minimum: 4)
  |-- RAM [good]                          total: 85.84 GB (minimum: 32 GB)
  |-- Storage [enough]                    total available: 307.39 GB (minimum: 50 GB)

Others
  |-- Operating system [supported]        Windows 11 Pro v26H2
  |-- Display [available: 1 display(s)]

System checking result: PASSED
```

## 3. Headless 1,024-Env Isaac Lab Smoke Benchmark

Command:
```powershell
$env:CUDA_VISIBLE_DEVICES = "0"
$env:OMNI_KIT_ACCEPT_EULA = "YES"
C:\venvs\mcore-isaac\Scripts\python.exe scripts\smoke_bench.py `
  --task Isaac-Reach-Franka-v0 --num_envs 1024 --raw_steps 100 --max_iterations 60 --seed 42
```

### Measured Telemetry (`p0_rbpc_baseline.json`)

| Metric | Measured Value | Target / Pass Criterion | Status |
|---|---|---|---|
| Task / Envs / Mode | `Isaac-Reach-Franka-v0` · `1,024` envs · `--headless` · seed `42` | `1,024` envs headless | **PASS** |
| App Boot / Env Init | `11.528 s` boot · `22.309 s` env init (`3.46 s` scene + `17.85 s` sim start) | Clean startup | **PASS** |
| Raw Vectorized Sim (`100` steps) | `102,400` env-steps in `4.939 s` → **`20,731.4` env-steps/s** | `≥ 10,000` env-steps | **PASS** |
| RSL-RL PPO Training (`60` iters × `24` steps/env) | **`1,474,560` env-steps** in `97.826 s` → **`15,073.3` env-steps/s** (steady-state `16,292` steps/s) | `≥ 50` RL iters & `≥ 10,000` steps | **PASS** |
| Policy Learning Signal (Iter 0 → Iter 59) | EE orientation error `1.7645 → 0.3930 rad`; position error `0.2788 → 0.2168 m` | Converging policy | **PASS** |
| PyTorch Peak VRAM (Allocated / Reserved) | `42.7 MiB` (`0.042 GiB`) / `52.0 MiB` (`0.051 GiB`) | `< 13.0 GiB` | **PASS** |
| Total `nvidia-smi` GPU 0 Peak VRAM | **`3,801.0 MiB` (`3.712 GiB`)** / `16,303 MiB` (`9.29 GiB` margin to target) | `< 13.0 GiB` | **PASS** |
| GPU Temperature (211 samples @ 2 Hz) | Peak **`55.0 °C`** (mean `53.6 °C`) | Safe thermal margin | **PASS** |
| GPU Power Draw | Peak **`57.0 W`** (mean `46.2 W` / `300 W` TDP) | Stable power | **PASS** |
| GPU Utilization | Peak **`42.0 %`** (mean `6.7 %`) | — | Info |
| Crashes / NaNs / Infs | **`0` crashes**, **`0` NaNs/Infs** across all `1,576,960` stepped env-steps & all weights | `0` crashes, `0` NaNs | **PASS** |

## 4. Phase 0 Engineering Takeaways for Phases 1–8

1. **Huge VRAM & thermal headroom on RTX 5070 Ti:** At 1,024 articulated 7-DOF Franka environments with PhysX 5 GPU simulation and PPO training, total `nvidia-smi` memory peaked at only `3.712 GiB` (`23.3%` of 16 GB VRAM) and `57 W` (`19%` TDP). That leaves **`> 9 GiB` of VRAM headroom** under our `13 GiB` budget for MCore's full cell collision USD, wafer-on-fork contact meshes, and multi-camera RTX sensors (`PRS-OPT`, `FDR-UPC`, `cam-spare`) in Phases 1–5.
2. **CPU dispatch is the bottleneck on simple kinematics:** The Ryzen 5 2600X single-thread Python/Hydra dispatch limits GPU utilization to `42%` at 1,024 envs on Franka Reach. Adding richer PhysX 5 contact dynamics and RTX cameras will shift workload onto the under-utilized RTX 5070 Ti without proportionally slowing down wall-clock iteration time.
3. **`SimulationApp.close()` exits the process abruptly on Windows:** All telemetry writers and artifact flushes must run *before* `simulation_app.close()` (implemented in `scripts/smoke_bench.py`).
