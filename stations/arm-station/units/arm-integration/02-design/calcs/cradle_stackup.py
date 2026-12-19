#!/usr/bin/env python3
"""ARM-INT park cradle (MCORE-240 Step 0, option A'): worst-case build stack-up of the gaps from the cradle to the
nearest static parts of the other units (PM condition 2026-12-19: keep >= 1 mm worst case).

The nominal gaps are the CAD values of the cell overlap check (ARM-INT export vs every unit's export, the CTS-SPN lid at
0 to 55 mm stroke; `.work` script `overlap_all.py`, numbers copied into NOMINAL below with the date). The contributions
are linear (worst case, no RSS). Only the deck-level gap P07 -> CTS-SPN M01 / M10 is tight; the upper parts are listed
with the column squareness added, to show they are not.

    python3 cradle_stackup.py > cradle_stackup_output.txt
"""
from __future__ import annotations

import math

import cradle_support as CS

FLOOR = 1.0                                  # mm, PM 2026-12-19
# nominal CAD gaps (mm), cell overlap check of 2026-12-19 on the column at CS.COL_XY
NOMINAL = {
    "P07 base plate -> CTS-SPN M01 base plate / M10 chemistry tray (deck level, x)": (3.00, (608.0, 318.0), 0.0),
    "C12 lower column -> CTS-SPN M10 chemistry tray (tray top, deck z 37)": (15.30, (605.3, 333.3), 37.0),
    "P11 cantilever link6 -> CTS-SPN M08 lid arm at full stroke (deck z 289)": (89.72, (603.3, 225.8), 289.0),
}

# contributions (mm or rad) and their sources
GRID_POS = 0.20        # ICD-01 1.2 table: deck hole positional tolerance +-0.2 mm to D0 (SendCutSend, UNVERIFIED quote)
PIN_FIT = 0.029 / 2    # Ø8 H7/g6: <= 29 um diametral clearance (ICD-01 1.4, ISO 286-2), radial
BOLT_CLR = (6.6 - 6.0) / 2   # M6 clamp bolt in a Ø6.6 hole (P07, CTS M01): radial clearance
CARVERA_PROFILE = 0.10  # Carvera profile vs its pin hole, the +-0.1 mm used for the ARM-INT milled parts (design 6.2)
CARVERA_HOLE = 0.05     # Ø8 H7 by helical interpolation, position vs the profile (carvera-rev1.md: marginal, reamer fallback)
CTS_L1L2 = 200.0        # CTS-SPN L1 -> L2 (cts_params.py: locating pins 200 apart)
CTS_L1 = (512.5, 287.5)  # CTS-SPN L1 in the deck frame: local (-147.5, -15.5) at STATION_XY (528, 140), -90 deg (layout E)
M10_ON_M01 = 0.50       # ASSUMPTION: the HDPE tray sits on M01 without locating features (cts_cad.py M10 box): +-0.5 mm
THERMAL = 0.10          # 10 K over 54 mm of HDPE (150e-6 /K) = 0.08 mm, rounded up
TILT = math.radians(0.5)   # column squareness: saw-cut tube ends +-0.5 deg, clamped by the tie-rod (bom.csv C12), worst case


def p07_rotation(point):
    """P07 turns about its pin until a clamp bolt takes up its hole clearance and the bolt-hole grid tolerance; the
    nearer bolt (largest angle) is taken, which over-states it."""
    r_bolt = min(math.dist(CS.P07_PIN, b) for b in CS.P07_BOLTS)
    ang = (BOLT_CLR + GRID_POS) / r_bolt
    return ang * math.dist(CS.P07_PIN, point), ang, r_bolt


def cts_rotation(point):
    ang = (PIN_FIT * 2 + GRID_POS) / CTS_L1L2
    return ang * math.dist(CTS_L1, point), ang


def column_foot_shift():
    """The column stands in P07's 2 mm seat pocket (CS.P07_SEAT, 0.2 mm clearance) round the tie-rod, at its nominal
    place on P07 within the Carvera profile tolerance."""
    return 0.10 + CARVERA_PROFILE


print("ARM-INT park cradle: worst-case gaps to the nearest static parts (floor %.1f mm, linear sum)\n" % FLOOR)
print(f"column {CS.COL_XY}, P07 pin {CS.P07_PIN}, clamp bolts {CS.P07_BOLTS}\n")
worst_all = 9e9
for name, (nom, pt, z) in NOMINAL.items():
    rot_p07, ang, rb = p07_rotation(pt)
    rot_cts, ang_c = cts_rotation(pt)
    rows = [("deck hole position, P07 pin (ICD-01 1.2)", GRID_POS),
            ("deck hole position, CTS-SPN L1 (ICD-01 1.2)", GRID_POS),
            ("pin fits Ø8 H7/g6, both (ICD-01 1.4)", 2 * PIN_FIT),
            (f"P07 rotation about its pin ({ang * 1e3:.1f} mrad: bolt {BOLT_CLR:.1f} + hole {GRID_POS:.1f} at {rb:.0f} mm)",
             rot_p07),
            ("P07 profile and pin hole on the Carvera", CARVERA_PROFILE + CARVERA_HOLE),
            ("CTS-SPN M01 profile and L1 hole on the Carvera", CARVERA_PROFILE + CARVERA_HOLE),
            (f"CTS-SPN rotation about L1 ({ang_c * 1e3:.2f} mrad, L2 slot over {CTS_L1L2:.0f} mm)", rot_cts),
            ("M10 tray on M01, no locating features (ASSUMPTION)", M10_ON_M01 if "M10" in name else 0.0),
            ("thermal (HDPE tray)", THERMAL),
            ]
    if z > 0:
        rows += [("column foot in the P07 seat pocket", column_foot_shift()),
                 (f"column squareness +-0.5 deg over {z - (CS.PAD_H + CS.P07_T - CS.P07_SEAT):.0f} mm", math.tan(TILT) *
                  (z - (CS.PAD_H + CS.P07_T - CS.P07_SEAT))),
                 ("cantilever machining on the Carvera", CARVERA_PROFILE if "P11" in name else 0.0)]
    tot = sum(v for _, v in rows)
    worst = nom - tot
    worst_all = min(worst_all, worst)
    print(f"{name}\n  nominal {nom:.2f} mm")
    for lab, v in rows:
        if v:
            print(f"    - {v:5.2f}  {lab}")
    print(f"  worst case {worst:.2f} mm  ({'meets' if worst >= FLOOR else 'BELOW'} {FLOOR:.1f})\n")
print(f"smallest worst-case gap {worst_all:.2f} mm vs floor {FLOOR:.1f} mm: {'meets' if worst_all >= FLOOR else 'BELOW'}")
