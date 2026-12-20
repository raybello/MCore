"""Check the provable gate's inequality at every interval-proof sub-sample of evaluated paths (MCORE-266).

Plane: [MCORE-266](https://plane.raybello.com/voltpak/browse/MCORE-266/) (SW-ORC)

The provable gate keeps S |offset| below the reference's margin at the gate's profile points (1.5 deg apart). The
coordinator asked for the check at every interval-proof sub-sample, not only there. For every episode of an
evaluation (``p4_eval.py`` records the commanded joint path, the reference position s and the reference):

* each commanded step segment is sampled as the interval proof samples it (``validator.sample_path``: TCP <= 4 mm,
  <= 1 deg);
* at each sub-sample, s is interpolated, the reference pose ref(s) taken from the reference polyline (Chebyshev arc),
  and the actual offset d = commanded sample - ref(s) measured (this also covers the corner-cutting of the linear
  segment between two commanded steps);
* the native margins of ref(s) (smallest distance - rule over the static pairs, and over the self pairs; designed
  contacts and zero-rule self pairs left out) must satisfy the gate's inequality: S |d|_inf <= m_static and
  2 S |d|_inf <= m_self (both bodies of a self pair move). Slack = min(m_static, m_self / 2) - S |d|. A violation
  counts below -TOL_MM (half the 0.01 mm resolution of the native distances); the raw count (below 0) is reported too.

Margins (MCORE-274): first the margins ``check_pose`` reports, which are lower bounds (a pair clearing its rule on a
screen reports the screen's value: check hull, broadphase envelope, self hull); a sub-sample that passes on them passes.
A sub-sample that does not is re-checked on the twin's model distances (``margin_gap.exact_margins``: what the twin's
status decides on). Violations count on the model distances; the count on reported values is given too.

    PYTHONPATH=<native build> python bench/gate_check.py <episodes.json> --bound <p4_gate_bound.json> --json <out>
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np

ORCH = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ORCH / "02-design" / "orc"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
_S = None
TOL_MM = 0.005


def _init(S: float) -> None:
    global _S
    _S = S


def _margin(nt, q, pt, wafer, own) -> float:
    """Reported margin, min(static, self / 2) (lower bound)."""
    r = nt.check_pose(list(map(float, q)), pt, wafer, own, False)
    m, ms = math.inf, math.inf
    for p in r.min_by_pair:
        if p.rule_mm <= -1e8 or (p.b == "SELF" and p.rule_mm == 0.0):
            continue
        if p.b == "SELF":
            ms = min(ms, p.distance_mm - p.rule_mm)
        else:
            m = min(m, p.distance_mm - p.rule_mm)
    return min(m, ms / 2.0)


def _margin_exact(rec: dict, q) -> float:
    """Model-distance margin, min(static, self / 2) (MCORE-274)."""
    from margin_gap import exact_margins
    r = dict(rec, q=[list(map(float, q))])
    m, ms = exact_margins(r)[0][:2]
    return min(m, ms / 2.0)


def check_episode(rec: dict) -> dict:
    from mcore_orc.twin.validator import sample_path
    from policy_eval import _twin, planner_tool, set_scene
    tw = _twin()
    set_scene(tw, rec)
    nt = tw.native()
    pt = planner_tool(rec["tool"])
    wafer = bool(rec["wafer"]) and pt == "fork"
    own = tuple(rec["own"]) if rec["own"] else None
    ref = np.asarray(rec["ref"], float)
    arc = np.concatenate([[0.0], np.cumsum(np.abs(np.diff(ref, axis=0)).max(1))])     # deg
    cmd = np.asarray(rec["traj_cmd"], float)
    s_deg = np.degrees(np.asarray(rec["traj_s"], float))
    n, viol, raw, slack, rep_viol, refined = 0, 0, 0, math.inf, 0, 0
    cache: dict = {}
    exact: dict = {}
    for k in range(len(cmd) - 1):
        seg = sample_path([cmd[k].tolist(), cmd[k + 1].tolist()], pt)
        m_ = len(seg)
        for i, c in enumerate(seg[:-1] if k < len(cmd) - 2 else seg):
            t = i / max(1, m_ - 1)
            s = s_deg[k] + t * (s_deg[k + 1] - s_deg[k])
            rq = np.array([np.interp(s, arc, ref[:, j]) for j in range(6)])
            d = float(np.radians(np.abs(np.asarray(c) - rq)).max())
            key = tuple(np.round(rq, 4))
            if key not in cache:
                cache[key] = _margin(nt, rq, pt, wafer, own)
            m = cache[key]
            if not math.isfinite(m):
                continue
            n += 1
            sl = m - _S * d
            if sl < 0:
                rep_viol += sl < -TOL_MM
                if key not in exact:
                    exact[key] = _margin_exact(rec, rq)
                    refined += 1
                sl = exact[key] - _S * d
            slack = min(slack, sl)
            viol += sl < -TOL_MM
            raw += sl < 0
    return {"source": rec["source"], "subsamples": n, "violations": int(viol), "violations_raw": int(raw),
            "violations_reported": int(rep_viol), "refined_poses": refined,
            "min_slack_mm": None if not math.isfinite(slack) else round(slack, 3)}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("episodes", type=Path)
    ap.add_argument("--bound", type=Path, required=True)
    ap.add_argument("--json", type=Path, required=True)
    ap.add_argument("--workers", type=int, default=2)
    a = ap.parse_args()
    S = float(json.loads(a.bound.read_text())["S_mm_per_rad"])
    eps = [e for e in json.loads(a.episodes.read_text())["episodes"] if e.get("traj_s")]
    with Pool(a.workers, initializer=_init, initargs=(S,)) as pool:
        rows = pool.map(check_episode, eps, chunksize=4)
    sl = [r["min_slack_mm"] for r in rows if r["min_slack_mm"] is not None]
    res = {"plane_item": "MCORE-266", "S_mm_per_rad": S, "episodes": len(rows),
           "subsamples": sum(r["subsamples"] for r in rows), "tolerance_mm": TOL_MM,
           "violations": sum(r["violations"] for r in rows),
           "violations_raw": sum(r["violations_raw"] for r in rows),
           "episodes_with_violations": sum(r["violations"] > 0 for r in rows),
           "violations_on_reported_margins": sum(r["violations_reported"] for r in rows),
           "refined_poses": sum(r["refined_poses"] for r in rows),
           "margins": "model distances (MCORE-274); min(static, self / 2)",
           "min_slack_mm": min(sl) if sl else None, "per_episode": rows}
    a.json.write_text(json.dumps(res, indent=1))
    print(json.dumps({k: v for k, v in res.items() if k != "per_episode"}, indent=1))


if __name__ == "__main__":
    main()
