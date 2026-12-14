#!/usr/bin/env python3
"""ARM-ATC tool changer CAD (CadQuery 2.8, tools/requirements.txt). Run from anywhere:

    python3 atc_cad.py > atc_cad_output.txt   # writes cad/*.step, cad/export/ARM-ATC.step, cad_report.json

All dimensions come from ../calcs/atc_params.py. Frame Fm (ADR-0018 "own local frame"): origin on the changer axis
in interface T (master bottom face = tool-plate pad tops), +Z toward the arm flange, +X = flange x. Bought parts are
simplified envelopes named "(COTS, simplified)". build(phi, ...) is also the sweep function for tools/render.py gif.
"""
import json
import math
import sys
from pathlib import Path

import cadquery as cq

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "calcs"))
import atc_params as P  # noqa: E402

EXPORT = HERE / "export"
EXPORT.mkdir(exist_ok=True)
DENS = {"6061": 2.70, "7075": 2.81, "steel": 7.85, "FR4": 1.85, "COTS": None}


def cyl(r, z0, z1, x=0.0, y=0.0):
    return cq.Workplane("XY").workplane(offset=z0).center(x, y).circle(r).extrude(z1 - z0)


def ring(r0, r1, z0, z1):
    return cyl(r1, z0, z1).cut(cyl(r0, z0 - 1, z1 + 1))


def box(x0, x1, y0, y1, z0, z1):
    return cq.Workplane("XY").box(x1 - x0, y1 - y0, z1 - z0, centered=False).translate((x0, y0, z0))


def sector(r0, r1, a0, a1, z0, z1):
    """Annular sector between angles a0 < a1 (deg)."""
    n = max(4, int((a1 - a0) / 3))
    pts = [(r1 * math.cos(math.radians(a0 + (a1 - a0) * i / n)), r1 * math.sin(math.radians(a0 + (a1 - a0) * i / n)))
           for i in range(n + 1)]
    pts += [(r0 * math.cos(math.radians(a1 - (a1 - a0) * i / n)), r0 * math.sin(math.radians(a1 - (a1 - a0) * i / n)))
            for i in range(n + 1)]
    return cq.Workplane("XY").workplane(offset=z0).polyline(pts).close().extrude(z1 - z0)


def polar(r, a):
    return r * math.cos(math.radians(a)), r * math.sin(math.radians(a))


def rot(wp, deg):
    return wp.rotate((0, 0, 0), (0, 0, 1), deg)


# ---------------------------------------------------------------- made parts
def _wedge_rot(wp):
    """Rotate a shape built about the z axis at z = L_ATC so its axis follows the wedge-face normal."""
    return wp.rotate((0, 0, P.L_ATC), (0, 1, P.L_ATC), P.WEDGE_DEG)


def housing_lower():
    """M06: lower cup z 11..22, bottom wall (ring up-stop, crank window, base screws), 9 mm pocket from the top."""
    z0, z1 = P.HOUS_Z[0], P.HOUS_SPLIT
    h = cyl(P.R_MAX, z0, z1).cut(cyl(P.R_MAX - P.HOUS_WALL, z0 + P.HOUS_BOT_T, z1 + 1))
    for a in P.JOINT_ANG:
        x, y = polar(P.JOINT_R, a)
        h = h.union(cyl(3.0, z0 + P.HOUS_BOT_T, z1, x, y)).cut(cyl(1.05, z0 + P.HOUS_BOT_T, z1 + 1, x, y))
    h = h.cut(cyl(P.CRANK_WIN_R, z0 - 1, z0 + P.HOUS_BOT_T + 1, P.MOTOR_AXIS_R, 0))      # crank window
    for a in P.POST_ANG:                                                                 # base screws M3
        x, y = polar(P.POST_R, a)
        h = h.cut(cyl(1.25, z0 - 1, z0 + P.HOUS_BOT_T + 1, x, y))
    return h


def housing():
    """M01: upper cup z 22..33.3 (9 mm pocket from below) + 5 deg wedge boss with the flange face, Ø14 spigot and
    6 x M3 normal to the face; fittings, gland and joint screws on the flat top."""
    z0, zt = P.HOUS_SPLIT, P.HOUS_TOP_Z
    h = cyl(P.R_MAX, z0, zt).cut(cyl(P.R_MAX - P.HOUS_WALL, z0 - 1, zt - P.HOUS_TOP_T))
    for a in P.JOINT_ANG:
        x, y = polar(P.JOINT_R, a)
        h = h.union(cyl(3.0, z0, zt, x, y)).cut(cyl(1.4, z0 - 1, zt + 1, x, y))
    boss = cyl(P.WEDGE_BOSS_R, zt - 0.5, P.L_ATC + 5)
    cutter = _wedge_rot(cq.Workplane("XY").box(200, 200, 100).translate((0, 0, P.L_ATC + 50)))
    h = h.union(boss.cut(cutter))
    h = h.union(_wedge_rot(cyl(P.FLANGE_SPIGOT_D / 2 - 0.01, P.L_ATC - 0.5, P.L_ATC + P.SPIGOT_H)))
    for i in range(P.FLANGE_BOLT_N):                                                     # 6 x M3 to the flange
        x, y = polar(P.FLANGE_BOLT_PCD / 2, 30 + 60 * i)
        h = h.cut(_wedge_rot(cyl(1.7, P.L_ATC - 8, P.L_ATC + 1, x, y)))
    for a in (135.0, 165.0):                                                             # M5 push-in fittings U1/U2
        x, y = polar(24.5, a)
        h = h.cut(cyl(2.1, zt - P.HOUS_TOP_T - 1, zt + 1, x, y))
    x, y = polar(24.0, 215.0)                                                            # cable gland M8
    h = h.cut(cyl(3.5, zt - P.HOUS_TOP_T - 1, zt + 1, x, y))
    return h


def base():
    z0, z1 = P.BASE_Z
    b = cyl(P.BASE_R, z0, z1).union(ring(P.BASE_R - 0.5, P.FLANGE_SEAT_R, *P.FLANGE_SEAT_Z))
    for a in P.POST_ANG:
        x, y = polar(P.POST_R, a)
        b = b.union(cyl(P.POST_D / 2, z1, P.HOUS_Z[0], x, y)).cut(cyl(1.25, z0 - 1, P.HOUS_Z[0] + 1, x, y))
    for a in P.PIN_ANG:                                                                  # pin holes (press, Ø4 m6)
        x, y = polar(P.PIN_PCD / 2, a)
        b = b.cut(cyl(P.PIN_D / 2, z0 - 1, z0 + P.PIN_LEN - P.PIN_OUT, x, y))
    sx, sy = P.SPRING_PIN_STRIP_XY
    b = b.cut(box(sx - 8.75, sx + 8.75, sy - 3.5, sy + 3.5, z0 - 1, z1 + 1))           # spring-pin strip window
    b = b.cut(box(-17, 17, -14, 12, z1 - 1.6, z1 + 1))                                   # PCB pocket (1.6 mm)
    for (x, y) in P.PORTS.values():                                                      # port bores + O-ring glands
        b = b.cut(cyl(P.PORT_BORE / 2, z0 - 1, z1 + 1, x, y))
        b = b.cut(ring(0.37, 1.45, z0 - 1, z0 + 0.57).translate((x, y, 0)))
    return b


def latch_ring(phi):
    r = ring(P.RING_R_IN_LOW, P.RING_R_OUT, P.RING_Z[0], P.SPRING_Z[1])
    r = r.union(ring(P.RING_R_SHOULDER, P.RING_R_OUT, P.SPRING_Z[1], P.RING_Z[1]))
    tab = sector(P.SLOT_TAB_R[0] - 1.0, P.RING_R_SHOULDER + 0.5, -6, 6, 9.0, P.RING_Z[1])
    r = r.union(tab).cut(box(P.SLOT_TAB_R[0], P.SLOT_TAB_R[1], -1.6, 1.6, 8.0, 12.0))   # radial slot 3.2 wide
    return rot(r, phi)


def inserts(phi):
    """3 lug inserts; leading RAMP_W deg (toward +angle) lowered by RAMP_RISE (drawn as a step)."""
    out = []
    for k in range(3):
        c = P.insert_centre(phi) + 120 * k
        a0, a1 = c - P.INS_W / 2, c + P.INS_W / 2
        dwell = sector(P.INS_R[0], P.INS_R[1], a0, a1 - P.RAMP_W, P.INS_Z[0], P.INS_Z[1])
        ramp = sector(P.INS_R[0], P.INS_R[1], a1 - P.RAMP_W, a1, P.INS_Z[0], P.INS_Z[1] - P.RAMP_RISE)
        ins = dwell.union(ramp)
        cone = cq.Solid.makeCone(P.INS_R[0] - 0.01, P.INS_R[0] + P.CHAMFER_IN, P.CHAMFER_IN,
                                 cq.Vector(0, 0, P.INS_Z[0]), cq.Vector(0, 0, 1))
        ins = ins.cut(cq.Workplane().add(cone))
        out.append(ins)
    return out


def crank(phi):
    # psi for a ring angle phi (monotonic branch through psi = 0): invert phi_of_psi numerically
    lo, hi = -105.07, 105.07
    for _ in range(60):
        mid = (lo + hi) / 2
        if P.phi_of_psi(mid) < phi:
            lo = mid
        else:
            hi = mid
    psi = (lo + hi) / 2
    px, py = P.MOTOR_AXIS_R + P.CRANK_E * math.cos(math.radians(psi)), P.CRANK_E * math.sin(math.radians(psi))
    arm = cq.Workplane("XY").workplane(offset=11.2).center(P.MOTOR_AXIS_R, 0).circle(2.5).extrude(1.6)
    arm = arm.union(cq.Workplane("XY").workplane(offset=11.2).center(px, py).circle(2.2).extrude(1.6))
    mx, my = (P.MOTOR_AXIS_R + px) / 2, (py) / 2
    ln = math.hypot(px - P.MOTOR_AXIS_R, py)
    ang = math.degrees(math.atan2(py, px - P.MOTOR_AXIS_R))
    arm = arm.union(cq.Workplane("XY").box(ln, 4.0, 1.6).rotate((0, 0, 0), (0, 0, 1), ang).translate((mx, my, 12.0)))
    arm = arm.union(cyl(1.5, 9.4, 11.2, px, py))                                        # Ø3 crank pin in the slot
    return arm, psi


def tool_plate():
    t = cyl(P.TP_R, P.TP_BOT, P.TP_TOP)
    for a in P.LUG_ANG:
        t = t.union(sector(P.LUG_R[0] - 0.5, P.LUG_R[1], a - P.LUG_W / 2, a + P.LUG_W / 2, P.TP_TOP - P.LUG_T, P.TP_TOP))
    for a in P.PAD_ANG:
        x, y = polar(P.PAD_R, a)
        t = t.union(cyl(P.PAD_D / 2, P.TP_TOP, 0.0, x, y))
    for a in P.PIN_ANG:                                                                  # radial slots, 4 H7
        s = box(P.SLOT_R0, P.TP_R + 1, -P.SLOT_W / 2, P.SLOT_W / 2, P.TP_BOT - 1, 1)
        t = t.cut(rot(s, a))
    sx, sy = P.SPRING_PIN_STRIP_XY
    t = t.cut(box(sx - 8.5, sx + 8.5, sy - 3.25, sy + 3.25, P.TP_TOP - 1.0, P.TP_TOP + 0.1))  # pad PCB pocket 1.0
    for sx_, sy_ in ((1, 1), (1, -1), (-1, 1), (-1, -1)):
        t = t.cut(cyl(1.25, P.TP_BOT - 1, P.TP_TOP + 1, sx_ * P.TP_SCREW[0], sy_ * P.TP_SCREW[1]))
    return t


# ---------------------------------------------------------------- COTS envelopes
def cots(phi, ring_dz=0.0):
    c = {}
    for i, a in enumerate(P.PIN_ANG):
        x, y = polar(P.PIN_PCD / 2, a)
        pin = cyl(P.PIN_D / 2, -P.PIN_OUT + P.PIN_CONE, P.PIN_LEN - P.PIN_OUT, x, y)
        cone = cq.Solid.makeCone(P.PIN_D / 2 - P.PIN_CONE * math.tan(math.radians(30)), P.PIN_D / 2, P.PIN_CONE,
                                 cq.Vector(x, y, -P.PIN_OUT), cq.Vector(0, 0, 1))
        c[f"ATC-C01 locating pin {i + 1} (COTS, simplified)"] = (pin.union(cq.Workplane().add(cone)), "steel")
    c["ATC-C02 wave spring + ATC-C03 thrust bearing (COTS, simplified)"] = (
        ring(25.3, 27.9, P.SPRING_Z[0], P.SPRING_Z[1] + ring_dz), "steel")
    # worm gearmotor lying in the cavity: motor can along -Y from the gearbox, output shaft down at (R, 0)
    gm = box(P.MOTOR_AXIS_R - 6, P.MOTOR_AXIS_R + 6, -6, 6, 14.0, 26.0)          # worm gearbox, shaft down
    gm = gm.union(cq.Workplane("YZ").workplane(offset=1.0).center(0, 20).circle(5.0).extrude(P.MOTOR_AXIS_R - 7))
    gm = gm.union(cyl(1.5, 12.8, 14.0, P.MOTOR_AXIS_R, 0))
    c["ATC-C04 worm gearmotor (COTS, simplified)"] = (gm, "COTS")
    sx, sy = P.SPRING_PIN_STRIP_XY
    sp = box(sx - 8.0, sx + 8.0, sy - 3.0, sy + 3.0, 0.5, P.BASE_Z[1] - 1.6)
    for i in range(6):
        for j in (-1, 1):
            sp = sp.union(cyl(0.5, -1.0, 0.5, sx - 6.35 + 2.54 * i, sy + 1.27 * j))
    c["ATC-C05 spring-pin strip 2x6 (COTS, simplified)"] = (sp, "COTS")
    pcb = box(-17, 17, -14, 12, P.BASE_Z[1] - 1.6, P.BASE_Z[1])
    c["ATC-J01 master PCB (simplified)"] = (pcb, "FR4")
    for k, a in enumerate((135.0, 165.0)):
        x, y = polar(24.5, a)
        c[f"ATC-C06 push-in fitting U{k + 1} (COTS, simplified)"] = (cyl(3.6, P.HOUS_TOP_Z, P.HOUS_TOP_Z + 10.0, x, y),
                                                                     "COTS")
    x, y = polar(24.0, 215.0)
    c["ATC-C07 cable gland M8 (COTS, simplified)"] = (cyl(5.0, P.HOUS_TOP_Z, P.HOUS_TOP_Z + 8.0, x, y), "COTS")
    return c


def build(phi=P.PHI_LOCK, plate=True, plate_dz=0.0):
    """List of (name, Workplane, material) at ring angle phi. The ring hangs DELTA lower when a plate is locked."""
    ring_dz = -P.DELTA if (plate and phi >= 1.0 and plate_dz == 0.0) else 0.0
    parts = [("ATC-M01 housing top (wedge)", housing(), "6061"), ("ATC-M06 housing lower cup", housing_lower(), "6061"),
             ("ATC-M02 base", base(), "6061"),
             ("ATC-M03 latch ring", latch_ring(phi).translate((0, 0, ring_dz)), "6061")]
    for k, ins in enumerate(inserts(phi)):
        parts.append((f"ATC-M04 lug insert {k + 1}", ins.translate((0, 0, ring_dz)), "6061"))
    cr, _ = crank(phi)
    parts.append(("ATC-M05 crank", cr, "6061"))
    for n, (s, m) in cots(phi, ring_dz).items():
        parts.append((n, s, m))
    if plate:
        parts.append(("ATC-TP tool plate", tool_plate().translate((0, 0, plate_dz)), "6061"))
    return parts


def sweep(phi=0.0):
    """tools/render.py gif --script hook: the latch from OPEN to LOCKED, no tool plate."""
    return [(n, s) for n, s, _ in build(phi, plate=False)]


def couple(dz=0.0):
    """tools/render.py gif --script hook: the master (ring OPEN) coming down onto a tool plate."""
    return [(n, s.translate((0, 0, dz)) if not n.startswith("ATC-TP") else s) for n, s, _ in build(P.PHI_OPEN)]


def asm_of(parts, name):
    a = cq.Assembly(name=name)
    for n, s, _ in parts:
        a.add(s, name=n)
    return a


if __name__ == "__main__":
    report = {"parts": {}}
    locked = build(P.PHI_LOCK)
    exported = set()
    for n, s, m in locked:
        bb = s.val().BoundingBox()
        vol = s.val().Volume()
        g = vol * DENS[m] / 1000 if DENS.get(m) else None
        report["parts"][n] = {"material": m, "volume_mm3": round(vol, 1), "mass_g": None if g is None else round(g, 1),
                              "bbox": [round(v, 2) for v in (bb.xmin, bb.xmax, bb.ymin, bb.ymax, bb.zmin, bb.zmax)]}
        key = n.split(" ")[0]
        if "COTS" not in n and key not in exported and m != "FR4":
            cq.exporters.export(s, str(HERE / f"ARM-ATC-{key[4:]}.step"))
            exported.add(key)
        print(f"{n:62s} {m:6s} vol {vol:9.1f} mm3  mass {('-' if g is None else f'{g:6.1f} g'):>9s}  "
              f"x {bb.xmin:6.1f}..{bb.xmax:6.1f}  y {bb.ymin:6.1f}..{bb.ymax:6.1f}  z {bb.zmin:6.1f}..{bb.zmax:6.1f}")
    asm_of(locked, "ARM-ATC").export(str(EXPORT / "ARM-ATC.step"))
    asm_of(build(P.PHI_OPEN, plate=False), "ARM-ATC-open").export(str(HERE / "ARM-ATC_open_no-plate.step"))
    asm_of(build(P.PHI_OPEN, plate=True, plate_dz=-12.0), "ARM-ATC-open-approach").save(
        str(HERE / "ARM-ATC_open_approach.step"))

    # envelope checks (R07): radius of every master part in its bottom 40 mm (z <= 40)
    whole = asm_of([p for p in locked if not p[0].startswith("ATC-TP")], "m").toCompound()
    sec = whole.intersect(cq.Solid.makeCylinder(80, 40.0 - (-10.0), cq.Vector(0, 0, -10.0)))
    bb = sec.BoundingBox()
    rmax = max(abs(bb.xmin), abs(bb.xmax), abs(bb.ymin), abs(bb.ymax))
    report["envelope"] = {"bottom40_bbox_half": round(rmax, 2), "zmin": round(whole.BoundingBox().zmin, 2),
                          "zmax": round(whole.BoundingBox().zmax, 2)}
    m_master = sum(v["mass_g"] or 0 for k, v in report["parts"].items() if not k.startswith("ATC-TP"))
    report["mass_made_master_g"] = round(m_master, 1)
    report["mass_tool_plate_g"] = report["parts"]["ATC-TP tool plate"]["mass_g"]
    print(f"\nmaster made parts + pins + spring + PCB: {m_master:.1f} g (COTS motor, strip, fittings, gland: see calcs I)")
    print(f"tool plate ATC-TP: {report['mass_tool_plate_g']} g")
    print(f"master below z = 40 mm (bottom 40 mm above interface T): bounding half-width {rmax:.2f} mm (R07 <= 30)")
    print(f"master z range {report['envelope']['zmin']} .. {report['envelope']['zmax']} (flange face at {P.L_ATC})")
    (HERE / "cad_report.json").write_text(json.dumps(report, indent=1))
    print("wrote export/ARM-ATC.step (LOCKED, plate coupled), ARM-ATC_open_no-plate.step, ARM-ATC_open_approach.step, "
          "part STEPs, cad_report.json")
