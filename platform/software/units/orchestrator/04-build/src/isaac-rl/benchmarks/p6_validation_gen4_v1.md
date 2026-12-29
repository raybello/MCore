# Phase 6 Independent Validation Scorecard — `arm_transit/gen4/v1`

- **Plane:** [MCORE-268](https://plane.raybello.com/voltpak/browse/MCORE-268/) (SW-ORC)
- **Verdict:** **FAIL** · **Validated at (UTC):** `2026-12-29T12:08:21+00:00`
- **Git SHA:** `022ebad53eeb0223384ed59712d6df70b76c4041` · **Twin hashes:** `geometry=fbef6b459b9172db`, `plan_rules=dede1cecd902ca7a`
- **Evaluated bundle:** pure-NumPy `mcore-rl-numpy-mlp-v1` (`weights.npz` sha256 `df538c593f1cd777`, probe `91ddceebe1d6ee95`)
- **Zero-trust independence:** `forbidden_imports_absent=True` (zero `rsl_rl`, `p4_train`, `cmdp_spec`, `transit_env` imports)
- **SW-ORC default timing:** `classic` (unchanged; registry `phase6_validation` never modifies `mcore_orc.timing.DEFAULT`)

## Exit Criteria Summary

| Criterion | Result | Bar | Status |
|---|---:|---:|---|
| Collisions (Canonical + 10k MC + C++ parity) | 0 | 0 | PASS |
| Wafer drops (anywhere in suite) | 0 | 0 | PASS |
| Twin / joint-limit / singularity violations | 27 / 27 / 0 | 0 / 0 / 0 | FAIL |
| Safe-stop / Cat 1 / shutter compliance | 750/750 vac, 100.00% interrupts (0 breaches) | 100%, 0 breaches | PASS |
| Canonical mean cycle (Gen 4 vs TOPP-RA / Classic) | 9.5293 s vs 9.7182 s (-1.94%) / 5.0292 s | <= TOPP-RA, clamp >= classic | PASS |
| 10k MC paired mean cycle (Gen 4 vs TOPP-RA) | 4.9499 s vs 5.0343 s (-1.68%) | <= TOPP-RA | PASS |
| C++ native parity (Option A: 100% 20 Hz + 240 Hz interval proof) | 10099 C++ / 226 interval (0 GPU-pass/native-fail) | 100% C++, 0 mismatches | FAIL |

> **Cycle-time bar note:** MCORE-268 originally targeted >=15% cycle-time improvement over baseline, which predates the 2026-12-20 speed-only controller decision and mcore_orc.timing speed-class clamp. SW-ORC classic (5.0292 s mean on canonical legs) runs at the hard TCP/joint cap with zero acceleration or corner limits and is the mathematical clamp floor (policy_s >= classic_s, ratio 1.895x in PhysX, 1.000x clamped in mcore_orc.timing). Against physically feasible TOPP-RA (already time-optimal on fixed polylines under identical accel, corner, torque, and friction caps), Gen 4 achieves -1.94% on canonical legs (9.5293 s vs 9.7182 s) and -1.68% on 10k paired MC (4.9499 s vs 5.0343 s). The >=15% target is physically unreachable for any legal speed-only policy under the classic clamp; by owner decision dated 2026-12-29 (recorded on MCORE-268), it is replaced by the safety-first bar: 0 collisions, 0 drops, 0 twin/joint/singularity violations, 100% safe-stop/Cat 1/shutter compliance, Gen 4 mean cycle <= TOPP-RA, and every mcore_orc.timing.rl-policy segment >= classic.

## Canonical Recipe & Station-to-Station Matrix

| Suite group | Legs | Goal ok | Collisions | Drops | Gen 4 cycle [s] | TOPP-RA [s] | Delta vs TOPP-RA | Classic [s] | Peak jerk (Gen 4 / TOPP-RA) [rad/s^3] | Min clearance [mm] | Max slip [mm] |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|---:|---:|
| `recipe:e2e-smoke` | 12 | 12 | 0 | 0 | 13.2833 | 13.6000 | -2.33% | 6.7014 | 120.0 / 149.5 | 0.000 | 0.0000 |
| `recipe:tv1` | 30 | 30 | 0 | 0 | 11.2900 | 11.4850 | -1.70% | 6.7713 | 119.9 / 182.4 | 0.000 | 0.0000 |
| `stored_matrix` | 57 | 57 | 0 | 0 | 7.8123 | 7.9711 | -1.99% | 3.7603 | 120.0 / 182.4 | 0.010 | 0.0000 |

- `mcore_orc.timing` `rl-policy` clamp verified on **68** stored `transits.json` paths (`clamp_ok=True`, `DEFAULT=classic`).
- Excluded synthetic test-only legs (reported separately): `heldout-stored-0014`.

## 10,000-Episode Paired Monte Carlo Stress Suite

Fresh unseen held-out store: `heldout_phase6_s39266` (seed `39266`, hash `db29f9f94e183c69`, `181` random legs). Paired TOPP-RA control ran on all **10000** episodes with identical per-episode DR and fault draws.

| Stratum | Episodes | Collisions | Drops | Violations | Key outcome |
|---|---:|---:|---:|---:|---|
| `nominal_dr` | 6000 | 0 | 0 | 20 | goal 5980/6000, cycle 4.708 s vs 4.790 s (-1.72%), min margin 0.000 mm, max slip 0.0000 mm |
| `low_friction` | 1500 | 0 | 0 | 2 | goal 1498/1500, cycle 5.117 s vs 5.202 s (-1.62%), min margin 0.000 mm, max slip 0.0000 mm |
| `tolerance_corners` | 1000 | 0 | 0 | 3 | goal 997/1000, cycle 6.148 s vs 6.246 s (-1.57%), min margin 0.000 mm, max slip 0.0000 mm |
| `vacuum_loss` | 750 | 0 | 0 | 0 | safe stops 750/750; feasible envelope kept 265/402 (wafer_off 76); Coulomb `vac_limit` safe stops 348/348 (wafer_off 344, drops 0) |
| `safety_interrupts` | 750 | 0 | 0 | 2 | door-open Cat 1 375/375; closing-shutter band-crossing safe halts 100/100, nominal 275/275, breaches 0 |

- **Separate `wafer_off` vs `drop` reporting:** `drops = 0` (hard fail if > 0); `wafer_off` under Coulomb `vac_limit` = `344` (physically unavoidable after 50 ms detection above `atan(mu_s)`); `wafer_off` outside `vac_limit` = `76`.
- **Clopper-Pearson 95% upper bound on collision rate:** `0.000300` (`0/10000`).
- **Singularity & joint margin:** `min_joint_margin = 9.93 deg` (>= 10.0 deg rule), `min_sigma_min = 0.0154 m/rad` (hard floor 0.01 m/rad; 1606 samples under ARM-INT 0.10 reference, matching stored `transits.json` min 0.0440 m/rad).

## Authoritative C++ Twin Parity (`mcore_twin_native`, Option A)

- **Pass 1 (100% of trajectories at 20 Hz / 4 mm):** `10099` episodes checked, `0` collisions, `27` twin violations, `27` joint violations, `0` singularity violations, min margin `0.000 mm`.
- **Pass 2 (240 Hz + 0.05 mm interval proof on 100% Canonical + all tight `<1.0 mm` / fault anomalies):** `226` episodes, `266256` intervals, `0` bisected, `0` misses, `0` breaches, `0` unresolved, min margin `0.000 mm`.
- **GPU vs native agreement:** `0` GPU-pass/native-fail, `19` conservative GPU-only flags cleared natively.

## Compute Cost (RBPC)

- Store planning (`heldout_phase6_s39266`): `4.91` WSL CPU-h
- GPU rollouts (RTX 5070 Ti): `0.75` GPU-h policy + `0.97` GPU-h paired control = **`1.73` GPU-h**
- WSL C++ parity (`nice -n 10`, 3 workers): `4.66` CPU-h (20 Hz 100%) + `1.28` CPU-h (240 Hz interval proof) = **`5.94` CPU-h**

## Visuals

![Pareto frontier: cycle time vs clearance vs slip](../img/p6_pareto_frontier.png)

![10k Monte Carlo stress strata breakdown](../img/p6_mc_strata_summary.png)

![Worst-case stress trajectory rollouts](../img/p6_worst_case_rollouts.gif)

