# Phase 7 Deterministic Runtime Safety Shield Validation Report (`MCORE-269`)

Plane: [MCORE-269](https://plane.raybello.com/voltpak/browse/MCORE-269/) (SW-ORC) · Epic: [MCORE-261](https://plane.raybello.com/voltpak/browse/MCORE-261/)

> **Non-Safety-Function Boundary:** Software motion shield only — NOT a safety function under IEC/UL 61010-1. ELC-PWR, SAF-HAZ, and ICD-09 hardware interlocks remain independent and non-overridable.

## Summary

- **Model:** `arm_transit/gen4/v1` (`stage=candidate`, format `mcore-rl-numpy-mlp-v1`, pure-NumPy, zero ONNX Runtime)
- **Twin checker:** `native` (`geometry=fbef6b459b9172db`, `plan_rules=a39337dcd969a23a`)
- **Default SW-ORC timing:** `classic` (unchanged; `rl-policy` is opt-in only)
- **CPU inference latency (1,000 queries):** **p50 = `0.0637 ms`**, **p99 = `0.0984 ms`** (`< 1.0 ms` target — **PASS**)
- **Fault-injection interception:** **`15/15` (100.0%)** intercepted with deterministic fallback or Cat 1 safe hold
- **Shielded dry-run rejection rate (valid `gen4/v1`):** **`0/216` (`0.00%`)**

## Shielded Dry-Runs (`arm_transit/gen4/v1`, `rl-policy`)

| Suite | Checks | Fallbacks | Holds | Rejection Rate | Min Clearance Slack | Min Slip Margin | Verdict |
|---|---:|---:|---:|---:|---:|---:|---|
| Canonical `transits.json` legs (68) | `68` | `0` | `0` | `0.00%` | `+0.04 mm` | `53.2%` | **PASS** |
| Recipe `e2e-smoke` (15 steps) | `30` | `0` | `0` | `0.00%` | `+0.04 mm` | `53.5%` | **PASS** |
| Recipe `tv1` (39 steps) | `118` | `0` | `0` | `0.00%` | `+0.04 mm` | `55.9%` | **PASS** |

## Injected Unsafe-Action Audit (100% Interception)

| Fault Class | Expected Reason | Shield Verdict | Intercepted |
|---|---|---|---|
| Collision (red contact) | `SHIELD_COLLISION` | `HOLD` (`SHIELD_CLASSIC_UNVERIFIED`) | **YES** |
| Clearance breach (amber) | `SHIELD_CLEARANCE_BREACH` | `HOLD` (`SHIELD_CLASSIC_UNVERIFIED`) | **YES** |
| Joint-limit / v5 buffer (<11 deg) | `SHIELD_JOINT_LIMIT` | `HOLD` (`SHIELD_CLASSIC_UNVERIFIED`) | **YES** |
| Singularity (sigma_min floor) | `SHIELD_SINGULARITY` | `HOLD` (`SHIELD_CLASSIC_UNVERIFIED`) | **YES** |
| Over-speed (TCP / joint cap) | `SHIELD_OVER_SPEED` | `FALLBACK` (`SHIELD_OVER_SPEED`) | **YES** |
| Over-acceleration | `SHIELD_OVER_ACCEL` | `HOLD` (`SHIELD_CLASSIC_UNVERIFIED`) | **YES** |
| Over-jerk | `SHIELD_OVER_JERK` | `HOLD` (`SHIELD_CLASSIC_UNVERIFIED`) | **YES** |
| Wafer tilt > 30 deg | `SHIELD_TILT_EXCEEDED` | `HOLD` (`SHIELD_CLASSIC_UNVERIFIED`) | **YES** |
| Wafer friction cone (eta > 1) | `SHIELD_FRICTION_CONE` | `HOLD` (`SHIELD_CLASSIC_UNVERIFIED`) | **YES** |
| Segment shorter than classic | `SHIELD_SEGMENT_SHORTER_THAN_CLASSIC` | `FALLBACK` (`SHIELD_SEGMENT_SHORTER_THAN_CLASSIC`) | **YES** |
| Wrong weights SHA-256 | `SHIELD_WEIGHTS_HASH_MISMATCH` | `FALLBACK` (`SHIELD_WEIGHTS_HASH_MISMATCH`) | **YES** |
| Wrong geometry/plan_rules hash | `SHIELD_TWIN_HASH_MISMATCH` | `FALLBACK` (`SHIELD_TWIN_HASH_MISMATCH`) | **YES** |
| NaN / Inf policy output | `SHIELD_NONFINITE_OUTPUT` | `FALLBACK` (`SHIELD_NONFINITE_OUTPUT`) | **YES** |
| Inference timeout (>5 ms) | `SHIELD_INFERENCE_TIMEOUT` | `FALLBACK` (`SHIELD_INFERENCE_TIMEOUT`) | **YES** |
| Candidate model on hardware | `SHIELD_STAGE_NOT_PRODUCTION` | `FALLBACK` (`SHIELD_STAGE_NOT_PRODUCTION`) | **YES** |
