#!/usr/bin/env python3
"""REV A RECORD (PR #65). 04-build/jlcpcb/DCK-BAR.step is now rev B; to reproduce these outputs check out the rev A
STEP from commit 791df55. The rev B check is side_slide_scene.py.

PRS-DCK docking-scene verification: the scribe tool (PRS-T1S) carried by the ARM-ATC master into and out of the
dock, against every PRS body near the dock. Built from the merged CAD only (main), in the dock frame Fz
(ICD-08 8.1 X/Y: origin on the optical axis, +Y away from the operator; z above the focal plane H_w = 240).

    /Users/raybello/.venvs/mcore-cad/bin/python dock_scene.py            # checks -> dock_scene_output.txt + json
    /Users/raybello/.venvs/mcore-cad/bin/python dock_scene.py --gifs     # also the GIFs in ../img/

Bodies (all merged STEPs; nothing in them is changed):
  PRS-MFR   02-design/cad/step/PRS-MFR_assembly_h272p5.step (PRS frame: z - 240)
  PRS-OPT   02-design/cad/prs_opt_assembly.step (Fz); the body group (OPT-BODY, OPT-BSI, objective, tube, camera, LED)
            moves on the 30 mm coarse-focus slide (design.md R05: nominal focus = mid-slide, +/-15 mm); OPT-BP is fixed
  PRS-DCK   04-build/jlcpcb/DCK-BAR.step (the order STEP: posts and M2 holes as design.md 2, see MCORE-190) +
            02-design/cad/PRS-DCK_assembly.step without DCK-BAR and the ref_* copies
  PRS-T1S   02-design/cad/PRS-T1S_assembly.step without its Ø60 tool plate at C (superseded by ICD-02 2.10)
  ARM-ATC   02-design/cad/export/ARM-ATC.step: ATC-TP at Fz (0, -120), top at z 49.5 (ICD-02 2.10), Fm axes = Fz axes
            (slot 1 / +Y_m points from the plate toward C, ARM-ATC design 4); the master is the same export, LOCKED
  PRS-FST / PRS-CHK / PRS-CXY at their placements.yaml positions lowered by the 3 mm Z retract (wafer top at z -3)
Modelled here (not merged anywhere): the T1S adapter bracket from the ball plate to the ATC-TP (ICD-02 2.10 says
"PRS-T1S gets an adapter bracket", no CAD exists). It is the smallest bracket that respects the ATC-TP keep-out
(Ø49 to 7 mm below T, ARM-ATC R14) and passes between the front lead-in posts: hub Ø20 under the TP + strap 10 mm
wide, z 41.5-45.46, from the hub to the ball-plate front face.

Sequence (ARM-ATC design 5 / atc_arm_check.py D and PRS-DCK R15, in tool coordinates):
  dock:   approach +Y at lift 30 (reverse of the retreat) -> vertical descent 30 -> 0 (lead-in posts act in the last
          5 mm, latched <= 2 mm/s in the last 2 mm) -> SEATED -> unlatch -> master up 20 (empty)
  undock: master down 20 -> couple -> 3 deg rock about the ball 2-3 line (ball 1 lifts) -> lift 5 tilted -> level
          -> lift to 30 -> retreat -Y 100 at lift 30
Every moving body is checked against every static body at <= 1 mm steps (rock 0.25 deg steps: <= 0.7 mm at the
farthest point): interference volume (OpenCascade common) and minimum distance (BRepExtrema) for pairs whose
bounding boxes come within 5 mm. Swept checks (prism of every tool part along the motion) give the exact lift limits.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[5]
sys.path.insert(0, str(REPO / "tools"))
import render as R  # noqa: E402

from OCP.Bnd import Bnd_Box  # noqa: E402
from OCP.BRepAlgoAPI import BRepAlgoAPI_Common  # noqa: E402
from OCP.BRepBndLib import BRepBndLib  # noqa: E402
from OCP.BRepExtrema import BRepExtrema_DistShapeShape  # noqa: E402
from OCP.BRepGProp import BRepGProp  # noqa: E402
from OCP.BRepPrimAPI import BRepPrimAPI_MakePrism  # noqa: E402
from OCP.GProp import GProp_GProps  # noqa: E402
from OCP.gp import gp_Vec  # noqa: E402

PRS = REPO / "stations/precision-station/units"
ATC = REPO / "stations/arm-station/units/tool-changer"
H_W = 240.0
Z_RETRACT = 3.0                 # fine-stage Z retract during tool changes (ICD-02 2.3: tools clear the wafer by >= 3 mm)
NEAR = 5.0                      # orange below this clearance (mm)
ROI = ((-160, 160), (-220, 80), (-30, 260))   # static bodies outside this Fz box are not loaded

C = np.array([0.0, -60.0])
T_PLATE = np.array([0.0, -120.0, 49.5])       # ICD-02 2.10: ATC-TP centre Fz (0, -120), plate top H_w + 49.5
PIVOT = np.array([0.0, -50.0, 40.0])          # ball 2-3 line (balls at (+-17.32, -50, 40)), axis along X


# ----------------------------------------------------------------------------- geometry helpers
def bbox(shape):
    b = Bnd_Box()
    BRepBndLib.Add_s(shape, b)
    return np.array(b.Get()).reshape(2, 3)


def bbox_gap(a, b):
    d = np.maximum(0, np.maximum(a[0] - b[1], b[0] - a[1]))
    return float(np.linalg.norm(d))


def volume(shape):
    g = GProp_GProps()
    BRepGProp.VolumeProperties_s(shape, g)
    return abs(g.Mass())


def common(a, b):
    c = BRepAlgoAPI_Common(a, b)
    s = c.Shape()
    v = volume(s)
    loc = bbox(s) if v > 1e-6 else None
    return v, loc


def dist(a, b):
    d = BRepExtrema_DistShapeShape(a, b)
    d.Perform()
    if not d.IsDone():
        return None, None
    p1, p2 = d.PointOnShape1(1), d.PointOnShape2(1)
    return d.Value(), ((p1.X() + p2.X()) / 2, (p1.Y() + p2.Y()) / 2, (p1.Z() + p2.Z()) / 2)


def rot_x(deg, pivot):
    m = R.transform((0, 0, 0), (deg, 0, 0))
    return R.transform(pivot) @ m @ R.transform(-np.asarray(pivot))


class Body:
    def __init__(self, unit, name, shape, colour=None):
        self.unit, self.name, self.shape, self.colour = unit, name, shape, colour
        self.bb = bbox(shape)

    @property
    def key(self):
        return f"{self.unit}/{self.name}"

    def moved(self, m):
        return Body(self.unit, self.name, R.move_shape(self.shape, m), self.colour)


def load(unit, path, m=None, exclude=(), only=None, roi=True):
    out = []
    for p in R.read_step(path):
        if any(p.name.startswith(e) for e in exclude):
            continue
        if only and not any(p.name.startswith(o) for o in only):
            continue
        s = p.shape if m is None else R.move_shape(p.shape, m)
        b = Body(unit, p.name, s, p.colour)
        if roi:
            lo, hi = b.bb
            if any(hi[i] < ROI[i][0] or lo[i] > ROI[i][1] for i in range(3)):
                continue
        out.append(b)
    return out


def bracket():
    import cadquery as cq
    hub = cq.Workplane("XY").workplane(offset=41.5).center(0, -120).circle(10).extrude(45.2 - 41.5)
    strap = cq.Workplane("XY").box(10, 120 - 88, 45.46 - 41.5, centered=False).translate((-5, -120, 41.5))
    return hub.union(strap).val().wrapped


# ----------------------------------------------------------------------------- scene
def build_scene():
    Tz = lambda dz: R.transform((0, 0, dz))  # noqa: E731
    static = []
    static += load("PRS-MFR", PRS / "metrology-frame/02-design/cad/step/PRS-MFR_assembly_h272p5.step", Tz(-H_W))
    static += load("PRS-CXY", PRS / "coarse-xy-stage/02-design/cad/step/cxy_assembly.step", Tz(-H_W))
    static += load("PRS-FST", PRS / "fine-stage/02-design/cad/PRS-FST_mcore-parts_assembly.step", Tz(188.86 - H_W - Z_RETRACT))
    static += load("PRS-CHK", PRS / "vacuum-chuck/02-design/cad/PRS-CHK_assembly.step", Tz(227.4 - H_W - Z_RETRACT),
                   exclude=("FST-",))
    dck = load("PRS-DCK", PRS / "tool-dock/02-design/cad/PRS-DCK_assembly.step", exclude=("ref_", "DCK-BAR"))
    dck += load("PRS-DCK", PRS / "tool-dock/04-build/jlcpcb/DCK-BAR.step")
    static += dck
    opt = load("PRS-OPT", PRS / "microscope/02-design/cad/prs_opt_assembly.step", exclude=("wafer",))
    opt_fixed = [b for b in opt if b.name.startswith("OPT-BP")]
    opt_slide = [b for b in opt if not b.name.startswith("OPT-BP")]
    static += opt_fixed
    tool = load("PRS-T1S", PRS / "tool-scribe/02-design/cad/PRS-T1S_assembly.step", exclude=("ICD-04",), roi=False)
    atc = load("ARM-ATC", ATC / "02-design/cad/export/ARM-ATC.step", R.transform(tuple(T_PLATE)), roi=False)
    tool += [b for b in atc if b.name.startswith("ATC-TP")]
    tool.append(Body("PRS-T1S", "adapter bracket (modelled, ICD-02 2.10)", bracket(), (0.55, 0.6, 0.65)))
    master = [b for b in atc if not b.name.startswith("ATC-TP")]
    return static, opt_slide, tool, master


# ----------------------------------------------------------------------------- pair checks
def check(moving, static, skip=()):
    """All pairs within NEAR: list of dicts (moving, static, clearance, interference volume, location)."""
    res = []
    for a in moving:
        for b in static:
            if (a.unit, b.unit) in skip:
                continue
            g = bbox_gap(a.bb, b.bb)
            if g > NEAR:
                continue
            v, loc = (common(a.shape, b.shape) if g == 0 else (0.0, None))
            if v > 1e-3:
                res.append(dict(m=a.key, s=b.key, clr=0.0, vol=v, at=[round(float(x), 1) for x in loc.mean(0)]))
                continue
            d, at = dist(a.shape, b.shape)
            if d is not None and d < NEAR:
                res.append(dict(m=a.key, s=b.key, clr=d, vol=0.0, at=[round(float(x), 1) for x in at]))
    return res


def is_intended(r, seated):
    """Seated contacts that the design intends: balls on the vee pins (point contacts), spring-pin compression."""
    if not seated:
        return False
    if r["m"].startswith("PRS-T1S/ball") and r["s"] == "PRS-DCK/pins":
        return r["vol"] < 0.05
    # 12-pin compression (0.70 mm) is intended only against the tool's pad PCB at rel (-18, -3); the merged T1S STEP
    # still has its pad at rel (0, -20) (MCORE-115 not done), so T1S-BPL x conn12 is reported as an interference
    return False


# ----------------------------------------------------------------------------- the sequence
def sequence(retreat=100.0, lift=30.0, approach_lift=30.0):
    """Steps: (segment, tool matrix or None, master matrix, label). Master matrix in Fz (export already at T)."""
    I = np.eye(4)
    steps = []
    # dock
    for y in np.arange(-retreat, 0.0 + 1e-9, 1.0):
        steps.append(("dock: approach +Y at lift 30", R.transform((0, y, approach_lift)), None))
    for z in np.arange(approach_lift, -1e-9, -1.0):
        steps.append(("dock: vertical descent", R.transform((0, 0, z)), None))
    steps.append(("seated (latched)", I, None))
    for z in np.arange(0.0, 20.0 + 1e-9, 1.0):
        steps.append(("dock: master up 20 (empty)", I, R.transform((0, 0, z))))
    # undock
    for z in np.arange(20.0, -1e-9, -1.0):
        steps.append(("undock: master down 20 (empty)", I, R.transform((0, 0, z))))
    for a in np.arange(0.0, 3.0 + 1e-9, 0.25):
        steps.append(("undock: rock 3 deg (ball 1 up)", rot_x(-a, PIVOT), "follow"))
    r3 = rot_x(-3.0, PIVOT)
    for z in np.arange(1.0, 5.0 + 1e-9, 1.0):
        steps.append(("undock: lift 5 tilted", R.transform((0, 0, z)) @ r3, "follow"))
    for k, a in enumerate(np.arange(2.5, -1e-9, -0.5)):
        steps.append(("undock: level", R.transform((0, 0, 5.0 + 0.2 * (k + 1))) @ rot_x(-a, PIVOT), "follow"))
    for z in np.arange(7.0, lift + 1e-9, 1.0):
        steps.append(("undock: lift to 30", R.transform((0, 0, z)), "follow"))
    for y in np.arange(-1.0, -retreat - 1e-9, -1.0):
        steps.append(("undock: retreat -Y at lift 30", R.transform((0, y, lift)), "follow"))
    return steps


_G = {}


def _step(item):
    seg, mt, mm = item
    tool, master, scene = _G["tool"], _G["master"], _G["scene"]
    t = [b.moved(mt) for b in tool]
    mstate = [b.moved(mt if (mm is None or isinstance(mm, str)) else mm) for b in master]
    seated = seg.startswith("seated") or seg.startswith("dock: master") or seg.startswith("undock: master")
    res = check(t + mstate, scene)
    hard = [r for r in res if r["vol"] > 1e-3 and not is_intended(r, seated)]
    return dict(seg=seg, mt=mt.tolist(), mm=(mm.tolist() if isinstance(mm, np.ndarray) else mm), res=res, hits=hard)


def run_sequence(static, opt_slide, tool, master, opt_dz=0.0, procs=9):
    """Coupled steps (mm None or 'follow'): the master moves with the tool. Parallel over the steps (fork)."""
    import multiprocessing as mp
    _G.update(tool=tool, master=master, scene=static + [b.moved(R.transform((0, 0, opt_dz))) for b in opt_slide])
    with mp.get_context("fork").Pool(procs) as pool:
        return pool.map(_step, sequence(), chunksize=4)


# ----------------------------------------------------------------------------- swept checks
def hits_only(moving, static, min_vol=1e-3, first=False):
    """Interferences only (bounding-box overlap -> OpenCascade common), no distances."""
    out = []
    for x in moving:
        for y in static:
            if bbox_gap(x.bb, y.bb) > 0:
                continue
            vol, loc = common(x.shape, y.shape)
            if vol > min_vol:
                out.append((x.key, y.key, vol, loc))
                if first:
                    return out
    return out


def swept_hits(tool, scene, m, v, step=1.0, first=False):
    """Interferences of the tool moved by m and then stepped along v (<= 1 mm steps; OpenCascade cannot sweep the
    solids as prisms, so the sweep is sampled). Returns (tool part, body, max volume, location of the max)."""
    v = np.asarray(v, float)
    n = max(1, int(math.ceil(np.linalg.norm(v) / step)))
    worst = {}
    for k in range(n + 1):
        mk = R.transform(tuple(v * k / n)) @ m
        for a_, b_, vol, loc in hits_only([b.moved(mk) for b in tool], scene, first=first):
            if vol > worst.get((a_, b_), (0,))[0]:
                worst[(a_, b_)] = (vol, loc)
            if first:
                return [(a_, b_, vol, loc)]
    return [(a_, b_, vl, lc) for (a_, b_), (vl, lc) in worst.items()]


def vertical_limit(tool, scene, zmax=80.0, step=0.5):
    """Highest lift (straight up from the seat) with no interference, and the first body hit."""
    z = 0.0
    while z < zmax:
        z += step
        t = [b.moved(R.transform((0, 0, z))) for b in tool]
        hits = [(r["m"], r["s"], r["vol"]) for r in check(t, scene) if r["vol"] > 1e-3
                and not r["s"].startswith("PRS-DCK")]
        if hits:
            return z - step, hits
    return zmax, []


def retreat_min_lift(tool, scene, direction=(0, -150, 0), zmax=70.0):
    """Lowest lift (0.5 mm resolution) from which a straight horizontal retreat clears every body except PRS-OPT
    (the optics are the vertical limit). Bisection; returns (lift, hits just below it)."""
    scene = [b for b in scene if b.unit != "PRS-OPT"]
    hit = lambda z: swept_hits(tool, scene, R.transform((0, 0, z)), direction, first=True)  # noqa: E731
    lo, hi = 0.0, zmax
    if hit(hi):
        return None, hit(hi)
    while hi - lo > 0.5:
        mid = round((lo + hi) / 2 * 2) / 2
        if mid in (lo, hi):
            break
        (hi, lo) = (mid, lo) if not hit(mid) else (hi, mid)
    return hi, swept_hits(tool, scene, R.transform((0, 0, lo)), direction)


# ----------------------------------------------------------------------------- MCORE-190: bar vs design text
def check_bar_vs_text():
    import cadquery as cq
    sys.path.insert(0, str(PRS / "tool-dock/02-design/calcs"))
    import dck_params as P
    out = []
    for name, path in (("02-design STEP", PRS / "tool-dock/02-design/cad/DCK-BAR.step"),
                       ("04-build JLC STEP (order)", PRS / "tool-dock/04-build/jlcpcb/DCK-BAR.step")):
        s = cq.importers.importStep(str(path)).val()
        cx, cy = P.DOCK_C
        f_in = P.BPL_HALF + P.LEADIN_CLEAR

        def probe(x, y, z):
            return s.isInside(cq.Vector(x, y, z))
        # front-left post: x -14..-6, inner face y = cy - f_in, outer face 4 mm out; top sampled 0.2 mm inside the
        # outer face, the straight part 0.2 mm inside the inner face
        yi = cy - f_in - 0.2
        top = max(z for z in np.arange(36.0, 46.0, 0.05) if probe(cx - 10, cy - f_in - 3.8, z))
        straight = max(z for z in np.arange(36.0, 46.0, 0.05) if probe(cx - 10, yi, z))
        m2 = [probe(cx + sx * 9.0, cy, P.BAR_Z[0] + 3.0 + 2.0) for sx in (-1, 1)]
        out.append(f"  {name:28s} post top z {top:5.2f} (text {P.POST_TOP_Z:.1f}); inner face straight to "
                   f"z {straight:5.2f} (text {P.LEADIN_STRAIGHT_TOP:.1f}); M2 cup holes at (+-9, -60): "
                   f"{'present' if not any(m2) else 'MISSING'}")
    return out


# ----------------------------------------------------------------------------- GIFs
def colour_meshes(bodies, state, mats):
    ms = []
    for b in bodies:
        mesh = R.meshes_from_parts([R.Part(b.name, b.shape, b.colour)], b.unit, mats)
        for m in mesh:
            st = state.get(b.key)
            if st == "hit":
                m.look = R.Look(material="collision", colour=(0.86, 0.15, 0.15), source="collision")
            elif st == "near":
                m.look = R.Look(material="near", colour=(0.98, 0.55, 0.10), source="near")
        ms += mesh
    return ms


def gifs(static, opt_slide, tool, master, rows, outdir, stride=3, opt_dz=0.0, tag="focus"):
    from PIL import Image
    mats = R.Materials()
    scene = static + [b.moved(R.transform((0, 0, opt_dz))) for b in opt_slide]
    lo, hi = np.array([-75, -160, -15]), np.array([75, 40, 120])
    keep = [b for b in scene if bbox_gap(b.bb, np.array([lo - 20, hi + 20])) == 0]
    keep = [b for b in keep if not b.unit == "PRS-MFR" or b.bb[0][2] > -20]
    idx = [i for i in range(len(rows)) if i % stride == 0 or rows[i]["seg"].startswith("seated") or
           (i and rows[i]["seg"] != rows[i - 1]["seg"])]
    for view in ("iso", "front", "right", "top"):
        frames = []
        cam = R.Camera.named(view, (lo, hi))
        for i in idx:
            r = rows[i]
            mt = np.array(r["mt"])
            mm = r["mm"]
            t = [b.moved(mt) for b in tool]
            ms = [b.moved(mt if (mm is None or isinstance(mm, str)) else np.array(mm)) for b in master]
            state = {}
            for x in r["res"]:
                s = "hit" if x in r["hits"] else ("near" if x["clr"] < NEAR and x["vol"] == 0 else None)
                for k in (x["m"], x["s"]):
                    if s == "hit" or (s == "near" and state.get(k) != "hit"):
                        state[k] = s
            meshes = colour_meshes(keep, state, mats) + colour_meshes(t + ms, state, mats)
            nh = len(r["hits"])
            worst = min([x["clr"] for x in r["res"] if x["vol"] == 0] or [99])
            cap = (f"{r['seg']} · " + (f"COLLISION: {nh} pairs, {sum(x['vol'] for x in r['hits']):.0f} mm³ "
                                        f"({r['hits'][0]['m'].split('/')[1]} × {r['hits'][0]['s'].split('/')[1]})"
                                        if nh else f"clear, min {worst:.1f} mm"))
            title = f"PRS-DCK docking scene · scribe + ATC · objective at {tag} · {view}"
            frames.append(R.render(meshes, cam, size=(900, 600), ssaa=1, title=title, caption=cap))
        out = outdir / f"dock_sequence_{tag}_{view}.gif"
        pal = [im.convert("P", palette=Image.ADAPTIVE, colors=255) for im in frames]
        pal[0].save(out, save_all=True, append_images=pal[1:], duration=180, loop=0)
        print(f"wrote {out.relative_to(REPO)} ({len(pal)} frames)", file=sys.stderr)


def seated_png(static, opt_slide, tool, master, rows, outdir):
    mats = R.Materials()
    i = next(k for k, r in enumerate(rows) if r["seg"].startswith("seated"))
    r = rows[i]
    state = {}
    for x in r["res"]:
        s = "hit" if x in r["hits"] else ("near" if x["vol"] == 0 else None)
        for k in (x["m"], x["s"]):
            if s == "hit" or (s == "near" and state.get(k) != "hit"):
                state[k] = s
    scene = static + opt_slide
    lo, hi = np.array([-75, -160, -15]), np.array([75, 40, 120])
    keep = [b for b in scene if bbox_gap(b.bb, np.array([lo - 20, hi + 20])) == 0 and
            (b.unit != "PRS-MFR" or b.bb[0][2] > -20)]
    meshes = colour_meshes(keep, state, mats) + colour_meshes(tool + master, state, mats)
    ims = []
    for v in ("iso", "front", "right", "top"):
        ims.append(R.render(meshes, R.Camera.named(v, (lo, hi)), size=(900, 600), ssaa=2,
                            title=f"Seated state (objective at focus) · {v}",
                            caption=f"red: interference, orange: < {NEAR:.0f} mm"))
    R.sheet(ims, cols=2).save(outdir / "dock_seated.png")


# ----------------------------------------------------------------------------- main
def summarise(rows, label):
    print(f"\n== Sequence with the objective at {label} ({len(rows)} steps) ==")
    segs = []
    for r in rows:
        if not segs or segs[-1][0] != r["seg"]:
            segs.append([r["seg"], []])
        segs[-1][1].append(r)
    for seg, rs in segs:
        hits = [h for r in rs for h in r["hits"]]
        pairs = {}
        for k, r in enumerate(rs):
            for h in r["hits"]:
                p = (h["m"], h["s"])
                e = pairs.setdefault(p, dict(first=k, last=k, vmax=0, at=h["at"]))
                e["last"] = k
                if h["vol"] > e["vmax"]:
                    e["vmax"], e["at"] = h["vol"], h["at"]
        clr = [(x["clr"], x["m"], x["s"], x["at"]) for r in rs for x in r["res"] if x["vol"] == 0]
        mn = min(clr) if clr else None
        print(f"  {seg:34s} {len(rs):3d} steps, {sum(1 for r in rs if r['hits']):3d} with interference; "
              + (f"min clearance {mn[0]:.2f} mm ({mn[1]} vs {mn[2]} at {mn[3]})" if mn else "no pair within 5 mm"))
        for (m, s), e in sorted(pairs.items(), key=lambda kv: -kv[1]["vmax"]):
            print(f"      HIT {m} × {s}: steps {e['first']}-{e['last']} of the segment, max {e['vmax']:.1f} mm³ "
                  f"near Fz {e['at']}")
    return segs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--gifs", action="store_true")
    a = ap.parse_args()
    static, opt_slide, tool, master = build_scene()
    print("PRS-DCK docking-scene verification (dock_scene.py; generated, do not edit by hand)")
    print(f"static bodies {len(static) + len(opt_slide)}, tool bodies {len(tool)}, master bodies {len(master)}")

    print("\nMCORE-190: DCK-BAR STEPs against design.md 2 (posts straight to 41.5, 45 deg x 3 to 44.5; 2 x M2 cup holes)")
    for line in check_bar_vs_text():
        print(line)

    seat = check(tool, static + opt_slide)
    print("\nSeated state, objective at focus: every pair within 5 mm (MCORE-128 re-check)")
    for r in sorted(seat, key=lambda r: (-r["vol"], r["clr"])):
        tag = ("INTERFERENCE" if r["vol"] > 1e-3 else "clearance")
        note = is_intended(r, True)
        print(f"  {tag:12s} {r['m']:46s} × {r['s']:28s} vol {r['vol']:8.2f} mm³  clr {r['clr']:5.2f} mm  "
              f"at {r['at']}" + (f"  ({note if isinstance(note, str) else 'intended ball-vee contact'})" if note else ""))

    print("\nVertical limit: highest straight lift from the seat before a non-dock body is hit")
    lim = {}
    for dz, lab in ((0.0, "focus (nominal, mid-slide)"), (15.0, "top of the 30 mm slide (+15)"),
                    (-15.0, "bottom of the slide (-15)")):
        scene = static + [b.moved(R.transform((0, 0, dz))) for b in opt_slide]
        z, hits = vertical_limit(tool, scene)
        lim[dz] = z
        first = ", ".join(sorted({f"{m} × {s}" for m, s, _ in hits}))
        print(f"  objective at {lab:30s}: {z:5.1f} mm (first contact: {first})")
    print("\nHorizontal retreat: lowest lift from which a straight 150 mm move clears the dock, stack and frame")
    rl = {}
    for v, lab in (((0, -150, 0), "-Y (toward the arm, as the ATC path)"), ((150, 0, 0), "+X"), ((-150, 0, 0), "-X")):
        z, first = retreat_min_lift(tool, static, v)
        rl[lab] = z
        print(f"  {lab:38s}: lift >= {z} mm" if z is not None else f"  {lab}: none below 70 mm")
        if first:
            for m, s, vol, loc in sorted(first, key=lambda x: -x[2])[:6]:
                print(f"      just below it: {m} × {s} {vol:.1f} mm³ near Fz {np.round(loc.mean(0), 1).tolist()}")
        break  # X directions run in the options study (they cross the bridge columns / ball-2/3 vees)
    need_obj = rl["-Y (toward the arm, as the ATC path)"]
    if need_obj is not None:
        print(f"  -> objective raise needed for a -Y retreat: lift {need_obj:.1f} - vertical limit at focus "
              f"{lim[0.0]:.1f} = {need_obj - lim[0.0]:.1f} mm above focus (slide gives +15)")

    summary = {}
    for dz, lab in ((0.0, "focus"),):
        rows = run_sequence(static, opt_slide, tool, master, dz)
        summarise(rows, lab)
        summary[lab] = rows
        if a.gifs and dz == 0.0:
            out = HERE.parent / "img"
            out.mkdir(exist_ok=True)
            seated_png(static, opt_slide, tool, master, rows, out)
            gifs(static, opt_slide, tool, master, rows, out, tag="focus")
    (HERE / "dock_scene_steps.json").write_text(json.dumps(
        {k: [dict(seg=r["seg"], hits=r["hits"], min_clr=min([x["clr"] for x in r["res"] if x["vol"] == 0] or [None],
                                                              key=lambda x: 99 if x is None else x))
             for r in v] for k, v in summary.items()}, indent=0))


if __name__ == "__main__":
    main()
