# Phase 3 · GPU clearance evaluator, safety invariants and CMDP (MCORE-265)

- **Plane:** [MCORE-265](https://plane.raybello.com/voltpak/browse/MCORE-265/) (SW-ORC), epic [MCORE-261](https://plane.raybello.com/voltpak/browse/MCORE-261/)
- **Timestamp (UTC):** `2026-12-29T01:12:44Z` · **Git SHA:** `e6d50b4932677a94d81f61627c166db55ea5b951` · **GPU:** NVIDIA GeForce RTX 5070 Ti · twin pack geometry `fbef6b459b9172db`
- **Exit criterion (0 false negatives vs `mcore_twin_native`):** **PASS** — 0 false negatives, 0 rule-selection mismatches, 0 twin pairs the evaluator does not check.

> Training aid only. The authoritative shield is `mcore_orc.twin` / `mcore_twin_native` (ADR-0025); the evaluator is never in the path from a policy to the arm.

## 1. Parity on sampled cell states

500 states, weighted toward the rule boundaries (`scripts/p3_parity_states.py`, native twin in WSL2: 28.8 states/s single-pose `check_path`). State kinds: boundary:ARM_OTHER_STATION 30, boundary:ARM_OWN_STATION 25, boundary:CRADLE_FIT 15, boundary:CRADLE_ZONE 15, boundary:DECK 2, boundary:JOINT_MARGIN 15, boundary:PAIR_RULE 20, boundary:SELF 10, boundary:SELF_NEAR 1, boundary:SHUTTER_BAND 15, boundary:SIGMA_MIN 15, boundary:STRUCT_ARM 25, boundary:STRUCT_DECK 10, boundary:STRUCT_ELC 10, boundary:STRUCT_ENC 20, boundary:TOOL_OTHER_STATION 25, boundary:TOOL_OWN_STATION 25, boundary:TOOL_RAISED_LID 20, boundary:WALLS 20, random 182.
Evaluator models: link point spheres (the twin's icospheres, radius max(r, 1)/0.93), vendor link meshes (vertex + edge samples, spacing 0.5 mm) against the park cradle, tool meshes (face samples, covering radius <= 0.5 mm), the true wafer (0.55 mm, `wee_params.WAFER_T_MAX`; the twin uses a 0.6 mm prism). Distances are exact (to the covering radii) below rule + 5.0 mm, lower bounds above.

**State level** (any twin violation): TP 375 · FP 8 · **FN 0** · TN 117.

| Rule class | TP | FP | FN | TN | worst disagreement where the twin is under its rule [mm] (n) | max evaluator above twin there [mm] |
|---|---:|---:|---:|---:|---:|---:|
| ARM_OTHER_STATION | 335 | 7 | **0** | 61938 | 1.115 (121) | -0.003 |
| ARM_OWN_STATION | 74 | 1 | **0** | 9363 | 1.252 (29) | -0.002 |
| TOOL_OTHER_STATION | 180 | 6 | **0** | 23374 | 1.338 (103) | -0.389 |
| TOOL_OWN_STATION | 159 | 7 | **0** | 3014 | 1.292 (63) | -0.413 |
| TOOL_RAISED_LID | 37 | 4 | **0** | 307 | 0.501 (32) | -0.390 |
| PAIR_RULE | 27 | 9 | **0** | 1002 | 0.500 (21) | -0.380 |
| STRUCT_ARM | 574 | 11 | **0** | 3911 | 0.691 (166) | -0.008 |
| STRUCT_ENC | 996 | 6 | **0** | 1018 | 0.730 (577) | +0.002 |
| STRUCT_DECK | 36 | 0 | **0** | 57 | 0.502 (13) | -0.008 |
| STRUCT_ELC | 52 | 0 | **0** | 124 | 0.648 (27) | -0.089 |
| CRADLE_FIT | 0 | 0 | **0** | 351 | – | – |
| CRADLE_ZONE | 166 | 5 | **0** | 779 | 0.498 (74) | -0.233 |
| WALLS | 583 | 0 | **0** | 3605 | 0.036 (150) | +0.036 |
| DECK | 3 | 0 | **0** | 2497 | 0.003 (1) | -0.003 |
| SELF | 143 | 4 | **0** | 12669 | 0.502 (20) | -0.237 |
| SELF_NEAR | 0 | 1 | **0** | 2499 | – | – |
| JOINT_MARGIN | 108 | 0 | **0** | 392 | 0.000 (108) | +0.000 |
| SHUTTER_BAND | 32 | 0 | **0** | 468 | – | – |
| SIGMA_MIN | 43 | 0 | **0** | 457 | 0.000 (43) | +0.000 |
| PADDLE_TILT | 44 | 0 | **0** | 456 | 0.000 (88) | +0.000 |

Where the twin is under its rule it has used its fine model (point spheres; the exact link mesh at the cradle), so the two answers are comparable: the evaluator is never more than 0.06 mm above the twin there (walls: the true wafer is 0.05 mm thinner than the twin's prism). Where the twin is at or above its rule it reports its grown-hull pre-check, a looser model, so the evaluator can read several mm more; both call those pairs clear. False positives come from the covering radii (<= 0.5 mm), the sphere radius rounding, and the vendor-mesh check at the cradle (section 4). The largest gap where the twin is under its rule is on the enclosure: the wafer against the roof panel, which has the FFU opening (not closed, so the winding-number sign reads points under the opening as partly inside), evaluator up to 5.5 mm lower: stricter, never laxer.

Boundary quotas not met (too few candidate pairs near the rule in the seed pool; these classes are still exercised by the random states, see the TP/TN counts): link-to-deck plane 2 of 15, deck plates 10 of 15, arm self 8 of 20, self contact-only 2 of 10; the slots went to random states. The cradle fit zone is only park (0.5 deg) and the 15 mm park exit leg, where the twin and the evaluator both stay above the 1 mm floor except where noted.

![Parity](../img/p3_parity.png)

## 2. Throughput and memory (RTX 5070 Ti, CUDA_VISIBLE_DEVICES=0)

| What | envs | time per call | states or env-steps / s | peak memory |
|---|---:|---:|---:|---|
| evaluator alone, parity states (boundary-heavy) | 256 | 0.34715 s | 737.4 states/s | torch 410.1 MiB |
| evaluator alone, parity states (boundary-heavy) | 1024 | 1.18819 s | 861.8 states/s | torch 1002.1 MiB |
| CMDP core step (kinematic), transit states | 256 | 0.1691 s | 1514.0 env-steps/s | torch 221.0 MiB |
| CMDP core step (kinematic), transit states | 1024 | 0.331 s | 3094.1 env-steps/s | torch 802.4 MiB |
| Isaac Lab DirectRLEnv (PhysX arm + core) | 256 | 0.364 s | 703.3 env-steps/s | GPU 0 4282 MiB (nvidia-smi) |
| Isaac Lab DirectRLEnv (PhysX arm + core) | 1024 | 0.6966 s | 1469.9 env-steps/s | GPU 0 5372 MiB (nvidia-smi) |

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
| `rules.wafer_paddle_tilt_deg` | 30.0 | `platform/software/units/orchestrator/02-design/orc/mcore_orc/config/twin.yaml:13` |
| `structure.rules.ARM` | 10.0 | `platform/software/units/orchestrator/02-design/orc/mcore_orc/config/twin.yaml:59` |
| `structure.rules.ENC` | 30.0 | `platform/software/units/orchestrator/02-design/orc/mcore_orc/config/twin.yaml:60` |
| `structure.rules.DECK` | 10.0 | `platform/software/units/orchestrator/02-design/orc/mcore_orc/config/twin.yaml:61` |
| `structure.rules.ELC` | 20.0 | `platform/software/units/orchestrator/02-design/orc/mcore_orc/config/twin.yaml:62` |
| `structure.rules.KEEPOUT` | 0.0 | `platform/software/units/orchestrator/02-design/orc/mcore_orc/config/twin.yaml:63` |
| `structure.cradle.fit_floor` | 1.0 | `platform/software/units/orchestrator/02-design/orc/mcore_orc/config/twin.yaml:73` |
| `structure.cradle.zone_floor` | 5.0 | `platform/software/units/orchestrator/02-design/orc/mcore_orc/config/twin.yaml:74` |
| `structure.cradle.zone_mm` | 60.0 | `platform/software/units/orchestrator/02-design/orc/mcore_orc/config/twin.yaml:75` |
| `structure.cradle.parts` | ['ARM-INT-P0[789] park cradle*', 'ARM-INT-P1[01] park cradle*', 'ARM-INT-C1[2-5] park cradle*'] | `platform/software/units/orchestrator/02-design/orc/mcore_orc/config/twin.yaml:68` |
| `structure.cradle.seating` | {'ARM-INT-P08 park cradle head link3': ['link3'], 'ARM-INT-P09 park cradle head link6': ['link6']} | `platform/software/units/orchestrator/02-design/orc/mcore_orc/config/twin.yaml:70` |
| `shutter_band.x` | [696.0, 715.0] | `platform/software/units/orchestrator/02-design/orc/mcore_orc/config/twin.yaml:106` |
| `shutter_band.clearance` | 10.0 | `platform/software/units/orchestrator/02-design/orc/mcore_orc/config/twin.yaml:107` |
| `walls.x` | [30.0, 970.0] | `platform/software/units/orchestrator/02-design/orc/mcore_orc/config/twin.yaml:17` |
| `walls.y` | [30.0, 820.0] | `platform/software/units/orchestrator/02-design/orc/mcore_orc/config/twin.yaml:18` |
| `walls.roof_z` | 980.0 | `platform/software/units/orchestrator/02-design/orc/mcore_orc/config/twin.yaml:19` |
| `walls.deck_z` | 186.18 | `platform/software/units/orchestrator/02-design/orc/mcore_orc/config/twin.yaml:20` |
| `pair_rules[tool-fork x PRS-DCK]` | 2.0 | `platform/software/units/orchestrator/02-design/orc/mcore_orc/config/twin.yaml:89` |
| `pair_rules[fork-tines x PRS-DCK]` | 2.0 | `platform/software/units/orchestrator/02-design/orc/mcore_orc/config/twin.yaml:90` |
| `pair_rules[wafer x PRS-DCK]` | 2.0 | `platform/software/units/orchestrator/02-design/orc/mcore_orc/config/twin.yaml:91` |
| `pair_rules[fork-neck x PRS-DCK]` | 2.0 | `platform/software/units/orchestrator/02-design/orc/mcore_orc/config/twin.yaml:92` |
| `pair_rules[tool-docking x PRS-DCK]` | -1000000000.0 | `platform/software/units/orchestrator/02-design/orc/mcore_orc/config/twin.yaml:93` |
| `self_rule_mm` | 5.0 | `platform/software/units/orchestrator/02-design/orc/mcore_orc/twin/selfcol.py:33` |
| `self_near_rule_mm` | 0.0 | `platform/software/units/orchestrator/02-design/orc/mcore_orc/twin/selfcol.py:41` |
| `sigma_min_m_rad` | 0.1 | `stations/arm-station/units/arm-integration/02-design/calcs/study.py:15` |
| `wafer_t_mm` | 0.525 | `stations/arm-station/units/wafer-end-effector/02-design/calcs/wee_params.py:40` |
| `wafer_t_max_mm` | 0.55 | `stations/arm-station/units/wafer-end-effector/02-design/calcs/wee_params.py:41` |

| Safety invariant | Value | Source |
|---|---|---|
| `tcp_speed_cap_mm_s` | 250.0 | `platform/software/units/orchestrator/02-design/orc/mcore_orc/devices/arm.py:41` |
| `tcp_speed_cap_adr_mm_s` | 250.0 | `00-program/decisions/ADR-0019-arm-cat1-stop-guard-locking-development-mode.md:32` |
| `tcp_corridor_mm_s` | 20.0 | `platform/software/units/orchestrator/02-design/orc/mcore_orc/devices/arm.py:41` |
| `cat1_decel_m_s2` | 2.0 | `00-program/interfaces/ICD-09-power-safety-signals.md:68` |
| `cat1_decel_wafer_m_s2` | 1.0 | `00-program/interfaces/ICD-09-power-safety-signals.md:68` |
| `k5_open_s` | 0.5 | `00-program/interfaces/ICD-09-power-safety-signals.md:68` |
| `arm_stop_ms` | 20.0 | `00-program/interfaces/ICD-09-power-safety-signals.md:69` |
| `stop_category` | Cat 1 | `00-program/interfaces/ICD-09-power-safety-signals.md:109` |
| `door_auto` | arm parks (Cat 1), arm power off, then door unlocks | `platform/safety/units/hazard-analysis/02-design/interlocks.md:55` |
| `door_open_stop` | motion + heater rails off; WET PERMIT off | `platform/safety/units/hazard-analysis/02-design/interlocks.md:46` |
| `dev_mode` | arm only while the enabling button is held, ≤ 250 mm/s | `platform/safety/units/hazard-analysis/02-design/interlocks.md:58` |
| `dev_mode_logic` | arm rail (K5) may stay closed with a front door open **only if** | `00-program/interfaces/ICD-09-power-safety-signals.md:108` |
| `compliance` | IEC/UL 61010-1 | `platform/safety/units/hazard-analysis/01-requirements/requirements.md:14` |
| `iso10218` | ISO 10218-1 | `00-program/decisions/ADR-0019-arm-cat1-stop-guard-locking-development-mode.md:32` |
| `wafer_slip_mm` | 0.5 | `00-program/interfaces/ICD-03-wafer-handoff.md:155` |
| `never_slips` | never slips on the paddle | `stations/arm-station/units/arm-integration/01-requirements/requirements.md:25` |
| `moving_mass_kg` | 4.3 | `stations/arm-station/units/arm-integration/02-design/calcs/arm_calcs.py:275` |
| `kinetic_energy_cap_j` | None | `UNVERIFIED: no MCore, SAF-HAZ or ICD source; derived reference 0.134 J = 0.5 x 4.3 kg (stations/arm-station/units/arm-integration/02-design/calcs/arm_calcs.py:275) x (250 mm/s)^2, not a requirement` |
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
| `prs_dck_pair` | 2.0 | 2.0 (`platform/software/units/orchestrator/02-design/orc/mcore_orc/config/twin.yaml:89`) | same |
| `shutter_band_x0` | 696.0 | 696.0 (`platform/software/units/orchestrator/02-design/orc/mcore_orc/config/twin.yaml:106`) | same |
| `shutter_band_x1` | 715.0 | 715.0 (`platform/software/units/orchestrator/02-design/orc/mcore_orc/config/twin.yaml:106`) | same |
| `shutter_band_clearance` | 10.0 | 10.0 (`platform/software/units/orchestrator/02-design/orc/mcore_orc/config/twin.yaml:107`) | same |
| `cradle_fit_floor` | 1.0 | 1.0 (`platform/software/units/orchestrator/02-design/orc/mcore_orc/config/twin.yaml:73`) | same |
| `cradle_zone_floor` | 5.0 | 5.0 (`platform/software/units/orchestrator/02-design/orc/mcore_orc/config/twin.yaml:74`) | same |
| `joint_margin_deg` | 10.0 | 10.0 (`platform/software/units/orchestrator/02-design/orc/mcore_orc/config/twin.yaml:12`) | same |
| `sigma_min_m_rad` | 0.1 | 0.1 (`stations/arm-station/units/arm-integration/02-design/calcs/study.py:15`) | same |
| `structure.rules.ARM` | – | 10.0 (`platform/software/units/orchestrator/02-design/orc/mcore_orc/config/twin.yaml:59`) | not in the Plane list (added) |
| `structure.rules.ENC` | – | 30.0 (`platform/software/units/orchestrator/02-design/orc/mcore_orc/config/twin.yaml:60`) | not in the Plane list (added) |
| `structure.rules.DECK` | – | 10.0 (`platform/software/units/orchestrator/02-design/orc/mcore_orc/config/twin.yaml:61`) | not in the Plane list (added) |
| `structure.rules.ELC` | – | 20.0 (`platform/software/units/orchestrator/02-design/orc/mcore_orc/config/twin.yaml:62`) | not in the Plane list (added) |
| `structure.rules.KEEPOUT` | – | 0.0 (`platform/software/units/orchestrator/02-design/orc/mcore_orc/config/twin.yaml:63`) | not in the Plane list (added) |
| `structure.cradle.zone_mm` | – | 60.0 (`platform/software/units/orchestrator/02-design/orc/mcore_orc/config/twin.yaml:75`) | not in the Plane list (added) |
| `selfcol.SELF_RULE_MM` | – | 5.0 (`platform/software/units/orchestrator/02-design/orc/mcore_orc/twin/selfcol.py:33`) | not in the Plane list (added) |
| `selfcol.NEAR_RULE_MM` | – | 0.0 (`platform/software/units/orchestrator/02-design/orc/mcore_orc/twin/selfcol.py:41`) | not in the Plane list (added) |
| `rules.wafer_paddle_tilt_deg` | – | 30.0 (`platform/software/units/orchestrator/02-design/orc/mcore_orc/config/twin.yaml:13`) | not in the Plane list (added) |
| `pair_rules[tool-docking x PRS-DCK]` | – | -1000000000.0 (`platform/software/units/orchestrator/02-design/orc/mcore_orc/config/twin.yaml:93`) | not in the Plane list (added) |
| `sigma_min source` | – | 0.1 (`stations/arm-station/units/arm-integration/02-design/calcs/study.py:15`) | ARM-INT pose acceptance, not a twin.yaml rule |

## 4. Twin link model vs the vendor link meshes: found in MCORE-265, fixed in MCORE-271

The ARM-INT point model does not enclose the B601-DM vendor collision meshes, and the twin measured the vendor mesh only at the park cradle once the spheres were under the rule; its first check was a hull grown radially from the centroid, which enclosed neither. **Fixed in [MCORE-271](https://plane.raybello.com/voltpak/browse/MCORE-271/):** the link's check hull is the convex hull of the point-model icospheres and the vendor vertices (minus the vendor decimation deviation, a lower bound of both models); wherever it is under the rule the twin measures the point model and the vendor mesh and takes the smaller (the vendor mesh alone at the cradle), in `mcore_orc.twin` and `mcore_twin_native` alike (SW-ORC design 8.3).

| Exact vendor-mesh check of every link pair the native twin passes, 500 parity states | before | after |
|---|---:|---:|
| link pairs passed and checked | 4641 | 5758 |
| **passed with the vendor mesh under the rule** | 15 | **0** |
| tightest margin [mm] | -13.671 (link2 → `ARM-INT|part:ARM-INT-C13 park cradle tie-rod link3 (COTS, simplified)`) | 0.019 (link4 → `ARM-INT|part:ARM-INT-P08 park cradle head link3`) |

Point-model coverage of the vendor meshes (vertices; `p3_twin_vendor_gap.json`):

| Link | vendor vertices | outside every point sphere | worst [mm] | vendor decimation dev [mm] |
|---|---:|---:|---:|---:|
| link1 | 3303 | 0 (0.0 %) | -0.02 | 0.48 |
| link2 | 7814 | 60 (0.77 %) | 6.26 | 2.49 |
| link3 | 7780 | 69 (0.89 %) | 6.28 | 0.82 |
| link4 | 7948 | 32 (0.4 %) | 5.48 | 0.52 |
| link5 | 7954 | 8 (0.1 %) | 3.64 | 0.44 |
| link6 | 7932 | 4 (0.05 %) | 0.53 | 0.39 |

Over the whole vendor surface the gap is larger (link2 up to 28.8 mm between its joint-end spheres, `mcore_orc/twin/data/link_model.npz`), which is why a 'vendor mesh only within rule + gap' filter was rejected. GPU screen after the fix: 10 pairs where the evaluator's vendor lower bound is under the rule while the twin passes, 0 at or below 0 mm; the exact check above clears all of them (lower-bound slack).

## 4b. MCORE-266 Step 0b: hull containment and the paddle frame

Found by the rerun of this parity at the PR #109 cradle and fixed in [MCORE-266](https://plane.raybello.com/voltpak/browse/MCORE-266/) Step 0b, in `mcore_orc.twin` and `mcore_twin_native` alike (SW-ORC design 8.10):

| Exact vendor-mesh check, 500 parity states | before Step 0b | after |
|---|---:|---:|
| link pairs passed and checked | 5526 | 5758 |
| **passed with the vendor mesh under the rule** | 1 | **0** |
| tightest margin [mm] | -7.44 | 0.019 |

Before: state 313, `link3` → `ARM-INT|part:ARM-INT-C15 park cradle spigot link6 (COTS, 3/4 in square bar, cut, drilled, tapped)` passed at 11.91 mm while the vendor mesh was at 2.56 mm (rule 10.0): the whole spigot lay inside the link's convex check hull, and mesh distances are surface to surface. Now a static part with a vertex inside the hull makes the hull no bound, and the exact models decide.

**Paddle frame.** The twin drew the wafer prism and the tine boxes level at the fork TCP with the heading of the flange axis; the evaluator copied it and the CMDP took its wafer tilt and friction cone from it. That is the ARM-WEE paddle frame only in the hand-off orientation; the stored wafer transits tilted the paddle up to 105.7 deg. The paddle frame is now rigid on the flange in the twin, the native twin and the evaluator (`export_twin_pack.py` writes `r_flange_paddle`; an older pack is refused). The owner then bounded the paddle tilt with a wafer (`rules.wafer_paddle_tilt_deg`, 30 deg; rule class `PADDLE_TILT` above, a CMDP cost and a barrier); the stored wafer transits were re-planned through a level wafer hub.

| Check (`scripts/verify_p3_paddle_frame.py`, every sample of the stored wafer transits) | value |
|---|---:|
| samples | 153 |
| paddle tilt max / mean [deg] | 28.88 / 12.79 |
| evaluator paddle frame vs `wee_params.flange_in_fp`: rotation / origin [mm] max error | 3.3e-16 / 2.3e-13 |
| CMDP tilt vs the reference tilt, max error [deg] | 3.9e-09 |
| CMDP friction-cone use at rest vs g sin t / (mu_s (g cos t + F_vac / m)), max error | 1.8e-11 |
| largest friction-cone use at rest (mu_s 0.25, vacuum on) | 0.1086 |
| **pass** | **True** |

## 5. CMDP

Asymmetric actor-critic: actor 34 / critic 64 observations, 6 actions (bounded delta-joint at the SW-ORC 60 deg/s cap, first-order velocity filter, TCP speed cap, Cat 1 stop override), control step 0.01667 s. Rewards, costs and terminations: `mcore_isaac_rl/cmdp_spec.py`.

![Sample episode](../img/p3_episode_barrier.gif)

![Clearance field](../img/p3_clearance_heatmap.png)

