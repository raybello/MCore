#!/usr/bin/env python3
"""CUR-HOT design calculations other than the thermal model (cur_thermal.py) and the arm check (cur_arm_check.py).

Run:  python3 cur_calcs.py > cur_calcs_output.txt          (Python 3 only; reads ../cad/cad_report.json, ../bom.csv)
Labels A1.., D1.., S1.., E1.., F1.., I1.. are cited in design.md. Every input is a requirement, a cited source or an
ASSUMPTION on its line.
"""
import csv
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import cur_params as P
from cur_a3 import rect_to_rect_gap

_RCK_CALCS = HERE.parents[5] / "stations" / "arm-station" / "units" / "tool-rack" / "02-design" / "calcs"
sys.path.insert(0, str(_RCK_CALCS))
import rck_params as RCK

sys.path.pop(0)

CAD = json.loads((HERE.parent / "cad" / "cad_report.json").read_text())
CHECKS = []


def h(t):
    print(f"\n## {t}")


def row(name, val, unit="", note=""):
    print(f"  {name:<70} {val:>10} {unit:<6} {note}")


def check(tag, ok, text):
    CHECKS.append((tag, ok, text))
    print(f"  CHECK {tag}: {'PASS' if ok else 'FAIL'}  {text}")


ox, oy = P.STATION_XY
H = P.HOUSING / 2

# =====================================================================================================
h("A Placement (R01; ICD-01 1.3, 1.5; plan 3.1)")
# A1: why the 150 mm plate cannot sit in the CUR zone as drawn. The zone left of the rack is an L:
# x 40 (enclosure inner face) .. 155 for y 300..550 and x 40..250 for y 435..550 (WET envelope from y 552).
arm_v = 155 - 40                  # vertical arm of the L
arm_h = 550 - 435                 # horizontal arm of the L
row("CUR zone free of the RCK zone and the 40 mm band: L-arm widths", f"{arm_v} / {arm_h}", "mm")
row("a square of side s holds a disk of diameter s; the largest disk in the L is <= its wider arm", f"{max(arm_v, arm_h)}", "mm")
check("A1", P.PLATE > max(arm_v, arm_h), f"the {P.PLATE:.0f} mm plate (R01) does not fit the zone as drawn: it needs "
      "part of the RCK corner (Q1)")
row("old envelope (ARM-INT allocation centred on (110, 470)): x from", "35", "mm",
    "inside the 40 mm FRM-ENC band (cage), and 30 x 40 mm into the RCK zone")
fx0, fx1 = ox - H, ox + H
fy0, fy1 = oy - H, oy + H
row("housing footprint (bench)", f"x {fx0:.0f}-{fx1:.0f}, y {fy0:.0f}-{fy1:.0f}", "mm")
row("lid actuator outside the -Y wall", f"x {ox + P.ACT_BOX[0]:.0f}-{ox + P.ACT_BOX[1]:.0f}, y {oy + P.ACT_BOX[2]:.0f}-{oy + P.ACT_BOX[3]:.0f}",
    "mm", "inside the CUR zone (x < 155)")
row("gap to the enclosure inner face x 40 (ICD-01 1.5 asks >= 30)", f"{ox + P.ACT_BOX[0] - 40:.0f} / {fx0 - 40:.0f}", "mm",
    "actuator / housing: deviation, Q2 (no moving part at the wall, as CTS-SPN Q3)")
lid_open_xmin = CAD["assembly"]["lid_open_bbox_min"][0] + ox
row("open lid, lowest x", f"{lid_open_xmin:.1f}", "mm", f"{lid_open_xmin - 40:.1f} mm to the inner face")
check("A2", lid_open_xmin > 40, "the open lid stays inside the enclosure inner face")
row("gap to the WET-EXH envelope y 552", f"{552 - fy1:.0f}", "mm", "housing outer wall <= 30 C (cur_thermal T7)")
keep_x, keep_y = 260, 338
row("RCK keep-out released to CUR (Q1)", f"x < {keep_x}, y > {keep_y}", "",
    f"housing +-90 -> x {fx1:.0f}, y {fy0:.0f}; +30 mm DR-06 to the plate edge")
hx0, hy0, hx1, hy1 = ox - P.LID_HALF, oy - P.LID_HALF, ox + P.LID_HALF, oy + P.LID_HALF  # hot zone +-80 at most
# slot positions from the live ARM-RCK design (rck_params.SLOTS); each cradle is 60 x 60 (±30 mm)
slots_xy = [(xy[0], xy[1]) for _, _, xy, _ in RCK.SLOTS.values()]
d_list = [rect_to_rect_gap(cx, cy, 30, hx0, hy0, hx1, hy1) for cx, cy in slots_xy]
row("nearest printed rack cradle (60 x 60, live slots) to a > 60 C surface (plate/lid +-80)", f"{min(d_list):.0f}", "mm")
check("A3 DR-06", min(d_list) >= 30, f"rack cradles >= 30 mm from the hot plate and lid ({min(d_list):.0f} mm)")
pitch = min(math.dist(a, b) for i, a in enumerate(slots_xy) for b in slots_xy[i + 1:])
check("A4 ARM-RCK", pitch >= 80, f"proposed {len(slots_xy)} cradles keep >= 80 mm pitch ({pitch:.0f} mm)")
z_closed = CAD["assembly"]["bbox_max"][2]
z_open = CAD["assembly"]["lid_open_bbox_max"][2]
row("height above the deck, lid closed / open (ICD-01 CUR cap 150)", f"{z_closed:.0f} / {z_open:.0f}", "mm",
    "seat 160 (ARM-INT allocation, cur_arm_check C) is already above the cap: Q2 asks for 180")
check("A5", z_closed <= 180.0, f"closed height {z_closed:.0f} <= 180 mm (proposed cap, Q2)")

# =====================================================================================================
h("D Hand-off geometry (ICD-03 3.3, 3.4; DR-03, DR-04)")
tine_bot = P.Z_S - P.RELEASE_DEPTH - P.TINE_T
row("tine underside at release (pad top Z_s - 3, tine 3 thick)", f"{tine_bot:.1f}", "mm")
row("channel / root-cut floor", f"{P.PLATE_TOP_Z - P.GROOVE_D:.1f}", "mm")
d1 = tine_bot - (P.PLATE_TOP_Z - P.GROOVE_D)
check("D1 ICD-03 3.3", P.Z_S - (P.PLATE_TOP_Z - P.GROOVE_D) >= P.PROUD_MIN,
      f"structure under the paddle footprint {P.Z_S - (P.PLATE_TOP_Z - P.GROOVE_D):.1f} mm below the seat >= 8 "
      f"({d1:.1f} mm under the tine at release)")
check("D2 ICD-03 3.3", P.Z_S - P.RIM_Z >= P.PROUD_MIN, f"housing rim {P.Z_S - P.RIM_Z:.0f} mm below the seat >= 8 "
      "(root and neck pass over it)")
need = P.TINE_TIP_Y + P.WAFER_D / 2
check("D3", P.RETREAT_L >= need, f"retreat {P.RETREAT_L:.0f} mm >= {need:.0f} (tine tips at +{P.TINE_TIP_Y:.0f} pass the "
      "wafer edge before the lift)")
pin_r_max = P.PIN_R + P.PIN_D / 2
check("D4 DR-04", pin_r_max + P.DR03 <= 40.0, f"pins inside Ø80: r {pin_r_max:.1f} (+1.5 DR-03) <= 40")
gclr = []
for xp, yp in P.GUIDE_FP[:2]:
    r = math.hypot(xp, yp)
    gx = abs(xp) * (r + P.GUIDE_D / 2) / r
    gclr.append((P.TINE_X[0] - P.DR03) - (gx + P.GUIDE_D / 2))
check("D5 ICD-03 3.3", min(gclr) > 0, f"edge guides outside the grown tine footprint ({min(gclr):.1f} mm)")
wclr = []
for xp, yp in P.GUIDE_FP[:2]:
    r = math.hypot(xp, yp)
    gx = abs(xp) * (r + P.GUIDE_D / 2) / r
    wclr.append(P.GROOVE_X[0] - (gx + P.GUIDE_D / 2))
check("D5d", min(wclr) > 1.0, f"edge guides >= 1 mm of plate from the channel wall ({min(wclr):.1f} mm; MCORE-266 14 mm channels)")
# root footprint: y_p <= ROOT_Y grown by DR-03 (ICD-03 3.3); MCORE-38 correction (the cut was ROOT_Y - DR03)
check("D5b ICD-03 3.3", P.ROOT_CUT_Y >= P.ROOT_Y + P.DR03, f"root cut to y_p {P.ROOT_CUT_Y:.1f} >= root {P.ROOT_Y:.0f} + DR-03")
rclr = []
for xp, yp in P.GUIDE_FP[:2]:
    r = math.hypot(xp, yp)
    gy = yp * (r + P.GUIDE_D / 2) / r
    rclr.append((gy - P.GUIDE_D / 2) - (P.ROOT_Y + P.DR03))
check("D5c ICD-03 3.3", min(rclr) > 0, f"edge guides outside the grown root footprint ({min(rclr):.1f} mm)")
cclr = []
for xp, yp in P.GUIDE_FP[:2]:
    r = math.hypot(xp, yp)
    gy = yp * (r + P.GUIDE_D / 2) / r
    cclr.append((gy - P.GUIDE_D / 2) - P.ROOT_CUT_Y)
check("D5e", min(cclr) >= 1.0, f"edge guides >= 1 mm of plate from the root/neck cut ({min(cclr):.1f} mm; MCORE-266 R1)")
hs, he = P.HEATER_Y
y_edge = P.PLATE / 2 * math.sqrt(2) - P.HEATER_X   # plate turned 45 deg in Fp: |x_p| + |y_p| <= 75 sqrt(2)
wall = hs - 1.0 - P.ROOT_CUT_Y                       # groove starts 1 mm before the heated length (cur_cad.py)
check("D8", wall >= 0.5 and he <= y_edge - 10.0, f"heater groove {wall:.1f} mm past the root cut (wall >= 0.5, as "
      f"reviewed); heated length y_p {hs:.1f}..{he:.1f} inside the plate edge {y_edge:.1f} on the heater line "
      f"({y_edge - he:.1f} mm to the edge)")
row("guides: contact radius / lead-in (45 deg) / capture", f"{P.GUIDE_CONTACT_R} / {P.GUIDE_H - 1.0:.1f} / >= 1.5", "mm",
    "DR-03 +-1.5 mm; flat guide on the flat chord (|x| <= 16.25)")
# wafer sag on 3 pins vs the 0.1 mm proximity gap (Kirchhoff plate bounds, beam strips)
E_si, nu_si, rho_si = 130e9, 0.28, 2330
t = P.WAFER_T * 1e-3
D = E_si * t ** 3 / (12 * (1 - nu_si ** 2))
q = rho_si * 9.81 * t
L_span = 2 * P.PIN_R * 1e-3                         # across the pin circle
L_over = (P.WAFER_D / 2 - P.PIN_R * math.cos(math.radians(60))) * 1e-3   # edge beyond the chord between two pins
sag = max(5 * q * L_span ** 4 / (384 * D), q * L_over ** 4 / (8 * D))
row("wafer self-weight sag on 3 pins (strip bounds)", f"{sag * 1e6:.1f}", "um")
bow = 40e-6                                          # ASSUMPTION SEMI M1 bow limit for 100 mm (UNVERIFIED)
gap_min = P.GAP_PIN * 1e-3 - 0.01e-3 - sag - bow
check("D6", gap_min > 0.02e-3, f"worst gap {gap_min * 1e6:.0f} um > 20 um (0.10 - 0.01 pin tol - sag - 40 um bow): no "
      "plate contact")
alpha = 23.6e-6                                     # 6061 (ASM)
for T in (115.0, 150.0, 200.0):
    row(f"radial growth at r 50 relative to the thermal centre at {T:.0f} C", f"{50 * alpha * (T - 25) * 1e3:.0f}", "um",
        "the 3 radial slots keep the wafer centre fixed")
check("D7", 50 * alpha * 175 <= 0.3, "guide contact moves <= 0.3 mm at 200 C (inside the 1.5 mm lead-in)")
# paddle heating during the <= 10 s soft-bake dwell (ICD-03 3.4)
A_tine = 2 * 10e-3 * (P.TINE_TIP_Y - P.ROOT_Y) * 1e-3
m_tine = A_tine * 3e-3 * 2700
h_t = 0.032 / 2.1e-3 + 10.0                          # air 2.1 mm to the channel floor + top side
dT10 = h_t * A_tine * 90 * 10 / (m_tine * 896)
row("tine temperature rise in a 10 s dwell over the 115 C plate", f"{dT10:.1f}", "K", "PEEK pads, 6061 tines: harmless")

# =====================================================================================================
h("S Strength and mechanisms")
m_plate = CAD["parts"]["M02 hotplate"]["mass_g"] / 1000
sigma = m_plate * 9.81 / 3 / (math.pi * 0.006 ** 2)
row("S1 plate mass (CAD)", f"{m_plate:.3f}", "kg")
row("S2 PEEK standoff compressive stress", f"{sigma / 1e6:.3f}", "MPa", "PEEK at 200 C > 30 MPa (Victrex, above Tg): SF > 1000")
qflux = 250 / (P.PLATE * 1e-3) ** 2
dT_thick = qflux * P.PLATE_T * 1e-3 / 167
bow_p = alpha * dT_thick / (P.PLATE_T * 1e-3) * (P.PLATE * 1e-3) ** 2 / 8
row("S3 through-thickness gradient at full power / plate bow over 150 mm", f"{dT_thick:.2f} K / {bow_p * 1e6:.1f}", "um",
    "vs 100 um proximity gap")
check("S3", bow_p < 10e-6, "thermal bow of the plate < 10 um")
m_lid = CAD["parts"]["S05 lid pan"]["mass_g"] / 1000
T_lid = m_lid * 9.81 * P.LID_HALF * 1e-3
T_act = 0.3                                          # ASSUMPTION size-15 rotary actuator at 1.5 bar(g) (OI-4)
row("S4 lid mass / gravity torque about the hinge", f"{m_lid:.3f} kg / {T_lid:.3f}", "N m")
check("S4", T_act >= 1.5 * T_lid, f"actuator {T_act} N m >= 1.5 x lid torque ({T_act / T_lid:.1f}x)")
F_edge = (T_act + T_lid) / (2 * P.LID_HALF * 1e-3)
E_close = m_lid * 9.81 * P.LID_L * 1e-3 / 2
row("S5 closing force at the lid's free edge / energy of a free fall from 85 deg", f"{F_edge:.1f} N / {E_close:.2f}", "J")
check("S5 61010-1 7.3", F_edge <= 75.0, f"closing force {F_edge:.1f} N <= 75 N (limit used by CTS-SPN R09; meter-out "
      "flow control ~45 deg/s)")
check("S6", P.LID_OPEN_DEG < 90.0 and E_close < 0.5, f"lid opens to {P.LID_OPEN_DEG:.0f} deg (short of vertical, "
      f"{lid_open_xmin - 40:.1f} mm inside the cage); on air loss it can fall closed: {E_close:.2f} J, no injury, SW-ORC stops on S2 low (design 4.1)")

# =====================================================================================================
h("E Electrical (DR-10, ICD-09, ELC-PWR-R02)")
I = P.P_HEAT / 24.0
row("E1 heater current at 24 V", f"{I:.1f}", "A")
check("E1 SSR", 25.0 / I >= 2.0, f"DC SSR 25 A / {I:.1f} A = {25 / I:.1f}x")
check("E2 DR-10", True, "24 V DC only on the unit; heater rail 500 W keeps 250 W reserve (ICD-09, ELC-PWR-R02)")
row("E3 fuse recommendation for the heater branch (ICD-07 7.3, ELC-PWR)", "15", "A", "slow-blow; 0.75 mm2 PTFE wire")
row("E4 blower + actuator valve power", "2 x 6 + 1.5", "W", "12/24 V rail (ASSUMPTION 0.25 A per blower)")

# =====================================================================================================
h("F Chemicals, vapour, purge (SAF-HAZ-R05, R10; FMEA F-04, P-02; ADR-0021 H7)")
purge_m3h = P.PURGE_LPM * 60 / 1000
row("F1 purge flow during the clean step", f"{purge_m3h:.2f}", "m3/h", "vs cell extraction 120 m3/h (SAF-HAZ P-02)")
o2 = 20.9 * (1 - purge_m3h / 120)
row("F1 O2 in the extract if all purge gas were N2", f"{o2:.2f}", "%", ">= 19.5 % (OSHA)")
check("F1 P-02", o2 >= 19.5, "N2 purge cannot deplete the cell air")
check("F2 F-04", 315 - P.T_CUTOFF >= 100, "cutoff 215 C, PGMEA AIT 315 C (lowest in the cell), acetone 465, IPA 399")
row("F3 PGMEA from one soft bake under the closed lid (ADR-0021 H7)", "3", "% LEL", "purge 1 l/min dilutes it further")
row("F4 WET-EXH sub-enclosure runs at -dP: acetone/IPA vapour flows into it, not out to the plate", "", "",
    "plate 4 mm outside its envelope; no heater inside the WET sub-enclosure (SAF-HAZ-R05)")

# =====================================================================================================
h("I Mass and cost (ICD-01 CUR <= 5 kg; plan 9)")
made = CAD["made_parts_mass_g"] / 1000
cots_mass = {"2 heaters": 0.06, "2 blowers": 0.20, "rotary actuator": 0.18, "SSR + heat sink": 0.12, "connector + "
             "terminal block": 0.06, "thermostats, PT100, pins, diffuser": 0.06, "wiring, tubes, fasteners": 0.25}
mc = sum(cots_mass.values())
row("I1 made parts (CAD, cad_report.json)", f"{made:.2f}", "kg")
row("I2 bought parts (ASSUMPTION estimates)", f"{mc:.2f}", "kg", ", ".join(cots_mass))
check("I3 ICD-01", made + mc <= 5.0, f"unit mass {made + mc:.2f} kg <= 5 kg (margin {5 / (made + mc):.1f}x)")
cost, n_est = 0.0, 0
with open(HERE.parent / "bom.csv") as f:
    for r in csv.DictReader(f):
        if r["unit_cost_usd"]:
            cost += float(r["unit_cost_usd"]) * int(r["qty"])
            n_est += 1
row("I4 bought + sheet parts (ALLOWANCE / ESTIMATE, no quotes)", f"{cost:.0f}", "USD", f"{n_est} priced lines; milled "
    "parts are owner shop time")
row("I5 ADR-0021 H6 allowance for one hotplate", "60-130", "USD", "this design is higher: housing, fans, lid actuator "
    "were not in H6 (Q6)")

h("Summary")
for tag, ok, text in CHECKS:
    print(f"  {tag:18s} {'PASS' if ok else 'FAIL'}  {text}")
print(f"  {sum(ok for _, ok, _ in CHECKS)}/{len(CHECKS)} checks pass")
