# Phase 2 · PhysX 5 Wafer-on-Fork Contact, Vacuum Retention & B601-DM Dynamics Validation

- **Plane:** [MCORE-264](https://plane.raybello.com/voltpak/browse/MCORE-264/) (SW-ORC) · Epic: [MCORE-261](https://plane.raybello.com/voltpak/browse/MCORE-261/)
- **Timestamp (UTC):** `2026-12-18T10:42:28+00:00`
- **Git SHA:** `5adad4eb239c97e6fdb355669b0091c94bcdf3a2`
- **Overall Result:** **PASS**

## 1. PhysX 5 TGS Solver & Thin-Wafer Collision Calibration

- **Solver:** PhysX 5 **`TGS`** (GPU dynamics + GPU broadphase), validation `physics_dt = 1/480 s`, `substeps = 4` per control tick (`control_dt = 1/120 s`; training default `physics_dt = 1/240 s`, `substeps = 4`).
- **Iterations & Rigidity:** `min_position_iteration_count = 32`, `min_velocity_iteration_count = 4`, `enable_ccd = True`, `enable_stabilization = True`, `enable_external_forces_every_iteration = True`, `cfm_scale = 0.0` (eliminates TGS contact compliance so static-friction anchors hold to `arctan(μ_s)`).
- **Contact Material:** `friction_combine_mode = min`, `restitution_combine_mode = min`, `restitution = 0.0`, GPU patch friction + torsional patch friction (`torsional_patch_radius = 2.0 mm`), `contact_offset = 0.5 mm`, `rest_offset = 0.0 mm`.
- **100 mm Si Wafer:** `Ø100.0 × 0.525 mm` visual mesh, mass **`9.8 g`**, exact analytical thin-disk inertia `Ixx = Iyy = 6.125e-06`, `Izz = 1.225e-05 kg·m²`.
- **Collision-Disk & Pad-Patch Calibration:** Calibrated collision-disk thickness 2.000 mm with bottom contact plane aligned to exact z = 0.000 mm + unified coplanar 3-pad ESD-PEEK support polygon (visual mesh kept at exact 0.525 mm; mass 9.8 g and analytical thin-disk inertia preserved verbatim).

| Wafer Collider Variant | Thickness [mm] | Bottom Contact Plane `z` [mm] | Steady `z` on 3 PEEK Pads [mm] | Vertical Jitter RMS [mm] | Tunneled? |
|---|---:|---:|---:|---:|---|
| Raw `0.525 mm` 64-gon `convexHull` | `0.525` | `0.000` | `-116.6419` | `35.465817` | YES |
| **Calibrated `2.000 mm` bottom-aligned `convexHull`** | `2.000` | `0.000` | `-0.00003` | `0.000000` | **NO** |

> **Exact PhysX 5 trade-off documented:**
> 1. *Thin-wafer hull thickness:* At `0.525 mm` (`190:1` aspect ratio), PhysX 5 `convexHull` cooking collapses thin faces against the small `8.0 × 2.2 × 1.1 mm` ESD-PEEK pads and tunnels (`steady_z = -116.64 mm`). Extruding only the collision hull upward to `2.000 mm` while locking the **bottom contact plane at exact `z = 0.000 mm`** (preserving the `0.525 mm` visual mesh, `9.8 g` mass, `z_CoM = 0.2625 mm`, and analytical thin-disk inertia) achieves `steady_z = -0.00003 mm` and `z_rms = 0.000000 mm`. The `+1.475 mm` top-side collision headroom remains well inside the `>= 7.5 mm` `WIO-CAS` slot clearance (`9.52 mm` alternate-slot pitch).
> 2. *Unified coplanar 3-pad support patch:* Merging the 3 coplanar ESD-PEEK pads (`WEE-P01..P03`, all top faces at `z = 0.000 mm`) into one support-polygon collider allows PhysX 5 TGS patch friction to aggregate `N_total = N_1 + N_2 + N_3` within a single friction patch instead of solving three sequential 1/3-load Gauss-Seidel patches (which otherwise flip early to `μ_d = 0.85 μ_s`).

## 2. Test A · Inclined-Plane Static Tilt-Slide (`0° -> 20°` at `0.5°/s`, `F_vac = 0`)

- **Result:** **3/3 PASS** · Max `|θ_meas - arctan(μ_s)|` = **`0.415°`** (limit `<= 0.50°`).

| `μ_s` | `μ_d` (`0.85 μ_s`) | Theory `arctan(μ_s)` [deg] | Measured Slip [deg] | Error [deg] | Pre-Slip Max `Δr` [mm] | Settle `z` RMS [mm] | Status |
|---:|---:|---:|---:|---:|---:|---:|---|
| `0.15` | `0.1275` | `8.531` | `8.304` | `-0.227` | `0.00004` | `0.000000` | **PASS** |
| `0.20` | `0.1700` | `11.310` | `10.975` | `-0.335` | `0.00006` | `0.000000` | **PASS** |
| `0.25` | `0.2125` | `14.036` | `13.621` | `-0.415` | `0.00007` | `0.000000` | **PASS** |

## 3. Test B · Lateral Acceleration Impulse & Vacuum-Failure Fault (`μ_s = 0.20`)

- **Analytical Friction-Only Threshold (`F_vac = 0`):** `a_crit = μ_s * g = 1.9613 m/s²`.
- **Regime 1 (`F_vac = 0`) Measured Onset:** **`1.9000 m/s²`** (error **`-3.13%`**, limit `±5.0%`).
- **Regime 2 (`F_vac = 1.59 N`):** Zero slip across all `[0.5..2.5] m/s²` (max `Δr = 0.00008 mm`), plus `5.0 m/s²` stress check (`Δr = 0.00016 mm`).
- **Mid-Acceleration Vacuum-Failure Fault (`2.5 m/s²`):** Pre-fault slip `0.00008 mm` -> single-pad seal loss injected at `180 ms` -> **`S5` fault flag asserted in `8.33 ms`** (`<= 50 ms` `ARM-WEE-R03` req), `10 ms` pressure collapse, wafer slips after seal loss (`final Δr = 28.645 mm`).

| `a_lat` [m/s²] | `F_vac = 0` Max `Δr` [mm] | `F_vac = 0` Slipped? | `F_vac = 1.59 N` Max `Δr` [mm] | `F_vac = 1.59 N` Slipped? |
|---:|---:|---|---:|---|
| `0.5` | `0.00002` | NO | `0.00002` | NO |
| `1.0` | `0.00003` | NO | `0.00003` | NO |
| `1.5` | `0.00005` | NO | `0.00005` | NO |
| `2.0` | `27.72928` | YES | `0.00006` | NO |
| `2.5` | `69.66484` | YES | `0.00008` | NO |

## 4. Test C · MCore Station Chuck Seating & Zero-Penetration (`mcore_cell.usd`)

- **Result:** **5/5 PASS** · Max steady penetration = **`0.00004 mm`** (`< 0.05 mm`), Max lateral bounce/shift = **`0.00067 mm`** (`< 0.10 mm`).

| Station | Chuck Part | Hand-off Heading [deg] | Steady `z` Offset [mm] | Steady Penetration [mm] | Max Lateral Bounce/Shift [mm] | Steady Tilt [deg] | `z` RMS [mm] | Status |
|---|---|---:|---:|---:|---:|---:|---:|---|
| `CTS-SPN` | M05 vacuum chuck | `-22` | `-0.00003` | `0.00003` | `0.00000` | `0.0000` | `0.000000` | **PASS** |
| `CUR-HOT` | C07 ZrO2 proximity pins (3x) | `+75` | `+0.00003` | `0.00000` | `0.00001` | `0.0000` | `0.000000` | **PASS** |
| `PRS-CHK` | CHK-BOD vacuum chuck | `+180` | `+0.00077` | `0.00000` | `0.00058` | `0.0542` | `0.000000` | **PASS** |
| `WET-BNC` | W05 vacuum chuck | `+11` | `-0.00004` | `0.00004` | `0.00001` | `0.0000` | `0.000000` | **PASS** |
| `WIO-CAS` | WIO-CAS-B01 PEEK buttons (slot 5) | `-110` | `-0.00003` | `0.00003` | `0.00067` | `0.0000` | `0.000000` | **PASS** |

## 5. `reBot B601-DM` Actuator Dynamics & Singularity Summary

- **URDF Effort Limits (verbatim):** `[27.0, 27.0, 27.0, 7.0, 7.0, 7.0] N·m`
- **Operational Joint Velocity Caps (clamped from URDF `[50,50,50,200,200,200]`):** `[1.5, 1.5, 1.8, 2.5, 2.5, 3.0] rad/s`
- **TCP Speed Cap (wafer carry):** `<= 250 mm/s` · **Control Latency:** `1 step` · **Soft Limits:** `5.0°` inside URDF
- **Position-Jacobian Singularity Monitor (`σ_min >= 0.10 m/rad`):** Transit Hub `σ_min = 0.1447 m/rad`, Park `σ_min = 0.1390 m/rad`.

## 6. Visual Evidence

- ![Test A & Test B validation plots](../img/p2_tilt_slip_validation.png)
- ![Isaac Sim RTX closeup of 100 mm Si wafer on ARM-WEE pads](../img/p2_wafer_fork_contact.png)
