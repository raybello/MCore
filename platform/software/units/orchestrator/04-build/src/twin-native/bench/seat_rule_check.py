"""Re-check every station hand-off under the closed seat-contact rule (MCORE-266, ADR-0025).

Plane: [MCORE-266](https://plane.raybello.com/voltpak/browse/MCORE-266/) (SW-ORC)

Coordinator 2026-12-21: the fork (neck, tines) is excused against seat faces only in its designed cradle (ARM-RCK slot
5); the wafer on its pins and guides keeps the excuse; the fork against any other seat part is rule 0. Then the fork
against seat parts needs rule 0 + 0.5 mm + the slow-zone D (the hand-off runs in the slow zone).

Per station (``poses.wafer_path`` place and pick; WIO-CAS slots 1 and 5), for the teach on ``main`` (no ``TEACH``) and
the teach on this branch (``poses.TEACH``):

- base rules (``Cell._validate_plan`` outside plan mode): every violation, the fork-to-station ones named;
- the closest fork-to-own-station distance over the plan (the in-channel / in-seat clearance) and the part, against
  the need ``0 + 0.5 + D_slow`` from the clearance table (fork-tines and fork-neck);
- for a shortfall, how much wider the channel must be: ``2 x shortfall`` if the fork is centred, else the shortfall
  on the tight side (the report gives the shortfall; the side is the part named).

    PYTHONPATH=<native build>:<orc> python bench/seat_rule_check.py --json bench/seat_rule_check.json --md bench/seat_rule_check.md
"""
from __future__ import annotations

import argparse
import asyncio
import json
import sys
from pathlib import Path

ORCH = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ORCH / "02-design" / "orc"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from reteach import STATIONS, plans_of  # noqa: E402

FORK_BODIES = ("fork-tines", "fork-neck")
_SUB = {}


def _seat_sub(tw, sb):
    """fcl model of a static's faces the fork may NOT touch (all but fork_seat_faces), with the part per face."""
    import fcl
    import numpy as np
    from mcore_orc.twin.validator import fork_seat_faces
    if sb.key not in _SUB:
        keep = ~fork_seat_faces(sb)
        f = np.asarray(sb.faces)[keep]
        m = fcl.BVHModel()
        m.beginModel(len(sb.verts), len(f))
        m.addSubModel(np.asarray(sb.verts, float), np.asarray(f, np.int32))
        m.endModel()
        parts = [p for p, k in zip(sb.part_of_face, keep) if k]
        _SUB[sb.key] = (m, parts)
    return _SUB[sb.key]


def fork_seat_clearance(tw, plan, own):
    """The closest fork (neck, tines) to its own station's statics over the plan, the fork-seat faces left out (the
    PRS-CHK wafer stand-in: the paddle under its wafer), deviations subtracted; negative = penetration depth unknown
    (reported as the fcl distance, <= 0)."""
    import fcl
    import numpy as np
    from mcore_orc.twin.validator import _rot, sample_path
    best = None
    statics = [sb for sb in tw.static if (sb.station == own or sb.unit == own) and sb.key not in tw.absent
               and sb.unit not in tw.absent]
    for seg in plan.segments:
        for q in sample_path(seg.q, "fork"):
            for body, m in tw.placed_moving(q, "fork", seg.wafer):
                if body.name not in FORK_BODIES:
                    continue
                g = body.fine if body.fine is not None else body.geom
                o = fcl.CollisionObject(g, _rot(m[:3, :3], m[:3, 3]))
                for sb in statics:
                    sub, parts = _seat_sub(tw, sb)
                    pose = sb.pose if sb.pose is not None else np.eye(4)
                    so = fcl.CollisionObject(sub, _rot(pose[:3, :3], pose[:3, 3]))
                    res = fcl.DistanceResult()
                    d = float(fcl.distance(o, so, fcl.DistanceRequest(enable_nearest_points=True), res))
                    d -= sb.deviation + body.deviation
                    if best is None or d < best["d"]:
                        best = {"d": round(d, 3), "a": body.name, "b": sb.key,
                                "part": parts[res.b2] if 0 <= res.b2 < len(parts) else "", "segment": seg.label}
    return best


def station_rows(cell, P, st, lids, need):
    tw = cell.twin
    out = []
    for plan in plans_of(P, st):
        if not plan.ok:
            out.append({"plan": plan.name, "error": plan.error})
            continue
        cell._motion_cache = {}
        base = Cell._validate_plan(cell, plan, lids, tool="fork")
        viol = [{"a": v.a, "b": v.b, "part": v.b_part, "distance_mm": v.distance_mm, "rule_mm": v.rule_mm,
                 "status": v.status} for v in base.violations]
        # closest fork-to-own-station distance over the plan's segments (seat mode, base rules)
        own = P.twin_station(plan.station)
        for st_, k in LIDS_.items():
            tw.set_articulation(k, lids.get(st_, 0.0))
        tw.set_articulation("WET-EXH.shutter", lids.get("WET-EXH.shutter", 0.0))
        closest = fork_seat_clearance(tw, plan, own)
        row = {"plan": plan.name, "base_ok": base.ok, "violations": viol}
        if closest:
            n = need[closest["a"]]
            row.update({"closest_mm": closest["d"], "body": closest["a"], "static": closest["b"],
                        "part": closest["part"], "segment": closest["segment"], "need_mm": round(n, 3),
                        "shortfall_mm": round(max(0.0, n - closest["d"]), 3)})
        out.append(row)
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--json", type=Path, required=True)
    ap.add_argument("--md", type=Path)
    a = ap.parse_args()
    from mcore_orc import poses as P
    from mcore_orc.cell import LIDS
    global LIDS_
    LIDS_ = LIDS
    from mcore_orc.cli import SIM_EXCLUSIONS
    from mcore_orc.paths import import_iob_sim
    from mcore_orc.twin.validator import Twin
    global Cell
    from mcore_orc.cell import Cell
    import_iob_sim()
    cell = asyncio.run(Cell.simulated(twin=Twin(exclusions=SIM_EXCLUSIONS)))
    tw = cell.twin
    tab = tw.plan_clearance()
    assert tab is not None, "no clearance table"
    tw.plan_slow_zone = True
    need = {b: 0.0 + float(tab["base_mm"]) + tw.tracking_margin_mm(b) for b in FORK_BODIES}
    tw.plan_slow_zone = False
    lids = {s_: 1.0 for s_ in LIDS}
    lids["WET-EXH.shutter"] = 1.0
    branch_teach = {k: dict(v) for k, v in P.TEACH.items()}
    res = {"need_mm": need, "stations": {}}
    for st in STATIONS:
        res["stations"][st] = {}
        for variant, teach in (("main", None), ("branch", branch_teach.get(st))):
            P.TEACH.pop(st, None)
            if teach:
                P.TEACH[st] = teach
            res["stations"][st][variant] = station_rows(cell, P, st, lids, need)
            print(st, variant, json.dumps(res["stations"][st][variant])[:400], flush=True)
        P.TEACH.pop(st, None)
        if st in branch_teach:
            P.TEACH[st] = branch_teach[st]
    a.json.write_text(json.dumps(res, indent=1))
    if a.md:
        L = ["# Station hand-offs under the closed seat-contact rule (MCORE-266, ADR-0025)", "",
             "Generated by `bench/seat_rule_check.py`. Fork against a seat part other than its RCK slot-5 cradle: rule 0;",
             f"need = 0 + {tab['base_mm']} + D_slow: fork-tines {need['fork-tines']:.2f} mm, "
             f"fork-neck {need['fork-neck']:.2f} mm.", "",
             "| station | teach | plan | base rules | fork-to-station closest (mm) | part | need | shortfall |",
             "|---|---|---|---|---|---|---|---|"]
        for st, vs in res["stations"].items():
            for variant, rows in vs.items():
                for r in rows:
                    if "error" in r:
                        L.append(f"| {st} | {variant} | {r['plan']} | no plan: {r['error']} | | | | |")
                        continue
                    red = [v for v in r["violations"] if v["status"] == "red"]
                    b = "ok" if r["base_ok"] else "; ".join(
                        f"{v['a']}-{v['b']} {v['part']} {v['distance_mm']} ({v['status']})" for v in r["violations"][:3])
                    L.append(f"| {st} | {variant} | {r['plan']} | {b} | {r.get('closest_mm', '')} ({r.get('body', '')}) | "
                             f"{r.get('part', '')} | {r.get('need_mm', '')} | {r.get('shortfall_mm', '')} |")
        a.md.write_text("\n".join(L) + "\n")


if __name__ == "__main__":
    main()
