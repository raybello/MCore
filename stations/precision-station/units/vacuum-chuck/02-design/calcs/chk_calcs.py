#!/usr/bin/env python3
"""PRS-CHK design calculations (numpy only).   python3 chk_calcs.py > chk_calcs_output.txt

Every number in design.md that is not a datasheet value, an ICD value or a CAD output is computed here.
Inputs cite their source. UNVERIFIED = waits for a datasheet of the bought part or a measurement.
Geometry comes from ../cad/chk_cad.py (same parameter values; CAD results quoted from ../cad/chk_cad_output.txt).

  A  stack heights and vee geometry (R06, R07)
  B  mass budget and fine-stage payload (R02, PRS-FST-R04)
  C  vacuum hold-down, slip, wafer deflection, field support (R01, R04, R11)
  D  vacuum timing, wafer-present sensing, release (R04, R10)
  E  kinematic seat: preload, contact stress, slip, lift-off (R06)
  F  stiffness at the field (R09)
  G  thermal (R12)
  H  edge cage: location band and capture range (R03, R08)
  I  fiducial reach and rotation resolution (R05)
  J  flat position vs flat length (R03, Q3)
  K  lapping and engraving depth (R01, R05)
"""
import numpy as np

g = 9.81
D2R = np.pi / 180


def h(t):
    print(f"\n=== {t} ===")


def row(name, val, unit="", note=""):
    print(f"  {name:62s} {val:>14s} {unit:6s} {note}")


# ---------------------------------------------------------------- inputs
R_BALL, BALL_CZ, BALL_PCD = 3.0, 0.5, 40.0      # ICD-08 8.5 / PRS-FST design R10 (ball centre 0.5 above seat plane)
R_PIN = 1.5                                      # Ø3 hardened dowel pins (ICD-08 8.5)
WAFER_T, WAFER_D = 0.525, 100.0                  # SYS-002 500-550 µm, nominal
STACK = 12.6                                     # ICD-08 8.2 allocation seat plane -> wafer top
Z_SEAT_PLANE = 227.4                             # ICD-08 8.2
E_AL, NU_AL = 68.9e3, 0.33                       # 6061-T6, MPa (ASM / MatWeb)
E_ST, NU_ST = 210e3, 0.30                        # hardened steel
E_SI = 130e3                                     # Si (100) in-plane, MPa (Hopcroft et al., JMEMS 19(2), 2010: 130-169)
ALPHA_AL = 23.6e-6                               # 1/K, 6061 (ASM)
RHO_SI = 2.33e-3                                 # g/mm3

# ---------------------------------------------------------------- A
h("A. Stack heights and vee geometry (R06, R07)")
s_pin = 2 * (R_BALL + R_PIN) * np.sin(45 * D2R)
z_pin = BALL_CZ + (R_BALL + R_PIN) * np.cos(45 * D2R)
z_under = z_pin - R_PIN
z_seat = STACK - WAFER_T
z_contact = BALL_CZ + R_BALL * np.cos(45 * D2R)
row("pin centre spacing for 45° contact", f"{s_pin:.3f}", "mm", "2 (Rb + Rp) sin 45°")
row("pin centre height above the seat plane", f"{z_pin:.3f}", "mm")
row("chuck underside (= pin bottoms, pins flush)", f"{z_under:.3f}", "mm", "gap to FST-TOP top face")
row("ball top / slot ceiling (pin top)", f"{BALL_CZ + R_BALL:.3f} / {z_pin + R_PIN:.3f}", "mm", f"clearance {z_pin + R_PIN - BALL_CZ - R_BALL:.2f} mm")
row("ball-pin contact height", f"{z_contact:.3f}", "mm")
row("seat top Z_s (wafer underside)", f"{z_seat:.3f}", "mm", "12.6 - 0.525")
row("chuck thickness underside -> seat top", f"{z_seat - z_under:.3f}", "mm")
row("H_w above the granite", f"{Z_SEAT_PLANE + STACK:.1f}", "mm", "ICD-08 8.2 = 240 ± 6")
row("H_w change over wafer thickness 500-550 µm", "±0.025", "mm", "fine-stage Z absorbs (R07 note)")
# Preload-disc gap: magnet flush in FST-TOP (fst_cad.py: pocket depth = magnet thickness)
disc_bottom = z_under + 0.5 - 2.0
row("preload disc bottom (Ø12 x 2 in a 0.5 mm counterbore)", f"{disc_bottom:.3f}", "mm", "set to 0.5 with 0.1/0.2 mm shims")

# ---------------------------------------------------------------- B
h("B. Mass budget (R02 ≤ 90 g) and fine-stage payload (PRS-FST-R04 ≤ 150 g)")
items = [
    ("CHK-BOD 6061 body (CAD 28.36 cm3)", 28.36 * 2.70, "chk_cad_output.txt"),
    ("CHK-LOC PEEK locators x4 (CAD)", 0.5, "chk_cad_output.txt"),
    ("vee pins Ø3x12 x6 (CAD)", 4.0, "chk_cad_output.txt"),
    ("preload disc Ø12x2 steel (CAD)", 1.8, "chk_cad_output.txt"),
    ("M3x5 FHCS for the disc, A2", 0.4, "estimate (M3x5 FHCS ≈ 0.35 g)"),
    ("M3x6 SHCS x4 for the locators, A2", 4 * 0.6, "estimate (M3x6 SHCS ≈ 0.55 g)"),
    ("M5 barb for 4/2.5 tube incl. seal, brass", 3.0, "estimate; UNVERIFIED until the part is chosen (≈ 2-3 g typical)"),
]
m_chuck = 0.0
for n, m, src in items:
    m_chuck += m
    row(n, f"{m:.1f}", "g", src)
row("chuck total (R02)", f"{m_chuck:.1f}", "g", f"≤ 90 g: {'PASS' if m_chuck <= 90 else 'FAIL'}, margin {90 - m_chuck:.1f} g")
m_wafer = np.pi / 4 * WAFER_D ** 2 * WAFER_T * RHO_SI
m_tube = 3.0   # g, PU 4/2.5 tube that hangs from the chuck to the first coil (≈ 100 mm at ~0.01 g/mm), estimate
row("wafer (Ø100 x 0.525 Si)", f"{m_wafer:.1f}", "g", "ICD-03 9.6 g")
row("payload on the fine stage (chuck + wafer + tube end)", f"{m_chuck + m_wafer + m_tube:.1f}", "g",
    f"≤ 150 g (PRS-FST-R04): {'PASS' if m_chuck + m_wafer + m_tube <= 150 else 'FAIL'}")

# ---------------------------------------------------------------- C
h("C. Vacuum hold-down, slip, wafer deflection, field support (R01, R04, R11)")
grooves_r, gw, gd = (10.0, 20.0, 28.0, 37.0), 1.6, 0.5   # cad/chk_cad.py
A_groove = sum(2 * np.pi * r * gw for r in grooves_r) + (37 - 10) * gw
A_inner = np.pi * (37 + gw / 2) ** 2
dP = 60e3   # Pa, R04 minimum
row("groove area (4 rings + 1 radial, 1.6 wide)", f"{A_groove:.0f}", "mm2")
row("clamp force, grooves only (lower bound)", f"{dP * A_groove * 1e-6:.1f}", "N", "at 60 kPa")
row("clamp force, area inside the outer groove (upper bound)", f"{dP * A_inner * 1e-6:.1f}", "N")
mu_si_al = 0.15   # static friction Si on lapped Al, ASSUMED low bound (dry metal/ceramic 0.15-0.4); verified by the R04 slip test
F_slip = mu_si_al * dP * A_groove * 1e-6
row("slip force (µ 0.15, grooves only)", f"{F_slip:.1f}", "N", f"vs 200 mN tool load: margin {F_slip / 0.2:.0f}x")
# Wafer bending over a 1.6 mm groove: strip fixed at both edges, w = q b^4 / (384 D)
D_si = E_SI * WAFER_T ** 3 / (12 * (1 - 0.28 ** 2))
w_groove = (dP * 1e-6) * gw ** 4 / (384 * D_si)
row("wafer sag into a 1.6 mm groove at 60 kPa", f"{w_groove * 1e6:.2f}", "nm", "negligible vs 5 µm flatness")
# Overhang r 40..50 under gravity (cantilever strip, uniform load)
q_g = RHO_SI * WAFER_T * g * 1e-3   # N/mm2
w_over = q_g * 10 ** 4 / (8 * D_si)
row("wafer overhang (10 mm) sag under gravity", f"{w_over * 1e3:.3f}", "µm", "outside the fields")
r_field = np.hypot(25, 25)
r_place = max(np.hypot(11 + 14, 25), np.hypot(11 - 14, 25))
row("patterning field corner radius", f"{r_field:.2f}", "mm", "SYS-003")
row("placement field corner radius", f"{r_place:.2f}", "mm", "SYS-003, D1")
row("outer groove inner edge / sealed radius / seat radius", f"{37 - gw / 2:.1f} / {37 + gw / 2:.1f} / 40.0", "mm",
    f"R11 {'PASS' if max(r_field, r_place) < 37 - gw / 2 else 'FAIL'}: both fields inside the outer groove (sealed, supported)")
row("outer seal land width", f"{40 - 37 - gw / 2:.1f}", "mm", "r 37.8 -> 40")
row("tool point load 100 mN over a 1.6 mm groove (if ever on one)", f"{0.1 * gw ** 3 / (48 * E_SI * gw * WAFER_T ** 3 / 12) * 1e6:.1f}", "nm", "simply supported strip, upper bound")

# ---------------------------------------------------------------- D
h("D. Vacuum timing, wafer-present sensing, release (R04, R10)")
GAM, RAIR, T, MU = 1.4, 287.0, 293.0, 1.81e-5
P_ATM, P_SUP = 101.3e3, 101.3e3 - 70e3        # ICD-07: -70 kPa(g)


def orifice(p_up, p_dn, d_mm, cd):
    """Mass flow kg/s through a sharp orifice (compressible, choked below 0.528)."""
    if p_up <= p_dn:
        return 0.0
    A = np.pi / 4 * (d_mm * 1e-3) ** 2
    pr = max(p_dn / p_up, (2 / (GAM + 1)) ** (GAM / (GAM - 1)))
    return cd * A * p_up * np.sqrt(2 * GAM / (RAIR * T * (GAM - 1)) * (pr ** (2 / GAM) - pr ** ((GAM + 1) / GAM)))


def tube(p1, p2, d_mm, L_m):
    """Isothermal laminar (compressible Poiseuille) mass flow, kg/s."""
    d = d_mm * 1e-3
    return np.pi * d ** 4 * (p1 ** 2 - p2 ** 2) / (256 * MU * L_m * RAIR * T)


D_FEED, CD_FEED = 1.0, 0.8           # Ø1.0 drilled feed, short hole: Cd ~0.8 (short-tube value, Idelchik)
D_TUBE, L_TUBE = 2.5, 1.0            # PU 4/2.5 (ICD-07 branch), ≈ 0.5 m spiral (PRS-FST R09) + 0.5 m to the block, estimate
D_RES, CD_RES = 0.3, 0.6             # PROPOSED restrictor orifice between pump header and valve V1 (ICD-07 change, Q-ICD07)
D_VENT, CD_VENT = 0.8, 0.6           # 3/2 valve exhaust, effective Ø0.8 ASSUMED (typical small 3/2 solenoid, UNVERIFIED)
V_LINE = (np.pi / 4 * D_TUBE ** 2 * L_TUBE * 1e3 + A_groove * gd + 200) * 1e-9   # m3: tube + grooves + port/fittings


def solve_open(d_res):
    """Wafer absent: atm -> feed -> tube -> sensor node -> restrictor -> supply. Returns sensor pressure, flow."""
    lo, hi = P_SUP + 1, P_ATM - 1
    for _ in range(200):
        p2 = 0.5 * (lo + hi)
        m = orifice(p2, P_SUP, d_res, CD_RES)
        p1 = np.sqrt(p2 ** 2 + m * 256 * MU * L_TUBE * RAIR * T / (np.pi * (D_TUBE * 1e-3) ** 4))
        if p1 >= P_ATM:
            hi = p2
            continue
        if orifice(P_ATM, p1, D_FEED, CD_FEED) > m:
            lo = p2
        else:
            hi = p2
    return p2, m


for d_res in (0.3, 0.5):
    p_s, m = solve_open(d_res)
    row(f"wafer absent: sensor reading, restrictor Ø{d_res}", f"{(p_s - P_ATM) / 1e3:.1f}", "kPa(g)",
        f"wafer present: {(P_SUP - P_ATM) / 1e3:.0f} kPa(g) -> discrimination {(p_s - P_SUP) / 1e3:.0f} kPa (R10 ≥ 30)")
row("no restrictor: sensor reads the header, so discrimination", "≈ 0", "kPa", "pump holds the header -> restrictor needed")
p_s, m_open = solve_open(D_RES)
row("open-chuck leak flow (Ø0.3 restrictor)", f"{m_open / 1.204 * 6e4:.2f}", "l/min", "air at 20 °C; load on the shared pump")

# Evacuation with a wafer (sealed) through the restrictor; release through the valve exhaust
row("line volume (tube + grooves + port)", f"{V_LINE * 1e6:.2f}", "cm3")


def transient(p0, target, flow_fn, rising):
    p, t, dt = p0, 0.0, 1e-4
    while (p < target if rising else p > target) and t < 30:
        p += (1 if rising else -1) * flow_fn(p) * RAIR * T / V_LINE * dt
        t += dt
    return t


t_evac = transient(P_ATM, P_ATM - 60e3, lambda p: orifice(p, P_SUP, D_RES, CD_RES), rising=False)
row("time to 60 kPa hold-down after V1 opens", f"{t_evac:.2f}", "s", f"R10 ≤ 2 s: {'PASS' if t_evac <= 2 else 'FAIL'}")
t_rel = transient(P_SUP, P_ATM - 100, lambda p: orifice(P_ATM, p, D_VENT, CD_VENT), rising=True)
row("release: line from -70 to -0.1 kPa(g) via the valve exhaust", f"{t_rel:.3f}", "s",
    f"R10 ≤ 0.5 s: {'PASS' if t_rel <= 0.5 else 'FAIL'} (tube drop ignored: see next row)")
m_peak = orifice(P_ATM, P_SUP, D_VENT, CD_VENT)
dp_tube = np.sqrt(P_ATM ** 2 + m_peak * 256 * MU * L_TUBE * RAIR * T / (np.pi * (D_TUBE * 1e-3) ** 4)) - P_ATM
row("tube pressure drop at the peak vent flow", f"{dp_tube / 1e3:.1f}", "kPa", "small vs 70 kPa -> exhaust orifice dominates")
t_rel_res = transient(P_SUP, P_ATM - 100, lambda p: orifice(P_ATM, p, D_RES, CD_RES), rising=True)
row("same if venting went back through the Ø0.3 restrictor", f"{t_rel_res:.2f}", "s", "-> restrictor on the pump side of V1, not between V1 and the chuck")
w_force = m_wafer * 1e-3 * g
row("residual 0.1 kPa x groove area vs wafer weight", f"{100 * A_groove * 1e-6 * 1e3:.0f} / {w_force * 1e3:.0f}", "mN", "release threshold used above")

# ---------------------------------------------------------------- E
h("E. Kinematic seat: preload, contact stress, slip, lift-off (R06)")
P_MAG = 8.0   # N, owner decision 2026-12-13 (PR #15 Q6): raised from the PRS-FST 4 N assumption; Ø10x3 N52 to the steel disc, gap set by shims and the pull measured (UNVERIFIED that the gap needed is ≥ 0.1 mm)
W = (m_chuck + m_wafer) * 1e-3 * g
F_tot = W + P_MAG
Fn = F_tot / (6 * np.cos(45 * D2R))
Rx = 1 / (1 / R_BALL + 1 / R_PIN)
Req = np.sqrt(Rx * R_BALL)
Es = 1 / (2 * (1 - NU_ST ** 2) / E_ST)
a = (3 * Fn * Req / (4 * Es)) ** (1 / 3)
p0 = 3 * Fn / (2 * np.pi * a ** 2)
delta = a ** 2 / Req
row("preload: magnet + chuck + wafer weight", f"{F_tot:.2f}", "N", f"weight {W:.2f} N")
row("normal force per contact (6 contacts at 45°)", f"{Fn:.3f}", "N")
row("Hertz peak pressure, 52100 ball on hardened pin", f"{p0:.0f}", "MPa", "allow ~2500 MPa static (hardened steel)")
row("Hertz approach per contact", f"{delta * 1e3:.3f}", "µm")
mu = 0.15
F_lat = F_tot * (np.tan(45 * D2R) - mu) / (1 + mu * np.tan(45 * D2R))
row("lateral force to start sliding up a vee (µ 0.15)", f"{F_lat:.2f}", "N", f"vs 0.2 N tool load: margin {F_lat / 0.2:.0f}x")
row("vacuum spiral force at 6 mm stroke (PRS-FST R09)", "0.042", "N", f"vs lift-off {F_tot:.2f} N")
row("re-seat repeatability", "≪ 1", "µm", "three-groove coupling, Slocum, Prec. Eng. 14(2) 1992; R06 asks ≤ 5 µm (test)")

# ---------------------------------------------------------------- F
h("F. Stiffness at the field (R09 ≤ 0.125 µm vertical, ≤ 0.05 µm lateral per 100 mN)")
# (1) contact compliance: 6 Hertz contacts, stiffness k_n = dF/dδ = 1.5 Fn / δ
k_n = 1.5 * Fn / (delta)   # N/mm
contacts = []
for az in (90, 210, 330):
    c, s = np.cos(az * D2R), np.sin(az * D2R)
    radial = np.array([c, s, 0.0])
    tang = np.array([-s, c, 0.0])
    ctr = 20 * radial + np.array([0, 0, BALL_CZ])
    for sgn in (-1, 1):
        n = (-sgn * np.sin(45 * D2R)) * tang + np.cos(45 * D2R) * np.array([0, 0, 1.0])   # force on the chuck from the ball
        pos = ctr + R_BALL * (sgn * np.sin(45 * D2R) * tang + np.cos(45 * D2R) * np.array([0, 0, 1.0]))
        contacts.append((pos, n))
K = np.zeros((6, 6))
for pos, n in contacts:
    J = np.concatenate([n, np.cross(pos, n)])
    K += k_n * np.outer(J, J)


def disp_at(point, force):
    wrench = np.concatenate([force, np.cross(point, force)])
    x = np.linalg.solve(K, wrench)
    return x[:3] + np.cross(x[3:], point)


worst_v = worst_l = 0.0
for az in np.arange(0, 360, 5):
    p = np.array([35.4 * np.cos(az * D2R), 35.4 * np.sin(az * D2R), STACK])
    worst_v = max(worst_v, abs(disp_at(p, np.array([0, 0, -0.1]))[2]))
    for faz in (0, 90):
        f = 0.1 * np.array([np.cos(faz * D2R), np.sin(faz * D2R), 0])
        d = disp_at(p, f)
        worst_l = max(worst_l, np.hypot(d[0], d[1]))
row("contact normal stiffness k_n", f"{k_n:.0f}", "N/mm")
row("seat: worst vertical at field corner r 35.4, 100 mN down", f"{worst_v * 1e3:.4f}", "µm")
row("seat: worst lateral at the wafer top, 100 mN in-plane", f"{worst_l * 1e3:.4f}", "µm", "includes tilt about the contact plane")
# (2) body bending: conservative strip cantilever from the vee (r 20) to r 35.4, top plate only (ribs/rim ignored)
t_p, b_eff, L = 3.0, 20.0, 15.4
I = b_eff * t_p ** 3 / 12
w_body = 0.1 * L ** 3 / (3 * E_AL * I)
row("body: top-plate strip cantilever r 20 -> 35.4 (lower-bound stiffness)", f"{w_body * 1e3:.4f}", "µm")
row("total vertical (seat + body)", f"{(worst_v + w_body) * 1e3:.3f}", "µm", f"R09 ≤ 0.125: {'PASS' if worst_v + w_body <= 0.125e-3 else 'FAIL'}")
row("total lateral", f"{worst_l * 1e3:.4f}", "µm", f"R09 ≤ 0.05: {'PASS' if worst_l <= 0.05e-3 else 'FAIL'}")
# Nozzle placement force (PRS-T4N-R03 up to 1.0 N) scales linearly
for F_mag in (4.0, 8.0):
    k_scaled = k_n * ((F_mag + W) / F_tot) ** (1 / 3)
    row(f"lateral with magnet preload {F_mag:.0f} N (k_n ∝ F^1/3)", f"{worst_l * k_n / k_scaled * 1e3:.4f}", "µm", "8 N = baseline (owner decision); 4 N = PRS-FST's original figure")
row("at 1.0 N placement force (PRS-T4N-R03), vertical", f"{(worst_v + w_body) * 10 * 1e3:.2f}", "µm", "absorbed by the 3-5 mm nozzle compliance")

# ---------------------------------------------------------------- G
h("G. Thermal (R12)")
row("fixed point", "axis", "", "intersection of the 3 radial vee axes (Maxwell coupling)")
row("radial growth at the field corner r 35.4 per K", f"{ALPHA_AL * 35.4 * 1e3:.2f}", "µm/K", "symmetric about the axis; Si 2.6e-6 -> wafer slips or follows, SW-VIS re-registers")
row("lateral motion at the field centre per K", "0", "µm/K", "by symmetry")
row("vertical growth, contact plane -> wafer top per K", f"{ALPHA_AL * (STACK - z_contact) * 1e3:.2f}", "µm/K", "autofocus (PRS-OPT-R05)")
row("SYS-013 band ±0.5 °C -> field corner", f"±{ALPHA_AL * 35.4 * 0.5 * 1e3:.2f}", "µm", "within SYS-006 ±5 µm only with fiducial re-registration")

# ---------------------------------------------------------------- H
h("H. Edge cage: location band and capture (R03, R08)")
loc_az = np.array([55.0, 125.0, 225.6, 314.4])
U0, CH, LAND = 50.3, 3.0, 0.6
gaps = np.diff(np.concatenate([loc_az, [loc_az[0] + 360]]))
row("angular gaps between locators", ", ".join(f"{x:.1f}" for x in gaps), "deg", "all < 180° -> the wafer is caged")
for d_w, tag in ((100.0, "nominal"), (99.5, "min (SEMI M1 100 ± 0.5, UNVERIFIED)"), (100.5, "max")):
    c = U0 - d_w / 2
    worst = 0
    for th in np.arange(0, 360, 0.5):
        e = np.array([np.cos(th * D2R), np.sin(th * D2R)])
        proj = np.array([np.dot(e, [np.cos(a * D2R), np.sin(a * D2R)]) for a in loc_az])
        worst = max(worst, min(c / p for p in proj if p > 1e-9))
    row(f"location band, wafer Ø{d_w} ({tag})", f"{worst:.2f}", "mm", f"radial clearance {c:.2f} mm")
cap = (U0 + CH) - 50.25
row("capture: wafer edge may land up to r (chamfer top edge)", f"{U0 + CH:.1f}", "mm")
row("capture range for the largest wafer (Ø100.5)", f"{cap:.2f}", "mm", f"R03 ±1.5: {'PASS' if cap >= 1.5 else 'FAIL'}")
row("chamfer slope 45°: slides if µ < tan 45° = 1", "PEEK/Si µ ≈ 0.3", "", "PEEK on steel/Si 0.2-0.4 (Victrex data), ASSUMED")
row("locator top above the wafer top (R13 ≤ 3.5)", f"{LAND + CH - WAFER_T:.3f}", "mm")
row("paddle footprint clearance (CAD)", "0 mm3 overlap", "", "chk_cad_output.txt, ±1.5 mm paddle error included")

# ---------------------------------------------------------------- I
h("I. Fiducial reach and rotation resolution (R05)")
coarse, fine = 25.0, 3.0   # ±25 mm coarse (50 mm stroke, PRS-CXY-R01), ±3 mm fine (PRS-FST-R01)
row("chuck point reachable by the camera, coarse only (diagonal)", f"{coarse * np.sqrt(2):.1f}", "mm", "radius on the diagonal")
row("same with full fine-stage deflection", f"{(coarse + fine) * np.sqrt(2):.1f}", "mm", "the Ø80 rim (r 37-40) is reachable only here, on the diagonals")
row("along X or Y (coarse / coarse+fine)", f"{coarse:.0f} / {coarse + fine:.0f}", "mm")
fid = np.array([23.3, 23.3])
row("fiducials at (±23.3, ±23.3), r", f"{np.hypot(*fid):.2f}", "mm", "inside ±25 with 1.7 mm margin, on the r 28.8-35.2 land")
sep = 2 * np.hypot(*fid)
row("fiducial separation", f"{sep:.1f}", "mm")
row("rotation noise from 20 nm tracking (PRS-OPT-R07)", f"{np.sqrt(2) * 20e-6 / sep * 1e6:.2f}", "µrad", "vs 50 µrad (PRS-OPT-R06)")

# ---------------------------------------------------------------- J
h("J. Flat position vs flat length (R03, Q3)")
for L in (30.0, 32.5, 35.0):
    row(f"flat length {L} mm -> flat to centre", f"{np.sqrt(50 ** 2 - (L / 2) ** 2):.2f}", "mm", "SEMI M1 range 30-35 UNVERIFIED (paywalled)")
row("fixed flat fence: wafer centre uncertainty from the flat alone", f"{np.sqrt(50 ** 2 - 15 ** 2) - np.sqrt(50 ** 2 - 17.5 ** 2):.2f}", "mm", "and no force pushes the flat onto a fence")
L_flat = 32.5
row("flat half-angle (32.5 / 35 mm)", f"{np.degrees(np.arcsin(L_flat / 2 / 50)):.1f} / {np.degrees(np.arcsin(17.5 / 50)):.1f}", "deg",
    "nearest +Y locator at 35° from +Y minus half-width 3.4° -> 31.6°: flat never meets a locator")

# ---------------------------------------------------------------- K
h("K. Lapping and engraving (R01, R05)")
row("lapping stock removal planned", "≤ 10", "µm", "9 µm then 3 µm film on float glass, ASSUMED process (04-build)")
row("engraving depth / line width (30° V-bit, 0.1 mm tip)", f"50 / {0.1 + 2 * 0.05 * np.tan(15 * D2R):.3f}", "µm / mm", "survives the lap; ≈ 370 px wide at 0.345 µm/px")
row("cross arms ±1 mm vs FOV 0.85 x 0.7 mm", "centre in view", "", "both arms cross the frame; edges give sub-pixel lines")
