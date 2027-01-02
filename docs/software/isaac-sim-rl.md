# Isaac Sim & Isaac Lab RL arm motion (`isaac-rl`)

Plane: [MCORE-262](https://plane.raybello.com/voltpak/browse/MCORE-262/) (Phase 0),
[MCORE-263](https://plane.raybello.com/voltpak/browse/MCORE-263/) (Phase 1),
[MCORE-264](https://plane.raybello.com/voltpak/browse/MCORE-264/) (Phase 2),
[MCORE-270](https://plane.raybello.com/voltpak/browse/MCORE-270/) (Phase 2b),
[MCORE-265](https://plane.raybello.com/voltpak/browse/MCORE-265/) (Phase 3),
[MCORE-266](https://plane.raybello.com/voltpak/browse/MCORE-266/) (Phase 4),
[MCORE-267](https://plane.raybello.com/voltpak/browse/MCORE-267/) (Phase 5),
[MCORE-268](https://plane.raybello.com/voltpak/browse/MCORE-268/) (Phase 6),
[MCORE-269](https://plane.raybello.com/voltpak/browse/MCORE-269/) (Phase 7) ·
Epic: [MCORE-261](https://plane.raybello.com/voltpak/browse/MCORE-261/) ·
Decision: [ADR-0025](../../00-program/decisions/ADR-0025-isaac-sim-rl-arm-motion.md)

This page is an index for the NVIDIA Isaac Sim + Isaac Lab RL arm-motion pipeline that ships in
`platform/software/units/orchestrator/04-build/src/isaac-rl/`
([README](../../platform/software/units/orchestrator/04-build/src/isaac-rl/README.md)).
Full technical detail lives there; this page links the key artefacts and summarises the
current status of each phase.

---

## Purpose and safety invariant

Isaac Sim + Isaac Lab add three capabilities that the deterministic geometric twin alone cannot
provide:

1. **PhysX 5 wafer-on-fork contact physics** — slip, tilt, vacuum retention/release, seat-pin capture.
2. **RTX camera simulation** — physically based `PRS-OPT`, `FDR-UPC`, and `cam-spare` sensors
   synchronised with the USD cell scene.
3. **CMDP RL arm-motion policies** — vectorised PPO / Lagrangian CMDP training with progressive
   curriculum (Phases 3–7).

**Hard safety invariant (ADR-0025):** No RL policy output ever reaches the `reBot B601-DM` without
passing through the authoritative `mcore_orc.twin` / C++ `mcore_twin_native` collision/clearance
shield (`SIM_EXCLUSIONS = ()`, `SW-ORC-R37`, `SW-ORC-R38`). Hardware interlocks (`ELC-PWR`, `SAF-HAZ`,
ADR-0014, ADR-0019) are strictly independent of both SW-ORC and any RL policy.

---

## Phase status

| Phase | Plane | Merged | Scope |
|---|---|---|---|
| **Phase 0** | [MCORE-262](https://plane.raybello.com/voltpak/browse/MCORE-262/) | PR #99 | RBPC provisioning & ADR-0025 baseline |
| **Phase 1** | [MCORE-263](https://plane.raybello.com/voltpak/browse/MCORE-263/) | PR #100 | Deterministic CAD-to-USD pipeline, articulated 30-unit cell, 100-pose FK parity |
| **Phase 2** | [MCORE-264](https://plane.raybello.com/voltpak/browse/MCORE-264/) | PR #101 | PhysX 5 TGS wafer-on-fork slip/tilt, dual-regime vacuum retention, B601-DM dynamics |
| **Phase 2b** | [MCORE-270](https://plane.raybello.com/voltpak/browse/MCORE-270/) | PR #105 | Step 0 lid/dock/gate_check fixes; realtime RTX cameras (`PRS-OPT`, `FDR-UPC`, `cam-spare`), SW-VIS on rendered frames, live SW-ORC/SW-UI bridge |
| **Phase 3** | [MCORE-265](https://plane.raybello.com/voltpak/browse/MCORE-265/) | PR #106 | GPU twin-rule evaluator (0 false negatives vs `mcore_twin_native`), SAF-HAZ / ICD-09 invariants, CMDP core and Isaac Lab env; Step 0 (CTS lid vs park cradle) resolved by ARM-INT option A′ ([MCORE-240](https://plane.raybello.com/voltpak/browse/MCORE-240/)) |
| **Phase 4** | [MCORE-266](https://plane.raybello.com/voltpak/browse/MCORE-266/) | PRs #138, #147, #148 | `MCoreArmTransit-v0` (Isaac Lab, RSL-RL PPO + Lagrangian), `mcore-rl` framework, Gen 0–4 curriculum & full DR passing fresh split gates, pure-NumPy SW-ORC `rl-policy` export; results on [Isaac Sim RL training](isaac-sim-rl-training.md) |
| **Phase 5** | [MCORE-267](https://plane.raybello.com/voltpak/browse/MCORE-267/) | PR #149 | Immutable Draft 2020-12 `model_manifest.schema.json` validated in CI, append-only promotion/rollback CLI (`models validate / promote / rollback / archive`), `mcore-rl reproduce --verify-only` / `--execute`, durable SHA-256 archive (`C:\Users\raymo\mcore-artifacts\isaac-rl\`) |
| **Phase 6** | [MCORE-268](https://plane.raybello.com/voltpak/browse/MCORE-268/) | PR #150 | Zero-trust independent validation harness (AST-checked in CI), SW-ORC planner v5 joint-margin tracking buffer (`Twin.JOINT_PLAN_MARGIN_DEG = 1.0°`, `PLAN_RULES_VERSION = "5"`, v4→v5 compatibility certificate), Canonical Recipe Suite (`99/99` pass @ 240 Hz), 10,000-episode paired MC stress suite on fresh unseen store `heldout_phase6_s39266`, Option A `mcore_twin_native` C++ parity (**PASS `25/25`**: `0` collisions, `0` normal lift-off drops, `0/9,349` non-vacuum-fault `wafer_lost_off_fork`, `0` twin/joint/singularity violations with `min_joint_margin = 12.02°`, `0` GPU-pass/native-fail; unmitigated vacuum-loss wafer loss reported in full as non-gating per owner decision `2027-01-01`; `gen4/v1` remains `candidate`, `DEFAULT="classic"`) |
| **Phase 7** | [MCORE-269](https://plane.raybello.com/voltpak/browse/MCORE-269/) | this PR | Deterministic `SW-ORC` runtime safety shield (`mcore_orc.shield`, `policy_loader`), pure-NumPy `mcore-rl-numpy-mlp-v1` inference (`p50=0.0637 ms`, `p99=0.0984 ms < 1 ms`, zero ONNX Runtime), `15/15` (`100%`) fault interception with deterministic `classic` fallback / Cat 1 safe hold, `0/216` (`0.00%`) shielded dry-run rejections (`68` canonical legs + `e2e-smoke` + `tv1`), `SW-UI` live shield telemetry & dry-run preview (`ShieldPanel.tsx`), and `mcore-rl commission` sim-to-real commissioning protocol (`DEFAULT="classic"`, `gen4/v1` stays `candidate`) |

---

## Key files

| File | What it is |
|---|---|
| [`README.md`](../../platform/software/units/orchestrator/04-build/src/isaac-rl/README.md) | Full technical documentation for all merged phases |
| [`benchmarks/p0_rbpc_baseline.md`](../../platform/software/units/orchestrator/04-build/src/isaac-rl/benchmarks/p0_rbpc_baseline.md) | Phase 0 RBPC provisioning & benchmark report |
| [`benchmarks/p1_fk_parity.md`](../../platform/software/units/orchestrator/04-build/src/isaac-rl/benchmarks/p1_fk_parity.md) | Phase 1 FK parity: 100/100 poses, 4/4 articulated mechanisms |
| [`benchmarks/p2_physics_validation.md`](../../platform/software/units/orchestrator/04-build/src/isaac-rl/benchmarks/p2_physics_validation.md) | Phase 2 PhysX 5 wafer contact validation report |
| [`benchmarks/p2b_mechanism_stroke.md`](../../platform/software/units/orchestrator/04-build/src/isaac-rl/benchmarks/p2b_mechanism_stroke.md) | Phase 2b Step 0: lids and shutter stroked with colliders and gravity on |
| [`benchmarks/p2b_cameras.md`](../../platform/software/units/orchestrator/04-build/src/isaac-rl/benchmarks/p2b_cameras.md) | Phase 2b cameras: SW-VIS on rendered frames, cam-up parts, live stream, sources |
| [`benchmarks/p3_clearance_parity.md`](../../platform/software/units/orchestrator/04-build/src/isaac-rl/benchmarks/p3_clearance_parity.md) | Phase 3: evaluator parity per rule class, throughput, rule and safety source tables, twin point-model finding |
| [`benchmarks/p6_validation_gen4_v1.md`](../../platform/software/units/orchestrator/04-build/src/isaac-rl/benchmarks/p6_validation_gen4_v1.md) | Phase 6: independent zero-trust validation scorecard (`25/25` PASS, 10k MC + C++ parity) |
| [`benchmarks/p7_shield_validation.md`](../../platform/software/units/orchestrator/04-build/src/isaac-rl/benchmarks/p7_shield_validation.md) | Phase 7: deterministic runtime safety shield latency (`p99=0.0984 ms`), `15/15` fault audit, and `0/216` shielded dry-run report |
| [`mcore_isaac_rl/`](../../platform/software/units/orchestrator/04-build/src/isaac-rl/mcore_isaac_rl/) | Pure-Python package (GPU-free parts tested in core CI; `gpu/` runs on RBPC only) |
| [`scripts/`](../../platform/software/units/orchestrator/04-build/src/isaac-rl/scripts/) | Reproducible RBPC scripts: USD export, FK verify, physics validate, renders |
| [`tests/`](../../platform/software/units/orchestrator/04-build/src/isaac-rl/tests/) | GPU-free CI tests run in `code-units.yml` |

---

## Phase 1 renders

Phase 1 rendered on RBPC with Isaac Sim 5.1.0 RTX:

![Cell ISO closed](../../platform/software/units/orchestrator/04-build/src/isaac-rl/img/p1_cell_iso_closed.png)
*30-unit cell, all lids closed.*

![Cell ISO open lids](../../platform/software/units/orchestrator/04-build/src/isaac-rl/img/p1_cell_iso_open_lids.png)
*Cell with station lids open.*

![ARM-WEE fork close-up](../../platform/software/units/orchestrator/04-build/src/isaac-rl/img/p1_arm_wee_closeup.png)
*`ARM-WEE` vacuum fork in the articulated USD assembly.*

---

## Phase 2 renders

![P2 tilt-slip validation](../../platform/software/units/orchestrator/04-build/src/isaac-rl/img/p2_tilt_slip_validation.png)
*PhysX 5 wafer slip/tilt onset vs. analytical prediction (Test A, B).*

![P2 wafer-fork contact](../../platform/software/units/orchestrator/04-build/src/isaac-rl/img/p2_wafer_fork_contact.png)
*Wafer settled on three separate ESD-PEEK pad colliders (WEE-P01..P03).*

---

## Phase 2b · RTX cameras and the live camera bridge

![Step 0: CUR-HOT hinge and mechanism strokes, before / after](../../platform/software/units/orchestrator/04-build/src/isaac-rl/img/p2b_step0_lids_before_after.png)
*Step 0: the CUR-HOT lid now turns about its hinge pin; WET-BNC and WET-EXH hold under gravity. The CTS-SPN lid,
blocked here by an ARM-INT park-cradle column, strokes since Phase 3 Step 0 (below).*

### What runs where

```text
 RBPC (Windows 11, RTX 5070 Ti)                    SW-ORC host (Linux / WSL / cell PC)          operator browser
 ┌──────────────────────────────────┐   TCP 5571   ┌─────────────────────────────────┐  HTTP/WS  ┌──────────────┐
 │ Isaac Sim: mcore_cell.usd        │ ──────────▶ │ mcore-orc serve --sim           │ ────────▶ │ SW-UI camera │
 │  cam-scope  cam-up  cam-spare    │ gray8 frames │   --isaac-cameras 0.0.0.0:5571  │ /ws/camera│ inset: fps,  │
 │  RTX render -> sensor model (GPU)│ + glass time │ frame hub -> PNG, /ws/camera,   │  /{role}  │ latency      │
 │  camera_bridge.py                │              │ /cameras/stats                  │           │              │
 └──────────────────────────────────┘              └─────────────────────────────────┘           └──────────────┘
```

Without the bridge SW-ORC keeps its synthetic camera frames; nothing else changes.

### Setup

1. Provision RBPC once: `isaac-rl/scripts/setup_rbpc.ps1` (Isaac Sim, Isaac Lab and PyTorch in `C:\venvs\mcore-isaac`,
   outside the repository).
2. Build the USD cell from the CAD: `isaac-rl/scripts/export_isaac_usd.py` (writes the git-ignored `outputs/usd/`).
3. Check the cell: `verify_fk_parity.py` (arm and mechanism kinematics), `verify_mechanisms.py` (lids and shutter
   stroked with collisions and gravity on), `verify_p2_physics.py` (wafer on the fork, every hand-off seat).

### Cameras

| Role | Unit | Model in Isaac Sim | Key numbers (read from the unit's files) |
|---|---|---|---|
| `cam-scope` | PRS-OPT | orthographic (telecentric 10× objective), pupil light | 2448 × 2048, 0.345 µm/px, FOV 0.845 × 0.707 mm, NA 0.28, 590 nm |
| `cam-up` | FDR-UPC | pinhole at the lens principal plane, LED ring | 1456 × 1088, 4.929 µm/px, FOV 7.18 × 5.36 mm, f/8, WD 42 mm |
| `cam-spare` | none | wide-angle RGB pinhole, RTX tone mapper, lit by the FRM-ENC amber strips | **UNVERIFIED** (no part in the repo): 1280 × 720, 30 fps |

Every cam-scope and cam-up frame passes the same sensor model as SW-VIS's simulator: pixel area, diffraction and
defocus blur (defocus from the rendered depth), distortion, exposure, shot and read noise, 12 bits. cam-spare is a
colour camera: RTX's tone-mapped image with sensor noise per channel.

### Run the cameras and the bridge

```powershell
$env:CUDA_VISIBLE_DEVICES = "0"; $env:OMNI_KIT_ACCEPT_EULA = "YES"
$I = "platform\software\units\orchestrator\04-build\src\isaac-rl\scripts"
C:\venvs\mcore-isaac\Scripts\python.exe $I\verify_p2b_cameras.py --phase scope   # SW-VIS on rendered frames
C:\venvs\mcore-isaac\Scripts\python.exe $I\verify_p2b_cameras.py --phase up      # cam-up parts
C:\venvs\mcore-isaac\Scripts\python.exe $I\verify_p2b_cameras.py --phase frames  # sample frames into img/
```

Live stream into the operator UI:

```sh
# SW-ORC host (needs the FW-IO simulator, so Linux: WSL on RBPC works)
mcore-orc serve --sim --host 0.0.0.0 --isaac-cameras 0.0.0.0:5571 --ui-dir platform/software/units/operator-ui/02-design/app/out
```

```powershell
# RBPC
C:\venvs\mcore-isaac\Scripts\python.exe $I\camera_bridge.py --hub 127.0.0.1:5571 --seconds 600
```

Open the SW-UI, log in, and pick a camera in the inset: it shows `<fps> fps · <latency> ms`, measured per frame from
the frame's glass time to the moment it is drawn. `GET /api/v1/cameras/stats` gives the rates on the SW-ORC side.
Keep the bridge, SW-ORC and the browser on one host when you read the latency (one clock).

### Measured on RBPC

Full tables, sources and limits: [`benchmarks/p2b_cameras.md`](../../platform/software/units/orchestrator/04-build/src/isaac-rl/benchmarks/p2b_cameras.md).

* SW-VIS registration on rendered cam-scope frames: largest fiducial error **0.21 µm** (limit 1.0 µm).
* SW-VIS autofocus on rendered frames: **0.53 µm** 3σ over 30 runs (limit 1 µm).
* cam-up resolves an 0402, an SOIC-8 (8 of 8 leads, pitch within 0.6 px) and a 4 × 4 mm die (edge within 0.3 px).
* Live streams in the real SW-UI, all three at once: cam-scope **32.0 fps, 15 ms**, cam-up **32.0 fps, 16 ms**,
  cam-spare **30.8 fps, 25 ms** glass-to-UI (p50; p95 ≤ 28 ms). Targets: ≥ 30 fps, < 50 ms.
* Isaac Lab TiledCamera mode (128 × 128 RGB + depth per env, for vision-in-the-loop RL): 64 envs 3 239 env-frames/s
  at 6.2 GiB, 256 envs **9 110 env-frames/s** (35.6 steps/s) at 7.1 GiB VRAM.

![cam-scope: ICD-05 global cross on Au](../../platform/software/units/orchestrator/04-build/src/isaac-rl/img/p2b_cam_scope_frame.png)

![cam-up: SOIC-8 on the bright-field ring](../../platform/software/units/orchestrator/04-build/src/isaac-rl/img/p2b_cam_up_soic8.png)

![cam-spare: cell overview](../../platform/software/units/orchestrator/04-build/src/isaac-rl/img/p2b_cam_spare_frame.png)

![SW-UI with the live cam-scope stream](../../platform/software/units/orchestrator/04-build/src/isaac-rl/img/p2b_sw_ui_live_cam_scope.png)

![SW-UI with the live cam-spare stream](../../platform/software/units/orchestrator/04-build/src/isaac-rl/img/p2b_sw_ui_live_cam_spare.png)

### Limits to keep in mind

* RTX renders geometric optics. Diffraction and depth of field come from the sensor model's Gaussian, so autofocus
  tests SW-VIS's sweep, not the real lens.
* Material reflectances other than Au (0.9, PRS-OPT photon budget) have no source in the repo yet; nor has the
  light output of the FRM-ENC strips (specified as 9 W electrical).
* cam-spare is a placeholder camera until a unit owns it.
* The CTS-SPN lid strokes in the physics cell since Phase 3 Step 0 (ARM-INT outboard park-cradle support).

---

## Phase 3 · GPU clearance evaluator, safety invariants and CMDP

**What it is.** The SW-ORC twin rules (`twin.yaml`, `selfcol.py`) and the ARM-INT singularity floor, evaluated for
thousands of simulated cell states at once on the RBPC GPU, plus the SAF-HAZ / ICD-09 safety invariants and the
constrained MDP (CMDP) that Phase 4 trains on. Every rule and safety number is read from its source file at run
time and reported with `file:line`; the kinetic-energy cap has no source and is marked UNVERIFIED (its cost is off).

**It is a training aid, not a shield.** The authoritative check stays `mcore_orc.twin` / `mcore_twin_native`
(ADR-0025). Nothing in `isaac-rl` sends anything to the arm; a policy's targets go through the twin, and the
hardware chain (ELC-PWR / SAF-HAZ) is independent of both. The evaluator refuses a `twin.yaml` with provisional
exclusions and returns lower bounds of every distance, so it is stricter than the twin, never laxer.

### What runs where

| Step | Where | Why |
|---|---|---|
| `export_twin_pack.py`, `p3_parity_states.py` | WSL2 Ubuntu on RBPC (`~/venvs/mcore-twin`) | `mcore_twin_native` needs Coal, which has Linux and macOS wheels only |
| `verify_p3_clearance.py`, `p3_vendor_gap.py`, `p3_cmdp_episode.py`, `render_p3_visuals.py` | RBPC, `C:\venvs\mcore-isaac`, GPU 0 | torch + NVIDIA Warp |
| `p3_isaaclab_smoke.py` | RBPC, Isaac Sim / Isaac Lab | PhysX B601-DM articulation in a `DirectRLEnv` |

Commands: [isaac-rl README, Phase 3](../../platform/software/units/orchestrator/04-build/src/isaac-rl/README.md).

### Measured on RBPC (RTX 5070 Ti)

* **Parity, 500 states weighted toward the rule boundaries: 0 false negatives in every rule class**, 0 rule-selection
  mismatches, 0 twin pairs unchecked. State level: 378 true positives, 4 false positives, 0 false negatives, 118 true
  negatives. Where the twin is under its rule the two distances agree within 0.54 mm (evaluator never more than
  0.06 mm above the twin), except the enclosure roof panel with the FFU opening (evaluator up to 5.5 mm stricter).
* **Throughput:** evaluator 643 / 828 states/s at 256 / 1024 envs on boundary-heavy states (906 MiB); CMDP core
  1 635 / 3 323 env-steps/s; Isaac Lab env with the PhysX arm 697 / 1 510 env-steps/s (5.0 GB of GPU 0). The native twin
  checks 39 states/s (one pose per call, one thread).
* **True wafer** 0.550 mm (`wee_params.WAFER_T_MAX`) for clearance, not the 1.0 mm PhysX contact hull.

![Parity](../../platform/software/units/orchestrator/04-build/src/isaac-rl/img/p3_parity.png)

![Clearance field](../../platform/software/units/orchestrator/04-build/src/isaac-rl/img/p3_clearance_heatmap.png)

![CMDP sample episode with barrier potentials](../../platform/software/units/orchestrator/04-build/src/isaac-rl/img/p3_episode_barrier.gif)

### Findings to keep in mind

* **Fixed in [MCORE-271](https://plane.raybello.com/voltpak/browse/MCORE-271/): the twin's link model vs the vendor
  link meshes.** The ARM-INT point model does not enclose the vendor meshes (up to 28.8 mm on link2), and the twin
  used to pass 15 pairs on the parity states whose vendor mesh was under the rule. The twin (Python and native) now
  checks an enclosing hull and, where it is under the rule, both models: 0 such pairs; check_path speed unchanged,
  planner +8 % native. The evaluator follows and keeps 0 false negatives.
* **CRLF hashes on Windows checkouts** sent the twin to the coarser GLB fork and made the stored transits look stale;
  fixed in SW-ORC (`paths.text_bytes`).
* **CTS-SPN lid (Step 0): resolved.** The owner chose option A′ (2026-12-19): the ARM-INT park cradle keeps its
  seats and stands on one outboard column at deck (618, 346) with two cantilevers above the CTS and FDR height caps
  ([MCORE-240](https://plane.raybello.com/voltpak/browse/MCORE-240/); ICD-01 named exception, PGM-REQ). 0 mm³ with
  every unit, the lid at 0–55 mm included; the CTS lid strokes **99.999 %** with colliders on
  (`benchmarks/p2b_mechanism_stroke.md`); SW-ORC re-planned the stored transits.

  ![Step 0 before / after](../../platform/software/units/orchestrator/04-build/src/isaac-rl/img/p3_step0_before_after.png)
  ![CTS-SPN lid stroke 0-55-0 mm, colliders on](../../platform/software/units/orchestrator/04-build/src/isaac-rl/img/p3_step0_cts_lid_stroke.gif)
* **Step 0b of Phase 4 ([MCORE-266](https://plane.raybello.com/voltpak/browse/MCORE-266/)): three shield fixes
  before training.** The parity rerun at the PR #109 cradle found a part (the C15 spigot) wholly inside a link's
  convex check hull passing at 11.91 mm with the link mesh at 2.56 mm; hull bounds now test containment. The twin
  drew the wafer and tines level at the TCP, so the evaluator and the CMDP saw a level paddle everywhere; the paddle
  frame is now rigid on the flange in the twin, the native twin and the evaluator. The owner bounded the paddle tilt
  with a wafer to 30° (`twin.yaml rules.wafer_paddle_tilt_deg`): a twin rule for both checkers and the planners, and a
  CMDP cost (`PADDLE_TILT`). Wafer transits run through a level wafer hub; e2e-smoke and both TV-1 recipes plan at
  30°. SW-ORC also checks the carried tool on rack and dock tool changes now. Details: SW-ORC design 8.10 and
  `benchmarks/p3_clearance_parity.md` section 4b.

  ![Transit hub and level wafer hub with a wafer](../../platform/software/units/orchestrator/04-build/src/isaac-rl/img/p3_wafer_hub.png)
  ![A stored wafer leg through the wafer hub](../../platform/software/units/orchestrator/04-build/src/isaac-rl/img/p3_wafer_leg.gif)
* **Phase 4 evaluation exit criterion (coordinator, 2026-12-20).** Every evaluated rollout is graded by
  `mcore_twin_native`. Its online `check_path` samples at 4 mm of TCP chord, while a link point can move up to about
  7–8 mm per sample interval, more than the 3 mm `tool_own_station` rule. So the evaluation applies the interval proof
  of `twin-native/bench/sampling_gap.py` to every rollout: an interval is proven contact-free when every moving-body
  point travels less than the clearance measured at its start, else it is bisected and re-checked down to 0.05 mm of
  arc. The report states how many intervals were bisected (or shows the evaluation equivalent to this proof).

## Phase 4 · `MCoreArmTransit-v0` training

The training harness, the generation gates, the curves, the rollout GIFs, the DR table, the vacuum-loss envelope and
the interval-proof counts are on **[Isaac Sim RL training](isaac-sim-rl-training.md)**. That page is generated by
`isaac-rl/scripts/p4_report.py` from the committed run summaries (`isaac-rl/runs/p4/`) and never edited by hand.

* **Gen 0 stall, then decision C+A (coordinator, 2026-12-20).** A scalar-margin actor on random pairs reached 56 %
  at a 92 deg goal distance, against 64 % for the straight joint line alone (84 % at 30 deg, 47 % at 180 deg). It
  could not learn the detours the enclosure walls demand.
  * Gen 0 now trains on pairs whose straight line the native twin proves clean.
  * Gen 1-4 track a reference from the SW-ORC planner (`Cell.plan_transit`: candidates, then `rrt_connect` plus
    shortcut), proven by the native interval proof, with a bounded residual of 3 deg per joint plus a speed along
    the reference.
  * The **executed** path is graded.
* **Held out:** random pairs of another seed, every stored transit leg and every recipe transit leg. The policy
  never trains on them, and their references are planned fresh at each gate.
* **Gen 4 against the planner:** per leg, the executed time against the planner path's time with the cell's timing
  law (`ArmDriver.estimate_s`), planning time stated apart.
* **Margin gate of the Gen 0-2 residual and its GPU-over-native gap
  ([MCORE-274](https://plane.raybello.com/voltpak/browse/MCORE-274/)).** The residual is bounded by the reference's
  GPU margin ahead, divided by S = 62.8 mm per degree of offset.
  * That is a bound at the sampled profile points only (every 1.5 deg), not between them. On recipe-0018 the exact
    static margin drops from 3.4 to 2.2 mm within 0.2 deg (refine 100 mm: worst -0.91 mm on 7 episodes).
  * The Gen 1 and Gen 2 safety results rest on the native grading with the interval proof, not on the gate. The GPU margin is a lower bound on the twin's model
  distances: the largest gap is +0.028 mm static and never above 0 for self pairs, over 36,097 poses (278 references
  plus 4,000 random cell poses). The gate subtracts 0.1 / 0 mm.
  * The first bench's 16.3 mm compared against the hull lower bounds the twin reports where a pair clears its rule.
  * The gate is active on 100 % of steps, so the Gen 1 residual contributes nothing (cycle 4.82 s against 4.75 s at
    zero offset). The limits are the evaluator's 5 mm refine margin and the SELF_NEAR link pairs, not the gap.
  * Figure: `isaac-rl/img/p4_margin_gap.png`. Details: the isaac-rl README, Phase 4.
* **Speed only from Gen 3, against a classic baseline (owner decision 2026-12-20; ADR-0025 amendment).** From Gen 3
  the policy outputs only the timing along the planned, twin-checked reference; the arm follows the path exactly.
  * **The comparison:** Gen 4 must be at least as fast as TOPP-RA (time-optimal path parameterization,
    `mcore_isaac_rl/topp.py`, `scripts/p4_baseline.py`) on the same held-out legs. Both run under the same limits
    (joint speed, path acceleration, corner jump, TCP cap, B601-DM torques, wafer no-slip, 30 deg tilt) and are
    played back through the same drive in PhysX and graded natively.
  * **The rule:** if the policy is not faster, the runtime uses the baseline.
  * **Figure:** `isaac-rl/img/p4_timing_<tag>.png`.
* **Gen 2 vacuum regime and the safe stop (coordinator 2026-12-21).** On every wafer leg (152), vacuum on passes
  natively (0 red).
  * **The Gen 2 policy's recovery after a vacuum loss failed:** 0/63 inside the envelope kept the slip within 0.25 mm,
    and 8 ended in a native collision from off-path leveling.
  * **The safe stop replaces it from Gen 3:** after a detected loss the arm decelerates along the reference and holds;
    there is no off-path motion.
  * **Exposure:** the paddle spends 54-85 % of wafer transit time above the friction angle, where a loss slides the
    wafer whatever the arm does. Under the safe stop, 96 of 152 losses put the wafer off the fork.
  * **Unmitigated case:** the vacuum force vanishes at the loss. The owner prevents vacuum loss with a more robust
    vacuum supply (a separate change); the fork is not redesigned.
  * **Open:** SW-ORC design Q17 (a recovery path). The SAF-HAZ FMEA has no row for the wafer
    leaving the paddle in transit.
  * **Figures:** `isaac-rl/img/p4_gen2_vacuum_regime.png`, `p4_tilt_exposure.png`.
* **The GPU success flag (coordinator 2026-12-21).** A GPU episode counts as a success only with no twin violation,
  red, drop or slip failure, and a GPU margin of at least 1 mm (under it, the native grade decides). The earlier
  at-goal flag over-stated Gen 3 / 4 (98.5-99.0 % -> 85.3-86.8 %); old and new numbers are in
  `isaac-rl/runs/p4/success_rereport.md`.
* **The clearance rules apply to the executed arm (owner decision 2026-12-21).** The SW-ORC planner keeps the
  commanded path at rule + 0.5 mm + the measured tracking displacement per body and speed class (SW-ORC design 8.3,
  Q18). Its source is the DR tracking envelope from `scripts/p4_eval.py --track-stats`.
  * **Drive mode (c), the default** (the integral always on with a leak, plus an online gravity-feedforward scale): the
    largest displacement fell from 10.8 to 2.4 mm.
  * **Hand-offs run in slow zones** (<= 100 mm/s after a 1 s lead-in): <= 0.7 mm.
  * **Figure:** `isaac-rl/img/p4_tracking_envelope.png`.
  * **No training** until the owner has decided the re-plan table (Q18).
* **The store and the grading run in WSL** (`twin-native/bench/p4_refs.py`, `policy_eval.py`); training and the
  rollouts on the RBPC GPU (`scripts/p4_train.py`, `p4_gate.py`).

---

## Phase 5 · Model registry, promotion CLI and reproducibility ([MCORE-267](https://plane.raybello.com/voltpak/browse/MCORE-267/))

Phase 5 turns the committed `models/<task>/gen<N>/<version>/model_card.json` registry into a CI-validated,
cryptographically verifiable lifecycle and reproducibility pipeline without introducing MLflow, DVC, Git-LFS,
ONNX, or TorchScript dependencies (rationale recorded in [Design decisions](../simulation/framework/decisions.md)):

* **Immutable JSON Schema (`model_manifest.schema.json`):** Draft 2020-12 schema validated in `code-units.yml`
  via `mcore-rl models validate`. New `schema_version: 1` cards must record complete provenance (lineage, git commit,
  resolved config SHA-256, `requirements-lock.txt` SHA-256, Isaac/PyTorch/RSL-RL versions, train/gate seeds,
  training host hardware/driver telemetry, USD manifest SHA-256, content-addressed `input_stores`, gate scorecard
  SHA-256, and pure-NumPy export bundle + cross-platform deterministic probe SHA-256). Historical pre-Phase-5 cards
  (`legacy_pre_schema_v1: true`) record `null` with an explicit `not_recorded:` reason for fields not captured at
  training time rather than reconstructing them.
* **Committed registry stages:** `arm_transit/gen4/v1` is at `candidate` (passed both fresh split gates and pure-NumPy
  export verification at current twin hashes), `arm_transit/gen3/v1` is at `staging`, and `arm_transit/gen2/v1` is
  `retired` (superseded pre-#129 geometry `a4c935d2cd3b07d5`, retained for `gen3/v1` parent lineage). Nothing enters
  `production` until a verified Phase 6 scorecard ([MCORE-268](https://plane.raybello.com/voltpak/browse/MCORE-268/)) exists.
* **Registry state vs SW-ORC runtime default:** Promoting a model to `candidate` or `production` updates only
  `model_card.json` and the strictly append-only `models/<task>/registry_state.json` audit log (rollbacks append a new
  record and never rewrite prior history). It never alters `mcore_orc.timing.DEFAULT` (`"classic"`) or switches what
  `SW-ORC` runs.
* **Non-destructive archive (`mcore-rl models archive`):** Copies and SHA-256 verifies checkpoints and run logs into
  `C:\Users\raymo\mcore-artifacts\isaac-rl\` (`MCORE_RL_ARTIFACTS_DIR`), never deletes files, and stops with an error
  if a destination file already exists with a different SHA-256.
* **Reproducibility (`mcore-rl reproduce`):** `--verify-only` runs in CI to verify schema, hashes, lineage, stores,
  and deterministic export probes; `--execute` is refused in CI and runs manually on RBPC (typical cost: 1.1–3.9 GPU-h
  training, ~0.8 GPU-h + ~2.0 WSL CPU-h per split gate, up to ~60.1 CPU-h if re-planning stores; `< 5 s` with
  `--export-only`).

![Model registry lifecycle, append-only promotion and rollback, and reproducibility flow](../simulation/framework/img/model-lifecycle.svg)

See [Models and publishing](../simulation/framework/models-and-publishing.md) and the auto-generated
[Model manifest reference](../simulation/framework/model-manifest-reference.md).

---

## Phase 6 · Independent validation, 10k Monte Carlo stress & C++ twin parity ([MCORE-268](https://plane.raybello.com/voltpak/browse/MCORE-268/))

Phase 6 evaluates the committed pure-NumPy export bundle (`models/arm_transit/gen4/v1/export/weights.npz`) in a
standalone zero-trust harness decoupled from training reward and RL code (`phase6_validator.py`, `scripts/p6_rollout.py`,
`twin-native/bench/p6_native_check.py`, `scripts/p6_plots.py`; AST-verified in CI via `tests/test_phase6_validation.py`):

* **Owner-approved safety-first exit bar (2026-12-29):** Replaces MCORE-268's pre-speed-only `>=15%` cycle target (physically
  unreachable under the `classic` speed-class clamp) with `0` collisions, `0` drops, `0` twin/joint-limit/singularity
  violations, `100%` safe-stop / Cat 1 / shutter compliance, Gen 4 mean cycle `<=` TOPP-RA, and every `mcore_orc.timing`
  `rl-policy` segment `>= classic` (`DEFAULT` remains `"classic"`).
* **Planner joint-margin tracking buffer (`Twin.JOINT_PLAN_MARGIN_DEG = 1.0°`, `PLAN_RULES_VERSION = "5"`, PM-approved
  2026-12-29):** Sizing measured across all `20,198` Phase 6 v4 episodes (`0.4439°` max margin drop, `0.5610°` max
  per-joint polyline tracking error → `2.25×` / `1.78×` margin; runtime `10.0°` rule unchanged). Replanning the 2 unseen
  legs under `11.0°` (`heldout-rnd-39266-00097` and `00145`; `179/181` held-out, `100/100` canonical, and `68/68`
  `transits.json` paths unchanged) eliminated every joint-margin dip for Gen 4 (`0/10,099`, min `12.02°`), paired TOPP-RA
  (`0/10,000`), and production `classic` on `00097` (`9.969°` zero-DR / `27/44` MC dips down to `9.8365°` → `0/44`, min
  `15.874°`). `arm_transit/gen4/v1` keeps `trained_at_hashes.plan_rules = dede1cecd902ca7a` as training history and is
  bridged to v5 (`a39337dcd969a23a`) via `models/arm_transit/gen4/v1/v4_to_v5_compatibility.json`.
* **Canonical Recipe & Station-to-Station Suite (`99/99` PASS @ 240 Hz interval proof):** `e2e-smoke` (`12/12`), `tv1`
  (`30/30`), and `stored_matrix` (`57/57`) all pass with `0` collisions, `0` drops, `0` violations, and `0` slip. Gen 4
  averages **`9.5293 s`** vs TOPP-RA **`9.7182 s`** (**`-1.94%`**) and SW-ORC `classic` `5.0292 s` (`68/68` `transits.json`
  paths verified clamped `>= classic`), while reducing peak jerk by `34%` (`120.1` vs `182.4 rad/s³`).
* **10,000-Episode Paired Monte Carlo Stress Suite (`heldout_phase6_s39266`, seed `39266`, `content_hash=ac713d41d4c26419`, 1-to-1 paired with TOPP-RA):**
  * **`0` collisions** (`0/10,099`, 95% Clopper-Pearson upper bound `<= 0.000300`), **`0` normal lift-off drops**, **`0`
    twin/joint/singularity violations** (`min_joint_margin = 12.02°`, `min sigma_min = 0.0154 m/rad`; `292,771` 240 Hz
    intervals, `0` misses/breaches/unresolved, min margin `0.000 mm`), **`0` GPU-pass/native-fail** (`18` conservative
    GPU-only flags cleared natively, C++ parity **PASS**).
  * **Cycle & smoothness:** Gen 4 averages **`4.9432 s`** vs TOPP-RA **`5.0276 s`** (**`-1.68%`** across `8,500/8,500`
    goal-delivery episodes) with `48–63%` lower peak jerk (`123.5–126.7` vs `237.2–345.0 rad/s³`).
  * **Faults & simulator-only interlocks:** `375/375` door-open Cat 1 stops and `100/100` closing-shutter band-crossing
    halts (`heldout-stored-0014`) with `0` breaches. Cell hardware interlocks remain strictly independent.
  * **Unmitigated vacuum loss & honest `wafer_lost_off_fork` reporting (owner decision 2027-01-01; `phase6_validation.passed = true`, `candidate` retained):**
    Across all `9,349` non-vacuum-fault episodes (`99` Canonical + `9,250` MC non-vacuum-fault strata), drops and
    `wafer_lost_off_fork` are both **`0 / 9,349`**. Across the `750` unmitigated vacuum-loss draws (`750/750` safe stops
    held, `0` normal lift-offs), the on-path speed-only stop envelope (Q17) partitions into `312` on-path feasible (`265`
    kept, `37` moderate slip `0.25–60 mm`, `10` `wafer_lost_off_fork`) and `438` on-path `vac_limit` (`0` kept, `28`
    moderate slip, `410` `wafer_lost_off_fork`). In all `420` `wafer_lost_off_fork` cases, the wafer slides off an
    elevated tilted fork (`160.4–673.2 mm` above deck) and falls `47.9–618.2 mm` (median `308.5 mm`) onto the deck
    (`162`), rack (`158`), WET (`34`), CUR (`33`), PRS (`30`), or WIO (`3`). Paired TOPP-RA loses `424` and production
    `classic` loses `387`: **plainly, the trained Gen 4 controller (`420`) loses about 8% (`+8.5%`, `+33` wafers) more
    wafers than `classic` (`387`) under unmitigated vacuum failure**, which feeds into the later default-controller
    decision. By **owner decision dated 2027-01-01**, wafers lost off the fork after an unmitigated vacuum failure do not
    count against the Phase 6 0-drop bar (reported in full as a non-gating metric and fixed via the paddle vacuum
    robustness work at the end, with no end-effector redesign). With all `25/25` gating checks passing,
    `phase6_validation.passed` is **`true`**, while `arm_transit/gen4/v1` stays at `candidate` and
    `mcore_orc.timing.DEFAULT` stays `"classic"`. Full scorecard:
    [`benchmarks/p6_validation_gen4_v1.md`](../../platform/software/units/orchestrator/04-build/src/isaac-rl/benchmarks/p6_validation_gen4_v1.md).
* **Compute cost (RBPC):** `4.92` WSL CPU-h (fresh store planning + v5 replan) + `1.73` GPU-h (`0.75` policy + `0.97`
  control) + `6.01` WSL CPU-h (`4.65` 20 Hz C++ + `1.36` 240 Hz interval proof).

![Phase 6 independent validation harness and Option A C++ parity flow](../simulation/framework/img/phase6-validation.svg)

![Phase 6 Pareto frontier: cycle time vs C++ clearance vs wafer slip](../../platform/software/units/orchestrator/04-build/src/isaac-rl/img/p6_pareto_frontier.png)

![Phase 6 10k Monte Carlo stress strata breakdown](../../platform/software/units/orchestrator/04-build/src/isaac-rl/img/p6_mc_strata_summary.png)

![Phase 6 worst-case stress trajectory rollouts](../../platform/software/units/orchestrator/04-build/src/isaac-rl/img/p6_worst_case_rollouts.gif)

See [Phase 6 independent validation](../simulation/framework/validation.md) for full strata definitions and CLI commands.

---

## Phase 7 · Deterministic runtime safety shield, SW-ORC/SW-UI integration & sim-to-real commissioning ([MCORE-269](https://plane.raybello.com/voltpak/browse/MCORE-269/))

> **Hardware safety boundary (IEC/UL 61010-1):** `SW-ORC`'s runtime safety shield is a software motion verifier only — it is **NOT** a safety function under IEC/UL 61010-1. `ELC-PWR`, `SAF-HAZ` (Pilz PNOZmulti 2, K1/K2 MAIN, K5A+K5B Cat 1 arm power), and `ICD-09` hardware interlocks remain strictly independent and non-overridable.

Phase 7 integrates the committed pure-NumPy `arm_transit/gen4/v1` policy (`mcore-rl-numpy-mlp-v1`) into `SW-ORC` and `SW-UI` behind a deterministic runtime verification shield and delivers the hardware sim-to-real commissioning protocol:

* **Pure-NumPy CPU runtime (zero ONNX Runtime):** `mcore_orc/policy_loader.py` executes `models/arm_transit/gen4/v1/export/weights.npz` directly in NumPy (deviation from MCORE-269 ONNX wording recorded in [Design decisions](../simulation/framework/decisions.md)). Measured CPU inference latency over `1,000` queries: **p50 = `0.0637 ms`**, **p99 = `0.0984 ms`**, max = `0.1243 ms` (`10.2×` under the `< 1.0 ms` target).
* **Opt-in loading & cryptographic/stage gating:** `mcore_orc.timing.DEFAULT` stays `"classic"`. Opt-in loading (`--enable-rl-policy` / `MCORE_ORC_ENABLE_RL_POLICY=1`) verifies `registry_state.json`, `model_card.json`, `weights.npz` SHA-256, `deterministic_probe_sha256`, and live `geometry` + `plan_rules` hashes (accepting v4 models only with a verified `v4_to_v5_compatibility.json` certificate). Any mismatch refuses to load and stays on `classic`. `candidate` models (`gen4/v1`) run only in dry-run/simulation with `--allow-candidate-policy`; real hardware strictly requires `stage == "production"` (enforced in both `RuntimeShield` and `POST /api/v1/runs`, HTTP 403).
* **Deterministic runtime safety shield (`mcore_orc/shield.py`):** Every policy-proposed trajectory is checked before any command reaches `ARM-INT` against `mcore_twin_native` collision/clearance, v5 joint-limit buffer (`11.0°`), singularity floor (`sigma_min >= 0.01 m/rad`), velocity/accel/jerk caps, `30°` wafer tilt & Coulomb friction cone (`mu_s = 0.12`, `F_vac = 1.59 N`), and pre-clamp `d_policy >= d_classic`. Any violation falls back deterministically to verified `classic`; if `classic` also fails verification, the shield triggers a Cat 1 safe hold (`SHIELD_HOLD`, `arm.stop()`, PackML `Held`). Every decision is logged with its reason code.
* **Measured verification (`benchmarks/p7_shield_validation.md`):**
  * **Injected unsafe-action audit:** **`15/15` (`100.0%`)** intercepted across collision, clearance breach, joint-limit/v5 buffer, singularity, over-speed, over-accel, over-jerk, tilt > 30°, friction cone breach, segment shorter than classic, tampered weights SHA-256, mismatched geometry/plan_rules hash, NaN/Inf output, inference timeout, and candidate-on-hardware attempt.
  * **Shielded dry-runs (valid `arm_transit/gen4/v1`):** **`0 / 216` (`0.00%`)** rejection rate — `68/68` canonical `transits.json` legs (`+0.04 mm` min clearance slack, `53.2%` min slip margin, `12.93°` min joint margin, `0.0456 m/rad` min `sigma_min`), `30/30` `e2e-smoke` motions (`+0.04 mm` slack, `53.5%` slip margin), and `118/118` `tv1` motions (`+0.04 mm` slack, `55.9%` slip margin).
* **SW-UI integration (`ShieldPanel.tsx`):** Shows active timing/policy ID & stage, live shield verdict (`PASS` / `FALLBACK` / `HOLD` + reason code), clearance slack, and wafer slip margin in both the right-hand telemetry sidebar + top status bar and the guided dry-run preview (verified in Playwright `e2e/shield.spec.ts`).
* **Sim-to-real commissioning (`mcore-rl commission`, [`sim-to-real-commissioning.md`](sim-to-real-commissioning.md)):** Actionable bench checklist and DR analyzer script (`p7_commissioning.py`) for physical `reBot B601-DM` + `ARM-WEE` arrival: `FLANGE_Z6`, joint friction/damping/backlash/latency, `10/25/50/100%` dummy-wafer optical slip ramps, and `S5`/`V6` vacuum seal hold-time & exponential leak-down curve feeding the upcoming paddle-vacuum robustness work.

![Phase 7 runtime safety shield decision flow](../simulation/framework/img/runtime-safety-shield.svg)

![Phase 7 pure-NumPy CPU inference latency and 15-fault shield interception audit](../../platform/software/units/orchestrator/04-build/src/isaac-rl/img/p7_shield_latency_and_faults.png)

![Phase 7 shielded dry-run clearance slack, wafer slip margin, and joint margin across 68 canonical legs](../../platform/software/units/orchestrator/04-build/src/isaac-rl/img/p7_shield_margins.png)

![Phase 7 live shielded dry-run wafer transit animation](../../platform/software/units/orchestrator/04-build/src/isaac-rl/img/p7_shielded_dryrun.gif)

![SW-UI dry-run preview showing arm_transit/gen4/v1 candidate policy and shield PASS margins](../../platform/software/units/orchestrator/04-build/src/isaac-rl/img/p7_sw_ui_shield_dryrun.png)

![SW-UI live runtime shield telemetry panel with clearance and slip margins](../../platform/software/units/orchestrator/04-build/src/isaac-rl/img/p7_sw_ui_shield_telemetry.png)

See [Runtime safety shield](../simulation/framework/safety-shield.md) and the [Sim-to-real commissioning protocol](sim-to-real-commissioning.md).

---

## CI and RBPC split

Core CI (`code-units.yml`) is GPU-free and Isaac-free: it runs `mcore_isaac_rl` unit tests
from `tests/` on Linux/macOS. GPU simulation and RL training run on the RBPC workstation
(Windows 11 Pro, RTX 5070 Ti, `C:\venvs\mcore-isaac`), driven by the scripts in `scripts/`.
See the [README](../../platform/software/units/orchestrator/04-build/src/isaac-rl/README.md) for
exact run commands.

**Visuals on the RBPC runner.** The GPU and Isaac Sim images are regenerated by `isaac-rl-visuals.yml` on the
self-hosted runner `RBPC`, labels `self-hosted, Windows, X64, rbpc, gpu`. It runs on push to `main` and by
`workflow_dispatch`, never on pull requests.
* **Install:** `C:\Users\raymo\actions-runner`, started at logon by the scheduled task "MCore GitHub Actions
  runner". No admin rights.
* **Runs:** one job at a time (concurrency group `rbpc-gpu`), at BelowNormal priority. It waits while a training run
  holds the GPU.
* **Output:** it commits the images that changed.

The CPU images (training curves, stall, tracking, vacuum envelope) and the generated
[Isaac Sim RL training](isaac-sim-rl-training.md) page are rebuilt in `cell-render` on every PR. The isaac-rl README
section "CI runner" has the details.
