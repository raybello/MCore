#!/usr/bin/env python3
"""JLCPCB CNC order packages for the three large 6061 parts moved off the Carvera (owner decision 2026-12-14,
carvera-rev1.md section 6a, ORD-018). PGM-BOM, Plane MCORE-62.

Run:  python3 00-program/bom/calcs/jlc_cnc_package.py          (needs tools/requirements.txt + matplotlib)

For each part it writes into the owning unit's 04-build/jlcpcb/ folder:
  <PART>.step          the part as it goes to JLCPCB (from the unit's 02-design STEP, changes listed in MODS)
  <PART>.pdf           2-page drawing: page 1 views + general notes + title block, page 2 feature/tolerance table
                       and the check on receipt. JLC wants the 3D and 2D files with the same base name.
  <PART>_renders.png   tools/render.py part views (AGENTS.md 6a)
The README.md beside them is written by hand (it carries the decisions); this script only regenerates the files.

Every tolerance below has a source: the unit design, an ICD, or "set here" with its reason. JLC capability
(read 2026-12-14): default ISO 2768-m when no tolerance is given; tightest +/-0.02 mm on features annotated in a 2D
drawing; threads must be modelled at tap-drill size and specified in the drawing
(https://jlccnc.com/capabilities/cnc-machining-service, https://jlccnc.com/help/article/cnc-machining-ordering-guidelines,
https://jlccnc.com/help/article/threaded-hole-guideline). Rows flagged "TIGHTER THAN JLC" say how they are checked
or finished in house.
"""
from __future__ import annotations

import math
import subprocess
import sys
from pathlib import Path

import cadquery as cq
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.backends.backend_pdf import PdfPages  # noqa: E402
from OCP.gp import gp_Ax2, gp_Dir, gp_Pnt  # noqa: E402
from OCP.HLRAlgo import HLRAlgo_Projector  # noqa: E402
from OCP.HLRBRep import HLRBRep_Algo, HLRBRep_HLRToShape  # noqa: E402

ROOT = Path(__file__).resolve().parents[3]
PRS = ROOT / "stations/precision-station/units"
ORDER = "ORD-018"
DATE = "2026-12-14"

GENERAL = [
    "Material 6061-T6 (all three unit designs). Certificate of conformity for the material if JLC offers it free.",
    "Finish: AS MACHINED, deburred. NO anodize, NO bead blast (keeps H7 bores, datum faces and grooves as cut).",
    "Untoleranced dimensions: ISO 2768-m (JLC default). The STEP is the master geometry; this drawing adds",
    "  threads, datums and the tolerances in the table on page 2.",
    "Threads: holes are modelled at tap-drill size; thread size and depth per the table. Metric coarse, 6H.",
    "Break external edges 0.2 max (JLC default) EXCEPT edges marked SHARP in the table.",
    "Internal corners: tool radius allowed where the STEP shows a sharp internal corner (pockets, steps).",
    "Units mm. Do not scale the views.",
]

# ------------------------------------------------------------------------------------------------ part data
# view markers: (label, (x, y, z)) in the STEP frame of the part as sent to JLC
FST = dict(
    pid="FST-BAS-M", unit="PRS-FST", plane="MCORE-24", dir=PRS / "fine-stage",
    src="02-design/cad/FST-BAS_base-frame.step", name="Fine-stage base frame, v1.0 (metal)",
    shift=(0, 0, 118.83),
    frame="Part frame: origin at the centre of the underside (datum A), +Z up; angles from +X, counter-clockwise. "
          "Stage frame z = part z - 118.83 (fst_cad.py Z_BASE_BOT).",
    qty="1 (1 per cell; no spares agreed)",
    sources="PRS-FST design.md (R10, R11, fabrication routes), fst_cad.py, ICD-08 8.4",
    rows=[
        ("1", "Underside (interface plane on the PRS-CXY riser pads)", "Datum A, flatness 0.02",
         "ICD-08 8.4: pads coplanar <= 20 um", "TIGHTER THAN JLC standard: ask for it; check on a surface plate "
         "with a 0.01 mm indicator; if > 0.02, face it on the Carvera (Ø140 fits) or lap on float glass"),
        ("2", "2 x Ø4 H7 dowel holes, 5 deep, on R60 at 60° (B, round pin) and 300° (C, diamond pin)",
         "Ø4.000 +0.012/0; chord B-C 103.92 ±0.02; on R60 ±0.02 to the Ø16 axis",
         "ICD-08 8.4 (2 x Ø4 H7 on R60 at 60/300°)", "H7 is TIGHTER THAN JLC ±0.02: ask for reamed; check with the "
         "Ø4 h6 pin (slides in, no shake); if tight, hand reamer Ø4 H7 (PRS-DCK C-REAM4)"),
        ("3", "3 x M4 clearance Ø4.5 through on R60 at 0/120/240°, cbore Ø7.5 from the top to 2.0 above A",
         "Position ±0.1 (Ø4.5 on M4 leaves 0.25 per side)", "ICD-08 8.4; fst_cad.py", "JLC standard"),
        ("4", "Ø16 central cable hole through; 3 x Ø22 lightening holes on R36 at 0/120/240°", "ISO 2768-m",
         "fst_cad.py; ICD-08 8.4 cable passage", "JLC standard"),
        ("5", "3 pedestal pad faces (motor rear caps), normal to the motor axes, 54.74° to A; pad centre ~z 33.1",
         "Each pad ±0.05 in position along its normal to A and B; angle ±0.1°",
         "set here: motor axes meet at the kinematic centre (design §A); the through-bolt clamp takes <= 0.05",
         "5-axis or tilted-fixture job (JLC quotes it; Carvera note: 35.26° fixture). Check: motor rear caps sit "
         "flat (0.05 feeler) at assembly; shim if not"),
        ("6", "4 x Ø3.4 per pad along the motor axis on the NEMA 17 31 mm square, Ø6.5 cbore from inside, "
              "pad left 6.0", "Pattern ±0.1", "fst_cad.py (nema_screw 31, pad_t 6)",
         "JLC standard; holes are inclined (same setup as 5)"),
        ("7", "Horn-sweep keep-out cuts (R35 discs) and hollow pedestal cores", "ISO 2768-m",
         "fst_cad.py (keep-out for the rotor sweep)", "JLC standard; no tolerance on the cores"),
    ],
    checks=["Mass 383 g ±5 % (fst_cad_output.txt: 382.8 g, 6061).",
            "Underside flatness ≤ 0.02 (surface plate + indicator).",
            "Ø4 h6 pins fit both dowel holes; part drops onto the PRS-CXY top plate pins (or a printed gauge "
            "with the R60 pattern) without force.",
            "A NEMA 17 motor (17HS3401 class) sits flat on each pad with its 4 bolts through."],
    markers={"top": [("2", (60 * math.cos(math.radians(60)), 60 * math.sin(math.radians(60)), 0)),
                     ("2", (60 * math.cos(math.radians(300)), 60 * math.sin(math.radians(300)), 0)),
                     ("3", (60, 0, 0)), ("4", (0, 0, 0))],
             "front": [("1", (0, -70, 0)), ("5", (-30.9, 1.85, 33.1))]},
)

DCK = dict(
    pid="DCK-BAR", unit="PRS-DCK", plane="MCORE-27", dir=PRS / "tool-dock",
    src="02-design/cad/DCK-BAR.step", name="Dock bar (kinematic tool dock), rev B side slide-in",
    shift=(0, 0, 0),
    frame="Dock frame Fz (design): dock centre C (magnet-cup axis) at x 0, y -60; z above the focal plane. "
          "Pad top (datum A) at z 36.70; end-block back faces (datum B) at y -50.8.",
    qty="1 (1 per cell; no spares agreed)",
    sources="PRS-DCK design.md 2 and 5, dck_params.py, dck_cad.py, bom.csv (DCK-BAR, C-SCR), ICD-08 8.7; "
            "rev B: 04-build/jlcpcb/dck_bar_rev_b.py, 04-build/verification/side_slide_scene.py (owner decision 2026-12-14)",
    rows=[
        ("1", "Central pad top face z 36.70 (vee grooves, bosses and posts are referenced to it)",
         "Datum A, flatness 0.02 over the pad (|x| ≤ 40)", "set here: the six pin grooves must lie in one plane "
         "(ball heights, design R01)", "TIGHTER THAN JLC standard: check with an indicator on a surface plate"),
        ("2", "End-block back faces y -50.8 (bolt to the column front faces)", "Datum B, coplanar 0.05",
         "set here; Y is shimmed at commissioning (design 3)", "JLC ±0.05 class"),
        ("3", "Magnet-cup bore Ø15.2 through on C (datum C); cbore Ø22.4 x 3.0 from the underside",
         "Ø15.2 ±0.05; cbore depth 3.0 ±0.1", "dck_cad.py (cup body Ø15.0, flange Ø22)",
         "JLC ±0.05 class; depth set by shims under the flange (calcs C)"),
        ("4", "6 vee grooves (3 pairs at 270/30/150° about C), width 4.00, depth 2.236 from A, r 15.5…26.5, "
              "pair centres 7.071 apart", "Width 4.00 +0/-0.01; depth 2.236 ±0.02 (equal ±0.02 between grooves); "
              "spacing 7.071 ±0.02; groove edges SHARP (deburr ≤ 0.05)",
         "design 2 + bom note (4.00 -0.01 light press of ISO 8734 Ø4 m6 pins); dck_params.py PIN_SPACING; "
         "sharp edge: wall is only 0.236 above the pin equator",
         "Width -0.01 is TIGHTER THAN JLC ±0.02: call it out in the quote. Check with the pins (light press by "
         "hand, no shake) and a Ø4 gauge pin; if wide, retaining compound (Loctite 638) + the M2.5 end clamps, "
         "accepted by PRS-DCK before use"),
        ("5", "6 x M2.5 x 0.45, Ø2.05 tap drill 7 deep, thread 5, at r 13.5 and 28.5 on each groove axis",
         "Position ±0.1", "dck_cad.py (pin-end clamps); bom C-SCR M2.5x6", "JLC thread size list not readable; "
         "if M2.5 is refused, JLC drills Ø2.05 and the owner taps by hand"),
        ("6", "2 x M2 x 0.4 in the Ø22.4 cbore floor at (±9, -60), Ø1.6 x 4 deep, thread 3",
         "Position ±0.1", "ADDED in this package: DCK-CUP flange has 2 x Ø2.2 at R9, 0/180° (dck_cad.py) and "
         "bom C-SCR lists M2x6 x2 for the cup, but the bar STEP had no holes for them",
         "Hand tap if JLC refuses M2"),
        ("7", "2 port bosses U1 (21,-63), U2 (21,-71): Ø6 to z 39.164, O-ring gland Ø5.9/Ø1.5 x 0.567 deep, "
              "Ø1.5 bore; M5 x 0.8 from the underside, Ø4.2 x 6, thread 5",
         "Boss top 39.164 ±0.03 (to A); gland depth 0.567 ±0.03", "design 2 (R12: 15 % squeeze of AS568-001)",
         "±0.03 is within JLC's ±0.02 capability when annotated; check squeeze on assembly (seal holds 80 kPa vacuum)"),
        ("8", "REV B: 3 lead-in posts (front pair at x ±8…16, y -92.5…-88.5; side post at x 28.5…32.5, "
              "y -66…-54): inner faces 28.5 from C, straight to z 40.5, 45° x 1.0 chamfer to z 41.5",
         "Inner faces ±0.05; top z 41.5 ±0.05 (to A)", "dck_bar_rev_b.py (side slide-in: the ball plate passes over "
         "the posts 2.5 mm high at the 4.5 mm slide lift). Rev A had 6 posts to z 44.5",
         "JLC standard; top ±0.05 annotated"),
        ("9", "Hall pocket 6.2 x 4.2 to z 35.1 at (0,-69.5) + Ø2.5 wire hole; 12-pin and 20-pin connector "
              "windows through. REV B: pad back edge at y -41.5 (rev A -25), no tool opening (filled)",
         "Back edge y -41.5 ±0.1; rest ISO 2768-m", "dck_cad.py; dck_bar_rev_b.py (the scribe column hangs "
         "3.5 mm behind this edge, PRS-T1S rev B)", "JLC standard"),
        ("10", "4 x M6 clearance Ø8 through the end blocks along Y at x ±117.7, z 18 and 30; cbore Ø11 x 6 from "
              "the front face", "Position ±0.1 (±1 mm adjustment by design)", "ICD-08 8.7; design 2",
         "JLC standard. The Ø4 dowel per end block is match-reamed at commissioning, NOT by JLC"),
        ("11", "Underside lightening pockets in both arms (5 skin, 4 walls)", "ISO 2768-m", "dck_cad.py",
         "JLC standard"),
    ],
    checks=["Mass ≈ 342 g (rev B, this package: 341.9 g; rev A 375.3 g: the back strip and 3 posts are removed).",
            "Pad flatness ≤ 0.02; groove floors equal within 0.02 (indicator on A).",
            "Six Ø4 m6 x 10 pins press in by hand, no shake; Ø6 ball sits on each pair.",
            "Threads: M2.5 x 6, M2 x 2, M5 x 2 gauge or screw in.",
            "Cup DCK-CUP drops into Ø15.2 and its flange into the Ø22.4 cbore."],
    markers={"top": [("3", (0, -60, 36.7)), ("4", (0, -81, 36.7)), ("7", (21, -63, 36.7)),
                     ("8", (0, -88.5, 40)), ("10", (117.7, -70, 30)), ("10", (-117.7, -70, 30))],
             "front": [("1", (-40, -100, 36.7)), ("2", (-130, -50.8, 24))]},
)

MFR = dict(
    pid="MFR-108", unit="PRS-MFR", plane="MCORE-22", dir=PRS / "metrology-frame",
    src="02-design/cad/step/MFR-108_bridge_plate.step", name="Bridge plate 290 x 150 x 25.4 (rev. B)",
    shift=(0, 0, 0),
    frame="Part frame (frame.py bridge_plate): x centred, y 0 = pad front face (datum A, the PRS-OPT face), "
          "back face y 25.4, z 0 = plate bottom (datum C). At the nominal clear height 272.5 the bottom is at "
          "station z 272.5.",
    qty="1 (1 per cell; no spares agreed)",
    sources="PRS-MFR design.md (bridge plate, rev. B), calcs/params.py, frame.py, ICD-08 8.6 / 8.8",
    rows=[
        ("1", "Pad front face y 0, |x| ≤ 104.5 (PRS-OPT mounting face, facing -Y)", "Datum A, flatness 0.05",
         "ICD-08 8.6: flat, ≤ 2 mrad (0.24 mm over 120 mm), shim allowed; 0.05 set here, well inside",
         "JLC standard"),
        ("2", "End-flange faces y 10.8 (sit on the column back faces), both ends", "Datum B: coplanar 0.05, "
              "parallel to A 0.05, step A-B 10.80 ±0.05", "set here: bolted friction joint (params.py "
              "K_PLATE_ROW) wants full face contact; A ∥ B keeps the 2 mrad of ICD-08 8.6",
         "JLC ±0.05 class; check with an indicator on a surface plate"),
        ("3", "Plate bottom z 0 (height datum)", "Datum C, square to A 0.1", "params.py BP_ROWS / OPT pattern "
              "are measured from it", "JLC standard"),
        ("4", "4 x M6 x 1.0 in the pad at (±25, 47.5) and (±25, 127.5), Ø5.0 x 15 deep, thread 12",
         "Position ±0.1 to the dowels", "ICD-08 8.6 (H_w+80 / +160 at clear height 272.5); params.py OPT_PAT",
         "JLC standard (PRS-OPT side has clearance holes)"),
        ("5", "2 x Ø4 H7 dowel holes x 8 deep in the pad at (0, 37.5) and (0, 134.5)",
         "Ø4.000 +0.012/0; 97.00 ±0.02 apart; on x 0 ±0.02", "ICD-08 8.6 (H_w+70 / +167, 97 apart)",
         "H7 is TIGHTER THAN JLC ±0.02: ask for reamed; check with a Ø4 h6 pin; hand reamer Ø4 H7 if tight"),
        ("6", "12 x Ø6.6 through the end flanges: x ±117.225 and ±137.225, z 15, 65, 115",
         "Position ±0.1", "params.py (column centre ±127.225 ±10, BP_ROWS); M6 clearance", "JLC standard"),
        ("7", "2 back lightening pockets 60 x 120 x 12.7 deep at x ±70, centred in z", "ISO 2768-m",
         "params.py BP_POCKET", "JLC standard"),
    ],
    checks=["Mass 2.12 kg ±5 % (parts_report.md: 2.115 kg).",
            "Pad flatness ≤ 0.05; flange faces coplanar ≤ 0.05 and parallel to the pad (indicator on a surface "
            "plate, plate face down on the flanges).",
            "Ø4 h6 pins fit both dowel holes; the PRS-OPT back plate (or a printed gauge of ICD-08 8.6) drops "
            "on both pins and the 4 M6 screws start by hand.",
            "M6 bolts pass all 12 flange holes into a column (or the rig column RIG-COL pattern)."],
    markers={"front": [("1", (0, 0, 75)), ("4", (25, 0, 47.5)), ("5", (0, 0, 37.5)), ("5", (0, 0, 134.5)),
                       ("6", (127.225, 0, 115)), ("3", (-60, 0, 0))],
             "top": [("2", (125, 10.8, 150))]},
)

PARTS = [FST, DCK, MFR]


# ------------------------------------------------------------------------------------------------ geometry
def load(p):
    s = cq.importers.importStep(str(p["dir"] / p["src"])).val()
    if any(p["shift"]):
        s = s.translate(cq.Vector(*p["shift"]))
    return s


def dck_mods(s):
    """DCK-BAR: rebuild the 6 lead-in posts as design.md 2 states, add the 2 x M2 cup holes (rev A), then the rev B
    side slide-in changes of PRS-DCK 04-build/jlcpcb/dck_bar_rev_b.py (owner decision 2026-12-14)."""
    sys.path.insert(0, str(DCK["dir"] / "02-design/calcs"))
    import dck_params as P  # noqa: E402
    cx, cy = P.DOCK_C
    z1 = P.BAR_Z[1]
    f_in = P.BPL_HALF + P.LEADIN_CLEAR
    posts = [(-14, -6, -f_in - 4, -f_in, (0, 1)), (6, 14, -f_in - 4, -f_in, (0, 1)),
             (-f_in - 4, -f_in, -6, 6, (1, 0)), (f_in, f_in + 4, -6, 6, (-1, 0)),
             (-21, -13, f_in, f_in + 4, (0, -1)), (13, 21, f_in, f_in + 4, (0, -1))]
    for x0, x1, y0, y1, nrm in posts:
        # remove the old post above the pad top, then add the post per design: straight to LEADIN_STRAIGHT_TOP,
        # 45° x LEADIN_CHAMFER on the inner (tool-side) top edge up to POST_TOP_Z
        old = cq.Solid.makeBox(x1 - x0 + 0.02, y1 - y0 + 0.02, 20, cq.Vector(cx + x0 - 0.01, cy + y0 - 0.01, z1))
        s = s.cut(old)
        post = cq.Solid.makeBox(x1 - x0, y1 - y0, P.POST_TOP_Z - z1 + 0.01, cq.Vector(cx + x0, cy + y0, z1 - 0.01))
        c = P.LEADIN_CHAMFER
        ztop = P.POST_TOP_Z
        if nrm[1] != 0:      # chamfer along X, inner face at y = y1 (nrm +y) or y0 (nrm -y)
            yf = cy + (y1 if nrm[1] > 0 else y0)
            sgn = -1 if nrm[1] > 0 else 1
            prof = [(yf, ztop - c), (yf, ztop + 0.1), (yf + sgn * (c + 0.1), ztop + 0.1)]
            w = cq.Workplane("YZ").polyline(prof).close().extrude(x1 - x0 + 2).translate((cx + x0 - 1, 0, 0))
        else:                # chamfer along Y, inner face at x = x1 (nrm +x) or x0 (nrm -x)
            xf = cx + (x1 if nrm[0] > 0 else x0)
            sgn = -1 if nrm[0] > 0 else 1
            prof = [(xf, ztop - c), (xf, ztop + 0.1), (xf + sgn * (c + 0.1), ztop + 0.1)]
            w = cq.Workplane("XZ").polyline(prof).close().extrude(-(y1 - y0 + 2)).translate((0, cy + y0 - 1, 0))
        post = post.cut(w.val())
        s = s.fuse(post)
    for sx in (-1, 1):       # 2 x M2 tap drill Ø1.6 x 4 in the cup cbore floor (z0 + 3), from below
        z0 = P.BAR_Z[0] + 3.0
        s = s.cut(cq.Solid.makeCylinder(0.8, 4.0, cq.Vector(cx + sx * 9.0, cy, z0 - 0.01)))
    sys.path.insert(0, str(DCK["dir"] / "04-build/jlcpcb"))
    import dck_bar_rev_b  # noqa: E402
    return dck_bar_rev_b.rev_b(s.clean())


MODS = {"DCK-BAR": dck_mods}

VIEWS = {  # name: (direction toward the viewer, screen x direction)
    "top": ((0, 0, 1), (1, 0, 0)),
    "front": ((0, -1, 0), (1, 0, 0)),
    "right": ((1, 0, 0), (0, 1, 0)),
    "iso": ((1, -1, 1), (1, 1, 0)),
}


def _basis(view):
    n, x = VIEWS[view]
    n = cq.Vector(*n).normalized()
    x = cq.Vector(*x).normalized()
    y = n.cross(x)
    return n, x, y


def hlr(shape, view):
    n, x, _ = _basis(view)
    algo = HLRBRep_Algo()
    algo.Add(shape.wrapped)
    algo.Projector(HLRAlgo_Projector(gp_Ax2(gp_Pnt(0, 0, 0), gp_Dir(n.x, n.y, n.z), gp_Dir(x.x, x.y, x.z))))
    algo.Update()
    algo.Hide()
    h = HLRBRep_HLRToShape(algo)
    out = {"vis": [], "hid": []}
    for key, comps in (("vis", (h.VCompound(), h.OutLineVCompound(), h.Rg1LineVCompound())),
                       ("hid", (h.HCompound(),))):
        for c in comps:
            if c is None or c.IsNull():
                continue
            for e in cq.Shape.cast(c).Edges():
                n_pts = 2 if e.geomType() == "LINE" else 64
                pts = e.positions([i / (n_pts - 1) for i in range(n_pts)])
                out[key].append([(p.x, p.y) for p in pts])
    return out


def proj(view, p):
    _, x, y = _basis(view)
    v = cq.Vector(*p)
    return v.dot(x), v.dot(y)


# ------------------------------------------------------------------------------------------------ drawing
def draw_view(ax, shape, view, markers, title):
    lines = hlr(shape, view)
    for pl in lines["hid"]:
        xs, ys = zip(*pl)
        ax.plot(xs, ys, color="0.65", lw=0.35, ls=(0, (3, 2)))
    for pl in lines["vis"]:
        xs, ys = zip(*pl)
        ax.plot(xs, ys, color="k", lw=0.6)
    allp = [q for pl in lines["vis"] for q in pl]
    if allp:
        xs, ys = zip(*allp)
        x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
        if view != "iso":   # overall dimensions
            dy = 0.06 * max(x1 - x0, y1 - y0)
            ax.annotate("", (x0, y0 - dy), (x1, y0 - dy), arrowprops=dict(arrowstyle="<->", lw=0.5))
            ax.text((x0 + x1) / 2, y0 - dy * 1.15, f"{x1 - x0:.2f}", ha="center", va="top", fontsize=6)
            ax.annotate("", (x1 + dy, y0), (x1 + dy, y1), arrowprops=dict(arrowstyle="<->", lw=0.5))
            ax.text(x1 + dy * 1.2, (y0 + y1) / 2, f"{y1 - y0:.2f}", ha="left", va="center", fontsize=6,
                    rotation=90)
    for lab, p in markers.get(view, []):
        u, v = proj(view, p)
        ax.plot([u], [v], marker="o", ms=9, mfc="none", mec="#c0392b", mew=0.8)
        ax.text(u, v, lab, color="#c0392b", fontsize=7, ha="center", va="center", fontweight="bold")
    ax.set_aspect("equal")
    ax.axis("off")
    ax.set_title(title, fontsize=8, loc="left")


def title_block(fig, p, page):
    fig.text(0.015, 0.015,
             f"MCore · {p['unit']} · {p['pid']}  |  6061-T6, as machined  |  qty {p['qty']}  |  {ORDER} JLCPCB CNC  |  "
             f"Plane MCORE-62 / {p['plane']}  |  jlc_cnc_package.py {DATE}  |  sheet {page}/2",
             fontsize=7, family="monospace",
             bbox=dict(boxstyle="square,pad=0.5", fc="white", ec="black", lw=0.8))


def drawing(p, shape, pdf_path):
    bb = shape.BoundingBox()
    with PdfPages(pdf_path) as pdf:
        fig = plt.figure(figsize=(16.54, 11.69))  # A3 landscape
        fig.suptitle(f"{p['pid']}  ·  {p['name']}", x=0.015, ha="left", fontsize=14, fontweight="bold")
        for i, (v, t) in enumerate([("top", "TOP (looking -Z)"), ("front", "FRONT (looking +Y)"),
                                    ("right", "RIGHT (looking -X)"), ("iso", "ISO (hidden lines dashed)")]):
            ax = fig.add_axes([0.02 + (i % 2) * 0.33, 0.50 - (i // 2) * 0.42, 0.31, 0.38])
            draw_view(ax, shape, v, p["markers"], t)
        notes, k = ["GENERAL NOTES"], 0
        for n in GENERAL:
            if n.startswith("  "):
                notes[-1] += " " + n.strip()
            else:
                k += 1
                notes.append(f"{k}. {n}")
        notes += ["", "FRAME", p["frame"], "",
                  f"Envelope {bb.xlen:.2f} x {bb.ylen:.2f} x {bb.zlen:.2f} mm; volume "
                  f"{shape.Volume() / 1000:.1f} cm³; mass {shape.Volume() * 2.70e-3:.0f} g (6061, 2.70 g/cm³).",
                  "", "Red circles: feature numbers of the table on sheet 2. Datums A, B, C are named in the table.",
                  "", f"Sources: {p['sources']}."]
        import textwrap
        txt = "\n".join("\n".join(textwrap.wrap(n, 62)) or "" for n in notes)
        fig.text(0.685, 0.93, txt, fontsize=7.2, va="top", family="DejaVu Sans")
        title_block(fig, p, 1)
        pdf.savefig(fig)
        plt.close(fig)

        fig = plt.figure(figsize=(16.54, 11.69))
        fig.suptitle(f"{p['pid']}  ·  features, tolerances and checks", x=0.015, ha="left", fontsize=14,
                     fontweight="bold")
        ax = fig.add_axes([0.015, 0.25, 0.97, 0.68])
        ax.axis("off")
        import textwrap
        cols = ["#", "Feature", "Tolerance", "Source", "JLC capability / how checked or finished"]
        widths = [0.025, 0.28, 0.2, 0.22, 0.245]
        wrapw = [3, 62, 42, 46, 56]
        cell = [[textwrap.fill(str(c), w) for c, w in zip(r, wrapw)] for r in p["rows"]]
        t = ax.table(cellText=cell, colLabels=cols, colWidths=widths, loc="upper left", cellLoc="left")
        t.auto_set_font_size(False)
        t.set_fontsize(6.6)
        nl = [max(c.count("\n") + 1 for c in row) for row in cell]
        for (r, c), cl in t.get_celld().items():
            cl.set_height(0.03 if r == 0 else 0.0165 * nl[r - 1] + 0.008)
            cl.get_text().set_va("center")
            if r == 0:
                cl.set_text_props(fontweight="bold")
                cl.set_height(0.03)
            elif "TIGHTER" in cell[r - 1][4]:
                cl.set_facecolor("#fdecea")
        chk = "CHECK ON RECEIPT (before the part goes into the build; record in 04-build/build-log.md)\n" + \
              "\n".join(f"  {i + 1}. {c}" for i, c in enumerate(p["checks"]))
        chk += "\n\nPink rows: tolerance tighter than JLC's standard CNC capability (ISO 2768-m default, " \
               "±0.02 best on annotated features); say so in the quote request and use the check / fallback given."
        fig.text(0.015, 0.21, chk, fontsize=8, va="top")
        title_block(fig, p, 2)
        pdf.savefig(fig)
        plt.close(fig)


def main() -> int:
    only = set(sys.argv[1:])
    for p in PARTS:
        if only and p["pid"] not in only:
            continue
        out = p["dir"] / "04-build/jlcpcb"
        out.mkdir(parents=True, exist_ok=True)
        s = load(p)
        if p["pid"] in MODS:
            s = MODS[p["pid"]](s)
        step = out / f"{p['pid']}.step"
        cq.exporters.export(cq.Workplane().add(s), str(step))
        bb = s.BoundingBox()
        print(f"{p['pid']}: {step.relative_to(ROOT)}  bbox {bb.xlen:.2f} x {bb.ylen:.2f} x {bb.zlen:.2f}  "
              f"vol {s.Volume() / 1000:.2f} cm3  mass {s.Volume() * 2.70e-3:.1f} g  solids {len(s.Solids())}")
        drawing(p, s, out / f"{p['pid']}.pdf")
        subprocess.run([sys.executable, str(ROOT / "tools/render.py"), "part", str(step), "--views",
                        "iso,iso-back,front,top", "--unit", p["unit"], "-o", str(out / f"{p['pid']}_renders.png")],
                       check=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
