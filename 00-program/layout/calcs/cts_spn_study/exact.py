"""Exact geometry on the governing cases (the pair that limits each candidate's CTS hand-off).

For a layout (layouts.json), a hand-off and a pair (moving body, unit, part pattern): sweep the path at 4 mm / 1 deg on
the strict twin, find the sample where that pair is closest, then measure it again with OpenCascade
BRepExtrema_DistShapeShape between the unit's STEP B-rep part (placed as placements.yaml, then the layout move) and
the twin's moving body built as a solid from its mesh (the same body the twin checks: link convex hull grown by the
voxel radius, changer / neck / tines / wafer prism). Where they touch, BRepAlgoAPI_Common gives the overlap volume.
Arm self pairs have no B-rep (vendor meshes): reported as the twin's fcl distance on the vendor meshes.

    python exact.py <layout> <station> <kind> <body> <unit> <part-pattern> [...]  (groups of 6 after the layout name
    are separated by '--'); writes out/exact_<layout>.json
"""
import fnmatch
import json
import sys
import time
from pathlib import Path

import numpy as np
import yaml

import candidates as C
import lib
from mcore_orc import paths
from mcore_orc.twin.geometry import frame_matrix, transform
from mcore_orc.twin.validator import sample_path

sys.path.insert(0, str(paths.repo_root() / "tools"))
import render as R  # noqa: E402

_STEP: dict = {}


def unit_step(unit: str):
    if unit in _STEP:
        return _STEP[unit]
    root = paths.repo_root()
    lay = yaml.safe_load(paths.placements().read_text())
    e = lay["units"][unit]
    reg = {u["id"]: u["path"] for u in yaml.safe_load(paths.units_registry().read_text())["units"]}
    p = root / e["step"] if "step" in e else root / reg[unit] / "02-design" / "cad" / "export" / f"{unit}.step"
    m = frame_matrix(e.get("frame"), lay.get("frames") or {}) @ transform(e.get("position", [0, 0, 0]), e.get("rotation", [0, 0, 0]))
    parts = R.read_step(p) if p.exists() else []
    _STEP[unit] = (parts, m)
    return _STEP[unit]


def station_shapes(unit, pattern, m_layout, art=None):
    parts, m = unit_step(unit)
    sel = [pt for pt in parts if fnmatch.fnmatch(pt.name.split("/")[-1], pattern) or fnmatch.fnmatch(pt.name, pattern)]
    M = m_layout @ m
    if art is not None:
        M = art @ M
    return [R.move_shape(pt.shape, M) for pt in sel], [pt.name for pt in sel]


def worst_sample(tw, pl, st, body, unit, pattern):
    own = lib.P.twin_station(st)
    tw.sync_tools(lib.TOOLS)
    lids = lib.LIDS.get(st, {})
    for k in tw.articulation_values:
        tw.set_articulation(k, lids.get(k, 0.0))
    best, prev = None, None
    for seg in pl.segments:
        for q in sample_path(([prev] if prev else []) + seg.q, "fork", 4.0):
            r = tw.check_pose(q, "fork", seg.wafer, own, "seat")
            for p in r.min_by_pair:
                if p.a == body and p.b.split("|")[0] == unit and fnmatch.fnmatch(p.b_part, pattern):
                    if best is None or p.distance_mm < best[0]:
                        best = (p.distance_mm, q, seg.wafer, p.b, p.b_part)
        prev = seg.q[-1]
    return best


def main():
    name = sys.argv[1]
    base = name
    groups, cur = [], []
    for a in sys.argv[2:] + ["--"]:
        if a == "--":
            if cur:
                groups.append(cur)
            cur = []
        else:
            cur.append(a)
    lay = C.LAYOUTS[base]
    import os
    if os.environ.get("LID_STROKE"):
        lib.LIDS["CTS-SPN"] = {"CTS-SPN.lid": float(os.environ["LID_STROKE"]) / 55.0}
        name = f"{name}_lid{os.environ['LID_STROKE']}"
    tw = C.build(lay)
    out = []
    for st, kind, body, unit, pattern in groups:
        t = time.time()
        r = lib.eval_station(tw, st, kind, None)
        pl = r["plan"]
        best = worst_sample(tw, pl, st, body, unit, pattern)
        if best is None:
            out.append(dict(station=st, kind=kind, body=body, unit=unit, part=pattern, error="pair not near"))
            continue
        d_twin, q, wafer, key, part = best
        rec = dict(station=st, kind=kind, body=body, unit=unit, part=part, q=[round(v, 2) for v in q], d_twin=d_twin)
        # station side: STEP B-rep, moved like the twin (unit move from the layout, lid articulation)
        m_lay = lib.StudyTwin.unit_tf.get(unit, np.eye(4))
        art = None
        sb = next(s for s in tw.static if s.key == key)
        if sb.articulation in tw.articulation_values:
            art = tw.articulation_matrix(sb.articulation, tw.articulation_values[sb.articulation], sb)
        shapes, names = station_shapes(unit, part, m_lay, art)
        if not shapes:   # envelope-only unit (no STEP): the twin's own box is exact
            rec.update(d_exact=d_twin, method="envelope box (no CAD): twin value is exact for a box")
            out.append(rec); print(json.dumps(rec), flush=True); continue
        # moving side: the twin body as a solid
        mb = [(b, m) for b, m in tw.placed_moving(q, "fork", wafer) if b.name == body][0]
        b, m = mb
        import trimesh
        h = trimesh.convex.convex_hull(b.local_verts) if b.kind != "wafer" else None
        v, f = (np.asarray(h.vertices), np.asarray(h.faces)) if h is not None else (b.local_verts, b.local_faces)
        v = v @ m[:3, :3].T + m[:3, 3]
        sys.path.insert(0, str(paths.repo_root() / "platform/software/units/orchestrator/02-design/calcs"))
        import twin_benchmark as TB
        if body == "fork-neck":   # the neck is a union of spheres: exact spheres, not their hull
            from OCP.BRepPrimAPI import BRepPrimAPI_MakeSphere
            from OCP.gp import gp_Pnt
            from mcore_orc import kinematics as K
            fk = K.tool_model("fork")
            solids = []
            for p_, rr in zip(fk.pts[24:] * 1000.0, np.asarray(fk.rad)[24:]):
                c = m[:3, :3] @ np.asarray(p_, float) + m[:3, 3]
                solids.append(BRepPrimAPI_MakeSphere(gp_Pnt(*c), float(rr) * 1000.0).Shape())
            rec["method_note"] = "neck: exact spheres (ARM-INT allocation points and radii)"
        else:
            solids = [TB.mesh_solid(v, f)]
        d, dt = TB.brep_dist(solids, shapes)
        solid = solids[0]
        rec.update(d_exact=round(float(d), 2), method="BRepExtrema: STEP part vs the twin body as a solid", ms=round(dt * 1000))
        if d <= 1e-6:
            rec["overlap_mm3"] = round(TB.common_volume([solid], shapes), 1)
        rec["s"] = round(time.time() - t, 1)
        out.append(rec)
        print(json.dumps(rec), flush=True)
    path = lib.OUT / f"exact_{name}.json"
    old = json.loads(path.read_text()) if path.exists() else []
    json.dump(old + out, open(path, "w"), indent=1)


if __name__ == "__main__":
    main()
