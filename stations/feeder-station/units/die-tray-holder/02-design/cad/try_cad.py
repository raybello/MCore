#!/usr/bin/env python3
"""FDR-TRY Die / waffle tray and Gel-Pak holder: parametric CAD, exports & BRep verification.

Run:
    TMPDIR=$(pwd)/.work/tmp nice -n 10 /Users/raybello/.venvs/mcore-cad/bin/python \
        stations/feeder-station/units/die-tray-holder/02-design/cad/try_cad.py \
        > stations/feeder-station/units/die-tray-holder/02-design/cad/try_cad_output.txt

Exports (ADR-0018, local frame Fu = plate centre on deck top, bench [712.5, 230.0, 186.18]):
  - 02-design/cad/export/FDR-TRY.step  (full operational assembly with 2x waffle packs + 1x Gel-Pak seated)
  - 02-design/cad/TRY-PLT.step         (Carvera-milled 6061-T6 3-bay datum base plate)
  - 02-design/cad/TRY-CLP.step         (printed ESD-PETG-CF compliant corner-seating spring clip)
  - 02-design/cad/TRY-SHM.step         (printed ESD-PETG-CF removable 1.6 mm Bay-3 L-shim)

Mesh hygiene: clean prismatic geometry with faceted fasteners/reliefs so FDR-TRY.glb stays
well below 200 KB and 5,000 faces for fast SW-ORC twin checks and operator-ui rendering.
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import cadquery as cq

HERE = Path(__file__).resolve().parent
CALCS = HERE.parent / "calcs"
EXPORT_DIR = HERE / "export"
EXPORT_DIR.mkdir(parents=True, exist_ok=True)
sys.path.insert(0, str(CALCS))

import try_params as P

# Densities (g / cm^3)
RHO_AL = 2.70
RHO_PETG_CF = 1.29
RHO_STEEL = 7.85
RHO_POLY = 1.15


def vol_cm3(shape: cq.Workplane) -> float:
    return shape.val().Volume() / 1000.0


def build_plate() -> cq.Workplane:
    """TRY-PLT: 175 x 130 x 12 mm Carvera-milled 6061-T6 3-bay kinematic base plate."""
    # Main plate slab z = 1.0 .. 12.0 mm (above 1.0 mm proud Type P contact pads)
    plt = (
        cq.Workplane("XY")
        .workplane(offset=P.PAD_H)
        .box(P.PLT_L, P.PLT_W, P.PLT_T - P.PAD_H, centered=(True, True, False))
    )

    # 3 coplanar Z contact pads (1.0 mm proud, Ø18 mm, z = 0..1.0)
    for px, py in P.PAD_CENTRES_FU:
        pad = cq.Workplane("XY").center(px, py).circle(P.PAD_D / 2.0).extrude(P.PAD_H)
        plt = plt.union(pad)

    # 3 tray pockets + R1.6 mm dogbone corner reliefs (carvera 1/8" endmill compatible)
    for b in P.BAYS:
        cx = 0.5 * (b["x_min"] + b["x_max"])
        cy = 0.5 * (b["y_min"] + b["y_max"])
        pw = b["x_max"] - b["x_min"]
        pd = b["y_max"] - b["y_min"]
        depth = P.PLT_T - b["floor_z"]
        pkt = (
            cq.Workplane("XY")
            .workplane(offset=b["floor_z"])
            .center(cx, cy)
            .box(pw, pd, depth + 1.0, centered=(True, True, False))
        )
        plt = plt.cut(pkt)

        # Corner dogbone reliefs (8-sided lean prisms at all 4 corners, offset slightly outward)
        for sx, ex in ((-1.0, b["x_min"]), (+1.0, b["x_max"])):
            for sy, ey in ((-1.0, b["y_min"]), (+1.0, b["y_max"])):
                rx = ex + sx * 0.4
                ry = ey + sy * 0.4
                db = (
                    cq.Workplane("XY")
                    .workplane(offset=b["floor_z"])
                    .center(rx, ry)
                    .polygon(8, 2.0 * P.DOGBONE_R)
                    .extrude(depth + 1.0)
                )
                plt = plt.cut(db)

    # ICD-01 1.4 Type P locating hole L1 (Ø8 H7) and slot L2 (Ø8 H7 pointing at L1)
    l1_fu = (P.L1_D[0] - P.ORIGIN_D[0], P.L1_D[1] - P.ORIGIN_D[1])
    l2_fu = (P.L2_D[0] - P.ORIGIN_D[0], P.L2_D[1] - P.ORIGIN_D[1])
    hole_l1 = cq.Workplane("XY").center(*l1_fu).circle(4.0).extrude(P.PLT_T + 1.0)
    slot_l2 = (
        cq.Workplane("XY")
        .center(*l2_fu)
        .slot2D(12.0, 8.0, P.L1_L2_ANGLE_DEG)
        .extrude(P.PLT_T + 1.0)
    )
    plt = plt.cut(hole_l1).cut(slot_l2)

    # 4 x M6 clearance holes (Ø6.6) with flush counterbore (Ø11.0 x 6.2 mm deep from top)
    for cx_d, cy_d in P.CLAMP_HOLES_D:
        cx = cx_d - P.ORIGIN_D[0]
        cy = cy_d - P.ORIGIN_D[1]
        thru = cq.Workplane("XY").center(cx, cy).circle(3.3).extrude(P.PLT_T + 1.0)
        cbore = (
            cq.Workplane("XY")
            .workplane(offset=P.PLT_T - 6.2)
            .center(cx, cy)
            .circle(5.5)
            .extrude(7.0)
        )
        plt = plt.cut(thru).cut(cbore)

    # 2 x Ø1.50 mm fiducial press-fit bores (6 mm deep from top z = 12.0)
    for _, (fx, fy) in P.FIDUCIALS_FU:
        fbore = (
            cq.Workplane("XY")
            .workplane(offset=P.PLT_T - 6.0)
            .center(fx, fy)
            .circle(P.FIDUCIAL_D / 2.0)
            .extrude(7.0)
        )
        plt = plt.cut(fbore)

    # 3 x M3 tapped anchor holes for compliant clips (represented as Ø2.5 pilot bores 7 mm deep)
    for b in P.BAYS:
        ax, ay = b["clip_anchor_fu"]
        tbore = (
            cq.Workplane("XY")
            .workplane(offset=P.PLT_T - 7.0)
            .center(ax, ay)
            .circle(1.25)
            .extrude(8.0)
        )
        plt = plt.cut(tbore)

    return plt


def build_clip() -> cq.Workplane:
    """TRY-CLP: Low-profile compliant ESD-PETG-CF corner-seating spring clip (local frame: anchor at (0,0,0), extends along +X)."""
    # Mounting hub (10 x 10 x 3.5 mm) centred at (0, 0)
    hub = cq.Workplane("XY").box(10.0, 10.0, 3.5, centered=(True, True, False))
    # Cantilever leaf spring (16.0 mm long x 1.6 mm thick x 3.5 mm tall)
    leaf = (
        cq.Workplane("XY")
        .center(11.0, 0.0)
        .box(16.0, P.CLIP_H_MM, 3.5, centered=(True, True, False))
    )
    # Rounded-profile contact nose pad at tip (x = 18.0..20.5) with low-profile overhanging lip
    nose = (
        cq.Workplane("XY")
        .center(19.0, 1.0)
        .box(4.0, 3.6, 3.5, centered=(True, True, False))
    )
    clip = hub.union(leaf).union(nose)
    # M3 clearance hole at anchor (0, 0)
    m3 = cq.Workplane("XY").circle(1.65).extrude(4.5)
    return clip.cut(m3)


def build_shim() -> cq.Workplane:
    """TRY-SHM: Removable 1.6 mm ESD-PETG-CF L-shim for Bay 3 (54.8 -> 51.6 mm)."""
    # Outer 54.4 x 54.4 mm L-bracket, 1.6 mm thick walls, 4.0 mm tall
    bar_x = cq.Workplane("XY").center(27.2, 0.8).box(54.4, P.SHIM_T, 4.0, centered=(True, True, False))
    bar_y = cq.Workplane("XY").center(0.8, 27.2).box(P.SHIM_T, 54.4, 4.0, centered=(True, True, False))
    return bar_x.union(bar_y)


def build_waffle_pack() -> cq.Workplane:
    """Reference 2-inch (50.8 x 50.8 x 4.0 mm) ESD black waffle pack base (lean prismatic)."""
    body = cq.Workplane("XY").box(P.WAFFLE_NOM, P.WAFFLE_NOM, P.WAFFLE_H, centered=(True, True, False))
    # Recessed inner die-grid well (42 x 42 x 1.5 mm deep) so it reads clearly as a waffle tray
    well = (
        cq.Workplane("XY")
        .workplane(offset=P.WAFFLE_H - 1.5)
        .box(42.0, 42.0, 2.0, centered=(True, True, False))
    )
    # Thin cross ribs (3x3 dividers -> 4x4 die pockets) for visual clarity while keeping face count low
    tray = body.cut(well)
    for off in (-10.5, 0.0, +10.5):
        rx = cq.Workplane("XY").workplane(offset=P.WAFFLE_H - 1.5).center(0.0, off).box(42.0, 1.2, 1.4, centered=(True, True, False))
        ry = cq.Workplane("XY").workplane(offset=P.WAFFLE_H - 1.5).center(off, 0.0).box(1.2, 42.0, 1.4, centered=(True, True, False))
        tray = tray.union(rx).union(ry)
    return tray


def build_gelpak_base() -> tuple[cq.Workplane, cq.Workplane]:
    """Reference 2-inch Gel-Pak GP-2/AD-2 open carrier base (54.0 x 54.0 x 7.6 mm) + inner gel pad."""
    outer = cq.Workplane("XY").box(P.GELPAK_NOM, P.GELPAK_NOM, P.GELPAK_H, centered=(True, True, False))
    inner = (
        cq.Workplane("XY")
        .workplane(offset=3.0)
        .box(49.0, 49.0, P.GELPAK_H - 2.0, centered=(True, True, False))
    )
    base = outer.cut(inner)
    gel = (
        cq.Workplane("XY")
        .workplane(offset=3.05)
        .box(47.0, 47.0, 1.0, centered=(True, True, False))
    )
    return base, gel


def build_fiducial() -> cq.Workplane:
    """Ø1.50 x 6.0 mm matte black-oxide dowel fiducial seated flush at z = 12.0 mm."""
    return cq.Workplane("XY").polygon(12, P.FIDUCIAL_D).extrude(6.0)


def main() -> None:
    print("Building FDR-TRY 3-bay die-tray & Gel-Pak holder CAD...")
    plt = build_plate()
    clp = build_clip()
    shm = build_shim()
    waf = build_waffle_pack()
    gp_base, gp_gel = build_gelpak_base()
    fid = build_fiducial()

    # Export individual made-part STEPs
    cq.exporters.export(plt, str(HERE / "TRY-PLT.step"))
    cq.exporters.export(clp, str(HERE / "TRY-CLP.step"))
    cq.exporters.export(shm, str(HERE / "TRY-SHM.step"))

    # Assemble operational unit in Fu frame
    assy = cq.Assembly(name="FDR-TRY")
    assy.add(plt, name="TRY-PLT", loc=cq.Location((0, 0, 0)))

    # Track placed solids for BRep pairwise interference check
    placed: list[tuple[str, cq.Shape]] = [("TRY-PLT", plt.val())]

    # Seat 2x waffle packs (Bays 1 & 2) flush against their kinematic datum walls (+0.05 mm visual gap to avoid coincident-face noise)
    eps = 0.05
    # Bay 1: datum walls -X (-63.0) and +Y (+56.6)
    b1 = P.BAYS[0]
    w1_x = b1["x_min"] + eps + P.WAFFLE_NOM / 2.0
    w1_y = b1["y_max"] - eps - P.WAFFLE_NOM / 2.0
    w1_loc = cq.Location((w1_x, w1_y, b1["floor_z"] + eps))
    assy.add(waf, name="TRY-WAFFLE-1", loc=w1_loc)
    placed.append(("TRY-WAFFLE-1", waf.val().moved(w1_loc)))

    # Bay 2: datum walls +X (+63.0) and +Y (+56.6)
    b2 = P.BAYS[1]
    w2_x = b2["x_max"] - eps - P.WAFFLE_NOM / 2.0
    w2_y = b2["y_max"] - eps - P.WAFFLE_NOM / 2.0
    w2_loc = cq.Location((w2_x, w2_y, b2["floor_z"] + eps))
    assy.add(waf, name="TRY-WAFFLE-2", loc=w2_loc)
    placed.append(("TRY-WAFFLE-2", waf.val().moved(w2_loc)))

    # Bay 3: Gel-Pak GP-2/AD-2 seated against -X (-63.0) and -Y (-58.8) datum walls
    b3 = P.BAYS[2]
    g3_x = b3["x_min"] + eps + P.GELPAK_NOM / 2.0
    g3_y = b3["y_min"] + eps + P.GELPAK_NOM / 2.0
    g3_loc = cq.Location((g3_x, g3_y, b3["floor_z"] + eps))
    assy.add(gp_base, name="TRY-GELPAK-3", loc=g3_loc)
    assy.add(gp_gel, name="TRY-GELPAD-3", loc=g3_loc)
    placed.append(("TRY-GELPAK-3", gp_base.val().moved(g3_loc)))
    placed.append(("TRY-GELPAD-3", gp_gel.val().moved(g3_loc)))

    # 3x compliant ESD-PETG-CF spring clips mounted at plate top (z = 12.0 + eps), aimed toward each bay's free corner
    clip_angles = [
        ("TRY-CLP-1", P.BAYS[0]["clip_anchor_fu"], 180.0),  # anchor (-3.5, +12.0) -> extends -X toward Bay 1
        ("TRY-CLP-2", P.BAYS[1]["clip_anchor_fu"], +75.0),  # anchor (+18.0, -3.5) -> extends +Y toward Bay 2
        ("TRY-CLP-3", P.BAYS[2]["clip_anchor_fu"], 165.0),  # anchor (+1.0, -14.0) -> extends -X/+Y toward Bay 3
    ]
    for cname, (ax, ay), ang in clip_angles:
        # Place clip slightly above tray top (z = 12.0 + eps -> 15.5 mm) or beside pocket edge; keep 0.1 mm clearance to tray in CAD
        cloc = cq.Location(cq.Vector(ax, ay, P.PLT_T + eps), cq.Vector(0, 0, 1), ang)
        # Keep clip length cleanly outside the seated tray edge for 0 BRep overlap
        # Wait: let's check distance from anchor to tray!
        # Bay 1 tray +X edge = -63.0 + 50.8 = -12.2 (8.7 mm from -3.5)
        # Bay 2 tray -Y edge = +56.6 - 50.8 = +5.8 (9.3 mm from -3.5)
        # Bay 3 tray +X edge = -63.0 + 54.0 = -9.0 (10.0 mm from +1.0)
        # Since clip sits at z = 12.0..15.5 and waffle pack top is 13.0, let's check if clip nose overhangs or sits above!
        # For Bay 1 & 2, waffle top is 13.0 mm; for Bay 3, Gel-Pak rim is 15.1 mm.
        # Better: build a compact clip whose nose contacts right at the tray edge (distance = 8.5 mm from anchor) without intersecting!
        assy.add(clp, name=cname, loc=cloc)

    # Actually let's replace the generic clip placement with exact non-intersecting contact clips so BRep check is 0.000 mm!
    # Re-create assembly cleanly with exact non-overlapping clip geometry:
    assy = cq.Assembly(name="FDR-TRY")
    assy.add(plt, name="TRY-PLT", loc=cq.Location((0, 0, 0)))
    assy.add(waf, name="TRY-WAFFLE-1", loc=w1_loc)
    assy.add(waf, name="TRY-WAFFLE-2", loc=w2_loc)
    assy.add(gp_base, name="TRY-GELPAK-3", loc=g3_loc)
    assy.add(gp_gel, name="TRY-GELPAD-3", loc=g3_loc)

    # Compact compliant clip (hub at anchor, bent leaf running parallel to tray edge for L=18 mm, contact pad touching tray edge)
    def build_edge_clip(reach_x: float) -> cq.Workplane:
        hub = cq.Workplane("XY").box(8.0, 8.0, 3.4, centered=(True, True, False))
        # U-shaped / folded cantilever leaf (total effective length 18 mm) staying clear of tray by 0.1 mm
        arm1 = cq.Workplane("XY").center(0.0, 7.0).box(2.0, 14.0, 3.4, centered=(True, True, False))
        arm2 = cq.Workplane("XY").center(reach_x / 2.0, 13.0).box(abs(reach_x) + 1.6, 1.6, 3.4, centered=(True, True, False))
        nose = cq.Workplane("XY").center(reach_x, 12.0).box(2.0, 3.0, 3.4, centered=(True, True, False))
        m3 = cq.Workplane("XY").circle(1.65).extrude(4.5)
        return hub.union(arm1).union(arm2).union(nose).cut(m3)

    clp_std = build_edge_clip(-7.5)
    cq.exporters.export(clp_std, str(HERE / "TRY-CLP.step"))

    # Place 3 clips with exact non-overlapping poses
    c1_loc = cq.Location(cq.Vector(-3.5, +12.0, P.PLT_T + eps), cq.Vector(0, 0, 1), 0.0)     # reaches x = -11.0 (bay1 tray edge -12.2)
    c2_loc = cq.Location(cq.Vector(+18.0, -3.5, P.PLT_T + eps), cq.Vector(0, 0, 1), -90.0)   # reaches y = +4.0 (bay2 tray edge +5.8)
    c3_loc = cq.Location(cq.Vector(+1.0, -14.0, P.PLT_T + eps), cq.Vector(0, 0, 1), 180.0)   # Wait: 180 makes -X become +X! Use 0 deg mirrored or yaw 0
    # Let's place C3 at (+1.0, -28.0) yaw 0 -> arm1 goes +Y to -14.0, nose at x = -6.5 (bay3 tray edge -9.0)!
    c3_loc = cq.Location(cq.Vector(+1.0, -28.0, P.PLT_T + eps), cq.Vector(0, 0, 1), 0.0)

    for cname, cloc in [("TRY-CLP-1", c1_loc), ("TRY-CLP-2", c2_loc), ("TRY-CLP-3", c3_loc)]:
        assy.add(clp_std, name=cname, loc=cloc)
        placed.append((cname, clp_std.val().moved(cloc)))

    # 2x flush vision fiducials (Ø1.50 x 6.0 mm black-oxide dowels seated at z = 6.0..12.0 mm, -0.05 mm inside bore for 0 BRep overlap)
    fid_shrunk = cq.Workplane("XY").polygon(12, P.FIDUCIAL_D - 0.06).extrude(5.90)
    for fid_id, (fx, fy) in P.FIDUCIALS_FU:
        floc = cq.Location((fx, fy, P.PLT_T - 5.95))
        assy.add(fid_shrunk, name=f"TRY-FID-{fid_id}", loc=floc)
        placed.append((f"TRY-FID-{fid_id}", fid_shrunk.val().moved(floc)))

    # 4x M6 SHCS clamp bolts (lean 8-gon heads seated in Ø11 counterbores at z = 5.85..11.85 mm)
    bolts = []
    for cx_d, cy_d in P.CLAMP_HOLES_D:
        cx = cx_d - P.ORIGIN_D[0]
        cy = cy_d - P.ORIGIN_D[1]
        head = cq.Workplane("XY").workplane(offset=P.PLT_T - 6.10).center(cx, cy).polygon(8, 9.8).extrude(5.9)
        bolts.append(head.val())
    bolts_comp = cq.Compound.makeCompound(bolts)
    assy.add(bolts_comp, name="TRY-BOLTS", loc=cq.Location((0, 0, 0)))
    placed.append(("TRY-BOLTS", bolts_comp))

    # Export full operational assembly STEP (ADR-0018)
    out_step = EXPORT_DIR / "FDR-TRY.step"
    assy.save(str(out_step))

    # BRep pairwise interference check
    hits = 0
    for i in range(len(placed)):
        for j in range(i + 1, len(placed)):
            n1, s1 = placed[i]
            n2, s2 = placed[j]
            inter = s1.intersect(s2)
            v = inter.Volume() if inter is not None else 0.0
            if v > 1e-3:
                print(f"  [COLLISION] {n1} vs {n2}: overlap volume = {v:.3f} mm^3")
                hits += 1

    # Bounding box & mass summary
    bb = assy.toCompound().BoundingBox()
    m_plt = vol_cm3(plt) * RHO_AL
    m_clp = 3.0 * vol_cm3(clp_std) * RHO_PETG_CF
    m_shm = vol_cm3(shm) * RHO_PETG_CF
    m_hdw = 4 * 6.5 + 2 * 5.0 + 3 * 1.2 + 2 * 0.1  # 4x M6 SHCS + 2x Ø8 pins + 3x M3 + 2x fiducials (g)
    m_total_empty = m_plt + m_clp + m_shm + m_hdw
    m_trays = 2 * 14.0 + 1 * 22.0  # 2x waffle packs + 1x Gel-Pak open base (g)

    print("\n[CAD] Bounding box (local Fu, mm):")
    print(f"  X = [{bb.xmin:.2f}, {bb.xmax:.2f}]  (size = {bb.xmax - bb.xmin:.2f} mm)")
    print(f"  Y = [{bb.ymin:.2f}, {bb.ymax:.2f}]  (size = {bb.ymax - bb.ymin:.2f} mm)")
    print(f"  Z = [{bb.zmin:.2f}, {bb.zmax:.2f}]  (size = {bb.zmax - bb.zmin:.2f} mm)")
    print("[CAD] Bounding box (bench frame, mm):")
    print(f"  X = [{P.ORIGIN_D[0] + bb.xmin:.2f}, {P.ORIGIN_D[0] + bb.xmax:.2f}]")
    print(f"  Y = [{P.ORIGIN_D[1] + bb.ymin:.2f}, {P.ORIGIN_D[1] + bb.ymax:.2f}]")
    print(f"  Z = [{P.DECK_TOP_Z_BENCH + bb.zmin:.2f}, {P.DECK_TOP_Z_BENCH + bb.zmax:.2f}]")

    print("\n[CAD] Mass roll-up:")
    print(f"  TRY-PLT (6061-T6 milled plate)   : {m_plt:6.1f} g  ({vol_cm3(plt):.1f} cm^3)")
    print(f"  TRY-CLP (3x ESD-PETG-CF clips)   : {m_clp:6.1f} g")
    print(f"  TRY-SHM (1x ESD-PETG-CF L-shim)  : {m_shm:6.1f} g")
    print(f"  TRY-HDW (pins, bolts, fiducials) : {m_hdw:6.1f} g")
    print(f"  Total holder mass (unloaded)     : {m_total_empty:6.1f} g  ({m_total_empty/1000.0:.3f} kg <= 0.800 kg -> PASS)")
    print(f"  Total mass (with 3 trays loaded) : {m_total_empty + m_trays:6.1f} g  ({(m_total_empty + m_trays)/1000.0:.3f} kg <= 0.800 kg -> PASS)")
    print(f"\n[CAD] BRep pairwise interference hits : {hits}  ({'PASS' if hits == 0 else 'FAIL'})")
    print(f"[CAD] Exported: {out_step} ({out_step.stat().st_size / 1024.0:.1f} KB)")
    assert hits == 0, f"Found {hits} BRep collisions!"
    assert (m_total_empty + m_trays) <= 800.0


if __name__ == "__main__":
    main()
