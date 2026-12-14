#!/usr/bin/env python3
"""PRS-CXY parametric parts (CadQuery).  Generates one STEP per made part + an assembly STEP + masses.

    pip install cadquery pyyaml
    python3 cxy_parts.py            # writes step/*.step, step/cxy_assembly.step, parts.json
    CXY_GUIDE=mgn_addon python3 cxy_parts.py   # the MGN rail add-on option -> step/mgn/, parts_mgn.json

Frame: origin = optical axis on the granite top, both axes at mid-travel. X right, Y back, Z up.
Y stage on the base plate (travel along Y), X stage on the cross plate (travel along X),
fine stage (PRS-FST) on the top plate.  All inputs come from stage_params.yaml; stage dimensions
there are UNVERIFIED placeholders until the receipt inspection (PRS-CXY-R02).

Holes: tapped holes are modelled at tap-drill size (M2 1.6, M3 2.5, M4 3.3, M6 5.0) and listed in
parts.json; clearance holes are ISO 273 medium (M3 3.4, M4 4.5, M6 6.6).
"""
from __future__ import annotations

import json
import os
from pathlib import Path

import math

import cadquery as cq
import yaml

HERE = Path(__file__).resolve().parent
P = yaml.safe_load((HERE / "stage_params.yaml").read_text())
S50, S100, E, L = P["stage_50"], P["stage_100"], P["encoder"], dict(P["layout"])
GUIDE = os.environ.get("CXY_GUIDE", P["guide"])      # integral | mgn_addon (stage_params.yaml)
MGN = P["mgn"]
if GUIDE == "mgn_addon":
    L.update(P["mgn_layout"])
    S50 = dict(S50, height=L["stage_height"])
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
HALF = S50["mech_stroke"] / 2                    # hard stop to mid-travel (26.5 mm for 53 mm between stops, R01)
# the round top plate (ICD-08 8.4) gets a flat on -X so it clears the X motor face at the -X hard stop (1 mm gap)
TP_FLAT_X = -S50["body_length"] / 2 + HALF + 1.0
DOG = (10.0, 10.0, 12.0)                          # X stop dog under the top plate (x, y, z)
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
    w = cbores_top(w, [tuple(p) for p in gs["pts"]], gs["thread"])         # ICD-08 8.3: 4 x M6 at (+/-45, -105/+95)
    gd = L["granite_dowels"]
    w = holes(w, [tuple(gd["round"]), tuple(gd["diamond"])], gd["d"])       # Ø6 H7 at (0,0) round pin, (0,+100) diamond pin
    for s in (S50, S100):                                                  # Y stage body holes, both lengths (R10)
        bh = s["base_holes"]
        w = holes(w, rect_pts(bh["across"], bh["along"]), TAP[bh["thread"]])
    xs = L["strip_offset"] + E["lateral_offset"]
    w = holes(w, [(xs + 12, -9), (xs + 12, 9)], TAP["M3"])                  # Y sensor bracket (sensing centre at x = xs)
    w = holes(w, [(L["y_stop_x"], y + d) for y in y_stop_ys() for d in (-3, 3)], TAP["M3"])  # Y stop blocks
    if GUIDE == "mgn_addon":
        w = holes(w, riser_holes(), TAP["M3"])                              # Y riser bars
    return w


def y_stop_ys():
    ycp = CP["y_center"]
    return [ycp + CP["y"] / 2 + HALF + STOP_OFFSET_Y, ycp - CP["y"] / 2 - HALF - STOP_OFFSET_Y]


def x_stop_xs():
    return [DOG[0] / 2 + HALF + STOP_OFFSET_X, -(DOG[0] / 2 + HALF + STOP_OFFSET_X)]


def riser_holes(rotate=False):
    """M3 holes for the MGN riser bars, stage local frame: travel along local X, rails at +/- rail_offset."""
    pts = [(x, sy * L["rail_offset"]) for sy in (-1, 1) for x in (-35, 0, 35)]
    return [(-y, x) for x, y in pts] if rotate else pts


def cross_plate():
    """6061 plate on the Y carriage; carries the X stage, the Y magnet strip (below) and the X sensor (top)."""
    w = plate(CP["x"], CP["y"], CP["t"], 0, CP["y_center"])
    ch = S50["carriage_holes"]
    if GUIDE == "mgn_addon":                                               # to the 2 Y MGN9H blocks + nut bracket
        bh_ = MGN["block_holes"]
        pts = [(sx * L["rail_offset"] + dx, dy) for sx in (-1, 1) for dx, dy in rect_pts(bh_["dx"], bh_["dy"])]
        w = cbores_top(w, pts + rect_pts(ch["dx"], ch["dy"]), "M3")
        w = holes(w, riser_holes(), TAP["M3"])                              # X riser bars on top
    else:
        w = cbores_top(w, rect_pts(ch["dx"], ch["dy"]), "M3")              # to Y carriage, heads under X body
    for s in (S50, S100):                                                  # X stage body (travel along X)
        bh = s["base_holes"]
        w = cbores_bottom(w, rect_pts(bh["along"], bh["across"]), "M3")
    so = L["strip_offset"]
    w = cbores_top(w, [(so, -HOLDER_SCREW), (so, HOLDER_SCREW)], "M3")     # Y strip holder hangs below
    ys = so + E["lateral_offset"]
    w = holes(w, [(-9, ys + 12), (9, ys + 12)], TAP["M3"])                  # X sensor bracket (sensing centre at y = ys)
    w = holes(w, [(x + d, L["x_dog_y"]) for x in x_stop_xs() for d in (-3, 3)], TAP["M3"])  # X stop blocks
    return w


def fst_points():
    fp = L["fst_pattern"]
    pol = lambda a: (fp["r"] * math.cos(math.radians(a)), fp["r"] * math.sin(math.radians(a)))
    return [pol(a) for a in fp["screw_deg"]], [pol(a) for a in fp["dowel_deg"]]


def top_plate():
    """6061 plate on the X carriage; carries the fine stage (ICD-08 8.4) and the X magnet strip (below).
    Ø140 with a flat on -X (clears the X motor), 5 riser pads under the R60 pattern (seat plane z = 70.0),
    3 x M4 tapped through pad + plate, 2 x Ø4 H7 dowel holes, Ø16 cable recess on the axis + radial cable channel in the
    top face to -Y (the X carriage sits under the axis, so the hole cannot go through), underside lightening ring."""
    t = TP["t"]
    w = cq.Workplane("XY").circle(TP["d"] / 2).extrude(t)
    w = w.cut(cq.Workplane("XY").box(TP["d"], TP["d"] * 1.2, t * 3, centered=(False, True, True)).translate((TP_FLAT_X - TP["d"], 0, 0)))
    screws, dowels = fst_points()
    for x, y in screws + dowels:                                           # riser pads: FST seats above the X motor top
        w = w.union(cq.Workplane("XY").center(x, y).circle(TP["pad_d"] / 2).extrude(TP["pad_h"]).translate((0, 0, t)))
    # underside lightening ring, bosses kept at the X-strip holder screws
    r0, r1 = TP["pocket_r"]
    ring = cq.Workplane("XY").circle(r1).circle(r0).extrude(TP["pocket_depth"])
    so = L["strip_offset"]
    for x in (-HOLDER_SCREW, HOLDER_SCREW):
        ring = ring.cut(cq.Workplane("XY").center(x, so).circle(5.0).extrude(t))
    ring = ring.cut(cq.Workplane("XY").center(0, L["x_dog_y"]).rect(DOG[0] + 6, DOG[1] + 6).extrude(t))
    w = w.cut(ring)
    # cable recess on the axis + radial channel to -Y in the top face
    cd, cw, cdep = L["fst_pattern"]["cable_d"], TP["channel_w"], TP["channel_depth"]
    w = w.cut(cq.Workplane("XY").circle(cd / 2).extrude(cdep).translate((0, 0, t - cdep)))
    w = w.cut(cq.Workplane("XY").center(0, -TP["d"] / 4).rect(cw, TP["d"] / 2).extrude(cdep).translate((0, 0, t - cdep)))
    w = w.faces(">Z").workplane(origin=(0, 0, 0)).pushPoints(screws).hole(TAP[L["fst_pattern"]["thread"]])
    w = w.faces(">Z").workplane(origin=(0, 0, 0)).pushPoints(dowels).hole(L["fst_pattern"]["dowel_d"])
    ch = S50["carriage_holes"]
    if GUIDE == "mgn_addon":
        bh_ = MGN["block_holes"]
        pts = [(dx, sy * L["rail_offset"] + dy) for sy in (-1, 1) for dx, dy in rect_pts(bh_["dy"], bh_["dx"])]
        w = w.faces("<Z").workplane(origin=(0, 0, 0)).pushPoints([(x, -y) for x, y in pts]).hole(TAP["M3"], 5)
    w = w.faces("<Z").workplane(origin=(0, 0, 0)).pushPoints([(x, -y) for x, y in rect_pts(ch["dx"], ch["dy"])]).hole(TAP["M3"], 5)  # carriage / nut bracket screws from below
    w = cbores_top(w, [(-HOLDER_SCREW, so), (HOLDER_SCREW, so)], "M3")
    w = cbores_top(w, [(-3, L["x_dog_y"]), (3, L["x_dog_y"])], "M3")       # X stop dog
    return w


def stop_dog():
    """6061 dog bolted under the top plate; the X hard-stop screws hit its +/-X faces (R01, R08)."""
    w = cq.Workplane("XY").box(*DOG, centered=(True, True, False))
    return w.faces(">Z").workplane(origin=(0, 0, 0)).pushPoints([(-3, 0), (3, 0)]).hole(TAP["M3"], 8)


def riser_bar():
    """MGN option: 6061 bar under each MGN9 rail; height = stage height - MGN9H block height."""
    h = S50["height"] - MGN["block_h"]
    w = cq.Workplane("XY").box(MGN["rail_l"], 12, h, centered=(True, True, False))
    return w.faces(">Z").workplane(origin=(0, 0, 0)).pushPoints([(x, 0) for x in (-35, 0, 35)]).hole(CLR["M3"])


def nut_bracket():
    """MGN option: 6061 bracket from the AK1 nut flange to the moving plate. Nut flange pattern UNVERIFIED (PBC drawing)."""
    w = cq.Workplane("XY").box(16, 30, 4, centered=(True, True, False))
    w = w.faces(">Z").workplane(origin=(0, 0, 0)).pushPoints([(0, -10), (0, 10)]).hole(TAP["M3"], 4)
    return w


def mgn_rail():
    return cq.Workplane("XY").box(MGN["rail_l"], MGN["rail_w"], MGN["rail_h"], centered=(True, True, False))


def mgn_block():
    h = MGN["block_h"] - 2.0                  # H1 = 2 mm under the block (HIWIN MGN9)
    w = cq.Workplane("XY").box(MGN["block_l"], MGN["block_w"], h, centered=(True, True, False))
    w = w.cut(cq.Workplane("XY").box(MGN["block_l"] + 1, MGN["rail_w"], MGN["rail_h"] - 2.0, centered=(True, True, False)))  # rail channel
    return w.translate((0, 0, 2.0))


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
    """Envelope of a bought stage for the assembly only (fixed part: body or actuator + motor, + MGN rails/risers),
    travel along local X."""
    if GUIDE == "mgn_addon":
        body = cq.Workplane("XY").box(s["body_length"], S50["motor_flange"], S50["motor_flange"] / 2 + L["nut_r"], centered=(True, True, False))
    else:
        body = cq.Workplane("XY").box(s["body_length"], S50["body_width"], S50["height"], centered=(True, True, False))
    motor = cq.Workplane("XY").box(S50["motor_length"], S50["motor_flange"], S50["motor_flange"], centered=(True, True, False)) \
        .translate((-(s["body_length"] + S50["motor_length"]) / 2, 0, 0))
    w = body.union(motor)
    if GUIDE == "mgn_addon":
        hr = S50["height"] - MGN["block_h"]
        for sy in (-1, 1):
            w = w.union(riser_bar().translate((0, sy * L["rail_offset"], 0)))
            w = w.union(mgn_rail().translate((0, sy * L["rail_offset"], hr)))
    return w


def stage_moving():
    """MGN option: the two blocks + nut bracket that move with the upper plate (local frame, z = 0 at the lower plate)."""
    hr = S50["height"] - MGN["block_h"]
    w = nut_bracket().translate((0, 0, S50["height"] - 4.0))
    for sy in (-1, 1):
        w = w.union(mgn_block().translate((0, sy * L["rail_offset"], hr)))
    return w


def made_parts():
    bracket, bh = sensor_bracket()
    parts = {
        "cxy_base_plate": (base_plate(), "6061", 1),
        "cxy_cross_plate": (cross_plate(), "6061", 1),
        "cxy_top_plate": (top_plate(), "6061", 1),
        "cxy_encoder_holder": (encoder_holder(), "6061", 2),
        "cxy_sensor_bracket": (bracket, "6061", 2),
        "cxy_stop_block_y": (stop_block(Z_CP_BOT + CP["t"] / 2 - Z_BP_TOP), "6061", 2),
        "cxy_stop_block_x": (stop_block(Z_TP_BOT - DOG[2] / 2 - Z_CP_TOP), "6061", 2),
        "cxy_stop_dog_x": (stop_dog(), "6061", 1),
        "cxy_magnet_jig": (magnet_jig(), "PETG", 1),
        "cxy_chain_bracket": (chain_bracket(), "PETG", 4),
    }
    if GUIDE == "mgn_addon":
        parts["cxy_riser_bar"] = (riser_bar(), "6061", 4)
        parts["cxy_nut_bracket"] = (nut_bracket(), "6061", 2)
    return parts, bh


def placed(tx: float = 0.0, ty: float = 0.0, parts=None) -> dict:
    """Every part and stage envelope in the station frame for X at tx and Y at ty (mm from mid-travel)."""
    parts = parts or made_parts()[0]
    so, lo = L["strip_offset"], E["lateral_offset"]
    br = parts["cxy_sensor_bracket"][0]
    h = E["holder_height"]
    y_stop, x_stop = parts["cxy_stop_block_y"][0], parts["cxy_stop_block_x"][0]
    ys, xs = y_stop_ys(), x_stop_xs()
    fixed = {
        "base_plate": parts["cxy_base_plate"][0],
        "y_stage": stage_dummy(S50).rotate((0, 0, 0), (0, 0, 1), 90).translate((0, 0, Z_BP_TOP)),
        # bracket local frame: slots at y=+6, board (sensing centre) at y=-6 -> origin 6 mm outboard of the sensing centre
        "y_sensor_bracket": br.rotate((0, 0, 0), (0, 0, 1), -90).translate((so + lo + 6, 0, Z_BP_TOP)),
        "y_stop_a": y_stop.translate((L["y_stop_x"], ys[0], Z_BP_TOP)),
        "y_stop_b": y_stop.translate((L["y_stop_x"], ys[1], Z_BP_TOP)),
    }
    on_y = {   # moves with Y (ty)
        "cross_plate": parts["cxy_cross_plate"][0].translate((0, 0, Z_CP_BOT)),
        "x_stage": stage_dummy(S50).translate((0, 0, Z_CP_TOP)),
        "y_holder": parts["cxy_encoder_holder"][0].rotate((0, 0, 0), (0, 0, 1), 90).translate((so, 0, Z_CP_BOT - h)),
        "x_sensor_bracket": br.translate((0, so + lo + 6, Z_CP_TOP)),
        "x_stop_a": x_stop.translate((xs[0], L["x_dog_y"], Z_CP_TOP)),
        "x_stop_b": x_stop.translate((xs[1], L["x_dog_y"], Z_CP_TOP)),
    }
    on_xy = {  # moves with X and Y
        "top_plate": parts["cxy_top_plate"][0].translate((0, 0, Z_TP_BOT)),
        "x_holder": parts["cxy_encoder_holder"][0].translate((0, so, Z_TP_BOT - h)),
        "x_stop_dog": parts["cxy_stop_dog_x"][0].translate((0, L["x_dog_y"], Z_TP_BOT - DOG[2])),
    }
    if GUIDE == "mgn_addon":
        on_y["y_carriage"] = stage_moving().rotate((0, 0, 0), (0, 0, 1), 90).translate((0, 0, Z_BP_TOP))
        on_xy["x_carriage"] = stage_moving().translate((0, 0, Z_CP_TOP))
    out = dict(fixed)
    out.update({k: v.translate((0, ty, 0)) for k, v in on_y.items()})
    out.update({k: v.translate((tx, ty, 0)) for k, v in on_xy.items()})
    return out


def main():
    sfx = "" if GUIDE == "integral" else "_mgn"
    out = HERE / ("step" if GUIDE == "integral" else "step/mgn")
    out.mkdir(parents=True, exist_ok=True)
    parts, bh = made_parts()
    assert Z_FST > Z_MOTOR_TOP_X, "fine stage seat must clear the X motor"
    info = {"guide": GUIDE, "verified_stage_dims": P["verified"], "stack_mm": {"fst_seat": Z_FST, "x_motor_top": Z_MOTOR_TOP_X,
        "base_plate_top": Z_BP_TOP, "cross_plate_bottom": Z_CP_BOT, "cross_plate_top": Z_CP_TOP,
        "top_plate_bottom": Z_TP_BOT, "top_plate_top": Z_TP_TOP}, "top_plate_flat_x": TP_FLAT_X,
        "sensor_bracket_height": round(bh, 2), "parts": {}}
    for name, (wp, mat, qty) in parts.items():
        cq.exporters.export(wp, str(out / f"{name}.step"))
        bb = wp.val().BoundingBox()
        vol = wp.val().Volume()
        rho = RHO_6061 if mat == "6061" else RHO_PETG
        info["parts"][name] = {"material": mat, "qty": qty, "bbox_mm": [round(bb.xlen, 2), round(bb.ylen, 2), round(bb.zlen, 2)],
                               "volume_mm3": round(vol), "mass_g": round(vol * rho, 1)}
    asm = cq.Assembly(name="prs_cxy" + sfx)
    for name, wp in placed(0.0, 0.0, parts).items():
        asm.add(wp, name=name)
    asm.save(str(out / f"cxy_assembly{sfx}.step"))
    (HERE / f"parts{sfx}.json").write_text(json.dumps(info, indent=2) + "\n")
    print(json.dumps(info, indent=2))


if __name__ == "__main__":
    main()
