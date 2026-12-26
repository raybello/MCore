"""Native-checked evaluation of policy rollouts with the interval proof (MCORE-266 Phase 4 exit criterion).

Plane: [MCORE-266](https://plane.raybello.com/voltpak/browse/MCORE-266/) (SW-ORC)

Input: ``episodes.json`` of ``isaac-rl/scripts/p4_eval.py`` (one record per episode: scene, joint trajectory at the
20 Hz policy steps, GPU outcome). For every episode, on the strict twin with ``mcore_twin_native``:

1. ``check_path`` of the trajectory, as SW-ORC checks a path (samples of 4 mm TCP chord and 1 deg per joint; every
   twin rule, the 30 deg paddle tilt bound with a wafer included);
2. the **interval proof** of ``sampling_gap.py`` on the same samples: an interval is proven contact-free when every
   moving-body point travels less than the clearance measured at its start; intervals not proven are bisected and
   re-checked down to 0.05 mm of arc. A sub-sample in contact is a miss, one under its rule a breach.

Verdicts: **success** = the GPU episode reached its goal (or, after a vacuum loss, brought the paddle under the
friction angle and stopped) and the native check passed and the proof found no miss and no breach and nothing was left
unresolved and no drop and slip < 0.25 mm. **collision** = native red or a miss. **violation** = any native amber or
red, a breach, or an unresolved interval.

With ``--store`` (the held-out store the evaluation used) the summary also compares, per successful leg, the
executed time with the planner reference's time under the cell's timing law, planning time stated separately.

    PYTHONPATH=<native build> python bench/policy_eval.py <episodes.json> --json <out.json> [--workers 2]
        [--store <heldout.jsonl>]
"""
from __future__ import annotations

import argparse
import json
import math
import sys
import time
from multiprocessing import Pool
from pathlib import Path

ORCH = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ORCH / "02-design" / "orc"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

LIDS = {"CTS-SPN.lid", "WET-BNC.lid", "CUR-HOT.lid", "WET-EXH.shutter"}
ENVELOPE = Path(__file__).resolve().parents[2] / "isaac-rl" / "benchmarks" / "p4_vacuum_envelope.json"
_TW = None
_ENV = None


def vacuum_limit(mu_s: float, tilt_deg: float, rate_deg_s: float) -> bool:
    """True when no response after the detection latency keeps the wafer (slip < 0.25 mm, no drop) for this loss:
    the physics envelope (``isaac-rl/scripts/p4_vacuum_envelope.py``), read conservatively for the policy (the
    next grid mu at or above the sampled one, tilt and rate rounded down to the grid). Such an episode is a measured
    limit, reported apart and not counted as a policy failure (coordinator decision 2026-12-20)."""
    global _ENV
    if _ENV is None:
        _ENV = json.loads(ENVELOPE.read_text())
    e = _ENV
    mus = [float(m) for m in e["mu_s"]]
    mu = next((m for m in mus if m >= mu_s - 1e-9), mus[-1])
    g = e["grid"][next(k for k in e["grid"] if abs(float(k) - mu) < 1e-9)]
    ti = max(0, max(i for i, t in enumerate(e["tilt_deg"]) if t <= max(tilt_deg, e["tilt_deg"][0])))
    ri = max(0, max(i for i, r in enumerate(e["tilt_rate_deg_s"]) if r <= max(rate_deg_s, e["tilt_rate_deg_s"][0])))
    if tilt_deg > e["tilt_deg"][-1]:
        return True
    return not bool(g["ok"][ri][ti])


def _twin():
    """The strict twin with the native checker. Study only: ``P4_PLAN_MARGIN_MM`` replaces twin.yaml
    ``rules.plan_margin_mm`` for this process (``p4_refs.py`` margin study on a scratch store, MCORE-273)."""
    global _TW
    if _TW is None:
        import os

        from mcore_orc.twin.validator import Twin, load_config
        cfg = None
        if os.environ.get("P4_PLAN_MARGIN_MM"):
            cfg = load_config()
            cfg["rules"]["plan_margin_mm"] = float(os.environ["P4_PLAN_MARGIN_MM"])
        _TW = Twin(config=cfg, checker="native")
    return _TW


def new_stats() -> dict:
    return {"paths": 0, "intervals": 0, "subsamples": 0, "unproven_intervals": 0, "max_L": 0.0, "max_L_kind": {},
            "unproven_examples": [], "unresolved": [], "misses": [], "breaches": []}


def set_scene(tw, rec: dict) -> None:
    """The episode's scene on the twin: tool locations, units absent from the generation's cell (Gen 0: the
    stations; ``rec["absent"]``), lids and shutter."""
    tw.sync_tools(rec["loc"])
    tw.absent = set(tw.absent) | set(rec.get("absent") or ())
    for k in tw.articulation_values:
        tw.set_articulation(k, float((rec.get("arts") or {}).get(k, 0.0)))


def planner_tool(tool):
    return None if tool in (None, "none") else tool


def prove(path: list[list[float]], tool, wafer: bool, own, label: str = "") -> dict:
    """``check_path`` plus the interval proof (bisection to 0.05 mm of arc) of a joint path on the current scene."""
    from mcore_orc.twin.validator import sample_path
    from sampling_gap import interval, pose_pairs
    tw = _twin()
    nt = tw.native()
    if len(path) < 2:
        path = path * 2
    r = tw.check_path(path, tool, wafer, own)
    out = {"native_status": r.status, "native_worst": None}
    if r.violations:
        v = min(r.violations, key=lambda p: p.distance_mm - p.rule_mm)
        out["native_worst"] = [v.a, v.b, v.b_part, v.distance_mm, v.rule_mm]
    samples = sample_path(path, tool)
    st = new_stats()
    _rr, pa = pose_pairs(nt, samples[0], tool, wafer, own, False)
    min_margin = math.inf

    def upd(pairs):
        nonlocal min_margin
        for p in pairs.values():
            if p.rule_mm > -1e8 and not (p.b == "SELF" and p.rule_mm == 0.0):
                min_margin = min(min_margin, p.distance_mm - p.rule_mm)
    upd(pa)
    for qa, qb in zip(samples, samples[1:]):  # noqa: RUF007
        st["intervals"] += 1
        interval(nt, tw, qa, qb, tool, wafer, own, False, pa, 0, st, label)
        _rr, pa = pose_pairs(nt, qb, tool, wafer, own, False)
        upd(pa)
    out.update(samples=len(samples), intervals=st["intervals"], bisected=st["unproven_intervals"],
               subsamples=st["subsamples"], misses=len(st["misses"]), breaches=len(st["breaches"]),
               unresolved=len(st["unresolved"]), max_arc_mm=round(st["max_L"], 3),
               min_margin_mm=None if not math.isfinite(min_margin) else round(min_margin, 3))
    # near pairs (selfcol.NEAR_PAIRS) are not bisected: they are proven by the static certificate over the guarded
    # joint box (calcs/near_pair_certificate.py, coordinator 2026-12-23), valid only while every sample is inside the
    # box (joints >= the guard from their URDF limits; the box is convex, so the straight segments between stay in it)
    from mcore_orc import kinematics as K
    from mcore_orc.twin.selfcol import near_pair_certificate
    guard = float(tw.rules["joint_margin_deg"])
    cert = near_pair_certificate(guard)
    jm = min(K.joint_margin_deg(K.rad(q)) for q in samples)
    near_ok = cert["ok"] and jm >= guard - 1e-9
    out["near_pairs"] = "certified" if near_ok else (cert["reason"] or f"leaves the guarded box (joint margin "
                                                                      f"{jm:.2f} < {guard} deg)")
    out["collision"] = r.status == "red" or out["misses"] > 0
    out["violation"] = (r.status != "ok" or out["breaches"] > 0 or out["unresolved"] > 0 or out["misses"] > 0
                        or not near_ok)
    return out


def check_episode(rec: dict) -> dict:
    tw = _twin()
    set_scene(tw, rec)
    tool = planner_tool(rec["tool"])
    wafer = bool(rec["wafer"]) and tool == "fork"
    own = tuple(rec["own"]) if rec["own"] else None
    path = [list(map(float, q)) for q in rec["traj"]]
    out = {"env": rec.get("env"), "source": rec["source"], "tool": rec["tool"], "wafer": wafer,
           "vacuum": rec["vacuum"], "vac_loss": rec["t_loss"] is not None, "mu_s": rec["mu_s"],
           "steps": len(path) - 1, "duration_s": (len(path) - 1) * rec["dt"], "gpu": rec["outcome"],
           "ref_s": rec.get("ref_s"), "pair": rec.get("pair"),
           "gate_share": (rec["outcome"].get("gate_steps", 0.0) / max(1.0, rec["outcome"].get("steps", 1.0)))}
    out.update(prove(path, tool, wafer, own, rec["source"]))
    if rec.get("traj_cmd"):
        # the commanded path too (reference + the policy's offset, as PhysX was asked to follow it): the executed
        # path's margin minus the commanded one is what the tracking lag costs (coordinator, Gen 1 gate)
        cmd = [list(map(float, q)) for q in rec["traj_cmd"]]
        pc = prove(cmd, tool, wafer, own, rec["source"] + ":cmd")
        out.update(cmd_status=pc["native_status"], cmd_violation=pc["violation"],
                   cmd_min_margin_mm=pc["min_margin_mm"], cmd_bisected=pc["bisected"])
    g = rec["outcome"]
    out["vac_limit"] = bool(out["vac_loss"] and out["wafer"] and g.get("tilt_at_loss", -1.0) >= 0 and
                            vacuum_limit(rec["mu_s"], g["tilt_at_loss"], g.get("tilt_rate_at_loss", 0.0)))
    out["tilt_at_loss"] = g.get("tilt_at_loss")
    out["tilt_rate_at_loss"] = g.get("tilt_rate_at_loss")
    out["drop"] = g["drop"] > 0
    out["slip_fail"] = g["slip_fail"] > 0
    # TransitCore sets g["success"]=0 and g["cause"]=5 when the episode reached the goal (or safe stop)
    # after a conservative GPU-only twin flag. The native twin + interval proof decides violation here.
    reached = (g["success"] > 0) or (int(g.get("cause", 0)) == 5)
    out["success"] = reached and not out["violation"] and not out["drop"] and not out["slip_fail"]
    return out


def summary(rows: list[dict]) -> dict:
    limit = [r for r in rows if r.get("vac_limit")]
    rows = [r for r in rows if not r.get("vac_limit")]    # measured limits: reported apart (vac_loss.limit)
    n = len(rows)

    def rate(k, sel=None):
        s = [r for r in rows if sel is None or sel(r)]
        return round(sum(bool(r[k]) for r in s) / max(1, len(s)), 5)
    succ = [r for r in rows if r["success"] and not r["vac_loss"]]
    return {"episodes": n, "success": rate("success"), "collision": rate("collision"), "violation": rate("violation"),
            "drop": rate("drop"), "slip_fail": rate("slip_fail"),
            "gpu_success": round(sum(r["gpu"]["success"] > 0 for r in rows) / max(1, n), 5),
            "native_red": sum(r["native_status"] == "red" for r in rows),
            "native_amber": sum(r["native_status"] == "amber" for r in rows),
            "intervals": sum(r["intervals"] for r in rows), "bisected_intervals": sum(r["bisected"] for r in rows),
            "subsamples": sum(r["subsamples"] for r in rows), "misses": sum(r["misses"] for r in rows),
            "breaches": sum(r["breaches"] for r in rows), "unresolved": sum(r["unresolved"] for r in rows),
            "min_margin_mm": min((r["min_margin_mm"] for r in rows if r["min_margin_mm"] is not None), default=None),
            "cycle_s_mean": round(sum(r["duration_s"] for r in succ) / len(succ), 3) if succ else None,
            "by_wafer": {"wafer": rate("success", lambda r: r["wafer"]), "no_wafer": rate("success",
                                                                                         lambda r: not r["wafer"])},
            "vac_loss": {"episodes": sum(r["vac_loss"] for r in rows) + len(limit),
                         "policy_task": sum(r["vac_loss"] for r in rows),
                         "success": rate("success", lambda r: r["vac_loss"]),
                         "measured_limit": len(limit),
                         "measured_limit_drop_or_slip": sum(r["drop"] or r["slip_fail"] for r in limit),
                         "note": "measured limit: no response after the 50 ms detection keeps the wafer "
                                 "(p4_vacuum_envelope); not counted in the success rate"},
            "gravity_only": {"episodes": sum(not r["vacuum"] and r["wafer"] for r in rows),
                             "success": rate("success", lambda r: not r["vacuum"] and r["wafer"])},
            "by_source": {k: {"episodes": sum(_src(r) == k for r in rows),
                              "success": rate("success", lambda r, k=k: _src(r) == k),
                              "collision": rate("collision", lambda r, k=k: _src(r) == k),
                              "amber": round(sum(r["native_status"] == "amber" for r in rows if _src(r) == k)
                                             / max(1, sum(_src(r) == k for r in rows)), 5)}
                          for k in ("rnd", "stored", "recipe", "g0") if any(_src(r) == k for r in rows)},
            "vs_planner": vs_planner(rows), "commanded": commanded(rows),
            "gate_active_share": round(sum(r.get("gate_share", 0.0) * r["steps"] for r in rows) /
                                       max(1, sum(r["steps"] for r in rows)), 4)}


def _src(r: dict) -> str:
    return r["source"].split("-")[1] if "-" in r["source"] else r["source"]


def commanded(rows: list[dict]) -> dict:
    """Native check of the commanded paths against the executed ones: violations of each, and per episode the
    executed minimum margin minus the commanded one (negative: the tracking lag took margin)."""
    rs = [r for r in rows if r.get("cmd_status") is not None]
    if not rs:
        return {"episodes": 0}
    d = sorted(r["min_margin_mm"] - r["cmd_min_margin_mm"] for r in rs
               if r["min_margin_mm"] is not None and r["cmd_min_margin_mm"] is not None)
    return {"episodes": len(rs), "commanded_violation": round(sum(bool(r["cmd_violation"]) for r in rs) / len(rs), 5),
            "executed_violation": round(sum(bool(r["violation"]) for r in rs) / len(rs), 5),
            "executed_only_violation": sum(bool(r["violation"]) and not r["cmd_violation"] for r in rs),
            "commanded_min_margin_mm": min((r["cmd_min_margin_mm"] for r in rs if r["cmd_min_margin_mm"] is not None),
                                           default=None),
            "margin_change_mm": {"min": d[0], "p05": d[len(d) // 20], "median": d[len(d) // 2]} if d else None}


def vs_planner(rows: list[dict]) -> dict:
    """Per successful leg without a vacuum loss: the policy's executed time against the planner reference's time with
    the cell's timing law (``ArmDriver.estimate_s``, speed class "free"); planning time separately (the store)."""
    legs = [r for r in rows if r["success"] and not r["vac_loss"] and r.get("ref_s")]
    if not legs:
        return {"legs": 0}
    ex = [r["duration_s"] for r in legs]
    pl = [r["ref_s"] for r in legs]
    ratio = sorted(p / max(e, 1e-9) for e, p in zip(ex, pl))
    plan = [r["plan_s"] for r in legs if r.get("plan_s") is not None]
    return {"legs": len(legs), "executed_s_mean": round(sum(ex) / len(ex), 3),
            "planner_path_s_mean": round(sum(pl) / len(pl), 3),
            "speedup_median": round(ratio[len(ratio) // 2], 3), "speedup_p10": round(ratio[len(ratio) // 10], 3),
            "speedup_p90": round(ratio[(9 * len(ratio)) // 10], 3),
            "faster_share": round(sum(x > 1.0 for x in ratio) / len(ratio), 4),
            "planning_s_mean": round(sum(plan) / len(plan), 3) if plan else None,
            "note": "speed-up = planner path time (cell timing law, no acceleration limit) / executed time "
                    "(20 Hz steps to the goal tolerance); planning time is not in either"}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("episodes", type=Path)
    ap.add_argument("--json", type=Path, required=True)
    ap.add_argument("--workers", type=int, default=1)
    ap.add_argument("--store", type=Path, nargs="*", default=[], help="held-out store: planning time per pair")
    a = ap.parse_args()
    from twin_hashes import check_files, current
    hashes = current()
    if a.store:
        check_files(a.store, hashes)
    d = json.loads(a.episodes.read_text())
    eps = [e for e in d["episodes"] if e.get("traj") is not None]   # split gate: only the kept (graded) subset
    plan_s = {}
    for sp in a.store:
        for line in sp.read_text().splitlines():
            if line.strip():
                r = json.loads(line)
                plan_s[r["id"]] = r.get("plan_s")
    t0 = time.time()
    if a.workers > 1:
        with Pool(a.workers) as pool:
            rows = pool.map(check_episode, eps, chunksize=8)
    else:
        rows = [check_episode(e) for e in eps]
    for r in rows:
        r["plan_s"] = plan_s.get(r.get("pair"))
    out = {"plane_item": "MCORE-266", "geometry": hashes["geometry"], "plan_rules": hashes["plan_rules"],
           "meta": d["meta"], "checker": "mcore_twin_native, strict twin, interval proof "
           "to 0.05 mm of arc", "summary": summary(rows), "seconds": round(time.time() - t0, 1), "episodes": rows}
    a.json.write_text(json.dumps(out, indent=1))
    print(json.dumps(out["summary"], indent=1))


if __name__ == "__main__":
    main()
