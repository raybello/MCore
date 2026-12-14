#!/usr/bin/env python3
"""PRS-CHK vacuum chuck + wafer nest, parametric (CadQuery 2.x). Writes STEP files next to this script.

    python3.12 -m venv .venv && .venv/bin/pip install cadquery numpy
    .venv/bin/python chk_cad.py > chk_cad_output.txt

Frame ("chuck frame"): origin on the fine-stage axis in the fine-stage seat plane (FST-TOP top face, ICD-08 8.5,
z = 227.4 mm above the granite). X right, Y back (station frame, ICD-08 8.1), Z up.

Parts
  CHK-BOD  chuck body, 6061: Ø80 lapped vacuum seat, concentric grooves, pocketed underside, 3 vee bosses,
           4 locator arms, 2 engraved fiducials, M5 port for the vacuum barb
  CHK-LOC  PEEK edge locator block (x4): vertical contact face at r 50.3 + 45° lead-in chamfer
  COTS     6 x Ø3x12 hardened dowel pins (vees), steel preload disc Ø12x2, M5 barb (simplified)

Checks printed: stack heights, sizes, volumes/masses, interference with the fine-stage FST-TOP (STEP from PRS-FST)
and its 3 balls, interference of every chuck part with the ICD-03 paddle footprint (tines + root, with the
DR-03 ±1.5 mm paddle error) over the descent from Z_s + A to Z_s - 6, and the wafer against the locators.
"""
from __future__ import annotations

import os

import cadquery as cq
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
FST_TOP_STEP = os.path.join(HERE, "../../../fine-stage/02-design/cad/FST-TOP_top-plate.step")
FST_SEAT_Z = 38.54          # FST-TOP top face in the PRS-FST stage frame (fst_cad_output.txt)

# ------------------------------------------------------------------ parameters (mm)
P = dict(
    # fine-stage seat (ICD-08 8.5, PRS-FST design R10) -- inputs, not ours
    ball_d=6.0, ball_pcd=40.0, ball_cz=0.5, ball_az=(90.0, 210.0, 330.0),
    # vees: 2 hardened Ø3 dowel pins per ball, 45° contact
    pin_d=3.0, pin_l=12.0,
    # wafer and stack (ICD-08 allocation 12.6 seat plane -> wafer top, R07)
    wafer_d=100.0, wafer_t=0.525, flat_len=32.5, stack=12.6,
    # body
    seat_d=80.0, top_plate=3.0, rim_w=2.5, centre_boss_d=18.0,
    boss_r0=12.0, boss_r1=28.0, boss_w=14.4, rib_w=3.0,
    groove_r=(10.0, 20.0, 28.0, 37.0), groove_w=1.6, groove_d=0.5, radial_groove_az=180.0,
    relief_r0=16.5, relief_r1=23.5, relief_d=1.8,
    disc_d=12.0, disc_t=2.0, disc_cb=0.5,          # steel preload disc in a 0.5 mm counterbore
    port_r=36.0, port_az=180.0, port_boss_d=8.0, port_tap=4.2, port_depth=4.5, feed_d=1.0,
    fid_r=32.95, fid_az=(45.0, 225.0), fid_arm=1.0, fid_w=0.13, fid_depth=0.05,
    # locators (R03, R08): PEEK blocks outside the paddle footprint
    loc_az=(55.0, 125.0, 225.6, 314.4), loc_u0=50.3, loc_u1=54.8, loc_hw=3.0,
    loc_land=0.6, loc_chamfer=3.0, arm_drop=1.5, arm_t=3.5, arm_u0=36.0,
    loc_screw_u=52.55,
    # ICD-03 paddle footprint in the deck/chuck frame (paddle enters along +Y, Fp = chuck frame)
    tine_x=(43.0, 53.0), tine_y=(-60.0, 45.0), root_y_front=-44.0, dr03=1.5, approach_A=15.0, release_below=6.0,
)
D2R = np.pi / 180
s_pin = 2 * (P["ball_d"] / 2 + P["pin_d"] / 2) * np.sin(45 * D2R)      # pin centre spacing for 45° contact
Z_PIN = P["ball_cz"] + (P["ball_d"] / 2 + P["pin_d"] / 2) * np.cos(45 * D2R)
Z_U = Z_PIN - P["pin_d"] / 2                                             # chuck underside = pin bottoms
Z_T = P["stack"] - P["wafer_t"]                                          # seat top Z_s
Z_CEIL = Z_T - P["top_plate"]
Z_ARM_TOP = Z_T - P["arm_drop"]
Z_ARM_BOT = Z_ARM_TOP - P["arm_t"]


def V(x, y, z):
    return cq.Vector(float(x), float(y), float(z))


def polar(r, az):
    return r * np.cos(az * D2R), r * np.sin(az * D2R)


def radial_box(u0, u1, hw, z0, z1, az, dv=0.0):
    """Box spanning u0..u1 radially, ±hw tangentially (offset dv), z0..z1, rotated to azimuth az."""
    b = cq.Workplane("XY").box(u1 - u0, 2 * hw, z1 - z0, centered=False).translate((u0, dv - hw, z0))
    return b.rotate((0, 0, 0), (0, 0, 1), az)


# ------------------------------------------------------------------ CHK-BOD body
def body():
    r_seat = P["seat_d"] / 2
    b = cq.Workplane("XY").workplane(offset=Z_U).circle(r_seat).extrude(Z_T - Z_U)
    # underside pocket = annulus (centre boss .. rim) minus bosses and ribs, up to the top-plate ceiling
    pocket = (cq.Workplane("XY").workplane(offset=Z_U - 0.1).circle(r_seat - P["rim_w"])
              .circle(P["centre_boss_d"] / 2).extrude(Z_CEIL - Z_U + 0.1))
    keep = None
    for a in P["ball_az"]:
        parts = [radial_box(P["boss_r0"], P["boss_r1"], P["boss_w"] / 2, Z_U - 1, Z_CEIL, a),
                 radial_box(0, r_seat, P["rib_w"] / 2, Z_U - 1, Z_CEIL, a)]
        for p in parts:
            keep = p if keep is None else keep.union(p)
    for a in (30.0, 150.0, 270.0):
        keep = keep.union(radial_box(0, r_seat, P["rib_w"] / 2, Z_U - 1, Z_CEIL, a))
    px, py = polar(P["port_r"], P["port_az"])
    keep = keep.union(cq.Workplane("XY").workplane(offset=Z_U - 1).center(px, py)
                      .circle(P["port_boss_d"] / 2).extrude(Z_CEIL - Z_U + 1))
    b = b.cut(pocket.cut(keep))
    # vees: two pin slots per ball (pins flush with the underside), relief for the ball between the pins
    for a in P["ball_az"]:
        r0 = P["ball_pcd"] / 2 - P["pin_l"] / 2
        for sgn in (-1, 1):
            b = b.cut(radial_box(r0, r0 + P["pin_l"], P["pin_d"] / 2, Z_U - 1, Z_U + P["pin_d"], a, dv=sgn * s_pin / 2))
        b = b.cut(radial_box(P["relief_r0"], P["relief_r1"], (s_pin - P["pin_d"]) / 2, Z_U - 1, Z_U + P["relief_d"], a))
    # preload disc counterbore + M3 tap drill (blind, from below)
    b = b.cut(cq.Workplane("XY").workplane(offset=Z_U - 1).circle(P["disc_d"] / 2 + 0.1).extrude(1 + P["disc_cb"]))
    b = b.cut(cq.Workplane("XY").workplane(offset=Z_U - 1).circle(1.25).extrude(1 + 6.0))
    # vacuum port: M5 tap drill from below, Ø1 feed from the radial groove (at r 36) down into it
    b = b.cut(cq.Workplane("XY").workplane(offset=Z_U - 1).center(px, py).circle(P["port_tap"] / 2).extrude(1 + P["port_depth"]))
    b = b.cut(cq.Workplane("XY").workplane(offset=Z_U + P["port_depth"] - 0.5).center(px, py)
              .circle(P["feed_d"] / 2).extrude(Z_T - Z_U - P["port_depth"] + 1.5))
    # seat grooves: 4 rings + 1 radial
    zg = Z_T - P["groove_d"]
    for r in P["groove_r"]:
        b = b.cut(cq.Workplane("XY").workplane(offset=zg).circle(r + P["groove_w"] / 2).circle(r - P["groove_w"] / 2).extrude(1))
    b = b.cut(radial_box(P["groove_r"][0], P["groove_r"][-1], P["groove_w"] / 2, zg, Z_T + 1, P["radial_groove_az"]))
    # locator arms (joined to the rim, top 1.5 mm below the seat top)
    for a in P["loc_az"]:
        arm = radial_box(P["arm_u0"], P["loc_u1"], P["loc_hw"], Z_ARM_BOT, Z_ARM_TOP, a)
        sx, sy = polar(P["loc_screw_u"], a)
        arm = arm.cut(cq.Workplane("XY").workplane(offset=Z_ARM_BOT - 1).center(sx, sy).circle(1.7).extrude(P["arm_t"] + 2))
        b = b.union(arm)
    # engraved fiducials (crosses) on the land between the r 28 and r 37 grooves
    for a in P["fid_az"]:
        fx, fy = polar(P["fid_r"], a)
        for rot in (0, 90):
            bar = (cq.Workplane("XY").box(2 * P["fid_arm"], P["fid_w"], 2 * P["fid_depth"])
                   .rotate((0, 0, 0), (0, 0, 1), rot).translate((fx, fy, Z_T)))
            b = b.cut(bar)
    return b.val()


# ------------------------------------------------------------------ CHK-LOC PEEK locator block (one, at azimuth a)
def locator(a):
    u0, u1, ch = P["loc_u0"], P["loc_u1"], P["loc_chamfer"]
    z_land = Z_T + P["loc_land"]
    z_top = z_land + ch
    prof = [(u0, Z_ARM_TOP), (u1, Z_ARM_TOP), (u1, z_top), (u0 + ch, z_top), (u0, z_land)]
    blk = (cq.Workplane("XZ").polyline(prof).close().extrude(-P["loc_hw"]).translate((0, -0.0, 0))
           .union(cq.Workplane("XZ").polyline(prof).close().extrude(P["loc_hw"])))
    blk = blk.cut(cq.Workplane("XY").workplane(offset=Z_ARM_TOP - 0.1).center(P["loc_screw_u"], 0).circle(1.25).extrude(4.1))
    return blk.rotate((0, 0, 0), (0, 0, 1), a).val()


def cots():
    pins = []
    for a in P["ball_az"]:
        for sgn in (-1, 1):
            c = cq.Solid.makeCylinder(P["pin_d"] / 2, P["pin_l"], V(P["ball_pcd"] / 2 - P["pin_l"] / 2, sgn * s_pin / 2, Z_PIN), V(1, 0, 0))
            pins.append(c.rotate(V(0, 0, 0), V(0, 0, 1), a))
    disc = cq.Solid.makeCylinder(P["disc_d"] / 2, P["disc_t"], V(0, 0, Z_U + P["disc_cb"] - P["disc_t"]))
    px, py = polar(P["port_r"], P["port_az"])
    hexb = cq.Workplane("XY").workplane(offset=Z_U - 3.0).center(px, py).polygon(6, 8.0 / np.cos(np.pi / 6)).extrude(3.0).val()
    barb = cq.Solid.makeCylinder(1.6, 8.0, V(px, py, Z_U - 11.0))
    return pins, disc, hexb.fuse(barb)


def wafer():
    r = P["wafer_d"] / 2
    yflat = np.sqrt(r ** 2 - (P["flat_len"] / 2) ** 2)
    w = cq.Workplane("XY").workplane(offset=Z_T).circle(r).extrude(P["wafer_t"])
    return w.cut(cq.Workplane("XY").box(200, 50, 10).translate((0, yflat + 25, Z_T))).val(), yflat


def balls():
    out = []
    for a in P["ball_az"]:
        x, y = polar(P["ball_pcd"] / 2, a)
        out.append(cq.Solid.makeSphere(P["ball_d"] / 2, V(x, y, P["ball_cz"])))
    return out


def paddle_keepout():
    """ICD-03 footprint, grown by the DR-03 ±1.5 mm paddle error, swept from Z_s - 6 to Z_s + A + 3."""
    z0, z1 = Z_T - P["release_below"], Z_T + P["approach_A"] + 3.0
    e = P["dr03"]
    k = []
    for sgn in (-1, 1):
        x0, x1 = P["tine_x"][0] - e, P["tine_x"][1] + e
        k.append(cq.Workplane("XY").box(x1 - x0, P["tine_y"][1] - P["tine_y"][0], z1 - z0, centered=False)
                 .translate((x0 if sgn > 0 else -x1, P["tine_y"][0], z0)).val())
    yr = P["root_y_front"] + e
    k.append(cq.Workplane("XY").box(2 * (P["tine_x"][1] + e), yr - (-80), z1 - z0, centered=False)
             .translate((-(P["tine_x"][1] + e), -80, z0)).val())
    return k


def vol(s):
    return s.Volume()


def inter(a, b):
    try:
        return a.intersect(b).Volume()
    except Exception:  # noqa: BLE001
        return float("nan")


def main():
    bod = body()
    locs = [locator(a) for a in P["loc_az"]]
    pins, disc, barb = cots()
    waf, yflat = wafer()
    bl = balls()
    fst_top = cq.importers.importStep(FST_TOP_STEP).val().translate(V(0, 0, -FST_SEAT_Z))

    print("PRS-CHK CAD (chuck frame: origin on axis in the fine-stage seat plane, z = 227.4 mm above granite)")
    print(f"pin centre spacing {s_pin:.3f} mm, pin centre z {Z_PIN:.3f}, chuck underside z {Z_U:.3f}, "
          f"seat top Z_s {Z_T:.3f}, top-plate ceiling {Z_CEIL:.3f}, wafer top {Z_T + P['wafer_t']:.3f} "
          f"-> H_w = {227.4 + Z_T + P['wafer_t']:.1f} mm above granite")
    print(f"locator arm top {Z_ARM_TOP:.3f}, locator land top {Z_T + P['loc_land']:.3f}, locator top {Z_T + P['loc_land'] + P['loc_chamfer']:.3f} "
          f"({P['loc_land'] + P['loc_chamfer'] - P['wafer_t']:.3f} above the wafer top)")
    print(f"disc bottom z {Z_U + P['disc_cb'] - P['disc_t']:.3f} -> gap to the flush magnet {Z_U + P['disc_cb'] - P['disc_t']:.3f} mm (shim to 0.5)")
    print(f"wafer flat at y = {yflat:.2f} mm (+Y)")

    dens = {"6061": 2.70e-3, "PEEK": 1.32e-3, "steel": 7.85e-3}
    rows = [("CHK-BOD body", bod, "6061", 1)] + [("CHK-LOC locator", locs[0], "PEEK", 4)]
    m_total = 0.0
    for name, s, mat, n in rows:
        bb = s.BoundingBox()
        m = vol(s) * dens[mat] * n
        m_total += m
        print(f"{name:18s} valid={s.isValid()} bbox {bb.xlen:6.1f} x {bb.ylen:6.1f} x {bb.zlen:5.2f} mm  volume {vol(s) / 1e3:6.2f} cm3 x{n}  mass {m:5.1f} g ({mat})")
    m_pins = sum(vol(p) for p in pins) * dens["steel"]
    m_disc = vol(disc) * dens["steel"]
    print(f"vee pins x6 {m_pins:.1f} g, preload disc {m_disc:.1f} g (steel); barb, screws: see calcs (datasheet/estimate)")
    print(f"modelled mass (body + locators + pins + disc) {m_total + m_pins + m_disc:.1f} g")
    cad_bb = bod.fuse(*locs).BoundingBox()
    print(f"assembly bbox x {cad_bb.xmin:.2f}..{cad_bb.xmax:.2f}, y {cad_bb.ymin:.2f}..{cad_bb.ymax:.2f}, z {cad_bb.zmin:.3f}..{cad_bb.zmax:.3f}")

    # centre of mass of the body (for the fine-stage payload)
    com = cq.Shape.centerOfMass(bod)
    print(f"body centre of mass ({com.x:.2f}, {com.y:.2f}, {com.z:.2f}) mm")

    print("interference checks (mm3, 0 = clear):")
    chk = [("body x FST-TOP", bod, fst_top), ("body x balls", bod, bl[0].fuse(*bl[1:])),
           ("pins x FST-TOP", pins[0].fuse(*pins[1:]), fst_top), ("disc x FST-TOP", disc, fst_top),
           ("barb x FST-TOP", barb, fst_top), ("body x pins (pressed, expect 0)", bod, pins[0].fuse(*pins[1:])),
           ("wafer x locators", waf, locs[0].fuse(*locs[1:])), ("wafer x body", waf, bod)]
    ko = paddle_keepout()
    kos = ko[0].fuse(*ko[1:])
    every = bod.fuse(*locs, *pins, disc, barb)
    chk.append(("all chuck parts x paddle footprint (±1.5 mm)", every, kos))
    for name, a, b in chk:
        print(f"   {name:48s} {inter(a, b):10.4f}")
    # ball-pin tangency
    worst = 0.0
    for a in P["ball_az"]:
        bx, by = polar(P["ball_pcd"] / 2, a)
        for sgn in (-1, 1):
            tx, ty = np.array(polar(1, a + 90)) * sgn * s_pin / 2
            d = np.hypot(np.hypot(tx, ty), Z_PIN - P["ball_cz"])
            worst = max(worst, abs(d - 3.0 - 1.5))
    print(f"ball-to-pin axis distance error {worst * 1e3:.3f} um (0 = tangent at 45°)")
    # clearance of every locator corner to the paddle footprint (2D)
    for a in P["loc_az"]:
        cs = []
        for u in (P["loc_u0"], P["loc_u1"]):
            for v in (-P["loc_hw"], P["loc_hw"]):
                c, s = np.cos(a * D2R), np.sin(a * D2R)
                cs.append((u * c - v * s, u * s + v * c))
        xs = max(abs(x) for x, _ in cs)
        ymin = min(y for _, y in cs)
        print(f"   locator az {a:5.1f}: max |x| {xs:5.2f} (tine edge 43 - 1.5 = 41.5), min y {ymin:6.2f} (root -44 + 1.5 = -42.5)")

    for name, s in [("CHK-BOD_chuck-body", bod), ("CHK-LOC_locator", locator(0.0))]:
        cq.exporters.export(cq.Workplane().add(s), os.path.join(HERE, f"{name}.step"))
    asm = cq.Assembly(name="PRS-CHK")
    asm.add(bod, name="CHK-BOD", color=cq.Color(0.75, 0.75, 0.78))
    for i, l in enumerate(locs):
        asm.add(l, name=f"CHK-LOC-{i + 1}", color=cq.Color(0.85, 0.75, 0.55))
    for i, p in enumerate(pins):
        asm.add(p, name=f"PIN-{i + 1}", color=cq.Color(0.3, 0.3, 0.3))
    asm.add(disc, name="DISC", color=cq.Color(0.3, 0.3, 0.3))
    asm.add(barb, name="BARB", color=cq.Color(0.8, 0.65, 0.2))
    asm.add(waf, name="WAFER", color=cq.Color(0.35, 0.35, 0.55))
    asm.add(fst_top, name="FST-TOP (ref)", color=cq.Color(0.6, 0.6, 0.6))
    for i, b in enumerate(bl):
        asm.add(b, name=f"FST-BALL-{i + 1} (ref)", color=cq.Color(0.2, 0.2, 0.2))
    asm.save(os.path.join(HERE, "PRS-CHK_assembly.step"))
    print("wrote CHK-BOD_chuck-body.step, CHK-LOC_locator.step (at azimuth 0), PRS-CHK_assembly.step")


if __name__ == "__main__":
    main()
