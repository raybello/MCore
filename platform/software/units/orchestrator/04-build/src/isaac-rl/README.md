# MCore `SW-ORC` · Isaac Sim & Isaac Lab RL Arm Motion (`isaac-rl`)

Plane: [MCORE-262](https://plane.raybello.com/voltpak/browse/MCORE-262/) (Phase 0),
[MCORE-263](https://plane.raybello.com/voltpak/browse/MCORE-263/) (Phase 1),
[MCORE-264](https://plane.raybello.com/voltpak/browse/MCORE-264/) (Phase 2),
[MCORE-270](https://plane.raybello.com/voltpak/browse/MCORE-270/) (Phase 2b),
[MCORE-265](https://plane.raybello.com/voltpak/browse/MCORE-265/) (Phase 3) ·
Epic: [MCORE-261](https://plane.raybello.com/voltpak/browse/MCORE-261/) ·
Decision: [ADR-0025](../../../../../../00-program/decisions/ADR-0025-isaac-sim-rl-arm-motion.md)

This package hosts MCore's reproducible NVIDIA Isaac Sim 5.1.0 + Isaac Lab `v2.3.2` workstation setup,
deterministic CAD-to-USD pipeline (`mcore_cell.usd`, `arm_b601dm.usd`, `arm_wee_fork.usd`,
`wafer_100mm.usd`, `prs_tools.usd`), 100-pose FK & articulated mechanism parity verification,
Phase 2 PhysX 5 TGS wafer-on-fork slip/tilt physics, dual-regime vacuum retention, and `reBot B601-DM`
actuator dynamics, Phase 2b RTX cameras (`cam-scope` PRS-OPT, `cam-up` FDR-UPC, `cam-spare`) with SW-VIS on
rendered frames and a live camera bridge into SW-ORC and SW-UI, Phase 3 GPU twin-rule evaluator, safety invariants
and the CMDP arm-motion environment, plus (in Phases 4–7) CMDP RL arm motion training.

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
**CTS-SPN lid**: failed here (0 % stroke, M08 lid arm on the ARM-INT park-cradle column link3); **fixed by Phase 3
Step 0** (below): 99.999 % stroke, hold 0.0003 mm, no penetration.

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
# 3. full-sensor sample frames of all three cameras into img/ (each from a settled frame, IsaacCamera.settle)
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

## Phase 3 · GPU clearance evaluator, safety invariants and the CMDP (`MCORE-265`)

Report: [`benchmarks/p3_clearance_parity.md`](benchmarks/p3_clearance_parity.md) (generated). **Exit criterion met:
0 false negatives against `mcore_twin_native` on 500 boundary-weighted states**, 0 rule-selection mismatches, 0 twin
pairs left unchecked.

> **Training aid only.** The evaluator and the CMDP environment shape and constrain *training*. The authoritative
> shield stays `mcore_orc.twin` / `mcore_twin_native` (ADR-0025): no code in this package sends anything to the arm,
> and a deployed policy's targets go through the twin first. The hardware chain (ELC-PWR / SAF-HAZ) is independent of
> both. `twin_rules.load_twin_rules` refuses a twin.yaml with provisional exclusions, so the evaluator can never be
> configured laxer than the real-cell twin.

### How to run (RBPC)

The native twin has no Windows build (its Coal wheel exists for Linux and macOS only), so the twin side runs in WSL2
Ubuntu on the same machine (`~/venvs/mcore-twin`: mcore-orc's dependencies + `pip install` of `src/twin-native`);
the GPU side runs natively (`C:\venvs\mcore-isaac`, `CUDA_VISIBLE_DEVICES=0`).

```powershell
# WSL: geometry of the live twin -> outputs/twin_pack/twin_pack.npz (refused later if twin.yaml or the geometry changes)
wsl ~/venvs/mcore-twin/bin/python scripts/export_twin_pack.py
# WSL: 500 states weighted toward the rule boundaries + the native twin's answers -> outputs/p3/parity_states.json
wsl ~/venvs/mcore-twin/bin/python scripts/p3_parity_states.py --n 500
# RBPC GPU: parity per rule class, distance disagreement, throughput -> benchmarks/p3_clearance_parity.json
C:\venvs\mcore-isaac\Scripts\python.exe scripts\verify_p3_clearance.py
C:\venvs\mcore-isaac\Scripts\python.exe scripts\p3_vendor_gap.py          # finding: point model vs vendor meshes
C:\venvs\mcore-isaac\Scripts\python.exe scripts\p3_cmdp_episode.py        # sample episode + CMDP core throughput
C:\venvs\mcore-isaac\Scripts\python.exe scripts\p3_isaaclab_smoke.py --num_envs 256
C:\venvs\mcore-isaac\Scripts\python.exe scripts\p3_isaaclab_smoke.py --num_envs 1024 --append
C:\venvs\mcore-isaac\Scripts\python.exe scripts\render_p3_visuals.py      # img/p3_*.png, img/p3_episode_barrier.gif
python scripts\write_p3_report.py                                             # benchmarks/p3_clearance_parity.md
```

### What it encodes, and where the numbers come from

* **Twin rules** (`twin_rules.py`): every `twin.yaml` rule (pair rules, structure ARM/ENC/DECK/ELC, park-cradle fit
  and approach floors, PRS-DCK pair overrides, walls, deck, joint margin, shutter band), the self rule and the
  contact-only rule of `selfcol.py`, the ARM-INT singularity floor σ_min ≥ 0.10 m/rad (`calcs/study.py`), each with
  `file:line`. The rule **selection** is a copy of `Twin._check_pose` / `_structure_rule` written once for numpy (CI)
  and torch (GPU). Where the MCORE-265 list and the source differ, the source wins and the report lists the rules the
  Plane list leaves out (structure rules, cradle zone 60 mm, self rules, the disabled docking-tool pair).
* **Geometry** (`twin_pack.py`, `surface_samples.py`): from the live twin. Link point spheres with the twin's icosphere
  radius; vendor link meshes (vertex + edge samples, 0.25 mm) against the park cradle in both directions and (face
  samples, 0.75 mm) against every other static body, the smaller of the two link models as the twin (MCORE-271); tool meshes
  (face samples, covering radius ≤ 0.5 mm); the **true wafer, 0.550 mm** (`wee_params.WAFER_T_MAX`), not the twin's
  0.6 mm prism nor the 1.0 mm PhysX contact hull. Every reported distance is a lower bound (signed distance is
  1-Lipschitz; each sample carries its covering radius), so the evaluator is stricter than the twin, never laxer.
* **GPU** (`gpu/clearance.py`, `gpu/warp_query.py`): torch FK (copy of `mcore_orc.kinematics`), Warp BVH closest
  point with winding-number sign, three levels (8 mm groups, 2 mm subgroups, points) refined only below the rule +
  margin, in chunks (VRAM < 1 GiB at 1024 envs).
* **Safety invariants** (`safety_spec.py`): TCP ≤ 250 mm/s (SW-ORC `SPEED_MM_S`, ADR-0019:32), corridor 20 mm/s; door
  open with the arm powered → Cat 1 stop at 2 m/s² (1 m/s² with a wafer), K5 open ≤ 0.5 s, ARM STOP ≤ 20 ms
  (ICD-09:68–69, 106); SF-02 / SF-11 / SF-14 behaviour (SAF-HAZ `interlocks.md`); shutter-closed keep-out (twin.yaml);
  wafer slip limit 0.5 mm (ICD-03:148). **Kinetic-energy cap: UNVERIFIED** (no source; the cost is off; the report
  shows a derived reference, 0.134 J = ½ × 4.3 kg × (0.25 m/s)², not a requirement). ISO 10218-1 clause UNVERIFIED.
* **CMDP** (`cmdp_spec.py`, `gpu/cmdp_core.py`, `gpu/isaaclab_env.py`): actor 34 observations (what the real cell
  gives), critic 63 (adds per-class margins, wafer slip and friction-cone use, tilt margin, DR parameters); 6 actions,
  bounded delta-joint at the SW-ORC 60°/s cap, first-order velocity filter, TCP cap, Cat 1 stop override; reward =
  progress + time + minimum jerk + torque rate + log-barrier clearance potentials (w = 10 mm) + tilt and
  friction-cone margins; costs (violation, speed, friction, kinetic energy); hard terminations on twin contact, slip
  > 0.5 mm, drop, interlock breach. The Isaac Lab `DirectRLEnv` runs the PhysX B601-DM articulation on the core's
  joint targets and evaluates the state PhysX reached. Reward weights are training design parameters, not safety
  numbers.

### Results (RTX 5070 Ti)

| | 256 envs | 1024 envs |
|---|---:|---:|
| Evaluator alone (boundary-heavy parity states) | 643 states/s | 828 states/s, 906 MiB |
| CMDP core step (kinematic, transit states) | 1 635 env-steps/s | 3 323 env-steps/s, 788 MiB |
| Isaac Lab `DirectRLEnv` (PhysX arm + core) | 697 env-steps/s | 1 510 env-steps/s, 5.0 GB GPU 0 |
| `mcore_twin_native` (WSL2, one pose per call) | 39 states/s | |

Per rule class (TP / FP / FN): all **0 FN**; worst distance disagreement where the twin is under its rule ≤ 0.54 mm
except the enclosure roof panel (5.5 mm stricter, FFU opening); the evaluator is never more than 0.06 mm above the
twin there (the 0.05 mm thinner true wafer at the roof).

![Parity](img/p3_parity.png)

![Clearance field](img/p3_clearance_heatmap.png)

![Sample episode: barrier potentials](img/p3_episode_barrier.gif)

### Findings

* **Twin point model vs vendor link meshes: fixed in [MCORE-271](https://plane.raybello.com/voltpak/browse/MCORE-271/).**
  Vendor-mesh vertices of link2–link5 lie up to 6.3 mm outside every ARM-INT point sphere (28.8 mm over the link2
  surface); the twin measured the vendor mesh only at the cradle and only once the spheres were under the rule, and
  passed 15 link pairs on the parity states whose vendor mesh was under the rule. The twin now checks a hull that
  encloses both models and, where that hull is under the rule, measures the point model and the vendor mesh
  (Python and native alike): **0 of 4,271** passed pairs have the vendor mesh under the rule
  (`benchmarks/p3_vendor_exact.json`, before: `p3_vendor_exact_before_mcore271.json`; `scripts/p3_vendor_exact.py`).
  The evaluator follows the twin (vendor face samples against every static body, the smaller of the two models) and
  still has 0 false negatives.
* **CRLF hashes (fixed).** On this Windows checkout the twin fell back to the GLB fork and the stored transits looked
  stale (raw-byte hashes of CRLF text); SW-ORC now hashes text with LF line ends (`paths.text_bytes`).
* **Step 0 (CTS-SPN lid): resolved** by ARM-INT ([MCORE-240](https://plane.raybello.com/voltpak/browse/MCORE-240/),
  owner choice option A′ 2026-12-19). The park cradle sat inside the ICD-01 §1.7 CTS zone and overlapped the coater
  (57,790 mm³ over 20 pairs on the exports, lid arm M08 on the link3 column) and the FDR-TRY plate. The heads keep the
  park seats; one column at deck (618, 346), outside the CTS zone, now carries them on two Carvera cantilevers above
  the CTS and FDR height caps (ICD-01 named exception, PGM-REQ). After: **0 mm³** with every unit (lid at 0–55 mm),
  nearest CTS-SPN 3.0 mm (worst-case stack 1.29 mm); **the CTS lid strokes 99.999 %** with colliders on
  (`benchmarks/p2b_mechanism_stroke.md`); FK parity 100/100 on the new USD; SW-ORC: 32/32 plans, the stored
  transits re-planned (62 legs, geometry `879845c513873fb6`, 62/62 native and Python). Before/after and sections: `scripts/render_p3_step0_after.py`
  (`benchmarks/p3_step0_after.json`); lid GIF: `scripts/render_p2b_lids.py --gif --lid CTS-SPN.lid`.

  ![Step 0 before: CTS-SPN vs park cradle](img/p3_step0_cts_cradle_overlap.png)
  ![Step 0 before / after](img/p3_step0_before_after.png)
  ![Step 0 sections along the cantilevers](img/p3_step0_section.png)
  ![CTS-SPN lid stroke 0-55-0 mm, colliders on](img/p3_step0_cts_lid_stroke.gif)
* **Rerun at the PR #109 cradle, three shield fixes ([MCORE-266](https://plane.raybello.com/voltpak/browse/MCORE-266/)
  Step 0b, SW-ORC design 8.10).** The parity rerun at geometry `879845c513873fb6` found the twin (Python and native)
  passing link3 against the C15 cradle spigot at 11.91 mm with the vendor mesh at 2.56 mm (rule 10): the spigot lay
  wholly inside the link's convex check hull, and mesh distances are surface to surface. Fixed by a containment test
  on every hull bound. Its sampling study then showed the wafer and the tine boxes spinning between samples: the twin
  drew them level at the fork TCP, which is the paddle frame only in the hand-off orientation; the evaluator copied
  it and the CMDP took its wafer tilt and friction cone from it. Now the paddle frame is rigid on the flange in the
  twin, the native twin and `gpu/clearance.py` (`r_flange_paddle` in the twin pack; an older pack is refused); two
  stored wafer legs were in contact with the true frame and were re-planned. The owner then bounded the paddle tilt
  with a wafer to 30° (`rules.wafer_paddle_tilt_deg`, rule class `PADDLE_TILT` here: a CMDP cost and a barrier) and
  the wafer transits run through a level wafer hub. Third: SW-ORC checked rack and dock tool changes in their starting
  state; now the carried tool is checked on the lift. Checks: `benchmarks/p3_paddle_frame.json`
  (`scripts/verify_p3_paddle_frame.py`), `benchmarks/p3_vendor_exact.json` (before: `p3_vendor_exact_before_mcore266.json`),
  report section 4b; visuals `scripts/render_p3_wafer_hub.py`.

  ![Transit hub and level wafer hub with a wafer](img/p3_wafer_hub.png)
  ![A stored wafer leg through the wafer hub](img/p3_wafer_leg.gif)
* Inside Kit the bundled Warp 1.8.2 is loaded, not the venv's 1.20.1; the kernels use only APIs both have.

## Phase 4 · `MCoreArmTransit-v0`, Gen 0-4 ([MCORE-266](https://plane.raybello.com/voltpak/browse/MCORE-266/))

Results, curves, rollout GIFs, the DR table, the vacuum-loss envelope, the interval-proof counts and the full decision
table are on the generated MkDocs page [`docs/software/isaac-sim-rl-training.md`](../../../../../../../docs/software/isaac-sim-rl-training.md)
and in [`benchmarks/p4_gates.md`](benchmarks/p4_gates.md) (both from `scripts/p4_report.py`, never by hand).

> **Training aid only (ADR-0025).** Nothing here moves the arm. A deployed policy's targets go through
> `mcore_orc.twin` / `mcore_twin_native` first; the hardware chain stays independent.

### Harness

| piece | where | what |
|---|---|---|
| spec | `mcore_isaac_rl/p4_spec.py` | generations, gates, DR ranges with sources, PPO, the Lagrangian rule (CI-tested) |
| core | `mcore_isaac_rl/gpu/transit_core.py` | reference tracking with the bounded residual, per-env DR, vacuum-loss faults, costs, episode statistics |
| env | `mcore_isaac_rl/rl/transit_env.py` | Isaac Lab `ManagerBasedRLEnv` `MCoreArmTransit-v0` (PhysX B601-DM, gravity feedforward, manager terms) |
| tasks | `mcore_isaac_rl/rl/tasks.py` | episodes from the reference store (train split), held-out evaluation in order |
| store | `../twin-native/bench/p4_refs.py` (WSL) | pairs and references: native twin, `Cell.plan_transit`, interval proof; precompute report |
| train | `scripts/p4_train.py` | RSL-RL PPO (asymmetric actor-critic), the multiplier and the curriculum per iteration, `metrics.jsonl` |
| gate | `scripts/p4_gate.py` | held-out set planned fresh (WSL) -> `p4_eval.py` (GPU) -> `policy_eval.py` (WSL, native + interval proof) |
| outputs | `p4_publish_run.py`, `p4_plots.py`, `p4_rollout_gif.py`, `p4_stall.py`, `p4_vacuum_envelope.py`, `p4_report.py`, `p4_render_all.py` | committed run summaries -> curves, GIFs, tables, the MkDocs page and the Plane files |

### The Gen 0 stall and the planner-guided residual (coordinator decision C+A, 2026-12-20)

The first Gen 0 ran PPO on random minimal-cell pairs. The nominal action was a P-term toward the goal plus the
policy, and the actor saw the twin's per-class margins as scalars. At the curriculum distance of 92 deg it reached
**56 % training success from iteration 20 to 50**, with **32 % twin violations**: walls 15 %, enclosure 11 %,
interlock 7 %. The summed cost stayed flat at 5.5 and lambda rose linearly. The **straight joint line alone** did
better: in the same minimal cell it was clean on **84 % of pairs at 30 deg, 64 % at 92 deg and 47 % at 180 deg**
(measured at the stall with the then controller). The committed `scripts/p4_straight_baseline.py` re-measures
86 / 74 / 61 % with the tracking controller and its exact TCP limit; the native twin with the interval proof keeps
95 % of straight lines under 30 deg, 63 % at 90-120 deg and 54 % at 150-180 deg (`benchmarks/p4_refs_summary.json`).
Either way, the policy was below the plain line. The policy knew how close each rule class was but not in which
direction, and a violation ended the episode, so it never learned the detours the walls demand. I stopped it at
iteration 50 (0.28 GPU-h; 1.0 GPU-h in the earlier attempt without a residual). Committed evidence:
`runs/p4/gen0_stall/`, figure `img/p4_gen0_stall.png` (`scripts/p4_stall.py`).

Decision:

* **C, Gen 0:** reach on pairs whose straight joint line passes the native twin with the interval proof (Gen 0
  minimal cell). The filtered share per distance bin is in the store report.
* **A, Gen 1-4:** the policy tracks a reference from the SW-ORC planner. That is `Cell.plan_transit` with an empty
  transit store: the direct move, the lift / retract / swing candidates, then `rrt_connect` plus shortcut, with the
  cell's code and settings. Each reference is proven by the native interval proof before use.
  * Action: 7 outputs. The speed of a reference point along the reference runs from 0 to the 60 deg/s joint cap,
    and the point waits while the arm lags by more than 2 bounds. The other 6 outputs are joint offsets of the target
    from that point. Both are filtered (0.5), and the commanded position is reference(s) + offset, so with no offset
    it lies on the proven polyline. Each step is scaled to the joint cap and to 0.95 x the TCP cap (FK).
  * Why exact path following: the planner's references keep only 0.15-2.2 mm to their rules. Filtering the joint
    velocities instead rounded every corner and put 41 of 49 GPU-flagged nominal Gen 1 executions under a rule
    natively; on the polyline 0 of 512 were (kinematic check, `nominal` test).
  * Residual bound: **3 deg per joint**, tapering to 0 within 3 deg of arc of both ends. That is one control step of
    travel at the joint cap: room to cut a corner or lead / lag by a step, too small to take another route around an
    obstacle.
  * The bound is not the safety argument. The twin cost terminates any violation, and the **executed** path is
    graded by the native interval proof.
* **Drive model and tracking (coordinator, Gen 1 gate; all numbers simulation, PhysX):** the executed path must stay inside SW-ORC's 0.5 mm
  `PLAN_MARGIN`. `CoreJointAction` therefore follows each commanded segment as a servo drive does (B601-DM MIT mode).
  The position target ramps over the 12 PhysX substeps, and the velocity target is the segment's velocity. An
  inverse-dynamics feedforward (PhysX's gravity, Coriolis and mass matrix) is clipped to the URDF effort limits.
  `TransitCore` limits the path acceleration to 2 rad/s², slows for corners (joint-velocity jump at most 0.10 rad/s)
  and limits the offset rate. `scripts/p4_tracking.py` measures the result, cross-track in mm per link, on 22 Gen 1
  held-out references at full nominal speed:

  | drive model | worst deviation |
  |---|---|
  | position step every 50 ms | 8 mm |
  | ramp + velocity target | 5.8 mm |
  | + feedforward | 0.12 mm |
  | + acceleration limits | 0.028 mm (0.019 mm at corners) |

  The acceleration limits cost about 16 % of nominal cycle time (4.48 s against 3.86 s). From Gen 3 the feedforward
  model is wrong on purpose (coordinator: masses / inertias ±15 %, payload ±10 %, a per-joint torque-space proxy), and
  the deviation is 5.9 mm again. It is static: the same at 25 % speed (cycle 8.0 s), a gravity error against the
  placeholder PD (Kp 180 N·m/rad, UNVERIFIED). Slower corners do not remove it. A planner margin covering it would
  re-plan almost every reference: only 10 % of the 1,021 training references keep ≥ 2 mm, 2.4 % keep ≥ 6 mm. Integral
  action (5/s) cut it to 3.5 mm but raised the exact-model case to 0.9 mm; off. `scripts/p4_tracking_study.py`,
  `img/p4_tracking_study.png`. How the real B601-DM would get its targets streamed is an open interface item (ARM-INT
  design Q10, SW-ORC design Q13); the bench measures the real tracking.
* **Gen 1 gate failed, then the margin gate (coordinator decision C, 2026-12-20).** The first Gen 1 policy (model 348)
  scored 88.1 % on the 278 held-out legs: random 95.1 %, stored 69.1 %, recipe 88.5 %, with 2.5 % native red (7) and
  26 ambers. Following the same references with zero offsets scored 100 % (cycle 4.75 s against the policy's 4.34 s).
  Every failure was already in the commanded path, so tracking was not the cause (at most 0.19 mm, simulation). The
  offsets were learned on random-start-to-hub pairs in open space and broke the 0.2-2 mm margins near the park
  cradle, the rack and the stations. The fix has two parts:
  * The offset bound is gated by the reference's GPU lower-bound margin ahead, with a lookahead the offset rate
    limit can always meet (horizon 15.7 deg of arc; scale 10 mm, a parameter).
  * Near-station training starts: perturbations of 5-20 deg of every stored and recipe leg's station-side end,
    planned to the hub. Each is >= 5 deg from every held-out start and goal, checked per pair.

  Figure: `img/p4_gen1_gate_compare.png` (`scripts/p4_gate_compare.py`).
* **The heuristic gate, then the margin-bound gate (coordinator option A, 2026-12-20).**
  * The 10 mm heuristic gate passed (99.64 %) with one amber: recipe leg park -> WIO, link6 at 1.37 mm from the park
    cradle head against the 5 mm approach-zone floor.
  * **The zones agree:** at that pose the GPU evaluator also applies the 5 mm approach floor and flags the pose
    (CRADLE_ZONE -3.89 mm, native -3.63 mm). The cause was the heuristic: about 1.4 mm of reference margin still let
    0.27 deg of offset through, and 0.1 deg at the shoulder moves link6 by more than a millimetre.
* **Not provable between profile samples (MCORE-274, coordinator 2026-12-20).** The gate below bounds the offset
  only at the sampled profile points: the reference is sampled every 1.5 deg, and the smaller neighbour is used in
  between.
  * **Counterexample** (Gen 1, refine 100 mm, per-pair self bound): on recipe-0018 the exact static margin drops from
    3.4 to 2.2 mm within 0.2 deg of path, under an offset of 0.05 deg (S |d| = 3.1-3.4 mm). The check on model
    distances fails on 7 episodes, 140 sub-samples, worst -0.91 mm.
  * A Lipschitz correction between samples (S x 0.75 deg, about 47 mm) would close the gate. It is not built, because
    the residual is gone from Gen 3.
  * **The Gen 1 and Gen 2 safety results rest on the native grading with the interval proof of every executed path,
    not on this gate.**
  * The mode name `"provable"` in the code (`TransitConfig.gate_mode`, `--gate-mode`) is kept as an identifier, so
    Gen 1 and Gen 2 can be reproduced.
* **The margin-bound gate.** The offset bound is
  max(0, min(m - gap - DR, (m_self - gap_self) / 2)) / S, with the lookahead of the decay rate.
  * **S, a bound in every configuration (`twin-native/bench/gate_bound.py`, `benchmarks/p4_gate_bound.json`):**
    joint j rotates everything distal to it about an axis through O_j. Any such point lies within
    r_j = max over carried bodies of (the rigid link offsets |O_i+1 - O_i| from joint j to the body's link) + (the
    body's largest vertex radius + surface deviation) of O_j. The bodies are links 1-6 and, on link 6, every tool body:
    fork, neck, tines, wafer on the paddle, the docking tool, tool-none.
  * **The chord inequality** then gives a point displacement <= sum_j r_j |d_j| <= S |d|_inf.
  * **The values:** r = 994, 927, 663, 415, 323, 274 mm (J1-J6), S = 3596 mm/rad = 62.8 mm per degree. Measured on
    2000 random poses and offsets up to 2 deg (all tool states), the worst displacement is 0.53 x S |d|_inf. The
    test `twin-native/tests/test_gate_bound.py` checks it in CI.
  * **Self pairs** get half their margin, because both bodies move.
  * **The GPU-over-native gap ([MCORE-274](https://plane.raybello.com/voltpak/browse/MCORE-274/);
    `scripts/p4_margin_gap.py`, `twin-native/bench/margin_gap.py`, `benchmarks/p4_margin_gap.json`).**
    * **The first bench** compared the GPU margin with the margins `check_pose` reports, at 32,097 poses along the 278
      held-out references. It measured 16.3 mm static and 4.8 mm self, and those were subtracted. Worst case: link2
      to the ARM-INT park cradle head, GPU 18.4 mm against native 2.1 mm.
    * **Root cause: two lower bounds were compared, not a GPU false negative.** Where a pair clears its rule on a
      conservative screen, the twin reports the screen's value: a link's check hull (`Twin._link_pair`), a tool's
      broadphase envelope, or a self pair's hull or coarse mesh. The twin's status is still right, because it is amber
      or red only when the model distance is under the rule. At the worst pose the twin reports link2-P08 at
      12.11 mm against the 10 mm rule (margin +2.11 mm, ok), while the vendor mesh is 32.04 mm away. So the GPU's
      18.4 mm margin (28.4 mm distance) is a valid lower bound.
    * **The bench now uses the twin's model distances.** Every pair that can hold the pose minimum is refined:
      - links: point model and vendor mesh, or the vendor mesh alone at the park cradle;
      - tools: the point model;
      - self pairs: the link meshes.

      The early stop allows 5 mm for the deviations a reported value leaves out. The pose set adds 4,000 random poses
      across the cell (a reference pose with every joint moved up to 25 deg, in its scene) to the 278 references:
      36,097 poses in all.
    * **Result.** Static: largest gap +0.028 mm (float rounding; p99 +0.002 mm, 1.7 % of poses above 0).
      Self: never above 0 (worst -0.24 mm). The gate now subtracts **0.1 mm static and 0 mm self**
      (`p4_spec.gate_constants`, rounded up to 0.1 mm). Figure: `img/p4_margin_gap.png`
      (`scripts/p4_margin_gap_plot.py`, CI cell-render; data `benchmarks/p4_margin_gap_points.json`).
  * **The gate is active on 100 % of steps, so the Gen 1 residual contributes nothing.** The accepted Gen 1 run
    (16.4 / 4.8 mm gaps) gives a cycle of 4.82 s against 4.75 s for the reference at zero offset. The
    gate bound is under half the 3 deg residual on every step. The re-gate with the exact gaps (0.1 / 0 mm, same 278
    legs, `model_148`) gives the same result: 4.82 s, 100 % active, largest offset 0.023 deg. The gap was not the
    limit. Two others are:
    * **The evaluator's refine margin.** The GPU evaluator queries pairs exactly only up to rule + 5 mm
      (`refine_margin_mm`). Above that its margin is a lower bound near the threshold, so the profile is capped:
      most poses read 5-40 mm where native reads up to 70 mm. `TransitConfig.gate_refine_mm` (default 5,
      `p4_eval.py --gate-refine`) evaluates the profile with a larger margin; at 100 mm the GPU static margin follows
      native (median 35 vs 36 mm) and is still a lower bound (largest gap +0.029 mm,
      `benchmarks/p4_margin_gap_refine100.json`).
    * **SELF_NEAR.** The self margin includes the i / i+2 link pairs (0 mm rule), which sit 0.6-7 mm apart by
      construction. They are bounded with the global 2 S = 126 mm/deg, so the effective margin is 0.2-3.6 mm, an
      offset under about 0.03 deg. With refine 100 mm the rollouts barely change: median largest offset 0.016 deg
      against 0.012 deg, cycle 4.82 s, 100 % active.
    * **The per-pair self bound (coordinator, 2026-12-20, before Gen 3).** Only the joints between two bodies move
      one relative to the other. In the near body's frame, an offset moves the far body by at most
      S_pair |d|_inf, where S_pair = sum over those joints of (the rigid link offsets from O_j to the far body's
      link) + (the far body's own vertex radius + deviation, every tool state).
      - Two bodies on the same link (link6 with the neck, tines or wafer) give 0; pairs not in the table fall back to
        2 S.
      - Examples: link4-link6 178 mm/rad, link4-tool-none 238, link2-link4 557, link1-wafer 2602 (2 S = 7193).
      - Sources: `twin-native/bench/gate_bound.py` (`compute_pairs`, `check_pairs`),
        `benchmarks/p4_gate_bound.json` (`pairs_S_mm_per_rad`).
      - Random-pose check (far-body vertices in the near body's frame): 2,000 samples, 54 pairs, worst ratio 0.981
        (link2-link4), rigid pairs 0 mm. `twin-native/tests/test_gate_bound.py` runs it in CI.
      - GPU gate: `TransitConfig.gate_self_bound = "pair"` (`p4_eval.py` / `p4_gate.py --gate-self pair`; the
        default stays `global`).
      - `gate_check.py` checks every self pair with its own bound, SELF_NEAR included at its 0 mm rule.
    * **Gen 1 re-gate with the per-pair bound (`model_148`, same 278 legs, GPU rollouts):**

      | refine | self bound | gate active | per-episode max offset p50 / p90 / max | cycle |
      |---|---|---|---|---|
      | 5 mm | global 2 S | 100 % | 0.012 / 0.017 / 0.023 deg | 4.82 s |
      | 100 mm | global 2 S | 100 % | 0.016 / 0.023 / 0.030 deg | 4.82 s |
      | 5 mm | per pair | 100 % | 0.056 / 0.113 / 0.214 deg | 4.82 s |
      | 100 mm | per pair | 100 % | 0.216 / 0.342 / 0.383 deg | 4.815 s |

      The reference at zero offset takes 4.75 s. The offsets grow up to 13 x, but the gate stays active on every
      step: an inactive gate (bound >= 1.5 deg) needs about 94 mm of margin, and the cell's static clearance along
      the references has a median of about 36 mm. The cycle does not move either, because it comes from the speed
      output along a fixed reference. The coordinator takes the question of keeping only the speed output to the
      owner before Gen 3.
  * **The gate inequality on the re-gate (`twin-native/bench/gate_check.py`).** The check uses the gate's own
    inequality, S |d| <= min(m_static, m_self / 2), on the twin's model distances (MCORE-274). Reported margins are a
    fast first pass: they are lower bounds, so a sub-sample that clears them clears.
    * **Result:** 321,986 sub-samples, 0 violations, smallest slack +0.001 mm (`runs/p4/gen1/gate_check.json`).
    * **Reported values alone fail 568 sub-samples,** for example at the park cradle head: reported 0.1 mm against a
      model margin of 5.8 mm.
    * **Runs:** the accepted run with the first gaps is kept in `runs/p4/gen1_gap16/`; `runs/p4/gen1/` is the re-gate.
* **In-step path following (from the margin-gate check).** The check of S |d| <= the native margin at every
  interval-proof sub-sample (`twin-native/bench/gate_check.py`) found 35 violations in 22 episodes, with offsets
  <= 0.0013 deg. The straight 20 Hz chords between two commands cut the reference's corners.
  * The drive now follows the reference polyline inside each step, through every corner it crosses (position target
    reference(s) + offset at every PhysX substep).
  * Evaluation records the commanded and the executed paths at 240 Hz.
* **Held out:** random pairs of another seed, every stored transit leg and every recipe transit leg (the top-level
  `plan_transit` calls of each recipe's dry run). Never trained on; references planned fresh at each gate.
* **Lambda:** the first rule could only grow (cost limit 0, cost never negative). It is replaced by a leaky PI on the
  share of episodes with a cost, `lambda = 0.5 + 5 c + 0.5 I`, `I <- 0.95 I + c` (cap 10). With the reference the cost
  should fall toward 0; a flat cost stops the run.
* **Proof speed-up:** self pairs (link4-link6 sit 0.6 mm apart at a 0 mm rule) are bounded by their relative motion
  instead of L_a + L_b. Before, every interval was bisected about 15 times. The sub-sample checks are unchanged, so
  misses and breaches are the same; only the bisection count drops (`../twin-native/bench/sampling_gap.py`).

### Speed only from Gen 3, and the classic timing baseline (owner decision 2026-12-20; ADR-0025 amendment)

* **Speed only.** From Gen 3 the policy has no position residual: the arm follows the planned, twin-checked reference
  exactly, and the policy outputs one number, its speed along the reference.
  * The switch is `Generation.residual = False`: a 1-D action and no margin gate.
  * `p4_train.py --init` keeps the speed row of the Gen 2 actor.
  * Gen 0-2 keep the residual (`residual = True`), which reproducing their results needs.
  * **Why:** with the measured margins the gate was active on 100 % of steps in every variant, and the cycle did not
    move (MCORE-274 section above).
* **Vacuum loss: a safe stop on the path (coordinator 2026-12-21; Gen 3, Gen 4 and the baseline).** After a detected
  loss (50 ms, ARM-WEE-R03) the arm decelerates along the reference and holds 1 s. The deceleration is at most 2 rad/s^2
  and limits the TCP to mu_min g = 1.18 m/s^2, since only friction holds the wafer. There is no off-path motion.
  * **Success after a loss:** the arm stopped and held with no drop. The slip is reported against the envelope.
  * **The episode** no longer ends at the 0.25 mm slip limit after the loss. It ends when the wafer is past 60 mm (off
    the fork), with the slip and the wafer's world position recorded.
  * **Replaced:** the Gen 2 policy's recovery (joint velocities to level the paddle) and a scripted leveling.
* **Gen 2 vacuum regime (re-gate, 152 wafer legs, fixed references; vacuum loss unmitigated: the force vanishes at
  once):**
  * **Vacuum on:** passed (native 152/152, 0 red).
  * **The Gen 2 policy's recovery after a vacuum loss failed, and the safe stop supersedes it.**
    - 89 losses fall where even the best response after the 50 ms detection slips past 0.25 mm (the measured limit,
      `benchmarks/p4_vacuum_envelope.json`).
    - Of the 63 inside the envelope, 0 kept the slip within 0.25 mm.
    - 8 ended in a native collision from the off-path leveling: the fork neck into the PRS-MFR column, the wafer into
      PRS-T1S.
  * **Exposure:** the paddle spends 54-85 % of wafer transit time above the friction angle (mu 0.35-0.12), median
    tilt 18.8 deg; there a loss slides the wafer whatever the arm does. The no-slip tilt after the detection is 7, 10,
    14 and 19 deg at mu 0.12, 0.175, 0.25 and 0.35 (`img/p4_tilt_exposure.png`, `scripts/p4_tilt_exposure.py`).
  * **The safe stop on the same 152 legs** (TOPP-RA timing, loss at 5-95 %, Gen 3 DR; slip measured from the
    wafer's initial placement; `runs/p4/gen2_regate/safestop_landing.json`):
    - the arm holds with the wafer on the fork on 54 legs, 47 of them within 0.25 mm of slip;
    - the wafer leaves the fork on 98 legs (slip past 60 mm; median slip 65 mm);
    - 0 drops, 0 GPU red (not natively graded).

    Where the 98 land (`twin-native/bench/wafer_landing.py`: dropped vertically onto the highest box below):

    | landing | count |
    |---|---|
    | ARM-RCK (tool rack) | 48 |
    | the fork's own tines box (probably still in contact with the fork) | 23 |
    | PRS-MFR | 6 |
    | the deck | 6 |
    | WET-EXH | 5 |
    | CUR-HOT (hot plate) | 5 |
    | WIO-CAS | 3 |
    | PRS-FST | 1 |
    | PRS-DCK | 1 |
  * **Re-running the vacuum regime with a vacuum hold time.** The results above are the unmitigated case: the vacuum
    force vanishes at once. A more robust vacuum supply comes in a separate change after PR #112: a check valve near
    the tool, a local reservoir, the paddle valve holding on de-energise. It gives a hold time, during which the force
    decays. `--hold-s <s>` (loss and safestop variants; `TransitConfig.vac_hold_s`) makes it decay linearly to 0 over
    that time, with detection still at 50 ms. Run on RBPC, steps 4-5 for a hold time; steps 1-3 only if the geometry
    changes:
    1. **Re-export the fork geometry** into the twin and the GPU pack: ARM-WEE CAD, `p4_twin_pack`, `twin_rules`.
    2. **Re-validate the stored transits:** `twin-native/bench/revalidate_stored.py --json
       bench/revalidate_stored.json` and `bench/replan_tilt.py --json bench/replan_tilt.json --write`.
    3. **Re-plan the held-out wafer legs:** `p4_refs.py plan --split heldout --n 900 --for-gen 2 --seed 9266 --out
       <dir>/heldout.jsonl` (WSL).
    4. **One command per variant** (`scripts/p4_vacuum_regime.py`, the same `<dir>` and the Gen 2 policy):
       ```powershell
       python scripts\p4_vacuum_regime.py --variant on       --ckpt <gen2 model.pt> --out <dir>\gate2
       python scripts\p4_vacuum_regime.py --variant loss     --ckpt <gen2 model.pt> --out <dir>\gate2_loss
       python scripts\p4_vacuum_regime.py --variant gravity  --ckpt <gen2 model.pt> --out <dir>\gate2_grav
       python scripts\p4_vacuum_regime.py --variant control  --ckpt <gen2 model.pt> --out <dir>\slip_control
       python scripts\p4_vacuum_regime.py --variant safestop --ckpt <gen2 model.pt> --out <dir>\safestop
       ```
       Copy `<dir>/heldout.jsonl` into each output directory first.
    5. **Refresh the summaries and plots:**
       - `p4_gen2_regate.py --compact <dir>`;
       - `p4_tilt_exposure.py --compact <dir>\gate2\episodes.json`;
       - copy `<dir>\safestop\landing.json` to `runs/p4/gen2_regate/safestop_landing.json`.
  * **These are the unmitigated case.** The owner treats vacuum loss as a failure mode to prevent with a more robust
    vacuum supply (separate change after PR #112); the fork is not redesigned. SW-ORC design Q17 holds the recovery
    question.
  * **The SAF-HAZ FMEA has no row for the wafer leaving the paddle in transit.** The coordinator sends it to the hazard
    analysis.
* **Strict corners (Gen 3 / 4 and the baseline playback, `TransitConfig.strict_corners`).**
  * The 50 ms step holds its speed and checked the corner limit only at its start, so it could cross a corner up to
    about 3 x faster than corner_dv (0.10 rad/s) allows. Now every waypoint a step reaches keeps its corner speed;
    the goal allows a stop jump of at most corner_dv.
  * The residual Gen 1 policy, without this, was 3 % faster than the baseline, and that was the loophole: its speed
    dips at corners are shallower (`img/p4_timing_gen1_residual.png`).
* **The baseline: TOPP-RA** (Pham & Pham 2018). Solver `mcore_isaac_rl/topp.py` (pure NumPy, `tests/test_topp.py`);
  per leg `scripts/p4_baseline.py`.
  * **The limits, rows linear in s'' and s'^2:**
    - joint speed 60 deg/s;
    - path acceleration 2 rad/s^2;
    - corner jump 0.10 rad/s;
    - TCP 0.95 x the cap;
    - joint torque through inverse dynamics, with PhysX's M, Coriolis and gravity at every grid point, against the
      URDF limits / 1.15;
    - with a wafer, the no-slip friction cone at mu_s 0.12 with the vacuum force at the largest wafer mass (inscribed
      8-gon).
  * **The solver:** the backward pass takes the exact x-range of each grid point's polygon (one half-line per pair of
    rows bounding s'' from below and above, O(m^2)); the forward pass is greedy. 278 legs take 35 s.
  * **Playback and grading:** `p4_eval.py --baseline <json>` plays the schedule back in PhysX through the same drive
    and goal criterion, and the native twin grades it like the policy.
  * **Gen 1 legs:** TOPP-RA 5.10 s (continuous), PhysX playback 4.99 s (to the goal tolerance), 278/278. With a torque
    margin of 1.0 the time is the same, so the torque rows do not bind on these legs.
  * **Figure:** `img/p4_timing_<tag>.png` (`scripts/p4_timing_plot.py`, CI cell-render; data
    `benchmarks/p4_timing_<tag>.json`).
* **The drive under feedforward model error (Gen 3, coordinator 2026-12-20).** A speed-only policy cannot offset a
  static sag. The first Gen 3 iterations timed out on 21 % of episodes: the reference was reached, but the joints
  settled 0.24 deg (p50) / 0.58 deg (p90) off the goal.
  * **The settle integral** (`transit_env.KI_SETTLE_PER_S` = 5/s x Kp, speed-only generations and the baseline
    playback):
    - it integrates only while the streamed target is at rest;
    - it is off (zero and reset) whenever the target moves, so it never integrates the ramp's lag;
    - it is clamped to a quarter of the effort limit.
  * **Not done:** the continuous integral (0.86 mm with an exact model, above the 0.5 mm plan margin) and a wider plan
    margin (only from bench data, MCORE-273).
  * **The control:** the TOPP-RA baseline played back under identical Gen 3 DR. `transit_env.PerEpisodeRNG` draws each
    evaluation episode's DR from (seed, its index in the held-out order), whatever order the envs reset in.
  * **Grading:** Gen 3 succeeds at least as often as the control and adds no native red beyond it. Every failure is
    split into drive-caused (it also happens on the baseline or at slow speed) and policy-caused.
  * **The drive-accuracy study** (`scripts/p4_ff_study.py`, `benchmarks/p4_ff_study.json`, `img/p4_ff_study.png`;
    simulation; for MCORE-273). The TOPP-RA playback on the 278 Gen 1 legs with every feedforward term scaled by X,
    settle integral on:

    | feedforward error | largest deviation | baseline episodes with a twin violation |
    |---|---|---|
    | 0 % | 0.033 mm | 0 % |
    | +2 % | 0.89 mm | 1.1 % |
    | +5 % | 2.2 mm | 6.1 % |
    | +10 % | 4.5 mm | 10.8 % |
    | +15 % / -15 % | 6.7 / 6.5 mm | 16.6 / 20.1 % |

    * The deviation grows about 0.44 mm per percent of error. The 0.5 mm plan margin needs the feedforward model
      within about +-1.1 % with this PD loop, or a loop about 13 x stiffer at +-15 %.
    * The settle integral removes only the static error at a stop. During motion the sag is the drive's, and a
      speed-only policy cannot remove it.
* **Drive mode (c), the default from 2026-12-21** (coordinator; bench confirmation in MCORE-273).
  * **What it is** (`transit_env.DRIVE_C_*`, `CoreJointAction`):
    - the integral on at every speed, with a 0.5/s leak and the anti-windup clamp at a quarter of the effort limit;
    - plus an online per-joint scale on the gravity feedforward, learned from the integral while the target rests
      or moves slowly (time constant 0.5 s), applied always.
  * **Where:** the speed-only generations and the TOPP-RA baseline playback. `p4_eval --int-mode rest --gcorr off`
    gives the earlier drive.
  * **Why:** under the +-15 % feedforward DR the executed arm sagged up to 10.8 mm off the reference (fork neck), and
    the clearance rules apply to the executed arm (owner decision 2026-12-21).
  * **Variants tested** (Gen 3 policy, 2048 DR episodes, 1 s rest before the leg and 1 s hold after; `.work`
    runs, summary in the SW-ORC design Q18):

    | Drive | largest D | TCP p99 | GPU success | violations | settle overshoot p99 |
    |---|---|---|---|---|---|
    | settle integral at rest only (earlier) | 10.77 mm | 5.32 mm | 85.6 % | 258 | 2.46 mm |
    | (a) integral always, leak 0.5/s | 2.37 mm | 0.75 mm | 93.7 % | 93 | 1.75 mm |
    | (b) online gravity scale | 3.34 mm | 1.24 mm | 95.4 % | 58 | 1.89 mm |
    | **(c) both** | **1.84 mm** | **0.68 mm** | 94.1 % | 84 | 1.73 mm |

  * **Over all 7 DR runs** under (c): at most 2.37 mm (fork neck, feedforward at 0.85); 0.70 mm in slow motion.
    No anti-windup saturation in any episode.
  * **The DR range stays +-15 %** until MCORE-273 measures the drive. `calcs/plan_clearance_margin.py` then
    re-derives the SW-ORC clearance margin.
  * **Figure:** `img/p4_tracking_envelope.png`.
* **Minimum-speed floor (speed-only, default on; coordinator 2026-12-21).**
  * **Why:** Gen 4 (`model_749`) stalled at rest on one held-out leg (heldout-rnd-9466-00014, tool none, 87 deg from
    the goal) under 2 of its 7 DR draws.
    - The speed output stayed at -1.3 to -3.0, that is 0 after the clamp.
    - The policy's own previous speed command, an observation, sat at 0; the training mean is 0.85 (z = -3.9).
    - Every other feature was within 2.3 sigma.
    - It is a self-reinforcing dead zone at standstill. Across the 2048 standstill starts of the gate, no other leg
      stalled.
  * **The rule:** `TransitConfig.speed_floor` = 0.05 x the joint cap (3 deg/s) until the end of the leg, applied before
    every limit (`TransitCore.limit_speed`). The path acceleration, the corner and goal deceleration, strict corners,
    the joint and TCP caps and the safe stop all still bind after it, so the floor never changes a limit. Tests:
    `tests/test_speed_floor.py`.
  * **Effect:** with the floor the stalled draw finishes in 3.3 s (the policy wakes once the path position moves).
  * **Episode end after a vacuum loss:** the episode now ends when the arm has held the safe stop 1 s, wafer kept or
    not. The gate shows the safe stop on every vacuum-loss episode.
* **Gen 3 / Gen 4 success rate (coordinator 2026-12-21):**
  * The gated rate excludes the injected vacuum-loss episodes; they are reported apart.
  * Each vacuum-loss episode must show the safe stop (decelerate, hold) with no red, and be paired no worse than the
    control.
  * The raw rate including vacuum loss is reported next to it.
* **The GPU success flag, corrected (coordinator 2026-12-21, stop on the Gen 3 floor re-check).**
  * **What was wrong:** the GPU success flag was "at the goal" only. An episode with a twin violation, a red, a drop
    or a slip failure at some step still counted as a success. In the Gen 3 GPU paired set 251 of the 252 policy
    episodes with a violation were successes, k3823 among them (recipe-0028 nozzle: commanded margin 1.03 mm,
    executed -2.8 mm). The GPU did see it (violation and red set, GPU margin -3.3 mm); only the flag ignored it.
  * **The fix:** `TransitCore.clean_episode`. A success needs no violation, red, drop or slip over 0.25 mm at any
    step. The reward and termination are unchanged. Tests: `tests/test_success_flag.py`.
  * **Second check:**
    - The GPU margin can sit above the native one. On the Gen 3 native subset, link6 at the park cradle head read
      0.84 mm on the GPU against -0.62 mm natively, because the native checker uses the exact vendor mesh there.
    - Across the 191 native violations, the largest GPU margin was 0.841 mm.
    - So a GPU pass also needs a GPU margin of at least `GPU_RESOLVED_MM` = 1 mm.
    - Episodes under that margin are always in the native subset, and their native grade decides
      (`p4_gate_split.final_ok`).
    - With this rule the Gen 3 subset has no GPU-pass / native-fail case left.
  * **Every earlier GPU number, old and new** (`scripts/p4_success_rereport.py`, `runs/p4/success_rereport.md`):
    - The Gen 0-2 gates were native-checked; native success always required no violation, so the accepted gate
      numbers stand.
    - The GPU numbers of Gen 3 and Gen 4 (98.5-99.0 %) fall to 85.3-86.8 %. Policy and control fall alike: the
      DR tracking error takes the executed path into the rule band of references planned at margin >= 0.
    - The TOPP-RA 278/278 (no DR) stands.

    | Run | Episodes | GPU success old flag | GPU success new flag | of which unresolved (< 1 mm) | GPU violation / red | Native success (graded subset) |
    |---|---|---|---|---|---|---|
    | Gen 0 gate (model_99, 194 legs, runs/p4/gen0) | 194 | 194 (100.00 %) | 193 (99.48 %) | 2 | 1 / 0 | 193/194 |
    | Gen 1 first policy, failed gate (model_348, runs/p4/gen1_v1_failed) | 278 | 276 (99.28 %) | 244 (87.77 %) | 6 | 34 / 7 | 245/278 |
    | Gen 1 zero offsets (runs/p4/gen1_nominal) | 278 | 278 (100.00 %) | 278 (100.00 %) | 54 | 0 / 0 | 278/278 |
    | Gen 1 gate, heuristic 10 mm gate (runs/p4/gen1_heuristic_gate) | 278 | 278 (100.00 %) | 275 (98.92 %) | 49 | 3 / 0 | 277/278 |
    | Gen 1 gate, gap 16 mm (runs/p4/gen1_gap16) | 278 | 278 (100.00 %) | 278 (100.00 %) | 53 | 0 / 0 | 278/278 |
    | Gen 1 gate, MCORE-274 exact gap 5 mm, per pair | 278 | 278 (100.00 %) | 278 (100.00 %) | 53 | 0 / 0 | n/a |
    | Gen 1 gate, MCORE-274 exact gap 100 mm, per pair | 278 | 278 (100.00 %) | 278 (100.00 %) | 55 | 0 / 0 | 278/278 |
    | Gen 1 gate, MCORE-274 exact gap 5 mm, global S (runs/p4/gen1, accepted) | 278 | 278 (100.00 %) | 278 (100.00 %) | 53 | 0 / 0 | 278/278 |
    | Gen 1 gate, MCORE-274 exact gap 100 mm, global S | 278 | 278 (100.00 %) | 278 (100.00 %) | 53 | 0 / 0 | n/a |
    | TOPP-RA baseline, Gen 1 legs (278/278) | 278 | 278 (100.00 %) | 278 (100.00 %) | 58 | 0 / 0 | n/a |
    | TOPP-RA baseline, Gen 1 legs, strict corners | 278 | 278 (100.00 %) | 278 (100.00 %) | 58 | 0 / 0 | n/a |
    | TOPP-RA baseline, Gen 2 legs | 152 | 152 (100.00 %) | 152 (100.00 %) | 68 | 0 / 0 | n/a |
    | Gen 2 gate, first 116 legs (runs/p4/gen2_first116) | 116 | 116 (100.00 %) | 116 (100.00 %) | 49 | 0 / 0 | 116/116 |
    | Gen 2 re-gate, vacuum on (152 legs, runs/p4/gen2) | 152 | 152 (100.00 %) | 152 (100.00 %) | 66 | 0 / 0 | 152/152 |
    | Gen 2 re-gate, vacuum loss | 152 | 0 (0.00 %) | 0 (0.00 %) | 0 | 10 / 8 | 0/152 |
    | Gen 2 re-gate, gravity only | 152 | 17 (11.18 %) | 17 (11.18 %) | 2 | 0 / 0 | 17/152 |
    | Gen 2 legs, safe stop (vacuum loss) | 152 | 54 (35.53 %) | 45 (29.60 %) | 3 | 9 / 0 | n/a |
    | Gen 3 split gate, policy (model_449, floor off) | 2048 | 2027 (98.98 %) | 1774 (86.62 %) | 314 | 252 / 1 | 382/587 |
    | Gen 3 split gate, TOPP control (floor off) | 2048 | 2025 (98.88 %) | 1777 (86.77 %) | 318 | 249 / 6 | n/a |
    | Gen 3 split gate, policy (floor on) | 2048 | 2027 (98.98 %) | 1774 (86.62 %) | 314 | 252 / 1 | n/a |
    | Gen 3 split gate, TOPP control (floor on) | 2048 | 2025 (98.88 %) | 1777 (86.77 %) | 318 | 249 / 6 | n/a |
    | Gen 4 split gate, policy (model_749, seed 9466) | 2048 | 2018 (98.53 %) | 1752 (85.55 %) | 321 | 265 / 5 | n/a |
    | Gen 4 split gate, TOPP control (seed 9466) | 2048 | 2020 (98.63 %) | 1747 (85.30 %) | 314 | 272 / 7 | n/a |
    | Drive study: integral Gen 3 legs, feedforward on | 66 | 60 (90.91 %) | 50 (75.76 %) | 11 | 2 / 0 | n/a |
    | Drive study: feedforward on, plant model error | 66 | 49 (74.24 %) | 38 (57.58 %) | 5 | 11 / 0 | n/a |

* **Gen 4 gate (added):** the mean cycle on the held-out legs is at least as fast as the baseline's playback, with 0
  red, 0 drop and slip within the limit under DR. Otherwise the runtime uses the baseline and Isaac Sim stays the test
  tool.

### Twin fixes before the Gen 3/4 re-plan (2026-12-22)

The references are planned on the SW-ORC twin, so these fixes come before any new training (SW-ORC design 8.3, ADR-0025):

* **The seat-contact excuse is the wafer's.** The fork is excused only in its own RCK slot-5 cradle and under a
  station-CAD wafer; against any other seat part it keeps rule 0, so 0 + 0.5 + D_slow in plan mode. The hand-off D at
  seat depth was re-measured on the GPU (`twin-native/bench/handoff_store.py`, nominal policy): fork-neck 0.62 mm max,
  inside the 0.70 mm slow-zone D.
* **Every twin distance is a lower bound.** Far-field rows subtract the tessellation deviations. Link deviations are
  rigorous one-sided Hausdorff bounds. Close link distances are re-measured on the full vendor mesh, and static parts
  each with their own bound (A1). Plan mode refines hull bounds before it counts a miss.
* **CUR-HOT** (#116, #118): the M02 channels are 14.0 mm and the root-cut end is at y_p −42.0. The whole-plan check
  at 75° has 0 of 305 rows short (`twin-native/bench/cur_whole_plan.md`). The ARM-INT P08 trim is not needed.
* **Near self pairs are contact only; the other self pairs use their own margins** (plan rules version 4, ADR-0025).
  - The near pairs are links i and i+2: base_link–link2, link1–link3, link2–link4, link3–link5, link4–link6. They
    keep rule 0, with no plan margin and no D; the ≥ 10° joint-limit guard holds them.
  - Every other self pair gets rule + 0.5 + its measured D, in the planner (Python and native) and in the whole-path
    check.
* **The clearance table is shipped** (`config/plan_clearance.yaml`). `transits.json` is re-planned under it:
  - 60 legs; e2e-smoke and TV-1 plan ok;
  - virtual cycle +3.4 % for e2e-smoke and +1.7 % for TV-1 against the plan without the table (SW-ORC design 8.5).
* **Two measurement fixes in the plan clearance check** (not rule changes):
  - A short self pair is measured at its need, so the exact distance decides, not the hull bound.
  - A cradle pair is refined per sample at that sample's own rule, so the seated fit at park is not a miss.
* **The held-out reference set** is re-planned under the table and re-proved with the near-pair certificate in this PR. The
  training store and the near-station starts are RL training data and go with the RL follow-up PR.
* **RL training comes last, in a separate PR (owner, 2026-12-23):** fine-tuning Gen 3/4 under drive mode (c) with the
  speed floor, both split gates on fresh seeds, and `isaac-rl-visuals`.

### How to run (RBPC)

```powershell
# WSL (twin-native bench, ~/venvs/mcore-twin, PYTHONPATH=~/build/p4/site, nice 10, <= 3 workers):
#   Gen 0 pairs (straight lines proven), the planned training references, the store report
p4_refs.py gen0 --n 1800 --out .work/p4/refs/store_gen0.jsonl --workers 3
p4_refs.py plan --split train --n 1200 --out .work/p4/refs/store_train.jsonl --workers 2
p4_refs.py summary .work/p4/refs/store_*.jsonl --json <isaac-rl>/benchmarks/p4_refs_summary.json
# RBPC GPU: chunks of 50 iterations, resumable (state.json), --init from the previous generation's final model
C:\venvs\mcore-isaac\Scripts\python.exe scripts\p4_train.py --gen 1 --iterations 50 --run .work\p4\gen1 `
    --store .work\p4\refs\store_train.jsonl --init .work\p4\gen0\model_<n>.pt
# Gate: held-out set planned fresh, deterministic rollouts, native grading -> <out>/gate.json
C:\venvs\mcore-isaac\Scripts\python.exe scripts\p4_gate.py --gen 1 --ckpt .work\p4\gen1\model_<n>.pt --out .work\p4\gen1\eval
# Publish the run summary, then every visual and page (CPU; CI re-renders, never retrains)
python scripts\p4_publish_run.py --gen 1 --run .work\p4\gen1 --eval .work\p4\gen1\eval
python scripts\p4_render_all.py --cpu ; C:\venvs\mcore-isaac\Scripts\python.exe scripts\p4_render_all.py --gifs
```

## CI runner (RBPC, `isaac-rl-visuals`)

Every image in this README, on the MkDocs pages and in the Plane update files is generated by a script. The CPU
generators run in `cell-render` (ubuntu, every PR). The GPU and Isaac Sim generators run in
`.github/workflows/isaac-rl-visuals.yml` on the RBPC self-hosted runner.

* **Runner:** name `RBPC`, labels `self-hosted, Windows, X64, rbpc, gpu` (matched case-insensitively). Installed in
  `C:\Users\raymo\actions-runner` and started at logon by the per-user scheduled task "MCore GitHub Actions runner". It
  has no admin rights; the workflow needs no elevation. Registered by the owner 2026-12-20.
* **Triggers:** push to `main` (paths: placements, station CAD, the SW-ORC package, isaac-rl outside `img/`) and
  `workflow_dispatch`. Never on pull requests: no fork code runs on the workstation.
* **Resource rules:**
  * Every step runs at BelowNormal priority (WSL calls at `nice 10`), with `TMPDIR` in the checkout's `.work`.
  * The concurrency group `rbpc-gpu` runs one job at a time.
  * The first step waits up to 90 min while a training or evaluation process (`p4_train`, `train_chunks`,
    `p4_eval`, `p4_gate`, `p4_tracking`, `camera_bridge`) holds the GPU, then fails with a message.
* **Environments it uses:** `C:\venvs\mcore-isaac` (Isaac Sim 5.1, Isaac Lab 2.3.2), `C:\venvs\mcore-orc`, WSL2
  `~/venvs/mcore-twin` with the native twin. Windows PowerShell 5.1 (no `pwsh`). After the checkout the job stops if
  the native twin was not built from the checkout's `twin-native` source (`tools/rbpc_twin_check.py`; a 2026-12-19
  build answered the parity states with the twin before #111 and gave 55 false negatives). Rebuild:
  [RBPC runner runbook](../../../../../../../docs/operations/rbpc-actions-runner.md#rebuild-the-native-twin).
* **Phase 3 runs the parity check every time** (the order of the Phase 3 "How to run (RBPC)" above): the twin pack,
  the 500 parity states with the native twin's answers (WSL), `verify_p3_clearance.py` (writes
  `benchmarks/p3_clearance_parity.json` and `outputs/p3/parity_raw.json`, which the parity plot reads; exit 1 on a
  false negative, a rule mismatch or a missing pair, so a failing parity is never committed), the CMDP episode, the
  visuals and `write_p3_report.py`. `tools/tests/test_isaac_rl_workflow_outputs.py` (CI) fails when a generator reads
  an `outputs/` file that no earlier step writes.
* **Output:** one commit per run with the images and benchmark JSON that changed ("Update isaac-rl visuals
  [skip ci]"). Training is never re-run: Phase 4 visuals come from the committed `runs/p4/` summaries.
  * "Changed" means beyond run-to-run noise. `tools/visuals_dedupe.py` restores the files that differ only by noise:
    timestamps, SHAs, wall times and VRAM readings in the benchmarks, small float differences (wider for the
    Monte-Carlo cam-scope results in `p2b_cameras.json`), and faint pixel noise in the renders.
  * The live camera GIFs move the scene by wall-clock time, and the lid animation quantises each frame to its own
    palette, so their frames never repeat. They are compared by their time-averaged image.
  * The three camera stills (`img/p2b_cam_*_frame.png`, `img/p2b_cam_up_soic8.png`) are deterministic. Each one is
    rendered until the frame stops changing, with the exposure taken from that same frame (`IsaacCamera.settle`).
    An exposure from an earlier frame once wrote the SOIC-8 still at 0.6x brightness.
  * The cam-scope registration and autofocus results and the cam-up part measurements are deterministic. All their
    noise is seeded, and `--phase scope` and `--phase up` warm the renderer up (16 and 64 renders,
    `IsaacCamera.warm_up`) before the first measurement. `--phase up` also makes one unmeasured pass over the parts,
    then measures each part from one settled frame (`IsaacCamera.settle`). Before, the first renders after attaching the camera set the scope white level to
    one of two values, which moved the autofocus 3 sigma by up to 7 %.
  * A pass flag, a count or an input hash that changes is always committed.
  * A run with unchanged inputs commits nothing.
* **Not generated by CI yet:** `img/p2b_sw_ui_live_cam_scope.png` and `img/p2b_sw_ui_live_cam_spare.png`. They are
  SW-UI screenshots of the live view and need SW-ORC, the bridge and a browser running together.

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
│   ├── frame_wire.py                    # P2b camera frame wire format shared with SW-ORC
│   ├── twin_rules.py                    # P3 twin.yaml rules with file:line, rule selection (numpy / torch)
│   ├── surface_samples.py               # P3 point models with covering radii (lower-bound guarantee)
│   ├── twin_pack.py                     # P3 twin pack loader (stale check) and moving-body models
│   ├── safety_spec.py                   # P3 SAF-HAZ / ICD-09 / ADR-0019 invariants with file:line (KE cap UNVERIFIED)
│   ├── cmdp_spec.py                     # P3 CMDP spaces, rewards, barriers, costs, terminations (numpy / torch)
│   ├── p4_spec.py                       # P4 generations, gates, DR with sources, PPO, Lagrangian (CI-tested)
│   ├── rl/                              # P4 Isaac Lab, RBPC only
│   │   ├── tasks.py                     #   episodes from the reference store; held-out evaluation in order
│   │   └── transit_env.py               #   ManagerBasedRLEnv MCoreArmTransit-v0
│   └── gpu/                             # P3 torch + Warp, RBPC only (not imported in CI, omitted from coverage)
│       ├── clearance.py                 #   GPU twin-rule evaluator
│       ├── warp_query.py                #   Warp BVH lower-bound kernels
│       ├── cmdp_core.py                 #   vectorised CMDP core (actions, wafer model, interlocks, reward, costs)
│       ├── transit_core.py              #   P4 reference tracking, bounded residual, DR, vacuum faults, statistics
│       └── isaaclab_env.py              #   Isaac Lab DirectRLEnv (PhysX B601-DM + core)
├── scripts/
│   ├── setup_rbpc.ps1                   # Idempotent native Windows 11 RBPC provisioning script
│   ├── smoke_bench.py                   # Phase 0 headless 1,024-env Isaac Lab + RSL-RL benchmark
│   ├── export_isaac_usd.py              # Phase 1 deterministic CAD-to-USD builder (5 USD assets)
│   ├── verify_fk_parity.py              # Phase 1 100-pose FK & 4-mechanism PhysX parity check
│   ├── render_p1_views.py               # Phase 1 Isaac Sim RTX verification PNG renderer
│   ├── verify_p2_physics.py             # Phase 2 PhysX 5 validation suite (Tests A, B, C + plots)
│   ├── render_p2_contact.py             # Phase 2 Isaac Sim RTX wafer-on-fork pad contact renderer
│   ├── verify_mechanisms.py             # P2b Step 0 dynamic stroke of the 4 mechanisms (colliders + gravity on)
│   ├── render_p2b_lids.py               # P2b Step 0 before/after lid renders, stroke plots and GIFs (--lid)
│   ├── render_p3_step0.py               # P3 Step 0: the CTS-SPN / park cradle overlap (before)
│   ├── render_p3_step0_after.py         # P3 Step 0: before/after plan + elevation, sections at the cantilevers
│   ├── camera_rig.py                    # P2b RTX camera prims, targets, SW-VIS IsaacCamera / IsaacStage adapters
│   ├── verify_p2b_cameras.py            # P2b SW-VIS registration + autofocus, cam-up parts, sample frames, report
│   ├── camera_bridge.py                 # P2b realtime 3-camera stream to the SW-ORC frame hub (GPU sensor model)
│   ├── export_twin_pack.py              # P3 twin geometry for the GPU evaluator (runs with mcore_orc, WSL)
│   ├── p3_parity_states.py              # P3 500 boundary-weighted states + native twin answers (WSL)
│   ├── verify_p3_clearance.py           # P3 parity per rule class, disagreement, throughput (GPU)
│   ├── p3_vendor_gap.py                 # P3 finding: point model vs vendor link meshes (GPU)
│   ├── p3_cmdp_episode.py               # P3 sample episode with barrier potentials + core throughput (GPU)
│   ├── p3_isaaclab_smoke.py             # P3 Isaac Lab DirectRLEnv run, env-steps/s and VRAM (Isaac Sim)
│   ├── render_p3_visuals.py             # P3 parity plot, clearance heat map, episode GIF
│   ├── write_p3_report.py               # P3 benchmarks/p3_clearance_parity.md from the JSON results
│   ├── bench_tiled_camera.py            # P2b Isaac Lab TiledCamera 128 x 128 throughput at 64-256 envs
│   ├── p4_train.py                      # P4 RSL-RL PPO + Lagrangian, chunked and resumable, metrics.jsonl
│   ├── p4_eval.py                       # P4 deterministic rollouts on the held-out pairs (records for the native check)
│   ├── p4_gate.py                       # P4 gate: held-out planned fresh (WSL), rollouts (GPU), native grading (WSL)
│   ├── p4_publish_run.py                # P4 run summary into runs/p4/gen<g>/ (metrics, eval, rollouts, manifest)
│   ├── p4_plots.py                      # P4 training curves and diagnostics
│   ├── p4_rollout_gif.py                # P4 rollout GIF: reference vs executed path, native verdicts
│   ├── p4_stall.py                      # P4 Gen 0 stall figure (decision C+A)
│   ├── p4_straight_baseline.py          # P4 straight-line baseline of the stall (GPU)
│   ├── p4_vacuum_envelope.py            # P4 vacuum-loss physics envelope
│   ├── p4_report.py                     # P4 gate report, MkDocs page, Plane update files
│   └── p4_render_all.py                 # P4 CI entry point (--cpu, --gifs)
├── runs/p4/                             # P4 committed run summaries (no checkpoints; CI re-renders from these)
├── benchmarks/
│   ├── p0_rbpc_baseline.{json,md}       # Phase 0 RBPC telemetry & compatibility baseline
│   ├── p1_usd_manifest.json             # Phase 1 USD build manifest + drift hashes
│   ├── p1_fk_parity.{json,md}           # Phase 1 100/100 FK & 4/4 mechanism parity evidence
│   ├── p2_physics_validation.{json,md}  # Phase 2 PhysX 5 Tests A, B, C validation evidence
│   ├── p2b_mechanism_stroke.{json,md}   # P2b Step 0 dynamic mechanism stroke
│   ├── p2b_cameras.{json,md}            # P2b camera verification, sources, Plane-vs-repo, stream
│   ├── p2b_stream{,_ui}.json            # P2b bridge loop timing and SW-UI fps / latency
│   ├── p2b_tiled_camera.json            # P2b TiledCamera throughput
│   ├── p4_gates.{json,md}               # P4 generation gates (generated)
│   ├── p4_refs_summary.json             # P4 reference store precompute report
│   ├── p4_straight_baseline.json        # P4 straight-line baseline (Gen 0 stall)
│   └── p4_vacuum_envelope.json          # P4 vacuum-loss envelope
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
    ├── test_cameras.py                  # GPU-free CI tests for camera specs, sensor model, targets, wire format
    └── test_p4_spec.py                  # GPU-free CI tests for the P4 spec (DR sources, generations, Lagrangian)
```
