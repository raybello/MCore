#!/usr/bin/env python3
"""PRS-CXY parametric parts (CadQuery).  Generates one STEP per made part + an assembly STEP + masses.

    pip install cadquery pyyaml
    python3 cxy_parts.py            # writes step/*.step, step/cxy_assembly.step, parts.json

Frame: origin = optical axis on the granite top, both axes at mid-travel. X right, Y back, Z up.
Y stage on the base plate (travel along Y), X stage on the cross plate (travel along X),
fine stage (PRS-FST) on the top plate.  All inputs come from stage_params.yaml; stage dimensions
there are UNVERIFIED placeholders until the receipt inspection (PRS-CXY-R02).

Holes: tapped holes are modelled at tap-drill size (M2 1.6, M3 2.5, M4 3.3, M6 5.0) and listed in
parts.json; clearance holes are ISO 273 medium (M3 3.4, M4 4.5, M6 6.6).
"""
from __future__ import annotations

import json
from pathlib import Path

import cadquery as cq
import yaml

HERE = Path(__file__).resolve().parent
P = yaml.safe_load((HERE / "stage_params.yaml").read_text())
S50, S100, E, L = P["stage_50"], P["stage_100"], P["encoder"], P["layout"]
TAP = {"M2": 1.6, "M3": 2.5, "M4": 3.3, "M6": 5.0}
CLR = {"M2": 2.4, "M3": 3.4, "M4": 4.5, "M6": 6.6}
CB = {"M3": (6.0, 3.4), "M4": (8.0, 4.5), "M6": (11.0, 6.5)}   # cbore dia, depth (ISO 4762 heads)
RHO_6061 = 2.70e-3   # g/mm^3 (ASM / MatWeb 6061-T6)
RHO_PETG = 1.27e-3   # g/mm^3 (typical PETG datasheet), 100 % infill upper bound

# ---------------- derived stack heights ----------------
BP = L["base_plate"]; CP = L["cross_plate"]; TP = L["top_plate"]
Z_BP_TOP = BP["t"]
Z_CP_BOT = Z_BP_TOP + S50["height"]
Z_CP_TOP = Z_CP_BOT + CP["t"]
Z_TP_BOT = Z_CP_TOP + S50["height"]
Z_TP_TOP = Z_TP_BOT + TP["t"]
Z_FST = Z_TP_TOP + TP["pad_h"]          # fine-stage seating plane (top of the riser pads)
Z_MOTOR_TOP_X = Z_CP_TOP + S50["motor_flange"]   # X motor top; must stay below Z_FST
HOLDER_L = E["n_magnets"] * E["pitch"] + 2 * E["holder_end_margin"]      # 84 mm for 26 magnets
# Holder screws sit between two magnets (x = 24 is mid-way between magnet centres 22.5 and 25.5), tapped
# 4 mm deep from the mounting face; bores go 5.1 mm deep from the magnet face -> 0.9 mm floor between them.
# Use brass (non-magnetic) M3 screws here: A2 stainless can be weakly magnetic when cold-worked.
HOLDER_SCREW = 24.0
RECESS = E["bore_depth"] - E["magnet_h"]
BOARD_STACK = 1.6 + 1.0   # encoder PCB + MT6835 package height (TSSOP-16 A <= 1.2, datasheet sec. 13) -- PCB thickness UNVERIFIED
SHIM_NOM = 1.0            # nominal shim pack under the encoder board (adjusts the gap)
SLOT_ADJ = 1.5            # +/- lateral adjustment of the sensor bracket (mm)
# Hard stops: block centre sits (block half-size + 1.5 mm) beyond the plate edge at end of mech_stroke/2;
# the M4 set screw protrudes ~1.5 mm and is the actual contact (adjusted at assembly, R01/R08).
STOP_OFFSET_Y = 6 + 1.5   # stop block is 12 mm along Y
STOP_OFFSET_X = 7 + 1.5   # stop block is 14 mm along X


def rect_pts(dx, dy, cx=0.0, cy=0.0):
    return [(cx + sx * dx / 2, cy + sy * dy / 2) for sx in (-1, 1) for sy in (-1, 1)]


def plate(x, y, t, cx=0.0, cy=0.0):
    return cq.Workplane("XY").box(x, y, t, centered=(True, True, False)).translate((cx, cy, 0))


def holes(wp, pts, d, depth=None):
    return wp.faces(">Z").workplane(origin=(0, 0, 0)).pushPoints(pts).hole(d, depth)


def cbores_top(wp, pts, thread):
    cbd, cbdep = CB[thread]
    return wp.faces(">Z").workplane(origin=(0, 0, 0)).pushPoints(pts).cboreHole(CLR[thread], cbd, cbdep)


def cbores_bottom(wp, pts, thread):
    cbd, cbdep = CB[thread]
    return wp.faces("<Z").workplane(origin=(0, 0, 0)).pushPoints([(x, -y) for x, y in pts]).cboreHole(CLR[thread], cbd, cbdep)


def slots(wp, pts, length, d, angle=0):
    return wp.faces(">Z").workplane(origin=(0, 0, 0)).pushPoints(pts).slot2D(length, d, angle).cutThruAll()


# ---------------- parts ----------------
def base_plate():
    """6061 plate on the granite; carries the Y stage, Y encoder sensor and Y hard stops."""
    t, cy = BP["t"], BP["y_center"]
    w = plate(BP["x"], BP["y"], t, 0, cy)
    gs = L["granite_screws"]
    w = cbores_top(w, rect_pts(gs["dx"], gs["dy"], 0, cy), gs["thread"])
    dd = L["granite_dowel_d"]
    w = holes(w, [(0, cy - BP["y"] / 2 + 10)], dd)                          # round dowel (H7 ream)
    w = slots(w, [(0, cy + BP["y"] / 2 - 10)], dd + 4, dd, 90)              # slot dowel along Y (exact constraint)
    for s in (S50, S100):                                                  # Y stage body holes, both lengths (R10)
        bh = s["base_holes"]
        w = holes(w, rect_pts(bh["across"], bh["along"]), TAP[bh["thread"]])
    xs = L["strip_offset"] + E["lateral_offset"]
    w = holes(w, [(xs + 12, -9), (xs + 12, 9)], TAP["M3"])                  # Y sensor bracket (sensing centre at x = xs)
    half = S50["mech_stroke"] / 2
    ycp = CP["y_center"]
    stops = [ycp + CP["y"] / 2 + half + STOP_OFFSET_Y, ycp - CP["y"] / 2 - half - STOP_OFFSET_Y]
    w = holes(w, [(-40, y + d) for y in stops for d in (-3, 3)], TAP["M3"])  # Y stop blocks
    return w


def cross_plate():
    """6061 plate on the Y carriage; carries the X stage, the Y magnet strip (below) and the X sensor (top)."""
    w = plate(CP["x"], CP["y"], CP["t"], 0, CP["y_center"])
    ch = S50["carriage_holes"]
    w = cbores_top(w, rect_pts(ch["dx"], ch["dy"]), "M3")                  # to Y carriage, heads under X body
    for s in (S50, S100):                                                  # X stage body (travel along X)
        bh = s["base_holes"]
        w = cbores_bottom(w, rect_pts(bh["along"], bh["across"]), "M3")
    so = L["strip_offset"]
    w = cbores_top(w, [(so, -HOLDER_SCREW), (so, HOLDER_SCREW)], "M3")     # Y strip holder hangs below
    ys = so + E["lateral_offset"]
    w = holes(w, [(-9, ys + 12), (9, ys + 12)], TAP["M3"])                  # X sensor bracket (sensing centre at y = ys)
    half = S50["mech_stroke"] / 2
    xtp = TP["x_center"]
    stops = [xtp + TP["x"] / 2 + half + STOP_OFFSET_X, xtp - TP["x"] / 2 - half - STOP_OFFSET_X]
    w = holes(w, [(x + d, -30) for x in stops for d in (-3, 3)], TAP["M3"])  # X stop blocks
    return w


def top_plate():
    """6061 plate on the X carriage; carries the fine stage (PRS-FST) and the X magnet strip (below)."""
    w = plate(TP["x"], TP["y"], TP["t"], TP["x_center"], 0)
    fp, fd = L["fst_pattern"], L["fst_dowel_d"]
    pads = rect_pts(fp["dx"], fp["dy"]) + [(-fp["dx"] / 2, 0), (fp["dx"] / 2, 0)]
    for x, y in pads:                                                      # riser pads: FST seats above the X motor top
        w = w.union(cq.Workplane("XY").center(x, y).circle(5).extrude(TP["pad_h"]).translate((0, 0, TP["t"])))
    ch = S50["carriage_holes"]
    w = cbores_top(w, rect_pts(ch["dx"], ch["dy"]), "M3")                  # to X carriage (installed before the FST)
    w = w.faces(">Z").workplane(origin=(0, 0, 0)).pushPoints(rect_pts(fp["dx"], fp["dy"])).hole(TAP[fp["thread"]])
    w = w.faces(">Z").workplane(origin=(0, 0, 0)).pushPoints([(-fp["dx"] / 2, 0)]).hole(fd)
    w = slots(w, [(fp["dx"] / 2, 0)], fd + 3, fd, 0)
    so = L["strip_offset"]
    w = cbores_top(w, [(-HOLDER_SCREW, so), (HOLDER_SCREW, so)], "M3")
    return w


def encoder_holder():
    """6061 bar; magnets bonded in blind bores from the magnet face (z=0 face here, faces down when mounted)."""
    wdt, h = E["holder_width"], E["holder_height"]
    w = cq.Workplane("XY").box(HOLDER_L, wdt, h, centered=(True, True, False))
    n, p = E["n_magnets"], E["pitch"]
    pts = [(-(n - 1) * p / 2 + i * p, 0) for i in range(n)]
    w = w.faces("<Z").workplane(origin=(0, 0, 0)).pushPoints(pts).hole(E["bore_d"], E["bore_depth"])
    w = w.faces(">Z").workplane(origin=(0, 0, 0)).pushPoints([(-HOLDER_SCREW, 0), (HOLDER_SCREW, 0)]).hole(TAP["M3"], 4)
    # polarity witness notches on one side every 2nd magnet (N-face down): 0.5 mm V-marks, milled with the chamfer tool
    for i in range(0, n, 2):
        x = pts[i][0]
        w = w.cut(cq.Workplane("XY").box(0.6, 0.6, h + 1, centered=(True, True, False)).rotate((0, 0, 0), (0, 0, 1), 45)
                  .translate((x, wdt / 2, -0.5)))
    return w


def sensor_bracket():
    """6061 block; encoder board sits face-up on a shim pack on its top; slots give +/-1.5 mm lateral tuning."""
    h = Z_CP_BOT - (E["holder_height"] - RECESS) - E["gap"] - BOARD_STACK - SHIM_NOM - Z_BP_TOP
    w = cq.Workplane("XY").box(30, 24, h, centered=(True, True, False))
    w = w.faces(">Z").workplane(origin=(0, 0, 0)).pushPoints([(-9, 6), (9, 6)]).slot2D(3.4 + 2 * SLOT_ADJ, 3.4, 90).cutThruAll()
    w = w.faces(">Z").workplane(origin=(0, 0, 0)).pushPoints([(-6, -6), (6, -6)]).hole(TAP["M2"], 5)  # board screws (pattern UNVERIFIED)
    return w, h


def stop_block(contact_z):
    """6061 hard-stop block; an M4 set screw + jam nut is the adjustable stop (R01, R08)."""
    h = contact_z + 5
    w = cq.Workplane("XY").box(14, 12, h, centered=(True, True, False))
    w = w.faces(">Z").workplane(origin=(0, 0, 0)).pushPoints([(-3, 0), (3, 0)]).hole(CLR["M3"], 8)
    w = w.cut(cq.Workplane("XZ").center(0, contact_z).circle(TAP["M4"] / 2).extrude(-10, both=True))
    return w


def magnet_jig():
    """PETG insertion / polarity jig: bolts on the holder through its screw holes; guide bores 0.2 mm over (DR-07)."""
    n, p = E["n_magnets"], E["pitch"]
    w = cq.Workplane("XY").box(HOLDER_L, 20, 6, centered=(True, True, False))
    pts = [(-(n - 1) * p / 2 + i * p, 0) for i in range(n)]
    w = w.faces(">Z").workplane(origin=(0, 0, 0)).pushPoints(pts).hole(E["magnet_d"] + 0.25)
    w = w.faces(">Z").workplane(origin=(0, 0, 0)).pushPoints([(-HOLDER_SCREW, 0), (HOLDER_SCREW, 0)]).hole(CLR["M3"])
    for i in range(0, n, 2):   # "N" marks: 1 mm dimples beside every even bore
        w = w.cut(cq.Workplane("XY").center(pts[i][0], 4).circle(0.6).extrude(6).translate((0, 0, 5)))
    return w


def chain_bracket():
    """PETG drag-chain end bracket (generic, 2 x M3 to plate, 2 x M2.5 to chain link)."""
    w = cq.Workplane("XY").box(30, 20, 4, centered=(True, True, False))
    w = w.union(cq.Workplane("XY").box(30, 4, 16, centered=(True, True, False)).translate((0, 8, 0)))
    w = w.faces("<Z").workplane(origin=(0, 0, 0)).pushPoints([(-10, 0), (10, 0)]).hole(CLR["M3"])
    w = w.cut(cq.Workplane("XZ").pushPoints([(-6, 10), (6, 10)]).circle(1.35).extrude(-20, both=True))
    return w


def stage_dummy(s):
    """Envelope of a bought stage for the assembly only (body + motor), travel along local X."""
    body = cq.Workplane("XY").box(s["body_length"], S50["body_width"], S50["height"], centered=(True, True, False))
    motor = cq.Workplane("XY").box(S50["motor_length"], S50["motor_flange"], S50["motor_flange"], centered=(True, True, False)) \
        .translate((-(s["body_length"] + S50["motor_length"]) / 2, 0, 0))
    return body.union(motor)


def main():
    out = HERE / "step"
    out.mkdir(exist_ok=True)
    bracket, bh = sensor_bracket()
    parts = {
        "cxy_base_plate": (base_plate(), "6061", 1),
        "cxy_cross_plate": (cross_plate(), "6061", 1),
        "cxy_top_plate": (top_plate(), "6061", 1),
        "cxy_encoder_holder": (encoder_holder(), "6061", 2),
        "cxy_sensor_bracket": (bracket, "6061", 2),
        "cxy_stop_block_y": (stop_block(Z_CP_BOT + CP["t"] / 2 - Z_BP_TOP), "6061", 2),
        "cxy_stop_block_x": (stop_block(Z_TP_BOT + TP["t"] / 2 - Z_CP_TOP), "6061", 2),
        "cxy_magnet_jig": (magnet_jig(), "PETG", 1),
        "cxy_chain_bracket": (chain_bracket(), "PETG", 4),
    }
    assert Z_FST > Z_MOTOR_TOP_X, "fine stage seat must clear the X motor"
    info = {"verified_stage_dims": P["verified"], "stack_mm": {"fst_seat": Z_FST, "x_motor_top": Z_MOTOR_TOP_X,
        "base_plate_top": Z_BP_TOP, "cross_plate_bottom": Z_CP_BOT, "cross_plate_top": Z_CP_TOP,
        "top_plate_bottom": Z_TP_BOT, "top_plate_top": Z_TP_TOP}, "sensor_bracket_height": round(bh, 2), "parts": {}}
    for name, (wp, mat, qty) in parts.items():
        cq.exporters.export(wp, str(out / f"{name}.step"))
        bb = wp.val().BoundingBox()
        vol = wp.val().Volume()
        rho = RHO_6061 if mat == "6061" else RHO_PETG
        info["parts"][name] = {"material": mat, "qty": qty, "bbox_mm": [round(bb.xlen, 2), round(bb.ylen, 2), round(bb.zlen, 2)],
                               "volume_mm3": round(vol), "mass_g": round(vol * rho, 1)}

    # assembly (placed parts + stage envelopes)
    asm = cq.Assembly(name="prs_cxy")
    asm.add(parts["cxy_base_plate"][0], name="base_plate")
    asm.add(stage_dummy(S50).rotate((0, 0, 0), (0, 0, 1), 90).translate((0, 0, Z_BP_TOP)), name="y_stage_envelope")
    asm.add(parts["cxy_cross_plate"][0].translate((0, 0, Z_CP_BOT)), name="cross_plate")
    asm.add(stage_dummy(S50).translate((0, 0, Z_CP_TOP)), name="x_stage_envelope")
    asm.add(parts["cxy_top_plate"][0].translate((0, 0, Z_TP_BOT)), name="top_plate")
    so, lo = L["strip_offset"], E["lateral_offset"]
    hy = parts["cxy_encoder_holder"][0]
    asm.add(hy.rotate((0, 0, 0), (0, 0, 1), 90).translate((so, 0, Z_CP_BOT - E["holder_height"])), name="y_encoder_holder")
    asm.add(hy.translate((0, so, Z_TP_BOT - E["holder_height"])), name="x_encoder_holder")
    # bracket local frame: slots at y=+6, board (sensing centre) at y=-6 -> origin sits 6 mm outboard of the sensing centre
    asm.add(bracket.rotate((0, 0, 0), (0, 0, 1), -90).translate((so + lo + 6, 0, Z_BP_TOP)), name="y_sensor_bracket")
    asm.add(bracket.translate((0, so + lo + 6, Z_CP_TOP)), name="x_sensor_bracket")
    asm.save(str(out / "cxy_assembly.step"))

    (HERE / "parts.json").write_text(json.dumps(info, indent=2) + "\n")
    print(json.dumps(info, indent=2))


if __name__ == "__main__":
    main()
