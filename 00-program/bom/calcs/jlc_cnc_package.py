#!/usr/bin/env python3
"""JLCPCB CNC order packages for the parts moved off the Carvera (ORD-018). PGM-BOM, Plane MCORE-62.
  * 2026-12-14 (owner decision, carvera-rev1.md section 6a): FST-BAS-M, DCK-BAR, MFR-108 (M1 batch).
  * 2026-12-15 (owner decision, PM item 25, carvera_rev1_results.md split B): WEE-M01, RCK-M05 x 4, WET-R03,
    ARM-INT-P05 (M3 batch).

Run:  python3 00-program/bom/calcs/jlc_cnc_package.py [PART ...]   (needs tools/requirements.txt + matplotlib)
      With part ids only those packages are rewritten (the 2026-12-14 packages are left as ordered).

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
ARM = ROOT / "stations/arm-station/units"
WET = ROOT / "stations/wet-station/units"
CTS = ROOT / "stations/coat-station/units/spin-coater"
ORDER = "ORD-018"
DATE = "2026-12-14"
DATE2 = "2026-12-15"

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

# ------------------------------------------------------------------ M3 batch, owner decision 2026-12-15 (PM item 25)
GENERAL_M3 = [
    "Material 6061-T6 (unit designs; ARM-RCK and ARM-INT name 6061: T6 temper set here, T651 plate is fine).",
    "Finish: AS MACHINED, deburred. NO anodize, NO bead blast, NO chromate/conversion coat (see sheet 2 for why",
    "  per part: bare conductive aluminium, H7 bores and seal faces stay as cut).",
    "Untoleranced dimensions: ISO 2768-m (JLC default). The STEP is the master geometry; this drawing adds",
    "  threads, datums and the tolerances in the table on page 2.",
    "Threads: holes are modelled at tap-drill size; thread size and depth per the table. Metric coarse, 6H.",
    "Break external edges 0.2-0.3 max EXCEPT edges marked SHARP in the table.",
    "Internal corners: tool radius allowed where the STEP shows a sharp internal corner (pockets, steps).",
    "Units mm. Do not scale the views.",
]

WEE = dict(
    pid="WEE-M01", unit="ARM-WEE", plane="MCORE-34", dir=ARM / "wafer-end-effector", date=DATE2,
    src="02-design/cad/ARM-WEE-M01.step", name="Wafer fork neck (flange + rack tabs + strut + base pad)",
    shift=(0, 0, 0), general=GENERAL_M3,
    finish="6061-T6, as machined, BARE (no anodize: ESD ground path)",
    frame="Tool frame Fm (ARM-ATC): origin on the changer axis in interface T, +Z toward the arm. Face A (flange top, "
          "on the ATC-TP plate underside) at z -4.30. The base pad face (datum B, on the paddle WEE-M02) is inclined: "
          "the part is a 3+2 / 5-axis job (or a tilted fixture).",
    qty="1 (1 per cell; no spares agreed)",
    sources="ARM-WEE design.md 3, 8, 13 (R12 ESD, R16 rack, R18 edges), wee_params.py, wee_cad.py (STEP = neck() "
            "on main, vees 2.0 + tab chamfers 1.5 of ARM-RCK review Q4 / MCORE-203, PR #68), ICD-02 2.5, ICD-04 4.3",
    rows=[
        ("1", "Face A: flange top Ø48, z -4.30 (seats on the ATC-TP plate underside)", "Datum A, flatness 0.02",
         "set here: clamps the U1 face seal (AS568-001) and the plate with 3 x M3", "TIGHTER THAN JLC standard: ask "
         "for it; check on a surface plate with a 0.01 indicator; if > 0.02, lap on float glass (PRS-CHK C-LAP)"),
        ("2", "4 x Ø3.4 through on the 30 mm square (±15, ±15) about the axis (M3 into the tapped ATC-TP); "
              "the (-15,-15) hole runs into the strut and is not used", "Position ±0.1 to the axis",
         "ICD-04 4.3 / atc_params.TP_SCREW; wee_params.PLATE_SCREWS", "JLC standard"),
        ("3", "VACUUM CHANNEL, plate side: U1 at (-6, 6): AS568-001 face-seal gland on face A Ø3.0 / Ø0.9 x 0.80 "
              "deep, Ø1.6 drilled through the flange, M5 x 0.8 from the collar underside (Ø4.2 x 4.5, thread 3.5) "
              "for the push-in fitting", "Gland depth 0.80 ±0.03; Ø1.6 open and burr-free",
         "design 3 'Vacuum path'; ICD-02 2.5 seal (same O-ring as PRS-DCK U1/U2)",
         "JLC standard when annotated; check: blow through / vacuum hold on receipt"),
        ("4", "3 rack tabs at 40 / 140 / 230° to r 46, 12 wide, z -7.5 … -10.8; on each underside a radial 90° vee "
              "2.0 deep on r 34…46; 1.5 x 45° lead-in chamfers on both lower side edges of every tab",
         "Vee depth 2.00 ±0.05; vee axis on the radial ±0.05 at r 40; 90° ±0.5°; tab underside z -10.80 ±0.05",
         "ARM-RCK review Q4 / MCORE-203 (PR #68): capture 2.0 mm ≥ DR-03; rck design 13 (±0.05 at r 40)",
         "JLC standard (90° chamfer mill). Check: Ø4 ball in each vee, ball tops level within 0.05"),
        ("5", "Base pad 32 x 26 x 7, face B (on the paddle tail; the paddle pad seats and vacuum groove are on "
              "WEE-M02, not in this order)", "Datum B, flatness 0.02; face A to B angle ±0.1° (±0.5° accepted)",
         "design 13: 'face A to base angle ±0.1°'; the fork pose is taught (ICD-03 1° at release)",
         "JLC standard on a 3+2 setup; if ±0.1° is refused accept ±0.5° (taught out). Flatness: as row 1"),
        ("6", "Base pad: 3 x M3 x 0.5 blind (Ø2.5 tap drill 5.5 deep, thread 4) and 2 x Ø3 H7 dowel holes 4 deep, "
              "from face B; positions per STEP (wee_params BASE_SCREWS / BASE_DOWELS)",
         "Dowels Ø3.000 +0.010/0, 2 holes ±0.02 apart; screws ±0.1",
         "design 3 (3 x M3 flat head from below, 2 dowels Ø3 m6)", "H7 is TIGHTER THAN JLC ±0.02: ask for reamed; "
         "check with a Ø3 m6 pin; hand reamer Ø3 H7 if tight"),
        ("7", "VACUUM CHANNEL, paddle side: M5 x 0.8 port on the base top (Ø4.2 x 4.5, thread 3.5), Ø1.6 through to "
              "face B, AS568-001 gland on face B Ø3.0 / Ø0.9 x 0.80 deep (seals to the paddle groove feed)",
         "Gland depth 0.80 ±0.03", "design 3 'Vacuum path' (O-ring at the base/paddle joint)",
         "JLC standard when annotated; check as row 3"),
        ("8", "Strut (lofted, 3D-finished) between the collar and the base pad; all edges broken 0.3 x 45°",
         "ISO 2768-m", "wee_cad.py neck(); design 8 (R18, IEC 61010-1 8.2.1 no sharp edges)", "JLC standard"),
        ("9", "FINISH: bare 6061, as machined. NO anodize, NO coating, NO marking ink on faces A/B",
         "-", "design R12: ground path wafer > ESD PEEK pad > bare paddle and neck > ground lead; design 9: no anodise "
         "to craze at 115 °C", "Ultrasonic IPA clean in house before assembly (design 9)"),
    ],
    checks=["Mass 81 g ±5 % (29.97 cm³, 6061).",
            "Face A and face B flat ≤ 0.02 (surface plate + indicator).",
            "Ø4 ball in each vee: the three ball tops lie in one plane within 0.05 (indicator from face A side down).",
            "Both vacuum passages open: blow through U1 gland → M5 port and M5 port → base gland.",
            "Ø3 m6 pins fit both dowel holes; M3 and M5 threads gauge or screw in.",
            "Fit test: neck on an ATC-TP plate (3 x M3), base pad on the paddle WEE-M02 (2 dowels, 3 x M3)."],
    markers={"top": [("2", (15, 15, -4.3)), ("3", (-6, 6, -4.3)), ("4", (40 * math.cos(math.radians(40)),
                                                                      40 * math.sin(math.radians(40)), -10.8))],
             "front": [("1", (0, 0, -4.3)), ("5", (25, -30, -60)), ("8", (5, -15, -35))]},
)

RCK = dict(
    pid="RCK-M05", unit="ARM-RCK", plane="MCORE-35", dir=ARM / "tool-rack", date=DATE2,
    src="02-design/cad/ARM-RCK-M05_rack_collar_Fm.step", name="Rack collar for docking tools (class D)",
    shift=(0, 0, 0), general=GENERAL_M3, finish="6061-T6, as machined",
    frame="Tool frame Fm (ARM-ATC): origin on the changer axis in interface T. Top face (datum A, on the ATC-TP plate "
          "underside) at z -4.30; tab underside (vee plane, datum B) at z -10.80.",
    qty="4 (1 per docking tool: scribe, probe, dispense, nozzle; no spares agreed)",
    sources="ARM-RCK design.md 4, 13 (R05, R06), rck_params.py, rck_cad.py collar_d() (STEP on main, PR #68), "
            "ICD-04 4.3 / 4.6",
    rows=[
        ("1", "Top face z -4.30, Ø48 disc (clamped to the ATC-TP plate underside by the tool bracket's 4 x M3)",
         "Datum A, flatness 0.05", "rck design 13: collar face flat to the plate", "JLC standard"),
        ("2", "Thickness: disc and tabs z -4.30 … -10.80 (sets the bracket 6.5 mm lower)",
         "6.50 ±0.05, B parallel to A 0.05", "rck design 4 (tool brackets attach 6.5 mm lower)", "JLC standard"),
        ("3", "3 tabs at 15 / 165 / 270°, 12 wide, r 34…46 (270° tab to r 56.5); radial 90° vee 2.0 deep in each "
              "tab underside on r 34…46; 1.5 x 45° lead-in chamfers on both lower side edges",
         "Vee depth 2.00 ±0.05; vee axis on the radial ±0.05 at r 40; 90° ±0.5°",
         "rck design 13 table (vee depth 2.0 ±0.05, position ±0.05 at r 40); rck_params VEE_DEPTH, TAB_CHAMFER",
         "JLC standard (90° chamfer mill). Check: Ø4 ball in each vee, tops level within 0.05"),
        ("4", "Steel-target pocket Ø10.02 x 2.0 deep in the 270° tab underside at r 51 (Ø10 x 2 zinc-plated steel "
              "disc, bonded flush; target supplied by the tool unit)", "Ø10.02 +0.05/0; depth 2.00 +0.05/0",
         "rck_params TARGET_R/D/T (flush under the N52 rack magnet)", "JLC standard"),
        ("5", "4 x Ø3.4 through on the 30 mm square (±15, ±15) about the axis: the tool bracket's M3 screws pass "
              "through into the tapped plate", "Position ±0.1 to the axis", "ICD-04 4.3 / atc_params.TP_SCREW",
         "JLC standard"),
        ("6", "Ø14 wire bore through at (0, -9) (spring-pin strip / ID leads); U1 / U2 Ø3 bores through at (∓6, 6)",
         "ISO 2768-m", "rck_cad.py collar_d(); atc_params.PORTS", "JLC standard. NOTE: the bom.csv line also names "
         "AS568-001 glands on both faces; the design STEP has plain Ø3 bores and this order follows the STEP "
         "(question to ARM-RCK in the README)"),
    ],
    checks=["Mass 35 g ±5 % each (12.88 cm³, 6061).",
            "Thickness 6.50 ±0.05 at 4 points; top face flat ≤ 0.05.",
            "Ø4 ball in each vee: ball tops level within 0.05 (indicator, collar top face down on a surface plate).",
            "The Ø10 x 2 steel target sits flush ±0.05 in its pocket.",
            "Collar on an ATC-TP plate with 4 x M3: no rock; tabs clear the ARM-ATC lug inserts (assembly check)."],
    markers={"top": [("5", (15, 15, -4.3)), ("6", (0, -9, -4.3)), ("4", (0, -51, -10.8)),
                     ("3", (40 * math.cos(math.radians(15)), 40 * math.sin(math.radians(15)), -10.8))],
             "front": [("1", (0, 0, -4.3)), ("2", (-24, 0, -7.5))]},
)

WR3 = dict(
    pid="WET-R03", unit="WET-BNC", plane="MCORE-40", dir=WET / "wet-bench", date=DATE2,
    src_abs=CTS / "02-design/cad/CTS-SPN-M03.step", name="Bearing housing (CTS-SPN M03 drawing)",
    shift=(0, 0, -43.0), general=GENERAL_M3, finish="6061-T6, as machined",
    frame="Part frame: housing axis = Z (datum B), origin on the axis in the flange underside (datum A), +Z up. "
          "CTS / WET frame z = part z + 43 (cts_params HOUSING_Z 43…103).",
    qty="1 (WET-BNC, 1 per cell). CTS-SPN's CTS-M03 is the same drawing and stays on the Carvera (optional line in "
        "ORD-018, owner choice)",
    sources="CTS-SPN design.md 3 + bom CTS-M03 note, cts_params.py (BRG 61800-2Z, BRG_Z, HOUSING_Z), cts_cad.py, "
            "carvera-rev1.md section 5 (H7 reamer fallback); WET-BNC design.md 13 (R03 = CTS drawing); open seats and "
            "flange holes in cts_cad.py (PR #71, owner decision 2026-12-15)",
    rows=[
        ("1", "Flange underside z 0, Ø60 (seats on the drive plate CTS-M02 / WET-W02)",
         "Datum A, flatness 0.02; perpendicular to B 0.02", "set here: spindle tilt; CTS-SPN-R02 chuck runout ≤ 0.05",
         "TIGHTER THAN JLC standard: ask for it (lathe facing in the bore setup); check with the indicator on the "
         "shaft; face on the Carvera if > 0.02"),
        ("2", "2 bearing seats Ø19 H7 x 6.0 deep, one from each end (z 0…6 and 54…60), shoulders at z 6 and 54 "
              "(inner faces 48.0 apart); 0.5 x 45° entry chamfers. Common axis = datum B",
         "Ø19.000 +0.021/0; coaxial Ø0.01; shoulders 48.00 ±0.05 apart",
         "CTS bom CTS-M03 (two Ø19 H7 bores 48 apart, coaxial ≤ 0.01); 61800-2Z OD 19 x 5 (cts_params BRG)",
         "H7 and coaxial 0.01 are TIGHTER THAN JLC ±0.02: ask for a turned part, both seats in one chucking if they "
         "can (else from both ends on the flange). Check: bore gauge + both bearings and the J01 shaft turn freely, "
         "chuck runout in 05. Fallback (carvera-rev1.md 5): seats at Ø18.90 +0.05/0 and a Ø19 H7 hand reamer from "
         "each end on a pilot in the other seat"),
        ("3", "Ø12.5 through between the seats (shaft Ø10 clearance)", "ISO 2768-m", "cts_cad.py", "JLC standard"),
        ("4", "4 x Ø3.4 through the flange on PCD 50 at 45 / 135 / 225 / 315° (M3 x 10 SHCS into the drive plate)",
         "Position ±0.1", "cts_params HOUSING_SCREW_*; CTS-M02 / WET-W02 carry the 4 x M3 tapped holes (PR #71)",
         "JLC standard"),
        ("5", "Ø40 tube z 5…60, Ø60 x 5 flange", "ISO 2768-m", "cts_params HOUSING_OD, cts_cad.py", "JLC standard"),
        ("6", "BEARING RETENTION (no feature on this part beyond the shoulders): outer rings on the shoulders, inner "
              "rings clamped by 2 spacer sleeves between the shaft flange and the pulley (cts_params SLEEVE_*, 20 N "
              "preload); the drive plate closes the lower seat 1.0 mm below the bearing",
         "-", "CTS-SPN cts_calcs E5a-E5g; 04-build/verification/spindle_stack_output.txt (0 mm3, both bearings on "
              "their shoulders)", "-"),
    ],
    checks=["Mass 199 g ±5 % (73.8 cm³, 6061).",
            "Ø19 H7 seats: bore gauge (19.000…19.021); both 61800-2Z bearings push in by hand pressure / light press.",
            "Shaft CTS-J01 (or a Ø10 h6 ground rod) through both bearings turns freely, no tight spot.",
            "Flange underside flat ≤ 0.02; square to the seats: indicator on a rod in the bearings, ≤ 0.02 over Ø56.",
            "M3 screws pass all 4 flange holes into a drive-plate gauge (PCD 50)."],
    markers={"top": [("4", (25 * math.cos(math.radians(45)), 25 * math.sin(math.radians(45)), 5)),
                      ("3", (0, 0, 60))],
             "front": [("1", (-30, -30, 0)), ("2", (0, -30, 3)), ("2", (0, -30, 57)), ("5", (20, -30, 30))]},
)

GENERAL_P05 = [
    "Material 6061-T6 (T6 temper set here; ARM-INT names 6061).",
    "Finish: HARD ANODIZE (Type III) all over, as the ARM-ATC ATC-TP tool plates. No bead blast. The slots, the 3",
    "  pads and the Ø3 pin bore are finished in house after anodizing (sheet 2 rows 1, 2, 6).",
    "Untoleranced dimensions: ISO 2768-m (JLC default). The STEP is the master geometry; this drawing adds",
    "  datums and the tolerances in the table on page 2.",
    "Threads: none (the 4 x Ø2.5 holes stay untapped).",
    "Break external edges 0.2-0.3 max.",
    "Internal corners: tool radius allowed where the STEP shows a sharp internal corner (pockets, steps).",
    "Units mm. Do not scale the views.",
]

P05 = dict(
    pid="ARM-INT-P05", unit="ARM-INT", plane="MCORE-32", dir=ARM / "arm-integration", date=DATE2,
    src_abs=ARM / "tool-changer/02-design/cad/ARM-ATC-TP.step", name="Teach pin tool: ICD-04 tool plate + Ø3 pin body",
    shift=(0, 0, 0), general=GENERAL_P05, finish="6061-T6, HARD ANODIZE (as the ATC-TP plates)",
    frame="Tool frame Fm (ARM-ATC): interface T (pad tops, datum A) at z 0, plate underside z -4.30. Teach-pin tip "
          "(TCP) at z -44.30, 40.0 below the plate underside, on the tool axis (datum B = slot pattern centre).",
    qty="1 (program re-teaching tool; no spares agreed)",
    sources="ARM-INT design.md (R04 teach procedure, teach error 0.20 per pose), bom ARM-INT-P05, arm_int_cad.py "
            "(TCP 40 mm below the plate); plate features = ARM-ATC ATC-TP (cad/ARM-ATC-TP.step, atc_params.py, bom "
            "ATC-TP note: slots 3.95 finished to Ø4.000 go / Ø4.012 no-go)",
    rows=[
        ("1", "3 pads Ø6 x 0.30 at r 21, 30/150/270° (interface T, z 0)", "Datum A; coplanar 0.005 after lapping",
         "ARM-ATC ATC-TP (lapped pads; pads carry the ICD-04 repeatability)", "TIGHTER THAN JLC standard: ask for "
         "pads +0.02/0 high; lapped in house on film/float glass like the ATC-TP plates (PRS-CHK C-LAP)"),
        ("2", "3 radial slots 4 H7 at 90 / 210 / 330°, r 16 to the rim, through the plate (the ATC locating pins)",
         "Slot width 4.000 +0.012/0, centre planes through the axis ±0.01 (datum B = their common centre)",
         "ATC-TP bom note; atc_params SLOT_W / H7", "TIGHTER THAN JLC ±0.02: ask for 3.95 +0.02/0; finish in house "
         "to a Ø4.000 go / Ø4.012 no-go gauge pin (same procedure and gauge as ARM-ATC's 5 plates)"),
        ("3", "Disc Ø50 x 4.0 + 3 bayonet lugs to Ø56 (2.5 thick, 24° wide at 30/150/270°); pad-PCB pocket "
              "17 x 6.5 x 1.0 from the top at (0, -9) for the ATC-J02 tool pad PCB with the ID resistor 47 k 1 % "
              "(ICD-02 2.7 code 6 = teach pin tool, owner decision 2026-12-15)",
         "Lug underside z -2.80 ±0.02 after anodize (latch stack, atc_params DELTA_TOL ±0.08); pocket depth "
         "1.00 +0.05/0", "ARM-ATC ATC-TP; ICD-02 2.7; atc_params ID_CODES['teach']",
         "JLC ±0.02 annotated; check with the ARM-ATC master: latches OPEN→LOCKED with PRESENT, ID reads 47 k (2.72 V)"),
        ("4", "4 x Ø2.5 on the 30 mm square (ATC-TP tool bracket holes): not tapped on this part", "ISO 2768-m",
         "kept so the plate matches ATC-TP; not used", "JLC standard"),
        ("5", "Pin body Ø10 x 30 under the plate (z -4.30 … -34.30), on the tool axis", "Coaxial to B Ø0.04",
         "ARM-INT R04: teach error budget 0.20 per pose (design calcs); this rev B replaces the Ø60 'blank' "
         "envelope of the design STEP", "JLC standard (one setup with the slots). Check: indicator on the pin "
         "while turning the tool by its slots on 3 pins"),
        ("6", "Ø3 H7 pin bore 6.0 deep from the body end + Ø1.5 x 3 relief; ISO 8734 Ø3 x 16 hardened dowel (m6) "
              "pressed to the bottom: tip z -44.30 (TCP)", "Ø3.000 +0.010/0; depth 6.00 ±0.02 (TCP 40.00 ±0.05 "
         "below the plate underside)", "ARM-INT bom P05 (Ø3 hardened pin, TCP 40 mm below the plate)",
         "H7 is TIGHTER THAN JLC ±0.02: ask for reamed; check with the pin (light press); hand reamer Ø3 H7 if tight. "
         "TCP height measured after pressing (height gauge), offset recorded in 05 if ≠ 40.00"),
        ("7", "FINISH: HARD ANODIZE (Type III, natural or black, 25-50 µm) all over, as the ATC-TP plates (bom ATC-TP: "
              "hard-anodised lugs: the lugs run on the hard-anodised ATC-M04 inserts, μ 0.10 with PTFE, ARM-ATC calcs D)",
         "Grow-on allowed on all faces; slots, pads and the pin bore are finished in house AFTER anodize (rows 1, 2, 6)",
         "owner decision 2026-12-15 (match ATC-TP fully); ARM-ATC design 3 / bom ATC-TP",
         "If JLC cannot hard-anodize, choose their anodize option and flag it on MCORE-189: ARM-ATC decides. "
         "In house after anodize: slots to the Ø4 go/no-go pins, pads lapped, Ø3 H7 bore reamed"),
    ],
    checks=["Mass ≈ 27 g ±5 %.",
            "Hard anodize on the lugs (no bare spots, scratch test on a lug side); slots to the Ø4.000 go / Ø4.012 no-go "
            "gauge pin after finishing; pads lapped coplanar; Ø3 pin bore reamed H7 after anodize.",
            "ATC-J02 pad PCB with 47 k 1 % fits the pocket flush; the master reads ID 47 k (2.72 V, ICD-02 2.7).",
            "Pin pressed to the bottom; TCP 40.00 ±0.05 below the plate underside (height gauge); pin runout about "
            "the slot centre ≤ 0.04 (3 pins in a block, indicator).",
            "Couples and latches on the ARM-ATC master (PRESENT on), uncouples cleanly 5 times."],
    markers={"top": [("1", (21 * math.cos(math.radians(30)), 21 * math.sin(math.radians(30)), 0)),
                     ("2", (20 * math.cos(math.radians(90)), 20 * math.sin(math.radians(90)), 0)),
                     ("3", (0, -9, 0))],
             "front": [("5", (0, 0, -20)), ("6", (0, 0, -42)), ("3", (-27, 0, -1.5))]},
)

PARTS = [FST, DCK, MFR, WEE, RCK, WR3, P05]


# ------------------------------------------------------------------------------------------------ geometry
def load(p):
    s = cq.importers.importStep(str(p.get("src_abs") or p["dir"] / p["src"])).val()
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


def p05_mods(s):
    """ARM-INT-P05 rev B (build stage): the ATC-TP plate of ARM-ATC (so every ICD-04 feature is the same drawing as the
    5 tool plates) + a Ø10 pin body to z -34.3 on the tool axis with a Ø3 H7 x 6 bore and a Ø1.5 x 3 relief for an
    ISO 8734 Ø3 x 16 hardened pin pressed to the bottom: tip (TCP) at z -44.3, 40.0 below the plate underside."""
    tp_bot, body_bot = -4.30, -34.30
    body = cq.Solid.makeCylinder(5.0, tp_bot - body_bot + 0.5, cq.Vector(0, 0, body_bot))
    keep = cq.Solid.makeCylinder(5.0, 0.6, cq.Vector(0, 0, tp_bot - 0.01))
    assert s.intersect(keep).Volume() > 0.9 * keep.Volume(), "body would fill a plate feature"
    s = s.fuse(body)
    s = s.cut(cq.Solid.makeCylinder(1.5, 6.0 + 0.01, cq.Vector(0, 0, body_bot - 0.01)))
    s = s.cut(cq.Solid.makeCylinder(0.75, 3.0, cq.Vector(0, 0, body_bot + 6.0)))
    return s.clean()


MODS = {"DCK-BAR": dck_mods, "ARM-INT-P05": p05_mods}   # WET-R03: design STEP as is (cts_cad.py, PR #71)


def wee_context(out):
    """WEE-M01 in context: the neck with the current paddle WEE-M02 (round R5 tine tips, pad pockets, underside
    vacuum groove) and the 3 ESD-PEEK pads, in Fm. The paddle stays on the Carvera; the image only shows the fit.
    The STEP is written to a temp file (not committed); the PNG goes beside the package."""
    import tempfile
    d = WEE["dir"] / "02-design"
    sys.path[:0] = [str(d / "calcs"), str(d / "cad"), str(ARM / "tool-changer/02-design/calcs"),
                    str(ARM / "tool-changer/02-design/cad")]
    import wee_cad  # noqa: E402
    asm = cq.Assembly(name="ARM-WEE")
    asm.add(wee_cad.neck(), name="WEE-M01 neck (JLCPCB, ORD-018)")
    asm.add(wee_cad.to_fm(wee_cad.paddle()), name="WEE-M02 paddle (Carvera)")
    for n, pd in wee_cad.pads():
        asm.add(wee_cad.to_fm(pd), name=n)
    with tempfile.TemporaryDirectory() as td:
        step = Path(td) / "ARM-WEE_neck_paddle.step"
        asm.save(str(step))
        subprocess.run([sys.executable, str(ROOT / "tools/render.py"), "assembly", str(step), "--unit", "ARM-WEE",
                        "-o", str(out / "WEE-M01_context.png")], check=True)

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
    qty = p["qty"] if len(p["qty"]) < 60 else p["qty"].split(".")[0]
    fig.text(0.015, 0.015,
             f"MCore · {p['unit']} · {p['pid']}  |  {p.get('finish', '6061-T6, as machined')}  |  qty {qty}  |  "
             f"{ORDER} JLCPCB CNC  |  Plane MCORE-62 / {p['plane']}  |  jlc_cnc_package.py {p.get('date', DATE)}  |  "
             f"sheet {page}/2",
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
        for n in p.get("general", GENERAL):
            if n.startswith("  "):
                notes[-1] += " " + n.strip()
            else:
                k += 1
                notes.append(f"{k}. {n}")
        notes += ["", "QUANTITY", p["qty"], "", "FRAME", p["frame"], "",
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
        if p["pid"] == "WEE-M01":
            wee_context(out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
