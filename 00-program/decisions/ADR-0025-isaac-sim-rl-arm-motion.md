# ADR-0025 · Adopt NVIDIA Isaac Sim 5.x + Isaac Lab on RBPC for Physics Simulation, RTX Cameras & CMDP RL Arm Motion Control

| | |
|---|---|
| Status | **proposed** (Phase 0 baseline verified on RBPC 2026-12-18; owner to accept) |
| Date | 2026-12-18 |
| Plane | [MCORE-262](https://plane.raybello.com/voltpak/browse/MCORE-262/) (SW-ORC Phase 0), epic [MCORE-261](https://plane.raybello.com/voltpak/browse/MCORE-261/) (roadmap [MCORE-262](https://plane.raybello.com/voltpak/browse/MCORE-262/)–[MCORE-270](https://plane.raybello.com/voltpak/browse/MCORE-270/)); related: [MCORE-54](https://plane.raybello.com/voltpak/browse/MCORE-54/) (SW-ORC), [MCORE-55](https://plane.raybello.com/voltpak/browse/MCORE-55/) (SW-VIS), [MCORE-32](https://plane.raybello.com/voltpak/browse/MCORE-32/) (ARM-INT) |
| Implementation | `platform/software/units/orchestrator/04-build/src/isaac-rl/` |

## Context

`SW-ORC` currently validates every `reBot B601-DM` arm move with a deterministic geometric collision twin (`mcore_orc.twin` + C++ `mcore_twin_native`, `SIM_EXCLUSIONS = ()`) and executes statically taught hand-offs plus RRT-Connect transit paths (`SW-ORC-R37`, `SW-ORC-R38`, ADR-0024). That deterministic stack gives exact BRep/mesh clearance guarantees across the cell, but leaves three gaps as MCore moves into build and integration:

1. **Dynamic wafer-on-fork & contact physics:** Pure kinematic checking cannot model silicon wafer slip, tilt, aerodynamic lift, or vacuum grip/release transients on the `ARM-WEE` paddle during rapid accelerations, lid-opening/closing airflow, or seat engagement at `WIO-CAS`, `WIO-PAL`, `PRS-CHK`, `CTS-SPN`, `CUR-HOT`, and `WET-BNC`.
2. **Closed-loop optical & vision simulation:** `SW-VIS` (`PRS-OPT` microscope, `FDR-UPC` up-looking camera, and `cam-spare`) lacks a physically based RTX rendering environment synchronized with live arm/stage/wafer motion for synthetic fiducial/die datasets and closed-loop vision-in-the-loop verification.
3. **Time-optimal, disturbance-robust arm motion:** Static RRT-Connect + piecewise taught legs leave cycle-time margin on the table and cannot smoothly adapt to calibration drift, joint backlash, or payload variation without retraining/re-teaching.

At the same time, MCore has a dedicated Windows 11 Pro GPU workstation (**RBPC**: NVIDIA GeForce RTX 5070 Ti 16 GB VRAM Blackwell `sm_120`, AMD Ryzen 5 2600X, 80 GB RAM) capable of running GPU-accelerated PhysX 5 rigid/contact simulation and RTX rendering natively.

## Decision

1. **Adopt NVIDIA Isaac Sim 5.1.0 + Isaac Lab `v2.3.2` natively on Windows 11 Pro (RBPC).**
   - **Native Windows 11 only (not WSL2):** NVIDIA does not support full Vulkan/D3D12 RTX simulation in WSL2. Isaac Sim (`isaacsim[all,extscache]==5.1.0`) and Isaac Lab (`v2.3.2`) are provisioned natively on Windows 11 Pro in short paths outside the git worktree (`C:\venvs\mcore-isaac`, `C:\isaac-lab`) on Python `3.11.9` with PyTorch `2.7.0+cu128` (CUDA 12.8, Blackwell `sm_120`).
   - **Pin GPU 0 (`RTX 5070 Ti`):** RBPC also contains a secondary GTX 1080 in Device Manager Code 31. All training, simulation, and setup scripts pin `CUDA_VISIBLE_DEVICES=0` and verify GPU 0 is `NVIDIA GeForce RTX 5070 Ti` (`16303 MiB`), targeting `< 13.0 GiB` total VRAM headroom.
2. **Use Isaac Sim + Isaac Lab for three integrated capabilities:**
   - **PhysX 5 contact & wafer-on-fork physics:** Rigid-body and compliant-contact simulation of the 4-inch silicon wafer on the `ARM-WEE` vacuum/edge paddle (slip, tilt, vacuum holding force/release latency, seat-pin capture, `PRS-DCK` kinematic coupling engagement).
   - **Realtime RTX camera simulation:** Physically based camera sensors for `PRS-OPT`, `FDR-UPC`, and `cam-spare` synchronized with the USD cell scene derived from ADR-0018 CAD exports and `00-program/layout/placements.yaml`.
   - **Gen 0–4 Constrained MDP (CMDP) RL arm motion control:** Vectorized `rsl_rl` PPO / Lagrangian CMDP policy training (`1,024+` parallel environments headless) with progressive curriculum (Gen 0 free-space reach → Gen 1 collision-free transits → Gen 2 wafer-carrying slip-free transits → Gen 3 precision station hand-offs & tool docking → Gen 4 closed-loop vision/force-assisted sim-to-real transfer) and full domain randomization (joint friction/backlash/latency, wafer mass/CoM/friction, station tolerance stacks, lighting/camera intrinsics).
3. **Hard safety invariant — authoritative twin shield and hardware interlocks are never bypassed:**
   - **Deterministic collision & clearance shield:** No RL policy output may ever reach the `reBot B601-DM` controller directly. Every RL-proposed joint target, action chunk, or trajectory is verified by `SW-ORC`'s authoritative collision/clearance checker (`mcore_orc.twin` / C++ `mcore_twin_native` with `SIM_EXCLUSIONS = ()`, `SW-ORC-R37` / `SW-ORC-R38` margins, joint limits, and park-cradle rules). Any violation triggers immediate shield clamping or deterministic fallback to the verified RRT-Connect / taught-path planner.
   - **Hardware safety chain remains sole safety authority (ADR-0014, ADR-0019):** `ELC-PWR` and `SAF-HAZ` hardware interlocks (Cat 1 arm stop, front-door guard locking, key-switched development mode ≤ 250 mm/s with hold-to-run enabling device, hardware `WET PERMIT` airflow/purge/LEL chain, `SF-13` thermal/smoke detectors) are strictly independent of both `SW-ORC` and any RL policy.
   - **CI decoupling:** Core MCore CI (`code-units.yml`, `gate-check.yml`, `docs-site.yml`) remains GPU-free and Isaac-free; `src/isaac-rl/` ships a pure-Python configuration/manifest/schema package (`mcore_isaac_rl`) tested on Linux/macOS CI, while GPU simulation and RL training run on RBPC with reproducible scripts and pinned lockfiles.

## Phased Migration Roadmap

Tracked under Epic [MCORE-261](https://plane.raybello.com/voltpak/browse/MCORE-261/):

| Phase | Plane | Scope |
|---|---|---|
| **Epic** | [MCORE-261](https://plane.raybello.com/voltpak/browse/MCORE-261/) | Isaac Sim & Isaac Lab Migration — Physics Digital Twin, RTX Cameras & RL Arm Motion Control |
| **Phase 0** | [MCORE-262](https://plane.raybello.com/voltpak/browse/MCORE-262/) | RBPC native Windows 11 provisioning (`isaacsim 5.1.0`, Isaac Lab `v2.3.2`, PyTorch `cu128`), compatibility check, 1,024-env headless smoke benchmark, ADR-0025, `src/isaac-rl/` scaffold |
| **Phase 1** | [MCORE-263](https://plane.raybello.com/voltpak/browse/MCORE-263/) | Automated CAD-to-USD cell pipeline from ADR-0018 STEP/GLB exports & `placements.yaml` (Layout ADR-0024) + `reBot B601-DM` articulated URDF/USD |
| **Phase 2** | [MCORE-264](https://plane.raybello.com/voltpak/browse/MCORE-264/) | PhysX 5 wafer-on-fork slip/tilt/vacuum contact model, station lids/shutter articulation, and kinematic/collision parity validation against `mcore_twin_native` |
| **Phase 3** | [MCORE-265](https://plane.raybello.com/voltpak/browse/MCORE-265/) | Realtime RTX camera rigs (`PRS-OPT`, `FDR-UPC`, `cam-spare`) and `SW-VIS` synthetic calibration/fiducial/part-pose bridge |
| **Phase 4** | [MCORE-266](https://plane.raybello.com/voltpak/browse/MCORE-266/) | Gen 0–1 CMDP RL arm motion environments in Isaac Lab (reach + obstacle-avoiding cell transits under clearance constraints) |
| **Phase 5** | [MCORE-267](https://plane.raybello.com/voltpak/browse/MCORE-267/) | Gen 2–3 CMDP RL wafer-carrying transits, precision station hand-offs, and `PRS-DCK` tool-change policies with full domain randomization |
| **Phase 6** | [MCORE-268](https://plane.raybello.com/voltpak/browse/MCORE-268/) | `SW-ORC` ONNX runtime policy server + deterministic `mcore_twin_native` safety shield wrapper & fallback controller |
| **Phase 7** | [MCORE-269](https://plane.raybello.com/voltpak/browse/MCORE-269/) | Gen 4 vision-in-the-loop & closed-loop sim-to-real system identification on physical `reBot B601-DM` in development mode |
| **Phase 8** | [MCORE-270](https://plane.raybello.com/voltpak/browse/MCORE-270/) | End-to-end TV-1 regression benchmark (RL + shield vs deterministic RRT), safety sign-off evidence, and release integration |

## Phase 0 Verification Evidence (RBPC Baseline)

Verified natively on RBPC on 2026-12-18 (full report: `platform/software/units/orchestrator/04-build/src/isaac-rl/benchmarks/p0_rbpc_baseline.md`):

- **Hardware & OS:** Windows 11 Pro 26H2 (Build 26300), AMD Ryzen 5 2600X (6C/12T), 80 GiB RAM, NVIDIA GeForce RTX 5070 Ti (`16303 MiB`, `sm_120`), Driver `621.24`, `CUDA_VISIBLE_DEVICES=0`, `LongPathsEnabled=1`.
- **Official compatibility check (`isaacsim isaacsim.exp.compatibility_check`):** **`PASSED`** (all GPU, driver, VRAM, CPU, RAM, storage, and OS checks green).
- **1,024-env headless smoke benchmark (`Isaac-Reach-Franka-v0`, `--num_envs 1024 --headless`, seed 42):**
  - Pure vectorized simulation (`100` steps = `102,400` env-steps): `4.939 s` → **`20,731.4` env-steps/sec**.
  - End-to-end RSL-RL PPO training (`60` iterations × `24` steps/env = `1,474,560` env-steps): `97.826 s` → **`15,073.3` env-steps/sec** (steady-state `16,292` steps/sec; orientation error dropped `1.7645 → 0.3930 rad`).
  - Peak VRAM: PyTorch `42.7 MiB` allocated / `52.0 MiB` reserved; `nvidia-smi` total GPU 0 peak **`3,801 MiB` (`3.712 GiB`)** vs `< 13.0 GiB` target (`9.29 GiB` headroom).
  - Thermals & stability: peak `55.0 °C`, peak `57.0 W` / `300 W` TDP, **`0` crashes**, **`0` NaNs/Infs**.

## Consequences

- **Positive:** Unlocks GPU-parallel wafer contact physics, RTX camera simulation for `SW-VIS`, and >15k env-steps/sec RL policy training on existing local hardware (RBPC) with zero cloud GPU cost and zero impact on cell PC (`N100`) runtime dependencies (only lightweight ONNX inference + existing `mcore_twin_native` shield will deploy to the cell PC in Phase 6).
- **Risk & Mitigations:**
  - *Sim-to-real gap / policy misbehaviour:* Bounded by the hard `mcore_twin_native` shield invariant, deterministic RRT fallback, and hardware safety chain (`ELC-PWR`/`SAF-HAZ`).
  - *Windows Python dependency drift:* Mitigated by `scripts/setup_rbpc.ps1`, pinned `requirements-lock.txt` (`isaacsim==5.1.0`, Isaac Lab `v2.3.2`, `torch==2.7.0+cu128`, `tensordict==0.8.3`, `setuptools<81`, `packaging==23.0`), and keeping the venv outside git (`C:\venvs\mcore-isaac`).
  - *CPU dispatch ceiling on RBPC:* Ryzen 5 2600X caps GPU utilization at `42%` on simple reach tasks at 1,024 envs, leaving ample GPU compute and VRAM headroom (`> 9 GiB`) for heavier PhysX contact meshes and RTX cameras in Phases 2–5.
- **Cost delta:** **$0** (runs on owner's existing RBPC workstation; Isaac Sim and Isaac Lab are free to use under NVIDIA Omniverse / BSD-3-Clause licenses).
