#!/usr/bin/env python3
"""PRS-FST MCore parts, parametric (CadQuery 2.x). Generates STEP files next to this script.

    python3 -m venv .venv && .venv/bin/pip install cadquery numpy
    .venv/bin/python fst_cad.py [UPSTREAM_DIR]

Frame: MCore stage frame ("user" frame of calcs/fst_calcs.py). Origin = end-effector centre at the neutral pose,
+Z = upstream body diagonal (1,1,1)/sqrt3 (vertical, away from the base), X = (1,-1,0)/sqrt2.
Upstream v4 parts are NOT redrawn: they are referenced by path and used here only for collision checks.

Parts
  FST-BAS  base frame: bottom plate (bolts to the coarse-XY adapter) + 3 pedestals that carry the motor rear caps
  FST-EEA  end-effector adapter: corner socket over the EE apex, flat top
  FST-TOP  top plate: 3 hardened Ø6 mm balls (the 3 locating pins of R10) + central preload magnet
  FST-SPA  spiral anchor post: fixed end of the vacuum spiral (R09)
"""
from __future__ import annotations

import os
import struct
import sys

import cadquery as cq
import numpy as np
from OCP.BRepClass3d import BRepClass3d_SolidClassifier
from OCP.gp import gp_Pnt
from OCP.TopAbs import TopAbs_IN

HERE = os.path.dirname(os.path.abspath(__file__))
UP = sys.argv[1] if len(sys.argv) > 1 else "/Users/raybello/Github/MicroManipulatorStepper"

# ------------------------------------------------------------------ parameters (mm)
P = dict(
    # geometry taken from upstream (see calcs/fst_calcs.py section G for the derivation)
    ee_edge=29.0,            # EndEffector.stl bounding cube
    ee_apex_z=24.54,         # EE apex height (stage frame)
    motor_sq=42.0,           # NEMA17 body (StepperMotorNema17.FCStd 42 x 42)
    motor_rear_z=-84.58,     # rear-cap centre height (all three motors)
    motor_low_z=-108.83,     # lowest motor corner
    nema_screw=31.0,         # NEMA17 screw pattern (through-bolts reach the rear cap)
    # MCore choices
    base_gap=4.0,            # motor corner -> plate top
    base_t=6.0,              # bottom plate thickness
    base_d=140.0,            # bottom plate diameter
    base_bolt_r=60.0,        # 3 x M4 to the coarse-XY adapter, counterbored from the top
    base_dowel_r=60.0,       # 2 x Ø4 H7 dowels
    pad_t=6.0,               # pedestal pad thickness behind the motor rear cap (screw clamp length)
    eea_depth=13.0,          # socket depth below the EE apex (holes at 6.9 mm and 12.7 mm depth)
    eea_wall=6.0,            # material above the apex
    eea_d=40.0,
    top_d=60.0,
    top_t=8.0,
    ball_d=6.0,              # 52100 G10 balls = the 3 locating "pins"
    ball_pcd=40.0,
    ball_protrude=3.5,       # ball centre 0.5 mm above the plate top
    mag_d=10.0, mag_t=3.0,   # N52 preload magnet
    spa_r=70.0, spa_az=180.0, spa_top_z=14.0, spa_w=10.0,
)
Z_BASE_TOP = P["motor_low_z"] - P["base_gap"]
Z_BASE_BOT = Z_BASE_TOP - P["base_t"]
Z_EEA_TOP = P["ee_apex_z"] + P["eea_wall"]
Z_TOP_TOP = Z_EEA_TOP + P["top_t"]

# ------------------------------------------------------------------ frames
_z = np.ones(3) / np.sqrt(3)
_x = np.array([1, -1, 0]) / np.sqrt(2)
U = np.stack([_x, np.cross(_z, _x), _z], 1)   # base = U @ user


def qmat(q):
    x, y, z, w = np.asarray(q, float) / np.linalg.norm(q)
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                     [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                     [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


def T(p, q):
    M = np.eye(4)
    M[:3, :3] = qmat(q)
    M[:3, 3] = p
    return M


r2 = np.sqrt(0.5)
# upstream Assembly_MicroManipulator.FCStd placements (actuator frames in the base-block frame)
ACT = [T([-21.5, 21.0, 52.0], [0, 0, r2, r2]), T([52.0, -21.5, 21.0], [r2, 0, r2, 0]), T([21.0, 52.0, -21.5], [-r2, 0, 0, r2])]
EEC = np.full(3, 47.5)


def to_user(Pb):
    return (np.asarray(Pb) - EEC) @ U


def act_user(i):
    """actuator i frame in user coordinates: origin, x, y, z axes"""
    A = ACT[i]
    return to_user(A[:3, 3]), U.T @ A[:3, 0], U.T @ A[:3, 1], U.T @ A[:3, 2]


def V(v):
    return cq.Vector(*map(float, v))


# ------------------------------------------------------------------ FST-BAS base frame
def pedestal(i):
    """vertical prism under motor i's rear cap: ruled solid between the rear-cap pad square and its projection"""
    o, ax, ay, az = act_user(i)
    c = o + az * (-55.5)                      # rear-cap centre
    h = P["motor_sq"] / 2
    sq = [c + ax * sx * h + ay * sy * h for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    top = cq.Wire.makePolygon([V(p) for p in sq], close=True)
    bot = cq.Wire.makePolygon([V([p[0], p[1], Z_BASE_TOP - 1]) for p in sq], close=True)
    s = cq.Solid.makeLoft([bot, top], True)
    # hollow core (open at the bottom): 26 mm square, 8 mm below the cap face; walls carry the 4 screws and
    # the counterbores open into the core, which is the screw access when the stage is off the XY adapter
    hi = 13.0
    sqi = [c + ax * sx * hi + ay * sy * hi + np.array([0, 0, -8.0]) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    topi = cq.Wire.makePolygon([V(p) for p in sqi], close=True)
    boti = cq.Wire.makePolygon([V([p[0], p[1], Z_BASE_BOT - 1]) for p in sqi], close=True)
    s = s.cut(cq.Solid.makeLoft([boti, topi], True))
    # screw holes along the motor axis at the NEMA pattern (Ø3.4 clearance, Ø6.5 counterbore from below the pad)
    for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        p = c + (ax * sx + ay * sy) * P["nema_screw"] / 2
        s = s.cut(cq.Solid.makeCylinder(1.7, 80, V(p + az * 1), V(-az)))
        s = s.cut(cq.Solid.makeCylinder(3.25, 80, V(p - az * P["pad_t"]), V(-az)))
    return s


def base_frame():
    plate = cq.Workplane("XY").workplane(offset=Z_BASE_BOT).circle(P["base_d"] / 2).extrude(P["base_t"])
    body = plate.val()
    for i in range(3):
        body = body.fuse(pedestal(i))
    # keep-out: swept disc of every motor horn (rotor radius <= 30.5 mm + magnets, MotorHorn z -20..0 in the actuator frame)
    for i in range(3):
        o, ax, ay, az = act_user(i)
        body = body.cut(cq.Solid.makeCylinder(35.0, 26.0, V(o + az * -23.0), V(az)))
    w = cq.Workplane().add(body)
    # 3 x M4 counterbored + 2 x Ø4 dowel to the coarse-XY adapter, in the gaps between pedestals
    for k in range(3):
        a = np.radians(P["spa_az"] + 120 * k + 60)
        x, y = P["base_bolt_r"] * np.cos(a), P["base_bolt_r"] * np.sin(a)
        w = w.cut(cq.Workplane().add(cq.Solid.makeCylinder(2.25, 50, V([x, y, Z_BASE_BOT - 1]))))
        w = w.cut(cq.Workplane().add(cq.Solid.makeCylinder(3.75, 50, V([x, y, Z_BASE_BOT + 2]))))
    for a_deg in (P["spa_az"] + 120, P["spa_az"] - 120):
        a = np.radians(a_deg)
        w = w.cut(cq.Workplane().add(cq.Solid.makeCylinder(2.0, 6, V([P["base_dowel_r"] * np.cos(a), P["base_dowel_r"] * np.sin(a), Z_BASE_BOT - 1]))))
    for k in range(3):
        a = np.radians(P["spa_az"] + 120 * k + 60)
        w = w.cut(cq.Workplane().add(cq.Solid.makeCylinder(11.0, 50, V([36 * np.cos(a), 36 * np.sin(a), Z_BASE_BOT - 1]))))
    # cable exits / lightening: central through hole (encoder + motor cables drop through to the drag chain)
    w = w.cut(cq.Workplane().add(cq.Solid.makeCylinder(8, 50, V([0, 0, Z_BASE_BOT - 1]))))
    return w.val()


# ------------------------------------------------------------------ FST-EEA end-effector adapter
def ee_cube():
    e = P["ee_edge"]
    box = cq.Solid.makeBox(e, e, e, V([-e / 2] * 3))
    # rotate the base-frame-aligned cube into the user frame: user = U^T base
    R = U.T
    m = cq.Matrix([[R[0, 0], R[0, 1], R[0, 2], 0], [R[1, 0], R[1, 1], R[1, 2], 0], [R[2, 0], R[2, 1], R[2, 2], 0]])
    return box.transformGeometry(m)


def ee_adapter():
    zb = P["ee_apex_z"] - P["eea_depth"]
    body = cq.Solid.makeCylinder(P["eea_d"] / 2, Z_EEA_TOP - zb, V([0, 0, zb]))
    body = body.cut(ee_cube().scale(1.0))
    # 6 x M3 to the EE + faces (upstream EndEffector Ø3.0 holes at face coords (6,1) and (6,11)); counterbored
    holes_b = []
    for (x, y, z), n in [(((14.5, 6, 1)), (1, 0, 0)), ((14.5, 6, 11), (1, 0, 0))]:
        for k in range(3):  # cyclic permutations give the 3 faces
            p = np.roll(np.array([x, y, z], float), k)
            nn = np.roll(np.array(n, float), k)
            holes_b.append((U.T @ p, U.T @ nn))
    for p, n in holes_b:
        body = body.cut(cq.Solid.makeCylinder(1.7, 30, V(p - n * 0.5), V(n)))
        body = body.cut(cq.Solid.makeCylinder(3.0, 30, V(p + n * 4.0), V(n)))
    # 3 x M3 heat-set (MVP) / tapped (v1.0) holes for the top plate, Ø4.0 x 5 deep
    for k in range(3):
        a = np.radians(30 + 120 * k)
        body = body.cut(cq.Solid.makeCylinder(2.0, 5.0, V([12 * np.cos(a), 12 * np.sin(a), Z_EEA_TOP - 5.0])))
    return body, holes_b


# ------------------------------------------------------------------ FST-TOP top plate
def top_plate():
    w = cq.Workplane("XY").workplane(offset=Z_EEA_TOP).circle(P["top_d"] / 2).extrude(P["top_t"])
    pts_ball = [(P["ball_pcd"] / 2 * np.cos(np.radians(90 + 120 * k)), P["ball_pcd"] / 2 * np.sin(np.radians(90 + 120 * k))) for k in range(3)]
    press_depth = P["ball_d"] - P["ball_protrude"]
    w = w.faces(">Z").workplane().pushPoints(pts_ball).hole(P["ball_d"] - 0.02, press_depth)       # Ø5.98 reamed, press fit
    w = w.faces(">Z").workplane().hole(P["mag_d"] + 0.1, P["mag_t"])                                 # magnet pocket
    pts_scr = [(12 * np.cos(np.radians(30 + 120 * k)), 12 * np.sin(np.radians(30 + 120 * k))) for k in range(3)]
    w = w.faces(">Z").workplane().pushPoints(pts_scr).cboreHole(3.4, 6.0, 3.2)
    # three lightening pockets from below, between the balls (1/8 in tool, r >= 1.6 mm corners)
    for k in range(3):
        a = np.radians(30 + 120 * k)
        c = (20 * np.cos(a), 20 * np.sin(a))
        pk = cq.Workplane("XY").workplane(offset=Z_EEA_TOP - 1).center(*c).circle(6.0).extrude(1 + P["top_t"] - 2.5)
        w = w.cut(pk)
    # tube clip notch on the rim for the vacuum spiral end (R09)
    a = np.radians(P["spa_az"])
    w = w.cut(cq.Workplane("XY").workplane(offset=Z_EEA_TOP - 1).center(29 * np.cos(a), 29 * np.sin(a)).circle(2.0).extrude(P["top_t"] + 2))
    balls = [cq.Solid.makeSphere(P["ball_d"] / 2, V([x, y, Z_TOP_TOP + P["ball_protrude"] - P["ball_d"] / 2])) for x, y in pts_ball]
    return w.val(), balls


# ------------------------------------------------------------------ FST-SPA spiral anchor post
def spiral_anchor():
    a = np.radians(P["spa_az"])
    c = np.array([P["spa_r"] * np.cos(a), P["spa_r"] * np.sin(a)])
    post = cq.Workplane("XY").workplane(offset=Z_BASE_TOP).center(*c).rect(P["spa_w"], P["spa_w"]).extrude(P["spa_top_z"] - Z_BASE_TOP)
    post = post.faces(">Z").workplane().hole(4.0, 10)                     # 4 mm tube end, held by a printed clip
    post = post.faces("<Z").workplane().pushPoints([(0, 0)]).hole(3.3, 10)  # M4 tap from the base plate
    return post.val()


# ------------------------------------------------------------------ collision checks against upstream geometry
def load_stl(path):
    d = open(path, "rb").read()
    n = struct.unpack("<I", d[80:84])[0]
    a = np.frombuffer(d[84:84 + n * 50], dtype=np.dtype([("n", "<3f4"), ("v", "<9f4"), ("a", "<u2")]))
    return np.unique(a["v"].reshape(-1, 3).astype(float), axis=0)


def inside(solid, pts, tol=0.05):
    bb = solid.BoundingBox()
    m = ((pts[:, 0] > bb.xmin) & (pts[:, 0] < bb.xmax) & (pts[:, 1] > bb.ymin) & (pts[:, 1] < bb.ymax)
         & (pts[:, 2] > bb.zmin) & (pts[:, 2] < bb.zmax))
    hits = 0
    for p in pts[m]:
        c = BRepClass3d_SolidClassifier(solid.wrapped, gp_Pnt(*map(float, p)), tol)
        if c.State() == TopAbs_IN:
            hits += 1
    return hits


def rot_z(a):
    c, s = np.cos(a), np.sin(a)
    return np.array([[c, -s, 0, 0], [s, c, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1]])


def upstream_points(rotor_sweep_deg=(-45, 45)):
    """vertices of upstream parts in the user frame; horns swept over the rotor range (neutral +-45 deg)"""
    stl = os.path.join(UP, "construction/v4_3dprinting_stl/machine")
    out = {}
    mm = load_stl(os.path.join(stl, "MotorMount.stl"))
    hn = load_stl(os.path.join(stl, "MotorHorn.stl"))
    grid = np.array([[x, y, z] for x in np.linspace(-21, 21, 9) for y in np.linspace(-21, 21, 9) for z in np.linspace(-55.5, -15.5, 9)])
    for i, A in enumerate(ACT):
        M = A @ T([0, 0, -10.5], [r2, r2, 0, 0])
        out.setdefault("MotorMount", []).append(to_user((M @ np.c_[mm, np.ones(len(mm))].T).T[:, :3]))
        for d in np.linspace(*rotor_sweep_deg, 7):
            M = A @ rot_z(np.radians(d)) @ T([0, 0, -10.0], [0, 0, 0, 1])
            out.setdefault("MotorHorn(swept)", []).append(to_user((M @ np.c_[hn[::3], np.ones(len(hn[::3]))].T).T[:, :3]))
        out.setdefault("Motor body", []).append(to_user((A @ np.c_[grid, np.ones(len(grid))].T).T[:, :3]))
    out["BaseBlock"] = [to_user(load_stl(os.path.join(stl, "BaseBlock.stl")))]
    ee = load_stl(os.path.join(stl, "EndEffector.stl"))
    # EE swept over the work zone: corners of r 4.25 / Z +-6 box
    out["EndEffector(swept)"] = [to_user(ee + EEC) + np.array([dx, dy, dz]) for dx in (-4.25, 4.25) for dy in (-4.25, 4.25) for dz in (-6, 6)]
    return {k: np.vstack(v) for k, v in out.items()}


def main():
    parts = {}
    parts["FST-BAS_base-frame"] = base_frame()
    eea, ee_holes = ee_adapter()
    parts["FST-EEA_ee-adapter"] = eea
    top, balls = top_plate()
    parts["FST-TOP_top-plate"] = top
    parts["FST-SPA_spiral-anchor"] = spiral_anchor()
    print(f"stack: base bottom Z {Z_BASE_BOT:.2f}, base top {Z_BASE_TOP:.2f}, EEA top {Z_EEA_TOP:.2f}, seat plane (top plate) {Z_TOP_TOP:.2f}, "
          f"ball tops {Z_TOP_TOP + P['ball_protrude']:.2f}; interface-to-seat {Z_TOP_TOP - Z_BASE_BOT:.2f} mm")
    dens = {"6061": 2.70, "PETG": 1.27}
    for name, s in parts.items():
        bb = s.BoundingBox()
        vol = s.Volume() / 1000
        print(f"{name:24s} valid={s.isValid()} bbox {bb.xlen:6.1f} x {bb.ylen:6.1f} x {bb.zlen:6.1f} mm  volume {vol:7.2f} cm3  "
              f"mass 6061 {vol * dens['6061']:6.1f} g / PETG {vol * dens['PETG']:6.1f} g")
        cq.exporters.export(cq.Workplane().add(s), os.path.join(HERE, f"{name}.step"))
    asm = cq.Assembly(name="PRS-FST_mcore-parts")
    for name, s in parts.items():
        asm.add(cq.Workplane().add(s), name=name)
    for k, b in enumerate(balls):
        asm.add(cq.Workplane().add(b), name=f"ball{k}")
    asm.save(os.path.join(HERE, "PRS-FST_mcore-parts_assembly.step"))

    if not os.path.isdir(os.path.join(UP, "construction")):
        print("upstream not found: collision check skipped")
        return
    pts = upstream_points()
    print("collision check (upstream vertices strictly inside MCore parts; 0 = clear):")
    fails = 0
    for name, s in parts.items():
        for up, pp in pts.items():
            if name == "FST-EEA_ee-adapter" and up == "EndEffector(swept)":
                continue   # the EEA moves with the EE; checked separately below
            n = inside(s, pp[::2])
            fails += n
            if n:
                print(f"   {name} x {up}: {n} points inside")
    # EEA vs the EE at neutral: only the socket faces may touch
    ee = to_user(load_stl(os.path.join(UP, "construction/v4_3dprinting_stl/machine/EndEffector.stl")) + EEC)
    n = inside(eea, ee, tol=0.2)
    print(f"   FST-EEA x EndEffector (neutral, rigidly attached): {n} points inside")
    fails += n
    # moving parts (EEA, TOP) swept over the work zone vs fixed upstream parts
    for name, s in (("FST-EEA_ee-adapter", eea), ("FST-TOP_top-plate", top)):
        for dz in (-6.0, 6.0):
            for dx, dy in ((-4.25, -4.25), (4.25, 4.25), (-4.25, 4.25), (4.25, -4.25)):
                moved = s.translate(V([dx, dy, dz]))
                for up in ("MotorMount", "MotorHorn(swept)", "Motor body", "BaseBlock"):
                    n = inside(moved, pts[up][::4])
                    fails += n
                    if n:
                        print(f"   {name} at ({dx},{dy},{dz}) x {up}: {n}")
    print(f"collision points total: {fails}")


if __name__ == "__main__":
    main()
