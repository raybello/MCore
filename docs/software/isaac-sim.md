# Isaac Sim on RBPC: physics twin, RTX cameras and the live camera bridge

The MCore cell also runs in NVIDIA Isaac Sim 5.1 + Isaac Lab 2.3.2 on the RTX workstation (RBPC, Windows 11,
RTX 5070 Ti 16 GB). It adds what the SW-ORC geometric twin cannot do: PhysX contact physics of the wafer on the
fork, rendered camera images for SW-VIS, and later RL arm motion. The deterministic SW-ORC twin and the hardware
safety chain stay the only authority over the real arm ([ADR-0025](../../00-program/decisions/ADR-0025-isaac-sim-rl-arm-motion.md)).

Code and full instructions: [`isaac-rl/README.md`](../../platform/software/units/orchestrator/04-build/src/isaac-rl/README.md).
Plane: epic [MCORE-261](https://plane.raybello.com/voltpak/browse/MCORE-261/); phases
[MCORE-262](https://plane.raybello.com/voltpak/browse/MCORE-262/) (setup),
[MCORE-263](https://plane.raybello.com/voltpak/browse/MCORE-263/) (CAD to USD),
[MCORE-264](https://plane.raybello.com/voltpak/browse/MCORE-264/) (wafer physics),
[MCORE-270](https://plane.raybello.com/voltpak/browse/MCORE-270/) (RTX cameras and bridge).

## What runs where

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

## Setup

1. Provision RBPC once: `isaac-rl/scripts/setup_rbpc.ps1` (Isaac Sim, Isaac Lab and PyTorch in `C:\venvs\mcore-isaac`,
   outside the repository).
2. Build the USD cell from the CAD: `isaac-rl/scripts/export_isaac_usd.py` (writes the git-ignored `outputs/usd/`).
3. Check the cell: `verify_fk_parity.py` (arm and mechanism kinematics), `verify_mechanisms.py` (lids and shutter
   stroked with collisions and gravity on), `verify_p2_physics.py` (wafer on the fork, every hand-off seat).

## Cameras

| Role | Unit | Model in Isaac Sim | Key numbers (read from the unit's files) |
|---|---|---|---|
| `cam-scope` | PRS-OPT | orthographic (telecentric 10× objective), pupil light | 2448 × 2048, 0.345 µm/px, FOV 0.845 × 0.707 mm, NA 0.28, 590 nm |
| `cam-up` | FDR-UPC | pinhole at the lens principal plane, LED ring | 1456 × 1088, 4.929 µm/px, FOV 7.18 × 5.36 mm, f/8, WD 42 mm |
| `cam-spare` | none | wide-angle RGB pinhole, RTX tone mapper, lit by the FRM-ENC amber strips | **UNVERIFIED** (no part in the repo): 1280 × 720, 30 fps |

Every cam-scope and cam-up frame passes the same sensor model as SW-VIS's simulator: pixel area, diffraction and
defocus blur (defocus from the rendered depth), distortion, exposure, shot and read noise, 12 bits. cam-spare is a
colour camera: RTX's tone-mapped image with sensor noise per channel.

## Run the cameras and the bridge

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

## Measured on RBPC

Full tables, sources and limits: [`benchmarks/p2b_cameras.md`](../../platform/software/units/orchestrator/04-build/src/isaac-rl/benchmarks/p2b_cameras.md).

* SW-VIS registration on rendered cam-scope frames: largest fiducial error **0.21 µm** (limit 1.0 µm).
* SW-VIS autofocus on rendered frames: **0.53 µm** 3σ over 30 runs (limit 1 µm).
* cam-up resolves an 0402, an SOIC-8 (8 of 8 leads, pitch within 0.6 px) and a 4 × 4 mm die (edge within 0.3 px).
* Live streams in the real SW-UI, all three at once: cam-scope **32.0 fps, 15 ms**, cam-up **32.0 fps, 16 ms**,
  cam-spare **30.8 fps, 25 ms** glass-to-UI (p50; p95 ≤ 28 ms). Targets: ≥ 30 fps, < 50 ms.

![cam-scope: ICD-05 global cross on Au](../../platform/software/units/orchestrator/04-build/src/isaac-rl/img/p2b_cam_scope_frame.png)

![cam-up: SOIC-8 on the bright-field ring](../../platform/software/units/orchestrator/04-build/src/isaac-rl/img/p2b_cam_up_soic8.png)

![cam-spare: cell overview](../../platform/software/units/orchestrator/04-build/src/isaac-rl/img/p2b_cam_spare_frame.png)

![SW-UI with the live cam-scope stream](../../platform/software/units/orchestrator/04-build/src/isaac-rl/img/p2b_sw_ui_live_cam_scope.png)

![SW-UI with the live cam-spare stream](../../platform/software/units/orchestrator/04-build/src/isaac-rl/img/p2b_sw_ui_live_cam_spare.png)

## Limits to keep in mind

* RTX renders geometric optics. Diffraction and depth of field come from the sensor model's Gaussian, so autofocus
  tests SW-VIS's sweep, not the real lens.
* Material reflectances other than Au (0.9, PRS-OPT photon budget) have no source in the repo yet; nor has the
  light output of the FRM-ENC strips (specified as 9 W electrical).
* cam-spare is a placeholder camera until a unit owns it.
* The CTS-SPN lid cannot stroke in the physics cell: its lid arm overlaps the ARM-INT park-cradle column in the CAD
  (open cross-unit item).
