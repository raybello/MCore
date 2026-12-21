"""Native half of the margin-gap check of the Phase 4 margin-bound gate: GPU margin minus native margin (MCORE-266).

Plane: [MCORE-266](https://plane.raybello.com/voltpak/browse/MCORE-266/) (SW-ORC)

Input: the poses of ``isaac-rl/scripts/p4_margin_gap.py`` (held-out references at the gate's spacing, with the GPU
evaluator's margin). For each pose, the native twin's margin in the reference's scene: the smallest distance - rule
over the pairs ``check_pose`` reports, designed contacts (rule < -1e8) and zero-rule self pairs left out, as in the
interval proof, for the static pairs and the self pairs apart (the gate treats self pairs with a factor 2: both bodies
move). The gate needs GPU <= native everywhere; each category's largest positive gap is subtracted in the gate.

Exact distances (MCORE-274). Where a pair clears its rule on a conservative screen, the twin reports the screen's
value, not the model distance: a link's check hull (``Twin._link_pair``), a tool's broadphase envelope, a self pair's
hull or coarse mesh. Those values are lower bounds, so the twin's status is right, but GPU - reported compares two lower
bounds and over-reads the gap (link2 to P08 at the worst pose: reported 12.11 mm, vendor mesh 32.04 mm). The status
decision is: amber/red if and only if the model distance (``Twin.link_value``: point model and vendor mesh, the vendor
mesh alone at the park cradle; a tool's point model; the self pair's link meshes) is under the rule. So the gap the gate
must subtract is GPU - exact, computed here with the Python twin (parity with the native checker) by refining every pair
whose reported value could hold the pose minimum. Both gaps are written.

    PYTHONPATH=<native build> python bench/margin_gap.py <poses.json> --json <isaac-rl>/benchmarks/p4_margin_gap.json
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from multiprocessing import Pool
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[4] / "02-design" / "orc"))   # mcore_orc
sys.path.insert(0, str(Path(__file__).resolve().parent))


def native_margins(ref: dict) -> list[tuple[float, float]]:
    """(static, self) native margin per pose: smallest distance - rule over the static pairs and over the self pairs
    (designed contacts and zero-rule self pairs left out)."""
    from policy_eval import _twin, planner_tool, set_scene
    tw = _twin()
    set_scene(tw, ref)
    nt = tw.native()
    pt = planner_tool(ref["tool"])
    wafer = bool(ref["wafer"]) and pt == "fork"
    own = tuple(ref["own"])
    out = []
    for q in ref["q"]:
        r = nt.check_pose(q, pt, wafer, own, False)
        m, ms = math.inf, math.inf
        for p in r.min_by_pair:
            if p.rule_mm <= -1e8 or (p.b == "SELF" and p.rule_mm == 0.0):
                continue
            if p.b == "SELF":
                ms = min(ms, p.distance_mm - p.rule_mm)
            else:
                m = min(m, p.distance_mm - p.rule_mm)
        out.append((m, ms))
    return out


def _exact_pair(tw, body, m, sb) -> float:
    """The twin's model distance of a moving body and a static body (what its status decides on), contact = 0."""
    import fcl
    from mcore_orc.twin.validator import _rot
    tf = _rot(m[:3, :3], m[:3, 3])
    if body.kind == "link":
        d, _ = tw.link_value(body, m, sb, tf, 0.0, tw._is_cradle(sb))
    else:
        g = body.fine if body.fine is not None else body.geom
        d = float(fcl.distance(fcl.CollisionObject(g, tf), sb.obj, fcl.DistanceRequest(), fcl.DistanceResult()))
        d -= sb.deviation + body.deviation
    return max(float(d), 0.0)


def _exact_self(objs, a: str, b: str) -> float:
    import fcl
    oa, da = objs[a][:2]
    ob, db = objs[b][:2]
    d = float(fcl.distance(oa, ob, fcl.DistanceRequest(), fcl.DistanceResult()))
    return max(d - da - db, 0.0)


_PT = None
# a reported value can exceed the model distance by the deviations it leaves out (a far pair's box gap, a self pair's
# hull distance): link2 vendor mesh 2.49 mm + a static part 2.0 mm; self pairs <= 2.49 + 0.97 mm (twin data, MCORE-274)
SLACK_MM = 5.0


def exact_margins(ref: dict) -> list[tuple[float, float, str, str]]:
    """(static, self) margin per pose on the twin's model distances (MCORE-274), with the deciding pairs: the reported
    pairs in ascending order, each refined to its model distance, until the next reported value, less SLACK_MM, cannot
    go below the minimum so far."""
    global _PT
    from mcore_orc.twin.validator import Twin
    from policy_eval import planner_tool, set_scene
    if _PT is None:
        _PT = Twin(checker="python")
    tw = _PT
    tw.absent = set()
    set_scene(tw, ref)
    pt = planner_tool(ref["tool"])
    wafer = bool(ref["wafer"]) and pt == "fork"
    own = tuple(ref["own"])
    statics = {sb.key: sb for sb in tw.static}
    sc = tw.selfcheck
    out = []
    for q in ref["q"]:
        r = tw.check_pose(q, pt, wafer, own)
        fr, placed = tw._placed_with_frames(q, pt, wafer)
        bodies = {b.name: (b, m) for b, m in placed}
        objs = None
        st, se = [], []
        for p in r.min_by_pair:
            if p.rule_mm <= -1e8 or (p.b == "SELF" and p.rule_mm == 0.0):
                continue
            (se if p.b == "SELF" else st).append(p)
        best = [(math.inf, ""), (math.inf, "")]
        for k, lst in ((0, st), (1, se)):
            for p in sorted(lst, key=lambda x: x.distance_mm - x.rule_mm):
                lo = p.distance_mm - p.rule_mm
                if lo - SLACK_MM >= best[k][0]:
                    break
                if p.b in ("walls", "deck"):
                    v = lo   # the walls and deck are boxes on the check hull: the twin's model value itself
                elif k == 0:
                    if p.b not in statics or p.a not in bodies:
                        v = lo
                    else:
                        v = _exact_pair(tw, *bodies[p.a], statics[p.b]) - p.rule_mm
                else:
                    if frozenset((p.a, p.b_part)) in sc.allowed:
                        continue
                    if objs is None:
                        objs = sc._objects(q, pt, wafer, precomputed=(fr, placed))
                    v = _exact_self(objs, p.a, p.b_part) - p.rule_mm
                if v < best[k][0]:
                    best[k] = (v, f"{p.a}|{p.b if k == 0 else p.b_part}")
        out.append((best[0][0], best[1][0], best[0][1], best[1][1]))
    return out


def _gap(refs, nat, gkey: str, idx: int) -> dict:
    gaps, worst = [], None
    for ref, nm in zip(refs, nat):
        for i, (g, n) in enumerate(zip(ref[gkey], [x[idx] for x in nm])):
            if math.isfinite(n) and math.isfinite(g):
                gaps.append(g - n)
                if worst is None or g - n > worst[0]:
                    worst = (g - n, ref["id"], i, g, n)
    if not gaps:
        return {"poses": 0}
    gaps.sort()
    return {"poses": len(gaps), "max_gap_mm": round(gaps[-1], 4), "p99_gap_mm": round(gaps[int(0.99 * (len(gaps) - 1))], 4),
            "share_positive": round(sum(x > 0 for x in gaps) / len(gaps), 5),
            "worst": {"gap_mm": round(worst[0], 4), "ref": worst[1], "pose_index": worst[2], "gpu_mm": worst[3],
                      "native_mm": round(worst[4], 4)},
            "subtract_mm": round(max(0.0, gaps[-1]), 4)}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("poses", type=Path)
    ap.add_argument("--json", type=Path, required=True)
    ap.add_argument("--workers", type=int, default=2)
    ap.add_argument("--poses-out", type=Path, help="per-pose GPU, reported and exact margins (gap plot, MCORE-274)")
    ap.add_argument("--reuse", type=Path, help="native margins from an earlier --poses-out on the same poses (the GPU "
                                               "side changed only, e.g. its refine margin)")
    a = ap.parse_args()
    d = json.loads(a.poses.read_text())
    refs = d["refs"]
    if a.reuse:
        old = json.loads(a.reuse.read_text())
        c = {k: i for i, k in enumerate(old["cols"])}
        it = iter(old["rows"])
        nat, ex = [], []
        nan = lambda x: math.inf if x is None else x
        for r in refs:
            rows = [next(it) for _ in r["q"]]
            nat.append([(nan(x[c["reported"]]), nan(x[c["reported_self"]])) for x in rows])
            ex.append([(nan(x[c["exact"]]), nan(x[c["exact_self"]]), x[c["pair"]], x[c["pair_self"]]) for x in rows])
    else:
        with Pool(a.workers) as pool:
            nat = pool.map(native_margins, refs, chunksize=4)
            ex = pool.map(exact_margins, refs, chunksize=4)
    sets = {"references": [i for i, r in enumerate(refs) if not r.get("random")],
            "random": [i for i, r in enumerate(refs) if r.get("random")]}

    def block(sel, src):
        rr, nn = [refs[i] for i in sel], [src[i] for i in sel]
        return {"static": dict(_gap(rr, nn, "gpu_mm", 0), gpu_classes=d["classes"]),
                "self": dict(_gap(rr, nn, "gpu_self_mm", 1), gpu_classes=d["self_classes"])}

    allx = list(range(len(refs)))
    exact = block(allx, ex)
    res = {"plane_item": "MCORE-274", "references": len(sets["references"]), "random_poses": len(sets["random"]),
           "step_deg": d["step_deg"], "gpu_refine_mm": d.get("refine_mm", 5.0),
           "static": exact["static"], "self": exact["self"],
           "exact_by_set": {k: block(v, ex) for k, v in sets.items()},
           "reported": block(allx, nat),
           "note": "gap = GPU margin - native margin at the same pose, static pairs and self pairs apart; positive "
                   "means the GPU over-states the margin. 'static'/'self' use the twin's model distances (exact, "
                   "MCORE-274); 'reported' uses the values check_pose reports (screen lower bounds where a pair "
                   "clears its rule). The gate subtracts each category's largest positive exact gap (rounded up to "
                   "0.1 mm)"}
    a.json.write_text(json.dumps(res, indent=1))
    if a.poses_out:
        rows = []
        for r, n, e in zip(refs, nat, ex):
            for i in range(len(r["q"])):
                rows.append([int(bool(r.get("random"))), r["gpu_mm"][i], r["gpu_self_mm"][i], n[i][0], n[i][1],
                             e[i][0], e[i][1], (r.get("gpu_cls") or [""] * len(r["q"]))[i], e[i][2], e[i][3]])
        a.poses_out.write_text(json.dumps({"cols": ["random", "gpu", "gpu_self", "reported", "reported_self",
                                                    "exact", "exact_self", "gpu_cls", "pair", "pair_self"],
                                           "rows": [[x if not isinstance(x, float) or math.isfinite(x) else None
                                                     for x in row] for row in rows]}))
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
