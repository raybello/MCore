"""Exact-geometry check of the three hand-offs re-taught for the real ARM-WEE fork (MCORE-38): the twin excuses
fork contact with a station's seat parts (twin.yaml seat_parts), so this script measures the fork bodies (the ARM-WEE
fork mesh, the ICD-03 tine boxes, the wafer) against the named parts directly, without any excuse, every 1 mm of TCP
travel: CUR-HOT M02 hotplate and C01 heaters; WET-BNC/WET-EXH shutter; WIO-CAS slot 1 pick to the closed CUR-HOT
lid. Writes out/seat_parts_E.json.   ./run.sh seat_parts_check.py"""
import fnmatch
import json

import fcl
import numpy as np

import lib
from mcore_orc import kinematics as K
from mcore_orc.twin.validator import _bvh, _rot, sample_path

CASES = [("CUR-HOT", None, "CUR-HOT", ["M02 hotplate"]), ("CUR-HOT", None, "CUR-HOT", ["C01 cartridge heater*"]),
         ("CUR-HOT", None, "CUR-HOT", ["M06 PEEK edge guide*"]),
         ("WET-BNC", None, "WET-EXH|WET-EXH.shutter", ["*shutter*"]), ("WIO-CAS", 1, "CUR-HOT|CUR-HOT.lid", ["*"])]


def sub(sb, pats):
    idx = [i for i, n in enumerate(sb.part_of_face) if any(fnmatch.fnmatch(n, p) for p in pats)]
    f = sb.faces[idx]
    return _bvh(sb.verts, f)


if __name__ == "__main__":
    tw = lib.make_twin()
    out = {}
    for st, slot, key, pats in CASES:
        for kind in ("place", "pick"):
            pl = lib.plans(st, kind, slot, [lib.SEEDS0[st]])[0]
            tw.sync_tools(lib.TOOLS)
            for k in tw.articulation_values:
                tw.set_articulation(k, lib.LIDS.get(st, {}).get(k, 0.0))
            sb = next(s for s in tw.static if s.key == key)
            g = fcl.CollisionObject(sub(sb, pats), sb.obj.getTransform())
            best = {}
            for seg in pl.segments:
                for q in sample_path(seg.q, "fork", 1.0):
                    for body, m in tw.placed_moving(q, "fork", seg.wafer):
                        if body.kind == "link":
                            continue
                        d = fcl.distance(fcl.CollisionObject(body.geom, _rot(m[:3, :3], m[:3, 3])), g,
                                         fcl.DistanceRequest(), fcl.DistanceResult()) - body.deviation - sb.deviation
                        if body.name not in best or d < best[body.name][0]:
                            best[body.name] = (round(float(d), 2), seg.label)
            k = f"{kind} {st}{' ' + str(slot) if slot else ''} -> {key.split('|')[-1]} {pats[0]}"
            out[k] = best
            print(k, {b: v[0] for b, v in best.items()}, flush=True)
    json.dump(out, open(lib.OUT / "seat_parts_E.json", "w"), indent=1)
