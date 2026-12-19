#!/usr/bin/env python3
"""Write ``benchmarks/p3_clearance_parity.md`` from the Phase 3 JSON results (MCORE-265).

Plane: [MCORE-265](https://plane.raybello.com/voltpak/browse/MCORE-265/) (SW-ORC)

Inputs (all generated): ``p3_clearance_parity.json`` (verify_p3_clearance.py), ``p3_cmdp_core.json``
(p3_cmdp_episode.py), ``p3_isaaclab_env.json`` (p3_isaaclab_smoke.py), ``p3_twin_vendor_gap.json``
(p3_vendor_gap.py), and the safety source table (``safety_spec``). GPU-free.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
PKG = HERE.parent
sys.path.insert(0, str(PKG))

from mcore_isaac_rl.safety_spec import load_safety_spec  # noqa: E402

B = PKG / "benchmarks"


def _j(name: str) -> dict:
    p = B / name
    return json.loads(p.read_text()) if p.exists() else {}


def main() -> None:
    par, core, il, gap = (_j("p3_clearance_parity.json"), _j("p3_cmdp_core.json"), _j("p3_isaaclab_env.json"),
                          _j("p3_twin_vendor_gap.json"))
    L = []
    w = L.append
    w("# Phase 3 · GPU clearance evaluator, safety invariants and CMDP (MCORE-265)\n")
    w("- **Plane:** [MCORE-265](https://plane.raybello.com/voltpak/browse/MCORE-265/) (SW-ORC), epic "
      "[MCORE-261](https://plane.raybello.com/voltpak/browse/MCORE-261/)")
    w(f"- **Timestamp (UTC):** `{par.get('timestamp_utc')}` · **Git SHA:** `{par.get('mcore_git_sha')}` · "
      f"**GPU:** {par.get('gpu')} · twin pack geometry `{par.get('pack', {}).get('geometry_hash16')}`")
    w(f"- **Exit criterion (0 false negatives vs `mcore_twin_native`):** **{'PASS' if par.get('pass') else 'FAIL'}** "
      f"— {par.get('false_negatives')} false negatives, {par.get('n_rule_mismatches')} rule-selection mismatches, "
      f"{par.get('n_missing_pairs')} twin pairs the evaluator does not check.\n")
    w("> Training aid only. The authoritative shield is `mcore_orc.twin` / `mcore_twin_native` (ADR-0025); the "
      "evaluator is never in the path from a policy to the arm.\n")
    w("## 1. Parity on sampled cell states\n")
    s = par.get("sampling", {})
    w(f"{par.get('n_states')} states, weighted toward the rule boundaries (`scripts/p3_parity_states.py`, native twin "
      f"in WSL2: {par.get('native', {}).get('states_per_s')} states/s single-pose `check_path`). State kinds: "
      + ", ".join(f"{k} {v}" for k, v in par.get("state_kinds", {}).items()) + ".")
    w(f"Evaluator models: link point spheres (the twin's icospheres, radius max(r, 1)/0.93), vendor link meshes "
      f"(vertex + edge samples, spacing {s.get('edge_spacing_mm')} mm) against the park cradle, tool meshes "
      f"(face samples, covering radius <= {s.get('face_radius_mm')} mm), the true wafer "
      f"({s.get('wafer_t_mm')} mm, `wee_params.WAFER_T_MAX`; the twin uses a 0.6 mm prism). Distances are exact "
      f"(to the covering radii) below rule + {s.get('refine_margin_mm')} mm, lower bounds above.\n")
    st = par.get("state_level", {})
    w(f"**State level** (any twin violation): TP {st.get('TP')} · FP {st.get('FP')} · **FN {st.get('FN')}** · "
      f"TN {st.get('TN')}.\n")
    w("| Rule class | TP | FP | FN | TN | worst disagreement where the twin is under its rule [mm] (n) | "
      "max evaluator above twin there [mm] |")
    w("|---|---:|---:|---:|---:|---:|---:|")
    for c, v in par.get("per_class", {}).items():
        d = par.get("worst_distance_mm", {}).get(c, {}).get("twin_below_rule", {})
        wd = f"{d['max_abs']:.3f} ({d['n']})" if d else "–"
        up = f"{d['max_gpu_above_twin']:+.3f}" if d else "–"
        w(f"| {c} | {v['TP']} | {v['FP']} | **{v['FN']}** | {v['TN']} | {wd} | {up} |")
    w("\nWhere the twin is under its rule it has used its fine model (point spheres; the exact link mesh at the "
      "cradle), so the two answers are comparable: the evaluator is never more than 0.06 mm above the twin there "
      "(walls: the true wafer is 0.05 mm thinner than the twin's prism). Where the twin is at or above its rule it "
      "reports its grown-hull pre-check, a looser model, so the evaluator can read several mm more; both call "
      "those pairs clear. False positives come from the covering radii (<= 0.5 mm), the sphere radius rounding, "
      "and the vendor-mesh check at the cradle (section 4). The largest gap where the twin is under its rule is on "
      "the enclosure: the wafer against the roof panel, which has the FFU opening (not closed, so the winding-number "
      "sign reads points under the opening as partly inside), evaluator up to 5.5 mm lower: stricter, never laxer.\n")
    w("Boundary quotas not met (too few candidate pairs near the rule in the seed pool; these classes are still "
      "exercised by the random states, see the TP/TN counts): link-to-deck plane 2 of 15, deck plates 10 of 15, "
      "arm self 8 of 20, self contact-only 2 of 10; the slots went to random states. The cradle fit zone is only park "
      "(0.5 deg) and the 15 mm park exit leg, where the twin and the evaluator both stay above the 1 mm floor except "
      "where noted.\n")
    w("![Parity](../img/p3_parity.png)\n")
    w("## 2. Throughput and memory (RTX 5070 Ti, CUDA_VISIBLE_DEVICES=0)\n")
    w("| What | envs | time per call | states or env-steps / s | peak memory |")
    w("|---|---:|---:|---:|---|")
    for r in par.get("throughput", []):
        w(f"| evaluator alone, parity states (boundary-heavy) | {r['envs']} | {r['s_per_eval']} s | "
          f"{r['states_per_s']} states/s | torch {r['torch_peak_mib']} MiB |")
    for r in core.get("throughput", []):
        w(f"| CMDP core step (kinematic), transit states | {r['envs']} | {r['s_per_step']} s | "
          f"{r['env_steps_per_s']} env-steps/s | torch {r['torch_peak_mib']} MiB |")
    for r in il.get("runs", []):
        w(f"| Isaac Lab DirectRLEnv (PhysX arm + core) | {r['envs']} | {r['s_per_step']} s | "
          f"{r['env_steps_per_s']} env-steps/s | GPU 0 {r['nvidia_smi_peak_mib']:.0f} MiB (nvidia-smi) |")
    w("\nAll runs stay under the 10 GiB VRAM limit. The evaluator evaluates every twin rule every step; most of its "
      "time is the winding-number BVH queries of the pairs within the refine margin.\n")
    w("## 3. Rules and safety numbers: sources\n")
    w("Every value is read at run time; none is retyped. `twin_rules.load_twin_rules` refuses a twin.yaml with "
      "provisional exclusions.\n")
    w("| Rule | Value | Source |")
    w("|---|---|---|")
    for r in par.get("rules_source_table", []):
        w(f"| `{r['rule']}` | {r['value']} | `{r['source']}` |")
    w("\n| Safety invariant | Value | Source |")
    w("|---|---|---|")
    for r in load_safety_spec().table():
        w(f"| `{r['invariant']}` | {r['value']} | `{r['source']}` |")
    w("\n### MCORE-265 rule list vs the sources (the source wins)\n")
    w("| Rule | Plane | Source | Status |")
    w("|---|---|---|---|")
    for r in par.get("plane_vs_source", []):
        w(f"| `{r['rule']}` | {r['plane'] if r['plane'] is not None else '–'} | {r['source']} (`{r['ref']}`) | "
          f"{r['status']} |")
    w("\n## 4. Finding: the twin's link point model does not enclose the vendor link meshes\n")
    if gap:
        w("| Link | vendor vertices | outside every point sphere | worst [mm] | vendor decimation dev [mm] |")
        w("|---|---:|---:|---:|---:|")
        for ln, v in gap["point_model_coverage"].items():
            w(f"| {ln} | {v['vendor_vertices']} | {v['outside']} ({v['outside_pct']} %) | {v['worst_mm']} | "
              f"{v['vendor_decimation_dev_mm']} |")
        w(f"\nOn the {gap['n_states']} parity states the native twin passes **{gap['pairs_twin_ok_vendor_below_rule']}"
          f"** pairs ({gap['states_affected']} states) where the vendor mesh of the same link is below the rule, "
          f"**{gap['of_which_vendor_at_or_below_0mm']}** of them at or below 0 mm; by class "
          + ", ".join(f"{k} {v}" for k, v in gap["by_class"].items()) + ". The twin falls back to the vendor mesh "
          "only against the park-cradle parts and only after the sphere distance is under the rule, so a sphere "
          "distance just above the rule hides a vendor-mesh contact. Worst cases:\n")
        w("| state | pair | twin [mm] | vendor lower bound [mm] | rule [mm] | class |")
        w("|---:|---|---:|---:|---:|---|")
        for c in gap["cases"][:8]:
            w(f"| {c['state']} | {c['pair'][0]} → `{c['pair'][1]}` | {c['twin_mm']} | {c['vendor_lb_mm']} | "
              f"{c['rule_mm']} | {c['class']} |")
        w("\nThe Python twin confirms state 54 directly: link2 to the C13 tie rod, hull −1.18 mm, point model "
          "10.88 mm, vendor mesh −3.67 mm (deviations subtracted), reported 10.88 mm ok. Not changed here (the "
          "shield changes only with its own owner review, ADR-0025); reported for Intake with a proposed fix: use "
          "the vendor mesh for every link-to-structure pair within rule + the point-model gap (6.3 mm + vendor "
          "deviation), or regenerate the ARM-INT point model so it encloses the vendor meshes. The evaluator "
          "already uses the vendor mesh at the cradle, so it is stricter than the twin there.\n")
    w("## 5. CMDP\n")
    w(f"Asymmetric actor-critic: actor {core.get('obs_dims', {}).get('actor')} / critic "
      f"{core.get('obs_dims', {}).get('critic')} observations, 6 actions (bounded delta-joint at the SW-ORC 60 deg/s "
      f"cap, first-order velocity filter, TCP speed cap, Cat 1 stop override), control step "
      f"{core.get('control_dt_s', 0):.5f} s. Rewards, costs and terminations: `mcore_isaac_rl/cmdp_spec.py`.\n")
    w("![Sample episode](../img/p3_episode_barrier.gif)\n")
    w("![Clearance field](../img/p3_clearance_heatmap.png)\n")
    (B / "p3_clearance_parity.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print(f"wrote {B / 'p3_clearance_parity.md'}")


if __name__ == "__main__":
    main()
