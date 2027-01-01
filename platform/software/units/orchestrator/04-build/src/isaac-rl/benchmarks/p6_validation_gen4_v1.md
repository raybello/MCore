# Phase 6 Independent Validation Scorecard — `arm_transit/gen4/v1`

- **Plane:** [MCORE-268](https://plane.raybello.com/voltpak/browse/MCORE-268/) (SW-ORC)
- **Verdict:** **PASS** · **Validated at (UTC):** `2027-01-01T19:14:47+00:00`
- **Git SHA:** `f6d06c348be77aa690f50d226e894d8d9e9db18d` · **Twin hashes:** `geometry=fbef6b459b9172db`, `plan_rules=a39337dcd969a23a`
- **Evaluated bundle:** pure-NumPy `mcore-rl-numpy-mlp-v1` (`weights.npz` sha256 `df538c593f1cd777`, probe `91ddceebe1d6ee95`)
- **Zero-trust independence:** `forbidden_imports_absent=True` (zero `rsl_rl`, `p4_train`, `cmdp_spec`, `transit_env` imports)
- **SW-ORC default timing:** `classic` (unchanged; registry `phase6_validation` never modifies `mcore_orc.timing.DEFAULT`)

## Exit Criteria Summary

| Criterion | Result | Bar | Status |
|---|---:|---:|---|
| Collisions (Canonical + 10k MC + C++ parity) | 0 | 0 | PASS |
| Wafer drops / `wafer_lost_off_fork` (non-vacuum-fault strata, 9,349 eps) | 0 / 0 | 0 / 0 | PASS |
| Vacuum-loss `wafer_lost_off_fork` (reported, non-gating; 750 vac-fault eps) | 420 (410 unavoidable + 10 feasible; TOPP-RA 424, classic 387) | Reported (owner decision 2027-01-01) | INFO |
| Twin / joint-limit / singularity violations | 0 / 0 / 0 | 0 / 0 / 0 | PASS |
| Safe-stop / Cat 1 / shutter compliance | 750/750 vac, 100.00% interrupts (0 breaches) | 100%, 0 breaches | PASS |
| Canonical mean cycle (Gen 4 vs TOPP-RA / Classic) | 9.5293 s vs 9.7182 s (-1.94%) / 5.0292 s | <= TOPP-RA, clamp >= classic | PASS |
| 10k MC paired mean cycle (Gen 4 vs TOPP-RA) | 4.9432 s vs 5.0276 s (-1.68%) | <= TOPP-RA | PASS |
| C++ native parity (Option A: 100% 20 Hz + 240 Hz interval proof) | 10099 C++ / 286 interval (0 GPU-pass/native-fail) | 100% C++, 0 mismatches | PASS |

> **Cycle-time bar note:** MCORE-268 originally targeted >=15% cycle-time improvement over baseline, which predates the 2026-12-20 speed-only controller decision and mcore_orc.timing speed-class clamp. SW-ORC classic (5.0292 s mean on canonical legs) runs at the hard TCP/joint cap with zero acceleration or corner limits and is the mathematical clamp floor (policy_s >= classic_s, ratio 1.895x in PhysX, 1.000x clamped in mcore_orc.timing). Against physically feasible TOPP-RA (already time-optimal on fixed polylines under identical accel, corner, torque, and friction caps), Gen 4 achieves -1.94% on canonical legs (9.5293 s vs 9.7182 s) and -1.68% on 10k paired MC (4.9432 s vs 5.0276 s). The >=15% target is physically unreachable for any legal speed-only policy under the classic clamp; by owner decision dated 2026-12-29 (recorded on MCORE-268), it is replaced by the safety-first bar: 0 collisions, 0 drops, 0 twin/joint/singularity violations, 100% safe-stop/Cat 1/shutter compliance, Gen 4 mean cycle <= TOPP-RA, and every mcore_orc.timing.rl-policy segment >= classic.

> **Wafer-loss bar note:** Owner decision (2027-01-01, MCORE-268): wafers lost off the fork after an unmitigated vacuum failure do not count against the Phase 6 0-drop bar. The 0-drop and 0-wafer-lost bar applies to every run without a vacuum fault (0 of 9,349: 0/99 Canonical + 0/9,250 MC non-vacuum-fault episodes). Vacuum-loss wafer loss stays reported in full (Gen 4: 420 = 410 unavoidable vac_limit + 10 feasible; paired TOPP-RA: 424; classic: 387 — Gen 4 loses ~8.5% / ~8% more wafers than classic under vacuum failure, which feeds into the later default-controller decision) and is addressed through the paddle vacuum robustness work (done at the end; no end-effector redesign).

## Canonical Recipe & Station-to-Station Matrix

| Suite group | Legs | Goal ok | Collisions | Drops | Gen 4 cycle [s] | TOPP-RA [s] | Delta vs TOPP-RA | Classic [s] | Peak jerk (Gen 4 / TOPP-RA) [rad/s^3] | Min clearance [mm] | Max slip [mm] |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|---:|---:|
| `recipe:e2e-smoke` | 12 | 12 | 0 | 0 | 13.2833 | 13.6000 | -2.33% | 6.7014 | 120.0 / 149.5 | 0.000 | 0.0000 |
| `recipe:tv1` | 30 | 30 | 0 | 0 | 11.2900 | 11.4850 | -1.70% | 6.7713 | 119.9 / 182.4 | 0.000 | 0.0000 |
| `stored_matrix` | 57 | 57 | 0 | 0 | 7.8123 | 7.9711 | -1.99% | 3.7603 | 120.0 / 182.4 | 0.010 | 0.0000 |

- `mcore_orc.timing` `rl-policy` clamp verified on **68** stored `transits.json` paths (`clamp_ok=True`, `DEFAULT=classic`).
- Excluded synthetic test-only legs (reported separately): `heldout-stored-0014`.

## 10,000-Episode Paired Monte Carlo Stress Suite

Fresh unseen held-out store: `heldout_phase6_s39266` (seed `39266`, hash `ac713d41d4c26419`, `181` random legs). Paired TOPP-RA control ran on all **10000** episodes with identical per-episode DR and fault draws.

| Stratum | Episodes | Collisions | Drops | Violations | Key outcome |
|---|---:|---:|---:|---:|---|
| `nominal_dr` | 6000 | 0 | 0 | 0 | goal 6000/6000, cycle 4.701 s vs 4.783 s (-1.72%), min margin 0.000 mm, max slip 0.0000 mm |
| `low_friction` | 1500 | 0 | 0 | 0 | goal 1500/1500, cycle 5.114 s vs 5.199 s (-1.62%), min margin 0.000 mm, max slip 0.0000 mm |
| `tolerance_corners` | 1000 | 0 | 0 | 0 | goal 1000/1000, cycle 6.143 s vs 6.240 s (-1.57%), min margin 0.000 mm, max slip 0.0000 mm |
| `vacuum_loss` | 750 | 0 | 0 | 0 | safe stops 750/750; on-path feasible 312: 265 kept, 37 moderate slip (0.25–60 mm), 10 `wafer_lost_off_fork`; on-path `vac_limit` 438: 0 kept, 28 moderate slip, 410 `wafer_lost_off_fork`, 0 normal lift-offs |
| `safety_interrupts` | 750 | 0 | 0 | 0 | door-open Cat 1 375/375; closing-shutter band-crossing safe halts 100/100, nominal 275/275, breaches 0 |

- **Exact `wafer_lost_off_fork` vs `drop` reporting (owner decision 2027-01-01):** `drops` (normal-force lift-off `eff_n <= 0`) = `0` across all `10,099` episodes. `wafer_lost_off_fork` (lateral Coulomb slip `> 60 mm` past the 100 mm fork edge) = **`0`** across all **`9,349`** non-vacuum-fault episodes (`0/99` Canonical + `0/9,250` MC non-vacuum-fault strata), satisfying the Phase 6 0-drop / 0-wafer-lost bar. Inside the `750` unmitigated vacuum-loss fault episodes (reported, non-gating per owner decision dated 2027-01-01), **`420`** wafers slide off the elevated tilted fork and fall onto the cell deck or a station below (`410` unavoidable on-path `vac_limit` + `10` on-path feasible; paired TOPP-RA loses `424`, production `classic` loses `387`). Wafer loss under unmitigated vacuum failure is addressed through the paddle vacuum robustness work (done at the end; no end-effector redesign).
- **Clopper-Pearson 95% upper bound on collision rate:** `0.000300` (`0/10000`).
- **Singularity & joint margin:** `min_joint_margin = 12.02 deg` (>= 10.0 deg rule), `min_sigma_min = 0.0154 m/rad` (hard floor 0.01 m/rad; 1606 samples under ARM-INT 0.10 reference, matching stored `transits.json` min 0.0440 m/rad).

## Authoritative C++ Twin Parity (`mcore_twin_native`, Option A)

- **Pass 1 (100% of trajectories at 20 Hz / 4 mm):** `10099` episodes checked, `0` collisions, `0` twin violations, `0` joint violations, `0` singularity violations, min margin `0.000 mm`.
- **Pass 2 (240 Hz + 0.05 mm interval proof on 100% Canonical + all tight `<1.0 mm` / fault anomalies):** `286` episodes, `292771` intervals, `0` bisected, `0` misses, `0` breaches, `0` unresolved, min margin `0.000 mm`.
- **GPU vs native agreement:** `0` GPU-pass/native-fail, `18` conservative GPU-only flags cleared natively.

## Compute Cost (RBPC)

- Store planning (`heldout_phase6_s39266`): `4.92` WSL CPU-h
- GPU rollouts (RTX 5070 Ti): `0.75` GPU-h policy + `0.97` GPU-h paired control = **`1.73` GPU-h**
- WSL C++ parity (`nice -n 10`, 3 workers): `4.65` CPU-h (20 Hz 100%) + `1.36` CPU-h (240 Hz interval proof) = **`6.01` CPU-h**

## Visuals

![Pareto frontier: cycle time vs clearance vs slip](../img/p6_pareto_frontier.png)

![10k Monte Carlo stress strata breakdown](../img/p6_mc_strata_summary.png)

![Worst-case stress trajectory rollouts](../img/p6_worst_case_rollouts.gif)

## Planner Joint-Margin Tracking Buffer (`PLAN_RULES_VERSION = 5`)

- **Constant & sizing basis:** `Twin.JOINT_PLAN_MARGIN_DEG = 1.0 deg` (planner enforces `>= 11.0 deg`; runtime rule stays `10.0 deg`; PM-approved 2026-12-29). Measured across all `20,198` Phase 6 v4 episodes (10,099 policy + 10,099 paired TOPP-RA): worst joint-margin tracking drop = `0.4439 deg` (p99.9 `0.3092 deg`), worst per-joint polyline tracking error = `0.5610 deg`. The `1.0 deg` buffer provides `2.25x` margin over the worst margin drop and `1.78x` margin over the worst per-joint tracking error.
- **Production `classic` timing on `heldout-rnd-39266-00097`:** Under v4 (`10.0180 deg` planned corner), production `classic` dipped to `9.9690 deg` even at **zero DR**, and dipped `< 10.0 deg` on **27/44** MC episodes down to `9.8365 deg`. After v5 replanning (`15.8740 deg` planned corner), production `classic` records **0/44** dips `< 10.0 deg` (`min = 15.8740 deg` at zero DR and across all 44 MC episodes).
- **Reconciliation of pre-v5 findings (PM questions 3c, 3d, 3e):** In the pre-v5 v4 run, **100%** of the `27` policy dips and `24` paired TOPP-RA dips occurred on the single leg `heldout-rnd-39266-00097` (44 MC episodes total). The 3 extra policy dips (`k=2255, 2798, 3160`, all `nominal_dr`) happened because Gen 4 traversed the J3=-10.018 deg corner slightly faster (`|qd|_max ~ 6.3-6.4 deg/s` vs TOPP-RA `5.0-5.1 deg/s`), dipping `0.002-0.004 deg` below 10.0 deg (`9.9956-9.9983 deg`) while TOPP-RA stayed `0.004-0.008 deg` above (`10.0040-10.0076 deg`). All `20/20` pre-v5 `nominal_dr` goal misses (`5980/6000`) had `goal_reached == True` and were excluded solely by that `00097` joint-margin violation (now **6000/6000**). Likewise, the pre-v5 C++ parity row failed **solely** due to those 27 joint-margin violations on `00097` (2 coarse 20 Hz chord amber flags on `heldout-stored-0019` and `heldout-stored-0021` were cleared by 240 Hz interval proof at `+0.05/+0.09 mm`); under v5, C++ parity is **PASS** with `0` collisions and `0` violations.
- **Store & v4->v5 compatibility certificate:** `heldout_phase6_s39266` updated to `content_hash=ac713d41d4c26419`, archive `heldout_v5.jsonl` SHA-256 `51fc97903c81bcd2d1d61a3fbf2c6e8f0f74c41526072d689cd47fd75e812891` (179/181 legs byte-identical; only `00097` and `00145` replanned). All `68/68` stored `transits.json` paths (`min = 12.9282 deg`), `100/100` canonical legs, and both `e2e-smoke` and `tv1` recipe dry-runs pass v5 unchanged. `arm_transit/gen4/v1` keeps `trained_at_hashes.plan_rules = dede1cecd902ca7a` (v4 history) and is bridged to v5 (`a39337dcd969a23a`) by `models/arm_transit/gen4/v1/v4_to_v5_compatibility.json`.

## Vacuum-Loss Accounting, Controller Comparison & Fall-Height Analysis

- **Accounting of all 750 unmitigated vacuum-loss draws (PM question 3a):** Under the legacy Gen 2 off-path levelling envelope (which assumed off-path wrist levelling Gen 4 does not perform), the `402` nominally feasible draws split into `265` wafer kept (`<= 0.25 mm`), **`61` moderate slip (`0.25-60 mm`, range `0.271-57.514 mm`, median `3.087 mm`)**, and `76` `wafer_lost_off_fork` (`> 60 mm`); the `348` `vac_limit` draws split into `0` kept, `4` moderate slip, and `344` `wafer_lost_off_fork`. After updating `p4_vacuum_envelope` and `vacuum_limit_independent()` to the actual **on-path speed-only stop** (owner decision Q17, `2.0 rad/s^2` decel + `1.0 s` hold at exact `mu_s`), the same 750 draws partition into **`312` on-path feasible** (`265` kept + `37` moderate slip + `10` `wafer_lost_off_fork` where path curvature during braking carried `tilt_at_stop > atan(mu_s)`) and **`438` on-path `vac_limit`** (`0` kept + `28` moderate slip + `410` `wafer_lost_off_fork`).
- **Definition of `wafer_lost_off_fork` vs `drop` (PM question 3b):** `TransitCore` models wafer contact via a 2D analytical Coulomb point-mass integrator on an infinite paddle plane. `drop` counts normal contact loss (`eff_n <= 0`: `0/10,099`). `wafer_lost_off_fork` counts lateral slip `||slip|| > 60 mm` (50 mm wafer radius + 10 mm overhang past the fork edge). In **420/420** `wafer_lost_off_fork` cases, the fork is elevated `160.4-673.2 mm` above the deck with `tilt_at_stop > atan(mu_s)`: physically, the wafer slides off the fork and **falls onto the cell deck or a station below** — a drop in plain terms, never at rest on the paddle.

### Controller Comparison Under Identical 750 Unmitigated Vacuum-Loss Fault Draws

| Controller | Episodes | Safe stops held | Wafer kept (<=0.25 mm) | Moderate slip (0.25–60 mm) | `wafer_lost_off_fork` (>60 mm) | On-path feasible / `vac_limit` | Normal lift-off drops |
|---|---:|---:|---:|---:|---:|---|---:|
| Gen 4 policy | 750 | 750 | 265 | 65 | **420** | 312 / 438 | 0 |
| Paired TOPP-RA | 750 | 750 | 261 | 65 | **424** | 311 / 439 | 0 |
| Production `classic` | 750 | 750 | 275 | 88 | **387** | 336 / 414 | 0 |

All three speed-only controllers lose `387–424` wafers under unmitigated vacuum loss at up to 30 deg tilt; **plainly, the trained Gen 4 controller (`420`) loses about 8% (`+8.5%`, `+33` wafers) more wafers than production `classic` (`387`) under unmitigated vacuum failure** (paired TOPP-RA loses `424`), because faster traversal changes the exact pose and tilt reached at `t_loss`. This ~8% gap under vacuum failure feeds directly into the later default-controller decision. Per owner decision dated **2027-01-01**, unmitigated vacuum-fault wafer loss is reported in full as a non-gating metric and is fixed through the paddle vacuum robustness work (done at the end; no end-effector redesign).

### Fall Heights & Landing Surfaces (`wafer_lost_off_fork`, 420 Gen 4 cases, exact mesh raycast)

- **Fork exit height above deck:** min `160.4 mm`, median `386.5 mm`, max `673.2 mm`.
- **Vertical fall height to first surface:** min `47.9 mm`, p25 `221.6 mm`, median **`308.5 mm`**, p75 `374.3 mm`, p95 `479.4 mm`, max **`618.2 mm`**.
- **Landing surface distribution (420 cases):** `FRM-BAS (deck)`: 162, `RCK (ARM-RCK)`: 122, `WET-BNC (WET-EXH)`: 34, `CUR-HOT (CUR-HOT)`: 33, `PRS (PRS-MFR)`: 16, `RCK (PRS-T4N)`: 14, `RCK (PRS-T2P)`: 14, `RCK (PRS-T3D)`: 8, `PRS (PRS-CXY)`: 6, `WIO (WIO-PAL)`: 3, `PRS (PRS-CHK)`: 3, `PRS (PRS-OPT)`: 3, `PRS (PRS-FST)`: 2.

| Episode `k` | Leg | `mu_s` | Tilt at loss / stop [deg] | Exit height above deck [mm] | Fall height [mm] | Landing surface (part) |
|---:|---|---:|---:|---:|---:|---|
| `8808` | `heldout-rnd-39266-00063` | 0.258 | 18.0 / 17.9 | 618.2 | **618.2** | `FRM-BAS (deck)` (deck top) |
| `8988` | `heldout-rnd-39266-00063` | 0.196 | 16.7 / 16.6 | 610.2 | **610.2** | `FRM-BAS (deck)` (deck top) |
| `8949` | `heldout-rnd-39266-00077` | 0.253 | 21.3 / 17.8 | 605.7 | **588.7** | `WIO (WIO-PAL)` (WIO-PAL-M05 sub-plate) |
| `8968` | `heldout-rnd-39266-00063` | 0.256 | 16.4 / 16.1 | 609.9 | **573.6** | `PRS (PRS-MFR)` (tray) |
| `8788` | `heldout-rnd-39266-00063` | 0.215 | 16.5 / 16.3 | 609.7 | **573.4** | `PRS (PRS-MFR)` (tray) |
| `8629` | `heldout-rnd-39266-00077` | 0.162 | 14.7 / 10.9 | 542.1 | **542.1** | `FRM-BAS (deck)` (deck top) |
| `8545` | `heldout-rnd-39266-00046` | 0.228 | 19.4 / 18.5 | 530.2 | **530.2** | `FRM-BAS (deck)` (deck top) |
| `8785` | `heldout-rnd-39266-00046` | 0.153 | 19.6 / 18.5 | 529.5 | **529.5** | `FRM-BAS (deck)` (deck top) |
| `8605` | `heldout-rnd-39266-00046` | 0.241 | 19.4 / 18.5 | 527.8 | **527.8** | `FRM-BAS (deck)` (deck top) |
| `9008` | `heldout-rnd-39266-00063` | 0.249 | 21.4 / 21.6 | 630.7 | **527.7** | `PRS (PRS-MFR)` (granite) |

