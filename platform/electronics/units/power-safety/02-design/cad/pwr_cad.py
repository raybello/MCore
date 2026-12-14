#!/usr/bin/env python3
"""ELC-PWR CAD (CadQuery 2.8): under-deck power enclosure with its parts, operator panel, wet-side e-stop and the
SF-13 detector, in the bench frame (unit frame = bench frame, placements.yaml position [0, 0, 0]).

Run from the repo root (venv with tools/requirements.txt):
    python3 platform/electronics/units/power-safety/02-design/cad/pwr_cad.py
Writes (this folder):
    export/ELC-PWR.step         ADR-0018 export, every part named (pwr_* moves with the power enclosure)
    step/ELC-PWR_open.step      same without the lid (renders of the inside)
    step/ELC-PWR_underdeck*.step  power enclosure + operator panel only, with and without the lid (renders)
    pwr_cad_output.txt          part list, bounding boxes, interference check, mains spacing check (R17)
Purchased parts are envelope-accurate boxes at their datasheet sizes (pwr_params.py; UNVERIFIED ones are marked
there); the enclosure sheet parts are the made parts (bom.csv ELC-PWR-P01...P03).
All numbers come from ../calcs/pwr_params.py.
"""
from __future__ import annotations

import sys
from pathlib import Path

import cadquery as cq
from OCP.BRepAlgoAPI import BRepAlgoAPI_Common
from OCP.BRepExtrema import BRepExtrema_DistShapeShape
from OCP.GProp import GProp_GProps
from OCP.BRepGProp import BRepGProp

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "calcs"))
import pwr_params as P  # noqa: E402

E = P.ENC
T = E["t"]
X0, X1, Y0, Y1, Z0 = E["x0"], E["x1"], E["y0"], E["y1"], E["z0"]
ZT = Z0 + E["h"]                 # lid top
XI0, XI1, YI0, YI1, ZI0, ZI1 = X0 + T, X1 - T, Y0 + T, Y1 - T, Z0 + T, ZT - T
X_BAR = 136.0                    # earthed barrier between the AC and the SELV compartments
RAIL = 7.5                       # TS35 rail depth

parts: list[tuple[str, cq.Shape, str]] = []   # (name, shape, class) class: ac | selv | pe | other


def box(name, x0, x1, y0, y1, z0, z1, cls="selv"):
    s = cq.Workplane("XY").box(x1 - x0, y1 - y0, z1 - z0, centered=False).translate((x0, y0, z0)).val()
    parts.append((name, s, cls))
    return s


def cyl(name, a, b, start, d, h, cls="selv", axis="Z"):
    """Cylinder of diameter d and length h. axis "Z": centre (a, b), from z = start upward. axis "-Y": centre x = a,
    z = b, from y = start toward -Y. axis "-X": centre y = a, z = b, from x = start toward -X."""
    if axis == "Z":
        pnt, dirn = cq.Vector(a, b, start), cq.Vector(0, 0, 1)
    elif axis == "-Y":
        pnt, dirn = cq.Vector(a, start, b), cq.Vector(0, -1, 0)
    else:
        pnt, dirn = cq.Vector(start, a, b), cq.Vector(-1, 0, 0)
    s = cq.Solid.makeCylinder(d / 2, h, pnt, dirn)
    parts.append((name, s, cls))
    return s


# ------------------------------------------------------------------ power enclosure (made: SendCutSend 5052, 1.0 mm)
tray = (cq.Workplane("XY").box(X1 - X0, Y1 - Y0, ZI1 - Z0, centered=False).translate((X0, Y0, Z0))
        .cut(cq.Workplane("XY").box(X1 - X0 - 2 * T, Y1 - Y0 - 2 * T, ZI1 - Z0, centered=False)
             .translate((XI0, YI0, ZI0))))
# inlet cut-out in the left wall, fan holes in the right wall, outlet cut-outs in the back wall
tray = tray.cut(cq.Workplane("XY").box(T * 3, 70, 40, centered=False).translate((X0 - T, 400, 40)))
for yc in (368.0, 430.0):
    tray = tray.cut(cq.Workplane("YZ").circle(28).extrude(T * 3).translate((X1 - 2 * T, yc, 80)))
for xc in (70.0, 110.0):
    tray = tray.cut(cq.Workplane("XZ").rect(24, 28).extrude(-T * 3).translate((xc, Y1 - 2 * T, 56)))
parts.append(("pwr_enc_tray", tray.val(), "pe"))
box("pwr_enc_lid", X0, X1, Y0, Y1, ZI1, ZT, "pe")
box("pwr_enc_barrier", X_BAR, X_BAR + 1.0, YI0, YI1, ZI0, ZI1, "pe")
for i, (x, y) in enumerate(((X0 + 20, Y0 + 20), (X1 - 20, Y0 + 20), (X0 + 20, Y1 - 20), (X1 - 20, Y1 - 20))):
    cyl(f"pwr_foot_{i}", x, y, 0.0, 20.0, Z0, "other")

# ------------------------------------------------------------------ AC compartment (x 41-136)
box("pwr_X0_inlet_EF12", XI0, 101.0, 400.0, 470.0, 40.0, 80.0, "ac")          # body behind the left wall
box("pwr_X0_inlet_flange", X0 - 4.0, X0, 395.0, 475.0, 35.0, 85.0, "ac")        # outside face (C20 + switch)
box("pwr_rail_ac", 95.0, 129.0, 225.0, 340.0, ZI0, ZI0 + RAIL, "pe")
for i, nm in enumerate(("F1", "F2", "F3", "F4", "F5")):
    box(f"pwr_{nm}_fuseholder", 95.0, 129.0, 225.0 + 17.5 * i, 225.0 + 17.5 * (i + 1) - 0.5, ZI0 + RAIL, 64.0, "ac")
for i, nm in enumerate(("XL", "XN")):
    box(f"pwr_{nm}_ac_terminal", 95.0, 129.0, 316.0 + 6.2 * i, 316.0 + 6.2 * (i + 1) - 0.2, ZI0 + RAIL, 50.0, "ac")
box("pwr_XPE_terminal", 95.0, 129.0, 330.0, 336.0, ZI0 + RAIL, 50.0, "pe")
for i, xc in enumerate((70.0, 110.0)):
    box(f"pwr_XS{i + 1}_outlet_C13", xc - 15.0, xc + 15.0, YI1 - 30.0, YI1, 40.0, 72.0, "ac")
box("pwr_PE_stud", 50.0, 62.0, 230.0, 242.0, ZI0, 30.0, "pe")

# ------------------------------------------------------------------ SELV compartment (x 137-494)
yf = YI0 + RAIL                  # front-wall rail face
box("pwr_rail_front", 140.0, XI1, YI0, yf, 50.0, 85.0, "pe")
box("pwr_A1_PNOZ_m_B0", 140.0, 185.0, yf, yf + 120.0, 15.0, 116.0)
box("pwr_A2_PNOZ_m_EF_8DI", 185.0, 207.5, yf, yf + 120.0, 15.0, 116.0)     # input expansion (PM Q3: SF-13 2nd channel)
for i, nm in enumerate(("K1", "K2", "K5A", "K5B", "K6", "K7")):
    x = 207.5 + 45.0 * i
    box(f"pwr_{nm}_contactor", x + 0.5, x + 44.5, yf, yf + 113.0, 39.0, 96.5)
box("pwr_X3_terminals", 478.0, 493.0, yf, yf + 45.0, 40.0, 95.0)
yp1 = 346.0
box("pwr_PS1_HRP600_motion", 145.0, 363.0, yp1, yp1 + 63.5, ZI0, ZI0 + 105.0)
box("pwr_PS2_HRP600_heater", 145.0, 363.0, yp1 + 66.0, yp1 + 129.5, ZI0, ZI0 + 105.0)
yb = YI1 - RAIL                  # back-wall rail face
box("pwr_rail_back", 140.0, XI1, yb, YI1, 40.0, 75.0, "pe")
box("pwr_PS3_HDR150_24", 145.0, 250.0, yb - 54.5, yb, ZI0, ZI0 + 90.0)
box("pwr_PS4_HDR150_12", 252.0, 357.0, yb - 54.5, yb, ZI0, ZI0 + 90.0)
box("pwr_PS5_MDR60_5", 370.0, 410.0, yb - 100.0, yb, ZI0, ZI0 + 90.0)
box("pwr_K3_relay", 412.0, 434.5, yb - 75.0, yb, 20.0, 100.0)
box("pwr_K4_relay", 435.0, 457.5, yb - 75.0, yb, 20.0, 100.0)
box("pwr_SSR1_heater", 459.0, 493.0, yb - 75.0, yb, ZI0, ZI0 + 90.0)
box("pwr_FB1_ATO_block", 370.0, 490.0, 338.0, 383.0, ZI0, 44.0)
box("pwr_FB2_ATO_block", 370.0, 490.0, 386.0, 431.0, ZI0, 44.0)
cyl("pwr_C1_bulk_4700uF", 440.0, 446.0, ZI0, 28.0, 60.0)
box("pwr_R1_bleeder_10R", 479.0, XI1, 280.0, 330.0, 50.0, 78.0)
for i, yc in enumerate((368.0, 430.0)):
    box(f"pwr_M{i + 1}_fan_60", XI1 - 25.0, XI1, yc - 30.0, yc + 30.0, 50.0, 110.0)
box("pwr_B1_thermostat_55C", 300.0, 320.0, yf + 115.0, yf + 120.0, 100.0, 112.0)
# cable glands M20 on the back wall outer face (field cables to the deck pass-throughs)
for j, xc in enumerate((160.0, 190.0, 220.0, 250.0, 280.0, 310.0, 340.0)):
    s = cq.Solid.makeCylinder(12.0, 15.0, cq.Vector(xc, Y1, 100.0), cq.Vector(0, 1, 0))
    parts.append((f"pwr_gland_M20_{j}", s, "other"))

# ------------------------------------------------------------------ operator panel (printed PETG box, SELV only)
o = P.OPP
opbox = (cq.Workplane("XY").box(o["x1"] - o["x0"], o["y1"] - o["y0"], o["z1"] - o["z0"], centered=False)
         .translate((o["x0"], o["y0"], o["z0"]))
         .faces(">Y").shell(-2.5))
parts.append(("op_box", opbox.val(), "other"))
yfp = o["y0"]
cyl("op_S1_estop_collar", 95.0, 80.0, yfp, 60.0, 3.0, "other", axis="-Y")
cyl("op_S1_estop_head", 95.0, 80.0, yfp - 3.0, 40.0, 34.0, "other", axis="-Y")
cyl("op_S10_key_switch", 150.0, 98.0, yfp, 30.0, 22.0, "other", axis="-Y")
cyl("op_S3_reset_main", 190.0, 98.0, yfp, 30.0, 16.0, "other", axis="-Y")
cyl("op_S4_reset_wet", 190.0, 58.0, yfp, 30.0, 16.0, "other", axis="-Y")
cyl("op_H1_lamp_safety_ok", 150.0, 58.0, yfp, 26.0, 12.0, "other", axis="-Y")
cyl("op_S5_door_request", 212.0, 78.0, yfp, 22.0, 12.0, "other", axis="-Y")
s = cq.Solid.makeCylinder(9.0, 18.0, cq.Vector(o["x1"], 90.0, 70.0), cq.Vector(1, 0, 0))
parts.append(("op_X10_M12_enable_socket", s, "other"))
box("op_cradle_enable", 22.0, 58.0, 50.0, 210.0, 35.0, 45.0, "other")
box("op_S11_enabling_device", 24.0, 56.0, 60.0, 200.0, 45.0, 88.0, "other")

# ------------------------------------------------------------------ wet-side e-stop (FRM-ENC mounts it in the left band)
e2 = P.ES2
box("es2_box", e2["x0"] + 2.0, e2["x1"], e2["y0"], e2["y1"], e2["z0"], e2["z1"], "other")
# head toward -Y (the operator stands at the left side / front-left corner): stays inside x 0-40, no protrusion
cyl("es2_S2_estop_head", (e2["x0"] + e2["x1"]) / 2 + 1.0, (e2["z0"] + e2["z1"]) / 2, e2["y0"], 38.0, 34.0, "other",
    axis="-Y")

# ------------------------------------------------------------------ SF-13 detector under the roof
zc = P.DECK_TOP + P.CEIL_ABOVE_DECK
cyl("det_SF13_B13_smoke", P.DET["cx"], P.DET["cy"], zc - P.DET["h"], P.DET["d"], P.DET["h"], "other")
cyl("det_SF13_B18_heat", P.DET2["cx"], P.DET2["cy"], zc - P.DET2["h"], P.DET2["d"], P.DET2["h"], "other")

# ------------------------------------------------------------------ export
out = HERE / "export"
out.mkdir(exist_ok=True)
(HERE / "step").mkdir(exist_ok=True)
COL = {"ac": (0.85, 0.25, 0.2), "selv": (0.2, 0.45, 0.8), "pe": (0.75, 0.77, 0.8), "other": (0.5, 0.5, 0.5)}


def assy(skip=(), only=None):
    a = cq.Assembly(name="ELC-PWR")
    for n, s, c in parts:
        if n in skip or (only and not n.startswith(only)):
            continue
        a.add(s, name=n, color=cq.Color(*COL[c]))
    return a


assy().save(str(out / "ELC-PWR.step"))
assy(("pwr_enc_lid",)).save(str(HERE / "step" / "ELC-PWR_open.step"))
assy(("pwr_enc_lid",), only=("pwr_", "op_")).save(str(HERE / "step" / "ELC-PWR_underdeck_open.step"))
assy(only=("pwr_", "op_")).save(str(HERE / "step" / "ELC-PWR_underdeck.step"))

# ------------------------------------------------------------------ report
L = ["ELC-PWR CAD report (pwr_cad.py); bench frame, mm", ""]
L.append(f"{'part':30s} {'class':6s} {'x':>15s} {'y':>15s} {'z':>15s} {'vol cm3':>8s}")
for n, s, c in parts:
    bb = s.BoundingBox()
    L.append(f"{n:30s} {c:6s} {bb.xmin:7.1f}-{bb.xmax:7.1f} {bb.ymin:7.1f}-{bb.ymax:7.1f} {bb.zmin:7.1f}-{bb.zmax:7.1f} "
             f"{s.Volume() / 1e3:8.1f}")


def vol_common(a, b):
    c = BRepAlgoAPI_Common(a.wrapped, b.wrapped)
    g = GProp_GProps()
    BRepGProp.VolumeProperties_s(c.Shape(), g)
    return g.Mass()


def dist(a, b):
    d = BRepExtrema_DistShapeShape(a.wrapped, b.wrapped)
    return d.Value()


L += ["", "Interference check (mm³ > 1 between distinct parts; rails and the parts on them, the tray and parts in its",
      "walls, and the panel box and its devices are mounted contacts, not interference):"]
mounted = [("pwr_rail", "pwr_"), ("pwr_enc_tray", "pwr_X0"), ("pwr_enc_tray", "pwr_XS"), ("pwr_enc_tray", "pwr_gland"),
           ("pwr_enc_tray", "pwr_M"), ("pwr_enc_tray", "pwr_R1"), ("pwr_enc_tray", "pwr_foot"), ("op_box", "op_"),
           ("op_cradle", "op_S11"), ("op_S1_estop_collar", "op_S1_estop_head"), ("es2_box", "es2_"), ("pwr_X0_inlet_EF12", "pwr_X0")]
bad = 0
for i, (na, a, _) in enumerate(parts):
    for nb, b, _ in parts[i + 1:]:
        if any((na.startswith(p) and nb.startswith(q)) or (nb.startswith(p) and na.startswith(q)) for p, q in mounted):
            continue
        ba, bb = a.BoundingBox(), b.BoundingBox()
        if ba.xmax < bb.xmin or bb.xmax < ba.xmin or ba.ymax < bb.ymin or bb.ymax < ba.ymin or ba.zmax < bb.zmin or \
                bb.zmax < ba.zmin:
            continue
        v = vol_common(a, b)
        if v > 1.0:
            bad += 1
            L.append(f"  INTERFERENCE {na} x {nb}: {v:.1f} mm³")
L.append(f"  -> {bad} interferences")

L += ["", f"Mains spacing (R17): bare AC parts vs earthed metal they are not mounted on (design >= {P.DESIGN_MAINS_TO_PE}"
      f" mm) and vs SELV parts (design >= {P.DESIGN_MAINS_TO_SELV} mm, earthed barrier between); straight-line distance,",
      "so the real creepage path around the barrier is longer. The inlet and outlets are certified parts in their own",
      "wall cut-outs (their spacing to that wall is their IEC 60320 approval)."]
ac = [(n, s) for n, s, c in parts if c == "ac"]
pe = [(n, s) for n, s, c in parts if c == "pe" and n not in ("pwr_rail_ac", "pwr_XPE_terminal", "pwr_PE_stud")]
selv = [(n, s) for n, s, c in parts if c == "selv"]
fails = 0
for na, a in ac:
    own = "pwr_enc_tray" if na.startswith(("pwr_X0", "pwr_XS")) else None
    dpe = min((dist(a, b), nb) for nb, b in pe if nb != own)
    dse = min((dist(a, b), nb) for nb, b in selv)
    ok = dpe[0] >= P.DESIGN_MAINS_TO_PE and dse[0] >= P.DESIGN_MAINS_TO_SELV
    fails += not ok
    L.append(f"  {na:26s} to earthed {dpe[0]:6.1f} mm ({dpe[1]}); to SELV {dse[0]:6.1f} mm ({dse[1]})  "
             f"{'ok' if ok else 'CHECK'}")
L.append(f"  -> {fails} spacing violations; minimum required by 61010-1 (pwr_calcs G): clearance "
         f"{P.CLR_BASIC}/{P.CLR_REINF} mm, creepage {P.CRP_BASIC_6066}/{2 * P.CRP_BASIC_6066:.1f} mm (basic/reinforced)")
allbb = cq.Compound.makeCompound([s for _, s, _ in parts if s is not None]).BoundingBox()
L.append("")
L.append(f"Power enclosure outer: x {X0}-{X1}, y {Y0}-{Y1}, z 0-{ZT} (feet 3 mm); clear to the deck grid "
         f"{P.UNDER_DECK_CLEAR_MIN - ZT:.1f} mm with the feet fully down")
L.append(f"Whole unit bounding box: x {allbb.xmin:.1f}-{allbb.xmax:.1f}, y {allbb.ymin:.1f}-{allbb.ymax:.1f}, "
         f"z {allbb.zmin:.1f}-{allbb.zmax:.1f}")
(HERE / "pwr_cad_output.txt").write_text("\n".join(L) + "\n")
print("\n".join(L))
