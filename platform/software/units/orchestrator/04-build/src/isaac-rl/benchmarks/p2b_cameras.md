# Phase 2b · RTX cameras: SW-VIS on rendered frames, cam-up resolution, sources

- **Plane:** [MCORE-270](https://plane.raybello.com/voltpak/browse/MCORE-270/) (SW-ORC)
- **Timestamp (UTC):** `2026-12-26T05:24:04Z` · **Git SHA:** `7f622dad1108e1623a62ff8a5ffb1aa3196895a7`

## 1. cam-scope (PRS-OPT): SW-VIS registration and autofocus on RTX frames

Orthographic RTX camera (1024 x 1024 px ROI of the 2448 x 2048 sensor, rendered 2x supersampled), wafer carriage moved by `IsaacStage` (PRS stage axes, PRS-CXY repeat 1.67 um 1 sigma, 50 nm encoder noise). Sensor model: Airy-core PSF + thin-lens defocus from the rendered depth, 70 % full well on Au, shot + 2.5 e- read noise, Mono12. SW-VIS code unmodified (`platform/software/units/vision/04-build/src`).

- Wafer placed at **[37.0, -21.0] um, 0.201 deg** on the chuck (ground truth). Calibration (5 x 5 grid, +-50 um): `0.345096` / `0.344976` um/px (spec 0.3450), rms 0.06865 um.
- **Fiducial registration error (measured on-axis stage position - truth), per fiducial:** `[0.0099, 0.2051, 0.0621, 0.0581]` um → **max `0.2051` um** vs limit ≤ 1.0 um → **PASS**.
- Fit error vs truth: dtx `0.0131` um, dty `0.0636` um, dθ `-0.017` µrad (`0.0006` um at the fiducial radius), scale `0.954` ppm; SW-VIS residual rms `0.08416` um (25 frames per fiducial, 119.7 s).
- **Autofocus (SW-VIS `autofocus`, 30 runs, starts within ±30 um):** mean `-0.0325` um, 3σ **`0.5378` um** vs ≤ 1.0 um → **PASS** (39 frames per run, 1177.5 s total on RBPC).
- Grab (render + CPU readback + sensor model) median `598.7` ms; VRAM `3253` MiB.

Limit of the method: RTX renders geometric optics; diffraction and defocus are the sensor model's Gaussian (same physics as SW-VIS `synth`), driven by the rendered depth. Autofocus therefore tests SW-VIS's sweep and peak fit on RTX image content, not the optics' real through-focus PSF.

## 2. cam-up (FDR-UPC): parts at 4.929 um/px

Pinhole at the lens front principal plane, full sensor 1456 x 1088 rendered 2x supersampled; bright-field zone = 20 point LEDs on the LED PCB ring (upc_params LED_PCB_*); the 20° dark-field ring is not modelled. Part dims: EIA-0402, JEDEC MS-012 (external standards) and FDR-UPC design.md:30.

| Part | Feature | Nominal [mm] | Measured [mm] | Error [px] | Source |
|---|---|---:|---:|---:|---|
| 0402 | length_mm | `1.0` | `1.0006` | `0.118` | EIA-0402 / IEC 60115-8 1005 metric chip (external standard, not in the repo) |
| 0402 | width_mm | `0.5` | `0.4999` | `-0.017` | EIA-0402 / IEC 60115-8 1005 metric chip (external standard, not in the repo) |
| 0402 | terminal_mm | `0.25` | `0.2589` | `1.808` | EIA-0402 / IEC 60115-8 1005 metric chip (external standard, not in the repo) |
| 0402 | gap_mm | `0.5` | `0.4828` | `-3.499` | EIA-0402 / IEC 60115-8 1005 metric chip (external standard, not in the repo) (length - 2 terminals) |
| 0402 | **resolved** (Rayleigh dip `0.6301` ≥ 0.265) | | | | **PASS** |
| soic8 | lead_span_mm | `6.0` | `5.9976` | `-0.494` | stations/feeder-station/units/up-camera/02-design/design.md:30 (FDR-UPC sized for it) |
| soic8 | pitch_mm | `1.27` | `1.2676` | `-0.487` | JEDEC MS-012 AA SOIC-8 (external standard, not in the repo) |
| soic8 | lead_width_mm | `0.41` | `0.4129` | `0.582` | JEDEC MS-012 AA SOIC-8 (external standard, not in the repo) (0.31-0.51, nominal) |
| soic8 | leads | `8.0` | `8.0` | `None` | JEDEC MS-012 AA SOIC-8 (external standard, not in the repo) |
| soic8 | **resolved** (Rayleigh dip `0.9624` ≥ 0.265) | | | | **PASS** |
| die4 | edge_mm | `4.0` | `3.9997` | `-0.069` | stations/feeder-station/units/up-camera/02-design/design.md:30 |
| die4 | **resolved** (Rayleigh dip `0.9186` ≥ 0.265) | | | | **PASS** |

## 3. Sources (every optical number, read from the file at run time)

| Role | Quantity | Value | Source |
|---|---|---|---|
| cam-scope | width_px | `2448` | stations/precision-station/units/microscope/02-design/design.md:89 |
| cam-scope | height_px | `2048` | stations/precision-station/units/microscope/02-design/design.md:89 |
| cam-scope | pixel_um | `3.45` | stations/precision-station/units/microscope/02-design/design.md:89 |
| cam-scope | magnification | `10` | stations/precision-station/units/microscope/02-design/design.md:88 |
| cam-scope | fps | `75` | stations/precision-station/units/microscope/02-design/design.md:89 |
| cam-scope | wavelength_nm | `590` | stations/precision-station/units/microscope/02-design/design.md:100 |
| cam-scope | full_well_e | `10000` | stations/precision-station/units/microscope/02-design/design.md:312 |
| cam-scope | read_noise_e | `2.5` | stations/precision-station/units/microscope/02-design/design.md:312 |
| cam-scope | fill | `0.7` | stations/precision-station/units/microscope/02-design/calcs/optics_results.md:77 |
| cam-scope | na | `0.28` | stations/precision-station/units/microscope/02-design/design.md:83 |
| cam-scope | dof_um | `8.8` | stations/precision-station/units/microscope/02-design/design.md:106 |
| cam-scope | distortion_pct | `0` | UNVERIFIED: no PRS-OPT distortion figure; plan apo assumed 0 |
| cam-scope | wd_mm | `34` | stations/precision-station/units/microscope/02-design/design.md:83 |
| cam-scope | fov_w_mm_quoted | `0.845` | stations/precision-station/units/microscope/02-design/design.md:88 |
| cam-scope | fov_h_mm_quoted | `0.707` | stations/precision-station/units/microscope/02-design/design.md:88 |
| cam-scope | um_per_px_quoted | `0.345` | stations/precision-station/units/microscope/02-design/design.md:88 |
| cam-scope | exposure_us | `207` | stations/precision-station/units/microscope/02-design/calcs/optics_results.md:77 |
| cam-scope | au_reflectance | `0.9` | stations/precision-station/units/microscope/02-design/calcs/optics_calcs.py:123 |
| cam-scope | scribe_contrast | `0.6` | stations/precision-station/units/microscope/02-design/calcs/optics_results.md:84 |
| cam-scope | icd06_pixel_size_um | `3.45` | 00-program/interfaces/ICD-06-device-protocols.md:160 |
| cam-scope | icd06_magnification | `10` | 00-program/interfaces/ICD-06-device-protocols.md:161 |
| cam-scope | icd06_fps | `30` | 00-program/interfaces/ICD-06-device-protocols.md:163 |
| cam-scope | icd06_exposure_us | `2000` | 00-program/interfaces/ICD-06-device-protocols.md:164 |
| cam-scope | um_per_px (derived) | `0.3450` | pixel_um / magnification |
| cam-up | width_px | `1456` | stations/feeder-station/units/up-camera/02-design/calcs/upc_params.py:89 |
| cam-up | height_px | `1088` | stations/feeder-station/units/up-camera/02-design/calcs/upc_params.py:90 |
| cam-up | pixel_um | `3.45` | stations/feeder-station/units/up-camera/02-design/calcs/upc_params.py:91 |
| cam-up | magnification | `0.7` | stations/feeder-station/units/up-camera/02-design/calcs/upc_params.py:93 |
| cam-up | fps | `60` | stations/feeder-station/units/up-camera/02-design/design.md:27 |
| cam-up | wavelength_nm | `590` | stations/feeder-station/units/up-camera/02-design/calcs/upc_params.py:95 |
| cam-up | full_well_e | `10500` | stations/feeder-station/units/up-camera/02-design/calcs/upc_params.py:97 |
| cam-up | read_noise_e | `2.5` | UNVERIFIED: no IMX296 read noise in FDR-UPC; IMX250 figure used |
| cam-up | fill | `0.7` | UNVERIFIED: no FDR-UPC exposure target; PRS-OPT 70 % used |
| cam-up | f_number | `8` | stations/feeder-station/units/up-camera/02-design/calcs/upc_params.py:94 |
| cam-up | focal_mm | `25` | stations/feeder-station/units/up-camera/02-design/calcs/upc_params.py:92 |
| cam-up | dof_um | `383` | stations/feeder-station/units/up-camera/02-design/design.md:31 |
| cam-up | distortion_pct | `0.1` | stations/feeder-station/units/up-camera/02-design/design.md:28 |
| cam-up | ext_tube_mm | `17.5` | stations/feeder-station/units/up-camera/02-design/calcs/upc_params.py:62 |
| cam-up | wd_cover_glass_mm | `42` | stations/feeder-station/units/up-camera/02-design/calcs/upc_params.py:102 |
| cam-up | hood_top_z_deck_mm | `98` | stations/feeder-station/units/up-camera/02-design/calcs/upc_params.py:70 |
| cam-up | axis_xy_deck_mm | `(887.5, 237.5)` | stations/feeder-station/units/up-camera/02-design/calcs/upc_params.py:16 |
| cam-up | quoted_um_per_px | `4.929` | stations/feeder-station/units/up-camera/02-design/design.md:29 |
| cam-up | quoted_fov_w_mm | `7.176` | stations/feeder-station/units/up-camera/02-design/design.md:30 |
| cam-up | quoted_fov_h_mm | `5.362` | stations/feeder-station/units/up-camera/02-design/design.md:30 |
| cam-up | bf_ring_deg | `60` | stations/feeder-station/units/up-camera/02-design/design.md:36 |
| cam-up | df_ring_deg | `20` | stations/feeder-station/units/up-camera/02-design/design.md:37 |
| cam-up | soic8_lead_span_mm | `6` | stations/feeder-station/units/up-camera/02-design/design.md:30 |
| cam-up | soic8_lead_span_y_mm | `4.9` | stations/feeder-station/units/up-camera/02-design/design.md:30 |
| cam-up | die_mm | `4` | stations/feeder-station/units/up-camera/02-design/design.md:30 |
| cam-up | icd06_object_um_per_px_max | `5` | 00-program/interfaces/ICD-06-device-protocols.md:169 |
| cam-up | icd06_pixel_size_um | `3.45` | 00-program/interfaces/ICD-06-device-protocols.md:169 |
| cam-up | um_per_px (derived) | `4.9286` | pixel_um / magnification |
| cam-spare | width_px | `1280` | UNVERIFIED: no cam-spare part number, mount or optics in the repo (MCORE-270 scope text only) |
| cam-spare | height_px | `720` | UNVERIFIED: no cam-spare part number, mount or optics in the repo (MCORE-270 scope text only) |
| cam-spare | pixel_um | `3` | UNVERIFIED: no cam-spare part number, mount or optics in the repo (MCORE-270 scope text only) |
| cam-spare | magnification | `1` | UNVERIFIED: no cam-spare part number, mount or optics in the repo (MCORE-270 scope text only) (not meaningful for a wide-angle camera) |
| cam-spare | fps | `30` | UNVERIFIED: no cam-spare part number, mount or optics in the repo (MCORE-270 scope text only) |
| cam-spare | wavelength_nm | `550` | UNVERIFIED: no cam-spare part number, mount or optics in the repo (MCORE-270 scope text only) (RGB camera, cell lighting) |
| cam-spare | full_well_e | `6000` | UNVERIFIED: no cam-spare part number, mount or optics in the repo (MCORE-270 scope text only) |
| cam-spare | read_noise_e | `3` | UNVERIFIED: no cam-spare part number, mount or optics in the repo (MCORE-270 scope text only) |
| cam-spare | fill | `0.5` | UNVERIFIED: no cam-spare part number, mount or optics in the repo (MCORE-270 scope text only) |
| cam-spare | focal_mm | `2.8` | UNVERIFIED: no cam-spare part number, mount or optics in the repo (MCORE-270 scope text only) (wide angle, about 100 deg horizontal on a 1/2.7 in sensor) |
| cam-spare | um_per_px (derived) | `3.0000` | pixel_um / magnification |

## 4. Plane MCORE-270 scope vs repo (the repo wins)

| Role | Quantity | Plane | Repo | Source | Status |
|---|---|---|---|---|---|
| cam-scope | sensor | `2448x2048` | `2448x2048` | stations/precision-station/units/microscope/02-design/design.md:89 | **match** |
| cam-scope | pixel um | `3.45` | `3.45` | stations/precision-station/units/microscope/02-design/design.md:89 | **match** |
| cam-scope | fps | `75` | `75` | stations/precision-station/units/microscope/02-design/design.md:89 | **match** |
| cam-scope | um/px | `0.345` | `0.3450` | derived | **match** |
| cam-scope | FOV mm | `0.845x0.707` | `0.845x0.707` | derived | **match** |
| cam-scope | wavelength nm | `590` | `590` | stations/precision-station/units/microscope/02-design/design.md:100 | **match** |
| cam-scope | ICD-06 fps | `-` | `30 (config, >= 30)` | 00-program/interfaces/ICD-06-device-protocols.md:163 | **info** |
| cam-up | sensor | `1456x1088` | `1456x1088` | stations/feeder-station/units/up-camera/02-design/calcs/upc_params.py:89 | **match** |
| cam-up | fps | `60` | `60` | stations/feeder-station/units/up-camera/02-design/design.md:27 | **match** |
| cam-up | M | `0.700` | `0.700` | stations/feeder-station/units/up-camera/02-design/calcs/upc_params.py:93 | **match** |
| cam-up | um/px | `4.929` | `4.929` | derived | **match** |
| cam-up | FOV mm | `7.176x5.362` | `7.176x5.362` | derived | **match** |
| cam-up | WD mm | `42.0` | `42` | stations/feeder-station/units/up-camera/02-design/calcs/upc_params.py:102 | **match** |
| cam-up | DOF mm | `+-0.192` | `0.1915` | stations/feeder-station/units/up-camera/02-design/design.md:31 | **match** |
| cam-up | ICD-06 pixel_size_um | `3.45` | `3.45` | 00-program/interfaces/ICD-06-device-protocols.md:169 | **match** |

## 5. Camera poses (deck frame D, m)

- `cam-scope`: eye `(0.21, 0.65, 0.376)` → target `(0.21, 0.65, 0.343)` (00-program/layout/placements.yaml frames PRS + PRS-HW (H_w); orthographic, 1 mm inside the objective WD stations/precision-station/units/microscope/02-design/design.md:83 (height does not change an orthographic image))
- `cam-up`: eye `(0.8875, 0.2375, 0.07929)` → target `(0.8875, 0.2375, 0.14)` (stations/feeder-station/units/up-camera/02-design/calcs/upc_params.py:16 axis, inspection plane HOD_Z1 + WD_COVER_GLASS_MM, principal plane f (1 + 1/M) below it)
- `cam-spare`: eye `(0.93, 0.07, 0.75)` → target `(0.45, 0.45, 0.1)` (UNVERIFIED: no cam-spare mount; front-right top corner inside FRM-ENC (twin.yaml walls x 30..970, y 30..820) looking at the arm workspace)

## 6. Live stream: Isaac Sim -> SW-ORC -> SW-UI (exit: >= 30 fps, < 50 ms glass-to-UI)

`camera_bridge.py` on RBPC (RTX 5070 Ti, Ryzen 5 2600X): all three cameras rendered every loop (cam-scope at 2x its 612 x 512 stream, cam-up at 2x its 728 x 544 stream = native, cam-spare RGB at its 640 x 360 stream), sensor model on the GPU, gray8 (mono) and rgb8 (cam-spare) frames to the SW-ORC hub. **33.36 fps per stream** over 120.0 s (4003 loops); loop p50 `30.02` ms / p95 `35.63` ms (render `20.28`, sensor model + copy `8.46`, send `0.61` ms p50); VRAM `3494` MiB.

Measured in the real SW-UI (web build served by `mcore-orc serve --sim --isaac-cameras`, Chromium with GPU: ANGLE (NVIDIA, NVIDIA GeForce RTX 5070 Ti (0x00002C05) Direct3D11 vs_5_0 ps_5_0, D3D11)), from the camera inset's own counters (`src/lib/camstream.ts`: latency = draw time - glass time, same host clock), 20 s per role:

| Stream | fps p50 (min) | Glass-to-UI p50 / p95 / max [ms] | ≥ 30 fps | < 50 ms |
|---|---:|---:|---|---|
| cam-scope | `32.0` (`28.2`) | `15.4` / `17.1` / `26.9` | **PASS** | **PASS** |
| cam-up | `32.0` (`30.9`) | `16.0` / `17.5` / `18.5` | **PASS** | **PASS** |
| cam-spare | `30.8` (`29.4`) | `24.8` / `27.7` / `27.9` | **PASS** | **PASS** |

SW-ORC runs uvicorn without WebSocket per-message deflate: with it, deflating the noisy frames cost ~40 ms per cam-up frame (60.7 ms p50 glass-to-client measured, 16.9 ms without).

## 7. Isaac Lab TiledCamera mode (vision-in-the-loop RL)

`bench_tiled_camera.py`: per env a 100 mm wafer on a fork plate under one TiledCamera (RGB + depth), PhysX at 1/240 s, one render per step, 200 steps after 10 warm-up steps. VRAM = whole GPU 0 from nvidia-smi (about 1 GiB of it is the idle desktop). Limit: < 10 GiB.

| Envs | Resolution | Step [ms] | Steps/s | Env-frames/s | VRAM [MiB] |
|---:|---|---:|---:|---:|---:|
| 64 | 128 x 128 RGB + depth | `19.76` | `50.6` | `3238.9` | `6355` |
| 256 | 128 x 128 RGB + depth | `28.1` | `35.6` | `9110.0` | `7302` |
