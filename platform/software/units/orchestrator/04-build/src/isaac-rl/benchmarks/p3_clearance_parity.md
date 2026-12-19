# Phase 3 · GPU clearance evaluator, safety invariants and CMDP (MCORE-265)

- **Plane:** [MCORE-265](https://plane.raybello.com/voltpak/browse/MCORE-265/) (SW-ORC), epic [MCORE-261](https://plane.raybello.com/voltpak/browse/MCORE-261/)
- **Timestamp (UTC):** `2026-12-19T09:44:48Z` · **Git SHA:** `b447a9ad47de739c5de42efac870c0b3f4207278` · **GPU:** NVIDIA GeForce RTX 5070 Ti · twin pack geometry `87b42ae1a08aacc7`
- **Exit criterion (0 false negatives vs `mcore_twin_native`):** **PASS** — 0 false negatives, 0 rule-selection mismatches, 0 twin pairs the evaluator does not check.

> Training aid only. The authoritative shield is `mcore_orc.twin` / `mcore_twin_native` (ADR-0025); the evaluator is never in the path from a policy to the arm.

## 1. Parity on sampled cell states

500 states, weighted toward the rule boundaries (`scripts/p3_parity_states.py`, native twin in WSL2: 46.1 states/s single-pose `check_path`). State kinds: boundary:ARM_OTHER_STATION 30, boundary:ARM_OWN_STATION 25, boundary:CRADLE_FIT 15, boundary:CRADLE_ZONE 15, boundary:DECK 2, boundary:JOINT_MARGIN 15, boundary:PAIR_RULE 20, boundary:SELF 8, boundary:SELF_NEAR 2, boundary:SHUTTER_BAND 15, boundary:SIGMA_MIN 15, boundary:STRUCT_ARM 25, boundary:STRUCT_DECK 10, boundary:STRUCT_ELC 10, boundary:STRUCT_ENC 20, boundary:TOOL_OTHER_STATION 25, boundary:TOOL_OWN_STATION 25, boundary:TOOL_RAISED_LID 20, boundary:WALLS 20, random 183.
Evaluator models: link point spheres (the twin's icospheres, radius max(r, 1)/0.93), vendor link meshes (vertex + edge samples, spacing 0.5 mm) against the park cradle, tool meshes (face samples, covering radius <= 0.5 mm), the true wafer (0.55 mm, `wee_params.WAFER_T_MAX`; the twin uses a 0.6 mm prism). Distances are exact (to the covering radii) below rule + 5.0 mm, lower bounds above.

**State level** (any twin violation): TP 378 · FP 4 · **FN 0** · TN 118.

| Rule class | TP | FP | FN | TN | worst disagreement where the twin is under its rule [mm] (n) | max evaluator above twin there [mm] |
|---|---:|---:|---:|---:|---:|---:|
| ARM_OTHER_STATION | 341 | 2 | **0** | 61685 | 0.462 (129) | +0.003 |
| ARM_OWN_STATION | 63 | 1 | **0** | 9824 | 0.428 (32) | +0.003 |
| TOOL_OTHER_STATION | 182 | 5 | **0** | 24441 | 0.502 (91) | -0.382 |
| TOOL_OWN_STATION | 186 | 6 | **0** | 3347 | 0.504 (58) | -0.381 |
| TOOL_RAISED_LID | 40 | 4 | **0** | 315 | 0.495 (37) | -0.429 |
| PAIR_RULE | 26 | 5 | **0** | 1080 | 0.497 (21) | -0.423 |
| STRUCT_ARM | 469 | 13 | **0** | 2217 | 0.500 (152) | -0.007 |
| STRUCT_ENC | 1084 | 11 | **0** | 1265 | 5.456 (590) | +0.005 |
| STRUCT_DECK | 51 | 0 | **0** | 54 | 0.502 (17) | -0.023 |
| STRUCT_ELC | 42 | 0 | **0** | 87 | 0.495 (23) | +0.004 |
| CRADLE_FIT | 1 | 2 | **0** | 333 | 0.245 (1) | -0.245 |
| CRADLE_ZONE | 166 | 11 | **0** | 835 | 0.503 (59) | -0.235 |
| WALLS | 641 | 0 | **0** | 3606 | 0.054 (133) | +0.054 |
| DECK | 14 | 0 | **0** | 2486 | 0.005 (4) | +0.005 |
| SELF | 101 | 1 | **0** | 13127 | 0.502 (14) | -0.234 |
| SELF_NEAR | 3 | 1 | **0** | 2496 | – | – |
| JOINT_MARGIN | 110 | 0 | **0** | 390 | 0.000 (110) | +0.000 |
| SHUTTER_BAND | 48 | 0 | **0** | 452 | – | – |
| SIGMA_MIN | 42 | 0 | **0** | 458 | 0.000 (42) | +0.000 |

Where the twin is under its rule it has used its fine model (point spheres; the exact link mesh at the cradle), so the two answers are comparable: the evaluator is never more than 0.06 mm above the twin there (walls: the true wafer is 0.05 mm thinner than the twin's prism). Where the twin is at or above its rule it reports its grown-hull pre-check, a looser model, so the evaluator can read several mm more; both call those pairs clear. False positives come from the covering radii (<= 0.5 mm), the sphere radius rounding, and the vendor-mesh check at the cradle (section 4). The largest gap where the twin is under its rule is on the enclosure: the wafer against the roof panel, which has the FFU opening (not closed, so the winding-number sign reads points under the opening as partly inside), evaluator up to 5.5 mm lower: stricter, never laxer.

Boundary quotas not met (too few candidate pairs near the rule in the seed pool; these classes are still exercised by the random states, see the TP/TN counts): link-to-deck plane 2 of 15, deck plates 10 of 15, arm self 8 of 20, self contact-only 2 of 10; the slots went to random states. The cradle fit zone is only park (0.5 deg) and the 15 mm park exit leg, where the twin and the evaluator both stay above the 1 mm floor except where noted.

![Parity](../img/p3_parity.png)

## 2. Throughput and memory (RTX 5070 Ti, CUDA_VISIBLE_DEVICES=0)

| What | envs | time per call | states or env-steps / s | peak memory |
|---|---:|---:|---:|---|
| evaluator alone, parity states (boundary-heavy) | 256 | 0.36187 s | 707.4 states/s | torch 346.7 MiB |
| evaluator alone, parity states (boundary-heavy) | 1024 | 1.09313 s | 936.8 states/s | torch 764.5 MiB |
| CMDP core step (kinematic), transit states | 256 | 0.1497 s | 1710.1 env-steps/s | torch 194.0 MiB |
| CMDP core step (kinematic), transit states | 1024 | 0.2963 s | 3456.3 env-steps/s | torch 740.6 MiB |
| Isaac Lab DirectRLEnv (PhysX arm + core) | 256 | 0.3361 s | 761.8 env-steps/s | GPU 0 3924 MiB (nvidia-smi) |
| Isaac Lab DirectRLEnv (PhysX arm + core) | 1024 | 0.6421 s | 1594.7 env-steps/s | GPU 0 4984 MiB (nvidia-smi) |

All runs stay under the 10 GiB VRAM limit. The evaluator evaluates every twin rule every step; most of its time is the winding-number BVH queries of the pairs within the refine margin.

## 3. Rules and safety numbers: sources

Every value is read at run time; none is retyped. `twin_rules.load_twin_rules` refuses a twin.yaml with provisional exclusions.

| Rule | Value | Source |
|---|---|---|
| `rules.arm_other_station` | 20.0 | `platform/software/units/orchestrator/02-design/orc/mcore_orc/config/twin.yaml:5` |
| `rules.arm_own_station` | 10.0 | `platform/software/units/orchestrator/02-design/orc/mcore_orc/config/twin.yaml:6` |
| `rules.arm_walls` | 30.0 | `platform/software/units/orchestrator/02-design/orc/mcore_orc/config/twin.yaml:7` |
| `rules.arm_deck` | 10.0 | `platform/software/units/orchestrator/02-design/orc/mcore_orc/config/twin.yaml:8` |
| `rules.tool_other_station` | 20.0 | `platform/software/units/orchestrator/02-design/orc/mcore_orc/config/twin.yaml:9` |
| `rules.tool_own_station` | 3.0 | `platform/software/units/orchestrator/02-design/orc/mcore_orc/config/twin.yaml:10` |
| `rules.tool_raised_lid` | 10.0 | `platform/software/units/orchestrator/02-design/orc/mcore_orc/config/twin.yaml:11` |
| `rules.joint_margin_deg` | 10.0 | `platform/software/units/orchestrator/02-design/orc/mcore_orc/config/twin.yaml:12` |
| `structure.rules.ARM` | 10.0 | `platform/software/units/orchestrator/02-design/orc/mcore_orc/config/twin.yaml:56` |
| `structure.rules.ENC` | 30.0 | `platform/software/units/orchestrator/02-design/orc/mcore_orc/config/twin.yaml:57` |
| `structure.rules.DECK` | 10.0 | `platform/software/units/orchestrator/02-design/orc/mcore_orc/config/twin.yaml:58` |
| `structure.rules.ELC` | 20.0 | `platform/software/units/orchestrator/02-design/orc/mcore_orc/config/twin.yaml:59` |
| `structure.cradle.fit_floor` | 1.0 | `platform/software/units/orchestrator/02-design/orc/mcore_orc/config/twin.yaml:68` |
| `structure.cradle.zone_floor` | 5.0 | `platform/software/units/orchestrator/02-design/orc/mcore_orc/config/twin.yaml:69` |
| `structure.cradle.zone_mm` | 60.0 | `platform/software/units/orchestrator/02-design/orc/mcore_orc/config/twin.yaml:70` |
| `structure.cradle.parts` | ['ARM-INT-P0[789] park cradle*', 'ARM-INT-C1[2-5] park cradle*'] | `platform/software/units/orchestrator/02-design/orc/mcore_orc/config/twin.yaml:64` |
| `structure.cradle.seating` | {'ARM-INT-P08 park cradle head link3': ['link3'], 'ARM-INT-P09 park cradle head link6': ['link6']} | `platform/software/units/orchestrator/02-design/orc/mcore_orc/config/twin.yaml:65` |
| `shutter_band.x` | [696.0, 715.0] | `platform/software/units/orchestrator/02-design/orc/mcore_orc/config/twin.yaml:96` |
| `shutter_band.clearance` | 10.0 | `platform/software/units/orchestrator/02-design/orc/mcore_orc/config/twin.yaml:97` |
| `walls.x` | [30.0, 970.0] | `platform/software/units/orchestrator/02-design/orc/mcore_orc/config/twin.yaml:15` |
| `walls.y` | [30.0, 820.0] | `platform/software/units/orchestrator/02-design/orc/mcore_orc/config/twin.yaml:16` |
| `walls.roof_z` | 980.0 | `platform/software/units/orchestrator/02-design/orc/mcore_orc/config/twin.yaml:17` |
| `walls.deck_z` | 186.18 | `platform/software/units/orchestrator/02-design/orc/mcore_orc/config/twin.yaml:18` |
| `pair_rules[tool-fork x PRS-DCK]` | 2.0 | `platform/software/units/orchestrator/02-design/orc/mcore_orc/config/twin.yaml:79` |
| `pair_rules[fork-tines x PRS-DCK]` | 2.0 | `platform/software/units/orchestrator/02-design/orc/mcore_orc/config/twin.yaml:80` |
| `pair_rules[wafer x PRS-DCK]` | 2.0 | `platform/software/units/orchestrator/02-design/orc/mcore_orc/config/twin.yaml:81` |
| `pair_rules[fork-neck x PRS-DCK]` | 2.0 | `platform/software/units/orchestrator/02-design/orc/mcore_orc/config/twin.yaml:82` |
| `pair_rules[tool-docking x PRS-DCK]` | -1000000000.0 | `platform/software/units/orchestrator/02-design/orc/mcore_orc/config/twin.yaml:83` |
| `self_rule_mm` | 5.0 | `platform/software/units/orchestrator/02-design/orc/mcore_orc/twin/selfcol.py:32` |
| `self_near_rule_mm` | 0.0 | `platform/software/units/orchestrator/02-design/orc/mcore_orc/twin/selfcol.py:33` |
| `sigma_min_m_rad` | 0.1 | `stations/arm-station/units/arm-integration/02-design/calcs/study.py:15` |
| `wafer_t_mm` | 0.525 | `stations/arm-station/units/wafer-end-effector/02-design/calcs/wee_params.py:40` |
| `wafer_t_max_mm` | 0.55 | `stations/arm-station/units/wafer-end-effector/02-design/calcs/wee_params.py:41` |

| Safety invariant | Value | Source |
|---|---|---|
| `tcp_speed_cap_mm_s` | 250.0 | `platform/software/units/orchestrator/02-design/orc/mcore_orc/devices/arm.py:20` |
| `tcp_speed_cap_adr_mm_s` | 250.0 | `00-program/decisions/ADR-0019-arm-cat1-stop-guard-locking-development-mode.md:32` |
| `tcp_corridor_mm_s` | 20.0 | `platform/software/units/orchestrator/02-design/orc/mcore_orc/devices/arm.py:20` |
| `cat1_decel_m_s2` | 2.0 | `00-program/interfaces/ICD-09-power-safety-signals.md:68` |
| `cat1_decel_wafer_m_s2` | 1.0 | `00-program/interfaces/ICD-09-power-safety-signals.md:68` |
| `k5_open_s` | 0.5 | `00-program/interfaces/ICD-09-power-safety-signals.md:68` |
| `arm_stop_ms` | 20.0 | `00-program/interfaces/ICD-09-power-safety-signals.md:69` |
| `stop_category` | Cat 1 | `00-program/interfaces/ICD-09-power-safety-signals.md:106` |
| `door_auto` | arm parks (Cat 1), arm power off, then door unlocks | `platform/safety/units/hazard-analysis/02-design/interlocks.md:55` |
| `door_open_stop` | motion + heater rails off; WET PERMIT off | `platform/safety/units/hazard-analysis/02-design/interlocks.md:46` |
| `dev_mode` | arm only while the enabling button is held, ≤ 250 mm/s | `platform/safety/units/hazard-analysis/02-design/interlocks.md:58` |
| `dev_mode_logic` | arm rail (K5) may stay closed with a front door open **only if** | `00-program/interfaces/ICD-09-power-safety-signals.md:105` |
| `compliance` | IEC/UL 61010-1 | `platform/safety/units/hazard-analysis/01-requirements/requirements.md:14` |
| `iso10218` | ISO 10218-1 | `00-program/decisions/ADR-0019-arm-cat1-stop-guard-locking-development-mode.md:32` |
| `wafer_slip_mm` | 0.5 | `00-program/interfaces/ICD-03-wafer-handoff.md:148` |
| `never_slips` | never slips on the paddle | `stations/arm-station/units/arm-integration/01-requirements/requirements.md:25` |
| `moving_mass_kg` | 4.3 | `stations/arm-station/units/arm-integration/02-design/calcs/arm_calcs.py:274` |
| `kinetic_energy_cap_j` | None | `UNVERIFIED: no MCore, SAF-HAZ or ICD source; derived reference 0.134 J = 0.5 x 4.3 kg (stations/arm-station/units/arm-integration/02-design/calcs/arm_calcs.py:274) x (250 mm/s)^2, not a requirement` |
| `iso10218_clause` | None | `UNVERIFIED: ADR-0019 cites ISO 10218-1 reduced speed without a clause (SAF-HAZ fmea_build.py says 'clause UNVERIFIED')` |

### MCORE-265 rule list vs the sources (the source wins)

| Rule | Plane | Source | Status |
|---|---|---|---|
| `arm_other_station` | 20.0 | 20.0 (`platform/software/units/orchestrator/02-design/orc/mcore_orc/config/twin.yaml:5`) | same |
| `arm_own_station` | 10.0 | 10.0 (`platform/software/units/orchestrator/02-design/orc/mcore_orc/config/twin.yaml:6`) | same |
| `arm_walls` | 30.0 | 30.0 (`platform/software/units/orchestrator/02-design/orc/mcore_orc/config/twin.yaml:7`) | same |
| `arm_deck` | 10.0 | 10.0 (`platform/software/units/orchestrator/02-design/orc/mcore_orc/config/twin.yaml:8`) | same |
| `tool_other_station` | 20.0 | 20.0 (`platform/software/units/orchestrator/02-design/orc/mcore_orc/config/twin.yaml:9`) | same |
| `tool_own_station` | 3.0 | 3.0 (`platform/software/units/orchestrator/02-design/orc/mcore_orc/config/twin.yaml:10`) | same |
| `tool_raised_lid` | 10.0 | 10.0 (`platform/software/units/orchestrator/02-design/orc/mcore_orc/config/twin.yaml:11`) | same |
| `prs_dck_pair` | 2.0 | 2.0 (`platform/software/units/orchestrator/02-design/orc/mcore_orc/config/twin.yaml:79`) | same |
| `shutter_band_x0` | 696.0 | 696.0 (`platform/software/units/orchestrator/02-design/orc/mcore_orc/config/twin.yaml:96`) | same |
| `shutter_band_x1` | 715.0 | 715.0 (`platform/software/units/orchestrator/02-design/orc/mcore_orc/config/twin.yaml:96`) | same |
| `shutter_band_clearance` | 10.0 | 10.0 (`platform/software/units/orchestrator/02-design/orc/mcore_orc/config/twin.yaml:97`) | same |
| `cradle_fit_floor` | 1.0 | 1.0 (`platform/software/units/orchestrator/02-design/orc/mcore_orc/config/twin.yaml:68`) | same |
| `cradle_zone_floor` | 5.0 | 5.0 (`platform/software/units/orchestrator/02-design/orc/mcore_orc/config/twin.yaml:69`) | same |
| `joint_margin_deg` | 10.0 | 10.0 (`platform/software/units/orchestrator/02-design/orc/mcore_orc/config/twin.yaml:12`) | same |
| `sigma_min_m_rad` | 0.1 | 0.1 (`stations/arm-station/units/arm-integration/02-design/calcs/study.py:15`) | same |
| `structure.rules.ARM` | – | 10.0 (`platform/software/units/orchestrator/02-design/orc/mcore_orc/config/twin.yaml:56`) | not in the Plane list (added) |
| `structure.rules.ENC` | – | 30.0 (`platform/software/units/orchestrator/02-design/orc/mcore_orc/config/twin.yaml:57`) | not in the Plane list (added) |
| `structure.rules.DECK` | – | 10.0 (`platform/software/units/orchestrator/02-design/orc/mcore_orc/config/twin.yaml:58`) | not in the Plane list (added) |
| `structure.rules.ELC` | – | 20.0 (`platform/software/units/orchestrator/02-design/orc/mcore_orc/config/twin.yaml:59`) | not in the Plane list (added) |
| `structure.cradle.zone_mm` | – | 60.0 (`platform/software/units/orchestrator/02-design/orc/mcore_orc/config/twin.yaml:70`) | not in the Plane list (added) |
| `selfcol.SELF_RULE_MM` | – | 5.0 (`platform/software/units/orchestrator/02-design/orc/mcore_orc/twin/selfcol.py:32`) | not in the Plane list (added) |
| `selfcol.NEAR_RULE_MM` | – | 0.0 (`platform/software/units/orchestrator/02-design/orc/mcore_orc/twin/selfcol.py:33`) | not in the Plane list (added) |
| `pair_rules[tool-docking x PRS-DCK]` | – | -1000000000.0 (`platform/software/units/orchestrator/02-design/orc/mcore_orc/config/twin.yaml:83`) | not in the Plane list (added) |
| `sigma_min source` | – | 0.1 (`stations/arm-station/units/arm-integration/02-design/calcs/study.py:15`) | ARM-INT pose acceptance, not a twin.yaml rule |

## 4. Finding: the twin's link point model does not enclose the vendor link meshes

| Link | vendor vertices | outside every point sphere | worst [mm] | vendor decimation dev [mm] |
|---|---:|---:|---:|---:|
| link1 | 3303 | 0 (0.0 %) | -0.02 | 0.48 |
| link2 | 7814 | 60 (0.77 %) | 6.26 | 2.49 |
| link3 | 7780 | 69 (0.89 %) | 6.28 | 0.82 |
| link4 | 7948 | 32 (0.4 %) | 5.48 | 0.52 |
| link5 | 7954 | 8 (0.1 %) | 3.64 | 0.44 |
| link6 | 7932 | 4 (0.05 %) | 0.53 | 0.39 |

On the 500 parity states the native twin passes **25** pairs (24 states) where the vendor mesh of the same link is below the rule, **3** of them at or below 0 mm; by class STRUCT_ARM 11, CRADLE_FIT 2, CRADLE_ZONE 10, ARM_OTHER_STATION 2. The twin falls back to the vendor mesh only against the park-cradle parts and only after the sphere distance is under the rule, so a sphere distance just above the rule hides a vendor-mesh contact. Worst cases:

| state | pair | twin [mm] | vendor lower bound [mm] | rule [mm] | class |
|---:|---|---:|---:|---:|---|
| 220 | link2 → `ARM-INT|part:ARM-INT-C13 park cradle tie-rod link3 (COTS, simplified)` | 11.12 | -8.81 | 10.0 | STRUCT_ARM |
| 54 | link2 → `ARM-INT|part:ARM-INT-C13 park cradle tie-rod link3 (COTS, simplified)` | 10.88 | -7.88 | 10.0 | STRUCT_ARM |
| 171 | link2 → `ARM-INT|part:ARM-INT-C13 park cradle tie-rod link3 (COTS, simplified)` | 11.21 | -7.79 | 10.0 | STRUCT_ARM |
| 365 | link4 → `ARM-INT|part:ARM-INT-P08 park cradle head link3` | 1.09 | 0.84 | 1.0 | CRADLE_FIT |
| 363 | link4 → `ARM-INT|part:ARM-INT-P08 park cradle head link3` | 1.13 | 0.88 | 1.0 | CRADLE_FIT |
| 374 | link6 → `ARM-INT|part:ARM-INT-C13 park cradle tie-rod link6 (COTS, simplified)` | 6.71 | 0.97 | 5.0 | CRADLE_ZONE |
| 370 | link3 → `ARM-INT|part:ARM-INT-P08 park cradle head link3` | 8.45 | 2.55 | 5.0 | CRADLE_ZONE |
| 290 | link6 → `ARM-INT|part:ARM-INT-C13 park cradle tie-rod link6 (COTS, simplified)` | 8.12 | 2.74 | 5.0 | CRADLE_ZONE |

The Python twin confirms state 54 directly: link2 to the C13 tie rod, hull −1.18 mm, point model 10.88 mm, vendor mesh −3.67 mm (deviations subtracted), reported 10.88 mm ok. Not changed here (the shield changes only with its own owner review, ADR-0025); reported for Intake with a proposed fix: use the vendor mesh for every link-to-structure pair within rule + the point-model gap (6.3 mm + vendor deviation), or regenerate the ARM-INT point model so it encloses the vendor meshes. The evaluator already uses the vendor mesh at the cradle, so it is stricter than the twin there.

## 5. CMDP

Asymmetric actor-critic: actor 34 / critic 63 observations, 6 actions (bounded delta-joint at the SW-ORC 60 deg/s cap, first-order velocity filter, TCP speed cap, Cat 1 stop override), control step 0.01667 s. Rewards, costs and terminations: `mcore_isaac_rl/cmdp_spec.py`.

![Sample episode](../img/p3_episode_barrier.gif)

![Clearance field](../img/p3_clearance_heatmap.png)

