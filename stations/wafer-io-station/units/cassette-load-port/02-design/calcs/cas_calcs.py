#!/usr/bin/env python3
"""WIO-CAS calculations. Run from this folder:  python3 cas_calcs.py > cas_calcs_output.txt
Numbers from cas_params.py (and ARM-WEE wee_params.py for the fork); CAD values from ../cad/cad_report.json.

  A  standard 4-inch cassette vs the DR-04 fork (R01): why the fork cannot serve a side-wall cassette
  B  slot pitch (R08, ICD-03 3.5)
  C  retreat length (R05, R06)
  D  kinematic seat: ball/vee geometry, CG, Hertz stress, tilt stability (R02, R13)
  E  shelf stiffness and strength (R08, R13)
  F  first-pick location budget (R07)
  G  mass, ESD path, IEC/UL 61010-1 items (R09, R12, R13)
"""
import json
import math
from pathlib import Path

import cas_params as P

WP = P.WP
HERE = Path(__file__).resolve().parent
CAD = json.loads((HERE.parent / "cad/cad_report.json").read_text()) if (HERE.parent / "cad/cad_report.json").exists() else {}


def h(t):
    print(f"\n{t}")


# ================================================================= A
h("A  standard 4-inch cassette vs the ARM-WEE fork (R01)")
tine_out = WP.TINE_X[1] + P.DR03
tine_in = WP.TINE_X[0] - P.DR03
print(f"  fork tines occupy |x| {WP.TINE_X[0]:.1f}...{WP.TINE_X[1]:.1f} mm (inner span 86, DR-04), grown by DR-03: "
      f"{tine_in:.1f}...{tine_out:.1f}; tine top at Z_s - 3.5 when it enters a slot, at Z_s when it lifts")
print(f"  a side-wall cassette holds each wafer by its edge in grooves of both side walls: the groove floors and the teeth"
      f" under the wafer lie at |x| >= {P.WAFER_R - 3.0:.0f} (3 mm engagement, any cassette) and the wall at |x| > "
      f"{P.WAFER_R:.0f}")
print(f"  -> the tine band |x| {tine_in:.1f}...{tine_out:.1f} overlaps the tooth/wall band |x| {P.WAFER_R - 3:.0f}..."
      f"{P.WAFER_R + 2:.0f} at the slot height: the tine cannot enter the slot under the wafer and cannot lift it.")
print("     This uses only the fork (ICD-03 3.2, DR-04) and the wafer radius, no cassette dimension; e.g. a common PP 100 mm"
      " cassette has ~103 mm between the walls (UNVERIFIED, Entegris PA182-40MB class).")
print("  options: (1) carrier designed for the fork (chosen, design 2); (2) a second, narrow fork tool (outer |x| <= 44,"
      " inner span > 60 for the prealigner chuck) in the rack's spare slot: backside contact at r ~40 (outside the ICD-03 "
      "edge band), a second ATC plate + paddle (~$90 by ARM-WEE's BOM) and 4 tool changes per wafer; (3) a cassette "
      "indexer (Z elevator + belt or pusher transfer to a seat): 2 motors, ~$250 and a new mechanism. (1) is the only "
      "one with no moving part and no cross-unit change.")

# ================================================================= B
h("B  slot pitch (ICD-03 3.4 sequence in a stack; R08)")
t_paddle = WP.PADDLE_T + WP.PAD_PROUD
tine_bot_rel = -P.RELEASE - t_paddle          # tine bottom at entry/release: Z_s - 6
wafer_t = P.WAFER_T
shelf_bot = P.SHELF_BOT
p_min1 = -tine_bot_rel + wafer_t + 1.0
p_min2 = P.HOVER + wafer_t - shelf_bot + 1.0
tilt = math.radians(1.0)                      # ICD-03 3.4 paddle tilt <= 1 deg (proposal)
lever = max(abs(WP.TINE_TIP_Y), abs(WP.ROOT_BACK_Y))
print(f"  paddle 3.0 mm incl. pads; at entry the tine bottom is at Z_s {tine_bot_rel:+.2f}; the wafer below tops at "
      f"Z_s - P + {wafer_t:.2f}; -> P >= {-tine_bot_rel:.2f} + {wafer_t:.2f} + 1 margin = {p_min1:.2f} mm")
print(f"  lifted wafer at hover Z_s + {P.HOVER:.1f} tops at Z_s + {P.HOVER + wafer_t:.2f}; the shelf above has its "
      f"underside at Z_s + P {shelf_bot:+.2f}; -> P >= {p_min2:.2f} mm")
m_below = P.PITCH + tine_bot_rel - wafer_t
m_above = P.PITCH + shelf_bot - (P.HOVER + wafer_t)
print(f"  chosen P = {P.PITCH:.1f}: {m_below:.2f} mm tine-to-wafer below, {m_above:.2f} mm lifted wafer to the shelf "
      f"above; with the arm z repeatability 0.2 and a 1 deg tilt over {lever:.0f} mm ({lever * math.sin(tilt):.2f} mm): "
      f"{m_below - 0.2 - lever * math.sin(tilt):.2f} / {m_above - 0.2 - lever * math.sin(tilt):.2f} mm left")
print(f"  ICD-03 3.5 alternate slots of a 4.76 mm cassette give 9.52 mm; 10 mm keeps the same margins with 5 slots in "
      f"{P.PITCH * (P.N_SLOTS - 1):.0f} mm (seats z {P.Z_S[0]:.0f}...{P.Z_S[-1]:.0f}, ARM-WEE Q5)")

# ================================================================= C
h("C  retreat length (R05, R06)")
yaw_tip = WP.TINE_X[1] * math.sin(math.radians(P.DR03_DEG))
need = WP.TINE_TIP_Y + P.WAFER_R + P.DR03 + yaw_tip
front = -(P.BAR_XY[1] - 7.0)
print(f"  the tine tips (y {WP.TINE_TIP_Y:+.0f} in Fp) must pass the front edge of the wafers above and below "
      f"(y -{P.WAFER_R:.0f}) and grow by DR-03 {P.DR03} + {yaw_tip:.2f} (2 deg at the tine): {need:.2f} mm")
print(f"  a returned wafer is set down {P.PLACE_BACKOFF:.1f} mm forward: {need + P.PLACE_BACKOFF:.2f} mm, margin "
      f"{P.RETREAT_L - need - P.PLACE_BACKOFF:.2f}")
print(f"  carrier front (bottom/top plate bar bosses) at y -{front:.0f}: the paddle stays between the plates, so the "
      f"wafers set the length. Retreat {P.RETREAT_L:.0f} mm leaves {P.RETREAT_L - need:.2f} mm")
print(f"  R05 names 110 mm or the seats 20 mm higher (MCORE-160): the seats are raised (z {P.Z_S[0]:.0f} vs 160) and the "
      f"retreat is 90; ARM-WEE V and wio_arm_check V: 110 at z 160 brings the master within 1.8 mm of the CUR lid (Q4)")

# ================================================================= D
h("D  kinematic seat (Maxwell: 3 balls in 3 radial vees of 2 pins; R02, R13)")
Rb, rp, a = P.BALL_D / 2, P.VEE_PIN_D / 2, P.VEE_PIN_A
cont = math.degrees(math.asin(a / (Rb + rp)))
print(f"  ball Ø{P.BALL_D:.3f} on 2 x Ø{P.VEE_PIN_D:.0f} pins {2 * a:.1f} apart: contact normals {cont:.1f} deg from "
      f"vertical (a 71 deg 'vee'), ball centre {math.sqrt((Rb + rp) ** 2 - a ** 2):.2f} above the pin axes")
m_car = CAD.get("carrier_mass_g", 506.0) / 1000.0
m_load = m_car + P.N_SLOTS * WP.WAFER_MASS_G / 1000.0
W = m_load * P.G
Fn = W / 3 / 2 / math.cos(math.radians(cont))
E_eff = 1 / ((1 - 0.3 ** 2) / 200e9 * 2)
R_eff = 1 / (1 / (Rb * 1e-3) + 1 / (rp * 1e-3))          # sphere on a cylinder, treated as sphere-sphere (conservative)
a_c = (3 * Fn * R_eff / (4 * E_eff)) ** (1 / 3)
p0 = 3 * Fn / (2 * math.pi * a_c ** 2)
print(f"  loaded carrier {m_load * 1000:.0f} g (CAD {m_car * 1000:.0f} g + 5 wafers): {Fn:.2f} N per contact, Hertz "
      f"p0 {p0 / 1e6:.0f} MPa (steel/steel, limit ~1500-4000 MPa): no brinelling; repeat of such a seat ~1 um "
      f"(Slocum, Precision Machine Design 1992, ch. 7), far inside the ±0.4 mm of R07")
tilt_ok = cont
print(f"  stays seated when the cell is tilted up to ~{tilt_ok:.0f} deg without friction (ball climbs a {cont:.0f} deg "
      f"flank): IEC 61010-1 stability tilt is 10 deg (cl. 7.4) -> pass; the 2 lead-in posts (r 57 inner face, 45 deg "
      f"chamfer) and the vees capture the plate from ±5 mm")
# CG inside the ball triangle (from the CAD solids, Fc)
import sys  # noqa: E402
sys.path.insert(0, str(HERE.parent / "cad"))
import cas_cad as CC  # noqa: E402
dens = {"6061": 2.70, "PEEK": 1.32, "PETG": 1.27 * 0.45, "steel": 7.80}
bodies = [(CC.shelf(k), "6061") for k in range(1, 6)] + [(CC.buttons(k), "PEEK") for k in range(1, 6)] + \
    [(s, m) for _, s, m in CC.spacers()] + [(CC.bottom_plate(), "6061"), (CC.top_plate(), "6061"),
                                            (CC.handle(), "PETG")] + [(s, m) for _, s, m in CC.tie_rods()] + \
    [(CC.wafer(k), "Si") for k in range(1, 6)]
dens["Si"] = 2.33
mt, mx, my = 0.0, 0.0, 0.0
for s, m in bodies:
    sh = s.val()
    mm = sh.Volume() * dens[m]
    c = sh.Center()
    mt, mx, my = mt + mm, mx + mm * c.x, my + mm * c.y
cg = (mx / mt, my / mt)
inr = P.BALL_R_CIRC * math.sin(math.radians(30))
print(f"  loaded carrier CG at Fc ({cg[0]:+.1f}, {cg[1]:+.1f}) mm ({mt / 1000:.0f} g from the CAD solids); the ball "
      f"triangle (r {P.BALL_R_CIRC:.0f} at {P.BALL_ANG}) has inradius {inr:.0f}: CG {math.hypot(*cg):.1f} mm from its centre"
      f" -> inside with >= {inr - math.hypot(*cg):.0f} mm margin")


# ================================================================= E
h("E  shelf stiffness and strength (2.0 mm 6061 cantilevered from the 2 posts; R08, R13)")
L = P.POST_XY[0][1] - P.SHELF_FRONT_Y            # posts to the front edge
b = 2 * P.SHELF_HALF_W
I = b * P.SHELF_T ** 3 / 12
for nm, F in (("wafer (9.6 g) on the front buttons", WP.WAFER_MASS_G / 1000 * P.G),
              ("operator presses the front edge with 5 N", 5.0),
              ("paddle snag: 40 N at the front edge (ARM-WEE tine yield load)", 40.0)):
    d = F * L ** 3 / (3 * P.E_AL * 1e-6 * I)           # mm (E in N/mm2)
    sig = F * L * (P.SHELF_T / 2) / I
    print(f"  {nm}: deflection {d:.3f} mm, bending stress {sig:.1f} MPa (6061-T6 yield {P.SY_AL / 1e6:.0f}, factor "
          f"{P.SY_AL / 1e6 / sig:.1f})")
print(f"  (beam {b:.0f} wide x {P.SHELF_T:.1f} thick, length {L:.0f} mm from the posts, clamped: conservative; the 40 N "
      f"case is a crash that ARM-INT-R05 stops at < 40 N, ARM-WEE Q7)")
print(f"  button coplanarity: the 4 PEEK buttons are pressed in and faced as a set to 0.5 ± 0.02 proud (one setup): wafer "
      f"rock <= 0.04 mm, below the 0.4 mm ARM-WEE pad clearance")

# ================================================================= F
h("F  first-pick location (R07) for SEMI M1 wafers 100 +- 0.5 mm (PM review round 1, Q5)")
import numpy as np  # noqa: E402
half_flat = math.degrees(math.acos(P.FLAT_DIST / P.WAFER_R))
stop = min(abs(a - 90.0) for a in P.STOP_ANG)
print(f"  flat half-angle {half_flat:.1f} deg; SOP ±{P.FLAT_SOP_DEG:.0f} deg -> flat within ±{half_flat + P.FLAT_SOP_DEG:.1f}"
      f" deg of +Y; stops at ±{stop:.0f} deg from +Y: margin {stop - half_flat - P.FLAT_SOP_DEG:.1f} deg (the stops touch"
      f" the round edge)")


def seat_shift(R):
    """y of the centre of a wafer of radius R pushed against the 2 stops (0 for R = 50)."""
    a = math.radians(P.STOP_ANG[0])
    sx, sy = P.STOP_R * math.cos(a), P.STOP_R * math.sin(a)
    return sy - math.sqrt((R + P.STOP_D / 2) ** 2 - sx ** 2)


Rs = (49.75, 50.0, 50.25)
print(f"  seat shift of the wafer centre (Fc y) for D 99.5 / 100.0 / 100.5: "
      + " / ".join(f"{seat_shift(R):+.3f}" for R in Rs) + " mm (1.22 x dR through the 2-stop vee)")
other = [("stop pin positions (Carvera hole ±0.02, pin Ø ±0.01)", 0.03),
         ("shelf on the Ø5 h6/H7 posts, hole position ±0.02, fit 0.012", 0.03),
         ("taught slot pose (ARM-INT teach pin, assumed)", 0.10)]
e_oth = sum(v for _, v in other)
print(f"  other terms (worst-case sum, any direction): " + ", ".join(f"{n} ±{v:.2f}" for n, v in other) + f" -> ±{e_oth:.2f}")
d_term = abs(seat_shift(49.75))
print(f"  (1) as designed before (pick pose at the nominal 100.0 seat): centre error worst ±{d_term + e_oth:.2f} mm vs ±0.40 "
      f"-> FAILS at SEMI ±0.5 (it was ±0.34 at ±0.2)")
print("      no stop geometry fixes it: the diameter term is dR / cos(alpha) >= 0.25 for any stop angle alpha, and the only "
      "size-neutral reference (the wafer's front edge, on the root side) lies inside the paddle sweep (tines |x| 41.5-54.5,"
      " root y <= -42.5 with DR-03 and 2 deg): a front stop pin at theta -40...-55 deg, r 51 overlaps the swept "
      "root bar or tine by 0.2-0.5 mm (design 4.3)")
print("  (2) design change: lot-diameter feed-forward. The run carries the lot diameter (supplier CoC or one wafer measured "
      "on the bench, ±0.1 mm; required input of POST /runs, SW-ORC intake); SW-ORC moves the slot pick pose by "
      "seat_shift(R_lot). The prealigner measures R of every wafer (pal_calcs B: ±0.01 mm) "
      "and SW-ORC stops the run if |R_meas - R_lot| > 0.1 mm.")
d_res = 1.22 * 0.05            # ±0.1 mm on D = ±0.05 on R
print(f"      centre error about the size-corrected pose: ±{d_res:.3f} (lot D ±0.1) + ±{e_oth:.2f} = ±{d_res + e_oth:.2f} mm "
      f"worst-case vs ±0.40 -> meets (margin {0.40 - d_res - e_oth:.2f})")


def stadium(cx, cy, L, W):
    a = math.atan2(cy, cx)
    t, r = np.array([-math.sin(a), math.cos(a)]), np.array([math.cos(a), math.sin(a)])
    pts = [np.array([cx, cy]) + u * t + v * r for u in np.linspace(-(L - W) / 2, (L - W) / 2, 40)
           for v in np.linspace(-W / 2, W / 2, 7)]
    pts += [np.array([cx, cy]) + sg * (L - W) / 2 * t + W / 2 * (math.cos(k) * r + math.sin(k) * t)
            for k in np.linspace(0, 2 * math.pi, 40) for sg in (-1, 1)]
    return np.array(pts)


def pad_check(R, pose_shift, e):
    """worst over a disc of radius e of the other errors: (land r_min - 47 [ICD-03: contact only r >= 47],
    (R - 0.3) - slot r_max [vacuum slot under the flat backside, ARM-WEE 0.3 mm bevel allowance])."""
    wb, ws = 9.0, 9.0
    for th in np.linspace(0, 2 * math.pi, 36):
        c = np.array([e * math.cos(th), seat_shift(R) - pose_shift + e * math.sin(th)])
        for px, py in WP.PADS:
            rl = np.hypot(*(stadium(px, py, WP.PAD_L, WP.PAD_W) - c).T)
            rs = np.hypot(*(stadium(px, py, WP.SLOT_L, WP.SLOT_W) - c).T)
            wb, ws = min(wb, rl.min() - 47.0), min(ws, (R - 0.3) - rs.max())
    return wb, ws


print("  ARM-WEE pad check (the real constraint behind R07): land r >= 47 (ICD-03 3.1) and slot <= wafer edge - 0.3, worst "
      f"over the ±{e_oth:.2f} mm other errors:")
for lab, fn in (("pick pose at the nominal seat (no feed-forward)", lambda R: [0.0]),
                ("lot D fed forward, known to ±0.1 mm", lambda R: [seat_shift(R - 0.05), seat_shift(R + 0.05)])):
    cells = []
    for R in Rs:
        res = [pad_check(R, ps, e_oth) for ps in fn(R)]
        cells.append(f"D {2 * R:.1f}: band {min(a for a, _ in res):+.3f}, slot {min(b for _, b in res):+.3f}")
    print(f"    {lab:48s} " + "; ".join(cells))
print("  -> without the feed-forward a 100.5 mm wafer can put a pad land 0.065 mm inside r 47 (root pad) and a 99.5 mm "
      "wafer leaves 0.016 mm on the slot: R07 rests on the feed-forward. With it every pad keeps >= 0.18 mm (band) and "
      ">= 0.26 mm (slot) for 99.5-100.5 mm wafers (THIN but positive; measured in 05 with 99.5 and 100.5 mm gauge discs)")
print("  the prealigner is downstream of every first pick (SW-ORC rule, intake): the first carry is the only one at this "
      "tolerance; every later pick uses the prealigner's measured offset (WIO-PAL R09)")

# ================================================================= G
h("G  mass, ESD path, IEC/UL 61010-1 (R09, R12, R13)")
tot = CAD.get("mass_total_g", 1243.0)
print(f"  WIO-CAS {tot:.0f} g (CAD, PETG at 45 % fill); carrier with 5 wafers {m_load * 1000:.0f} g (R09: <= 1 kg lifted)")
print("  ESD: wafer -> ESD PEEK buttons/stops (1e5-1e9 ohm, Semitron ESd 480 class, as ARM-WEE pads) -> 6061 shelves -> "
      "posts and plates -> ball -> spring contact in the nest -> base plate -> deck/PE (the printed nest is insulating, "
      "so the spring contact WIO-CAS-C06 is the path; check <= 1e9 ohm in 05)")
print("  61010-1: cl. 6 no hazardous live parts (two 24 V inputs, DR-10); cl. 7.3 no moving parts, no stored energy; cl. "
      "7.4 stable at 10 deg (D); cl. 8: the carrier is behind the guard-locked front doors (ADR-0019), not an enclosure "
      "part, so the 30 N / 5 J tests apply to FRM-ENC; a carrier knocked off its seat opens the seated switch and SW-ORC "
      "keeps the arm out (R11); cl. 9: PETG nest away from any heat source (nearest hot surface: CUR plate, > 300 mm)")
