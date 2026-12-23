#!/usr/bin/env python3
"""Phase 3 parity: the GPU clearance evaluator against mcore_twin_native on sampled cell states (MCORE-265).

Plane: [MCORE-265](https://plane.raybello.com/voltpak/browse/MCORE-265/) (SW-ORC)

Inputs: the twin pack (``scripts/export_twin_pack.py``) and the states with the native twin's answers
(``scripts/p3_parity_states.py``, run in WSL). For every state and every pair the twin checks, the evaluator's rule
must equal the twin's (rule selection) and its violation call is compared with the twin's (status != ok): true /
false positives and negatives per rule class. **Exit criterion: 0 false negatives** (a twin violation the evaluator
calls clear). Also: the worst distance disagreement (evaluator lower bound minus twin, both exact), the joint
margin, shutter band and singularity checks, and the evaluator throughput at 256 and 1024 envs.

    set CUDA_VISIBLE_DEVICES=0
    C:\\venvs\\mcore-isaac\\Scripts\\python.exe scripts\\verify_p3_clearance.py
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sys
import time
from collections import defaultdict
from pathlib import Path

os.environ.setdefault("CUDA_VISIBLE_DEVICES", "0")
HERE = Path(__file__).resolve().parent
PKG = HERE.parent
sys.path.insert(0, str(PKG))

import numpy as np  # noqa: E402
import torch  # noqa: E402

from mcore_isaac_rl.cell_spec import get_git_sha  # noqa: E402
from mcore_isaac_rl.sources import find_repo_root  # noqa: E402
from mcore_isaac_rl.twin_pack import EDGE_SPACING_MM, SAMPLE_RADIUS_MM, load_twin_pack  # noqa: E402
from mcore_isaac_rl.twin_rules import RuleClass, compare_with_plane, load_twin_rules  # noqa: E402

CLASSES = [c.name for c in RuleClass if c != RuleClass.SKIPPED]


def _viol_twin(p: dict) -> bool:
    return p["status"] != "ok"


def _viol_gpu(g: dict) -> bool:
    if g["rule"] <= -1e8:
        return False
    if g.get("near"):
        return g["d"] <= 0
    return g["d"] < g["rule"]


def compare(ev, res, states) -> dict:
    conf = {c: {"TP": 0, "FP": 0, "FN": 0, "TN": 0} for c in CLASSES}
    rule_mismatch, missing, extra = [], [], 0
    diffs = defaultdict(list)            # class -> (gpu - twin) where both exact
    fn_cases, fp_cases = [], []
    state_conf = {"TP": 0, "FP": 0, "FN": 0, "TN": 0}
    for e, st in enumerate(states):
        nat = st["native"]
        gp = ev.pair_results(res, e)
        seen = set()
        for p in nat["pairs"]:
            key = (p["a"], p["b"])
            g = gp.get(key)
            if g is None:
                if p["rule"] > -1e8:
                    missing.append({"state": e, "pair": key, "twin": p})
                continue
            seen.add(key)
            cls = RuleClass(g["cls"]).name
            if not (math.isclose(g["rule"], p["rule"], abs_tol=1e-6) or (g["rule"] <= -1e8 and p["rule"] <= -1e8)):
                rule_mismatch.append({"state": e, "pair": key, "gpu_rule": g["rule"], "twin_rule": p["rule"],
                                      "cls": cls})
            vt, vg = _viol_twin(p), _viol_gpu(g)
            conf[cls]["TP" if vt and vg else "FN" if vt else "FP" if vg else "TN"] += 1
            if vt and not vg:
                fn_cases.append({"state": e, "pair": key, "twin": p, "gpu": g, "kind": st["kind"]})
            if vg and not vt:
                fp_cases.append({"state": e, "pair": key, "twin_d": p["d"], "gpu_d": g["d"], "rule": g["rule"],
                                 "cls": cls})
            if not p["bound"] and not g["bound"] and p["d"] > 0 and g["d"] > -50:
                diffs[cls].append((g["d"] - p["d"], p["d"], g["d"], e, key, p["rule"]))
        extra += sum(1 for k, g in gp.items() if k not in seen and g["rule"] > -1e8 and _viol_gpu(g))
        # joint margin
        jt = nat["joint_margin_deg"] < ev.v["joint_margin_deg"]
        jg = float(res.joint_margin[e]) < ev.v["joint_margin_deg"]
        conf["JOINT_MARGIN"]["TP" if jt and jg else "FN" if jt else "FP" if jg else "TN"] += 1
        diffs["JOINT_MARGIN"].append((float(res.joint_margin[e]) - nat["joint_margin_deg"], nat["joint_margin_deg"],
                                      float(res.joint_margin[e]), e, ("joints", "limits"), ev.v["joint_margin_deg"]))
        bt, bg = nat["in_band"], bool(res.in_band[e])
        conf["SHUTTER_BAND"]["TP" if bt and bg else "FN" if bt else "FP" if bg else "TN"] += 1
        smin = ev.v["sigma_min"]
        stw, sgg = nat["sigma_min"] < smin, float(res.sigma_min[e]) < smin
        conf["SIGMA_MIN"]["TP" if stw and sgg else "FN" if stw else "FP" if sgg else "TN"] += 1
        diffs["SIGMA_MIN"].append((float(res.sigma_min[e]) - nat["sigma_min"], nat["sigma_min"],
                                   float(res.sigma_min[e]), e, ("sigma", "min"), smin))
        tb = ev.v.get("wafer_paddle_tilt_deg")
        if tb is not None and "paddle_tilt_deg" in nat:   # paddle tilt with a wafer (MCORE-266 Step 0b)
            ww = st["tool"] == "fork" and bool(st["wafer"])
            ttw = ww and nat["paddle_tilt_deg"] > tb
            ttg = ww and float(res.paddle_tilt[e]) > tb
            conf["PADDLE_TILT"]["TP" if ttw and ttg else "FN" if ttw else "FP" if ttg else "TN"] += 1
            if ww:
                diffs["PADDLE_TILT"].append((float(res.paddle_tilt[e]) - nat["paddle_tilt_deg"],
                                             nat["paddle_tilt_deg"], float(res.paddle_tilt[e]), e,
                                             ("wafer", "paddle-tilt"), tb))
        twin_bad = nat["status"] != "ok"
        gpu_bad = int(res.status[e]) != 0
        state_conf["TP" if twin_bad and gpu_bad else "FN" if twin_bad else "FP" if gpu_bad else "TN"] += 1
    worst = {}
    for cls, v in diffs.items():
        out_c = {}
        # below: the twin is under its rule there, so it has used its fine model (point spheres, exact link mesh at
        # the cradle); above: the twin reports its pre-check bound (grown link hull), not comparable one to one
        for part, sel in (("all", v), ("twin_below_rule", [x for x in v if x[1] < x[5]]),
                          ("twin_at_or_above_rule", [x for x in v if x[1] >= x[5]])):
            if not sel:
                continue
            a = np.array([x[0] for x in sel])
            i_abs, i_pos = int(np.argmax(np.abs(a))), int(np.argmax(a))
            out_c[part] = {"n": len(sel), "max_abs": float(abs(a[i_abs])), "at": list(map(str, sel[i_abs][4])),
                           "state": sel[i_abs][3], "max_gpu_above_twin": float(a[i_pos]), "mean": float(a.mean()),
                           "p05": float(np.percentile(a, 5)), "p95": float(np.percentile(a, 95))}
        worst[cls] = out_c
    return {"per_class": conf, "state": state_conf, "rule_mismatch": rule_mismatch, "missing": missing,
            "extra_gpu_only_violations": extra, "worst_distance": worst, "fn_cases": fn_cases,
            "fp_cases": fp_cases[:200], "n_fp": len(fp_cases),
            "diffs": {k: [list(x[:3]) + [x[5]] for x in v] for k, v in diffs.items()}}


def throughput(ev, states, n_env: int, iters: int = 20) -> dict:
    rng = np.random.default_rng(n_env)
    pick = [states[i] for i in rng.integers(0, len(states), n_env)]
    batch = []
    for st in pick:
        s = dict(st)
        s["q_deg"] = list(np.asarray(st["q_deg"]) + rng.normal(0, 1.0, 6))
        batch.append(s)
    sc = ev.scene(batch)
    for _ in range(3):
        ev.evaluate(sc)
    torch.cuda.synchronize()
    torch.cuda.reset_peak_memory_stats()
    t0 = time.perf_counter()
    nq = 0
    for _ in range(iters):
        r = ev.evaluate(sc)
        nq += r.n_queries
    torch.cuda.synchronize()
    dt = (time.perf_counter() - t0) / iters
    return {"envs": n_env, "s_per_eval": round(dt, 5), "states_per_s": round(n_env / dt, 1),
            "queries_per_eval": nq // iters, "torch_peak_mib": round(torch.cuda.max_memory_allocated() / 2**20, 1)}


def gpu_mib() -> float | None:
    import subprocess

    try:
        out = subprocess.run(["nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader,nounits", "-i", "0"],
                             capture_output=True, text=True, timeout=10).stdout.strip()
        return float(out.splitlines()[0])
    except Exception:  # noqa: BLE001
        return None


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--states", type=Path, default=PKG / "outputs" / "p3" / "parity_states.json")
    ap.add_argument("--json", type=Path, default=PKG / "benchmarks" / "p3_clearance_parity.json")
    ap.add_argument("--raw", type=Path, default=PKG / "outputs" / "p3" / "parity_raw.json")
    args = ap.parse_args()
    from mcore_isaac_rl.gpu.clearance import GpuClearanceEvaluator

    root = find_repo_root()
    rules = load_twin_rules(root)
    t0 = time.time()
    pack = load_twin_pack(rules=rules)
    ev = GpuClearanceEvaluator(pack, rules)
    t_init = time.time() - t0
    data = json.loads(args.states.read_text())
    states = data["states"]
    sc = ev.scene(states)
    res = ev.evaluate(sc)
    torch.cuda.synchronize()
    cmp_ = compare(ev, res, states)
    tp = [throughput(ev, states, n) for n in (256, 1024)]
    vram = gpu_mib()
    kinds = defaultdict(int)
    for st in states:
        parts = st["kind"].split(":")
        kinds[parts[0] + (":" + parts[1] if parts[0] == "boundary" else "")] += 1
    fn_total = sum(c["FN"] for c in cmp_["per_class"].values())
    out = {
        "plane_item": "MCORE-265", "timestamp_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "mcore_git_sha": get_git_sha(root), "pack": pack.meta, "gpu": torch.cuda.get_device_name(0),
        "n_states": len(states), "state_kinds": dict(sorted(kinds.items())), "native": {
            "states_per_s": data.get("native_states_per_s"), "threads": data.get("native_threads"),
            "platform": "WSL2 Ubuntu (Ryzen 5 2600X), mcore_twin_native check_path, one pose per call"},
        "sampling": {"face_radius_mm": SAMPLE_RADIUS_MM, "edge_spacing_mm": EDGE_SPACING_MM,
                     "wafer_t_mm": float(rules.wafer_t_max.value), "refine_margin_mm": ev.refine_margin},
        "false_negatives": fn_total, "pass": fn_total == 0 and not cmp_["rule_mismatch"] and not cmp_["missing"],
        "per_class": cmp_["per_class"], "state_level": cmp_["state"], "rule_mismatches": cmp_["rule_mismatch"][:50],
        "n_rule_mismatches": len(cmp_["rule_mismatch"]), "missing_pairs": cmp_["missing"][:50],
        "n_missing_pairs": len(cmp_["missing"]), "gpu_only_violations": cmp_["extra_gpu_only_violations"],
        "worst_distance_mm": cmp_["worst_distance"], "fn_cases": cmp_["fn_cases"][:50], "n_fp": cmp_["n_fp"],
        "throughput": tp, "nvidia_smi_used_mib_after": vram, "init_s": round(t_init, 1),
        "rules_source_table": rules.table(), "plane_vs_source": compare_with_plane(rules),
    }
    args.json.write_text(json.dumps(out, indent=1, default=str))
    args.raw.parent.mkdir(parents=True, exist_ok=True)
    args.raw.write_text(json.dumps({"diffs": cmp_["diffs"], "fp": cmp_["fp_cases"]}, default=str))
    print(json.dumps({k: out[k] for k in ("false_negatives", "pass", "state_level", "n_rule_mismatches",
                                          "n_missing_pairs", "throughput")}, indent=1))
    for c, v in out["per_class"].items():
        w = out["worst_distance_mm"].get(c, {}).get("twin_below_rule", {})
        print(f"  {c:20s} {v}  below-rule worst |d| {w.get('max_abs', float('nan')):.3f} "
              f"above twin {w.get('max_gpu_above_twin', float('nan')):.3f} (n {w.get('n', 0)})")
    if not out["pass"]:   # exit criterion missed: the results are written, the caller (CI) stops here
        sys.exit(1)


if __name__ == "__main__":
    main()
