#!/usr/bin/env python3
"""FRM-STD cell stand: parametric CadQuery model (MCORE-236). All numbers come from stand_params.py.

  /Users/raybello/.venvs/mcore-cad/bin/python stand_cad.py          -> export/FRM-STD.step (+ parts.json)
  then: python3 tools/render.py glb .../export/FRM-STD.step --unit FRM-STD

Part instance names start with the part letter used in the cut list, drawings and build guide (A_top_lower,
K_leg_FL_outer, ...); hardware starts with hw_ (hw_bolt_..., hw_caster_...). Local frame: floor below the front-left
corner of the top, X right, Y back, Z up (stand_params.py).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import cadquery as cq

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import stand_params as P  # noqa: E402

COL = {  # render colours (materials.yaml carries the same per part letter)
    "A": (0.86, 0.74, 0.55), "B": (0.90, 0.79, 0.60), "C": (0.80, 0.66, 0.46), "D": (0.78, 0.63, 0.43),
    "E": (0.84, 0.71, 0.50), "G": (0.93, 0.80, 0.52), "H": (0.88, 0.72, 0.42), "J": (0.95, 0.86, 0.62),
    "K": (0.80, 0.60, 0.36), "L": (0.91, 0.76, 0.48), "M": (0.74, 0.56, 0.34), "N": (0.62, 0.48, 0.30),
    "P": (0.86, 0.66, 0.40), "Q": (0.86, 0.66, 0.40), "R": (0.84, 0.71, 0.50),
    "steel": (0.62, 0.64, 0.67), "zinc": (0.75, 0.77, 0.80), "black": (0.12, 0.12, 0.13), "nylon": (0.92, 0.92, 0.90),
    "pp": (0.55, 0.60, 0.68),
}


def box(x0, x1, y0, y1, z0, z1) -> cq.Workplane:
    return cq.Workplane("XY").box(x1 - x0, y1 - y0, z1 - z0, centered=False).translate((x0, y0, z0))


def hole_x(wp, y, z, x0, x1, d):
    """Cut a hole along X between x0 and x1 at (y, z)."""
    c = cq.Workplane("YZ").circle(d / 2).extrude(x1 - x0).translate((x0, y, z))
    return wp.cut(c)


def hole_y(wp, x, z, y0, y1, d):
    c = cq.Workplane("XZ").circle(d / 2).extrude(-(y1 - y0)).translate((x, y0, z))
    return wp.cut(c)


def hole_z(wp, x, y, z0, z1, d):
    c = cq.Workplane("XY").circle(d / 2).extrude(z1 - z0).translate((x, y, z0))
    return wp.cut(c)


def cyl_x(x0, x1, y, z, d):
    return cq.Workplane("YZ").circle(d / 2).extrude(x1 - x0).translate((x0, y, z))


def cyl_y(y0, y1, x, z, d):
    return cq.Workplane("XZ").circle(d / 2).extrude(-(y1 - y0)).translate((x, y0, z))


def cyl_z(z0, z1, x, y, d):
    return cq.Workplane("XY").circle(d / 2).extrude(z1 - z0).translate((x, y, z0))


HOLE = 3 / 8 * P.IN          # 9.5 mm drilled for the 3/8 carriage bolts
LAG_CLR = 3 / 8 * P.IN
LAG_PILOT = 1 / 4 * P.IN
CASTER_PILOT = 3 / 16 * P.IN
CBORE_D, CBORE_BOLT, CBORE_LAG = 1.0 * P.IN, 7.0, 8.0   # 1 in counterbores where a panel covers the head (back G/L, J)


def leg_bolt_x(side: str) -> float:
    """X of the Y-direction bolts through a leg (60 mm from the leg's outer side face)."""
    return P.X_LEG_L[0] + P.BOLT_FROM_OUTER if side == "L" else P.X_LEG_R[1] - P.BOLT_FROM_OUTER


def build(include_hw: bool = True) -> list[dict]:
    """Every part as {name, letter, shape (Workplane), colour, group}. group = build-guide step tag."""
    parts: list[dict] = []

    def add(name, letter, wp, group, colour=None):
        parts.append(dict(name=name, letter=letter, shape=wp, colour=colour or COL.get(letter, COL["steel"]),
                          group=group))

    sides = {"L": P.X_LEG_L, "R": P.X_LEG_R}
    ends = {"F": (P.Y_LEG_F, P.Y_GF, P.Y_HF), "B": (P.Y_LEG_B, P.Y_GB, P.Y_HB)}

    # ---- sills M (two plies each, laid flat), caster pilot holes
    for s, (xa, xb) in (("L", P.X_SILL_L), ("R", P.X_SILL_R)):
        for k, (z0, z1) in enumerate(((P.Z_SILL0, P.Z_SILL0 + P.T), (P.Z_SILL0 + P.T, P.Z_SILL1))):
            wp = box(xa, xb, P.Y0, P.Y1, z0, z1)
            if k == 0:
                for cx, cy in P.CASTERS:
                    if xa <= cx <= xb:
                        for dx in (-P.CASTER_HOLES / 2, P.CASTER_HOLES / 2):
                            for dy in (-P.CASTER_HOLES / 2, P.CASTER_HOLES / 2):
                                wp = hole_z(wp, cx + dx, cy + dy, z0, z1, CASTER_PILOT)
                for fx, fy in P.FEET_HARD:
                    if xa <= fx <= xb:
                        wp = hole_z(wp, fx, fy, z0, z0 + 35.0, 18.0)
            add(f"M_sill_{s}_{'lower' if k == 0 else 'upper'}", "M", wp, "sills")
    # ---- foot blocks N (2 plies glued under each sill end), M16 hole + nut counterbore in the upper ply
    for fx, fy in P.FEET_HARD:
        tag = ("F" if fy < P.D / 2 else "B") + ("L" if fx < P.W / 2 else "R")
        xa, xb = (P.X_SILL_L if fx < P.W / 2 else P.X_SILL_R)
        for k in range(P.BLOCK_PLIES):
            z0 = P.Z_BLOCK0 + k * P.TP
            wp = box(xa, xb, fy - P.BLOCK_L / 2, fy + P.BLOCK_L / 2, z0, z0 + P.TP)
            wp = hole_z(wp, fx, fy, z0, z0 + P.TP, 17.0)
            if k == P.BLOCK_PLIES - 1:
                wp = hole_z(wp, fx, fy, z0 + P.TP - 14.0, z0 + P.TP, 1.125 * P.IN)
            add(f"N_foot_block_{tag}_{k + 1}", "N", wp, "casters")

    # ---- legs K (two plies side by side in X)
    for s, (xa, xb) in sides.items():
        bx = leg_bolt_x(s)
        for e, (ys, _, _) in ends.items():
            plies = ((xa, xa + P.T), (xa + P.T, xb))
            for k, (x0, x1) in enumerate(plies):
                wp = box(x0, x1, ys[0], ys[1], P.Z_SILL1, P.Z_TOP0)
                if x0 <= bx <= x1:
                    for z in (*P.Z_BOLT_APRON, *P.Z_BOLT_RAIL):
                        wp = hole_y(wp, bx, z, ys[0], ys[1], HOLE)
                outer = (k == 0) == (s == "L")
                add(f"K_leg_{e}{s}_{'outer' if outer else 'inner'}", "K", wp, "legs")

    # ---- aprons G (outer, full length) and H (inner, between the legs)
    for e, (ys, yg, yh) in ends.items():
        g = box(P.X_IN0, P.X_IN1, yg[0], yg[1], P.Z_APRON0, P.Z_TOP0)
        for s in "LR":
            for z in P.Z_BOLT_APRON:
                g = hole_y(g, leg_bolt_x(s), z, yg[0], yg[1], HOLE)
                if e == "B":
                    g = hole_y(g, leg_bolt_x(s), z, yg[1] - CBORE_BOLT, yg[1], CBORE_D)
        add(f"G_apron_outer_{e}", "G", g, "frames")
        add(f"H_apron_inner_{e}", "H", box(P.X_H[0], P.X_H[1], yh[0], yh[1], P.Z_APRON0, P.Z_TOP0), "frames")
        # lower rail L
        lr = box(P.X_IN0, P.X_IN1, yg[0], yg[1], P.Z_RAIL0, P.Z_RAIL1)
        for s in "LR":
            for z in P.Z_BOLT_RAIL:
                lr = hole_y(lr, leg_bolt_x(s), z, yg[0], yg[1], HOLE)
                if e == "B":
                    lr = hole_y(lr, leg_bolt_x(s), z, yg[1] - CBORE_BOLT, yg[1], CBORE_D)
        add(f"L_rail_{e}", "L", lr, "frames")

    # ---- side aprons J with lag holes
    for s, (xa, xb) in (("L", P.X_J_L), ("R", P.X_J_R)):
        j = box(xa, xb, P.Y_GF[1], P.Y_GB[0], P.Z_APRON0, P.Z_TOP0)
        for yc in P.LEG_YC:
            for z in P.Z_LAG_SIDE:
                j = hole_x(j, yc, z, xa, xb, LAG_CLR)
                cb = (xa, xa + CBORE_LAG) if s == "L" else (xb - CBORE_LAG, xb)
                j = hole_x(j, yc, z, cb[0], cb[1], CBORE_D)
        add(f"J_side_apron_{s}", "J", j, "side_aprons")

    # ---- shelf E (corner notches around the legs)
    e_wp = box(P.X_IN0, P.X_IN1, P.Y0, P.Y1, P.Z_SHELF0, P.Z_SHELF1)
    nx, ny = P.SHELF_NOTCH
    for x0 in (P.X_IN0, P.X_IN1 - nx):
        for y0 in (P.Y0, P.Y1 - ny):
            e_wp = e_wp.cut(box(x0, x0 + nx, y0, y0 + ny, P.Z_SHELF0 - 1, P.Z_SHELF1 + 1))
    add("E_shelf", "E", e_wp, "shelf")
    # ---- ballast cleats P (front on edge, back flat under the duct) and Q (left/right on edge) on the shelf
    for name, letter, (x0, x1, y0, y1), hgt in P.CLEATS:
        add(f"{letter}_ballast_cleat_{name}", letter, box(x0, x1, y0, y1, P.Z_SHELF1, P.Z_SHELF1 + hgt), "shelf")

    # ---- shear panels C (sides) and D (back)
    add("C_side_panel_L", "C", box(*P.X_PANEL_L, P.Y0, P.Y1, P.Z_PANEL0, P.Z_PANEL1), "panels")
    c_r = box(*P.X_PANEL_R, P.Y0, P.Y1, P.Z_PANEL0, P.Z_PANEL1)
    c_r = hole_x(c_r, P.DUCT_EXIT[1], P.DUCT_EXIT[2], P.X_PANEL_R[0] - 1, P.X_PANEL_R[1] + 1, P.HOLE_C)
    add("C_side_panel_R", "C", c_r, "panels")
    add("D_back_panel", "D", box(0, P.W, *P.Y_PANEL_B, P.Z_PANEL0, P.Z_PANEL1), "panels")

    # ---- bonded plywood backing and machined aluminium plate
    a = hole_z(box(0, P.W, 0, P.D, P.Z_TOP0, P.Z_TOP0 + P.TP), P.DUCT_X_V, P.DUCT_Y_V, P.Z_TOP0 - 1, P.H_TOP + 1,
               P.HOLE_TOP)
    z = P.H_TOP - P.METAL_T
    b = hole_z(box(0, P.W, 0, P.D, P.Z_TOP0 + P.TP, z), P.DUCT_X_V, P.DUCT_Y_V, P.Z_TOP0, P.H_TOP + 1, P.HOLE_TOP)
    face = hole_z(box(0, P.W, 0, P.D, z, P.H_TOP), P.DUCT_X_V, P.DUCT_Y_V, z-1, P.H_TOP+1, P.HOLE_TOP)
    for i,(fx, fy) in enumerate([*P.FEET, P.PE_POINT]):
        face = hole_z(face, fx, fy, z-1, P.H_TOP+1, P.BOLT_DIA)
        recess = cq.Workplane("XY").polygon(6,12.25).extrude(6).translate((fx,fy,z-5))
        if i < len(P.FEET):
            core = cyl_z(z - 30, z, fx, fy, 20)
            a = a.cut(core)
            b = b.cut(core)
            add(f"seat_insert_{i+1}", "steel", core.cut(recess), "top")
        else:
            b = b.cut(recess)
        if include_hw:
            bolt = cq.Workplane("XY").polygon(6,11.547).extrude(4).translate((fx,fy,z-4))
            bolt = bolt.union(cyl_z(z,z+20,fx,fy,6))
            add(f"hw_anchor_{i+1}", "steel", bolt, "hardware")
    add("A_top_lower", "A", a, "top")
    add("B_top_upper", "B", b, "top")
    add("metal_plate", "steel", face, "top")

    if include_hw:
        add_hardware(add)
        add_feet_and_ballast(add)
        add_duct(add)
    return parts


def carriage_bolt(y_head: float, y_dir: int, x: float, z: float, length: float) -> cq.Workplane:
    """Carriage bolt along Y: dome head outside at y_head, shank into +y_dir."""
    d = P.BOLT_D
    y_end = y_head + y_dir * length
    shank = cyl_y(min(y_head, y_end), max(y_head, y_end), x, z, d)
    head = cq.Workplane("XZ").sphere(11.0).translate((x, y_head, z)).intersect(
        box(x - 12, x + 12, y_head - (6 if y_dir > 0 else 0), y_head + (0 if y_dir > 0 else 6), z - 12, z + 12))
    s = y_head + y_dir * (P.T + P.W4 + 1.6)          # through G or L (38) + leg (89) + washer
    y0 = min(s, s + y_dir * 8.4)
    nut = cq.Workplane("XZ").polygon(6, 16.5).extrude(-8.4).translate((x, y0, z))
    return shank.union(head).union(nut)


def add_hardware(add) -> None:
    L6 = 6 * P.IN
    # carriage bolts: heads on the outer face of G (aprons) and L (rails), nuts on the leg's inner face
    for e, yg in (("F", P.Y_GF), ("B", P.Y_GB)):
        y_head, ydir = (yg[0], +1) if e == "F" else (yg[1] - CBORE_BOLT, -1)
        for s in "LR":
            x = leg_bolt_x(s)
            for i, z in enumerate(P.Z_BOLT_APRON):
                add(f"hw_bolt_apron_{e}{s}{i}", "hw", carriage_bolt(y_head, ydir, x, z, L6), "frames", COL["zinc"])
            for i, z in enumerate(P.Z_BOLT_RAIL):
                add(f"hw_bolt_rail_{e}{s}{i}", "hw", carriage_bolt(y_head, ydir, x, z, L6), "frames", COL["zinc"])
    # lag screws, side aprons -> legs (X direction)
    for s, (xa, xb) in (("L", P.X_J_L), ("R", P.X_J_R)):
        for yc in P.LEG_YC:
            for i, z in enumerate(P.Z_LAG_SIDE):
                if s == "L":
                    x_h = xa + CBORE_LAG
                    shank = cyl_x(x_h, x_h + P.LAG_SIDE_LEN, yc, z, P.BOLT_D)
                    head = cq.Workplane("YZ").polygon(6, 16.5).extrude(-6.4).translate((x_h, yc, z))
                else:
                    x_h = xb - CBORE_LAG
                    shank = cyl_x(x_h - P.LAG_SIDE_LEN, x_h, yc, z, P.BOLT_D)
                    head = cq.Workplane("YZ").polygon(6, 16.5).extrude(6.4).translate((x_h, yc, z))
                add(f"hw_lag_side_{s}{'F' if yc < P.D / 2 else 'B'}{i}", "hw", shank.union(head), "side_aprons",
                    COL["zinc"])
    # A35 framing angles, leg -> sill, on both X faces of each leg at the bottom
    for s, (xa, xb) in (("L", P.X_LEG_L), ("R", P.X_LEG_R)):
        for yc in P.LEG_YC:
            for face, xf, sgn in (("out", xa, -1), ("in", xb, +1)):
                a = box(min(xf, xf + sgn * 36.5), max(xf, xf + sgn * 36.5), yc - 57, yc + 57, P.Z_SILL1, P.Z_SILL1 + 1.2)
                v = box(min(xf, xf + sgn * 1.2), max(xf, xf + sgn * 1.2), yc - 57, yc + 57, P.Z_SILL1, P.Z_SILL1 + 36.5)
                add(f"hw_a35_{s}{'F' if yc < P.D / 2 else 'B'}_{face}", "hw", a.union(v), "side_aprons", COL["zinc"])
    # casters (Footmaster GD-80F type): plate, body, wheel (trailing 46 mm toward the stand centre), pad down
    for i, (cx, cy) in enumerate(P.CASTERS):
        tag = ("F" if cy < P.D / 2 else "B") + ("L" if cx < P.W / 2 else "R")
        plate = box(cx - 45, cx + 45, cy - 45, cy + 45, P.CASTER_H - 4, P.CASTER_H)
        for dx in (-35, 35):
            for dy in (-35, 35):
                plate = hole_z(plate, cx + dx, cy + dy, P.CASTER_H - 5, P.CASTER_H + 1, 9.0)
        body = cyl_z(40, P.CASTER_H - 4, cx, cy, 70.0)
        trail = 46.0
        sx = 1 if cx < P.W / 2 else -1
        wheel = cq.Workplane("YZ").circle(31.5).extrude(30).translate((cx + sx * trail - 15, cy, 34.5))
        fork = box(cx + sx * trail - 17, cx + sx * trail + 17, cy - 14, cy + 14, 34.5, 60)
        stem = cyl_z(22, 60, cx, cy, 20.0)
        pad = cyl_z(12, 22, cx, cy, 60.0)                 # caster pad kept UP: the steel feet carry the stand
        add(f"hw_caster_{tag}_plate", "hw", plate.union(body), "casters", COL["steel"])
        add(f"hw_caster_{tag}_wheel", "hw", wheel.union(fork), "casters", COL["nylon"])
        add(f"hw_caster_{tag}_pad", "hw", stem.union(pad), "casters", COL["black"])
        for dx in (-35, 35):
            for dy in (-35, 35):
                lag = cyl_z(P.CASTER_H - P.CASTER_LAG[1] * 0 - 4 - 6, P.CASTER_H + P.CASTER_LAG[1] - 4, cx + dx, cy + dy,
                            P.CASTER_LAG[0]).union(
                    cq.Workplane("XY").polygon(6, 12.7).extrude(6).translate((cx + dx, cy + dy, P.CASTER_H - 10)))
                add(f"hw_lag_caster_{tag}_{dx:+.0f}{dy:+.0f}", "hw", lag, "casters", COL["zinc"])


def add_feet_and_ballast(add) -> None:
    F = P.FOOT_HARD
    for fx, fy in P.FEET_HARD:
        tag = ("F" if fy < P.D / 2 else "B") + ("L" if fx < P.W / 2 else "R")
        base = cyl_z(0, 10, fx, fy, F["d1"]).union(cyl_z(10, F["l3"], fx, fy, 30.0))
        hexc = cq.Workplane("XY").polygon(6, F["af"] / 0.866).extrude(8).translate((fx, fy, F["l3"]))
        stud = cyl_z(F["l3"], F["l3"] + F["l1"], fx, fy, F["thread"])
        jam = cq.Workplane("XY").polygon(6, 24 / 0.866).extrude(13).translate((fx, fy, P.Z_BLOCK0 - 13))
        add(f"hw_foot_{tag}_base", "hw", base, "casters", COL["steel"])
        add(f"hw_foot_{tag}_stud", "hw", stud.union(hexc).union(jam), "casters", COL["zinc"])
    b = P.BALLAST
    sx, sy, sz = b["size"]
    add("hw_ballast_bags", "hw", box(b["x"] - sx / 2, b["x"] + sx / 2, b["y"] - sy / 2, b["y"] + sy / 2, P.Z_SHELF1,
                                     P.Z_SHELF1 + sz), "shelf", (0.35, 0.38, 0.42))


def _v(a):
    import math
    n = math.sqrt(sum(c * c for c in a))
    return tuple(c / n for c in a)


def tube(p0, p1, d) -> cq.Workplane:
    """Straight round duct from p0 to p1 (solid, for the renders)."""
    import math
    u = _v(tuple(b - a for a, b in zip(p0, p1)))
    L = math.dist(p0, p1)
    return cq.Workplane(cq.Plane(origin=p0, xDir=_perp(u), normal=u)).circle(d / 2).extrude(L)


def cone(p0, p1, d0, d1) -> cq.Workplane:
    u = _v(tuple(b - a for a, b in zip(p0, p1)))
    w0 = cq.Workplane(cq.Plane(origin=p0, xDir=_perp(u), normal=u)).circle(d0 / 2)
    import math
    return w0.workplane(offset=math.dist(p0, p1)).circle(d1 / 2).loft()


def _perp(u):
    a = (1.0, 0.0, 0.0) if abs(u[0]) < 0.9 else (0.0, 1.0, 0.0)
    c = (u[1] * a[2] - u[2] * a[1], u[2] * a[0] - u[0] * a[2], u[0] * a[1] - u[1] * a[0])
    return _v(c)


def elbow(corner, u, v, d, r) -> tuple[cq.Workplane, tuple, tuple]:
    """90 deg elbow of centreline radius r at the corner of directions u (in) and v (out); returns (solid, start, end)."""
    import math
    s = tuple(c - r * a for c, a in zip(corner, u))
    e = tuple(c + r * b for c, b in zip(corner, v))
    o = tuple(c - r * a + r * b for c, a, b in zip(corner, u, v))
    m = tuple(oc + r * k for oc, k in zip(o, _v(tuple(c - oc for c, oc in zip(corner, o)))))
    path = cq.Wire.assembleEdges([cq.Edge.makeThreePointArc(cq.Vector(*s), cq.Vector(*m), cq.Vector(*e))])
    prof = cq.Workplane(cq.Plane(origin=s, xDir=_perp(u), normal=u)).circle(d / 2)
    return prof.sweep(cq.Workplane().add(path)), s, e


def duct_parts():
    """The exhaust duct inside the stand (owner Q8): list of (name, shape, colour key)."""
    d4, d5 = P.DUCT_D4, P.DUCT_D5
    r4, r5 = P.ELBOW_RD * d4, P.ELBOW_RD * d5
    sp, c1, c2, c3, ex = P.DUCT_PTS
    out = []
    stub_end = (sp[0] - P.STUB_L, sp[1], sp[2])
    out.append(("hw_duct_stub_PPHT_110", tube(sp, stub_end, 110.0), "pp"))
    e1, s1, t1 = elbow(c1, (-1, 0, 0), (0, -1, 0), d4, r4)
    out.append(("hw_duct_4in_elbow_1", e1, "zinc"))
    if s1[0] < stub_end[0]:
        out.append(("hw_duct_4in_spigot_run", tube(stub_end, s1, d4), "zinc"))
    e2, s2, t2 = elbow(c2, (0, -1, 0), (0, 0, -1), d4, r4)
    out.append(("hw_duct_4in_top_run", tube(t1, s2, d4), "zinc"))
    out.append(("hw_duct_4in_elbow_2", e2, "zinc"))
    zi0, zi1 = P.DUCT_Z_INC, P.DUCT_Z_INC - P.INC_L
    out.append(("hw_duct_4in_drop", tube(t2, (c2[0], c2[1], zi0), d4), "zinc"))
    out.append(("hw_duct_increaser_4x5", cone((c2[0], c2[1], zi0), (c2[0], c2[1], zi1), d4, d5), "zinc"))
    e3, s3, t3 = elbow(c3, (0, 0, -1), (1, 0, 0), d5, r5)
    out.append(("hw_duct_5in_drop", tube((c2[0], c2[1], zi1), s3, d5), "zinc"))
    out.append(("hw_duct_5in_elbow_3_low_point", e3, "zinc"))
    run0 = (t3[0], t3[1], t3[2] + P.DUCT_SLOPE * (t3[0] - c3[0]))
    out.append(("hw_duct_5in_run", tube(run0, (ex[0] - 1.0, ex[1], ex[2]), d5), "zinc"))
    zb = P.DUCT_Z_RUN0 + P.DUCT_SLOPE * (P.DRAIN_X - P.DUCT_X_V) - d5 / 2
    out.append(("hw_duct_drain_screw", cyl_z(zb - 8, zb + 2, P.DRAIN_X, P.DUCT_Y_V, 9.0), "steel"))
    for k, hx in enumerate((600.0, 1100.0)):
        zc = P.DUCT_Z_RUN0 + P.DUCT_SLOPE * (hx - P.DUCT_X_V)
        strap = (box(hx - 10, hx + 10, P.DUCT_Y_V - d5 / 2 - 2, P.DUCT_Y_V - d5 / 2, zc, P.Z_TOP0)
                 .union(box(hx - 10, hx + 10, P.DUCT_Y_V + d5 / 2, P.DUCT_Y_V + d5 / 2 + 2, zc, P.Z_TOP0))
                 .union(box(hx - 10, hx + 10, P.DUCT_Y_V - d5 / 2 - 2, P.DUCT_Y_V + d5 / 2 + 2, zc - d5 / 2 - 2,
                            zc - d5 / 2)))
        out.append((f"hw_duct_hanger_{k + 1}", strap, "steel"))
    return out


def add_duct(add) -> None:
    for name, shape, ck in duct_parts():
        add(name, "hw", shape, "duct", COL[ck])


def export(parts, path: Path) -> None:
    asm = cq.Assembly(name="FRM-STD")
    for p in parts:
        asm.add(p["shape"], name=p["name"], color=cq.Color(*p["colour"]))
    path.parent.mkdir(parents=True, exist_ok=True)
    (asm.export if hasattr(asm, "export") else asm.save)(str(path))


def main() -> int:
    parts = build()
    export(parts, HERE / "export" / "FRM-STD.step")
    info = {}
    for p in parts:
        bb = p["shape"].val().BoundingBox()
        info[p["name"]] = dict(letter=p["letter"], group=p["group"], volume_cm3=round(p["shape"].val().Volume() / 1000, 1),
                               bbox=[round(v, 1) for v in (bb.xmin, bb.ymin, bb.zmin, bb.xmax, bb.ymax, bb.zmax)])
    (HERE / "parts.json").write_text(json.dumps(info, indent=1))
    wood = [p for p in parts if p["letter"] != "hw"]
    print(f"FRM-STD: {len(parts)} parts ({len(wood)} wood), export/FRM-STD.step")
    return 0


if __name__ == "__main__":
    sys.exit(main())
