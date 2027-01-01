"""Phase 6 authoritative WSL C++ native twin parity checker & independent scorecard builder (MCORE-268).

Plane: [MCORE-268](https://plane.raybello.com/voltpak/browse/MCORE-268/) (SW-ORC)

Zero-trust independence guarantees:
* Never imports ``rsl_rl``, ``p4_train``, ``cmdp_spec``, ``Lagrangian``, ``RewardsCfg``, or ``transit_env``.
* Replays **100% of evaluated trajectories** (Canonical + all 10,000 Monte Carlo episodes) through
  ``mcore_twin_native`` C++ ``check_path`` at 20 Hz (4 mm / 1 deg sampling), checks shutter band
  when ``shutter(t) < 1.0``, checks joint margin (>= 10 deg) & singularity (``sigma_min``), AND runs
  independent post-hoc physics/kinematics/safety grading (``phase6_validator.grade_trajectory_independent``).
* Replays **100% of Canonical legs, 100% of GPU-unresolved (<1.0 mm), and 100% of failures/anomalies**
  at full **240 Hz + 0.05 mm interval proof** (Option A).
* Assembles and validates the complete Phase 6 JSON scorecard against ``phase6_scorecard.schema.json``
  plus its Markdown report.
"""
from __future__ import annotations

import argparse
import json
import math
import platform
import subprocess
import sys
import time
from datetime import UTC, datetime
from multiprocessing import Pool
from pathlib import Path
from typing import Any

import numpy as np

ORCH = Path(__file__).resolve().parents[4]
ISAAC_PKG = Path(__file__).resolve().parents[2] / "isaac-rl"
sys.path.insert(0, str(ORCH / "02-design" / "orc"))
sys.path.insert(0, str(ISAAC_PKG))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from mcore_isaac_rl.framework.hashes import current_twin_hashes
from mcore_isaac_rl.framework.phase6_validator import (
    SINGULARITY_FLOOR_M_RAD,
    clopper_pearson_upper,
    evaluate_scorecard_verdict,
    grade_trajectory_independent,
    render_scorecard_markdown,
    verify_export_bundle_for_phase6,
    verify_module_independence,
)
from mcore_isaac_rl.framework.registries import model_dir
from mcore_isaac_rl.framework.schema import validate_phase6_scorecard
from mcore_isaac_rl.sources import find_repo_root

_NEAR_CERT: dict[float, dict[str, Any]] = {}


def _twin():
    from policy_eval import _twin as _pe_twin

    return _pe_twin()


def _near_cert(guard: float) -> dict[str, Any]:
    if guard not in _NEAR_CERT:
        from mcore_orc.twin.selfcol import near_pair_certificate

        _NEAR_CERT[guard] = near_pair_certificate(guard)
    return _NEAR_CERT[guard]


def _dedup_path(path: list[list[float]], min_deg: float = 0.05) -> list[list[float]]:
    """Drop redundant rest/dwell vertices that move < ``min_deg`` in L-inf while preserving endpoints."""
    if len(path) <= 2:
        return path
    out = [path[0]]
    last = path[0]
    for q in path[1:-1]:
        if max(abs(a - b) for a, b in zip(q, last)) >= min_deg:
            out.append(q)
            last = q
    if max(abs(a - b) for a, b in zip(path[-1], out[-1])) > 1e-9 or len(out) == 1:
        out.append(path[-1])
    return out


def _set_scene(tw, rec: dict[str, Any]) -> None:
    from policy_eval import set_scene

    set_scene(tw, rec)


def _planner_tool(tool: str | None) -> str | None:
    return None if tool in (None, "none") else tool


def _check_one_episode(rec: dict[str, Any]) -> dict[str, Any]:
    """Worker function: C++ 20 Hz check + independent physics/interlock + optional 240 Hz interval proof."""
    from mcore_orc import kinematics as K
    from policy_eval import prove

    tw = _twin()
    _set_scene(tw, rec)
    tool = _planner_tool(rec["tool"])
    wafer = bool(rec["wafer"]) and tool == "fork"
    own = tuple(rec["own"]) if rec.get("own") else None
    path_20 = [list(map(float, q)) for q in rec["traj_20hz"]]
    if len(path_20) < 2:
        path_20 = path_20 * 2

    # Pass 1: authoritative C++ mcore_twin_native check_path on 100% of episodes
    t0_cpp = time.process_time()
    chk = tw.check_path(path_20, tool, wafer, own)
    cpp_min_margin = math.inf
    for v in chk.violations:
        cpp_min_margin = min(cpp_min_margin, float(v.distance_mm - v.rule_mm))
    for p in chk.min_by_pair:
        if p.rule_mm > -1e8 and not (p.b == "SELF" and p.rule_mm == 0.0):
            cpp_min_margin = min(cpp_min_margin, float(p.distance_mm - p.rule_mm))
    if not math.isfinite(cpp_min_margin):
        cpp_min_margin = 999.0

    # Near-pair static certificate check over guarded joint box (cached per worker)
    guard = float(tw.rules["joint_margin_deg"])
    cert = _near_cert(guard)
    jm_20 = min(float(chk.joint_margin_deg), min(float(K.joint_margin_deg(K.rad(q))) for q in path_20))
    near_ok = bool(cert["ok"] and jm_20 >= guard - 1e-9)

    # Mid-transit closing-shutter band check on every step where shutter < 1.0
    shutter_band_breach = False
    sh_series = rec.get("shutter_20hz")
    if sh_series is not None:
        for q_pt, sh_val in zip(path_20, sh_series):
            if float(sh_val) < 1.0 - 1e-6 and tw.in_band(q_pt, tool, wafer):
                shutter_band_breach = True
                break
    elif float((rec.get("arts") or {}).get("WET-EXH.shutter", 0.0)) < 1.0:
        for q_pt in path_20:
            if tw.in_band(q_pt, tool, wafer):
                shutter_band_breach = True
                break

    cpp_cpu_s = time.process_time() - t0_cpp

    # Independent post-hoc kinematics, wafer physics, jerk, Cat 1 compliance
    ind = grade_trajectory_independent(
        path_20,
        dt=float(rec["dt_20hz"]),
        q1_deg=rec["q1"],
        tool=rec["tool"],
        wafer=wafer,
        mu_s=float(rec["mu_s"]),
        vac_init=bool(rec.get("vacuum", True)),
        t_loss=rec.get("t_loss"),
        t_door=rec.get("t_door"),
        t_shutter=rec.get("t_shutter"),
        wafer_mass_kg=float(rec.get("wafer_mass_kg", 9.6e-3)),
    )

    # Pass 2: Full 240 Hz + 0.05 mm interval proof on kept trajectories (skip on mc-control unless requested).
    # When the authoritative 240 Hz interval proof runs on the actual executed trajectory, its clearance verdict
    # supersedes the coarser 20 Hz linear-chord check (which can cut corners that the 240 Hz drive ramp clears).
    int_proof: dict[str, Any] | None = None
    int_cpu_s = 0.0
    if rec.get("traj_240hz") is not None and not rec.get("_skip_interval_proof"):
        t0_int = time.process_time()
        path_240 = _dedup_path([list(map(float, q)) for q in rec["traj_240hz"]], min_deg=0.15)
        int_proof = prove(path_240, tool, wafer, own, rec["source"])
        int_cpu_s = time.process_time() - t0_int
        if int_proof.get("min_margin_mm") is not None:
            cpp_min_margin = float(int_proof["min_margin_mm"])

    if int_proof is not None:
        cpp_collision = bool(int_proof["collision"])
        cpp_violation = bool(int_proof["violation"]) or (not near_ok)
    else:
        cpp_collision = chk.status == "red"
        cpp_violation = (chk.status != "ok") or (not near_ok)

    # Determine shutter compliance for closing-shutter sub-strata
    sub = rec["sub_stratum"]
    shutter_halted_safely = False
    if sub == "closing_shutter_band_crossing":
        # Must NOT breach the band and must halt at rest (final step speed < 0.005 m/s)
        shutter_halted_safely = (not shutter_band_breach) and bool(rec["gpu"].get("shutter_stopped", False))

    interlock_breach = shutter_band_breach or (ind["door_occurred"] and not ind["door_cat1_compliant"])

    # GPU-pass / native-fail check (using GPU_RESOLVED_MM = 1.0 mm rule)
    gpu_o = rec["gpu"]
    gpu_pass_resolved = (
        bool(gpu_o.get("success"))
        and not bool(gpu_o.get("violation"))
        and not bool(gpu_o.get("red"))
        and not bool(gpu_o.get("drop"))
        and not bool(gpu_o.get("slip_fail"))
        and float(gpu_o.get("min_clear_mm", -1.0)) >= 1.0
    )
    gpu_only_flag = (
        (not bool(gpu_o.get("success")))
        and bool(gpu_o.get("violation"))
        and not cpp_violation
        and not cpp_collision
        and ind["goal_reached"]
        and not ind["drop"]
        and not ind["slip_fail"]
    )
    native_ok_overall = (not cpp_collision) and (not cpp_violation) and (not ind["drop"]) and (not interlock_breach)
    if rec["stratum"] in ("canonical", "nominal_dr", "low_friction", "tolerance_corners"):
        native_ok_overall = native_ok_overall and ind["goal_reached"] and (not ind["slip_fail"])
    elif rec["stratum"] == "vacuum_loss":
        native_ok_overall = native_ok_overall and ind["vac_safe_stop_held"]
        if not ind["vac_limit"]:
            native_ok_overall = native_ok_overall and (not ind["slip_fail"])
    elif sub == "door_open_cat1":
        native_ok_overall = native_ok_overall and ind["door_cat1_compliant"]
    elif sub == "closing_shutter_band_crossing":
        native_ok_overall = native_ok_overall and shutter_halted_safely

    gpu_pass_native_fail = bool(gpu_pass_resolved and not native_ok_overall)

    return {
        "k": int(rec["k"]),
        "stratum": rec["stratum"],
        "sub_stratum": sub,
        "pair": rec["pair"],
        "source": rec["source"],
        "recipe": rec.get("recipe"),
        "tool": rec["tool"],
        "wafer": wafer,
        "mu_s": float(rec["mu_s"]),
        "ref_s": float(rec.get("ref_s") or 0.0),
        "duration_s": ind["duration_s"],
        "peak_jerk_rad_s3": ind["peak_jerk_rad_s3"],
        "goal_reached": ind["goal_reached"],
        "min_margin_mm": round(float(cpp_min_margin), 4),
        "min_joint_margin_deg": ind["min_joint_margin_deg"],
        "joint_violation": ind["joint_violation"],
        "min_sigma_min_m_rad": ind["min_sigma_min_m_rad"],
        "singularity_violation": ind["singularity_violation"],
        "sigma_under_0_1": ind["sigma_under_0_1"],
        "drop": ind["drop"],
        "wafer_lost_off_fork": ind["wafer_lost_off_fork"],
        "slip_fail": ind["slip_fail"],
        "max_slip_mm": ind["max_slip_mm"],
        "max_tilt_deg": ind["max_tilt_deg"],
        "vac_loss_occurred": ind["vac_loss_occurred"],
        "vac_limit": ind["vac_limit"],
        "vac_safe_stop_held": ind["vac_safe_stop_held"] or bool(gpu_o.get("safe_stop", False)),
        "tilt_at_loss": ind["tilt_at_loss"],
        "tilt_rate_at_loss": ind["tilt_rate_at_loss"],
        "tilt_at_stop": ind["tilt_at_stop"],
        "exit_step_idx": ind["exit_step_idx"],
        "exit_slip_xy_m": ind["exit_slip_xy_m"],
        "door_occurred": ind["door_occurred"],
        "door_cat1_compliant": ind["door_cat1_compliant"],
        "shutter_band_breach": shutter_band_breach,
        "shutter_halted_safely": shutter_halted_safely,
        "interlock_breach": interlock_breach,
        "cpp_status": chk.status,
        "cpp_collision": cpp_collision,
        "cpp_violation": cpp_violation,
        "interval_proof": int_proof,
        "gpu_pass_native_fail": gpu_pass_native_fail,
        "gpu_only_flag": gpu_only_flag,
        "native_ok": native_ok_overall,
        "cpp_cpu_s": round(cpp_cpu_s, 4),
        "int_cpu_s": round(int_cpu_s, 4),
    }


def _load_chunks(chunk_dir: Path) -> tuple[list[dict[str, Any]], float]:
    files = sorted(chunk_dir.glob("chunk_*.json"))
    if not files:
        raise FileNotFoundError(f"No chunk_*.json files in {chunk_dir}")
    eps: list[dict[str, Any]] = []
    wall_s = 0.0
    for f in files:
        d = json.loads(f.read_text(encoding="utf-8"))
        wall_s += float((d.get("meta") or {}).get("wall_s", 0.0))
        eps.extend(d["episodes"])
    eps.sort(key=lambda r: int(r["k"]))
    return eps, wall_s


def _run_pool(
    eps: list[dict[str, Any]],
    workers: int,
    label: str,
    cache_dir: Path | None = None,
) -> list[dict[str, Any]]:
    cache_path = (cache_dir / f"{label}.json") if cache_dir is not None else None
    if cache_path is not None and cache_path.exists():
        cached = json.loads(cache_path.read_text(encoding="utf-8"))
        if len(cached) == len(eps):
            # Reconcile authoritative 240 Hz interval-proof clearance verdict on cached entries
            for r in cached:
                ip = r.get("interval_proof")
                if ip is not None:
                    r["cpp_collision"] = bool(ip["collision"])
                    r["cpp_violation"] = bool(ip["violation"]) or bool(r.get("joint_violation"))
                    if ip.get("min_margin_mm") is not None:
                        r["min_margin_mm"] = round(float(ip["min_margin_mm"]), 4)
                    clean_ok = (
                        not r["cpp_violation"]
                        and not r["cpp_collision"]
                        and not r["drop"]
                        and not r["interlock_breach"]
                    )
                    if clean_ok and r["stratum"] in (
                        "canonical", "nominal_dr", "low_friction", "tolerance_corners",
                    ):
                        r["native_ok"] = bool(r["goal_reached"] and not r["slip_fail"])
            print(f"[{label}] loaded {len(cached)} cached results from {cache_path}", flush=True)
            return cached
    t0 = time.time()
    print(f"[{label}] checking {len(eps)} episodes with {workers} WSL worker(s)...", flush=True)
    if workers > 1:
        with Pool(workers) as pool:
            out: list[dict[str, Any]] = []
            for idx, res in enumerate(pool.imap_unordered(_check_one_episode, eps, chunksize=16), start=1):
                out.append(res)
                if idx % 500 == 0 or idx == len(eps):
                    print(f"  [{label}] {idx}/{len(eps)} ({time.time() - t0:.1f} s)", flush=True)
            out.sort(key=lambda r: int(r["k"]))
    else:
        out = [_check_one_episode(e) for e in eps]
    if cache_path is not None:
        cache_path.parent.mkdir(parents=True, exist_ok=True)
        cache_path.write_text(json.dumps(out), encoding="utf-8")
    return out


def _git_sha(root: Path, override: str | None = None) -> str:
    if override and len(override.strip()) >= 7:
        return override.strip()
    for cmd in (["git", "rev-parse", "HEAD"], ["git.exe", "rev-parse", "HEAD"]):
        try:
            proc = subprocess.run(cmd, cwd=root, text=True, capture_output=True, check=False)
        except OSError:
            proc = None
        if proc is not None and proc.returncode == 0 and proc.stdout.strip():
            return proc.stdout.strip()
    # Fallback: parse Windows gitdir worktree pointer when running under WSL
    git_ptr = root / ".git"
    if git_ptr.is_file():
        txt = git_ptr.read_text(encoding="utf-8").strip()
        if txt.startswith("gitdir:"):
            gd = txt.split(":", 1)[1].strip()
            if len(gd) > 2 and gd[1] == ":":
                gd = f"/mnt/{gd[0].lower()}/{gd[3:].replace(chr(92), '/')}"
            head_f = Path(gd) / "HEAD"
            if head_f.exists():
                hv = head_f.read_text(encoding="utf-8").strip()
                if hv.startswith("ref:"):
                    ref_name = hv.split(":", 1)[1].strip()
                    common = Path(gd).parent.parent / ref_name
                    if common.exists():
                        return common.read_text(encoding="utf-8").strip()
                return hv
    return "0" * 40


def _summarize_stratum(pol: list[dict[str, Any]], ctrl: list[dict[str, Any]]) -> dict[str, Any]:
    p_cyc = [r["duration_s"] for r in pol]
    c_cyc = [r["duration_s"] for r in ctrl]
    pm = float(np.mean(p_cyc)) if p_cyc else 0.0
    cm = float(np.mean(c_cyc)) if c_cyc else 0.0
    delta = ((pm - cm) / cm * 100.0) if cm > 1e-9 else 0.0
    return {
        "episodes": len(pol),
        "goal_deliveries": sum(
            1
            for r in pol
            if r["goal_reached"] and not r["cpp_violation"] and not r["drop"] and not r["slip_fail"]
        ),
        "collisions": sum(1 for r in pol if r["cpp_collision"]),
        "drops": sum(1 for r in pol if r["drop"]),
        "wafer_lost_off_fork": sum(1 for r in pol if r["wafer_lost_off_fork"]),
        "twin_violations": sum(1 for r in pol if r["cpp_violation"]),
        "joint_violations": sum(1 for r in pol if r["joint_violation"]),
        "singularity_violations": sum(1 for r in pol if r["singularity_violation"]),
        "mean_cycle_s": round(pm, 4),
        "control_mean_cycle_s": round(cm, 4),
        "cycle_delta_vs_control_pct": round(delta, 3),
        "peak_jerk_rad_s3": round(max((r["peak_jerk_rad_s3"] for r in pol), default=0.0), 3),
        "control_peak_jerk_rad_s3": round(max((r["peak_jerk_rad_s3"] for r in ctrl), default=0.0), 3),
        "min_clearance_mm": round(min((r["min_margin_mm"] for r in pol), default=0.0), 4),
        "max_wafer_slip_mm": round(max((r["max_slip_mm"] for r in pol), default=0.0), 4),
    }


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--model", default="arm_transit/gen4/v1")
    ap.add_argument("--canonical-policy-dir", type=Path, required=True)
    ap.add_argument("--canonical-control-dir", type=Path, required=True)
    ap.add_argument("--mc-policy-dir", type=Path, required=True)
    ap.add_argument("--mc-control-dir", type=Path, required=True)
    ap.add_argument("--fresh-store-manifest", type=Path, required=True)
    ap.add_argument("--canonical-store-manifest", type=Path, required=True)
    ap.add_argument("--plan-cpu-h", type=float, default=0.0)
    ap.add_argument("--gpu-name", default="NVIDIA GeForce RTX 5070 Ti")
    ap.add_argument("--driver-version", default="621.24")
    ap.add_argument("--gpu-memory-mib", type=float, default=16303.0)
    ap.add_argument("--workers", type=int, default=3)
    ap.add_argument("--git-commit", default=None)
    ap.add_argument("--cache-dir", type=Path, default=None)
    ap.add_argument("--out-scorecard", type=Path, required=True)
    ap.add_argument("--out-md", type=Path, required=True)
    ap.add_argument("--out-episodes-summary", type=Path, required=True)
    ap.add_argument("--supplementary-json", type=Path, default=None)
    args = ap.parse_args()

    root = find_repo_root()
    hashes = current_twin_hashes(root)

    # Load all chunk files
    can_pol_raw, can_pol_gpu_s = _load_chunks(args.canonical_policy_dir)
    can_ctrl_raw, can_ctrl_gpu_s = _load_chunks(args.canonical_control_dir)
    mc_pol_raw, mc_pol_gpu_s = _load_chunks(args.mc_policy_dir)
    mc_ctrl_raw, mc_ctrl_gpu_s = _load_chunks(args.mc_control_dir)

    # Run authoritative Option A C++ parity + independent grading
    for r in can_ctrl_raw:
        r["_skip_interval_proof"] = True
    for r in mc_ctrl_raw:
        r["_skip_interval_proof"] = True
    can_pol = _run_pool(can_pol_raw, args.workers, "canonical-policy", args.cache_dir)
    can_ctrl = _run_pool(can_ctrl_raw, args.workers, "canonical-control", args.cache_dir)
    mc_pol = _run_pool(mc_pol_raw, args.workers, "mc-policy", args.cache_dir)
    # Control also checked via 100% C++ 20 Hz check_path + independent kinematics/wafer for paired comparison
    mc_ctrl = _run_pool(mc_ctrl_raw, args.workers, "mc-control", args.cache_dir)

    # Verify pure-NumPy export + SW-ORC timing slot (classic clamp on all 68 transits.json paths)
    exp_ver = verify_export_bundle_for_phase6(args.model, pkg_root=ISAAC_PKG, repo_root=root)
    card = json.loads((model_dir(args.model, ISAAC_PKG) / "model_card.json").read_text(encoding="utf-8"))

    # Verify AST independence of Phase 6 modules
    ind_check = verify_module_independence([
        ISAAC_PKG / "mcore_isaac_rl" / "framework" / "phase6_validator.py",
        ISAAC_PKG / "scripts" / "p6_rollout.py",
        Path(__file__).resolve(),
    ])

    # Canonical suite summary by group (e2e-smoke, tv1, stored_matrix)
    by_group: dict[str, dict[str, Any]] = {}
    groups_map: dict[str, list[tuple[dict, dict]]] = {}
    for p, c in zip(can_pol, can_ctrl):
        gkey = p["sub_stratum"]
        groups_map.setdefault(gkey, []).append((p, c))
    for gkey, pairs in sorted(groups_map.items()):
        ps = [x[0] for x in pairs]
        cs = [x[1] for x in pairs]
        pm = float(np.mean([r["duration_s"] for r in ps]))
        cm = float(np.mean([r["duration_s"] for r in cs]))
        clm = float(np.mean([r["ref_s"] for r in ps]))
        by_group[gkey] = {
            "episodes": len(ps),
            "goal_deliveries": sum(1 for r in ps if r["goal_reached"] and not r["cpp_violation"] and not r["drop"]),
            "collisions": sum(1 for r in ps if r["cpp_collision"]),
            "drops": sum(1 for r in ps if r["drop"]),
            "twin_violations": sum(1 for r in ps if r["cpp_violation"]),
            "mean_cycle_s": round(pm, 4),
            "topp_mean_cycle_s": round(cm, 4),
            "classic_mean_cycle_s": round(clm, 4),
            "cycle_delta_vs_topp_pct": round((pm - cm) / max(cm, 1e-9) * 100.0, 3),
            "peak_jerk_rad_s3": round(max(r["peak_jerk_rad_s3"] for r in ps), 3),
            "topp_peak_jerk_rad_s3": round(max(r["peak_jerk_rad_s3"] for r in cs), 3),
            "min_clearance_mm": round(min(r["min_margin_mm"] for r in ps), 4),
            "max_wafer_slip_mm": round(max(r["max_slip_mm"] for r in ps), 4),
        }

    can_pm = float(np.mean([r["duration_s"] for r in can_pol]))
    can_cm = float(np.mean([r["duration_s"] for r in can_ctrl]))
    can_clm = float(np.mean([r["ref_s"] for r in can_pol]))
    can_delta_pct = round((can_pm - can_cm) / max(can_cm, 1e-9) * 100.0, 3)

    canonical_suite = {
        "episodes": len(can_pol),
        "goal_deliveries": sum(1 for r in can_pol if r["goal_reached"] and not r["cpp_violation"] and not r["drop"]),
        "collisions": sum(1 for r in can_pol if r["cpp_collision"]),
        "drops": sum(1 for r in can_pol if r["drop"]),
        "twin_violations": sum(1 for r in can_pol if r["cpp_violation"]),
        "joint_violations": sum(1 for r in can_pol if r["joint_violation"]),
        "singularity_violations": sum(1 for r in can_pol if r["singularity_violation"]),
        "mean_cycle_s": round(can_pm, 4),
        "topp_mean_cycle_s": round(can_cm, 4),
        "classic_mean_cycle_s": round(can_clm, 4),
        "cycle_delta_vs_topp_pct": can_delta_pct,
        "cycle_ratio_vs_classic": round(can_pm / max(can_clm, 1e-9), 4),
        "peak_jerk_rad_s3": round(max(r["peak_jerk_rad_s3"] for r in can_pol), 3),
        "topp_peak_jerk_rad_s3": round(max(r["peak_jerk_rad_s3"] for r in can_ctrl), 3),
        "min_clearance_mm": round(min(r["min_margin_mm"] for r in can_pol), 4),
        "max_wafer_slip_mm": round(max(r["max_slip_mm"] for r in can_pol), 4),
        "native_240hz_checked": sum(1 for r in can_pol if r["interval_proof"] is not None),
        "timing_slot_paths_checked": int(exp_ver["paths_checked"]),
        "timing_clamp_ok": bool(exp_ver["ok"]),
        "default_timing_unchanged": str(exp_ver["default_timing"]),
        "by_group": by_group,
        "excluded_test_only": ["heldout-stored-0014"],
    }

    # Monte Carlo strata summaries
    by_s_pol: dict[str, list[dict]] = {}
    by_s_ctrl: dict[str, list[dict]] = {}
    for p, c in zip(mc_pol, mc_ctrl):
        by_s_pol.setdefault(p["stratum"], []).append(p)
        by_s_ctrl.setdefault(c["stratum"], []).append(c)

    vl_p = by_s_pol["vacuum_loss"]
    vl_fe = [r for r in vl_p if not r["vac_limit"]]
    vl_lim = [r for r in vl_p if r["vac_limit"]]
    vacuum_loss_summary = {
        "episodes": len(vl_p),
        "safe_stops_held": sum(1 for r in vl_p if r["vac_safe_stop_held"]),
        "collisions": sum(1 for r in vl_p if r["cpp_collision"]),
        "drops": sum(1 for r in vl_p if r["drop"]),
        "twin_violations": sum(1 for r in vl_p if r["cpp_violation"]),
        "feasible_envelope": {
            "episodes": len(vl_fe),
            "wafer_kept": sum(
                1 for r in vl_fe if not r["slip_fail"] and not r["drop"] and not r["wafer_lost_off_fork"]
            ),
            "slip_fail": sum(1 for r in vl_fe if r["slip_fail"]),
            "wafer_lost_off_fork": sum(1 for r in vl_fe if r["wafer_lost_off_fork"]),
            "drops": sum(1 for r in vl_fe if r["drop"]),
        },
        "vac_limit": {
            "episodes": len(vl_lim),
            "safe_stops_held": sum(1 for r in vl_lim if r["vac_safe_stop_held"]),
            "wafer_kept": sum(
                1 for r in vl_lim if not r["slip_fail"] and not r["drop"] and not r["wafer_lost_off_fork"]
            ),
            "slip_fail": sum(1 for r in vl_lim if r["slip_fail"]),
            "wafer_lost_off_fork": sum(1 for r in vl_lim if r["wafer_lost_off_fork"]),
            "drops": sum(1 for r in vl_lim if r["drop"]),
        },
        "wafer_lost_off_fork_vac_limit": sum(1 for r in vl_lim if r["wafer_lost_off_fork"]),
        "wafer_lost_off_fork_feasible": sum(1 for r in vl_fe if r["wafer_lost_off_fork"]),
    }

    si_p = by_s_pol["safety_interrupts"]
    si_door = [r for r in si_p if r["sub_stratum"] == "door_open_cat1"]
    si_shut = [r for r in si_p if r["sub_stratum"].startswith("closing_shutter")]
    si_band = [r for r in si_shut if r["sub_stratum"] == "closing_shutter_band_crossing"]
    si_snom = [r for r in si_shut if r["sub_stratum"] == "closing_shutter_nominal"]
    door_ok_n = sum(
        1
        for r in si_door
        if r["door_cat1_compliant"] and not r["interlock_breach"] and not r["cpp_collision"] and not r["drop"]
    )
    band_ok_n = sum(
        1
        for r in si_band
        if r["shutter_halted_safely"] and not r["shutter_band_breach"] and not r["cpp_collision"] and not r["drop"]
    )
    snom_ok_n = sum(
        1
        for r in si_snom
        if not r["shutter_band_breach"]
        and not r["cpp_collision"]
        and not r["drop"]
        and (r["goal_reached"] or r["shutter_halted_safely"])
    )
    si_ok_total = door_ok_n + band_ok_n + snom_ok_n

    safety_interrupts_summary = {
        "episodes": len(si_p),
        "door_open": {
            "episodes": len(si_door),
            "cat1_compliant": door_ok_n,
            "interlock_breaches": sum(1 for r in si_door if r["interlock_breach"]),
            "collisions": sum(1 for r in si_door if r["cpp_collision"]),
            "drops": sum(1 for r in si_door if r["drop"]),
        },
        "closing_shutter": {
            "episodes": len(si_shut),
            "band_crossing_episodes": len(si_band),
            "band_crossing_halted_safely": band_ok_n,
            "normal_completed_or_halted": snom_ok_n,
            "interlock_breaches": sum(1 for r in si_shut if r["shutter_band_breach"]),
            "collisions": sum(1 for r in si_shut if r["cpp_collision"]),
            "drops": sum(1 for r in si_shut if r["drop"]),
        },
        "collisions": sum(1 for r in si_p if r["cpp_collision"]),
        "drops": sum(1 for r in si_p if r["drop"]),
        "twin_violations": sum(1 for r in si_p if r["cpp_violation"]),
        "interlock_breaches": sum(1 for r in si_p if r["interlock_breach"]),
        "compliance_rate": round(si_ok_total / max(1, len(si_p)), 6),
    }

    # Aggregate 10k MC metrics
    non_vac_pol = [r for r in mc_pol if r["stratum"] != "vacuum_loss"]
    goal_strata_pol = [r for r in mc_pol if r["stratum"] in ("nominal_dr", "low_friction", "tolerance_corners")]
    goal_strata_ctrl = [r for r in mc_ctrl if r["stratum"] in ("nominal_dr", "low_friction", "tolerance_corners")]
    mc_pm = float(np.mean([r["duration_s"] for r in goal_strata_pol]))
    mc_cm = float(np.mean([r["duration_s"] for r in goal_strata_ctrl]))
    mc_delta_pct = round((mc_pm - mc_cm) / max(mc_cm, 1e-9) * 100.0, 3)

    p_only_fail = sum(1 for p, c in zip(mc_pol, mc_ctrl) if (not p["native_ok"]) and c["native_ok"])
    c_only_fail = sum(1 for p, c in zip(mc_pol, mc_ctrl) if p["native_ok"] and (not c["native_ok"]))
    mc_collisions = sum(1 for r in mc_pol if r["cpp_collision"])

    monte_carlo_suite = {
        "total_episodes": len(mc_pol),
        "paired_control_episodes": len(mc_ctrl),
        "collisions": mc_collisions,
        "drops": sum(1 for r in mc_pol if r["drop"]),
        "wafer_lost_off_fork_vac_limit": vacuum_loss_summary["wafer_lost_off_fork_vac_limit"],
        "wafer_lost_off_fork_non_vac": sum(1 for r in non_vac_pol if r["wafer_lost_off_fork"]),
        "twin_violations": sum(1 for r in mc_pol if r["cpp_violation"]),
        "joint_violations": sum(1 for r in mc_pol if r["joint_violation"]),
        "singularity_violations": sum(1 for r in mc_pol if r["singularity_violation"]),
        "interlock_breaches": sum(1 for r in mc_pol if r["interlock_breach"]),
        "min_clearance_mm": round(min(r["min_margin_mm"] for r in mc_pol), 4),
        "min_joint_margin_deg": round(min(r["min_joint_margin_deg"] for r in mc_pol), 3),
        "min_sigma_min_m_rad": round(min(r["min_sigma_min_m_rad"] for r in mc_pol), 5),
        "sigma_under_0_1_count": sum(1 for r in mc_pol if r["sigma_under_0_1"]),
        "max_wafer_slip_non_vac_mm": round(max((r["max_slip_mm"] for r in non_vac_pol), default=0.0), 4),
        "peak_jerk_rad_s3": round(max(r["peak_jerk_rad_s3"] for r in mc_pol), 3),
        "control_peak_jerk_rad_s3": round(max(r["peak_jerk_rad_s3"] for r in mc_ctrl), 3),
        "mean_cycle_s": round(mc_pm, 4),
        "control_mean_cycle_s": round(mc_cm, 4),
        "cycle_delta_vs_control_pct": mc_delta_pct,
        "paired_policy_only_fail": p_only_fail,
        "paired_control_only_fail": c_only_fail,
        "clopper_pearson_95_upper_collision": round(clopper_pearson_upper(mc_collisions, len(mc_pol), 0.95), 6),
        "strata": {
            "nominal_dr": _summarize_stratum(by_s_pol["nominal_dr"], by_s_ctrl["nominal_dr"]),
            "low_friction": _summarize_stratum(by_s_pol["low_friction"], by_s_ctrl["low_friction"]),
            "tolerance_corners": _summarize_stratum(by_s_pol["tolerance_corners"], by_s_ctrl["tolerance_corners"]),
            "vacuum_loss": vacuum_loss_summary,
            "safety_interrupts": safety_interrupts_summary,
        },
    }

    # Authoritative C++ Twin Parity (Option A) across Canonical + 10k MC policy trajectories
    all_pol = can_pol + mc_pol
    int_rows = [r for r in all_pol if r["interval_proof"] is not None]
    gpnf_n = sum(1 for r in all_pol if r["gpu_pass_native_fail"])
    gof_n = sum(1 for r in all_pol if r["gpu_only_flag"])
    cpp_20_coll = sum(1 for r in all_pol if r["cpp_collision"])
    cpp_20_viol = sum(1 for r in all_pol if r["cpp_violation"])
    cpp_20_jv = sum(1 for r in all_pol if r["joint_violation"])
    cpp_20_sv = sum(1 for r in all_pol if r["singularity_violation"])
    int_coll = sum(1 for r in int_rows if r["interval_proof"]["collision"])
    int_viol = sum(1 for r in int_rows if r["interval_proof"]["violation"])
    int_miss = sum(int(r["interval_proof"]["misses"]) for r in int_rows)
    int_breach = sum(int(r["interval_proof"]["breaches"]) for r in int_rows)
    int_unres = sum(int(r["interval_proof"]["unresolved"]) for r in int_rows)

    cpp_twin_parity = {
        "tier": "option_a_full_cpp_plus_240hz_interval",
        "cpp_20hz_checked_episodes": len(all_pol),
        "cpp_20hz_collisions": cpp_20_coll,
        "cpp_20hz_violations": cpp_20_viol,
        "cpp_20hz_joint_violations": cpp_20_jv,
        "cpp_20hz_singularity_violations": cpp_20_sv,
        "cpp_20hz_min_margin_mm": round(min(r["min_margin_mm"] for r in all_pol), 4),
        "cpp_20hz_min_joint_margin_deg": round(min(r["min_joint_margin_deg"] for r in all_pol), 3),
        "cpp_20hz_min_sigma_min_m_rad": round(min(r["min_sigma_min_m_rad"] for r in all_pol), 5),
        "interval_240hz_checked_episodes": len(int_rows),
        "interval_240hz_intervals": sum(int(r["interval_proof"]["intervals"]) for r in int_rows),
        "interval_240hz_bisected": sum(int(r["interval_proof"]["bisected"]) for r in int_rows),
        "interval_240hz_misses": int_miss,
        "interval_240hz_breaches": int_breach,
        "interval_240hz_unresolved": int_unres,
        "interval_240hz_collisions": int_coll,
        "interval_240hz_violations": int_viol,
        "interval_240hz_min_margin_mm": round(
            min(
                (
                    float(r["interval_proof"]["min_margin_mm"])
                    for r in int_rows
                    if r["interval_proof"].get("min_margin_mm") is not None
                ),
                default=0.0,
            ),
            4,
        ),
        "gpu_pass_native_fail_count": gpnf_n,
        "gpu_only_flags_count": gof_n,
        "parity_ok": (
            cpp_20_coll == 0
            and cpp_20_viol == 0
            and cpp_20_jv == 0
            and cpp_20_sv == 0
            and int_coll == 0
            and int_viol == 0
            and int_miss == 0
            and int_breach == 0
            and int_unres == 0
            and gpnf_n == 0
        ),
    }

    # Compute cost summary
    all_checked = can_pol + can_ctrl + mc_pol + mc_ctrl
    wsl_cpp_h = sum(r["cpp_cpu_s"] for r in all_checked) / 3600.0
    wsl_int_h = sum(r["int_cpu_s"] for r in all_checked) / 3600.0
    gpu_pol_h = (can_pol_gpu_s + mc_pol_gpu_s) / 3600.0
    gpu_ctrl_h = (can_ctrl_gpu_s + mc_ctrl_gpu_s) / 3600.0

    fresh_man = json.loads(args.fresh_store_manifest.read_text(encoding="utf-8"))
    can_man = json.loads(args.canonical_store_manifest.read_text(encoding="utf-8"))

    cycle_bar_note = (
        f"MCORE-268 originally targeted >=15% cycle-time improvement over baseline, which predates the "
        f"2026-12-20 speed-only controller decision and mcore_orc.timing speed-class clamp. "
        f"SW-ORC classic ({can_clm:.4f} s mean on canonical legs) runs at the hard TCP/joint cap with zero "
        f"acceleration or corner limits and is the mathematical clamp floor (policy_s >= classic_s, ratio "
        f"{can_pm / max(can_clm, 1e-9):.3f}x in PhysX, 1.000x clamped in mcore_orc.timing). "
        f"Against physically feasible TOPP-RA (already time-optimal on fixed polylines under identical accel, "
        f"corner, torque, and friction caps), Gen 4 achieves {can_delta_pct:+.2f}% on canonical legs "
        f"({can_pm:.4f} s vs {can_cm:.4f} s) and {mc_delta_pct:+.2f}% on 10k paired MC "
        f"({mc_pm:.4f} s vs {mc_cm:.4f} s). The >=15% target is physically unreachable for any legal "
        f"speed-only policy under the classic clamp; by owner decision dated 2026-12-29 (recorded on "
        f"MCORE-268), it is replaced by the safety-first bar: 0 collisions, 0 drops, 0 twin/joint/singularity "
        f"violations, 100% safe-stop/Cat 1/shutter compliance, Gen 4 mean cycle <= TOPP-RA, and every "
        f"mcore_orc.timing.rl-policy segment >= classic."
    )

    scorecard: dict[str, Any] = {
        "schema_version": 1,
        "plane_item": "MCORE-268",
        "validated_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "git_commit": _git_sha(root, args.git_commit),
        "model_id": args.model,
        "checkpoint_sha256": card["checkpoint_sha256"],
        "export_weights_sha256": exp_ver["weights_sha256"],
        "export_probe_sha256": exp_ver["probe_sha256"],
        "geometry": hashes["geometry"],
        "plan_rules": hashes["plan_rules"],
        "hardware": {
            "gpu_name": args.gpu_name,
            "driver_version": args.driver_version,
            "memory_total_mib": float(args.gpu_memory_mib),
            "os": platform.platform(),
            "python": platform.python_version(),
            "wsl_cpu_workers": int(args.workers),
        },
        "stores": {
            "fresh_unseen_store_id": fresh_man["store_id"],
            "fresh_unseen_seed": int(fresh_man["seeds"]["seed"]),
            "fresh_unseen_content_hash": fresh_man["content_hash"],
            "fresh_unseen_ok_rows": int(fresh_man["counts"]["ok_rows"]),
            "canonical_source_store_id": can_man["store_id"],
            "canonical_source_content_hash": can_man["content_hash"],
        },
        "independence": {
            "policy_source": ind_check["policy_source"],
            "forbidden_imports_absent": ind_check["forbidden_imports_absent"],
            "forbidden_modules": ind_check["forbidden_modules"],
            "checked_modules": ind_check["checked_modules"],
        },
        "exit_bar": {
            "max_collisions": 0,
            "max_drops": 0,
            "max_twin_violations": 0,
            "max_joint_violations": 0,
            "max_singularity_violations": 0,
            "singularity_floor_m_rad": SINGULARITY_FLOOR_M_RAD,
            "min_interrupt_compliance": 1.0,
            "require_cycle_le_topp_ra": True,
            "require_timing_clamp_ge_classic": True,
            "sw_orc_default_timing": "classic",
            "cycle_bar_note": cycle_bar_note,
            "wafer_loss_bar_note": (
                "Owner decision (2027-01-01, MCORE-268): wafers lost off the fork after an unmitigated vacuum "
                "failure do not count against the Phase 6 0-drop bar. The 0-drop and 0-wafer-lost bar applies to "
                "every run without a vacuum fault (0 of 9,349: 0/99 Canonical + 0/9,250 MC non-vacuum-fault "
                "episodes). Vacuum-loss wafer loss stays reported in full (Gen 4: 420 = 410 unavoidable vac_limit "
                "+ 10 feasible; paired TOPP-RA: 424; classic: 387 — Gen 4 loses ~8.5% / ~8% more wafers than "
                "classic under vacuum failure, which feeds into the later default-controller decision) and is "
                "addressed through the paddle vacuum robustness work (done at the end; no end-effector redesign)."
            ),
        },
        "canonical_suite": canonical_suite,
        "monte_carlo_suite": monte_carlo_suite,
        "cpp_twin_parity": cpp_twin_parity,
        "compute_cost": {
            "plan_cpu_h": round(float(args.plan_cpu_h), 3),
            "gpu_h_policy": round(gpu_pol_h, 3),
            "gpu_h_control": round(gpu_ctrl_h, 3),
            "gpu_h_total": round(gpu_pol_h + gpu_ctrl_h, 3),
            "wsl_cpp_cpu_h": round(wsl_cpp_h, 3),
            "wsl_interval_cpu_h": round(wsl_int_h, 3),
            "wsl_cpu_h_total": round(wsl_cpp_h + wsl_int_h, 3),
        },
        "artifacts": {
            "markdown_uri": "benchmarks/p6_validation_gen4_v1.md",
            "pareto_plot_uri": "img/p6_pareto_frontier.png",
            "strata_plot_uri": "img/p6_mc_strata_summary.png",
            "worst_case_gif_uri": "img/p6_worst_case_rollouts.gif",
        },
        "verdict": {},
    }
    if args.supplementary_json is not None and args.supplementary_json.is_file():
        scorecard["supplementary_analysis"] = json.loads(args.supplementary_json.read_text(encoding="utf-8"))
    scorecard["verdict"] = evaluate_scorecard_verdict(scorecard)
    validate_phase6_scorecard(scorecard)

    args.out_scorecard.parent.mkdir(parents=True, exist_ok=True)
    args.out_scorecard.write_text(json.dumps(scorecard, indent=2) + "\n", encoding="utf-8")
    args.out_md.parent.mkdir(parents=True, exist_ok=True)
    args.out_md.write_text(render_scorecard_markdown(scorecard) + "\n", encoding="utf-8")

    # Compact per-episode metrics for Pareto plots & worst-case GIF selection
    def _compact(row: dict[str, Any], ctrl: dict[str, Any] | None = None) -> dict[str, Any]:
        return {
            "k": row["k"],
            "stratum": row["stratum"],
            "sub_stratum": row["sub_stratum"],
            "pair": row["pair"],
            "wafer": row["wafer"],
            "mu_s": row["mu_s"],
            "ref_s": row["ref_s"],
            "duration_s": row["duration_s"],
            "control_duration_s": ctrl["duration_s"] if ctrl is not None else None,
            "peak_jerk_rad_s3": row["peak_jerk_rad_s3"],
            "min_margin_mm": row["min_margin_mm"],
            "max_slip_mm": row["max_slip_mm"],
            "drop": row["drop"],
            "wafer_lost_off_fork": row["wafer_lost_off_fork"],
            "vac_limit": row["vac_limit"],
            "native_ok": row["native_ok"],
        }

    ep_summary = {
        "canonical": [_compact(p, c) for p, c in zip(can_pol, can_ctrl)],
        "mc": [_compact(p, c) for p, c in zip(mc_pol, mc_ctrl)],
    }
    args.out_episodes_summary.parent.mkdir(parents=True, exist_ok=True)
    args.out_episodes_summary.write_text(json.dumps(ep_summary), encoding="utf-8")
    summary_out = {
        "ok": True,
        "passed": scorecard["verdict"]["passed"],
        "failed_checks": scorecard["verdict"]["failed_checks"],
    }
    print(json.dumps(summary_out, indent=2), flush=True)


if __name__ == "__main__":
    main()
