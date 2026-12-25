#!/usr/bin/env python3
"""Carvera Air rev-1 survey and milling queue (PGM-BOM, MCORE-62).

    pip install -r tools/requirements.txt          (cadquery/OCP: part volumes from the STEP files)
    python3 00-program/bom/calcs/carvera_rev1.py > 00-program/bom/calcs/carvera_rev1_results.md

Reads every unit's 02-design/bom.csv (with the build-stage route changes of <unit>/04-build/bom-changes.csv, whose
rows replace the design row of the same part_id) and 00-program/fab-routes.yaml, then
  S  survey: every made part NOT routed to mill-carvera (jlcpcb, sendcutsend, print-ad5m) plus the machined-looking
     COTS lines, checked against the Carvera envelope and the owner's material rule; class A/B/C with the reason
     (REVIEW below, written from the unit designs and the cited files);
  Q  queue: every mill-carvera part (existing routes + the A-class parts + the PRS bench test rig), machine time
     from the STEP volume (model M below), setups, priority by the control-system test it unblocks;
  K  stock list per material.
Machine-time model (ASSUMPTIONS, calibrate on the first parts and update M_*):
  M1 roughing MRR, aluminium and brass: 0.40 cm3/min = 1/8 in flat end mill, DOC 1.0 mm x WOC 0.4 mm x 1000 mm/min.
     Feed 1000 mm/min and DOC 1 mm are the Makera wiki entry for a 3.175 mm flat end mill at 10 000 rpm
     (https://wiki.makera.com/en/speeds-and-feeds, read through a search-result snippet; the material of that row
     was not visible, so it is treated as an upper bound); the 0.4 mm (12.5 %) radial step is an ASSUMPTION.
     Power check: 0.40 cm3/min = 6.7 mm3/s; at ~0.7 J/mm3 for aluminium that is ~5 W of the 200 W spindle, so the
     small tool, not the spindle, sets the rate.
  M2 roughing MRR, plastics (HDPE, PP, POM, PEEK, acrylic, PC, nylon): 1.2 cm3/min (3 x M1), ASSUMPTION.
  M3 finishing, drilling, chamfers and probing: +40 % of the roughing time, at least 10 min per setup, ASSUMPTION.
  M4 setup (fixturing, work-offset probe, dowel re-registration): 20 min per setup, owner at the machine, ASSUMPTION.
  M5 stock: part bounding box + 3 mm on X and Y + 1.5 mm on Z, unless the BOM names near-net stock (STOCK below).
  M6 batching: pieces of one part number that fit side by side in 60 % of the bed share each setup.
Accuracy of the result: +-50 % per part; the queue total is for planning only.
"""
from __future__ import annotations

import csv
import math
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools"))

M_MRR_AL, M_MRR_PL = 0.40, 1.2          # cm3/min (M1, M2)
M_FINISH, M_FINISH_MIN = 0.40, 10.0      # M3
M_SETUP = 20.0                           # M4, min per setup
M_MARGIN = (3.0, 3.0, 1.5)               # M5
PLASTICS = ("HDPE", "PP", "POM", "PEEK", "acrylic", "polycarbonate", "nylon")
TUBE = {  # tube/pipe stock (OD, ID, length) in mm: removed volume = tube volume - part volume
    "WET-W06": (160.0, 130.8, 75.0),     # PP-H pipe Ø160 SDR11 (14.6 wall) cut to 75 mm, WET-BNC Q7 option B
    "WET-W06C": (50.0, 40.8, 46.0),      # PP-H pipe Ø50 SDR11 (4.6 wall) cut to 46 mm
}
NEARNET = 0.05                           # ASSUMPTION: near-net stock loses <= 5 % of the part volume (holes, skims)
FILL_UPSTREAM = 0.35                     # ASSUMPTION: upstream fine-stage parts (FCStd, no STEP here) fill 35 % of bbox

# ---------------------------------------------------------------- unit folders and part -> STEP map
UNITS = {u["id"]: u for u in yaml.safe_load((ROOT / "00-program/units.yaml").read_text())["units"]}
RIG = ROOT / "00-program/bom/test-rig/cad/step"
STEP = {  # part_id -> STEP path relative to the unit's 02-design (BOM part_number where it is a cad/ path)
    "FRM-BAS-P04": "../04-build/mill/foot2020.step",
    "T1S-CLF": "cad/T1S-CLP.step", "T1S-CLM": "cad/T1S-CLP.step",
    # PRS-DCK rev B (build stage, side slide-in dock 2026-12-14, PR #65): 04-build/jlcpcb STEP
    "DCK-BAR": "../04-build/jlcpcb/DCK-BAR.step",
    # PRS-T1S rev B (build stage, side slide-in dock 2026-12-14): 04-build/mill STEPs
    "T1S-BPL": "../04-build/mill/T1S-BPL.step", "T1S-FRM": "../04-build/mill/T1S-FRM.step",
    "T1S-SBK": "../04-build/mill/T1S-SBK.step", "T1S-ADB": "../04-build/mill/T1S-ADB.step",
    # WET-BNC (MCORE-40): reused CTS-SPN drawings
    "WET-R03": "../../../../coat-station/units/spin-coater/02-design/cad/CTS-SPN-M03.step", "WET-R04": "../../../../coat-station/units/spin-coater/02-design/cad/CTS-SPN-M04.step", "WET-R08": "../../../../coat-station/units/spin-coater/02-design/cad/CTS-SPN-M08.step", "WET-R09": "../../../../coat-station/units/spin-coater/02-design/cad/CTS-SPN-M09.step",
    "WET-W06B": "cad/WET-BNC-W06b.step",
}
# Near-net stock: (x, y, z) when the BOM names a stock size that is the part size (holes/faces only)
STOCK = {
    "RIG-BAS": (298.45, 196.85, 12.7),    # bought cut to size, Carvera drills only
    "RIG-COL": (44.45, 101.6, 285.0),     # 1.75 x 4 in bar, saw-cut; Carvera drills front and back faces
    "MFR-102": (44.45, 50.8, 76.2),       # 3 x 2 x 1/2 in angle (PRS-MFR bom)
    "EXH-BLK": (60.0, 20.0, 20.0),        # HDPE bar, 2 x M4 through only (WET-EXH bom)
    "FRM-BAS-P05": (100.0, 60.0, 3.18),   # HDPE 1/8 in sheet, outline + holes
    "RCK-M01": (108.0, 81.0, 6.35),       # SendCutSend laser blank RCK-S02 (ARM-RCK bom): holes, pockets, reliefs only
    "RCK-M02": (108.0, 95.0, 6.35),       # SendCutSend laser blank RCK-S03
    "IOB-M01": (282.0, 190.0, 6.35),      # ELC-IOB base plate (MCORE-50): 1/4 in plate cut to size, holes/slots/chamfers only
    "TMB-BAS": (184.0, 140.0, 6.35),      # ELC-TMB base plate (MCORE-51): 1/4 in 6061-T6 plate cut to size, holes/taps only
}
# Stock named in the unit BOM notes (not near-net: pockets and profiles are cut from it)
STOCK_GIVEN = {
    "MFR-108": (293.0, 153.0, 25.4), "DCK-BAR": (265.0, 76.2, 38.1), "CHK-BOD": (100.0, 100.0, 12.7),
    "CXY-M01": (125.0, 235.0, 12.7), "CXY-M02": (185.0, 87.0, 6.35), "CXY-M03": (145.0, 110.0, 12.7),
    "CUR-M01": (185.0, 185.0, 8.0), "CUR-M02": (155.0, 155.0, 12.7), "CTS-M01": (265.0, 160.0, 8.0),
    "CTS-M06": (160.0, 160.0, 60.0), "ENC-G01": (64.0, 64.0, 3.175), "OPT-BODY": (95.0, 60.0, 75.0), "OPT-BP": (95.0, 25.0, 125.0),
    "FST-BAS-M": (150.0, 150.0, 65.0), "T1S-BPL": (60.0, 60.0, 8.0), "T1S-FRM": (16.0, 33.0, 40.0),
    "WEE-M01": (76.2, 76.2, 70.0), "WEE-M02": (112.0, 166.0, 4.0), "WEE-FIX": (60.0, 60.0, 50.0),
    "RCK-M05": (93.0, 84.0, 7.94), "RCK-M04": (75.0, 25.0, 12.7),
    # WIO-CAS / WIO-PAL (MCORE-36/37): stock named in their bom.csv notes
    "CAS-M01": (105.0, 92.0, 2.0), "CAS-M03": (128.0, 128.0, 6.35), "CAS-M04": (128.0, 128.0, 6.35),
    "CAS-M06": (266.0, 106.0, 9.5), "CAS-M02": (13.0, 13.0, 9.5),
    "PAL-M01": (65.0, 65.0, 12.0), "PAL-M02": (45.0, 45.0, 36.0), "PAL-M05": (106.0, 96.0, 9.5),
    "PAL-M06": (130.0, 12.7, 12.7), "PAL-M07": (170.0, 12.0, 12.0), "PAL-M03": (200.0, 140.0, 6.35),
    # ARM-INT park cradle (MCORE-240 Step 0 A-prime, outboard column): base plate from a 3/8 in 6061 offcut, 1 setup;
    # the two cantilevers from 1 in 6061, 2 setups each (flipped on the rod hole + stock face)
    "ARM-INT-P07": (70.0, 92.0, 9.525),
    "ARM-INT-P10": (92.0, 120.0, 25.4), "ARM-INT-P11": (41.0, 192.0, 25.4),
}
# Levers recorded, NOT applied to the plan numbers (PM 2026-12-19, MCORE-240 Step 0): saw-rough the 1 in blank to the
# outline + 3 mm before milling. Stock sizes are ASSUMPTION (no saw-cut blank measured); P10 is the one that matters
# (the most removed stock: its beam runs about 56 deg off the column's square pocket, so bar stock does not fit).
# Owner decision 2026-12-19 (option a): P10 / P11 stay on the Carvera; under plan A2 the M3 batch is 7 h (2 working days)
# over and finishes 2027-03-23; M4 stays on time. No JLCPCB part is planned for them.
LEVERS_NOT_APPLIED = {
    "ARM-INT-P10": ("saw-roughed 1 in blank to the outline + 3 mm, ASSUMPTION about half the removed stock", (92.0, 120.0, 25.4)),
}
SETUPS = {  # from the BOM notes (DR-08 two-sided parts) or the part shape; default 1
    "CTS-M01": 2, "CTS-M02": 2, "CTS-M03": 2, "CTS-M05": 2, "CTS-M06": 2, "CTS-M07": 2, "CTS-M10": 1,
    "CUR-M01": 2, "CUR-M02": 2, "CUR-M04": 2, "CUR-M05": 2, "CUR-M07": 2,
    "CXY-M01": 2, "CXY-M02": 2, "CXY-M03": 2, "CXY-M04": 2, "CXY-M06": 2, "CXY-M07": 2,
    "FST-BAS-M": 4, "FST-EEA-M": 2, "FST-TOP": 2, "UP-BB-M": 3, "UP-EE-M": 3, "UP-MH-M": 2, "UP-MM-M": 2,
    "MFR-102": 2, "MFR-108": 2, "MFR-202": 1, "MFR-203": 2, "MFR-204": 2, "MFR-205": 2,
    "OPT-BODY": 3, "OPT-BP": 2, "DCK-BAR": 3, "DCK-CUP": 2, "T1S-BPL": 2, "T1S-FRM": 2, "T1S-MOV": 2,
    "ATC-M01": 2, "ATC-M02": 2, "ATC-M03": 2, "ATC-M04": 1, "ATC-M05": 1, "ATC-M06": 1, "ATC-TP": 1,
    "T1S-CRT": 2, "CHK-BOD": 2, "CHK-LOC": 2, "ARM-INT-P05": 2, "ARM-INT-P07": 1, "ARM-INT-P10": 2, "ARM-INT-P11": 2, "RIG-COL": 2, "RIG-BAS": 1, "EXH-BLK": 2,
    "FRM-BAS-P04": 4, "FRM-BAS-P05": 1, "WEE-M01": 3, "WEE-M02": 2, "WEE-P01": 1, "WEE-FIX": 1, "BAS-J01": 2, "BAS-J02": 1, "ENC-G01": 1,
    "RCK-M01": 2, "RCK-M02": 2, "RCK-M05": 2, "RCK-M04": 2,
    "CAS-M01": 1, "CAS-M02": 1, "CAS-M03": 2, "CAS-M04": 2, "CAS-M06": 2, "CAS-B01": 1, "CAS-B02": 1,
    "PAL-M01": 2, "PAL-M02": 2, "PAL-M03": 2, "PAL-M04": 1, "PAL-M05": 1, "PAL-M06": 1, "PAL-M07": 1,
    "WET-W02": 2, "WET-R03": 2, "WET-R04": 1, "WET-R08": 1, "WET-R09": 1, "WET-W05": 2, "WET-W06": 3, "WET-W06F": 2, "WET-W06C": 1, "WET-W06B": 1,
    "IOB-M01": 1,
    "WET-W07": 2, "WET-W08": 2, "WET-W09": 1, "WET-W10": 2, "WET-W11": 2, "WET-W20": 4, "WET-W22": 2,
    "T2P-BPL": 2, "T2P-ADB": 2, "T2P-ARM": 2,
    "T3D-BPL": 2, "T3D-ADB": 2, "T3D-ARM": 2, "T3D-CLM": 1,
    "T4N-BPL": 2, "T4N-ADB": 2, "T4N-ARM": 2, "T4N-MNT": 2,
    "TAP-RAIL": 2, "TAP-SPR": 1, "TAP-PEEL": 1,
    "TRY-PLT": 2,
    "UPC-BAS": 2, "UPC-HSG": 2,
    "TMB-BAS": 1,
}
# ---------------------------------------------------------------- queue priority (what each part unblocks)
TESTS = {
    0: "P0 Frame and enclosure kit 1 (owner goal 2026-12-14: build the cell structure now; FRM-BAS/FRM-ENC 04-build "
       "jigs and door gussets)",
    1: "P1 PRS bench rig: fine-stage closed loop under the microscope (FW-MOT, SW-VIS autofocus/fiducials), "
       "chuck vacuum, dock re-seat, scribe force loop (PRS-T1S sensor + fine-stage Z)",
    2: "P2 Coarse XY: FW-MOT homing, hard stops, encoder read-out on the bench (stages LL-02 gate this)",
    3: "P3 Hotplate: heater PID, independent over-temperature cutoff (DR-10), cooling jets, lid (CUR-HOT)",
    4: "P4 Spin coater: BLDC speed loop + tach, chuck vacuum, lid interlock (CTS-SPN; shaft CTS-J01 from JLCPCB gates it)",
    5: "P5 Arm hand-offs: tool changer + 5 tool plates (ARM-ATC), wafer fork (ARM-WEE), tool rack (ARM-RCK), "
       "cassette + prealigner (WIO-CAS/WIO-PAL), park cradle + teach pin (ARM-INT), station kinematic deck seats (PRS-MFR ICD-01)",
    6: "P6 Fine stage v1.0 metal parts (after the printed MVP works, PRS-FST-R08)",
    7: "P7 No control-system dependency (containment, covers)",
    8: "P8 Wet processor: dispense timing, drain segregation logic and latches, conductivity end-point, pod purge "
       "(WET-BNC, MCORE-40; its drive is the CTS-SPN drive proven in P4)",
    9: "P9 M4 electrical test: 16-needle probe tool (PRS-T2P, MCORE-29; unblocks DFT pad probing with ELC-TMB)",
    10: "P10 M4 epoxy dispense: time-pressure conductive epoxy tool (PRS-T3D, MCORE-30; unblocks TV-1 silver-epoxy dot dispense)",
    11: "P11 M4 placement nozzle: vacuum + theta nozzle tool (PRS-T4N, MCORE-31; unblocks TV-1 component pick & place)",
    12: "P12 M4 tape feeders: 6-lane modular SMD tape feeder bank (FDR-TAP, MCORE-43; unblocks TV-1 0402/SOIC-8 feeding)",
    13: "P13 M4 die / waffle tray holder: 3-bay kinematic plate (FDR-TRY, MCORE-44; unblocks bare-die pick & SW-VIS tray registration)",
    14: "P14 M4 up-looking camera: 6061 base plate & thermal camera housing (FDR-UPC, MCORE-45; unblocks SW-VIS part-pose alignment)",
}
PRIO = {
    **{k: 1 for k in ("RIG-BAS", "RIG-COL", "MFR-102", "MFR-108", "FST-TOP", "CHK-BOD", "CHK-LOC", "OPT-BODY",
                      "OPT-BP", "DCK-BAR", "DCK-CUP", "T1S-BPL", "T1S-FRM", "T1S-MOV", "T1S-CLF", "T1S-CLM",
                      "T1S-CRT", "T1S-SBK", "T1S-ADB")},
    **{f"CXY-M0{i}": 2 for i in range(1, 9)}, "CXY-M09": 2, "CXY-M10": 2,
    **{f"CUR-M0{i}": 3 for i in range(1, 8)},
    **{f"CTS-M{i:02d}": 4 for i in range(1, 12)},
    **{k: 5 for k in ("ATC-M01", "ATC-M02", "ATC-M03", "ATC-M04", "ATC-M05", "ATC-M06", "ATC-TP")},
    **{k: 5 for k in ("WEE-M01", "WEE-M02", "WEE-P01", "WEE-FIX")},
    **{k: 5 for k in ("RCK-M01", "RCK-M02", "RCK-M05", "RCK-M04")},
    **{k: 5 for k in ("CAS-M01", "CAS-M02", "CAS-M03", "CAS-M04", "CAS-M06", "CAS-B01", "CAS-B02", "PAL-M01",
                      "PAL-M02", "PAL-M03", "PAL-M04", "PAL-M05", "PAL-M06", "PAL-M07")},
    "ARM-INT-P05": 5, "ARM-INT-P07": 5, "ARM-INT-P10": 5, "ARM-INT-P11": 5, "MFR-202": 5, "MFR-203": 5, "MFR-204": 5, "MFR-205": 5,
    "FST-BAS-M": 6, "FST-EEA-M": 6, "UP-BB-M": 6, "UP-EE-M": 6, "UP-MH-M": 6, "UP-MM-M": 6,
    "EXH-BLK": 7, "FRM-BAS-P04": 0, "FRM-BAS-P05": 7, "IOB-M01": 7,
    "BAS-J01": 0, "BAS-J02": 0, "ENC-G01": 0,
    **{k: 8 for k in ("WET-W02", "WET-R03", "WET-R04", "WET-R08", "WET-R09", "WET-W05", "WET-W06", "WET-W06F", "WET-W06C", "WET-W06B",
                      "WET-W07", "WET-W08", "WET-W09", "WET-W10", "WET-W11", "WET-W20", "WET-W22")},
    "T2P-BPL": 9, "T2P-ADB": 9, "T2P-ARM": 9, "TMB-BAS": 9,
    "T3D-BPL": 10, "T3D-ADB": 10, "T3D-ARM": 10, "T3D-CLM": 10,
    "T4N-BPL": 11, "T4N-ADB": 11, "T4N-ARM": 11, "T4N-MNT": 11,
    "TAP-RAIL": 12, "TAP-SPR": 12, "TAP-PEEL": 12,
    "TRY-PLT": 13,
    "UPC-BAS": 14, "UPC-HSG": 14,
}
OPTIONAL = {"CXY-M09", "CXY-M10"}        # PRS-CXY MGN add-on, only if the PBC call says no guide (MCORE-83)

# ---------------------------------------------------------------- survey review (non-Carvera made parts)
FR4 = ("C", "Fiberglass PCB/FR4: excluded from the Carvera by the owner rule of 2026-12-14 (no FR4/G10/GFRP).")
PRINT_OK = ("C", "Printed part that meets its requirement; plan.md 5.1 cost rule: print unless metrology loop, hot or "
                 "wetted. Printing is also faster (1 d) than milling.")
REVIEW = {
    "MFR-101": ("C", "440 mm > 300 mm X axis. A split column (2 x 220 bolted + doweled) is not proposed: PRS-MFR-R03 and "
                     "owner decision 22 name JLCPCB/SendCutSend for it, and R09 (f1 >= 200 Hz) has no margin "
                     "(196-210 Hz, bridge_fea_results.md) for a bolted joint at mid-height. The rig (below) takes the "
                     "columns off the bring-up path instead."),
    "CTS-J01": ("C", "316 SS is not a Carvera material and the shaft is a turned part (g6 seats, Ra 0.4 seal zone); no "
                     "lathe route. Order early (CTS-SPN bom: by 2027-01-20, China lead)."),
    "MFR-201": ("C", "406 x 406 sheet tray with bent snubber tabs: larger than 300 x 200 and bent."),
    "ARM-INT-P01": ("C", "Flat 1/8 in plate; ships in the SendCutSend deck order (ORD-017) that is needed anyway "
                         "(ARM-INT design: 'ship with the FRM-BAS deck order'); arm LL-01 (21 d) gates hand-offs, not it."),
    "ARM-INT-P02": ("C", "As ARM-INT-P01."),
    "FRM-BAS-P03": ("C", "Fits (170 x 150 x 6.35, 6061), but FRM-BAS design.md: same SendCutSend order as the decks, "
                         "laser holes, 'milling would need 12.7 mm stock and an hour of owner time for no functional gain'."),
    "IOB-S01": ("C", "282 x 190 flat 1.5 mm 5052 cover with ~60 louvre slots (ELC-IOB, MCORE-50): fits the Carvera, but the "
                     "laser cuts the slot pattern in minutes and it rides the next SendCutSend order; no test waits for "
                     "it (the boards are brought up uncovered on the base plate)."),
    "TMB-COV": ("C", "184 x 140 x 38 mm bent 1.5 mm 5052-H32 Faraday U-cover (ELC-TMB, MCORE-51): requires two 90 deg sheet "
                     "bends (SendCutSend bending); board bring-up runs uncovered on TMB-BAS."),
    "FRM-BAS-P05": ("A", "100 x 60 x 3.18 HDPE fits; its holes wait for WET-EXH and ORD-017 says 'drop it from this order "
                         "if that is not done by the place-by date'. Milling it in house from an HDPE offcut removes "
                         "that coupling: the deck order goes without it and the cover is cut when the holes are known."),

    "FRM-BAS-P07": ("C", "Bought 2020 angle kits with slot hardware."),
    "FRM-BAS-P01": ("C", "500 x 850 deck: larger than the envelope (FRM-BAS-R02)."),
    "FRM-BAS-P02": ("C", "As P01."),
    "ELC-PWR-P01": ("C", "685 x 560 bent tray: envelope, bending."),
    "ELC-PWR-P02": ("C", "455 x 330 lid: envelope."),
    "ELC-PWR-P03": ("C", "328 x 113 barrier: longer than 300; bent flanges."),
    "CTS-S02": ("C", "Bent belt guard (flat pattern 330 long)."),
    "CTS-S03": ("C", "Bent bracket; same SendCutSend order as S02."),
    "CTS-S04": ("C", "Fits (148 x 53 x 3 HDPE), but ships in the CTS SendCutSend order with S02/S03, which is needed for "
                     "the bent parts anyway; no test waits for it."),
    "CUR-S01": ("C", "Bent sleeve, flat 720 long."), "CUR-S02": ("C", "Bent sleeve, flat 644 long."),
    "CUR-S03": ("C", "304 SS jet plate: stainless is not a Carvera material; 49 holes are a laser job."),
    "CUR-S04": ("C", "Bent tray."), "CUR-S05": ("C", "Bent lid pan."),
    "EXH-SHT": ("C", "Fits (190 x 130 x 6.35 HDPE), but the WET-EXH SendCutSend HDPE order is needed for the 400 mm walls "
                     "anyway; no control test waits for it."),
    "EXH-CDR": ("C", "Fits (237 x 119 x 3.18); same reason as EXH-SHT."),
    "EXH-GDE": ("C", "Fits (262 x 8 x 3.18); same reason as EXH-SHT."),
    "EXH-ORF": ("C", "Fits (Ø150 x 3.18); same order. Note: if the laser/router edge of the Ø80.0 bore is not square, "
                     "the Carvera can re-cut the bore (ISO 5167-2 edge, WET-EXH bom note)."),
    "OPT-NKA": ("C", "Printed adapter for inspection only (owner request MCORE-79), not in the metrology loop; the "
                     "M25 x 0.75 thread is not milled with a 1/8 in tool without a single-point thread mill."),
    **{k: ("C", "Owner decision 2026-12-14 (ORD-018): moved from mill-carvera to JLCPCB CNC by the unit's "
                     "04-build/bom-changes.csv; one Carvera cannot carry the M1 batch (section C).")
       for k in ("FST-BAS-M", "DCK-BAR", "MFR-108")},
    **{k: ("C", "Owner decision 2026-12-15 (PM item 25, ORD-018): moved from mill-carvera to JLCPCB CNC by the unit's "
                "04-build/bom-changes.csv so the M3 batch fits the Carvera (section C, split B).")
       for k in ("WEE-M01", "RCK-M05", "WET-R03", "ARM-INT-P05")},
    "ARM-INT-C01": ("C", "COTS tube cut to 193.65 mm with square ends: the end faces need Z > 130 mm (ARM-INT design)."),
    "RCK-S01": ("C", "ARM-RCK base: a plain 2D 1/4 in profile with holes (fits the bed rotated). SendCutSend: it ships "
                     "in the same order as the 5 yoke blanks and costs no Carvera time; nothing on it needs better "
                     "than the laser's +-0.13 mm (L1/L2 reamed by hand)."),
    "RCK-S02": ("C", "Near-net laser blank for RCK-M01: the Carvera only finishes it (holes, pockets, reliefs: about "
                     "40 min each instead of ~4 h from 1/2 in plate)."),
    "RCK-S03": ("C", "As RCK-S02, for RCK-M02."),
    "PAL-C01": ("C", "303 stainless is not a Carvera material and the Ø10 g6 spindle shaft is a turned part (as CTS-J01); stays on JLCPCB CNC turning."),
    "WET-J01": ("C", "316 SS is not a Carvera material and the shaft is a turned part (CTS-SPN J01 drawing, g6 seats, Ra 0.4 seal zone); order with CTS-J01."),
    "WET-S02": ("C", "Bent 0.8 mm 5052 belt guard (CTS-SPN S02 flat pattern, 330 mm > 300 mm X axis); same SendCutSend order as CTS-S02."),
    "WET-W21": ("C", "Fits (157 x 232 x 6.35 HDPE), but flat 2D sheet ships in the WET-EXH 6.35 mm HDPE SendCutSend order needed for the 400 mm walls anyway; saves ~1.5 h of tight M3 Carvera capacity (optional in-house fallback if that order slips)."),
    "EXH-WAL-A": ("C", "400 x 256 HDPE wall: larger than the 300 x 200 Carvera envelope."),
    "EXH-WAL-F": ("C", "400 x 245.3 HDPE wall: larger than the 300 x 200 Carvera envelope."),
    "EXH-COL": ("C", "400 x 256 HDPE collar frame: larger than the 300 x 200 Carvera envelope."),
    "EXH-WAL-B": ("C", "400 x 245.3 HDPE wall: larger than the 300 x 200 Carvera envelope."),
    "EXH-ROOF": ("C", "245.3 x 243.3 HDPE roof: 243.3 mm > 200 mm Y axis."),
    "EXH-PLN": ("C", "Fits (235 x 150 x 3.18 HDPE), but ships in the WET-EXH SendCutSend HDPE order needed for the 400 mm walls anyway; no control test waits for it."),
    "EXH-CAB": ("C", "300 x 245 HDPE cabinet panel set: 245 mm > 200 mm Y axis."),
    "FRM-ENC-P01": ("C", "767 x 472 polycarbonate door panel: larger than the 300 x 200 envelope."),
    "FRM-ENC-P02": ("C", "767 x 472 polycarbonate door panel: larger than the 300 x 200 envelope."),
    "FRM-ENC-P03": ("C", "276 x 255 polycarbonate wet-side door: 255 mm > 200 mm Y axis."),
    "FRM-ENC-P04": ("C", "Fits (276 x 155 x 4.5 polycarbonate), but ships in the FRM-ENC SendCutSend PC order (ORD-017) needed for the larger panels anyway; no control test waits for it."),
    "FRM-ENC-P05": ("C", "636 x 310 polycarbonate back panel: larger than the 300 x 200 envelope."),
    "FRM-ENC-P06": ("C", "420 x 296 HDPE wet sealing frame: larger than the 300 x 200 envelope."),
    "FRM-ENC-P07": ("C", "425 x 425 bent 5052 FFU plenum: larger than 300 x 200 and bent."),
    "FRM-ENC-P08": ("C", "450 x 300 bent 5052 CUR plume canopy: larger than 300 x 200 and bent."),
    "FRM-ENC-P09": ("C", "Fits (216 x 196 x 0.8 perforated 5052), but perforated 0.8 mm sheet is a laser job riding the FRM-ENC SendCutSend order with P07/P08; poor to fixture on the Carvera."),
}
EXCLUDE_ROUTES = {"cots"}
MACHINED_COTS = {"ARM-INT-C01"}          # COTS lines that are machined stock (survey includes them)


ROUTE_CHANGES = []   # (uid, unit, design row, build row) for build-stage changes that move a part off mill-carvera


def _dups(p):
    """part_ids that occur more than once in a design bom.csv (e.g. WET-BNC WET-R03): a build-stage change then
    replaces only the design row with the same name."""
    ids = [r["part_id"] for r in csv.DictReader(p.open())]
    return {i for i in ids if ids.count(i) > 1}


def boms():
    ROUTE_CHANGES.clear()
    for uid, u in UNITS.items():
        p = ROOT / u["path"] / "02-design/bom.csv"
        ch = ROOT / u["path"] / "04-build/bom-changes.csv"
        over = {r["part_id"]: r for r in csv.DictReader(ch.open())} if ch.exists() else {}
        if p.exists():
            dup = _dups(p)
            for r in csv.DictReader(p.open()):
                if r["part_id"] in over and (r["part_id"] not in dup or over[r["part_id"]]["name"] == r["name"]):
                    new = over[r["part_id"]]
                    if r["fab_route"] == "mill-carvera" and new["fab_route"] != "mill-carvera":
                        ROUTE_CHANGES.append((uid, u, r, new))
                    r = new
                yield uid, u, r
            design = {r["part_id"] for r in csv.DictReader(p.open())}
            for pid, r in over.items():        # parts added at build stage (e.g. PRS-T1S T1S-ADB, rev B)
                if pid not in design:
                    yield uid, u, r


def carvera_ok(mat: str) -> bool:
    m = mat.lower()
    if any(k in m for k in ("fr4", "g10", "glass", "gfrp")):
        return False
    return any(k in m for k in ("6061", "7075", "5052", "alumin", "brass", "copper", "hdpe", "pom", "peek", "acrylic",
                                "polycarb", "nylon", "epoxy")) or m.strip() == "pp"


def fits(sx, sy, sz) -> bool | None:
    try:
        s = sorted(float(v) for v in (sx, sy, sz))
    except ValueError:
        return None
    return all(a <= b for a, b in zip(s, sorted([300, 200, 130])))


def volume(step: Path) -> tuple[float, tuple]:
    import render as R
    import cadquery as cq
    parts = R.read_step(step)
    vol, bb = 0.0, None
    for p in parts:
        s = cq.Shape.cast(p.shape)
        vol += s.Volume()
        b = s.BoundingBox()
        bb = b if bb is None else bb.add(b)
    return vol, (bb.xlen, bb.ylen, bb.zlen)


def estimate(pid, mat, size, step, q=1):
    """Return (part cm3, stock (x,y,z), removed cm3, setups, minutes, basis)."""
    if step and step.exists():
        v, bb = volume(step)
        basis = "STEP"
    else:
        bb = size
        v = FILL_UPSTREAM * bb[0] * bb[1] * bb[2]
        basis = f"bbox x {FILL_UPSTREAM} (no STEP)"
    if size[0] * size[1] * size[2] < 0.9 * bb[0] * bb[1] * bb[2]:
        bb = size                                       # STEP exported rotated (e.g. CUR-M03): use the BOM size
    if pid in TUBE:
        od, idd, ln = TUBE[pid]
        stock = (od, od, ln)
        removed = max(math.pi / 4 * (od ** 2 - idd ** 2) * ln - v, 0.0) / 1000.0
        basis += ", tube stock"
    elif pid in STOCK:
        stock = STOCK[pid]
        if not (step and step.exists()):
            v = stock[0] * stock[1] * stock[2] * 0.97
        # near-net stock (bar, angle or plate cut to size): only holes, faces and edges are cut
        removed = min(stock[0] * stock[1] * stock[2] - v, NEARNET * v) / 1000.0
        basis = ("STEP" if step and step.exists() else "no STEP") + ", near-net stock"
    else:
        stock = STOCK_GIVEN.get(pid) or tuple(b + m for b, m in zip(bb, M_MARGIN))
        if pid in STOCK_GIVEN:
            basis += ", stock from bom note"
        removed = max(stock[0] * stock[1] * stock[2] - v, 0.0) / 1000.0
    plastic = any(k.lower() in mat.lower() for k in PLASTICS)
    mrr = M_MRR_PL if plastic else M_MRR_AL
    n = SETUPS.get(pid, 1)
    rough = removed / mrr
    cut = rough + max(M_FINISH * rough, M_FINISH_MIN * n)
    # M6: several pieces share one fixture per setup when they fit side by side in 60 % of the 300 x 200 bed
    batch = q > 1 and q * stock[0] * stock[1] <= 0.6 * 300 * 200 and max(stock[:2]) <= 200
    total = cut * q + M_SETUP * n * (1 if batch else q)
    return v / 1000.0, stock, removed, n, total, basis + (f", {q} per fixture" if batch else "")


def main() -> None:
    routes = yaml.safe_load((ROOT / "00-program/fab-routes.yaml").read_text())["routes"]
    print("# Carvera Air rev-1 survey: calc output\n")
    print("Generated by `00-program/bom/calcs/carvera_rev1.py` (PGM-BOM, "
          "[MCORE-62](https://plane.raybello.com/voltpak/browse/MCORE-62/)). Do not edit by hand.\n")
    print(f"Carvera route: envelope {routes['mill-carvera']['envelope_mm']}, materials "
          f"{', '.join(map(str, routes['mill-carvera']['materials']))}.\n")
    # ---------------- S survey
    print("## S · Survey: made parts on other routes\n")
    print("| Unit (stage) | Part | Qty | Route | Material | Size [mm] | Price / lead (bom.csv) | Fits | Material OK | Class | Reason |")
    print("|---|---|---|---|---|---|---|---|---|---|---|")
    counts = {"A": 0, "B": 0, "C": 0}
    for uid, u, r in boms():
        route, pid = r["fab_route"], r["part_id"]
        if route == "mill-carvera" or (route in EXCLUDE_ROUTES and pid not in MACHINED_COTS):
            continue
        if route == "jlcpcb" and "FR4" in r["material"].upper() or (route == "jlcpcb" and r["material"] in ("-", "")):
            cls, why = FR4 if "FR4" in r["material"].upper() else ("C", "Component placed by JLCPCB PCBA.")
        elif route == "print-ad5m" and pid not in REVIEW:
            cls, why = PRINT_OK
        else:
            cls, why = REVIEW.get(pid, ("C", "not reviewed"))
        if route == "jlcpcb" and r["material"] in ("-", ""):
            continue                                   # PCBA components: not parts
        counts[cls] += 1
        f = fits(r["size_x_mm"], r["size_y_mm"], r["size_z_mm"])
        stage = yaml.safe_load((ROOT / u["path"] / "unit.yaml").read_text())["stage"]
        price = f"${r['unit_cost_usd']}" if r["unit_cost_usd"] else "TBD"
        print(f"| {uid} ({stage}) | {pid} {r['name'][:48]} | {r['qty']} | {route} | {r['material']} | "
              f"{r['size_x_mm']} x {r['size_y_mm']} x {r['size_z_mm']} | {price} / {r['lead_time_days'] or '?'} d | "
              f"{'yes' if f else ('?' if f is None else 'no')} | {'yes' if carvera_ok(r['material']) else 'no'} | "
              f"**{cls}** | {why} |")
    print(f"\nSurvey counts: A {counts['A']}, B {counts['B']}, C {counts['C']} (PCBA components not listed).\n")
    # ---------------- Q queue
    rows = []
    for uid, u, r in boms():
        pid = r["part_id"]
        if r["fab_route"] != "mill-carvera" and pid != "FRM-BAS-P05":
            continue
        rel = STEP.get(pid) or (r["part_number"] if r["part_number"].startswith("cad/") else "")
        step = ROOT / u["path"] / "02-design" / rel if rel else None
        size = tuple(float(r[k]) for k in ("size_x_mm", "size_y_mm", "size_z_mm"))
        rows.append((uid, pid, r["name"], int(float(r["qty"])), r["material"], size, step))
    rows += [("PGM-BOM rig", "RIG-BAS", "Rig base plate (granite stand-in), FST pattern ICD-08 8.4", 1, "6061-T6",
              (298.45, 196.85, 12.7), RIG / "RIG-BAS.step"),
             ("PGM-BOM rig", "RIG-COL", "Rig column 44.45 x 101.6 x 285 (MFR-101 section, short)", 2, "6061-T6",
              (44.45, 101.6, 285.0), RIG / "RIG-COL.step")]
    KIT1 = ROOT / UNITS["FRM-BAS"]["path"] / "04-build/mill"      # FRM-BAS 04-build kit 1 (build-plan.md)
    rows += [("FRM-BAS kit 1", "BAS-J01", "Band-hole drill guide for the 2020 cage rails", 1, "6061-T6",
              (60.0, 40.0, 30.0), KIT1 / "BAS-J01.step"),
             ("FRM-BAS kit 1", "BAS-J02", "Tap guide block, M6 hand tap square to the deck", 1, "6061-T6",
              (40.0, 40.0, 25.0), KIT1 / "BAS-J02.step"),
             ("FRM-ENC kit 1", "ENC-G01", "Door-frame corner gusset 1/8 in, L 60 x 19", 8, "6061-T6",
              (60.0, 60.0, 3.175), KIT1 / "ENC-G01.step")]
    moved_rows = []
    for uid, u, r, new in ROUTE_CHANGES:
        rel = STEP.get(r["part_id"]) or (r["part_number"] if r["part_number"].startswith("cad/") else "")
        step = ROOT / u["path"] / "02-design" / rel if rel else None
        size = tuple(float(r[k]) for k in ("size_x_mm", "size_y_mm", "size_z_mm"))
        moved_rows.append((uid, r["part_id"], r["name"], int(float(r["qty"])), r["material"], size, step))
    out, outside = [], []
    for uid, pid, name, q, mat, size, step in moved_rows:
        v, stock, removed, n, t, basis = estimate(pid, mat, size, step, q)
        outside.append(dict(uid=uid, pid=pid, name=name, q=q, mat=mat, v=v, stock=stock, rem=removed, n=n, t=t,
                            tq=t, basis=basis, p=PRIO.get(pid, 7)))
    for uid, pid, name, q, mat, size, step in rows:
        v, stock, removed, n, t, basis = estimate(pid, mat, size, step, q)
        out.append(dict(uid=uid, pid=pid, name=name, q=q, mat=mat, v=v, stock=stock, rem=removed, n=n, t=t,
                        tq=t, basis=basis, p=PRIO.get(pid, 7)))
    out.sort(key=lambda d: (d["p"], d["uid"], d["pid"]))
    print("## Q · Milling queue (priority by the test each part unblocks)\n")
    print("| # | Prio | Unit | Part | Qty | Material | Stock each [mm] | Part / removed [cm³] each | Setups | Total [h] | Basis |")
    print("|---|---|---|---|---|---|---|---|---|---|---|")
    tot, by_p, opt = 0.0, {}, 0.0
    for i, d in enumerate(out, 1):
        st = " x ".join(f"{s:.1f}" for s in d["stock"])
        flag = " (option)" if d["pid"] in OPTIONAL else ""
        print(f"| {i} | P{d['p']} | {d['uid']} | {d['pid']}{flag} {d['name'][:44]} | {d['q']} | {d['mat']} | {st} | "
              f"{d['v']:.1f} / {d['rem']:.1f} | {d['n']} | {d['tq'] / 60:.2f} | {d['basis']} |")
        if d["pid"] in OPTIONAL:
            opt += d["tq"]
            continue
        tot += d["tq"]
        by_p[d["p"]] = by_p.get(d["p"], 0.0) + d["tq"]
    print("\n| Priority | Unblocks | Hours |\n|---|---|---|")
    for p in sorted(by_p):
        print(f"| P{p} | {TESTS[p]} | {by_p[p] / 60:.1f} |")
    print(f"| | **Total (options excluded)** | **{tot / 60:.1f}** |")
    print(f"\nOptional MGN add-on parts (CXY-M09/M10): {opt / 60:.1f} h more.\n")
    # ---------------- K stock
    print("## K · Stock volume per material (one cell + rig, options excluded)\n")
    print("| Material | Pieces | Stock volume [cm³] | Mass [kg] |\n|---|---|---|---|")
    dens = {"al": 2.70, "PEEK": 1.30, "PP": 0.91, "HDPE": 0.95}
    agg = {}
    for d in out:
        if d["pid"] in OPTIONAL:
            continue
        key = next((k for k in ("PEEK", "HDPE", "PP") if k in d["mat"]), "6061 aluminium")
        sv = d["stock"][0] * d["stock"][1] * d["stock"][2] / 1000.0
        a = agg.setdefault(key, [0, 0.0])
        a[0] += d["q"]
        a[1] += sv * d["q"]
    for k, (n, sv) in sorted(agg.items()):
        rho = dens.get(k, dens["al"])
        print(f"| {k} | {n} | {sv:.0f} | {sv * rho / 1000:.2f} |")
    print()
    capacity_section(out, outside)

# ---------------------------------------------------------------- C capacity against the gates
# ASSUMPTIONS (owner availability, task brief 2026-12-14): the owner runs the Carvera about 6 h a day, 5 days a week;
# machining starts 2026-12-22 (P1 stock ordered 2026-12-15, 7 d domestic lower bound, allowances.md); no machining on
# 2026-12-24/25/31 and 2027-01-01 (ASSUMPTION: holiday days off).
import datetime as _dt
H_PER_DAY, START = 6.0, _dt.date(2026, 12, 22)
HOLIDAYS = {_dt.date(2026, 12, 24), _dt.date(2026, 12, 25), _dt.date(2026, 12, 31), _dt.date(2027, 1, 1)}
GATES = {"M1": _dt.date(2027, 1, 24), "M2": _dt.date(2027, 2, 21), "MV": _dt.date(2027, 3, 7),
         "M3": _dt.date(2027, 3, 21), "M4": _dt.date(2027, 4, 18)}
GATE_OF_PRIO = {0: "M1", 1: "M1", 2: "M1", 6: "M1", 3: "M2", 4: "M2", 5: "M3", 8: "M3", 9: "M4", 10: "M4", 11: "M4", 12: "M4", 13: "M4", 14: "M4"}
GATE_OF_PART = {"EXH-BLK": "M2", "FRM-BAS-P05": "M3", "IOB-M01": "M3"}   # P7: the owning unit's gate (units.yaml: WET-EXH M2, FRM-BAS M3, ELC-IOB M3)
# JLCPCB CNC (route jlcpcb, fab-routes.yaml materials: 6061, aluminium, nylon-PA12, resin; no PP/PEEK/HDPE):
JLC_ORDER = _dt.date(2026, 12, 18)    # ASSUMPTION: STEP + drawing per part sent within 3 working days
JLC_LEAD = 15                         # days door to door: repo basis MFR-101 15 d, CTS-J01 12 d (bom.csv, UNVERIFIED)
CNY_ORDER_BY = _dt.date(2027, 1, 15)  # plan.md 10.2 / R11: China orders for M2/M3 placed by 2027-01-15
# Price ESTIMATE per piece (no JLCPCB listing read; JLCPCB says prices come from an upload quote with manual review,
# https://jlccnc.com/help/article/cnc-machining-ordering-guidelines): $45 for stock < 200 cm3 (CTS-J01 basis $45),
# $120 above (MFR-101 basis $120 each); both UNVERIFIED repo estimates.
JLC_SMALL, JLC_LARGE, JLC_SPLIT_CM3 = 45.0, 120.0, 200.0
NO_JLC = {"RIG-BAS", "RIG-COL"}        # rig parts: bought near-net, 2.6 h, no reason to send out


def workdays_to_date(hours: float) -> _dt.date:
    d, left = START, hours
    while True:
        if d.weekday() < 5 and d not in HOLIDAYS:
            left -= H_PER_DAY
            if left <= 1e-9:
                return d
        d += _dt.timedelta(days=1)


def capacity(gate: _dt.date) -> float:
    d, n = START, 0
    while d <= gate:
        n += d.weekday() < 5 and d not in HOLIDAYS
        d += _dt.timedelta(days=1)
    return n * H_PER_DAY


def schedule(parts, moved):
    """Carvera runs the batches in gate order (inside a batch: priority, then queue order). Returns per-gate rows."""
    rows, cum = [], 0.0
    for g in sorted(GATES, key=GATES.get):
        hrs = sum(d["tq"] for d in parts if d["gate"] == g and d["pid"] not in moved) / 60.0
        cum += hrs
        fin = workdays_to_date(cum) if cum > 0 else START
        rows.append((g, GATES[g], hrs, cum, capacity(GATES[g]), fin))
    return rows


def jlc_price(d):
    sv = d["stock"][0] * d["stock"][1] * d["stock"][2] / 1000.0
    return (JLC_SMALL if sv < JLC_SPLIT_CM3 else JLC_LARGE) * d["q"]


def capacity_section(out, outside=()):
    parts = [d for d in out if d["pid"] not in OPTIONAL] + list(outside)
    for d in parts:
        d["gate"] = GATE_OF_PART.get(d["pid"]) or GATE_OF_PRIO[d["p"]]
    print("## C · Capacity against the gates\n")
    print(f"Assumptions: owner runs the Carvera **{H_PER_DAY:.0f} h/day, 5 days/week**; start {START} (P1 stock "
          "ordered 2026-12-15, 7 d); no machining on 2026-12-24/25/31 and 2027-01-01. Batches in gate order. MV (2027-03-07) is the visual "
          "mock-up freeze: no unit is released by it and no part is due at it (units.yaml), so it only marks time.\n")

    def table(rows, title):
        print(f"**{title}**\n")
        print("| Gate | Date | Batch hours | Cumulative | Carvera capacity to the gate | Carvera finishes | Result |")
        print("|---|---|---|---|---|---|---|")
        for g, gd, hrs, cum, capa, fin in rows:
            ok = "on time" if fin <= gd else f"**late {(fin - gd).days} d** (short {cum - capa:.0f} h)"
            print(f"| {g} | {gd} | {hrs:.1f} | {cum:.1f} | {capa:.0f} | {fin} | {ok} |")
        print()

    base = schedule(parts, set())
    table(base, "A. Everything on the Carvera (before the route change)")
    routed = {d["pid"] for d in outside}
    if routed:
        table(schedule(parts, routed), "A2. After the owner's route changes of 2026-12-14 (M1) and 2026-12-15 (M3) "
              f"(build-stage bom-changes.csv: {', '.join(sorted(routed))} on JLCPCB CNC, ORD-018; WEE-FIX not made "
              "while WEE-M01 is at JLCPCB)")
    # Split: for each late gate, move the biggest eligible aluminium parts of that batch to JLCPCB until it fits.
    moved = set(routed)
    for g in sorted(GATES, key=GATES.get):
        while True:
            row = next(r for r in schedule(parts, moved) if r[0] == g)
            if row[5] <= row[1]:
                break
            cand = [d for d in parts if d["gate"] == g and d["pid"] not in moved and d["pid"] not in NO_JLC
                    and "6061" in d["mat"]]
            if not cand:
                break
            moved.add(max(cand, key=lambda d: d["tq"])["pid"])
    split = schedule(parts, moved)
    table(split, "B. Split: the parts below go to JLCPCB CNC (route changed = already done; others = further "
                 "parts the script would move)")
    arrive = JLC_ORDER + _dt.timedelta(days=JLC_LEAD)
    print("| Part | Unit | Qty | Gate | Carvera hours saved | JLCPCB price ESTIMATE | Order by | Arrives (15 d) | CNY rule (order by 2027-01-15) |")
    print("|---|---|---|---|---|---|---|---|---|")
    tot_h = tot_c = 0.0
    for d in sorted((d for d in parts if d["pid"] in moved), key=lambda d: -d["tq"]):
        c = jlc_price(d)
        tot_h += d["tq"] / 60.0
        tot_c += c
        print(f"| {d['pid']}{' (route changed)' if d['pid'] in routed else ''} | {d['uid']} | {d['q']} | {d['gate']} | {d['tq'] / 60:.1f} | ${c:,.0f} | {JLC_ORDER} | "
              f"{arrive} ({'before' if arrive <= GATES[d['gate']] else 'AFTER'} {d['gate']}) | "
              f"{'met' if JLC_ORDER <= CNY_ORDER_BY else 'MISSED'} |")
    print(f"| **Total** | | | | **{tot_h:.1f}** | **${tot_c:,.0f}** | | | |\n")
    print(f"Carvera hours left: {sum(d['tq'] for d in parts if d['pid'] not in moved) / 60:.1f} of "
          f"{sum(d['tq'] for d in parts) / 60:.1f}.\n")


if __name__ == "__main__":
    main()
