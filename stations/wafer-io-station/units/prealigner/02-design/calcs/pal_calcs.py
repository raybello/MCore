#!/usr/bin/env python3
"""WIO-PAL calculations. Run from this folder:  python3 pal_calcs.py > pal_calcs_output.txt   (numpy)

  A  edge-sensor optics: oblique IR light over the edge onto the TSL1401 (R02, R10, R11)
  B  centre and flat fit: Monte Carlo of the scan and the fit used by the firmware/SW (R03, R09, R10)
  C  orientation chain to the PRS chuck (R08; PRS-CHK-R03, ADR-0016)
  D  cycle time (R04)
  E  spindle: torque, vacuum hold, bearing/gland (R01, R12)
  F  clearance to WIO-CAS (R07; position Q6)
  G  safety (IEC/UL 61010-1), mass (R13, R14)
"""
import json
import math
from pathlib import Path

import numpy as np

import pal_params as P

WP = P.WP
HERE = Path(__file__).resolve().parent
CADF = HERE.parent / "cad/cad_report.json"
CAD = json.loads(CADF.read_text()) if CADF.exists() else {}
rng = np.random.default_rng(20261214)


def h(t):
    print(f"\n{t}")


# ================================================================= A
h("A  edge sensor optics (TSL1401CL under the edge, 850 nm LED behind a pinhole on a post; R02, R10, R11)")
r_led, z_led = P.LED["r"], P.LED["z"]
r_ccd_c, z_ccd = sum(P.CCD_R) / 2, -P.CCD_GAP
slope = (r_led - r_ccd_c) / (z_led - z_ccd)                      # radial run per unit drop
z_top = P.WAFER_T
off = (z_top - z_ccd) * slope
print(f"  LED at r {r_led:.0f}, z {z_led:+.0f}; CCD line r {P.CCD_R[0]}...{P.CCD_R[1]} at z {z_ccd:+.1f} (Fp, seat = 0)."
      f" Ray slope {slope:.3f} mm radial per mm drop ({math.degrees(math.atan(slope)):.0f} deg from vertical)")
print(f"  the shadow of an edge at r_e (top corner at z {z_top:.2f}) falls at r_e - {off:.2f} mm: constant, calibrated"
      f" once; it cancels in the eccentricity and the flat angle")
win = (P.CCD_R[0] + off, P.CCD_R[1] + off)
for Rw_ in (49.75, 50.0, 50.25):              # SEMI M1 100 +- 0.5 mm
    fd = math.sqrt(Rw_ ** 2 - P.FLAT_HALF_CHORD ** 2)
    print(f"  D {2 * Rw_:.1f}: edges seen r {win[0]:.2f}...{win[1]:.2f}; flat at r {fd:.2f}, round edge r {Rw_:.2f}: offsets up "
          f"to ±{min(fd - win[0], win[1] - Rw_):.2f} mm are measured (R10 ±2.0 {'met' if min(fd - win[0], win[1] - Rw_) >= 2 else 'NOT met'})")
L_path = math.hypot(r_led - (P.WAFER_R), z_led - z_top)
pen = P.LED["pinhole_d"] * (z_top - z_ccd) * math.sqrt(1 + slope ** 2) / L_path
print(f"  penumbra from the Ø{P.LED['pinhole_d']} pinhole {L_path:.1f} mm from the edge: {pen * 1000:.0f} um = "
      f"{pen * 1000 / P.CCD['pitch_um']:.1f} px: a sharp edge, sub-pixel by 50 % threshold interpolation")
dz = WP.BOW_MAX
print(f"  wafer height error (bow {dz * 1000:.0f} um, chuck flatness 10 um) moves the shadow by {dz * slope * 1000:.0f} um "
      f"radially, the same at every angle for a symmetric bow: R, not the centre or the flat, changes")
print(f"  light: {P.LED['wavelength_nm']} nm (DR-11 >= 500 nm), IR-pass filter on the CCD; the beam crosses the wafer edge"
      f" band only (r >= {P.WAFER_R - 1:.0f}), never the patterned field; frames with the LED off are subtracted "
      f"(ambient amber light)")

# ================================================================= B
h("B  centre and flat fit (Monte Carlo, 2000 wafers; R03, R09)")
N = int(360 / P.SCAN_STEP_DEG)
th = np.radians(np.arange(N) * P.SCAN_STEP_DEG)
half = math.acos(P.FLAT_DIST / P.WAFER_R)


def edge_r(theta, cx, cy, phi, R):
    """radius seen at spindle angle theta (sensor fixed, wafer turning): distance from the axis to the edge along the
    sensor ray, for a wafer with centre (cx, cy) and flat normal at phi (rotating with the wafer)."""
    # in the wafer-fixed frame the sensor ray direction is -theta
    ux, uy = np.cos(-theta), np.sin(-theta)
    b = ux * cx + uy * cy
    c = cx * cx + cy * cy - R * R
    r_round = b + np.sqrt(b * b - c)                    # ray from the axis to the circle
    nx, ny = math.cos(phi), math.sin(phi)
    d_flat = math.sqrt(R * R - P.FLAT_HALF_CHORD ** 2) + cx * nx + cy * ny   # flat 32.5 long on a wafer of radius R
    un = ux * nx + uy * ny
    r_flat = np.where(un > 1e-6, d_flat / np.maximum(un, 1e-6), np.inf)
    return np.minimum(r_round, r_flat)


def fit(theta, r):
    """firmware/SW reference fit: (1) LSQ circle on the points away from the flat (residual > 0.2 mm below the first
    fit = flat); (2) line fit to the flat points in the wafer-fixed frame -> flat normal angle."""
    x, y = r * np.cos(-theta), r * np.sin(-theta)
    keep = np.ones_like(r, bool)
    for _ in range(3):
        A = np.column_stack([2 * x[keep], 2 * y[keep], np.ones(keep.sum())])
        sol, *_ = np.linalg.lstsq(A, x[keep] ** 2 + y[keep] ** 2, rcond=None)
        cx, cy = sol[0], sol[1]
        R = math.sqrt(sol[2] + cx * cx + cy * cy)
        fit.R = R
        res = np.hypot(x - cx, y - cy) - R
        keep = res > -0.2
    fl = (~keep)
    xf, yf = x[fl] - cx, y[fl] - cy
    ang = np.arctan2(yf, xf)
    mid = math.atan2(np.sin(ang).mean(), np.cos(ang).mean())
    inner = np.abs(np.angle(np.exp(1j * (ang - mid)))) < math.radians(14)        # straight part of the flat
    X = np.column_stack([xf[inner], yf[inner]])
    Xm = X - X.mean(0)
    _, _, vt = np.linalg.svd(Xm, full_matrices=False)
    nrm = vt[1]
    if nrm @ np.array([math.cos(mid), math.sin(mid)]) < 0:
        nrm = -nrm
    return cx, cy, math.atan2(nrm[1], nrm[0])


sig = P.EDGE_SIGMA_UM / 1000
pix = P.CCD["pitch_um"] / 1000
errs = []
for _ in range(2000):
    e = rng.uniform(0, 2.0)
    a = rng.uniform(0, 2 * math.pi)
    cx, cy = e * math.cos(a), e * math.sin(a)
    phi = rng.uniform(0, 2 * math.pi)
    Rw = P.WAFER_R + rng.uniform(-0.25, 0.25)                          # SEMI M1 100 +- 0.5 mm
    runout = 0.005 * np.cos(th + rng.uniform(0, 2 * math.pi))          # spindle radial runout 5 um, 1/rev
    r = edge_r(th, cx, cy, phi, Rw) + runout + rng.normal(0, sig, N)
    r = np.round(r / (pix / 8)) * (pix / 8)                             # 1/8 px quantisation of the interpolation
    fx, fy, fphi = fit(th, r)
    errs.append((math.hypot(fx - cx, fy - cy), math.degrees(np.angle(np.exp(1j * (fphi - phi)))), fit.R - Rw - 0.0))
errs = np.array(errs)
c99 = np.percentile(errs[:, 0], 99.7)
f99 = np.percentile(np.abs(errs[:, 1]), 99.7)
print(f"  {N} lines per turn ({P.SCAN_STEP_DEG} deg), edge noise {P.EDGE_SIGMA_UM:.0f} um 1 sigma (ASSUMPTION, 1/6 px), "
      f"1/8 px steps, spindle runout 5 um, wafer Ø 100 ± 0.5 (SEMI M1), offsets up to 2 mm, random flat")
print(f"  centre error 99.7 % {c99 * 1000:.1f} um (R03 ±100 um); flat angle error 99.7 % {f99:.3f} deg (fit only)")
inl = P.INL_DEG
cal = 0.05
flat_tot = f99 + inl + cal
print(f"  flat output = fit + encoder INL over the ±15 deg re-check window ({inl} deg, ASSUMPTION) + reference "
      f"calibration ({cal} deg): {flat_tot:.2f} deg vs R03 ±0.20 -> {'meets' if flat_tot <= 0.2 else 'FAILS'}"
      f" (THIN MARGIN {0.2 - flat_tot:.2f} deg; the INL term is an assumption, measured in 05)")
cen_tot = c99 + 0.010 + 0.020
print(f"  centre output = fit + runout residual 10 um + sensor scale/position calibration 20 um: {cen_tot * 1000:.0f} um "
      f"vs ±100 um -> meets (factor {0.1 / cen_tot:.1f})")
r99 = np.percentile(np.abs(errs[:, 2] - np.median(errs[:, 2])), 99.7)
print(f"  wafer radius from the same fit: 99.7 % {r99 * 1000:.0f} um about its calibrated offset (the shadow offset A is "
      f"a constant): the lot-diameter cross-check of WIO-CAS (|R_meas - R_lot| <= 0.1 mm) has a factor {0.1 / r99:.0f}")
print("  R09: SW-ORC passes (dx, dy) in the deck frame to ARM-INT pick(offset); the wafer then sits on the paddle within"
      " the arm repeatability ±0.2 + this ±0.03 -> ±0.23 mm (ARM-WEE band ±0.4)")

# ================================================================= C
h("C  orientation chain to the PRS chuck (R08; PRS-CHK-R03 ±0.5 deg at PRS, ADR-0016)")
lever = 85.0
yaw = math.degrees(0.2 / lever)
print(f"  arm yaw per hand-off: ±0.2 mm repeatability (plan.md 1.2) over the ±{lever:.0f} mm paddle -> ±{yaw:.3f} deg "
      f"(ASSUMPTION: the B601-DM gives position repeatability only; measured in 05 with the PRS camera)")
for name, n in (("prealigner -> PRS (first visit, fiducial scan)", 2),
                ("prealigner -> CUR hotplate -> PRS (soft bake between)", 4)):
    ws = 0.2 + n * yaw
    rss = math.sqrt(0.2 ** 2 + n * yaw ** 2)
    print(f"  {name:52s}: {n} arm hand-offs: worst {ws:.2f} deg, RSS {rss:.2f} deg vs ±0.5 -> "
          f"{'meets' if ws <= 0.5 else 'meets on RSS only'}")
print("  -> recommendation (Q10): the last stop before every PRS visit that needs the flat is the prealigner (route "
      "CTS -> CUR -> WIO-PAL -> PRS), so the worst case stays inside ±0.5; CUR's guide on the flat only keeps the "
      "orientation within its own clearance")

# ================================================================= D
h("D  cycle time (R04 <= 20 s, from the wafer on the chuck to the 'ready to pick' reply)")
steps = [("chuck vacuum on, S6 confirms", 0.5), (f"scan 1 turn at {P.RPM_SCAN:.0f} rpm + ramps", 60 / P.RPM_SCAN + 0.2),
         ("fit (RP2350, 720 points)", 0.1), ("turn the flat to +Y (<= 180 deg at 60 rpm) + settle", 0.5 + 0.2),
         ("re-check scan ±15 deg at 10 rpm", 0.5), ("correction (<= 0.5 deg) + settle", 0.2), ("report", 0.1)]
for n, t in steps:
    print(f"    {n:52s} {t:4.1f} s")
tt = sum(t for _, t in steps)
line_rate = N / (60 / P.RPM_SCAN)
print(f"  total {tt:.1f} s (R04 20 s, factor {20 / tt:.1f}); line rate {line_rate:.0f} Hz -> {1000 / line_rate:.1f} ms "
      f"per line (TSL1401CL up to {P.CCD['line_rate_hz_max']:.0f} Hz)")

# ================================================================= E
h("E  spindle: torque, wafer hold, bearings (R01, R12)")
rho = P.RHO_AL
m_ch = CAD.get("parts", {}).get("WIO-PAL-M01 chuck", {}).get("mass_g", 74.4) / 1000
J = 0.5 * m_ch * (P.CHUCK_D / 2000) ** 2 + 0.5 * WP.WAFER_MASS_G / 1000 * 0.05 ** 2 + P.MOTOR["rotor_gcm2"] * 1e-7 \
    + 0.5 * 0.032 * 0.005 ** 2 + 2e-6
w = P.RPM_MAX / 60 * 2 * math.pi
alpha = w / 0.1
T_acc = J * alpha
T_gland = 2 * 3.0 * P.SHAFT_D / 2000          # 2 O-rings, ~3 N friction each (greased, light squeeze, ASSUMPTION)
T_brg = 2 * 0.005                              # 2RS seal drag ~5 mN m each (ASSUMPTION)
T = T_acc + T_gland + T_brg
print(f"  inertia {J * 1e6:.1f} kg mm2; 0 -> {P.RPM_MAX:.0f} rpm in 0.1 s: {T_acc * 1000:.1f} mN m; gland {T_gland * 1000:.0f}"
      f" + seals {T_brg * 1000:.0f} mN m -> {T * 1000:.0f} mN m vs holding {P.MOTOR['holding_nm'] * 1000:.0f} mN m "
      f"(factor {P.MOTOR['holding_nm'] / T:.1f}; at 1 rev/s a 40 mm NEMA 17 keeps ~75 % of holding)")
A_seal = math.pi * (P.CHUCK_LAND_R / 1000) ** 2
Fn = 50e3 * A_seal
mu = WP.MU_PEEK_SI[0]
T_hold = mu * Fn * 0.02
T_w = 0.5 * WP.WAFER_MASS_G / 1000 * 0.05 ** 2 * alpha
print(f"  wafer hold at 50 kPa over r <= {P.CHUCK_LAND_R:.0f} mm: {Fn:.0f} N normal; torque to slip (mu {mu} on anodised "
      f"6061, ASSUMPTION) {T_hold:.2f} N m vs the wafer's inertial torque {T_w * 1e6:.0f} uN m -> factor "
      f"{T_hold / T_w:.0f} (R12 >= 3)")
print(f"  bearings 6900-2RS (C ~2.7 kN, SKF): load = chuck + wafer < 1 N, life unlimited; the gland O-rings are greased"
      f" FKM at <= {P.RPM_MAX:.0f} rpm (surface speed {math.pi * P.SHAFT_D * P.RPM_MAX / 60000:.3f} m/s, far below the "
      f"0.5 m/s rule of thumb for static-groove O-rings in rotation; Parker O-ring handbook ORD 5700, UNVERIFIED page)")

# ================================================================= F
h("F  clearance to WIO-CAS (R07; Q6)")
cas_x, cas_r = 130.0, 50.0
for x in (240.0, P.SEAT_XY[0]):
    print(f"  prealigner at x {x:.0f}: its wafer edge at x {x - P.WAFER_R:.0f}, the carrier wafers' edge at x {cas_x + cas_r:.0f}"
          f" -> {x - P.WAFER_R - cas_x - cas_r:.0f} mm between the two wafers (same y)")
print(f"  pal_cad.py H: nearest WIO-CAS part to the fork + wafer on every path with DR-03 errors: "
      f"{CAD.get('handoff_min_to_cas_mm', 'see pal_cad_output.txt')} mm")

# ================================================================= G
h("G  safety (IEC/UL 61010-1) and mass (R13, R14)")
F_rim = P.MOTOR["holding_nm"] / (P.CHUCK_D / 2000)
v_rim = math.pi * P.CHUCK_D / 1000 * P.RPM_MAX / 60
print(f"  moving part: chuck Ø{P.CHUCK_D:.0f} at <= {P.RPM_MAX:.0f} rpm, rim speed {v_rim:.2f} m/s, smooth (no "
      f"spokes, no shear point: the CCD block and the LED post are >= {P.CCD_BLOCK['r0'] - P.CHUCK_D / 2:.0f} mm from "
      f"the rim); the stepper stalls at {F_rim:.0f} N at the rim: under the 61010-1 cl. 7.3 force limit (150 N "
      f"continuous; UNVERIFIED clause text), and the MAIN motion rail is off with a door open (ICD-09)")
print("  cl. 6: 24 V max (DR-10), motor and sensor wiring in the WIO pass-through; cl. 9: no heat source (motor < 60 C at "
      "1 A hold, duty < 10 %); cl. 8: behind the guard-locked doors")
print(f"  mass {CAD.get('mass_total_g', 1028.0):.0f} g (CAD) vs 1500 g cap (R14)")
