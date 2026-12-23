# ADR-0025 · Adopt NVIDIA Isaac Sim 5.x + Isaac Lab on RBPC for Physics Simulation, RTX Cameras & CMDP RL Arm Motion Control

| | |
|---|---|
| Status | **accepted** 2026-12-18 (PM under owner delegation; Phases 0–2 merged in PRs #99–#101) |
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
| **Phase 0** | [MCORE-262](https://plane.raybello.com/voltpak/browse/MCORE-262/) | P0 Provisioning & ADR-0025 (Done) |
| **Phase 1** | [MCORE-263](https://plane.raybello.com/voltpak/browse/MCORE-263/) | P1 CAD-to-USD pipeline & articulated 30-unit cell |
| **Phase 2** | [MCORE-264](https://plane.raybello.com/voltpak/browse/MCORE-264/) | P2 PhysX 5 wafer-on-fork slip/tilt, vacuum & B601-DM dynamics |
| **Phase 2b** | [MCORE-270](https://plane.raybello.com/voltpak/browse/MCORE-270/) | P2b Realtime RTX camera simulation (`PRS-OPT`, `FDR-UPC`, `cam-spare`) & `SW-ORC`/`SW-VIS` bridge |
| **Phase 3** | [MCORE-265](https://plane.raybello.com/voltpak/browse/MCORE-265/) | P3 Hard safety constraints, GPU clearance engine & CMDP |
| **Phase 4** | [MCORE-266](https://plane.raybello.com/voltpak/browse/MCORE-266/) | P4 Isaac Lab training harness, Gen 0–4 curriculum & full DR |
| **Phase 5** | [MCORE-267](https://plane.raybello.com/voltpak/browse/MCORE-267/) | P5 Model registry, generation versioning & reproducibility manifests |
| **Phase 6** | [MCORE-268](https://plane.raybello.com/voltpak/browse/MCORE-268/) | P6 Independent validation harness, 10k MC stress & C++ twin parity |
| **Phase 7** | [MCORE-269](https://plane.raybello.com/voltpak/browse/MCORE-269/) | P7 Runtime safety shield, `SW-ORC`/`SW-UI` ONNX integration & sim-to-real calibration |

## Phase 0 Verification Evidence (RBPC Baseline)

Verified natively on RBPC on 2026-12-18 (full report: `platform/software/units/orchestrator/04-build/src/isaac-rl/benchmarks/p0_rbpc_baseline.md`):

- **Hardware & OS:** Windows 11 Pro 26H2 (Build 26300), AMD Ryzen 5 2600X (6C/12T), 80 GiB RAM, NVIDIA GeForce RTX 5070 Ti (`16303 MiB`, `sm_120`), Driver `621.24`, `CUDA_VISIBLE_DEVICES=0`, `LongPathsEnabled=1`.
- **Official compatibility check (`isaacsim isaacsim.exp.compatibility_check`):** **`PASSED`** (all GPU, driver, VRAM, CPU, RAM, storage, and OS checks green).
- **1,024-env headless smoke benchmark (`Isaac-Reach-Franka-v0`, `--num_envs 1024 --headless`, seed 42):**
  - Pure vectorized simulation (`100` steps = `102,400` env-steps): `4.939 s` → **`20,731.4` env-steps/sec**.
  - End-to-end RSL-RL PPO training (`60` iterations × `24` steps/env = `1,474,560` env-steps): `97.826 s` → **`15,073.3` env-steps/sec** (steady-state `16,292` steps/sec; orientation error dropped `1.7645 → 0.3930 rad`).
  - Peak VRAM: PyTorch `42.7 MiB` allocated / `52.0 MiB` reserved; `nvidia-smi` total GPU 0 peak **`3,801 MiB` (`3.712 GiB`)** vs `< 13.0 GiB` target (`9.29 GiB` headroom).
  - Thermals & stability: peak `55.0 °C`, peak `57.0 W` / `300 W` TDP, **`0` crashes**, **`0` NaNs/Infs**.

## Phase 2 Model Decisions and Limitations ([MCORE-264](https://plane.raybello.com/voltpak/browse/MCORE-264/))

Evidence: `platform/software/units/orchestrator/04-build/src/isaac-rl/benchmarks/p2_physics_validation.md`
(generated by `scripts/verify_p2_physics.py` on RBPC; every input number traced to `file:line` in its section 6).

- **Three separate pad colliders.** WEE-P01..P03 are simulated as three convex colliders, as on the real fork. A
  single merged pad hull is not used: it lets the wafer rest between the pads and hides single-pad effects
  (seal loss on one pad, tipping about a pad line).
- **Wafer collision hull 1.0 mm, bottom at the real underside.** PhysX convex cooking flattens hulls thinner than
  its 0.7 mm plane tolerance, so a true 0.525 mm hull gets no contact and falls through the pads (measured:
  ≤ 0.70 mm fails, ≥ 0.80 mm holds). The hull is for **contact dynamics only**: it cannot hide a contact under the
  wafer, it adds 0.475 mm of false volume above it (cleared in the WIO-CAS stack and at every station overhead),
  and the **P3 GPU clearance engine must use the true 0.525 mm (0.550 mm max) wafer**.
- **μ_d = μ_s in the model.** PhysX treats a contact that creeps in the last ~10 % of the friction cone as
  sliding and applies μ_d, so with μ_d < μ_s the simulated slip onset follows μ_d (tan θ ≈ 0.87 μ_s at
  μ_d = 0.85 μ_s). With μ_d = μ_s the onset is within −0.18…+0.10° of arctan(μ_s). No PEEK/Si μ_d source exists;
  training randomises μ_d/μ_s over 0.85–1.0, the lower end being conservative (earlier slip). Slide distances
  after a slip are optimistic by up to the μ_d gap; any slip already fails ARM-INT-R03.
- **Design numbers are read, not copied.** Wafer mass (9.6 g) and thickness, pad friction (0.20 / 0.25 / 0.35,
  UNVERIFIED until the ARM-WEE coupon test), pad and slot sizes, the SW-ORC joint (60°/s) and TCP speed caps and
  the hand-off seats come from their source files at run time (`mcore_isaac_rl/sources.py`, `handoff_seats.py`).
  The RL environment therefore never allows faster joints than SW-ORC.
- **Placeholders to calibrate.** Joint accel/jerk caps, armature, joint damping, Coulomb friction and PD gains are
  UNVERIFIED placeholders with domain-randomisation ranges (P7 sim-to-real calibrates them). The pad seal-gap
  threshold (0.15 mm) and the 10 ms manifold collapse have no source yet (P6 bench test). The S5 fault delay is a
  model parameter (8 ms from `wee_calcs`), not a simulated result. A true 3-pad variant is the default, so P6
  validation needs no separate model.

## Phase 2b Step 0: Phase 1 defects ([MCORE-270](https://plane.raybello.com/voltpak/browse/MCORE-270/))

Evidence: `platform/software/units/orchestrator/04-build/src/isaac-rl/benchmarks/p2b_mechanism_stroke.md`
(`scripts/verify_mechanisms.py`: every mechanism stroked in PhysX with colliders and gravity on).

- **CUR-HOT hinge on its pin.** The twin and the USD turned the lid about the pan edge; the CAD axis is the C10 pin
  4.0 mm outboard (`cur_params.py` `HINGE_X`). `twin.yaml` gained `hinge_offset`, read by the SW-ORC validator, the
  SW-UI scene export and the USD exporter, so one number drives all three; SW-ORC transits were re-planned
  (geometry `87b42ae1a08aacc7`, 54 legs). The lid now strokes 0–85° with no contact on the pin.
- **Mechanism drives from the units' calcs.** Lid and shutter masses and actuator forces are read with `file:line`
  (`mechanism_spec.py`); a stiff, force-limited drive holds within 0.01 mm. Designed sliding fits (rods in their
  cylinders, a retracted lock pin, the CUR-HOT pan on its bracket faces) are filtered pairs; nothing else is.
- **PRS-T1S pose is the design pose.** Docked, its stylus tip is on the focal plane (placements.yaml, T1S CAD). The
  cell therefore carries a `dockState` variant (`empty` default for hand-offs, PRS-DCK-R15; `docked` for tool work).
- **Open (cross-unit):** the CTS-SPN lid arm M08 and the ARM-INT park-cradle column link3 overlap in the CAD
  (21.4 mm³, 0.87 mm deep) at every lid height, so the CTS lid cannot stroke in PhysX. Reported for Intake; analysed
  in Phase 3 Step 0 (below).

## Phase 2b: RTX cameras and the SW-ORC / SW-VIS / SW-UI bridge ([MCORE-270](https://plane.raybello.com/voltpak/browse/MCORE-270/))

Evidence: `platform/software/units/orchestrator/04-build/src/isaac-rl/benchmarks/p2b_cameras.md`.

- **Numbers from the units.** cam-scope (PRS-OPT), cam-up (FDR-UPC) optics, photon budget and poses are read from
  their design and calcs files (`camera_spec.py`, source table in the report). **cam-spare has no source in the
  repo; all its numbers are UNVERIFIED.** ICD-06 §6.4 `cam-up pixel_size_um` was TBD and is now 3.45 µm (FDR-UPC-R01, set in this phase).
- **Camera models.** cam-scope orthographic (object-side telecentric objective) lit by a disk emitter of its entrance
  pupil (coaxial bright field); cam-up a pinhole at the lens front principal plane with the FDR-UPC LED ring; a shared
  sensor model (pixel integration, Airy-core + thin-lens defocus blur from rendered depth, distortion, exposure,
  shot/read noise, 12 bits) that matches SW-VIS `synth`. RTX contributes geometry, materials and lighting; the PSF
  and depth of field are the model's Gaussian, not the lens' real PSF.
- **SW-VIS unmodified on rendered frames** through its `Camera`/`Stage` protocols: global-fiducial registration
  error ≤ 0.21 µm (limit 1.0 µm), autofocus 3σ 0.53 µm over 30 runs (limit 1 µm). cam-up resolves 0402, SOIC-8 and a
  4 × 4 mm die at 4.929 µm/px with ≤ 0.83 px dimension error on the SOIC-8 and die.
- **Live bridge.** `camera_bridge.py` renders all three cameras every loop, keeps frames on the GPU, and pushes gray8
  frames with their glass time to a SW-ORC frame hub (`mcore-orc serve --sim --isaac-cameras`), which serves PNG,
  `/ws/camera/{role}` and `/cameras/stats`; SW-UI draws the stream and measures fps and glass-to-UI latency. SW-ORC
  runs without WebSocket per-message deflate (deflating noisy frames cost ~40 ms each). Measured in the real SW-UI
  with all three streams live: cam-scope 32.0 fps / 15.4 ms, cam-up 32.0 fps / 16.0 ms, cam-spare (RGB) 30.8 fps /
  24.8 ms glass-to-UI (p50; p95 ≤ 27.7 ms) against ≥ 30 fps and < 50 ms. cam-spare is a colour overview camera lit by
  the FRM-ENC amber strips (FRM-ENC design §7).
- **TiledCamera mode** for optional vision-in-the-loop RL: 128 × 128 RGB + depth per env, 9 110 env-frames/s at
  256 envs (35.6 steps/s, 7.1 GiB VRAM) and 3 239 at 64 envs (report section 7).

## Phase 3: GPU clearance evaluator, safety invariants and CMDP ([MCORE-265](https://plane.raybello.com/voltpak/browse/MCORE-265/))

Evidence: `platform/software/units/orchestrator/04-build/src/isaac-rl/benchmarks/p3_clearance_parity.md` (generated).

- **Training aid, not a shield.** The GPU evaluator (`mcore_isaac_rl/twin_rules.py`, `gpu/clearance.py`) and the CMDP
  environment constrain and shape training only. The shield of Decision 3 is unchanged: `mcore_orc.twin` /
  `mcore_twin_native` and the hardware chain. No `isaac-rl` code path reaches the arm, and the evaluator refuses a
  twin.yaml with provisional exclusions.
- **Rules read, not copied.** Every twin rule comes from `twin.yaml` / `selfcol.py` at run time with `file:line`; the
  geometry from a live `Twin` (twin pack, refused when twin.yaml or the transits geometry hash changes). The MCORE-265
  rule list is a summary; where it differs from twin.yaml, twin.yaml wins (the report lists the rules it leaves out:
  structure ENC/DECK/ELC, cradle zone 60 mm, the self rules, the disabled docking-tool pair). σ_min ≥ 0.10 m/rad is
  ARM-INT pose acceptance (`calcs/study.py`), not a twin rule.
- **Lower bounds, 0 false negatives.** Point models carry their covering radii (link spheres at the twin's icosphere
  radius, vendor meshes as vertex + edge samples in both directions at the cradle, tool face samples ≤ 0.5 mm); the
  wafer is the true 0.550 mm part. On 500 boundary-weighted states against `mcore_twin_native`: 0 false negatives
  in every rule class, 0 rule-selection mismatches; distances within 0.54 mm where the twin is under its rule (except
  the FFU roof opening, up to 5.5 mm stricter).
- **Safety invariants with sources** (`safety_spec.py`): TCP 250 mm/s (ADR-0019, SW-ORC), Cat 1 stop 2 / 1 m/s² and
  K5 ≤ 0.5 s (ICD-09 9.5), door behaviour SF-02 / SF-11 / SF-14, shutter keep-out (twin.yaml), slip 0.5 mm (ICD-03).
  The kinetic-energy cap and the ISO 10218-1 clause are **UNVERIFIED** (no source): the KE cost is off.
- **CMDP.** Asymmetric actor-critic (actor 34: what the cell gives a deployed policy; critic 63: adds clearance
  margins, wafer slip, friction-cone use, DR parameters), bounded delta-joint actions at the SW-ORC 60°/s cap with a
  velocity filter and the TCP cap, log-barrier clearance potentials, costs for a Lagrangian learner, hard
  terminations on contact, slip > 0.5 mm, drop and interlock breach. Isaac Lab `DirectRLEnv` with the PhysX arm.
- **Windows twin build.** `mcore_twin_native` has no Windows build (Coal wheels: Linux, macOS); on RBPC it runs in WSL2.
  SW-ORC now hashes text inputs with LF line ends (a CRLF checkout sent the twin to the GLB fork).
- **Shield fix ([MCORE-271](https://plane.raybello.com/voltpak/browse/MCORE-271/), found in Phase 3):** the ARM-INT link
  point model does not enclose the vendor link meshes (up to 28.8 mm on link2), and the twin passed 15 link pairs on
  the parity states whose vendor mesh was under the rule. The shield contract is now explicit: **no link pair passes
  whose vendor mesh (minus its decimation deviation) is under the rule.** `mcore_orc.twin` and `mcore_twin_native`
  check a hull enclosing both link models and, where it is under the rule, both models (vendor alone at the cradle);
  0 such passes afterwards, Python and native identical, check_path speed unchanged, stored transits re-planned
  (SW-ORC design 8.3).

### Phase 3 Step 0: CTS-SPN lid vs the ARM-INT park cradle (resolved 2026-12-19, option A′)

The M08 contact is a symptom. The park cradle (PR #84, 2026-12-16 07:18) was designed while the front strip was empty;
layout E (ADR-0023, the same day) then gave ICD-01 §1.7 CTS zone x 440–620, y 30–330 to the coater. Neither unit's CAD
changed since. The cradle (x 530–637, y 159–296, up to 427 mm above the deck) lies inside the CTS zone (height cap
210) and the FDR zone corner (cap 150); ICD-01 has no cradle allocation. Static overlaps measured on the exports:
base plates M01/P07 45,785 mm³, EBR bottle 1,632, lock bracket 864, lock 746, lid cylinder 732, tray 728 + 606 + 547,
exhaust stub 304, lid arm M08 21.4 mm³ (the only moving pair). Every fix needs an ICD-01 allocation, so the options
(A, recommended: keep the park pose and re-route the link3 support outboard of the coater; B: move the cradle and
re-search the park pose; C: redesign the coater's −X end; D: move CTS-SPN, not viable) went to the owner on
2026-12-19. The twin path check, the mechanism stroke and Test C are re-run with the chosen fix.

**Resolution (owner, 2026-12-19): option A′**, one outboard column with two cantilevers (B would have changed
FDR-TRY). ARM-INT ([MCORE-240](https://plane.raybello.com/voltpak/browse/MCORE-240/)) keeps the park pose and seats; a
1 × 1/8 in 6061 tube column at deck (618, 346), outside the CTS zone, carries the heads on Carvera cantilevers above
the CTS (210) and FDR (150) caps, P10 43 mm under the link3 head on a post so link2 clears it on the FDR picks. The
first spot (626, 312) failed the rack check (the fork in RCK slot 5 carried within 0 mm of the column) and (600, 345)
put the column block 2 mm under link2 on CUR-HOT. Result: 0 mm³ with every unit (CTS lid at 0–55 mm), the CTS lid
strokes 99.999 % in PhysX, 32/32 SW-ORC plans, transits re-planned, every support margin ≥ 2 (smallest × 2.4, the
tie-rod). ICD-01 records the envelope as a named exception (PGM-REQ). Details: ARM-INT design §6.2 "Step 0".

## Amendment 2026-12-20: Phase 4, speed-only policy and the classic timing baseline ([MCORE-266](https://plane.raybello.com/voltpak/browse/MCORE-266/))

**Owner decision (2026-12-20, through the coordinator):** from Gen 3 on, the policy has **no position residual**.
- The arm follows the planned, twin-checked reference path exactly (`Cell.plan_transit`, proven by the native interval
  proof). The policy outputs only the timing along that path (its speed along the reference).
- Gen 0-2 keep their position residual. Their results are reproduced with `Generation.residual = True`; removing that
  code path would break reproducing them, so it stays.

**Why.** The residual's margin gate bounded the position offset by the reference's margin. That is a bound at the
sampled profile points only (every 1.5 deg), not between them.
- Counterexample: on recipe-0018 the exact static margin drops from 3.4 to 2.2 mm within 0.2 deg. At refine 100 mm the
  check on model distances fails on 7 episodes, worst -0.91 mm.
- The Gen 1 and Gen 2 safety results rest on the native grading with the interval proof, not on the gate.
- With the gate's measured margins it was also active on 100 % of steps in every variant:
- the first gaps, the exact gaps ([MCORE-274](https://plane.raybello.com/voltpak/browse/MCORE-274/)), refine 100 mm,
  and the per-pair self bound;
- the largest offset was 0.38 deg.

An inactive gate needs about 94 mm of margin, and the cell's static clearance along the references has a median of
about 36 mm. The cycle did not move: 4.82 s against 4.75 s at zero offset. The position residual adds risk and review
cost for no cycle gain.

**The classic baseline.** Gen 4 must be at least as fast as a classic time-optimal path parameterization of the same
references under the same limits:
- the method: TOPP-RA (Pham & Pham 2018) in `mcore_isaac_rl.topp`;
- the solver: `scripts/p4_baseline.py`;
- the playback: `p4_eval.py --baseline`, with the same drive and native grading.

| Limit | Value | Source |
|---|---|---|
| joint speed | 60 deg/s (Chebyshev arc) | SW-ORC `devices/arm.py` `JOINT_SPEED_DEG_S` |
| path / joint acceleration | 2 rad/s² | the drive (`TransitConfig.path_decel_rad_s2`) |
| corner velocity jump | 0.10 rad/s | the drive (`TransitConfig.corner_dv_rad_s`) |
| TCP speed | 0.95 × the twin's TCP cap | the drive's step scaling |
| joint torque | B601-DM URDF limits / 1.15 | inverse dynamics with PhysX's M, Coriolis and gravity; 1.15 covers the Gen 3 / 4 model-error and payload DR |
| wafer no-slip | friction cone at μ_s 0.12 with the vacuum force at the largest wafer mass | `p4_spec.dr_ranges`, `wafer_physics.VacuumSpec` |
| paddle tilt | 30 deg | geometric; holds on the reference |

The 50 ms policy step checked corner speeds only at the step's start, so a step could cross a corner up to about 3 ×
faster than the 0.10 rad/s limit. For Gen 3 / 4 and the baseline playback, the corner speed now holds for every step
that crosses a waypoint (`TransitConfig.strict_corners`), so the two are compared under identical semantics.

**Gen 4 gate (added):**
- the mean cycle on the held-out legs is at least as fast as the baseline's PhysX playback on the same legs;
- 0 red, 0 drop, and slip within the limit under DR.

If the policy does not beat the baseline, that is reported, the runtime uses the baseline, and Isaac Sim stays the
test tool.

**Minimum speed (coordinator 2026-12-21).**
- **What the policy may change:** only the speed along the reference, now with a floor of 0.05 x the joint cap
  (3 deg/s) until the end of the leg. The floor is applied before every limit, so it never changes one.
- **Why:** a Gen 4 policy stalled at rest on one leg (its previous-speed observation at 0 reinforced zero speed).
- **Success rate:** the gated rate excludes injected vacuum-loss episodes. Each must show the safe stop with no red;
  the raw rate is reported beside the gated one.

**Vacuum loss: a safe stop on the path (coordinator 2026-12-21).** After a detected loss (50 ms, ARM-WEE-R03) the arm
decelerates along the reference and holds. The deceleration is at most 2 rad/s² and limits the TCP to μ_min·g; there is
no off-path motion (`TransitConfig.residual = False`). The same response applies to the baseline.

These are the unmitigated case: the vacuum force vanishes at the loss. The owner treats vacuum loss as a failure mode to
prevent with a more robust vacuum supply (a separate change); the fork is not redesigned. The Gen 2 policy's off-path
recovery failed: 0/63 inside the vacuum envelope kept the slip within 0.25 mm, and 8 ended in a native collision. Recovery off the path is SW-ORC planner work (design Q17). The paddle spends 54-85 % of wafer
transit time above the friction angle, under an unmitigated loss. The SAF-HAZ FMEA has no row for the wafer
leaving the paddle in transit.

**The GPU success flag (coordinator 2026-12-21).**
- A GPU episode counts as a success only with no twin violation, red, drop or slip failure at any step.
- It must also have a GPU margin of at least 1 mm; under that margin the native grade decides.
- The earlier at-goal flag over-stated Gen 3 / 4: 98.5-99.0 % became 85.3-86.8 %, policy and control alike. Old and
  new values: `isaac-rl/runs/p4/success_rereport.md`.

**Drive mode (c), the default (coordinator 2026-12-21; bench confirmation MCORE-273).**
- **What:** the drive's integral is on at every speed, with a 0.5/s leak and the anti-windup clamp, plus an online
  per-joint scale on the gravity feedforward learned from the integral at rest or slow.
- **Where:** the default in the simulation (speed-only generations, the TOPP-RA baseline) and in the SW-ORC drive-mode
  spec.
- **Effect:**
  - under the Phase 4 DR (feedforward +-15 %, stated with it), the largest executed-vs-reference displacement fell
    from 10.8 to 2.4 mm over 7 DR runs;
  - no anti-windup saturation, and a lower settle overshoot (p99 2.5 -> 1.7 mm);
  - GPU success on Gen 3 rose from 85.6 to 94.1 %.
- **Hand-off slow zones** (<= 100 mm/s after a lead-in rest at the zone entry) keep their own, smaller D (<= 0.7 mm).

**The clearance rules apply to the executed arm (owner decision 2026-12-21; SW-ORC design 8.3 and Q18).**
- **The rule.**
  - The ICD-03 / ICD-10 / design 8.3 clearances hold for the arm as it moves.
  - The SW-ORC planner keeps the commanded path at rule + 0.5 mm + D(body, speed class), and the relative D for self
    pairs.
  - D is the measured largest executed-vs-reference displacement under the Phase 4 DR (not the sum of per-joint
    maxima, which stays as a documented upper bound).
- **Policy and baseline.** The speed-only policy and the TOPP-RA baseline follow these references, so both inherit
  the margin; the policy contract is unchanged.
- **Tracking assumption.**
  - D is a simulation number: the PhysX drive model with the feedforward model error +-15 %, payload +-10 %.
  - The error is gravity sag and does not fall with speed. With the settle integral kept on during slow motion it falls
    to a fraction (SW-ORC Q18).
  - The measured B601-DM drive (MCORE-273) must replace it before the margin is final.
- **No training until the owner has decided the re-plan table** (unplannable legs, slow zones). Generator:
  `twin-native/bench/replan_report.py`.

**The seat-contact excuse is the wafer's (coordinator 2026-12-22).** The twin excused a fork (neck, tines) contact on
seat faces like the wafer's, so the fork could pass 0.97 mm into the CUR-HOT M02 tine channels.
- Now only the wafer keeps that excuse at every station.
- The fork is excused only on fork-seat faces: its own rack cradle (ARM-RCK slot 5) and a wafer modelled in a station's
  CAD (PRS-CHK).
- Against any other seat part the fork has rule 0, and so 0 + 0.5 + D_slow in plan mode.
- This holds in the Python twin and the native checker, with parity tests. The GPU evaluator checks transits only and
  has no seat excuse.
- Details: SW-ORC design 8.3.

**Twin distances are lower bounds; the vendor mesh is the nominal part (coordinator 2026-12-22).**
- Every distance the twin reports is a lower bound of the exact one.
  - Far-field bound rows now subtract the tessellation deviations.
  - Link deviations are rigorous one-sided Hausdorff bounds, not sampled maxima.
  - Exact link distances below 30 mm are re-measured on the full-resolution vendor mesh.
  - Plan mode refines a link pair's hull bound before it counts as a miss.
- The vendor B601-DM collision mesh is taken as the nominal part. The arm's manufacturing tolerance belongs to the
  tracking (D) and repeatability (ICD-03 ±0.2 mm) terms, not to the geometry.
- Details: SW-ORC design 8.3.

**Near self pairs are contact only (coordinator 2026-12-22).**
- Links i and i+2 are joined through one joint, and the joint limits keep them apart, not clearance. Their closest
  approach is structural, set by the two joints between them.
- So they keep rule 0 with no plan margin and no D. The ≥ 10° joint-limit guard holds them, against a measured
  tracking error of ≤ 0.18° per joint.
- Every other self pair keeps rule + 0.5 + D, and the planner now applies the same per-pair need.
- They are proven by a static certificate, not the interval proof (coordinator 2026-12-23). Over each pair's
  guarded 2-D joint box, branch and bound on the full vendor meshes certifies a minimum > 0. Lowest is link4–link6:
  ≥ 0.75 mm certified, 1.50 mm sampled. The proof refuses a leg on a near pair only if the certificate is stale or
  not positive, or if the leg leaves the guarded box.
- The whole-path check measures a short self pair at its need: its exact distance decides, not the hull bound that
  cleared the plain rule. This is a measurement fix, not a rule.
- A link-to-structure pair is refined per sample at that sample's own rule, so the seated fit at park is not a miss
  of the approach floor (measurement fix).
- Details: SW-ORC design 8.3.

## Phase 6 carry-forward

- **Worst-case friction:** training uses μ_d = μ_s (Phase 2), and PhysX's slip onset follows μ_d. The Phase 6
  validation harness ([MCORE-268](https://plane.raybello.com/voltpak/browse/MCORE-268/)) must also run
  **μ_d = 0.85 μ_s** (the lower end of the training randomisation: earliest slip, tan θ ≈ 0.87 μ_s) on every
  wafer-carrying policy and report the slip margin there, not only at μ_d = μ_s.
- The CTS-SPN / ARM-INT clash above (Phase 3 Step 0) is resolved (option A′); Phase 6 may stroke the CTS lid in the loop.
- Phase 6 parity must include the vendor-mesh gap of the twin's point model (Phase 3 finding) once its fix is decided.

## Consequences

- **Positive:** Unlocks GPU-parallel wafer contact physics, RTX camera simulation for `SW-VIS`, and >15k env-steps/sec RL policy training on existing local hardware (RBPC) with zero cloud GPU cost and zero impact on cell PC (`N100`) runtime dependencies (only lightweight ONNX inference + existing `mcore_twin_native` shield will deploy to the cell PC in Phase 6).
- **Risk & Mitigations:**
  - *Sim-to-real gap / policy misbehaviour:* Bounded by the hard `mcore_twin_native` shield invariant, deterministic RRT fallback, and hardware safety chain (`ELC-PWR`/`SAF-HAZ`).
  - *Windows Python dependency drift:* Mitigated by `scripts/setup_rbpc.ps1`, pinned `requirements-lock.txt` (`isaacsim==5.1.0`, Isaac Lab `v2.3.2`, `torch==2.7.0+cu128`, `tensordict==0.8.3`, `setuptools<81`, `packaging==23.0`), and keeping the venv outside git (`C:\venvs\mcore-isaac`).
  - *CPU dispatch ceiling on RBPC:* Ryzen 5 2600X caps GPU utilization at `42%` on simple reach tasks at 1,024 envs, leaving ample GPU compute and VRAM headroom (`> 9 GiB`) for heavier PhysX contact meshes and RTX cameras in Phases 2–5.
- **Cost delta:** **$0** (runs on owner's existing RBPC workstation; Isaac Sim and Isaac Lab are free to use under NVIDIA Omniverse / BSD-3-Clause licenses).
