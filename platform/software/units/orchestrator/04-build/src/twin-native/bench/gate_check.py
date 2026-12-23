"""Check the margin-bound gate's inequality at every interval-proof sub-sample of evaluated paths (MCORE-266).

Plane: [MCORE-266](https://plane.raybello.com/voltpak/browse/MCORE-266/) (SW-ORC)

The margin-bound gate keeps S |offset| below the reference's margin at the gate's profile points (1.5 deg apart). The
coordinator asked for the check at every interval-proof sub-sample, not only there. For every episode of an
evaluation (``p4_eval.py`` records the commanded joint path, the reference position s and the reference):

* each commanded step segment is sampled as the interval proof samples it (``validator.sample_path``: TCP <= 4 mm,
  <= 1 deg);
* at each sub-sample, s is interpolated, the reference pose ref(s) taken from the reference polyline (Chebyshev arc),
  and the actual offset d = commanded sample - ref(s) measured (this also covers the corner-cutting of the linear
  segment between two commanded steps);
* the native margins of ref(s) (smallest distance - rule over the static pairs; per self pair) must satisfy the gate's
  inequality: S |d|_inf <= m_static and S_p |d|_inf <= m_p for every self pair p, S_p = 2 S (global mode: both bodies
  move; zero-rule self pairs left out) or S_pair (pair mode, ``gate_bound.compute_pairs``: only the joints between the
  two bodies; SELF_NEAR pairs at their 0 mm rule included). Slack = the smallest m_i - S_i |d|. A violation counts
  below -TOL_MM (half the 0.01 mm resolution of the native distances); the raw count (below 0) is reported too.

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
_PAIRS: dict[str, float] | None = None   # "a|b" -> S_pair [mm/rad]; None: the global 2 S for every self pair
TOL_MM = 0.005


def _init(S: float, pairs: dict[str, float] | None = None) -> None:
    global _S, _PAIRS
    _S, _PAIRS = S, pairs


def _self_S(a: str, b: str) -> float:
    """The bound of a self pair: S_pair (0: rigid together), else 2 S."""
    if _PAIRS is None:
        return 2.0 * _S
    sp = _PAIRS.get(f"{a}|{b}", _PAIRS.get(f"{b}|{a}"))
    return 2.0 * _S if sp is None else sp


def _items(nt, q, pt, wafer, own) -> list[tuple[float, float, str, str]]:
    """Reported margins (lower bounds) with their bound: (margin, S_i, a, b); static pairs as one item (S); self pairs
    each with S_pair (global mode: 2 S, zero-rule pairs left out as before; pair mode: zero-rule SELF_NEAR pairs in,
    they are red at contact)."""
    r = nt.check_pose(list(map(float, q)), pt, wafer, own, False)
    m = math.inf
    out = []
    for p in r.min_by_pair:
        if p.rule_mm <= -1e8:
            continue
        if p.b == "SELF":
            if p.rule_mm == 0.0 and _PAIRS is None:
                continue
            sp = _self_S(p.a, p.b_part)
            if sp > 0.0:
                out.append((p.distance_mm - p.rule_mm, sp, p.a, p.b_part))
        else:
            m = min(m, p.distance_mm - p.rule_mm)
    return [(m, _S, "static", "")] + out


def _items_exact(rec: dict, q, items) -> list[tuple[float, float, str, str]]:
    """The same items on the twin's model distances (MCORE-274): static by ``margin_gap.exact_margins``, every self
    pair by its meshes (``margin_gap._exact_self``) minus its rule."""
    import margin_gap
    q = list(map(float, q))
    m = margin_gap.exact_margins(dict(rec, q=[q]))[0][0]      # also puts the scene on the Python twin
    tw = margin_gap._PT
    pt = None if rec["tool"] in (None, "none") else rec["tool"]
    wafer = bool(rec["wafer"]) and pt == "fork"
    fr, placed = tw._placed_with_frames(q, pt, wafer)
    objs = tw.selfcheck._objects(q, pt, wafer, precomputed=(fr, placed))
    out = [(m, _S, "static", "")]
    for _mm, sp, a, b in items[1:]:
        out.append((margin_gap._exact_self(objs, a, b) - _rule_of(a, b), sp, a, b))
    return out


def _rule_of(a: str, b: str) -> float:
    from mcore_orc.twin.selfcol import LINKS, NEAR_RULE_MM, SELF_RULE_MM
    near = a in LINKS and b in LINKS and abs(LINKS.index(b) - LINKS.index(a)) == 2
    return NEAR_RULE_MM if near else SELF_RULE_MM


def _slack(items, d: float) -> float:
    return min(m - sp * d for m, sp, _a, _b in items)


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
                cache[key] = _items(nt, rq, pt, wafer, own)
            it = cache[key]
            sl = _slack(it, d)
            if not math.isfinite(sl):
                continue
            n += 1
            if sl < 0:
                rep_viol += sl < -TOL_MM
                if key not in exact:
                    exact[key] = _items_exact(rec, rq, it)
                    refined += 1
                sl = _slack(exact[key], d)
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
    ap.add_argument("--self-bound", choices=["global", "pair"], default=None,
                    help="self pairs: 2 S, or S_pair from the bound file (default: the evaluation's gate_self_bound)")
    a = ap.parse_args()
    bd = json.loads(a.bound.read_text())
    S = float(bd["S_mm_per_rad"])
    ep = json.loads(a.episodes.read_text())
    mode = a.self_bound or ep.get("meta", {}).get("gate_self_bound") or "global"
    pairs = {k: float(v) for k, v in bd["pairs_S_mm_per_rad"].items()} if mode == "pair" else None
    eps = [e for e in ep["episodes"] if e.get("traj_s")]
    with Pool(a.workers, initializer=_init, initargs=(S, pairs)) as pool:
        rows = pool.map(check_episode, eps, chunksize=4)
    sl = [r["min_slack_mm"] for r in rows if r["min_slack_mm"] is not None]
    res = {"plane_item": "MCORE-266", "S_mm_per_rad": S, "episodes": len(rows),
           "subsamples": sum(r["subsamples"] for r in rows), "tolerance_mm": TOL_MM,
           "violations": sum(r["violations"] for r in rows),
           "violations_raw": sum(r["violations_raw"] for r in rows),
           "episodes_with_violations": sum(r["violations"] > 0 for r in rows),
           "violations_on_reported_margins": sum(r["violations_reported"] for r in rows),
           "refined_poses": sum(r["refined_poses"] for r in rows),
           "self_bound": mode,
           "margins": "model distances (MCORE-274); static: m - S |d|; self pair p: m_p - S_p |d| (S_p = 2 S in "
                      "global mode, S_pair in pair mode with the zero-rule SELF_NEAR pairs included)",
           "min_slack_mm": min(sl) if sl else None, "per_episode": rows}
    a.json.write_text(json.dumps(res, indent=1))
    print(json.dumps({k: v for k, v in res.items() if k != "per_episode"}, indent=1))


if __name__ == "__main__":
    main()
