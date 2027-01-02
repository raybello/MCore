# Sim-to-real commissioning protocol (`reBot B601-DM` + `ARM-WEE`)

Plane: [MCORE-269](https://plane.raybello.com/voltpak/browse/MCORE-269/) (SW-ORC Phase 7) ·
Epic: [MCORE-261](https://plane.raybello.com/voltpak/browse/MCORE-261/) ·
Decision: [ADR-0025](../../00-program/decisions/ADR-0025-isaac-sim-rl-arm-motion.md)

Use this checklist and companion script (`mcore-rl commission` / `isaac-rl/scripts/p7_commissioning.py`) when the physical `reBot B601-DM` arm and `ARM-WEE` end-effector arrive on the bench. It characterizes real kinematics, joint dynamics, latency, wafer slip, and vacuum leak-down, then feeds measured parameters back into the `mcore-rl` domain-randomisation (DR) configuration before any policy promotion to `production`.

> **Hardware safety boundary (IEC/UL 61010-1):** `SW-ORC`'s runtime safety shield is a software motion verifier only — it is **NOT** a safety function under IEC/UL 61010-1. Keep `ELC-PWR`, `SAF-HAZ` (Pilz PNOZmulti 2, K1/K2 MAIN, K5A+K5B Cat 1 arm power), front-door guard locks, and the Maintenance-mode enabling switch verified and active before energizing the arm. Run `mcore_orc.timing.DEFAULT = "classic"` for every initial bring-up move; `candidate` RL models (`arm_transit/gen4/v1`) are refused on real hardware until promoted to `production`.

---

## Prerequisites (bench readiness — nothing executed on hardware prior to arrival)

- [ ] `ELC-PWR` and `SAF-HAZ` hardware safety chain commissioned and verified (`ICD-09` K1–K5, E-stops, front doors, `SF-14` enabling button).
- [ ] `reBot B601-DM` mounted on `ARM-INT` 200 mm riser at bench `(480, 400)` mm, yaw `90°`, `ARM-INT-P07..P11` park cradle installed and verified (`din/arm_park_seated`).
- [ ] `ARM-WEE` mounted via `ARM-ATC` 5° wedge; `S5` vacuum pressure transducer and `V6` 3/2 valve plumbed and readable on `ELC-IOB` (`ain/5/kpa`).
- [ ] Dummy 100 mm Si wafer (`9.6 g ± 10%`, SEMI flat, unpatterned/practice wafer) and dial indicator / gauge block / optical reference camera ready on the bench.
- [ ] Generate a blank bench measurement record:

```powershell
C:\venvs\mcore-orc\Scripts\python.exe -m mcore_isaac_rl.cli commission template --out .work\bench_measurements.json
```

---

## 1. Kinematic `FLANGE_Z6` calibration

URDF nominal is `FLANGE_Z6 = 53.0 mm` ([`kinematics.py`](../../platform/software/units/orchestrator/02-design/orc/mcore_orc/kinematics.py)). Verify the physical tool-flange standoff before running any station hand-off.

- [ ] Mount a calibrated tooling ball or flat gauge plate on the B601-DM J6 output face (without `ARM-WEE`).
- [ ] Jog in Maintenance mode (`<= 20 mm/s`, holding `SF-14` enabling device) to touch a fixed bench dial indicator / gauge block from **at least 8 distinct wrist orientations** (`J4`, `J5`, `J6` spanning `>= ±45°`).
- [ ] Fit the axial offset `FLANGE_Z6` from the recorded joint encoders `q_deg` and indicator contact point; record `measured_mm` and fit `residual_rms_mm` in `bench_measurements.json -> flange_z6`.
- [ ] **Acceptance:** `residual_rms_mm <= 0.25 mm` and `|measured_mm - 53.0| <= 0.50 mm`. If `|delta| > 0.50 mm`, open a `PGM-REQ` / `ARM-INT` kinematics update and re-plan `transits.json` before any RL run.

---

## 2. Joint friction, viscous damping, backlash, and control latency

Phase 4 training used placeholder Damiao J4340 / J4310 parameters (`actuator_spec.py`) with `±25%` DR and `±0.05°` encoder noise stand-in for backlash. Measure all six joints:

- [ ] **Static Coulomb friction (`tau_coulomb_nm`):** Command quasi-static ramps (`0.02 rad/s`) in both directions on each joint `J1..J6` near gravity-neutral poses; record breakaway torque `0.5 * (|tau+| + |tau-|)` for each joint.
- [ ] **Viscous damping (`b_viscous_nm_s_rad`):** Measure steady-state torque at `0.15`, `0.35`, and `0.60 rad/s` on each joint; fit slope `d(tau) / d(q_dot)`.
- [ ] **Joint backlash (`backlash_deg`):** Mount a dial indicator at a known lever arm on each link; approach a reference angle from `+` and `-` directions (`5` cycles per joint) and record peak bi-directional hysteresis in degrees.
- [ ] **Control / USB-CAN latency (`latency.p50_ms`, `p95_ms`, `max_ms`):** Inject `>= 20` small joint velocity steps over `rebot_driver` USB-CAN (`1 Mbit/s`) and measure elapsed time from host command transmit timestamp to first encoder velocity crossing `> 10%` of commanded step.
- [ ] **Acceptance:** `latency.max_ms <= 100 ms` (`<= 2` policy ticks at `20 Hz`). Record all arrays in `bench_measurements.json -> joints` and `latency`.

---

## 3. Progressive speed ramps with dummy 100 mm Si wafer and optical slip check

Run **strictly in order** (`10% -> 25% -> 50% -> 100%`). Do **not** advance to the next speed tier until the current tier passes with zero slip failures, zero shield holds, and tracking within the `2.40 mm` Phase 4 budget.

| Tier | TCP Cap | Joint Cap | Wafer | Optical Slip Limit | Tracking Budget | Checklist |
|---:|---:|---:|---|---|---:|---|
| **10%** | `25.0 mm/s` | `6.0 deg/s` | Dummy 100 mm Si (`9.6 g`) | `<= 0.25 mm` (abort `> 0.50 mm`) | `<= 2.40 mm` | [ ] Pass |
| **25%** | `62.5 mm/s` | `15.0 deg/s` | Dummy 100 mm Si (`9.6 g`) | `<= 0.25 mm` (abort `> 0.50 mm`) | `<= 2.40 mm` | [ ] Pass |
| **50%** | `125.0 mm/s` | `30.0 deg/s` | Dummy 100 mm Si (`9.6 g`) | `<= 0.25 mm` (abort `> 0.50 mm`) | `<= 2.40 mm` | [ ] Pass |
| **100%** | `250.0 mm/s` | `60.0 deg/s` | Dummy 100 mm Si (`9.6 g`) | `<= 0.25 mm` (abort `> 0.50 mm`) | `<= 2.40 mm` | [ ] Pass |

Procedure per tier:

- [ ] Seat dummy 100 mm Si wafer on `ARM-WEE` ESD-PEEK pads (`WEE-P01..P03`), engage vacuum (`S5 <= -50 kPa(g)`), and capture a pre-transit optical reference image (`cam-up` / fiducial mark on wafer edge).
- [ ] Execute representative `e2e-smoke` transit legs (`WIO-PAL <-> HUB_WAFER_DEG <-> CTS-SPN / CUR-HOT`) at the tier's speed cap with `RuntimeShield` logging enabled.
- [ ] Return to the optical check pose and measure pre-to-post radial wafer shift `optical_slip_mm` (`<= 0.25 mm` Phase 4/6 limit; `> 0.50 mm` violates `ICD-03 §3.4` and halts ramp).
- [ ] Optional gravity-only static friction check: on a stationary tilt jig with vacuum off (`V6` vented), slowly increase paddle tilt until onset of slip (`static_friction_tilt_deg`) to directly measure real PEEK-on-Si `mu_s = tan(theta_crit)`.

---

## 4. Vacuum seal hold time and leak-down curve (`ARM-WEE` + `S5` / `V6`)

Phase 6 validation ([MCORE-268](https://plane.raybello.com/voltpak/browse/MCORE-268/)) proved that an unmitigated mid-transit vacuum failure causes wafers to slide off the tilted fork (`420 / 750` Gen 4 episodes, `424 / 750` TOPP-RA, `387 / 750` `classic`). The measurements below directly parameterize the upcoming **paddle-vacuum robustness work** (accumulator / check-valve / supply sizing — no end-effector redesign).

- [ ] Seat dummy 100 mm Si wafer on level `ARM-WEE` pads; stabilize supply vacuum (`<= -50 kPa(g)`, target `-60` to `-70 kPa(g)` per `ARM-WEE-R03`).
- [ ] Start high-rate `S5` (`ain/5/kpa`) logging (`>= 100 Hz`) and **cut vacuum pump power** (upstream supply loss with `V6` kept in hold position — NOT vented).
- [ ] Record the full **leak-down curve** `P(t)` (`[{t_s, p_kpa}, ...]`) until gauge pressure rises above `-5 kPa(g)` (or for `>= 10 s` if holding longer).
- [ ] Extract:
  - **Seal hold time to `-50 kPa(g)`** (`ARM-WEE-R03` rated vacuum floor),
  - **Seal hold time to `-20 kPa(g)`** (minimum tilted retention margin),
  - **Seal hold time to `-5 kPa(g)`** (release threshold),
  - Exponential decay constant **`tau_leak_s`** from `P(t) = P0 * exp(-t / tau_leak_s)`.
- [ ] Separately measure **`S5` fault detection latency** (`sensor_s5_detect_ms`, requirement `ARM-WEE-R03 <= 50 ms`) by cracking one pad seal and timing pressure crossing the fault threshold.
- [ ] Measure **`V6` vent release time** (`valve_v6_release_ms`, requirement `ARM-WEE-R15 <= 300 ms`) from valve command to `S5 >= -5 kPa(g)`.

---

## 5. Feed measured parameters back into `mcore-rl` DR config

Run the commissioning analyzer on the completed `bench_measurements.json` to verify all pass criteria, fit `tau_leak_s`, and emit a calibrated `mcore-rl` DR override YAML (envelope-widening: measured hardware spreads widen DR ranges where needed and never narrow conservative Phase 4 safety bounds):

```powershell
C:\venvs\mcore-orc\Scripts\python.exe -m mcore_isaac_rl.cli commission analyze .work\bench_measurements.json `
  --out-dr .work\dr_calibrated.yaml `
  --out-report .work\commissioning_report.md
```

- [ ] Review `.work\commissioning_report.md`: confirm **PASS** on `FLANGE_Z6`, latency, all 4 speed ramps (`10/25/50/100%`), `S5` detection, and `V6` release.
- [ ] Feed `vacuum_robustness_inputs` (`tau_leak_s`, seal hold times) into the paddle-vacuum robustness study.
- [ ] If any DR axis widened beyond Phase 4 bounds (`joint_friction_scale`, `joint_damping_scale`, `q_noise_deg`, `latency_steps`, or `mu_s`), run a fresh fine-tune + Phase 6 validation under the calibrated DR before any owner decision to promote a model to `production`.
