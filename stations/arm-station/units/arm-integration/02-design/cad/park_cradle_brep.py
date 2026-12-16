#!/usr/bin/env python3
"""ARM-INT park cradle (MCORE-240): the arm riser, the FRM-BAS pedestal and the park cradle are hard collision bodies
for every moving body (owner direction 2026-12-15): links 2-6 (vendor B601-DM meshes), the changer, the docking tool,
the fork and the wafer. Rules: the ICD-03 own-station clearance, 10 mm, on every path; the cradle's designed fit
(owner decision 2026-12-15, review.md item 25) on the seat, the fixed final 15 mm leg and the power-off sag: there the
designed link3 / link6 sections rest on their own TPU pads (P10 / P11) and every other pair keeps >= 1.0 mm. The
base_link / link1 mount contact is not checked.

Method: every path is sampled at <= 4 mm TCP and <= 1 deg per joint (1 mm on the final leg; the sag paths of
calcs/data/park_sag.json at <= 0.25 deg). Links: the vendor collision meshes at full resolution (no decimation;
VENDOR_MESHES), tools: the SW-ORC twin envelopes (their tessellation deviation subtracted). python-fcl gives the
distance between each moving body and each static part (tessellated at 0.05 mm, subtracted) at every sample. At the
governing sample of every path the distance is re-measured with OCC BRepExtrema between the static part's B-rep and
the moving body's triangles near the closest point (exact on the geometry we have).

Paths: the park seat (every tool state), the final leg, the power-off sag paths, the CTS-SPN hand-off as taught (F9),
every other wafer hand-off (WIO-CAS slots 1/3/5, WIO-PAL, WET-BNC, CUR-HOT, PRS chuck), the rack tool paths RCK:1-5,
the PRS dock and the move from the old park to the new pre-seat. Free transits are re-planned by SW-ORC after
PR #77 (the riser and the cradle as twin bodies) and checked there.

    python3 park_cradle_brep.py > park_cradle_brep_output.txt     # needs the SW-ORC package with twin/selfcol.py
"""
import fnmatch
import json
import math
import os
import sys
from pathlib import Path

import fcl
import numpy as np
import yaml

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[5]
sys.path.insert(0, os.environ.get("MCORE_ORC", str(ROOT / "platform/software/units/orchestrator/02-design/orc")))
sys.path.insert(0, str(ROOT / "tools"))
import render as R  # noqa: E402
from mcore_orc import kinematics as K  # noqa: E402
from mcore_orc import poses as P  # noqa: E402
from mcore_orc.twin.selfcol import link_poses_mm  # noqa: E402
from mcore_orc.twin.validator import Twin, sample_path  # noqa: E402
from OCP.BRep import BRep_Builder  # noqa: E402
from OCP.BRepBuilderAPI import BRepBuilderAPI_MakePolygon, BRepBuilderAPI_MakeFace  # noqa: E402
from OCP.BRepExtrema import BRepExtrema_DistShapeShape  # noqa: E402
from OCP.gp import gp_Pnt  # noqa: E402
from OCP.TopoDS import TopoDS_Compound  # noqa: E402

PARK_DATA = json.loads((HERE.parent / "calcs" / "data" / "park.json").read_text())
PARK = PARK_DATA["q_deg"]
PRE = PARK_DATA["preseat_deg"]
SAG = json.loads((HERE.parent / "calcs" / "data" / "park_sag.json").read_text())
OLD_PARK = [0.0, -75.0, -10.0, 70.0, 0.0, 0.0]
VIA = [-75.0, -82.0, -20.0, 40.0, -4.0, -45.0]     # old park -> new pre-seat (calcs/park_cradle.py move)
RULE, FIT = 10.0, PARK_DATA.get("floor_mm", 1.0)
VENDOR = Path(os.environ.get("VENDOR_MESHES", str(ROOT / "platform/software/units/orchestrator/02-design/calcs/.rebot_cache/Rebot_Arm_description/DM/meshes/collision")))
TESS = 0.05
MOVING_LINKS = ["link2", "link3", "link4", "link5", "link6"]
LAY = yaml.safe_load((ROOT / "00-program/layout/placements.yaml").read_text())


def placement_matrix(uid):
    e = LAY["units"][uid]
    return R.transform(e.get("position", [0, 0, 0]), e.get("rotation", [0, 0, 0]))


def static_parts():
    """riser, pedestal and cradle parts in the bench frame: (name, shape, verts, faces)"""
    out = []
    m = placement_matrix("ARM-INT")
    for p in R.read_step(HERE / "export" / "ARM-INT.step"):
        nm = p.name.split("/")[-1]
        if any(k in nm for k in ("riser tube", "riser bottom plate", "riser top plate", "park cradle")):
            out.append((nm, R.move_shape(p.shape, m)))
    for p in R.read_step(ROOT / "platform/frame-enclosure/units/base-frame/02-design/cad/export/FRM-BAS.step"):
        if p.name.split("/")[-1] == "arm_pedestal":
            out.append(("FRM-BAS arm_pedestal", R.move_shape(p.shape, placement_matrix("FRM-BAS"))))
    res = []
    for nm, sh in out:
        v, f = R.tessellate(sh, TESS)
        bv = fcl.BVHModel()
        bv.beginModel(len(v), len(f))
        bv.addSubModel(np.asarray(v, float), np.asarray(f, np.int64))
        bv.endModel()
        res.append(dict(name=nm, shape=sh, obj=fcl.CollisionObject(bv, fcl.Transform()), lo=v.min(0), hi=v.max(0)))
    return res


tw = Twin()
STATIC = static_parts()
LINKBVH = {}
import trimesh  # noqa: E402
for ln in MOVING_LINKS:
    m = trimesh.load(VENDOR / f"{ln}.STL", force="mesh")
    m.apply_scale(1000.0)
    v, f = np.asarray(m.vertices, float), np.asarray(m.faces, np.int64)
    bv = fcl.BVHModel()
    bv.beginModel(len(v), len(f))
    bv.addSubModel(v, f)
    bv.endModel()
    LINKBVH[ln] = (bv, 0.0, v, f)
# link4 without its J4 housing (calcs/park_cradle.py j4_hub(), review.md item 27): the sag rule lets the housing touch
# the link3 head as part of link3; the rest of link4 keeps the floor
_hub = np.load(HERE.parent / "calcs" / "data" / "link4_j4_housing_faces.npy")
_v, _f = LINKBVH["link4"][2], LINKBVH["link4"][3]
_rest = np.setdiff1d(np.arange(len(_f)), _hub)
_bv = fcl.BVHModel()
_bv.beginModel(len(_v), len(_rest))
_bv.addSubModel(_v, _f[_rest])
_bv.endModel()
LINKBVH["link4-rest"] = (_bv, 0.0, _v, _f[_rest])
# screening: the SW-ORC decimated link meshes (16 k faces) minus their deviation give a lower bound of the distance;
# the full-resolution mesh is measured only where that bound is within SCREEN mm of the rule
from mcore_orc.twin.selfcol import DATA as _DATA  # noqa: E402
_Z = np.load(_DATA)
COARSE = {}
for ln in MOVING_LINKS:
    _cv, _cf = _Z[f"{ln}::v"].astype(float), _Z[f"{ln}::f"].astype(np.int64)
    _b = fcl.BVHModel()
    _b.beginModel(len(_cv), len(_cf))
    _b.addSubModel(_cv, _cf)
    _b.endModel()
    COARSE[ln] = (_b, float(_Z[f"{ln}::dev"]))
SCREEN = 5.0
TOOL_NAMES = ("tool-fork", "tool-none", "tool-docking", "fork-neck", "fork-tines", "wafer")


def bodies(q, tool, wafer, hub_ok=False):
    poses = link_poses_mm(q)
    out = []
    for ln in MOVING_LINKS + (["link4-rest"] if hub_ok else []):
        bv, dev, v, f = LINKBVH[ln]
        mm = poses[ln.split("-")[0]]
        out.append((ln, fcl.CollisionObject(bv, fcl.Transform(mm[:3, :3], mm[:3, 3])), dev, v @ mm[:3, :3].T + mm[:3, 3], f))
    for body, m in tw.placed_moving(q, tool, wafer):
        if body.name in TOOL_NAMES:
            w = body.local_verts @ m[:3, :3].T + m[:3, 3]
            out.append((body.name, fcl.CollisionObject(body.geom, fcl.Transform(m[:3, :3], m[:3, 3])), body.deviation, w, None))
    return out


def is_seat_pair(body, part):
    """a seating link against its own TPU head (P08 = link3, P09 = link6): designed contact on the powered approach
    (pad faces only; the rest of that pair is the calc's own-head check) and allowed anywhere in a power-off sag
    (PM decision 2026-12-15, review.md item 26). Every other pair keeps the floor."""
    return "park cradle head" in part and part.split(" ")[4] == body


REQ = fcl.DistanceRequest(enable_nearest_points=True)


def check_samples(samples, tool, wafer, seat_ok=False, hub_ok=False):
    """worst (distance, body, part, q, nearest point on body) over the samples; seat pairs separate. hub_ok (sag
    paths): link4 is checked against the link3 head without its J4 housing ("link4-rest")"""
    worst, seat = None, None
    for q in samples:
        for bname, obj, dev, w, f in bodies(q, tool, wafer, hub_ok):
            lo, hi = w.min(0), w.max(0)
            for sp in STATIC:
                if hub_ok and ((bname == "link4") == ("park cradle head link3" in sp["name"])):
                    continue          # link4 vs the link3 head -> link4-rest; link4-rest only vs the link3 head
                gap = np.linalg.norm(np.maximum(np.maximum(sp["lo"] - hi, lo - sp["hi"]), 0))
                if gap > 60:
                    continue
                if bname in COARSE and not seat_ok:
                    cb, cdev = COARSE[bname]
                    co = fcl.CollisionObject(cb, obj.getTransform())
                    dc = fcl.distance(co, sp["obj"], fcl.DistanceRequest(), fcl.DistanceResult()) - cdev - TESS
                    if dc >= SCREEN_RULE[0] + SCREEN:
                        # proven clear of the rule: keep the conservative bound, skip the full mesh
                        if worst is None or dc < worst[0]:
                            worst = (dc, bname + " (decimated bound)", sp["name"], list(q), None)
                        continue
                r = fcl.DistanceResult()
                d = fcl.distance(obj, sp["obj"], REQ, r) - dev - TESS
                rec = (d, bname, sp["name"], list(q), np.array(r.nearest_points[0]))
                if seat_ok and is_seat_pair(bname, sp["name"]):
                    if seat is None or d < seat[0]:
                        seat = rec
                    continue
                if worst is None or d < worst[0]:
                    worst = rec
    return worst, seat


def brep_confirm(rec, tool, wafer):
    """BRepExtrema between the static part and the moving body's triangles within 25 mm of the fcl nearest point."""
    d0, bname, part, q, near = rec
    if near is None:
        return None                     # a decimated-mesh lower bound, already >= rule + SCREEN
    for b, obj, dev, w, f in bodies(q, tool, wafer, hub_ok=(bname == "link4-rest")):
        if b != bname:
            continue
        if f is None:
            import trimesh
            h = trimesh.convex.convex_hull(w)
            w, f = np.asarray(h.vertices), np.asarray(h.faces)
        sel = np.where(np.linalg.norm(w[f].mean(1) - near, axis=1) < 25.0)[0]
        if len(sel) == 0:
            return None
        bld, comp = BRep_Builder(), TopoDS_Compound()
        bld.MakeCompound(comp)
        for t in f[sel]:
            poly = BRepBuilderAPI_MakePolygon(*[gp_Pnt(*map(float, w[i])) for i in t], True)
            fc = BRepBuilderAPI_MakeFace(poly.Wire(), True)
            if fc.IsDone():
                bld.Add(comp, fc.Face())
        sh = next(s["shape"] for s in STATIC if s["name"] == part)
        ds = BRepExtrema_DistShapeShape(comp, sh)
        ds.Perform()
        return ds.Value() - dev
    return None


ROWS = []


SCREEN_RULE = [RULE]


def report(label, samples, tool, wafer, seat_ok=False, rule=RULE, hub_ok=False):
    SCREEN_RULE[0] = rule
    worst, seat = check_samples(samples, tool, wafer, seat_ok, hub_ok)
    if worst is None:
        print(f"  {label:58s} > 60 mm from every riser / cradle part (AABB)")
        return 1e9
    exact = brep_confirm(worst, tool, wafer)
    ok = min(worst[0], exact if exact is not None else 1e9) >= rule
    print(f"  {label:58s} {worst[0]:7.2f} mm fcl, {('-' if exact is None else f'{exact:7.2f}')} mm BRep  "
          f"{worst[1]} -> {worst[2]}  {'meets' if ok else 'BELOW'} {rule:g}  ({len(samples)} samples)", flush=True)
    ROWS.append(dict(path=label, fcl=round(worst[0], 2), brep=None if exact is None else round(exact, 2),
                     pair=f"{worst[1]} -> {worst[2]}", rule=rule, ok=bool(ok)))
    if seat is not None:
        print(f"  {'':58s} seat: {seat[1]} on {seat[2]} {seat[0]:.2f} mm (designed contact)")
    return min(worst[0], exact if exact is not None else 1e9)


FORK = {"fork": "FLANGE", "scribe": "RCK:1", "probe": "RCK:2", "dispense": "RCK:3", "nozzle": "RCK:4"}
print("ARM-INT riser, pedestal and park cradle vs every moving body (rule 10 mm, ICD-03 own station; owner 2026-12-15)")
print(f"  static parts: {', '.join(s['name'] for s in STATIC)}")
allmin = []
fitmin = [1e9]
ONLY = set(os.environ.get("BREP_ONLY", "fit,move,handoff,tool").split(","))   # resume a long run by section
HANDOFFS = os.environ.get("BREP_HANDOFFS")                                      # e.g. "WIO-CAS:pick,PRS-CHK"
print(f"\nPark seat, fixed final leg and power-off sag (>= {FIT} mm for every pair but a seating link on its own head)")
for t, w in ((("fork", False), ("fork", True), ("none", False), ("docking", False)) if "fit" in ONLY else ()):
    fitmin.append(report(f"park seated, tool {t}{' + wafer' if w else ''}", [PARK], t, w, seat_ok=True, rule=FIT))
    fitmin.append(report(f"final leg pre-seat -> seat, tool {t}{' + wafer' if w else ''}",
                         sample_path([PRE, PARK], t, 1.0), t, w, seat_ok=True, rule=FIT))
for sg in (SAG if "fit" in ONLY else []):
    fitmin.append(report(f"sag {sg['metric']} from {sg['from_mm']:.0f} mm, tool {sg['tool']}", sg["path"],
                         sg["tool"], sg["wafer"], seat_ok=True, rule=FIT, hub_ok=True))
print(f"  -> smallest designed-fit clearance {min(fitmin):.2f} mm ({'meets' if min(fitmin) >= FIT else 'BELOW'} {FIT})")
print("\nMove from the old park to the new pre-seat (10 mm rule)")
for t, w in ((("fork", False), ("none", False), ("docking", False)) if "move" in ONLY else ()):
    allmin.append(report(f"old park -> pre-seat (via {VIA}), tool {t}", sample_path([OLD_PARK, VIA, PRE], t, 4.0), t, w))
print("\nWafer hand-offs (fork; lids open as at the hand-off)")
LID = {"CTS-SPN": ("CTS-SPN.lid",), "WET-BNC": ("WET-BNC.lid", "WET-EXH.shutter"), "CUR-HOT": ("CUR-HOT.lid",)}
for st in (("CTS-SPN", "WET-BNC", "CUR-HOT", "WIO-PAL", "WIO-CAS", "PRS-CHK") if "handoff" in ONLY else ()):
    for kind in ("place", "pick"):
        if HANDOFFS and not ({st, f"{st}:{kind}"} & set(HANDOFFS.split(","))):
            continue
        for s in ([1, 3, 5] if st == "WIO-CAS" else [None]):
            pl = P.wafer_path(st, kind, s)
            if not pl.ok:
                print(f"  {kind} {st}: no IK")
                continue
            samples, prev = [], None
            for seg in pl.segments:
                samples += [(q, seg.wafer) for q in sample_path(([prev] if prev else []) + seg.q, "fork", 4.0)]
                prev = seg.q[-1]
            dmin = 1e9
            for wf in (False, True):
                qs = [q for q, w in samples if w == wf]
                if qs:
                    dmin = min(dmin, report(f"{kind} {st}{f' slot {s}' if s else ''} (wafer {'on' if wf else 'off'})", qs, "fork", wf))
            allmin.append(dmin)
print("\nTool paths (docking tool on the flange; the fork path with the fork)")
for where in (("RCK:1", "RCK:2", "RCK:3", "RCK:4", "PRS-DCK") if "tool" in ONLY else ()):
    pl = P.tool_path(where, "couple")
    qs = sample_path(pl.all_q(), "docking", 4.0) if pl.ok else []
    allmin.append(report(f"{where} couple / release (docking tool)", qs, "docking", False) if qs else 1e9)
pl = P.tool_path("RCK:5", "release")
if "tool" in ONLY:
    allmin.append(report("RCK:5 fork place / pick", sample_path(pl.all_q(), "fork", 4.0), "fork", False) if pl.ok else 1e9)
print(f"\nSmallest clearance over every other path: {min(allmin):.2f} mm ({'meets' if min(allmin) >= RULE else 'BELOW'} the 10 mm rule; "
      "CTS-SPN is F9, refused on the real cell)")
out_j = HERE.parent / "calcs" / "data" / "park_brep.json"
prev = json.loads(out_j.read_text()) if (out_j.exists() and os.environ.get("BREP_APPEND")) else []
out_j.write_text(json.dumps(prev + ROWS, indent=1))
