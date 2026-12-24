"""Performance read-out of a dry run and of a run ([MCORE-261](https://plane.raybello.com/voltpak/browse/MCORE-261/)).

What the operator sees after "run a recipe": the virtual cycle time, and per step the tightest clearance (least slack
to its rule), the paddle tilt against its bound, slip, and every amber or red. Everything here is read from the twin checks
the engine already runs on every move (design 8.3); nothing is measured twice and nothing is re-checked.

* **Tightest clearance (least slack to its rule)** of a motion (`min_clearance`, name kept for compatibility): over
  the closest approach of every pair of a moving body (links, tool, fork, wafer) with the cell (stations, fixed structure, walls, deck, detector keep-outs;
  `CheckResult.min_by_pair`), the pair with the least slack = distance - rule. Pairs that carry no rule (designed
  fits) are left out. It is not the smallest distance: a pair with a lower rule (e.g. the fork at 1.25 mm from a seat
  part, rule 0) can be closer and still have more slack. A step's value is the least slack over its motions. A bound row (the twin reports a lower bound
  far from the rule) is marked `bound: true`: the true distance is at least that.
* **Self clearance** (`min_self`): the same over the arm's own pairs (SELF rows), without the near pairs (links i and
  i+2): those are contact-only and proven by the static near-pair certificate (design 8.3), and the self check stops
  at the first lower bound that clears its rule, so a SELF value is a lower bound.
* **Tilt**: the largest paddle tilt from level on the checked samples while a wafer is on the fork, against
  `rules.wafer_paddle_tilt_deg` (twin.yaml). Null where no wafer is carried.
* **Slip** is always null: the SW-ORC twin has no wafer slip model (`SLIP_REASON`). It is never reported as 0.
"""
from __future__ import annotations

import json

RANK = {"ok": 0, "amber": 1, "red": 2}
NO_RULE = -1e8   # rule_mm below this: the pair has no clearance rule (designed fit), not part of the read-out
SLIP_REASON = ("not modelled: the SW-ORC twin has no wafer slip model (slip needs the friction cone with the path's "
               "accelerations, which only the Isaac Sim training package evaluates); the paddle tilt bound is the "
               "twin's wafer-retention rule")


def _near(p: dict) -> bool:
    from .twin.selfcol import NEAR_PAIRS
    return frozenset((p["a"], p.get("b_part", ""))) in NEAR_PAIRS


def min_clearance(check, self_pairs: bool = False) -> dict | None:
    """The pair of a CheckResult (or its `as_dict()`) with the least slack to its rule: pairs with the cell, or
    (`self_pairs`) the arm's own pairs without the certified near pairs."""
    pairs = check.get("pairs", []) if isinstance(check, dict) else [p.as_dict() for p in check.min_by_pair]
    rows = [p for p in pairs if p.get("rule_mm", NO_RULE) > NO_RULE and p.get("b") != "paddle-tilt"
            and (p.get("b") == "SELF") == self_pairs and not (self_pairs and _near(p))]
    if not rows:
        return None
    p = min(rows, key=lambda r: r["distance_mm"] - r["rule_mm"])
    return {"a": p["a"], "b": p["b"], "b_part": p.get("b_part", ""), "distance_mm": round(p["distance_mm"], 2),
            "rule_mm": round(p["rule_mm"], 2), "slack_mm": round(p["distance_mm"] - p["rule_mm"], 2),
            "status": p.get("status", "ok"), "bound": bool(p.get("bound", False))}


def motion_perf(check, tilt_bound_deg: float | None) -> dict:
    """The read-out fields of one checked motion (added to each dry-run motion and stored with each run step)."""
    tilt = check.get("tilt_max_deg") if isinstance(check, dict) else check.tilt_max_deg
    return {"min_clearance": min_clearance(check), "min_self": min_clearance(check, self_pairs=True),
            "tilt_deg": None if tilt is None else round(float(tilt), 2),
            "tilt_bound_deg": tilt_bound_deg if tilt is not None else None}


def step_perf(motions: list[dict]) -> dict:
    """A step's read-out over its motions: tightest clearance (with the motion it is on), largest tilt, slip (null),
    and the count of amber and red motions."""
    def least(key):
        rows = [dict(m[key], path=m.get("path", "")) for m in motions if m.get(key)]
        return min(rows, key=lambda r: r["slack_mm"]) if rows else None
    tilts = [m for m in motions if m.get("tilt_deg") is not None]
    t = max(tilts, key=lambda m: m["tilt_deg"]) if tilts else None
    return {"min_clearance": least("min_clearance"), "min_self": least("min_self"),
            "tilt_deg": t["tilt_deg"] if t else None, "tilt_bound_deg": t["tilt_bound_deg"] if t else None,
            "slip": None, "slip_reason": SLIP_REASON,
            "amber": sum(1 for m in motions if m.get("status") == "amber"),
            "red": sum(1 for m in motions if m.get("status") == "red")}


def summary(steps: list[dict]) -> dict:
    """Totals over steps that carry a `perf` block: worst status, tightest clearance, largest tilt, counts."""
    perfs = [(s, s["perf"]) for s in steps if s.get("perf")]

    def least(key):
        rows = [dict(p[key], step=s.get("index"), step_id=s.get("id")) for s, p in perfs if p.get(key)]
        return min(rows, key=lambda r: r["slack_mm"]) if rows else None
    tilts = [(s, p) for s, p in perfs if p.get("tilt_deg") is not None]
    st, tp = max(tilts, key=lambda x: x[1]["tilt_deg"]) if tilts else (None, None)
    worst = max((s.get("status", "ok") for s in steps), key=lambda x: RANK.get(x, 0), default="ok")
    return {"status": worst,
            "amber_steps": sum(1 for s in steps if s.get("status") == "amber"),
            "red_steps": sum(1 for s in steps if s.get("status") == "red"),
            "amber_motions": sum(p.get("amber", 0) for _, p in perfs),
            "red_motions": sum(p.get("red", 0) for _, p in perfs),
            "min_clearance": least("min_clearance"), "min_self": least("min_self"),
            "tilt_deg": tp["tilt_deg"] if tp else None, "tilt_bound_deg": tp["tilt_bound_deg"] if tp else None,
            "tilt_step": st.get("index") if st else None,
            "slip": None, "slip_reason": SLIP_REASON}


def run_performance(rec, run_id: str) -> dict | None:
    """`GET /runs/{id}/performance`: the run's virtual cycle time and per-step read-out from the run record. Steps run
    before MCORE-261 have no stored twin summary; they show their times with a null read-out."""
    r = rec.run(run_id)
    if r is None:
        return None
    meta = rec.meta(run_id)
    steps = []
    for s in rec.steps(run_id):
        mo = json.loads(s["motion_json"]) if s.get("motion_json") else None
        if mo and "motions" in mo:          # a done step: its motions' read-out (MCORE-261)
            motions = mo["motions"]
            perf = mo.get("perf") or step_perf(motions)
        elif mo:                            # a refused step: the failing check (CheckResult.as_dict)
            motions = [dict(motion_perf(mo, mo.get("tilt_bound_deg")), path="refused motion",
                            status=mo.get("status", "red"))]
            perf = step_perf(motions)
        else:
            motions, perf = [], None
        status = "red" if s["status"] == "refused" else max(
            (m.get("status", "ok") for m in motions), key=lambda x: RANK.get(x, 0), default="ok")
        steps.append({"index": s["idx"], "id": s["step_id"], "action": s["action"], "wafer": s["wafer"],
                      "t0": round(s["started"], 1), "t1": round(s["ended"], 1),
                      "duration_s": round(s["ended"] - s["started"], 1), "result": s["status"], "status": status,
                      "perf": perf, "motions": motions})
    # cycle_s = the run's own duration on the cell clock (first step start to end). On a simulated cell started by
    # `mcore-orc run` the clock already reads 0.6 s at the start (IOB settle, IobSim.start), so the clock at the end
    # (`virtual_end_s`, what earlier records quote as the virtual cycle) is cycle_s + 0.6 s there.
    started, ended = r.get("started"), r.get("ended")
    plan = meta.get("plan") or {}
    traj = meta.get("trajectory") or {}
    return {"run_id": run_id, "recipe": r.get("recipe"), "version": r.get("version"), "state": r.get("state"),
            "slots": json.loads(r["slots"]) if r.get("slots") else [], "simulated": bool(r.get("simulated")),
            "timing": meta.get("timing", "classic"),
            "cycle_s": round(ended - started, 1) if ended is not None and started is not None else None,
            "virtual_start_s": None if started is None else round(started, 1),
            "virtual_end_s": None if ended is None else round(ended, 1),
            "plan_est_s": plan.get("est_total_s"), "plan_status": plan.get("status"),
            "summary": summary(steps), "steps": steps,
            "trajectory": {"frames": traj.get("frames", 0), "fps": traj.get("fps")}}
