#!/usr/bin/env python3
"""FDR-UPC Up-looking camera: parametric CadQuery CAD & BRep verification.

Run:
    nice -n 10 /Users/raybello/.venvs/mcore-cad/bin/python \
        stations/feeder-station/units/up-camera/02-design/cad/upc_cad.py \
        > stations/feeder-station/units/up-camera/02-design/cad/upc_cad_output.txt

Exports (ADR-0018, local frame Fu = optical axis on deck top):
  - Individual made-part STEPs in 02-design/cad/: UPC-BAS.step, UPC-HSG.step, UPC-HOD.step, UPC-BEZ.step
  - Assembly STEP in 02-design/cad/export/FDR-UPC.step
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import cadquery as cq

HERE = Path(__file__).resolve().parent
CALCS = HERE.parent / "calcs"
EXPORT = HERE / "export"
EXPORT.mkdir(parents=True, exist_ok=True)
sys.path.insert(0, str(CALCS))

import upc_params as P


def build_base_plate() -> cq.Workplane:
    """UPC-BAS: Carvera-milled 6061-T6 base plate (100 x 85 x 12 mm) with compact Type P mount."""
    # Main plate z = 1.0 .. 12.0 mm (11.0 mm thick), corner chamfers 5.0 mm
    plate = (
        cq.Workplane("XY")
        .workplane(offset=P.PAD_H)
        .rect(P.BAS_L, P.BAS_W)
        .extrude(P.BAS_T - P.PAD_H)
        .edges("|Z")
        .chamfer(P.BAS_FILLET)
    )
    # 3 coplanar Z contact pads (z = 0.0 .. 1.0 mm, Ø14 mm, 1.0 mm proud)
    for px, py in P.Z_PADS_FU:
        pad = cq.Workplane("XY").center(px, py).circle(P.PAD_D / 2.0).extrude(P.PAD_H + 0.5)
        plate = plate.union(pad)

    # L1 Ø8 H7 locating hole at Fu (-25, -25)
    l1x, l1y = P.L1_D[0] - P.ORIGIN_D[0], P.L1_D[1] - P.ORIGIN_D[1]
    l1 = cq.Workplane("XY").center(l1x, l1y).circle(4.0).extrude(P.BAS_T + 1.0)
    plate = plate.cut(l1)

    # L2 Ø8 H7 slot (12 mm long along 45 deg) at Fu (+25, +25)
    l2x, l2y = P.L2_D[0] - P.ORIGIN_D[0], P.L2_D[1] - P.ORIGIN_D[1]
    l2 = (
        cq.Workplane("XY")
        .transformed(offset=(l2x, l2y, -0.5), rotate=(0, 0, P.L1_L2_ANGLE_DEG))
        .slot2D(12.0, 8.0)
        .extrude(P.BAS_T + 1.0)
    )
    plate = plate.cut(l2)

    # 2x M6 SHCS clamp holes + flush counterbores (Ø6.6 thru, Ø11.0 cbore z = 5.8 .. 12.5)
    for cx_d, cy_d in P.CLAMP_HOLES_D:
        cx, cy = cx_d - P.ORIGIN_D[0], cy_d - P.ORIGIN_D[1]
        thru = cq.Workplane("XY").center(cx, cy).circle(3.3).extrude(P.BAS_T + 1.0)
        cbore = cq.Workplane("XY").workplane(offset=5.8).center(cx, cy).circle(5.5).extrude(7.0)
        plate = plate.cut(thru).cut(cbore)

    # 4x M3 counterbored clearance holes from underside for UPC-HSG cardinal walls at (+-22.7, 0), (0, +-22.7)
    for hx, hy in [(-22.7, 0.0), (22.7, 0.0), (0.0, -22.7), (0.0, 22.7)]:
        h = cq.Workplane("XY").center(hx, hy).circle(1.7).extrude(P.BAS_T + 1.0)
        cb = cq.Workplane("XY").center(hx, hy).circle(3.0).extrude(4.5)
        plate = plate.cut(h).cut(cb)

    return plate


def build_camera_housing() -> cq.Workplane:
    """UPC-HSG: Carvera-milled 6061-T6 camera cradle & thermal housing (52 x 52 x 44 mm octagonal, z = 12..56 mm)."""
    # Chamfered octagonal outer column (52 x 52 x 44 mm, 10 mm corner chamfers -> |x|+|y|=42 clears (+-25, +-25) M6 holes)
    hsg = (
        cq.Workplane("XY")
        .rect(52.0, 52.0)
        .extrude(P.HSG_H)
        .edges("|Z")
        .chamfer(10.0)
    )

    # Internal camera pocket (38.8 x 38.8 mm, z = 0 .. 33 mm local) + top lens clearance bore (Ø36 thru)
    cam_pkt = cq.Workplane("XY").rect(38.8, 38.8).extrude(33.0)
    lens_bore = cq.Workplane("XY").circle(18.5).extrude(P.HSG_H + 1.0)
    # Side USB3 right-angle cable relief slot on -X face (width 16 mm, z = 4 .. 24 mm local)
    usb_slot = (
        cq.Workplane("XY")
        .workplane(offset=4.0)
        .center(-24.0, 0.0)
        .box(16.0, 16.0, 20.0, centered=(True, True, False))
    )
    hsg = hsg.cut(cam_pkt).cut(lens_bore).cut(usb_slot)

    # 4x M3 bottom-entry tapped holes in the 6.6 mm cardinal walls at (+-22.7, 0), (0, +-22.7)
    for hx, hy in [(-22.7, 0.0), (22.7, 0.0), (0.0, -22.7), (0.0, 22.7)]:
        h = cq.Workplane("XY").center(hx, hy).circle(1.25).extrude(10.0)
        hsg = hsg.cut(h)

    return hsg


def build_camera_cots() -> cq.Workplane:
    """UPC-CAM: Reference Arducam 1.58 MP IMX296 mono USB3 camera body (38 x 38 x 32 mm) + USB plug."""
    body = cq.Workplane("XY").box(P.CAM_BODY_W, P.CAM_BODY_W, P.CAM_BODY_H, centered=(True, True, False))
    # Right-angle USB3 connector stub exiting -X through UPC-HSG slot
    usb = (
        cq.Workplane("XY")
        .workplane(offset=7.0)
        .center(-P.CAM_BODY_W / 2.0 - 5.0, 0.0)
        .box(10.0, 11.0, 12.0, centered=(True, True, False))
    )
    return body.union(usb)


def build_extension_and_lens() -> tuple[cq.Workplane, cq.Workplane]:
    """COTS 17.5 mm C-mount extension tube + 25 mm 5 MP C-mount lens."""
    ext = cq.Workplane("XY").circle(P.EXT_TUBE_OD / 2.0).extrude(P.EXT_TUBE_L)
    lens = cq.Workplane("XY").circle(P.LENS_OD / 2.0).extrude(P.LENS_L)
    return ext, lens


def build_hood() -> cq.Workplane:
    """UPC-HOD: AD5M ESD-PETG-CF stray-light baffle & dual-zone amber LED hood (z = 56 .. 90 mm)."""
    h_hood = 90.0 - P.HOD_Z0  # 34.0 mm
    outer = cq.Workplane("XY").circle(P.HOD_OD / 2.0).extrude(h_hood)
    # Central lens bore (Ø36 thru)
    inner_bore = cq.Workplane("XY").circle(P.HOD_ID / 2.0).extrude(h_hood + 1.0)
    # Upper LED & optical chamber recess (z = 21 .. 35 local -> deck 77 .. 91, Ø70 mm)
    led_well = cq.Workplane("XY").workplane(offset=21.0).circle(35.0).extrude(15.0)
    # Lower clearance recess around UPC-HSG top rim (Ø42, z = 0 .. 21)
    hood = outer.cut(inner_bore).cut(led_well)
    return hood


def build_led_pcb() -> cq.Workplane:
    """UPC-LED: JLCPCB 2-layer FR4 ENIG dual-zone 590 nm amber LED ring PCB (Ø68 OD / Ø38 ID x 1.6 mm)."""
    pcb = (
        cq.Workplane("XY")
        .circle(P.LED_PCB_OD / 2.0)
        .circle(P.LED_PCB_ID / 2.0)
        .extrude(P.LED_PCB_T)
    )
    return pcb


def build_bezel() -> cq.Workplane:
    """UPC-BEZ: AD5M ESD-PETG-CF quick-swap cover-glass bezel ring (z = 90 .. 98 mm)."""
    outer = cq.Workplane("XY").circle(P.BEZ_OD / 2.0).extrude(P.BEZ_H)
    # Clear viewing aperture (Ø44 thru)
    bore = cq.Workplane("XY").circle(P.BEZ_ID / 2.0).extrude(P.BEZ_H + 1.0)
    # Cover glass seat pocket (Ø50.6, z = 5.2 .. 8.5 local -> deck 95.2 .. 98.5)
    seat = cq.Workplane("XY").workplane(offset=5.2).circle((P.GLS_OD + 0.6) / 2.0).extrude(4.0)
    return outer.cut(bore).cut(seat)


def build_cover_glass() -> cq.Workplane:
    """UPC-GLS: Replaceable COTS Ø50 x 2.0 mm B270 AR-coated optical cover glass."""
    return cq.Workplane("XY").circle(P.GLS_OD / 2.0).extrude(P.GLS_T)


def main() -> None:
    print("Building FDR-UPC Up-looking camera parametric CAD...")
    bas = build_base_plate()
    hsg = build_camera_housing()
    cam = build_camera_cots()
    ext, lns = build_extension_and_lens()
    hod = build_hood()
    pcb = build_led_pcb()
    bez = build_bezel()
    gls = build_cover_glass()

    # Export individual made-part STEPs (for Carvera volume/time & AD5M slicing)
    cq.exporters.export(bas, str(HERE / "UPC-BAS.step"))
    cq.exporters.export(hsg, str(HERE / "UPC-HSG.step"))
    cq.exporters.export(hod, str(HERE / "UPC-HOD.step"))
    cq.exporters.export(bez, str(HERE / "UPC-BEZ.step"))

    eps = 0.05
    assy = cq.Assembly(name="FDR-UPC")
    placed: list[tuple[str, cq.Shape]] = []

    def add_part(name: str, wp: cq.Workplane, z_off: float) -> None:
        loc = cq.Location((0.0, 0.0, z_off))
        assy.add(wp, name=name, loc=loc)
        placed.append((name, wp.val().moved(loc)))

    add_part("UPC-BAS", bas, 0.0)
    add_part("UPC-HSG", hsg, P.BAS_T + eps)
    add_part("UPC-CAM", cam, P.BAS_T + eps)
    add_part("UPC-EXT", ext, P.C_MOUNT_Z + 2 * eps)
    add_part("UPC-LNS", lns, P.C_MOUNT_Z + P.EXT_TUBE_L + 3 * eps)
    add_part("UPC-HOD", hod, P.HOD_Z0 + 2 * eps)
    add_part("UPC-LED", pcb, P.LED_PCB_Z)
    add_part("UPC-BEZ", bez, 90.0 + 3 * eps)
    add_part("UPC-GLS", gls, P.GLS_TOP_Z - P.GLS_T)

    # Export assembly STEP
    step_out = EXPORT / "FDR-UPC.step"
    assy.save(str(step_out))
    print(f"Exported assembly STEP: {step_out.relative_to(HERE.parents[5])}")

    # Exact bounding box in Fu and bench frames
    comp = cq.Compound.makeCompound([s for _, s in placed])
    bb = comp.BoundingBox()
    print(f"\nAssembly BBox (local Fu): X=[{bb.xmin:.2f}, {bb.xmax:.2f}], Y=[{bb.ymin:.2f}, {bb.ymax:.2f}], Z=[{bb.zmin:.2f}, {bb.zmax:.2f}] mm")
    bx0, bx1 = P.ORIGIN_D[0] + bb.xmin, P.ORIGIN_D[0] + bb.xmax
    by0, by1 = P.ORIGIN_D[1] + bb.ymin, P.ORIGIN_D[1] + bb.ymax
    bz0, bz1 = P.DECK_TOP_Z_BENCH + bb.zmin, P.DECK_TOP_Z_BENCH + bb.zmax
    print(f"Assembly BBox (bench)   : X=[{bx0:.2f}, {bx1:.2f}], Y=[{by0:.2f}, {by1:.2f}], Z=[{bz0:.2f}, {bz1:.2f}] mm")

    # Pairwise BRep collision check
    hits = []
    for i in range(len(placed)):
        n1, s1 = placed[i]
        for j in range(i + 1, len(placed)):
            n2, s2 = placed[j]
            inter = s1.intersect(s2)
            vol = inter.Volume()
            if vol > 0.05:
                hits.append((n1, n2, vol))
    print(f"\nPairwise BRep interference check: {len(hits)} hits")
    for n1, n2, vol in hits:
        print(f"  COLLISION: {n1} vs {n2} = {vol:.3f} mm^3")
    assert len(hits) == 0, f"Found {len(hits)} BRep collisions!"

    # Part volumes & mass budget
    v_bas = bas.val().Volume() / 1e3
    v_hsg = hsg.val().Volume() / 1e3
    v_hod = hod.val().Volume() / 1e3
    v_bez = bez.val().Volume() / 1e3
    v_pcb = pcb.val().Volume() / 1e3
    v_gls = gls.val().Volume() / 1e3

    m_bas = v_bas * P.RHO_AL
    m_hsg = v_hsg * P.RHO_AL
    m_hod = v_hod * P.RHO_PETG
    m_bez = v_bez * P.RHO_PETG
    m_pcb = v_pcb * P.RHO_FR4 + 4.0      # +4 g for 40x LEDs, resistors, connector
    m_gls = v_gls * P.RHO_GLASS
    m_cam = 85.0                          # Arducam IMX296 USB3 enclosed metal body
    m_lns = 68.0                          # 25 mm 5 MP C-mount lens + 17.5 mm extension tube
    m_hdw = 45.0                          # Pins, M6/M4/M3 fasteners, cable stubs
    m_total = m_bas + m_hsg + m_hod + m_bez + m_pcb + m_gls + m_cam + m_lns + m_hdw

    print("\nExact CAD Volumes & Mass Budget:")
    print(f"  UPC-BAS (6061-T6)     : {v_bas:6.2f} cm^3 -> {m_bas:6.1f} g")
    print(f"  UPC-HSG (6061-T6)     : {v_hsg:6.2f} cm^3 -> {m_hsg:6.1f} g")
    print(f"  UPC-HOD (ESD-PETG-CF) : {v_hod:6.2f} cm^3 -> {m_hod:6.1f} g")
    print(f"  UPC-BEZ (ESD-PETG-CF) : {v_bez:6.2f} cm^3 -> {m_bez:6.1f} g")
    print(f"  UPC-LED (FR4 PCBA)    : {v_pcb:6.2f} cm^3 -> {m_pcb:6.1f} g")
    print(f"  UPC-GLS (B270 AR)     : {v_gls:6.2f} cm^3 -> {m_gls:6.1f} g")
    print(f"  UPC-CAM (IMX296 USB3) : COTS         -> {m_cam:6.1f} g")
    print(f"  UPC-LNS (25mm + ext)  : COTS         -> {m_lns:6.1f} g")
    print(f"  UPC-HDW (pins/screws) : COTS         -> {m_hdw:6.1f} g")
    print(f"  TOTAL FDR-UPC MASS    : {m_total:6.1f} g ({m_total/1e3:.3f} kg <= 0.800 kg -> {'PASS' if m_total <= 800 else 'FAIL'})")
    assert m_total <= 800.0
    print("\nFDR-UPC CAD & BREP CHECKS PASSED.")


if __name__ == "__main__":
    main()
