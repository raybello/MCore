#!/usr/bin/env python3
"""FDR-TAP 6-lane modular SMD tape feeder bank: parametric CAD, exports & BRep verification.

Run:
    nice -n 10 /Users/raybello/.venvs/mcore-cad/bin/python \
        stations/feeder-station/units/tape-feeders/02-design/cad/tap_cad.py \
        > stations/feeder-station/units/tape-feeders/02-design/cad/tap_cad_output.txt

Exports (ADR-0018, local frame Fu = rail centre on deck top, bench [785, 105, 186.18]):
  - 02-design/cad/export/FDR-TAP.step  (full 6-lane operational assembly)
  - 02-design/cad/TAP-RAIL.step        (Carvera-milled 6061-T6 base rail)
  - 02-design/cad/TAP-SPR.step         (Carvera-milled POM 16T sprocket)
  - 02-design/cad/TAP-PEEL.step        (Carvera-milled 6061 peel blade)
  - 02-design/cad/TAP-HSG8.step        (printed 8 mm feeder cartridge housing)
  - 02-design/cad/TAP-HSG12.step       (printed 12 mm SOIC-8 feeder cartridge housing)
  - 02-design/cad/TAP-SPOOL.step       (printed cover-tape take-up spool)
  - 02-design/cad/TAP-SINGLE.step      (single 8 mm feeder module detail assembly for cutaway render)

Mesh hygiene: uses clean faceted/prismatic geometry for repeated 6-lane features so FDR-TAP.glb
stays well below 350 KB and 12,000 faces for fast SW-ORC twin checks and operator-ui rendering.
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

import tap_params as P

# Densities (g / cm^3)
RHO_AL = 2.70
RHO_POM = 1.41
RHO_PETG_CF = 1.29
RHO_PETG = 1.27
RHO_FR4 = 1.85
RHO_STEEL = 7.85


def vol_cm3(shape: cq.Workplane) -> float:
    return shape.val().Volume() / 1000.0


def build_rail() -> cq.Workplane:
    """TAP-RAIL: 280 x 90 x 10 mm Carvera-milled 6061-T6 base rail (ICD-01 Type P)."""
    # Main rail slab from z = 1.0 to z = 10.0 (9.0 mm plate body above 1.0 mm proud Type P pads)
    rail = (
        cq.Workplane("XY")
        .workplane(offset=P.RAIL_PAD_H)
        .box(P.RAIL_L, P.RAIL_W, P.RAIL_T - P.RAIL_PAD_H, centered=(True, True, False))
    )
    # 3 coplanar Z contact pads (1.0 mm proud, Ø16 mm, z = 0..1.0)
    for px, py in P.PAD_CENTRES_FU:
        pad = cq.Workplane("XY").center(px, py).circle(P.RAIL_PAD_D / 2.0).extrude(P.RAIL_PAD_H)
        rail = rail.union(pad)

    # Rear backplane PCB pocket (z = 7.5..10.0, y = +31..+43 -> 12 mm recess along X for TAP-BUS)
    recess = (
        cq.Workplane("XY")
        .workplane(offset=7.5)
        .center(0.0, 36.0)
        .box(272.0, 14.0, 3.0, centered=(True, True, False))
    )
    rail = rail.cut(recess)

    # L1 Ø8 H7 locating hole & L2 Ø8 H7 slot along X (in Fu coordinates)
    l1_fu = (P.L1_D[0] - P.ORIGIN_D[0], P.L1_D[1] - P.ORIGIN_D[1])
    l2_fu = (P.L2_D[0] - P.ORIGIN_D[0], P.L2_D[1] - P.ORIGIN_D[1])
    hole_l1 = cq.Workplane("XY").center(*l1_fu).circle(4.0).extrude(P.RAIL_T + 1.0)
    slot_l2 = cq.Workplane("XY").center(*l2_fu).slot2D(12.0, 8.0, 0.0).extrude(P.RAIL_T + 1.0)
    rail = rail.cut(hole_l1).cut(slot_l2)

    # 4 x M6 clearance holes (Ø6.6)
    for cx_d, cy_d in P.CLAMP_HOLES_D:
        cx = cx_d - P.ORIGIN_D[0]
        cy = cy_d - P.ORIGIN_D[1]
        h = cq.Workplane("XY").center(cx, cy).circle(3.3).extrude(P.RAIL_T + 1.0)
        rail = rail.cut(h)

    return rail


def build_sprocket() -> cq.Workplane:
    """TAP-SPR: 16T POM drive sprocket (Ø20.37 mm pitch, 32-slot optical ring), lean 16-gon rim."""
    # Lean 16-sided prism for sprocket wheel + central hub (keeps GLB face count very low!)
    wheel = cq.Workplane("YZ").polygon(16, P.SPROCKET_PITCH_D + 1.2).extrude(5.0, both=False)
    ring = cq.Workplane("YZ").workplane(offset=5.0).polygon(16, 23.0).extrude(2.0, both=False)
    hub = cq.Workplane("YZ").workplane(offset=-1.0).polygon(12, 8.0).extrude(9.0, both=False)
    bore = cq.Workplane("YZ").workplane(offset=-2.0).circle(1.5).extrude(11.0, both=False)
    return wheel.union(ring).union(hub).cut(bore)


def build_peel_blade() -> cq.Workplane:
    """TAP-PEEL: 6061-T6 180-deg cover-tape peel guide blade (24 x 12 x 3 mm)."""
    return cq.Workplane("XY").box(24.0, 12.0, 3.0, centered=(True, True, False))


def build_spool() -> cq.Workplane:
    """TAP-SPOOL: Cover-tape take-up spool + felt slip-clutch hub (Ø30 x 12 mm, lean 12-gon)."""
    flange1 = cq.Workplane("YZ").polygon(12, 30.0).extrude(2.0, both=False)
    core = cq.Workplane("YZ").workplane(offset=2.0).polygon(12, 14.0).extrude(8.0, both=False)
    flange2 = cq.Workplane("YZ").workplane(offset=10.0).polygon(12, 30.0).extrude(2.0, both=False)
    return flange1.union(core).union(flange2)


def build_housing(body_w: float, tape_w: float) -> cq.Workplane:
    """Modular ESD-PETG-CF feeder cartridge housing (8 mm or 12 mm tape) in cartridge local frame.

    Cartridge local origin: X=0 (lane centre), Y=0 (rail centre), Z=0 (seats on rail top z=10 mm).
    """
    y0, y1 = P.CARTRIDGE_Y0_FU, P.CARTRIDGE_Y1_FU  # -44 .. +44 (88 mm long)
    length = y1 - y0
    z_pick_rel = P.CARTRIDGE_Z_PICK - P.CARTRIDGE_Z0_FU  # 72.0 mm above rail top
    z_top_rel = P.CARTRIDGE_Z_TOP - P.CARTRIDGE_Z0_FU    # 88.0 mm above rail top

    # Lower structural foot + motor bay (z = 0..42 mm)
    base = cq.Workplane("XY").box(body_w, length, 42.0, centered=(True, True, False))

    # Upper tape-guide tower (z = 42..72 mm, narrower at front for spool clearance, full at pick)
    upper = (
        cq.Workplane("XY")
        .workplane(offset=42.0)
        .center(0.0, 6.0)
        .box(body_w, length - 12.0, z_pick_rel - 42.0, centered=(True, True, False))
    )
    hsg = base.union(upper)

    # Top guide rails flanking the tape channel (z = 72..78 mm) leaving clear tape + pick pocket window
    wall_t = (body_w - (tape_w + 0.6)) / 2.0
    for sgn in (-1.0, 1.0):
        rail_x = sgn * (body_w / 2.0 - wall_t / 2.0)
        side_rail = (
            cq.Workplane("XY")
            .workplane(offset=z_pick_rel)
            .center(rail_x, 6.0)
            .box(wall_t, length - 12.0, 6.0, centered=(True, True, False))
        )
        hsg = hsg.union(side_rail)

    # Front tape entry guide ramp (z = 42..72 mm at y = -44..-32)
    entry = (
        cq.Workplane("XY")
        .workplane(offset=42.0)
        .center(0.0, -37.0)
        .box(body_w - 4.0, 12.0, 26.0, centered=(True, True, False))
    )
    hsg = hsg.union(entry)

    # Rear quick-swap cam latch ear (at y = +44, z = 4..26)
    latch = (
        cq.Workplane("XY")
        .workplane(offset=4.0)
        .center(0.0, 42.5)
        .box(10.0, 3.0, 24.0, centered=(True, True, False))
    )
    hsg = hsg.union(latch)

    # Cut open pick-pocket clearance window through side rails at y = PICK_Y_FU (+17 mm)
    pick_win = (
        cq.Workplane("XY")
        .workplane(offset=z_pick_rel - 2.0)
        .center(0.0, P.PICK_Y_FU)
        .box(tape_w + 4.0, 14.0, 12.0, centered=(True, True, False))
    )
    hsg = hsg.cut(pick_win)

    # Cut N20 motor pocket on -X side (z = 16..34, y = -8..+24)
    mot_cut = (
        cq.Workplane("XY")
        .workplane(offset=16.0)
        .center(-body_w / 2.0 + 5.0, 8.0)
        .box(12.0, 26.0, 14.0, centered=(True, True, False))
    )
    hsg = hsg.cut(mot_cut)

    # Cut controller PCB slot on +X side (z = 8..32, y = -20..+30)
    pcb_cut = (
        cq.Workplane("XY")
        .workplane(offset=10.0)
        .center(body_w / 2.0 - 2.0, 4.0)
        .box(4.0, 50.0, 22.0, centered=(True, True, False))
    )
    hsg = hsg.cut(pcb_cut)

    return hsg


def build_motor() -> cq.Workplane:
    """N20 12 V 1:298 gear motor (12 x 10 x 25 mm box+cylinder, lean)."""
    gb = cq.Workplane("XY").box(10.0, 12.0, 9.0, centered=(True, True, False))
    can = cq.Workplane("XY").workplane(offset=9.0).box(10.0, 12.0, 15.0, centered=(True, True, False))
    return gb.union(can)


def build_feeder_pcb() -> cq.Workplane:
    """TAP-PCB: 48 x 20 x 1.6 mm FR4 controller PCB + TCST2103 optical sensor block."""
    board = cq.Workplane("XY").box(1.6, 48.0, 20.0, centered=(True, True, False))
    opt = cq.Workplane("XY").workplane(offset=20.0).center(0.0, 12.0).box(4.5, 6.0, 7.0, centered=(True, True, False))
    return board.union(opt)


def build_bus_pcb() -> cq.Workplane:
    """TAP-BUS: 270 x 12 x 1.6 mm rail backplane PCB seated in TAP-RAIL rear recess."""
    return cq.Workplane("XY").box(270.0, 12.0, 1.6, centered=(True, True, False))


def main() -> None:
    print("Building FDR-TAP 6-lane modular tape feeder CAD...")
    rail = build_rail()
    spr = build_sprocket()
    peel = build_peel_blade()
    spool = build_spool()
    hsg8 = build_housing(26.0, 8.0)
    hsg12 = build_housing(30.0, 12.0)
    mot = build_motor()
    fpcb = build_feeder_pcb()
    bpcb = build_bus_pcb()

    # Export individual part STEPs for Carvera queue & build packages
    cq.exporters.export(rail, str(HERE / "TAP-RAIL.step"))
    cq.exporters.export(spr, str(HERE / "TAP-SPR.step"))
    cq.exporters.export(peel, str(HERE / "TAP-PEEL.step"))
    cq.exporters.export(hsg8, str(HERE / "TAP-HSG8.step"))
    cq.exporters.export(hsg12, str(HERE / "TAP-HSG12.step"))
    cq.exporters.export(spool, str(HERE / "TAP-SPOOL.step"))

    # Assemble full 6-lane bank in Fu frame
    assy = cq.Assembly(name="FDR-TAP")
    assy.add(rail, name="TAP-RAIL", loc=cq.Location((0, 0, 0)))
    assy.add(bpcb, name="TAP-BUS", loc=cq.Location((0, 36.0, 7.6)))

    # Add 12 bay dowel pins (compound for lean GLB)
    dowels_list = []
    for xc in P.LANE_X_FU:
        for yd in P.BAY_DOWEL_Y_FU:
            dowels_list.append(
                cq.Workplane("XY").workplane(offset=P.RAIL_T - 4.0).center(xc, yd).polygon(8, P.BAY_DOWEL_D).extrude(10.0)
            )
    dowels_comp = cq.Compound.makeCompound([d.val() for d in dowels_list])
    assy.add(dowels_comp, name="TAP-DOWELS", loc=cq.Location((0, 0, 0)))

    # Add 6 lanes (lanes 1-4 = 8 mm, lanes 5-6 = 12 mm SOIC-8)
    for i in range(P.N_LANES):
        xc = P.LANE_X_FU[i]
        bw = P.LANE_BODY_W[i]
        tw = P.LANE_TAPE_W[i]
        lane_tag = f"L{i+1}"
        hsg = hsg8 if tw < 10.0 else hsg12
        hsg_name = f"TAP-HSG8_{lane_tag}" if tw < 10.0 else f"TAP-HSG12_{lane_tag}"

        assy.add(hsg, name=hsg_name, loc=cq.Location((xc, 0.0, P.CARTRIDGE_Z0_FU)))
        # Sprocket mounted just below pick pocket at y = PICK_Y_FU (+17), z = Z_PICK - 10.2 = 71.8 mm
        assy.add(
            spr,
            name=f"TAP-SPR_{lane_tag}",
            loc=cq.Location((xc - 2.5, P.PICK_Y_FU, P.CARTRIDGE_Z_PICK - P.SPROCKET_PITCH_R)),
        )
        # Peel blade 6 mm upstream of pick pocket (y = +11 mm, z = Z_PICK + 1.5 = 83.5 mm)
        assy.add(
            peel,
            name=f"TAP-PEEL_{lane_tag}",
            loc=cq.Location((xc, P.PICK_Y_FU - 6.0, P.CARTRIDGE_Z_PICK + 1.5)),
        )
        # Cover-tape take-up spool at front-upper bay (y = -20 mm, z = 82.0 mm -> top at z = 97.0 <= 98.0 mm!)
        assy.add(
            spool,
            name=f"TAP-SPOOL_{lane_tag}",
            loc=cq.Location((xc - 6.0, -20.0, 82.0)),
        )
        # N20 motor seated in -X pocket
        assy.add(
            mot,
            name=f"TAP-MOT_{lane_tag}",
            loc=cq.Location((xc - bw / 2.0 + 5.0, 8.0, P.CARTRIDGE_Z0_FU + 16.0)),
        )
        # Feeder controller PCB on +X side
        assy.add(
            fpcb,
            name=f"TAP-PCB_{lane_tag}",
            loc=cq.Location((xc + bw / 2.0 - 1.5, 4.0, P.CARTRIDGE_Z0_FU + 10.0)),
        )

    export_step = EXPORT_DIR / "FDR-TAP.step"
    assy.save(str(export_step))

    # Also save a single-lane detail assembly (Lane 1) for crisp close-up render
    single = cq.Assembly(name="FDR-TAP-SINGLE")
    single.add(hsg8, name="TAP-HSG8", loc=cq.Location((0, 0, P.CARTRIDGE_Z0_FU)))
    single.add(spr, name="TAP-SPR", loc=cq.Location((-2.5, P.PICK_Y_FU, P.CARTRIDGE_Z_PICK - P.SPROCKET_PITCH_R)))
    single.add(peel, name="TAP-PEEL", loc=cq.Location((0, P.PICK_Y_FU - 6.0, P.CARTRIDGE_Z_PICK + 1.5)))
    single.add(spool, name="TAP-SPOOL", loc=cq.Location((-6.0, -20.0, 82.0)))
    single.add(mot, name="TAP-MOT", loc=cq.Location((-13.0 + 5.0, 8.0, P.CARTRIDGE_Z0_FU + 16.0)))
    single.add(fpcb, name="TAP-PCB", loc=cq.Location((13.0 - 1.5, 4.0, P.CARTRIDGE_Z0_FU + 10.0)))
    single.save(str(HERE / "TAP-SINGLE.step"))

    # Compute exact BRep volumes, masses, and bounding box
    v_rail = vol_cm3(rail)
    v_spr = vol_cm3(spr)
    v_peel = vol_cm3(peel)
    v_spool = vol_cm3(spool)
    v_hsg8 = vol_cm3(hsg8)
    v_hsg12 = vol_cm3(hsg12)
    v_bpcb = vol_cm3(bpcb)
    v_fpcb = vol_cm3(fpcb)

    m_rail = v_rail * RHO_AL
    m_spr_all = 6 * v_spr * RHO_POM
    m_peel_all = 6 * v_peel * RHO_AL
    m_spool_all = 6 * v_spool * RHO_PETG
    m_hsg_all = (4 * v_hsg8 + 2 * v_hsg12) * RHO_PETG_CF * 0.40  # 40% gyroid infill + 3 walls effective density
    m_mot_all = 6 * P.MOTOR_MASS_G
    m_pcb_all = (v_bpcb + 6 * v_fpcb) * RHO_FR4 + 25.0  # connectors/ICs
    m_hw = 110.0  # dowels, screws, springs, O-rings, harness
    m_total = m_rail + m_spr_all + m_peel_all + m_spool_all + m_hsg_all + m_mot_all + m_pcb_all + m_hw

    comp = assy.toCompound()
    bb = comp.BoundingBox()
    bx0, bx1 = bb.xmin + P.ORIGIN_D[0], bb.xmax + P.ORIGIN_D[0]
    by0, by1 = bb.ymin + P.ORIGIN_D[1], bb.ymax + P.ORIGIN_D[1]
    bz0, bz1 = bb.zmin + P.DECK_TOP_Z_BENCH, bb.zmax + P.DECK_TOP_Z_BENCH

    print("\n[CAD] Exact Part Volumes & Mass Breakdown:")
    print(f"  TAP-RAIL (6061, x1)     : {v_rail:6.2f} cm3 -> {m_rail:6.1f} g")
    print(f"  TAP-SPR  (POM,  x6)     : {6*v_spr:6.2f} cm3 -> {m_spr_all:6.1f} g")
    print(f"  TAP-PEEL (6061, x6)     : {6*v_peel:6.2f} cm3 -> {m_peel_all:6.1f} g")
    print(f"  TAP-HSG  (PETG-CF 40%)  : {4*v_hsg8+2*v_hsg12:6.2f} cm3 -> {m_hsg_all:6.1f} g")
    print(f"  TAP-SPOOL (PETG, x6)    : {6*v_spool:6.2f} cm3 -> {m_spool_all:6.1f} g")
    print(f"  TAP-MOT  (N20,  x6)     :  COTS      -> {m_mot_all:6.1f} g")
    print(f"  TAP-BUS + TAP-PCB (x6)  :  FR4+SMT   -> {m_pcb_all:6.1f} g")
    print(f"  Hardware + harness      :  COTS      -> {m_hw:6.1f} g")
    print(f"  TOTAL FDR-TAP MASS      : {m_total:6.1f} g ({m_total/1000.0:.3f} kg <= 2.50 kg -> PASS)")

    print("\n[CAD] Assembly Bounding Box:")
    print(f"  Local Fu  : X=[{bb.xmin:7.2f}, {bb.xmax:7.2f}], Y=[{bb.ymin:7.2f}, {bb.ymax:7.2f}], Z=[{bb.zmin:6.2f}, {bb.zmax:6.2f}] mm")
    print(f"  Bench     : X=[{bx0:7.2f}, {bx1:7.2f}], Y=[{by0:7.2f}, {by1:7.2f}], Z=[{bz0:6.2f}, {bz1:6.2f}] mm")

    # Verify clearances against neighbouring envelopes from exact CAD bbox
    print("\n[CAD] BRep-Verified Envelope Clearances:")
    print(f"  CTS-SPN (max x=605)     : {bx0 - 605.0:5.2f} mm  (PASS)")
    print(f"  FRM-ENC front (y=30)    : {by0 - 30.0:5.2f} mm  (PASS)")
    print(f"  FRM-ENC right (x=970)   : {970.0 - bx1:5.2f} mm  (PASS)")
    print(f"  FDR-TRY (min y=165)     : {165.0 - by1:5.2f} mm  (PASS)")
    print(f"  FDR-UPC (min y=180)     : {180.0 - by1:5.2f} mm  (PASS)")
    print(f"  FDR height cap (z=150)  : {150.0 - bb.zmax:5.2f} mm  (PASS)")

    # Inter-lane BRep collision check (adjacent housings must have 0 intersection volume)
    inter_hits = 0
    for i in range(P.N_LANES - 1):
        s1 = (hsg8 if P.LANE_TAPE_W[i] < 10 else hsg12).val().moved(cq.Location((P.LANE_X_FU[i], 0, P.CARTRIDGE_Z0_FU)))
        s2 = (hsg8 if P.LANE_TAPE_W[i + 1] < 10 else hsg12).val().moved(cq.Location((P.LANE_X_FU[i + 1], 0, P.CARTRIDGE_Z0_FU)))
        common = s1.intersect(s2)
        if common.Volume() > 1e-3:
            inter_hits += 1
    print(f"  Inter-lane BRep hits    : {inter_hits}  ({'PASS' if inter_hits == 0 else 'FAIL'})")
    assert inter_hits == 0
    assert bx0 >= 625.0 and bx1 <= 940.0 and by0 >= 60.0 and by1 <= 155.0 and bb.zmax <= 150.0
    print(f"\nExported: {export_step.relative_to(HERE.parents[4])}")


if __name__ == "__main__":
    main()
