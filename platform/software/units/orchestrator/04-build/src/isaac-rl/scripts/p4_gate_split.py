#!/usr/bin/env python3
"""Gen 3 / 4 split gate: the policy against the TOPP-RA control under identical DR, GPU-wide and natively sampled.

Plane: [MCORE-266](https://plane.raybello.com/voltpak/browse/MCORE-266/) (SW-ORC)

Coordinator decision 2026-12-20 (the native grading budget):

1. **GPU, all episodes.** ``p4_spec.EVAL_EPISODES`` (2048) DR episodes for the speed-only policy and for the TOPP-RA
   baseline (``p4_baseline.py``, played back by ``p4_eval.py --baseline``). The draws are identical per episode index
   (``transit_env.PerEpisodeRNG``). Reported: success and failure rates, the paired comparison per episode, and the
   one-sided 95 % Clopper-Pearson upper bound on each failure rate.
2. **Native subset.** Two DR draws per held-out leg (episode index < 2 x legs) plus every episode the GPU marks as a
   failure, amber or red, or with a GPU margin under 1 mm, graded with the interval proof (``policy_eval.py``). Only
   their 240 Hz paths are kept (``p4_eval.py --keep-traj``).
3. **Agreement.** An episode the GPU passes and native fails is a stop-and-report.

**Per-episode success (coordinator 2026-12-21).** A GPU pass is the corrected flag (at the goal, or the safe stop
held, with no twin violation, red, drop or slip failure at any step) with a GPU margin of at least
``GPU_RESOLVED_MM``. A natively graded episode takes its native result; an episode under the margin is always in
the native subset. The stored episode files of the earlier runs predate the flag fix: ``gpu_ok`` recomputes it.

**The gate:**
- native red 0 on the subset;
- the policy no worse than the control on the paired GPU comparison (at most as many policy-only failures as
  control-only ones);
- no GPU-pass / native-fail case;
- Gen 4 also: mean cycle at least as fast as the control.

Each policy failure is drive-caused if the control fails on the same draw, policy-caused otherwise.

    C:\\venvs\\mcore-isaac\\Scripts\\python.exe scripts\\p4_gate_split.py --gen 3 --ckpt <model.pt> --out <dir>
    (<dir>/heldout.jsonl planned beforehand, p4_refs.py plan --split heldout --for-gen <g>)
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
PKG = HERE.parent
sys.path.insert(0, str(PKG))
sys.path.insert(0, str(HERE))
BELOW_NORMAL = 0x00004000
GPU_RESOLVED_MM = 1.0   # = TransitCore.GPU_RESOLVED_MM (tests/test_success_flag.py): below it the native grade decides
KEEP_MARGIN_MM = GPU_RESOLVED_MM


def cp_upper(f: int, n: int, conf: float = 0.95) -> float:
    """One-sided Clopper-Pearson upper bound on a binomial rate (f events in n trials), by bisection."""
    if n == 0:
        return 1.0
    if f >= n:
        return 1.0

    def cdf(p: float) -> float:   # P(X <= f | n, p)
        s, term = 0.0, (1.0 - p) ** n
        for k in range(f + 1):
            s += term
            term *= (n - k) / (k + 1) * (p / max(1e-300, 1.0 - p))
        return s
    lo, hi = 0.0, 1.0
    for _ in range(80):
        mid = 0.5 * (lo + hi)
        if cdf(mid) > 1.0 - conf:
            lo = mid
        else:
            hi = mid
    return hi


def _run(cmd: list[str], log: Path, cwd: Path = PKG) -> None:
    env = dict(os.environ, CUDA_VISIBLE_DEVICES="0", TMPDIR=str(PKG.parents[6] / ".work" / "tmp"))
    with log.open("a") as f:
        rc = subprocess.run(cmd, cwd=cwd, env=env, stdout=f, stderr=subprocess.STDOUT,
                            creationflags=BELOW_NORMAL).returncode
    if rc != 0:
        sys.exit(f"step failed ({rc}): {' '.join(cmd[:3])}; see {log}")


def lost(e: dict) -> bool:
    """True when the injected vacuum loss happened during the leg.

    A drawn loss time after the leg had ended never fires (``tilt_at_loss`` stays -1); that leg ran with the vacuum
    on and counts in the gated rate.
    """
    return e.get("t_loss") is not None and e["outcome"].get("tilt_at_loss", -1.0) >= 0.0


def gpu_ok(e: dict) -> bool:
    """The corrected GPU success flag (``TransitCore.clean_episode``), recomputed so that runs before the fix read
    the same."""
    o = e["outcome"]
    return (o["success"] > 0 and o["violation"] <= 0 and o["red"] <= 0 and o["drop"] <= 0
            and o["slip_fail"] <= 0)


def gpu_pass(e: dict) -> bool:
    """A GPU pass that needs no native grade: the corrected flag and a GPU margin of at least ``GPU_RESOLVED_MM``."""
    return gpu_ok(e) and e["outcome"]["min_clear"] >= GPU_RESOLVED_MM


def final_ok(e: dict, nrow: dict | None) -> bool:
    """The episode's result: the native grade where it was graded, else the GPU pass."""
    return bool(nrow["success"]) if nrow is not None else gpu_pass(e)


def _is_excluded(e: dict, excl: set[str]) -> bool:
    if not excl:
        return False
    pair = e.get("pair") or str(e.get("source", "")).split(":")[0]
    return pair in excl or e.get("source") in excl


def summarize(out: Path, gen: int, n_held: int, *, exclude_test_only: list[str] | tuple[str, ...] = ()) -> dict:
    excl_set = set(exclude_test_only or ())
    res: dict = {
        "plane_item": "MCORE-266",
        "gen": gen,
        "heldout_legs": n_held,
        "gpu_resolved_mm": GPU_RESOLVED_MM,
        "excluded_test_only": {
            "declared": sorted(excl_set),
            "policy_episodes": 0,
            "control_episodes": 0,
            "reason": (
                "Test-only synthetic contexts (e.g. heldout-stored-0012 shutter-closed band leg) are excluded "
                "from policy failure scoring and reported separately."
            ),
            "samples": [],
        },
    }
    runs = {}
    for name in ("policy", "control"):
        raw_e = json.loads((out / name / "episodes.json").read_text())["episodes"]
        excluded_e = [e for e in raw_e if _is_excluded(e, excl_set)]
        E = [e for e in raw_e if not _is_excluded(e, excl_set)]
        res["excluded_test_only"][f"{name}_episodes"] = len(excluded_e)
        if name == "policy" and excluded_e:
            by_pair: dict[str, dict] = {}
            for e in excluded_e:
                p = e.get("pair") or str(e.get("source", "")).split(":")[0]
                st = by_pair.setdefault(p, {"pair": p, "episodes": 0, "causes": {}})
                st["episodes"] += 1
                c = str(int(e["outcome"].get("cause", 0)))
                st["causes"][c] = st["causes"].get(c, 0) + 1
            res["excluded_test_only"]["samples"] = list(by_pair.values())
        nat_f = out / name / "native.json"
        nat = json.loads(nat_f.read_text()) if nat_f.exists() else None
        nrows = {r["env"]: r for r in nat["episodes"] if not _is_excluded(r, excl_set)} if nat else {}
        runs[name] = {e["k"]: (e, nrows.get(e["env"])) for e in E}
        o = [e["outcome"] for e in E]
        f = sum(not gpu_ok(e) for e in E)
        red = sum(x["red"] > 0 for x in o)
        # the gated rate excludes the injected vacuum-loss episodes (coordinator 2026-12-21), reported apart
        G = [e for e in E if not lost(e)]
        fg = sum(not gpu_ok(e) for e in G)
        V = [e for e in E if lost(e)]
        goal_deliv = sum(final_ok(e, nrows.get(e["env"])) for e in G)
        vac_safe_stops = sum(final_ok(e, nrows.get(e["env"])) for e in V)
        tot_succ = goal_deliv + vac_safe_stops
        res[name + "_gated"] = {"episodes": len(G), "gpu_success": round(1.0 - fg / max(1, len(G)), 5),
                                "gpu_failures": fg, "gpu_failure_upper95": round(cp_upper(fg, len(G)), 5),
                                "gpu_unresolved": sum(gpu_ok(e) and not gpu_pass(e) for e in G),
                                "goal_deliveries": goal_deliv, "goal_delivery_episodes": len(G)}
        if nat:
            ff = sum(not final_ok(e, nrows.get(e["env"])) for e in G)
            res[name + "_gated"].update(
                final_success=round(1.0 - ff / max(1, len(G)), 5), final_failures=ff,
                final_failure_upper95=round(cp_upper(ff, len(G)), 5),
                ungraded_unresolved=sum(gpu_ok(e) and not gpu_pass(e) and e["env"] not in nrows for e in G))
        res[name + "_vacuum_loss"] = {
            "drawn": sum(e.get("t_loss") is not None for e in E),
            "episodes": len(V), "safe_stop_held": sum(e["outcome"].get("safe_stop", 0) > 0 for e in V),
            "vac_loss_safe_stops": vac_safe_stops,
            "wafer_kept": sum(gpu_ok(e) for e in V),
            "wafer_off": sum(e["outcome"].get("wafer_off", 0) > 0 for e in V),
            "red": sum(e["outcome"]["red"] > 0 for e in V), "drop": sum(e["outcome"]["drop"] > 0 for e in V)}
        res[name + "_gpu_reds"] = [{"k": e["k"], "source": e["source"], "tool": e["tool"], "wafer": e["wafer"],
                                    "vacuum_loss": lost(e), "cause": e["outcome"]["cause"],
                                    "min_clear_mm": round(e["outcome"]["min_clear"], 3),
                                    "graded": e.get("traj") is not None}
                                   for e in E if e["outcome"]["red"] > 0]
        res[name] = {"episodes": len(E), "gpu_success": round(1.0 - f / max(1, len(E)), 5), "gpu_failures": f,
                     "total_success": round(tot_succ / max(1, len(E)), 5),
                     "goal_deliveries": goal_deliv, "goal_delivery_episodes": len(G),
                     "vac_loss_safe_stops": vac_safe_stops, "vac_loss_episodes": len(V),
                     "gpu_success_old_flag": round(sum(x["success"] > 0 for x in o) / max(1, len(E)), 5),
                     "gpu_failure_upper95": round(cp_upper(f, len(E)), 5), "gpu_red": red,
                     "gpu_violation": sum(x["violation"] > 0 for x in o), "drop": sum(x["drop"] > 0 for x in o),
                     "slip_fail": sum(x["slip_fail"] > 0 for x in o),
                     "cycle_s_mean": round(sum(x["steps"] for x in o) / max(1, len(o)) * 0.05, 4)}
        if nat:
            rows = [r for r in nat["episodes"] if not _is_excluded(r, excl_set)]
            nf = sum(not r["success"] for r in rows)
            byenv = {e["env"]: e for e in E}
            gpu_pass_native_fail = [r["source"] for r in rows if r["env"] in byenv and gpu_pass(byenv[r["env"]])
                                    and not r["success"]]
            clean_under_margin_native_fail = [r["source"] for r in rows if r["env"] in byenv
                                              and gpu_ok(byenv[r["env"]]) and not gpu_pass(byenv[r["env"]])
                                              and not r["success"]]
            gflags = [r for r in rows if r.get("gpu_only_flag")]
            res[name]["native"] = {"graded": len(rows), "red": sum(r["native_status"] == "red" for r in rows),
                                   "amber": sum(r["native_status"] == "amber" for r in rows),
                                   "failures": nf, "failure_upper95": round(cp_upper(nf, len(rows)), 5),
                                   "intervals": sum(r["intervals"] for r in rows),
                                   "bisected": sum(r["bisected"] for r in rows),
                                   "min_margin_mm": min(
                                       (r["min_margin_mm"] for r in rows if r.get("min_margin_mm") is not None),
                                       default=None,
                                   ),
                                   "gpu_only_flags": len(gflags),
                                   "gpu_only_flag_pairs": sorted({r.get("pair") or r["source"] for r in gflags}),
                                   "gpu_pass_native_fail": gpu_pass_native_fail,
                                   "gpu_clean_under_margin_native_fail": clean_under_margin_native_fail}
    P, C = runs["policy"], runs["control"]
    ks = sorted(set(P) & set(C))
    both_ok = p_only_fail = c_only_fail = both_fail = 0
    split = {"drive": 0, "policy": 0}
    for k in ks:
        po, co = final_ok(*P[k]), final_ok(*C[k])
        both_ok += po and co
        both_fail += (not po) and (not co)
        p_only_fail += (not po) and co
        c_only_fail += po and (not co)
        if not po:
            split["drive" if not co else "policy"] += 1
    res["paired"] = {"episodes": len(ks), "both_ok": both_ok, "both_fail": both_fail,
                     "policy_only_fail": p_only_fail, "control_only_fail": c_only_fail,
                     "policy_no_worse": p_only_fail <= c_only_fail, "policy_failure_cause": split}
    # the vacuum-loss episodes paired: the safe stop shown (held), no red, wafer outcome
    kv = [k for k in ks if lost(P[k][0]) or lost(C[k][0])]
    pv = {"episodes": len(kv)}
    for lab, fn in (("safe_stop_held", lambda e: e["outcome"].get("safe_stop", 0) > 0),
                    ("wafer_kept", gpu_ok),
                    ("red", lambda e: e["outcome"]["red"] > 0)):
        pv["policy_" + lab] = sum(fn(P[k][0]) for k in kv)
        pv["control_" + lab] = sum(fn(C[k][0]) for k in kv)
    pv["policy_no_worse"] = (pv["policy_safe_stop_held"] >= pv["control_safe_stop_held"]
                             and pv["policy_wafer_kept"] >= pv["control_wafer_kept"]
                             and pv["policy_red"] <= pv["control_red"])
    res["paired_vacuum_loss"] = pv
    gate = (res["paired"]["policy_no_worse"] and res["paired_vacuum_loss"]["policy_no_worse"]
            and res["policy_vacuum_loss"]["red"] == 0
            and res["policy_vacuum_loss"]["safe_stop_held"] == res["policy_vacuum_loss"]["episodes"]
            and all(res[n].get("native", {}).get("red", 0) == 0 for n in ("policy",))
            and not res["policy"].get("native", {}).get("gpu_pass_native_fail"))
    if gen == 4:
        res["cycle_faster_than_control"] = res["policy"]["cycle_s_mean"] <= res["control"]["cycle_s_mean"]
        gate = gate and res["cycle_faster_than_control"]
    res["gate_passed"] = bool(gate)
    (out / "split_gate.json").write_text(json.dumps(res, indent=1))
    return res


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--gen", type=int, required=True)
    ap.add_argument("--ckpt", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--episodes", type=int, default=None, help="default p4_spec.EVAL_EPISODES[gen]")
    ap.add_argument("--seed", type=int, default=9266)
    ap.add_argument("--workers", type=int, default=2)
    ap.add_argument("--summary-only", action="store_true")
    ap.add_argument("--gpu-only", action="store_true", help="the GPU rollouts only (native grading in a later call)")
    a = ap.parse_args()
    from p4_gate import BENCH, wsl, wsl_path

    from mcore_isaac_rl import p4_spec as S
    out = a.out
    held = out / "heldout.jsonl"
    n_held = sum(1 for x in held.read_text().splitlines() if x.strip() and json.loads(x)["status"] == "ok")
    if not a.summary_only:
        eps = a.episodes or S.EVAL_EPISODES[a.gen]
        log = out / "split_gate.log"
        topp = out / "topp.json"
        if not topp.exists():
            _run([sys.executable, str(HERE / "p4_baseline.py"), "--gen", str(a.gen), "--store", str(held),
                  "--out", str(topp)], log)
        keep = f"{2 * n_held},{KEEP_MARGIN_MM}"
        for name, extra in (("policy", []), ("control", ["--baseline", str(topp), "--strict-corners"])):
            d = out / name
            if not (d / "episodes.json").exists():
                d.mkdir(parents=True, exist_ok=True)
                _run([sys.executable, str(HERE / "p4_eval.py"), "--gen", str(a.gen), "--ckpt", str(a.ckpt),
                      "--episodes", str(eps), "--seed", str(a.seed), "--out", str(d), "--store", str(held),
                      "--keep-traj", keep] + extra, log)
        if a.gpu_only:
            print("GPU rollouts done; native grading in a later call")
            return
        b = wsl_path(BENCH)
        for name in ("policy", "control"):
            d = out / name
            if not (d / "native.json").exists():
                wsl(f"{b}/policy_eval.py {wsl_path(d / 'episodes.json')} --json {wsl_path(d / 'native.json')} "
                    f"--workers {a.workers} --store {wsl_path(held)}", log)
    res = summarize(out, a.gen, n_held)
    print(json.dumps({k: v for k, v in res.items() if k not in ("policy", "control")} |
                     {n: {k: v for k, v in res[n].items() if k != "native"} for n in ("policy", "control")},
                     indent=1))


if __name__ == "__main__":
    main()
