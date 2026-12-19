# MCore `SW-ORC` · Isaac Sim & Isaac Lab RL Arm Motion (`isaac-rl`)

Plane: [MCORE-262](https://plane.raybello.com/voltpak/browse/MCORE-262/) (Phase 0),
[MCORE-263](https://plane.raybello.com/voltpak/browse/MCORE-263/) (Phase 1),
[MCORE-264](https://plane.raybello.com/voltpak/browse/MCORE-264/) (Phase 2),
[MCORE-270](https://plane.raybello.com/voltpak/browse/MCORE-270/) (Phase 2b) ·
Epic: [MCORE-261](https://plane.raybello.com/voltpak/browse/MCORE-261/) ·
Decision: [ADR-0025](../../../../../../00-program/decisions/ADR-0025-isaac-sim-rl-arm-motion.md)

This package hosts MCore's reproducible NVIDIA Isaac Sim 5.1.0 + Isaac Lab `v2.3.2` workstation setup,
deterministic CAD-to-USD pipeline (`mcore_cell.usd`, `arm_b601dm.usd`, `arm_wee_fork.usd`,
`wafer_100mm.usd`, `prs_tools.usd`), 100-pose FK & articulated mechanism parity verification,
Phase 2 PhysX 5 TGS wafer-on-fork slip/tilt physics, dual-regime vacuum retention, and `reBot B601-DM`
actuator dynamics, Phase 2b RTX cameras (`cam-scope` PRS-OPT, `cam-up` FDR-UPC, `cam-spare`) with SW-VIS on
rendered frames and a live camera bridge into SW-ORC and SW-UI, plus (in Phases 3–7) CMDP RL arm motion training.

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

### How to run (RBPC)

```powershell
$env:CUDA_VISIBLE_DEVICES = "0"
$env:OMNI_KIT_ACCEPT_EULA = "YES"

# 0. (Re)build the USD assets first if mcore_cell.usd / wafer_100mm.usd are missing or stale (Phase 1 step 1)

# 1. Tests A (tilt-slide), B (lateral acceleration + vacuum fault), C (every wafer hand-off seat), the hull
#    ablation and the slip-onset study; writes benchmarks/p2_physics_validation.{json,md} and
#    img/p2_tilt_slip_validation.png (about 3 min on the RTX 5070 Ti)
C:\venvs\mcore-isaac\Scripts\python.exe `
  platform\software\units\orchestrator\04-build\src\isaac-rl\scripts\verify_p2_physics.py

#    Rebuild only the Markdown report and the plot from an existing JSON (no simulation):
C:\venvs\mcore-isaac\Scripts\python.exe `
  platform\software\units\orchestrator\04-build\src\isaac-rl\scripts\verify_p2_physics.py --render-only

# 2. RTX close-up: drops wafer_100mm.usd onto arm_wee_fork.usd, lets PhysX settle it, renders the settled pose
C:\venvs\mcore-isaac\Scripts\python.exe `
  platform\software\units\orchestrator\04-build\src\isaac-rl\scripts\render_p2_contact.py
```

### Model and why

* **Solver:** PhysX 5 TGS, GPU dynamics, `physics_dt = 1/480 s` for validation (`1/240 s` training default),
  32 / 4 position / velocity iterations, CCD and stabilization on, `cfm_scale = 0`. Contact material: friction and
  restitution combine `min`, restitution 0, patch friction with 2 mm torsional radius, contact offset 0.5 mm.
* **Pads:** the three ESD-PEEK pads WEE-P01..P03 are **three separate convex colliders**, as on the real fork
  (geometry from the ARM-WEE CAD via `fork_cache.npz`). A merged pad hull is kept only as the first-draft
  comparison in the report; it lets the wafer rest between the pads and hides single-pad effects.
* **Wafer collider: 1.0 mm hull, bottom face at the real underside, grown upward.** PhysX convex cooking flattens
  hulls thinner than its 0.7 mm plane tolerance, so the real 0.525 mm hull gets no contact and falls through the
  pads (measured: ≤ 0.70 mm fails, ≥ 0.80 mm holds). Visual mesh, mass and inertia stay those of the real wafer.
  **Limits:** the hull is for contact dynamics only. It cannot hide a contact under the wafer, but adds 0.475 mm of
  false volume above it; the WIO-CAS stack and every station overhead still clear it (report section 1.2 and
  Test C). **The P3 clearance engine must use the true 0.525 mm (0.550 max) wafer, never this hull.**
* **Friction:** μ_s from `wee_params.MU_PEEK_SI` (0.20 / 0.25 / 0.35, UNVERIFIED there until the ARM-WEE coupon
  test). **μ_d = μ_s** in the model: PhysX switches a creeping contact to μ_d before the wafer really slips, so
  with μ_d < μ_s the simulated onset follows μ_d (measured in the report's slip-onset study). Training randomises
  μ_d/μ_s over 0.85–1.0 (lower end = earlier, conservative slip).
* **Vacuum:** clamp ΔP × A_eff = 50 kPa × 31.8 mm² = 1.59 N (ARM-WEE-R03, `wee_calcs`), applied at the pad
  centroid; randomisation 0.70 N (slot-only area, 50 kPa) to 2.07 N (65 kPa). The S5 fault delay (8 ms) is a
  **model parameter** taken from `wee_calcs` (7.96 ms), not a simulated result. Seal-gap threshold 0.15 mm and the
  10 ms manifold collapse have **no source** yet (placeholders until the P6 bench test).
* **Arm:** effort limits verbatim from the URDF; joint velocity cap **60°/s read from SW-ORC
  `mcore_orc/devices/arm.py`** (one shared value, so the RL env never moves faster than the orchestrator); TCP
  classes 250 / 20 / 5 mm/s from SW-ORC `SPEED_MM_S`; with a wafer ≤ 1.0 m/s², ≤ 10 m/s³ (ARM-INT design.md R03
  row). Joint accel/jerk caps, armature, damping, Coulomb friction and PD gains are **UNVERIFIED placeholders**
  with domain-randomisation ranges (`ACTUATOR_DR_SCALE_RANGES`); P7 sim-to-real calibrates them.
* **Where numbers come from:** design numbers owned by other units (wafer mass, thickness, pad friction, pad and
  slot sizes, SW-ORC caps, hand-off seats) are read from their source files at run time by
  `mcore_isaac_rl/sources.py` and `handoff_seats.py`, not copied. The report's section 6 lists every input with its
  `file:line` and says `NO SOURCE` where the repo has none.
* **Test C seats** come from `00-program/layout/placements.yaml` `handoffs:` (WIO-CAS slots 1–5, WIO-PAL, CTS-SPN,
  WET-BNC, CUR-HOT, PRS-CHK), so a new hand-off station is tested without editing the script. For the PRS-CHK seat
  the dock is EMPTY (`dockState` variant, PRS-DCK-R15). Since MCORE-270 Step 0 every lid is open **with colliders
  on** (the CUR-HOT lid now turns about its hinge pin).

Phase 2 verification evidence:
- [benchmarks/p2_physics_validation.md](benchmarks/p2_physics_validation.md) & [benchmarks/p2_physics_validation.json](benchmarks/p2_physics_validation.json)
- [img/p2_tilt_slip_validation.png](img/p2_tilt_slip_validation.png) & [img/p2_wafer_fork_contact.png](img/p2_wafer_fork_contact.png)

## Phase 2b Step 0 · Phase 1 defects fixed (`MCORE-270`)

Found in Phase 2, fixed at their source, re-verified in PhysX with **colliders and gravity on**:

| Defect | Root cause | Fix | Measured after |
|---|---|---|---|
| CUR-HOT lid drives into fixed parts at its 85° stop, joint diverges | hinge axis put on the lid pan edge (x 940) in both the SW-ORC twin and the USD; the CAD axis is the C10 pin 4.0 mm outboard (`cur_params.py` `HINGE_X = LID_HALF + 4.0`) | `twin.yaml` `hinge_offset: 4.0`, read by `validator.hinge_x`, `export.articulations` (SW-UI) and `export_isaac_usd.py`; SW-ORC transits re-planned (geometry `87b42ae1a08aacc7`); pan/bracket knuckle faces filtered as a designed fit | 0→85→0° full stroke, 0 contacts with the pin, hold 0.000 mm; twin: pin clearance ≥ 1.9 mm over the stroke (`tests/test_lid_hinge.py`); was −7.9 mm into the pin |
| WET-BNC lid sags | every lid had a placeholder 0.35 kg mover on a 1000 N/m drive (7.2 N lid → 7.2 mm) and the lock pin / guided-cylinder bodies were solid colliders around the moving rods | `mcore_isaac_rl/mechanism_spec.py`: mass and actuator force read from each unit's calcs (`file:line`), stiff force-limited drive (full force at 0.02 mm), designed sliding fits (rod in cylinder, retracted lock pin) filtered | hold 0.0045 mm open (limit 0.05), full 65 mm stroke, 0 mm penetration; was 3.43 mm sag, 94.7 % stroke, 3.87 mm into the lock pin |
| PRS-T1S drawn docked with its stylus at the wafer-top plane | **not a pose error**: placements.yaml (Tt = dock frame) and the T1S CAD (Tt origin = stylus tip on the focal plane) put the docked tip on H_w by design; the default cell also drew a wafer at focus | `dockState` USD variant on `/World/Units/PRS_T1S` (`docked` = design pose, `empty` = hand-off ready, default `empty`, `export_isaac_usd.py --dock-state`) | Test C PRS-CHK seat PASS with the variant |
| `tools/gate_check.py` reported every unit unregistered on Windows | compared `str(Path)` (backslashes) with POSIX registry paths; cp1252 decode crash behind it | `as_posix()`, UTF-8 reads/writes; `tools/tests/test_gate_check_paths.py` in CI | 39 units, 0 violations on Windows and Linux |

```powershell
# Dynamic stroke of all 4 mechanisms (PhysX, colliders + gravity on) -> benchmarks/p2b_mechanism_stroke.{json,md}
C:\venvs\mcore-isaac\Scripts\python.exe platform\software\units\orchestrator\04-build\src\isaac-rl\scripts\verify_mechanisms.py
```

Re-run results: Phase 1 FK parity 100/100 (max 0.000847 mm) and mechanism parity 4/4 (CUR-HOT 0.000035 mm against
the corrected twin pivot); Phase 2 OVERALL PASS, Test C 10/10 seats with every lid open and colliding.
**Still failing: CTS-SPN lid** (0 % stroke) — its M08 lid arm and the ARM-INT park-cradle column link3 overlap in the
CAD (21.4 mm³, up to 0.87 mm deep, at every lid height). Cross-unit, reported for Intake, not changed here; with that
column removed as a diagnostic the CTS lid strokes 99.999 % with 0.0003 mm hold error.

![Before/after: CUR-HOT hinge at 85° and all four mechanism strokes](img/p2b_step0_lids_before_after.png)
![CUR-HOT lid stroking 0-85-0° with colliders on](img/p2b_step0_cur_hot_lid_stroke.gif)

## Phase 2b · Realtime RTX cameras and the SW-ORC / SW-VIS / SW-UI bridge (`MCORE-270`)

### How to run (RBPC)

```powershell
$env:CUDA_VISIBLE_DEVICES = "0"; $env:OMNI_KIT_ACCEPT_EULA = "YES"
$I = "platform\software\units\orchestrator\04-build\src\isaac-rl\scripts"
# 0. USD assets as in Phase 1 step 1 (export_isaac_usd.py)
# 1. SW-VIS on rendered cam-scope frames: calibration, 4-fiducial registration, 30 autofocus runs (~30 min)
C:\venvs\mcore-isaac\Scripts\python.exe $I\verify_p2b_cameras.py --phase scope
# 2. cam-up: 0402, SOIC-8, 4 x 4 mm die at the FDR-UPC inspection plane (~2 min)
C:\venvs\mcore-isaac\Scripts\python.exe $I\verify_p2b_cameras.py --phase up
# 3. full-sensor sample frames of all three cameras into img/
C:\venvs\mcore-isaac\Scripts\python.exe $I\verify_p2b_cameras.py --phase frames
# 4. live stream: start SW-ORC with the frame hub (Linux / WSL / cell PC), then the bridge on RBPC
#    mcore-orc serve --sim --isaac-cameras 0.0.0.0:5571 --ui-dir <operator-ui app out/>
C:\venvs\mcore-isaac\Scripts\python.exe $I\camera_bridge.py --hub 127.0.0.1:5571 --seconds 600
#    renderer alone (no SW-ORC): --no-send ; GIF clips of each stream into img/: --record-gif
#    browser measurement (SW-UI app dir): node scripts/measure-camera-stream.ts http://localhost:8000 op <pw> 20 out.json
# 5. Isaac Lab TiledCamera mode: 128 x 128 RGB + depth, 64 / 128 / 256 envs
C:\venvs\mcore-isaac\Scripts\python.exe $I\bench_tiled_camera.py --num_envs 64 128 256
```

### Camera models and why

* **Every optical number is read from its source file** (`mcore_isaac_rl/camera_spec.py`, `cam_targets.py`); the
  report's section 3 lists each with `file:line`. cam-scope: PRS-OPT design.md (IMX250 2448 × 2048, 3.45 µm, M 10,
  NA 0.28, WD 34.0, 590 nm, DOF 8.8 µm) and optics_results.md (70 % full well, 60 % scribe contrast, pupil Ø11.2);
  cam-up: FDR-UPC `upc_params.py` and design.md (IMX296 1456 × 1088, M 0.700 → 4.929 µm/px, f/8, WD 42.0, DOF ±0.19
  mm, < 0.1 % distortion, 590 nm ring). **cam-spare has no part number, mount or optics in the repo: every number is
  UNVERIFIED** (1280 × 720, 30 fps, wide-angle pinhole in the front-right top corner of FRM-ENC). The Plane scope
  numbers all match the repo; ICD-06 §6.4 `cam-up pixel_size_um` (was TBD) is now 3.45 µm from FDR-UPC-R01
  (ICD-06 change log 2026-12-19).
* **cam-scope is orthographic** (the Mitutoyo 10× is object-side telecentric), its light is a disk emitter of the
  objective's entrance pupil facing the wafer (coaxial Köhler bright field: the specular Au reflects the pupil into the
  camera; an overhead light is shadowed by the objective and gives a black frame). **cam-up is a pinhole** at the
  lens front principal plane, image distance f (1 + M); bright field = 20 LEDs on the LED PCB ring (upc_params); the
  20° dark-field ring is not modelled. **cam-spare is an RGB overview camera**: RTX's tone-mapped colour with auto
  exposure plus shot/read noise per channel (`apply_rgb`), lit by the FRM-ENC amber 590 nm LED strips on the front and
  back top rails (FRM-ENC design §7, `enc_params.LEDS`; intensity UNVERIFIED) and by room light through the glazing
  (RTX real-time does not transmit light through the panels, so they are hidden as in the Phase 1 renders).
* **Sensor model** (`sensor_model.py`, NumPy for verification, the same code on torch/GPU in the bridge): render
  supersampled → box (pixel area) → Gaussian blur σ² = (0.21 λ/NA)² + (thin-lens defocus radius / 2)², defocus from the
  rendered depth → radial distortion → exposure (bright reference at 70 % full well) → shot + read noise → 12 bits.
  It is the physics of SW-VIS `synth`, so SW-VIS sees RTX frames and its own simulator under one model.
  **Limits:** RTX renders geometric optics: diffraction and defocus are this Gaussian, not the optics' real PSF, so
  autofocus tests SW-VIS's sweep and peak fit on RTX content, not the lens. RTX real-time area-light sampling leaves
  ≈ 1.4 % low-frequency mottle on the Au film (60 % scribe contrast). Materials are grey reflectances at 590 nm (Au 0.9
  from the photon budget; scribe 0.36; tin, epoxy, ceramic, ground Si have no repo source).
* **SW-VIS runs unmodified** (`04-build/src`, imported from source in the Isaac venv): `camera_rig.py` gives it an
  `IsaacCamera` and an `IsaacStage` (moves the wafer carriage like PRS-CXY with its 1.67 µm repeat and 50 nm encoder
  noise; stage axes from the PRS frame). The wafer is placed with a known 37 / −21 µm, 0.20° error (ground truth).

### Results (`benchmarks/p2b_cameras.md`)

| Exit criterion | Measured on RBPC | Limit | Status |
|---|---|---|---|
| SW-VIS fiducial registration on rendered cam-scope frames | per fiducial 0.014 / 0.207 / 0.061 / 0.055 µm, **max 0.207 µm**; fit dθ −0.12 µrad, residual 0.083 µm rms | ≤ 1.0 µm | PASS |
| SW-VIS autofocus on rendered frames (30 runs, ±30 µm starts) | mean −0.097 µm, **3σ 0.528 µm** | ≤ 1 µm (SW-VIS-R04) | PASS (time not representative: render-bound) |
| cam-up resolves 0402 / SOIC-8 / 4 × 4 mm die at 4.929 µm/px | die edge 3.9988 mm (−0.24 px); SOIC-8 8/8 leads, pitch 1.2673 (−0.55 px), span 5.9959 (−0.83 px); 0402 length 1.0008 (+0.16 px); all with Rayleigh dip ≥ 0.63 | resolved | PASS |
| Isaac Lab TiledCamera mode, 128 × 128 RGB + depth | 64 envs: 19.76 ms/step (50.6 steps/s), 3 239 env-frames/s, 6 355 MiB; 256 envs: 28.1 ms/step (35.6 steps/s), 9 110 env-frames/s, 7 302 MiB | < 10 GiB VRAM | runs (throughput mode) |
| Live streams ≥ 30 fps, < 50 ms glass-to-UI, in the real SW-UI (GPU Chromium) | cam-scope **32.0 fps, 15.4 / 17.1 ms** (p50 / p95); cam-up **32.0 fps, 16.0 / 17.5 ms**; cam-spare (RGB) **30.8 fps, 24.8 / 27.7 ms**; bridge 33.4 fps per stream, all three at once | ≥ 30 fps, < 50 ms | PASS |

Images (generated from the sim):

![cam-scope frame](img/p2b_cam_scope_frame.png)
![cam-up SOIC-8](img/p2b_cam_up_soic8.png)
![cam-spare frame](img/p2b_cam_spare_frame.png)
![cam-scope live](img/p2b_cam_scope_live.gif) ![cam-up live](img/p2b_cam_up_live.gif) ![cam-spare live](img/p2b_cam_spare_live.gif)
![SW-UI showing the live cam-scope stream](img/p2b_sw_ui_live_cam_scope.png)
![SW-UI showing the live cam-spare stream (RGB)](img/p2b_sw_ui_live_cam_spare.png)

Stream notes: frames stay on the GPU (CUDA annotators → torch sensor model) and only stream-size frames are copied
(cam-scope rendered at 2× its 612 × 512 stream, cam-up 2× its 728 × 544, cam-spare at 640 × 360). SW-ORC runs
without WebSocket per-message deflate (deflate cost ~40 ms per noisy frame). Measured with SW-ORC in WSL on the same
host; a browser without GPU (headless shell, software WebGL for the 3D twin) cannot keep up and is not representative.

### Carried forward to Phase 6

Training uses μ_d = μ_s (Phase 2). The **Phase 6 validation plan must include the worst case μ_d = 0.85 μ_s**
(earliest slip in PhysX, ADR-0025 "Phase 6 carry-forward").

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
│   ├── handoff_seats.py                 # P2 Test C seat list from placements.yaml `handoffs:`
│   ├── physics_spec.py                  # P2 PhysX 5 TGS solver, contact material, wafer hull & validator
│   ├── sources.py                       # Reads design numbers from their source files with file:line refs
│   ├── wafer_physics.py                 # Dual-regime vacuum retention & non-inertial friction-cone model
│   ├── mechanism_spec.py                # P2b lid/shutter masses, actuators, drive gains, designed fits, stroke check
│   ├── camera_spec.py                   # P2b ICD-06 cameras: every optical number from its source, poses, Plane check
│   ├── sensor_model.py                  # P2b optics blur, distortion, exposure, shot/read noise, ADC (numpy + torch)
│   ├── cam_targets.py                   # P2b fiducial/part targets, registration truth, cam-up part measurement
│   └── frame_wire.py                    # P2b camera frame wire format shared with SW-ORC
├── scripts/
│   ├── setup_rbpc.ps1                   # Idempotent native Windows 11 RBPC provisioning script
│   ├── smoke_bench.py                   # Phase 0 headless 1,024-env Isaac Lab + RSL-RL benchmark
│   ├── export_isaac_usd.py              # Phase 1 deterministic CAD-to-USD builder (5 USD assets)
│   ├── verify_fk_parity.py              # Phase 1 100-pose FK & 4-mechanism PhysX parity check
│   ├── render_p1_views.py               # Phase 1 Isaac Sim RTX verification PNG renderer
│   ├── verify_p2_physics.py             # Phase 2 PhysX 5 validation suite (Tests A, B, C + plots)
│   ├── render_p2_contact.py             # Phase 2 Isaac Sim RTX wafer-on-fork pad contact renderer
│   ├── verify_mechanisms.py             # P2b Step 0 dynamic stroke of the 4 mechanisms (colliders + gravity on)
│   ├── render_p2b_lids.py               # P2b Step 0 before/after lid renders, stroke plots and GIF
│   ├── camera_rig.py                    # P2b RTX camera prims, targets, SW-VIS IsaacCamera / IsaacStage adapters
│   ├── verify_p2b_cameras.py            # P2b SW-VIS registration + autofocus, cam-up parts, sample frames, report
│   ├── camera_bridge.py                 # P2b realtime 3-camera stream to the SW-ORC frame hub (GPU sensor model)
│   └── bench_tiled_camera.py            # P2b Isaac Lab TiledCamera 128 x 128 throughput at 64-256 envs
├── benchmarks/
│   ├── p0_rbpc_baseline.{json,md}       # Phase 0 RBPC telemetry & compatibility baseline
│   ├── p1_usd_manifest.json             # Phase 1 USD build manifest + drift hashes
│   ├── p1_fk_parity.{json,md}           # Phase 1 100/100 FK & 4/4 mechanism parity evidence
│   ├── p2_physics_validation.{json,md}  # Phase 2 PhysX 5 Tests A, B, C validation evidence
│   ├── p2b_mechanism_stroke.{json,md}   # P2b Step 0 dynamic mechanism stroke
│   ├── p2b_cameras.{json,md}            # P2b camera verification, sources, Plane-vs-repo, stream
│   ├── p2b_stream{,_ui}.json            # P2b bridge loop timing and SW-UI fps / latency
│   └── p2b_tiled_camera.json            # P2b TiledCamera throughput
├── img/
│   ├── p1_cell_iso_closed.png           # Isometric USD cell render (lids/shutter closed)
│   ├── p1_cell_iso_open_lids.png        # Isometric USD cell render (all 4 mechanisms open)
│   ├── p1_arm_wee_closeup.png           # Close-up of B601-DM wrist, ARM-ATC, ARM-WEE & wafer
│   ├── p2_tilt_slip_validation.png      # Phase 2 Test A tilt-slip & Test B lateral impulse/fault plots
│   └── p2_wafer_fork_contact.png        # Phase 2 RTX closeup of 100 mm Si wafer on 3 ESD-PEEK pads
└── tests/
    ├── test_manifest_and_config.py      # GPU-free CI tests for config, roadmap & P0 telemetry
    ├── test_cell_spec_and_parity.py     # GPU-free CI tests for 30-unit spec, FK ref & P1 parity
    ├── test_physics_and_wafer.py        # GPU-free CI tests for P2 PhysX spec, wafer & actuator models
    ├── test_sources_and_seats.py        # GPU-free CI tests for source tracing, hand-off seats & hull clearances
    ├── test_mechanism_spec.py           # GPU-free CI tests for the P2b mechanism model and stroke evaluator
    └── test_cameras.py                  # GPU-free CI tests for camera specs, sensor model, targets, wire format
```
