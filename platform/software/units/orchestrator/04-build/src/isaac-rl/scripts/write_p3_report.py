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
    ex, exb = _j("p3_vendor_exact.json"), _j("p3_vendor_exact_before_mcore271.json")
    w("\n## 4. Twin link model vs the vendor link meshes: found in MCORE-265, fixed in MCORE-271\n")
    w("The ARM-INT point model does not enclose the B601-DM vendor collision meshes, and the twin measured the vendor "
      "mesh only at the park cradle once the spheres were under the rule; its first check was a hull grown radially "
      "from the centroid, which enclosed neither. **Fixed in [MCORE-271](https://plane.raybello.com/voltpak/browse/"
      "MCORE-271/):** the link's check hull is the convex hull of the point-model icospheres and the vendor vertices "
      "(minus the vendor decimation deviation, a lower bound of both models); wherever it is under the rule the twin "
      "measures the point model and the vendor mesh and takes the smaller (the vendor mesh alone at the cradle), in "
      "`mcore_orc.twin` and `mcore_twin_native` alike (SW-ORC design 8.3).\n")
    if ex and exb:
        w("| Exact vendor-mesh check of every link pair the native twin passes, 500 parity states | before | after |")
        w("|---|---:|---:|")
        w(f"| link pairs passed and checked | {exb['twin_ok_link_pairs_checked']} | "
          f"{ex['twin_ok_link_pairs_checked']} |")
        w(f"| **passed with the vendor mesh under the rule** | {exb['vendor_below_rule']} | "
          f"**{ex['vendor_below_rule']}** |")
        tb, ta = exb["tightest"], ex["tightest"]
        w(f"| tightest margin [mm] | {tb['margin_mm']} ({tb['pair'][0]} → `{tb['pair'][1]}`) | "
          f"{ta['margin_mm']} ({ta['pair'][0]} → `{ta['pair'][1]}`) |\n")
    if gap:
        w("Point-model coverage of the vendor meshes (vertices; `p3_twin_vendor_gap.json`):\n")
        w("| Link | vendor vertices | outside every point sphere | worst [mm] | vendor decimation dev [mm] |")
        w("|---|---:|---:|---:|---:|")
        for ln, v in gap["point_model_coverage"].items():
            w(f"| {ln} | {v['vendor_vertices']} | {v['outside']} ({v['outside_pct']} %) | {v['worst_mm']} | "
              f"{v['vendor_decimation_dev_mm']} |")
        w(f"\nOver the whole vendor surface the gap is larger (link2 up to 28.8 mm between its joint-end spheres, "
          f"`mcore_orc/twin/data/link_model.npz`), which is why a 'vendor mesh only within rule + gap' filter was "
          f"rejected. GPU screen after the fix: {gap['pairs_twin_ok_vendor_below_rule']} pairs where the evaluator's "
          f"vendor lower bound is under the rule while the twin passes, {gap['of_which_vendor_at_or_below_0mm']} at or "
          "below 0 mm; the exact check above clears all of them (lower-bound slack).\n")
    ex0, pf = _j("p3_vendor_exact_before_mcore266.json"), _j("p3_paddle_frame.json")
    w("## 4b. MCORE-266 Step 0b: hull containment and the paddle frame\n")
    w("Found by the rerun of this parity at the PR #109 cradle and fixed in [MCORE-266](https://plane.raybello.com/"
      "voltpak/browse/MCORE-266/) Step 0b, in `mcore_orc.twin` and `mcore_twin_native` alike (SW-ORC design 8.10):\n")
    if ex0 and ex:
        c = ex0["cases"][0] if ex0.get("cases") else ex0["tightest"]
        w("| Exact vendor-mesh check, 500 parity states | before Step 0b | after |")
        w("|---|---:|---:|")
        w(f"| link pairs passed and checked | {ex0['twin_ok_link_pairs_checked']} | "
          f"{ex['twin_ok_link_pairs_checked']} |")
        w(f"| **passed with the vendor mesh under the rule** | {ex0['vendor_below_rule']} | "
          f"**{ex['vendor_below_rule']}** |")
        w(f"| tightest margin [mm] | {ex0['tightest']['margin_mm']} | {ex['tightest']['margin_mm']} |\n")
        w(f"Before: state {c['state']}, `{c['pair'][0]}` → `{c['pair'][1]}` passed at {c.get('twin_mm')} mm while the "
          f"vendor mesh was at {c.get('vendor_mm')} mm (rule {c.get('rule_mm')}): the whole spigot lay inside the "
          "link's convex check hull, and mesh distances are surface to surface. Now a static part with a vertex "
          "inside the hull makes the hull no bound, and the exact models decide.\n")
    w("**Paddle frame.** The twin drew the wafer prism and the tine boxes level at the fork TCP with the heading of "
      "the flange axis; the evaluator copied it and the CMDP took its wafer tilt and friction cone from it. That is "
      "the ARM-WEE paddle frame only in the hand-off orientation; the stored wafer transits tilted the paddle up to "
      "105.7 deg. The paddle frame is now rigid on the flange in the twin, the native twin and the evaluator "
      "(`export_twin_pack.py` writes `r_flange_paddle`; an older pack is refused). The owner then bounded the paddle "
      "tilt with a wafer (`rules.wafer_paddle_tilt_deg`, 30 deg; rule class `PADDLE_TILT` above, a CMDP cost and a "
      "barrier); the stored wafer transits were re-planned through a level wafer hub.\n")
    if pf:
        w("| Check (`scripts/verify_p3_paddle_frame.py`, every sample of the stored wafer transits) | value |")
        w("|---|---:|")
        w(f"| samples | {pf['samples']} |")
        w(f"| paddle tilt max / mean [deg] | {pf['tilt_max_deg']} / {pf['tilt_mean_deg']} |")
        w(f"| evaluator paddle frame vs `wee_params.flange_in_fp`: rotation / origin [mm] max error | "
          f"{pf['paddle_rotation_max_err']:.1e} / {pf['paddle_origin_max_err_mm']:.1e} |")
        w(f"| CMDP tilt vs the reference tilt, max error [deg] | {pf['cmdp_tilt_max_err_deg']:.1e} |")
        w(f"| CMDP friction-cone use at rest vs g sin t / (mu_s (g cos t + F_vac / m)), max error | "
          f"{pf['cmdp_eta_max_err']:.1e} |")
        w(f"| largest friction-cone use at rest (mu_s {pf['mu_s']}, vacuum on) | {pf['eta_max']} |")
        w(f"| **pass** | **{pf['pass']}** |\n")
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
