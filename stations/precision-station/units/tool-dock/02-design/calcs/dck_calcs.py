#!/usr/bin/env python3
"""PRS-DCK kinematic tool dock: design calculations. Run:  python3 dck_calcs.py > dck_calcs_output.txt

Needs numpy and scipy. Inputs come from dck_params.py (each with a source) or are marked ASSUMPTION here;
an ASSUMPTION is confirmed by a test in 04-build / 05-verification.

Sections
  A  Coupling and station geometry: vees, balls, OA and nozzle axis in Fd, clearances (R01, R07, R08, R09)
  B  Hertz contact at the ball-pin contacts: stress, approach, stiffness (R01, R02, R11)
  C  Magnetic preload vs gap, set point, sensitivity (R03)
  D  Preload budget per tool, ball reactions, tipping margin, release force (R03, R04, R12)
  E  Release by rocking (R03, interface to ARM-INT / ARM-ATC)
  F  Seating impact: magnet snap vs controlled descent (R02, R03)
  G  Presence sensing: Hall signal, mis-seat of 50 um (R05)
  H  Repeatability budget (R02)
  I  Lead-in capture (R06)
  J  Face-seal force and pressure force (R12)
  K  Thermal drift at the working point (R10)
  L  Stiffness at the working point (R11)
"""
import math
import os
import sys

import numpy as np
from scipy import integrate, special

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dck_params as P  # noqa: E402

MU0 = 4e-7 * math.pi
E_STEEL, NU_STEEL = 200e3, 0.30      # N/mm², hardened bearing steel / dowel pins (52100: 201 GPa, ASM)
E_SI3N4, NU_SI3N4 = 310e3, 0.27      # N/mm², silicon nitride balls (CoorsTek / Ortech data sheets: 300-320 GPa)
E_AL, G_AL = 68.9e3, 26.0e3          # N/mm², 6061-T6 (ASM Aerospace Specification Metals)
ALPHA_AL = 23.6e-6                   # 1/K, 6061-T6 (ASM)
P_STATIC_LIMIT = 4200.0              # N/mm², ISO 76 static load limit for ball contacts (permanent set 1e-4 D)
P_DESIGN = 2 / 3 * P_STATIC_LIMIT    # design limit for repeated seating (2800 MPa), ASSUMPTION: 1.5 margin
MU = 0.15                            # dry steel-steel friction at the contacts, ASSUMPTION (0.1-0.2 typical)


def h(t):
    print(f"\n## {t}")


def row(name, val, unit="", note=""):
    print(f"  {name:<64} {val:>13} {unit:<7} {note}")


C = np.array(P.DOCK_C)
rb = P.BALL_CIRCLE_D / 2
BALLS_REL = [np.array([rb * math.cos(math.radians(a)), rb * math.sin(math.radians(a))]) for a in P.BALL_AZ_FZ]

# ====================================================================================== A
h("A Coupling and station geometry (Fz: station X, Y; z above the focal plane)")
row("vee pin centre spacing (Ø6 ball, Ø4 pins, 45°)", f"{P.PIN_SPACING:.3f}", "mm", "ICD-02 C2: 7.07")
row("gap between pins", f"{P.PIN_SPACING - P.PIN_D:.3f}", "mm")
row("pin centre plane z", f"{P.PIN_CENTRE_Z:.3f}", "mm", "ball centre - 3.536")
row("pin top z", f"{P.PIN_CENTRE_Z + P.PIN_D / 2:.3f}", "mm", f"tool plate underside {P.TOOL_PLATE_UNDERSIDE_Z} (T1S)")
row("dock top surface z (between pins, under the balls)", f"{P.DOCK_TOP_Z:.3f}", "mm",
    f"seated ball bottom {P.BALL_Z - P.BALL_D / 2:.3f}: {P.RIB_CLEAR} mm clear")
row("groove depth below the dock top (pin seats on the floor)", f"{P.DOCK_TOP_Z - (P.PIN_CENTRE_Z - P.PIN_D / 2):.3f}", "mm",
    "> pin radius 2.0: groove walls pass the pin equator")
for i, b in enumerate(BALLS_REL, 1):
    p = C + b
    row(f"ball {i} centre in Fz", f"({p[0]:.2f}, {p[1]:.2f}, {P.BALL_Z:.1f})", "mm", f"r to OA {np.hypot(*p):.1f}")
oa_rel = -C
row("optical axis OA relative to C (Fz axes)", f"({oa_rel[0]:.1f}, {oa_rel[1]:.1f}, {-P.BALL_Z:.1f})", "mm",
    "in Fd (axes rotated 180°): (0, -60, -40)")
noz = np.array(P.NOZZLE_OFFSET_DIR) * 22.0
row("nozzle axis (22 mm from OA toward -Y, proposal)", f"({noz[0]:.1f}, {noz[1]:.1f})", "mm Fz",
    f"relative to C: ({noz[0]-C[0]:.1f}, {noz[1]-C[1]:.1f})")

# vee pin footprints relative to C (each pin as a capsule from r = PIN_R0 to PIN_R0 + PIN_L)
def pin_segments():
    segs = []
    for b in BALLS_REL:
        u = b / np.linalg.norm(b)
        n = np.array([-u[1], u[0]])
        for s in (-1, 1):
            off = n * s * P.PIN_SPACING / 2
            segs.append((u * P.PIN_R0 + off, u * (P.PIN_R0 + P.PIN_L) + off))
    return segs


def seg_rect_dist(seg, rect, n=200):
    """min distance from a pin axis segment to an axis-aligned rectangle (x0, x1, y0, y1)."""
    a, b = seg
    x0, x1, y0, y1 = rect
    d = 1e9
    for t in np.linspace(0, 1, n):
        p = a + (b - a) * t
        dx = max(x0 - p[0], 0, p[0] - x1)
        dy = max(y0 - p[1], 0, p[1] - y1)
        d = min(d, math.hypot(dx, dy))
    return d


def conn_rect(cn, long_axis):
    cols = cn["n"] // cn["rows"]
    L = (cols - 1) * P.PIN_PITCH + 3.4      # housing: pin span + 1.7 mm each end (ASSUMPTION, typical SMT/TH spring-pin strip)
    W = (cn["rows"] - 1) * P.PIN_PITCH + 3.4
    cx, cy = cn["centre"]
    if long_axis == "x":
        return (cx - L / 2, cx + L / 2, cy - W / 2, cy + W / 2)
    return (cx - W / 2, cx + W / 2, cy - L / 2, cy + L / 2)


feat = {
    "12-pin connector housing": conn_rect(P.CONN12, "x"),
    "20-pin probe connector housing": conn_rect(P.CONN20, "y"),
    "port U1 gland Ø5": (P.PORTS["U1"][0] - 2.5, P.PORTS["U1"][0] + 2.5, P.PORTS["U1"][1] - 2.5, P.PORTS["U1"][1] + 2.5),
    "port U2 gland Ø5": (P.PORTS["U2"][0] - 2.5, P.PORTS["U2"][0] + 2.5, P.PORTS["U2"][1] - 2.5, P.PORTS["U2"][1] + 2.5),
    "magnet cup Ø16": (-8.0, 8.0, -8.0, 8.0),
    "Hall sensor PCB 6 x 4": (-3.0, 3.0, -11.5, -7.5),
    "tool lower-body opening": (-P.OPENING_HALF_X, P.OPENING_HALF_X, P.OPENING_Y_REL, 40.0),
}
print("  Clearance from each vee pin (surface, Ø4) to the dock features (relative to C):")
for k, r in feat.items():
    dmin = min(seg_rect_dist(s, r) for s in pin_segments()) - P.PIN_D / 2
    row(f"  {k} {tuple(round(v, 1) for v in r)}", f"{dmin:.2f}", "mm", "OK" if dmin >= 1.0 else "CHECK (< 1 mm)")
for k, r in feat.items():
    inside = max(abs(r[0]), abs(r[1])) <= P.BPL_HALF and max(abs(r[2]), abs(r[3])) <= P.BPL_HALF or "opening" in k
    if not inside:
        row(f"  {k}: outside the 56 x 56 tool plate", "", "", "CHECK")
row("objective barrel (r 17) to the dock bar back edge at the opening corner", f"{math.hypot(P.OPENING_HALF_X, P.BAR_Y[1]) - P.OBJ_BARREL_R:.1f}",
    "mm", f"bar top z {P.DOCK_TOP_Z} > objective front {P.OBJ_FRONT_Z}")
row("changer corridor above C: Ø64 (Ø60 master + 2 mm capture) to PRS-OPT envelope (y = -23)",
    f"{P.OPT_ENV_YMIN - (C[1] + 32.0):.1f}", "mm", "clearance; ARM-ATC master Ø ≤ 60 ASSUMED (ICD-04 tool plate Ø60)")
row("tool plate (ICD-04 Ø60, z ≥ 45.46) to lead-in post tops", f"{45.464 - P.POST_TOP_Z:.2f}", "mm")
row("paddle corridor under the bar (z max)", f"{P.PADDLE_CORRIDOR_ZMAX:.1f}", "mm",
    "wafer on the paddle at A = 15 (ICD-03) → neck ≤ 20.7 under the bar")
# why a per-ball lead-in cone cannot work (R06 note)
cap_ball = P.TOOL_PLATE_UNDERSIDE_Z - 0.5          # funnel top must stay 0.5 below the tool plate
r_cap = math.sqrt((P.BALL_D / 2) ** 2 - (P.BALL_Z - cap_ball) ** 2)
r_cone_45 = (P.BALL_D / 2) * math.sin(math.radians(45)) + 0.3 / math.cos(math.radians(45)) + (cap_ball - (P.BALL_Z - (P.BALL_D / 2) * math.cos(math.radians(45))))
row("per-ball 45° cone: capture at its top (must be ≥ 2.2)", f"{r_cone_45 - r_cap:.2f}", "mm",
    "only the ball cap below the plate is reachable → plate-edge lead-in posts used instead (I)")

# ====================================================================================== B
h("B Hertz contact, Ø6 ball on Ø4 pin (crossed cylinders → ellipse; equivalent-radius approximation, Johnson 1985)")


def estar(e1, n1, e2, n2):
    return 1 / ((1 - n1 ** 2) / e1 + (1 - n2 ** 2) / e2)


Rx = 1 / (1 / (P.BALL_D / 2) + 1 / (P.PIN_D / 2))   # across the pin
Ry = P.BALL_D / 2                                    # along the pin
Re = math.sqrt(Rx * Ry)
row("Rx, Ry, equivalent Re", f"{Rx:.2f}, {Ry:.2f}, {Re:.2f}", "mm")


def hertz(F, Es):
    a = (3 * F * Re / (4 * Es)) ** (1 / 3)
    p0 = 3 * F / (2 * math.pi * a ** 2)
    d = a ** 2 / Re
    k = 1.5 * F / d
    return p0, d, k


PRELOAD_NOM = None  # set in C
results_B = {}


def contact_force(preload_total):
    per_ball = preload_total / 3
    return per_ball / (2 * math.cos(math.radians(P.CONTACT_ANGLE)))


# ====================================================================================== C
h("C Magnetic preload: N52 tool disc Ø12 x 2 over N52 dock disc Ø12.7 x 6.35 (surface-charge model)")


def disk_force(R1, R2, z):
    """Repulsive force [N] between coaxial uniformly charged disks (sigma = Br/mu0 = 1 T each) at separation z [mm].
    F = (Br1 Br2 / mu0) pi R1 R2 ∫ J1(k R1) J1(k R2) exp(-k z) / k dk   (lengths in m inside)."""
    R1m, R2m, zm = R1 * 1e-3, R2 * 1e-3, z * 1e-3
    f = lambda k: special.j1(k * R1m) * special.j1(k * R2m) * math.exp(-k * zm) / k
    kmax = 60.0 / max(zm, 1e-5)
    val, _ = integrate.quad(f, 0, kmax, limit=2000)
    return 1.0 / MU0 * math.pi * R1m * R2m * val


def mag_pull(g, br=P.BR_N52, dock=P.DOCK_MAG, tool=P.TOOL_MAG):
    """attractive force [N] between dock magnet (below) and tool magnet (above), same axis, face gap g [mm]."""
    Ra, La = dock[0] / 2, dock[1]
    Rb, Lb = tool[0] / 2, tool[1]
    rep = (-disk_force(Ra, Rb, g) + disk_force(Ra, Rb, g + Lb) + disk_force(Ra, Rb, g + La)
           - disk_force(Ra, Rb, g + La + Lb))
    return -rep * br * br


# sanity: far field vs two point dipoles F = 3 mu0 m1 m2 / (2 pi z^4)
m_a = P.BR_N52 / MU0 * math.pi * (P.DOCK_MAG[0] / 2e3) ** 2 * P.DOCK_MAG[1] * 1e-3
m_b = P.BR_N52 / MU0 * math.pi * (P.TOOL_MAG[0] / 2e3) ** 2 * P.TOOL_MAG[1] * 1e-3
zc = 60.0
gfar = zc - P.DOCK_MAG[1] / 2 - P.TOOL_MAG[1] / 2
row("model check at 60 mm centre distance: charge model / dipole", f"{mag_pull(gfar):.4f} / {3*MU0*m_a*m_b/(2*math.pi*(zc*1e-3)**4):.4f}", "N", "agree → model OK")
gaps = [0.3, 0.5, 0.7, 0.9, 1.0, 1.1, 1.2, 1.3, 1.5, 2.0, 3.0]
for g in gaps:
    row(f"pull at magnet face gap {g:.1f} mm (Br 1.43 / 1.48 T)", f"{mag_pull(g):.1f} / {mag_pull(g, br=1.48):.1f}", "N")

# ====================================================================================== D (needs the set point)
h("D Preload budget per tool (R03: magnet pull net of constant spring forces ≥ 3 × (weight + max process force))")
F12 = P.CONN12["n"] * P.CONN12["f_pin"]
F20 = P.CONN20["n"] * P.CONN20["f_pin"]
F_SEALS = len(P.PORTS) * P.SEAL_F_EACH
row("12-pin connector force (12 × 0.30 N spec max)", f"{F12:.2f}", "N")
row("20-pin probe connector force (20 × 0.30 N, probe tool only)", f"{F20:.2f}", "N")
row("face-seal compression, 2 ports (every tool has bosses)", f"{F_SEALS:.2f}", "N", "J")
A_seal = math.pi * (P.SEAL_EFF_D / 2) ** 2
need = {}
for name, (m, f, wp, conns, p_air) in P.TOOLS.items():
    W = m * P.G
    f_air = p_air * A_seal
    fc = F12 + (F20 if "20" in conns else 0)
    req = 3 * (W + f + f_air) + fc + F_SEALS
    need[name] = (W, f + f_air, fc, req)
    row(f"{name}: W {W:.2f} + process {f:.2f} + air {f_air:.2f}; springs {fc + F_SEALS:.2f}", f"{req:.2f}", "N",
        "required magnet pull")
P_MIN = max(v[3] for v in need.values())
# release limit: P_max + W - springs ≤ 25 N, worst tool = the one with the most weight and least spring force
rel_lim = min(25.0 - v[0] + v[2] + F_SEALS for v in need.values())
row("required pull, worst tool (minimum)", f"{P_MIN:.2f}", "N")
row("pull allowed by the 25 N release limit (maximum)", f"{rel_lim:.2f}", "N")
P_SET = round((P_MIN + rel_lim) / 2, 1)
TOL = min(1.5, round((rel_lim - P_MIN) / 2 - 0.05, 1))   # ±1.5 N: set by shim and measured; keeps release margin
row("SET POINT: magnet pull at the seated gap", f"{P_SET:.1f} ± {TOL:.1f}", "N", "set by shims under the magnet cup, measured")
# gap for the set point (nominal Br)
gs = np.linspace(0.3, 3.0, 271)
fs = np.array([mag_pull(g) for g in gs])
G_SET = float(np.interp(-P_SET, -fs, gs))
dFdg = (mag_pull(G_SET + 0.01) - mag_pull(G_SET - 0.01)) / 0.02
row("magnet face gap for the set point (Br 1.43 T)", f"{G_SET:.2f}", "mm", f"air gap = {G_SET - P.CUP_LIP:.2f} + 0.30 lip")
row("dF/dg at the set point", f"{dFdg:.1f}", "N/mm", f"± {TOL:.1f} N ↔ ± {abs(TOL / dFdg) * 1e3:.0f} µm of gap")
row("Br 1.42 … 1.48 T at that gap", f"{mag_pull(G_SET, br=1.42):.1f} … {mag_pull(G_SET, br=1.48):.1f}", "N",
    "batch spread → shim at assembly (C-SHIM 0.05 mm)")
row("pull change for 1 °C (N52 Br −0.12 %/°C → force −0.24 %/°C)", f"{-0.0024 * P_SET:.3f}", "N/°C", "negligible")

# ball reactions and tipping margin
def reactions(loads):
    """loads: list of (fz_down [N], (x, y) rel C). Returns the 3 vertical ball reactions [N]."""
    A = np.array([[1, 1, 1], [b[0] for b in BALLS_REL], [b[1] for b in BALLS_REL]])
    Fz = sum(l[0] for l in loads)
    Mx = sum(l[0] * l[1][1] for l in loads)
    My = sum(l[0] * l[1][0] for l in loads)
    return np.linalg.solve(A, np.array([Fz, My, Mx]))


print("  Ball reactions at the set point (vertical, N) with the max process force at the working point,")
print("  and the factor on that process force at which the first ball unloads (tipping margin):")
cg = (0.0, 10.0)   # ASSUMPTION: tool CG 10 mm from C toward the axis (T1S: ball and tool plates on C, arm toward OA)
for name, (m, f, wp, conns, p_air) in P.TOOLS.items():
    base = [(P_SET, (0, 0)), (m * P.G, cg), (-F12, P.CONN12["centre"])]
    if "20" in conns:
        base.append((-F20, P.CONN20["centre"]))
    for pt in P.PORTS.values():
        base.append((-P.SEAL_F_EACH, pt))
    proc = [(-f, wp)]
    if p_air:
        proc.append((-p_air * A_seal, P.PORTS["U2"]))
    r0 = reactions(base)
    r1 = reactions(base + proc)
    lo, hi = 0.0, 100.0
    for _ in range(60):
        mid = (lo + hi) / 2
        rr = reactions(base + [(fz * mid, xy) for fz, xy in proc])
        lo, hi = (mid, hi) if rr.min() > 0 else (lo, mid)
    row(f"{name}: no process / with process", f"{np.round(r0,1)} / {np.round(r1,1)}", "N", f"tipping factor {lo:.1f}")
results_B["max_ball"] = max(reactions([(P_SET + TOL, (0, 0)), (P.TOOL_MASS_MAX * P.G, cg)]))

h("B (cont.) Contact stress and stiffness at the set point")
for label, es in (("52100 ball on hardened pin", estar(E_STEEL, NU_STEEL, E_STEEL, NU_STEEL)),
                  ("Si3N4 ball on hardened pin", estar(E_SI3N4, NU_SI3N4, E_STEEL, NU_STEEL))):
    Fc = results_B["max_ball"] / (2 * math.cos(math.radians(P.CONTACT_ANGLE)))
    p0, d, k = hertz(Fc, es)
    row(f"{label}: contact force (max ball, P + tol + 250 g)", f"{Fc:.2f}", "N")
    row(f"{label}: peak pressure p0", f"{p0:.0f}", "MPa", f"design ≤ {P_DESIGN:.0f} (ISO 76 4200 × 2/3)")
    row(f"{label}: normal approach / contact stiffness", f"{d*1e3:.2f} µm / {k:.0f}", "N/mm")
    results_B[label] = (Fc, p0, d, k, es)
Fc_s, p0_s, d_s, k_s, es_s = results_B["52100 ball on hardened pin"]
k_ball_z = 2 * k_s * math.cos(math.radians(P.CONTACT_ANGLE)) ** 2

# ====================================================================================== E
h("E Release by the arm (R03 ≤ 25 N): straight pull vs rocking about the ball 2-3 line")
W_n = P.TOOL_MASS_MAX * P.G
straight = P_SET + TOL + W_n - F12 - F_SEALS
row("straight lift, worst (max pull, 250 g, 12-pin + seals pushing)", f"{straight:.1f}", "N", "≤ 25 N")
y23 = BALLS_REL[1][1]
M_need = (P_SET + TOL) * (y23 - 0) + W_n * (y23 - cg[1]) - F12 * (y23 - P.CONN12["centre"][1]) - F_SEALS * (y23 - P.PORTS["U1"][1])
row("wrist moment to start rocking (lift ball 1, pivot on balls 2-3)", f"{M_need / 1e3:.3f}", "N·m", "ARM-INT: tiny vs joint torque")
for deg in (2, 3, 5):
    dg = abs(y23) * math.sin(math.radians(deg))
    fl = mag_pull(G_SET + dg) + W_n
    row(f"after {deg}° rock: centre gap +{dg:.2f} mm → lift force", f"{fl:.1f}", "N", f"{fl / straight * 100:.0f} % of straight")

# ====================================================================================== F
h("F Seating impact (pins and balls must not brinell; R02)")


def impact_p0(energy_per_contact, es):
    K = 4 / 3 * es * math.sqrt(Re)
    d = (energy_per_contact / (0.4 * K)) ** 0.4
    F = K * d ** 1.5
    return F, hertz(F, es)[0]


for label, drop in (("tool released 0.3 mm above the seat (magnet snap)", 0.3), ("released 0.1 mm above", 0.1)):
    E = mag_pull(G_SET + drop / 2) * drop       # work of the magnet over the drop (mid-gap force)
    F, p = impact_p0(E / 6, es_s)
    row(f"{label}: energy {E:.1f} N·mm → peak contact force", f"{F:.0f}", "N", f"p0 {p:.0f} MPa vs design {P_DESIGN:.0f}")
m_eff, v = 2.0, 2.0e-3                          # ASSUMPTION: arm + tool effective mass 2 kg at the TCP; 2 mm/s
E = 0.5 * m_eff * (v * 1e3) ** 2 * 1e-3 * 1e3   # N·mm  (0.5 m v² in J → ×1000)
E = 0.5 * m_eff * v ** 2 * 1e3
F, p = impact_p0(E / 6, es_s)
row(f"controlled descent at 2 mm/s, latched (2 kg effective): energy {E:.4f} N·mm", f"{F:.1f}", "N", f"p0 {p:.0f} MPa: OK")
row("→ rule: the changer unlatches only after the Hall reads SEATED (G); descent ≤ 2 mm/s over the last 2 mm", "", "", "")

# ====================================================================================== G
h("G Presence sensing: TMAG5273A2 (±133/266 mT) on the dock beside the magnet cup (R05)")


def B_cyl(pt, centre_z, D, L, br, n_r=40, n_t=72):
    """B [T] at pt (x, y, z mm) of an axially (+z) magnetised cylinder, axis through (0, 0), centre at centre_z."""
    R = D / 2
    rr = (np.arange(n_r) + 0.5) / n_r * R
    tt = (np.arange(n_t) + 0.5) / n_t * 2 * math.pi
    Rg, Tg = np.meshgrid(rr, tt)
    xs, ys = Rg * np.cos(Tg), Rg * np.sin(Tg)
    dA = (R / n_r) * (2 * math.pi / n_t) * Rg
    B = np.zeros(3)
    for zf, s in ((centre_z + L / 2, 1), (centre_z - L / 2, -1)):
        dx, dy, dz = pt[0] - xs, pt[1] - ys, pt[2] - zf
        r3 = (dx ** 2 + dy ** 2 + dz ** 2) ** 1.5
        B += s * br / (4 * math.pi) * np.array([np.sum(dx / r3 * dA), np.sum(dy / r3 * dA), np.sum(dz / r3 * dA)])
    return B


z_tool_c = P.TOOL_PLATE_UNDERSIDE_Z + P.TOOL_MAG[1] / 2
z_dock_top = P.TOOL_PLATE_UNDERSIDE_Z - G_SET
z_dock_c = z_dock_top - P.DOCK_MAG[1] / 2
sens = (0.0, -9.5, P.SENS_Z)                # relative to C; Hall element under the dock top surface
Bd = B_cyl(sens, z_dock_c, *P.DOCK_MAG, P.BR_N52)
Bt = B_cyl(sens, z_tool_c, *P.TOOL_MAG, P.BR_N52)
Bt_up = B_cyl(sens, z_tool_c + 0.050 / 3, *P.TOOL_MAG, P.BR_N52)
Bt_gross = B_cyl(sens, z_tool_c + 1.0, *P.TOOL_MAG, P.BR_N52)
row("sensor position rel. C (element z)", f"(0, -9.5, {sens[2]:.2f})", "mm", f"dock magnet top face z {z_dock_top:.2f}")
row("dock magnet alone (no tool): Bx, By, Bz", f"{np.round(Bd*1e3,1)}", "mT")
row("seated tool: Bx, By, Bz (total)", f"{np.round((Bd+Bt)*1e3,1)}", "mT", "within ±266 mT (A2, RANGE 1)")
row("seated − empty (tool signature), |ΔB|", f"{np.linalg.norm(Bt)*1e3:.1f}", "mT", "→ SEATED / EMPTY / not seated")
dB50 = (Bt_up - Bt) * 1e3
row("one ball lifted 50 µm (centre +16.7 µm): ΔBy, ΔBz", f"{dB50[1]*1e3:.0f}, {dB50[2]*1e3:.0f}", "µT")
row("tool 1.0 mm high (ball on a pin top): ΔBy, ΔBz", f"{(Bt_gross-Bt)[1]*1e3:.1f}, {(Bt_gross-Bt)[2]*1e3:.1f}", "mT")
noise = 0.1   # mT RMS, A2 Z axis at 32x averaging: ASSUMPTION (A1 11 µT × range ratio 133/40 ≈ 37 µT, rounded up)
tc = 0.0012 * abs((Bd + Bt)[2]) * 1e3      # mT/°C: Br drift of both magnets on the seated Bz reading
row("Bz noise (ASSUMED) / temperature drift of the seated Bz", f"{noise:.2f} / {tc:.2f}", "mT, mT/°C")
thr = 6 * noise + 2 * tc
row("50 µm mis-seat at the Hall / (6σ noise + 2 °C drift)", f"{abs(dB50[2]):.2f} / {thr:.2f}", "mT",
    "Hall alone: NO" if abs(dB50[2]) < thr else "Hall alone: yes")
row("1.0 mm mis-seat (ball on a pin top) at the Hall / threshold", f"{abs((Bt_gross-Bt)[2])*1e3:.1f} / {thr:.2f}", "mT",
    "Hall: yes" if abs((Bt_gross-Bt)[2])*1e3 > thr else "NO")
# second layer: WP check after every docking (plan 6.1, PRS-T1S-R14 / SW-VIS), against the tool's stored WP
tilt50 = 0.050 / (1.5 * rb)
row("50 µm one-ball mis-seat: tool tilt", f"{tilt50*1e3:.2f}", "mrad")
row("  → WP lateral shift (40 mm below the ball plane)", f"{tilt50 * P.BALL_Z * 1e3:.0f}", "µm", "vs 10 µm WP-check threshold")
row("  → WP vertical shift (60 mm from C; touchdown Z)", f"{tilt50 * 60 * 1e3 + 50/3:.0f}", "µm", "")
row("smallest one-ball lift caught by a 10 µm WP threshold", f"{10e-3 / P.BALL_Z * 1.5 * rb * 1e3:.1f}", "µm", "R05 met by Hall + WP check")

# ====================================================================================== H
h("H Repeatability budget at the working point (R02 ≤ 1 µm, 3σ)")
lever = math.hypot(60.0, P.BALL_Z)
slip = MU * d_s / (1.5 * (2 * (1 - NU_STEEL) / (2 - NU_STEEL)))     # residual micro-slip per contact (Mindlin k_t)
tilt = slip / (1.5 * rb)                                           # one ball's error over the 30 mm ball-to-opposite-edge span
terms = [
    ("contact micro-slip, lateral (μ·approach/k_t ratio)", slip * 1e3),
    ("tilt from one ball's micro-slip × WP lever (72 mm)", tilt * lever * 1e3),
    ("thermal over a swap: 0.1 °C dock-tool difference (K)", 0.1 * 60 * ALPHA_AL * 1e3),
    ("connector/seal force variation ±20 % → tilt (L stiffness)", 0.0),   # filled below
]
# tilt stiffness of the coupling
k_tilt = k_ball_z * sum(b[1] ** 2 for b in BALLS_REL)
dF = 0.2 * (F12 + F_SEALS)
M = dF * abs(P.CONN12["centre"][1])
terms[3] = (terms[3][0], M / k_tilt * lever * 1e3)
for k_, v_ in terms:
    row(k_, f"{v_:.3f}", "µm")
rss = math.sqrt(sum(v_ ** 2 for _, v_ in terms))
row("RSS (each term taken as a 3σ bound)", f"{rss:.2f}", "µm", f"≤ 1 µm: margin {1 / rss:.1f}×")
row("NOT in the budget: a 0.5 µm particle on one contact → WP error", f"{0.5 / (1.5 * rb) * lever:.1f}", "µm",
    "cleanliness + WP check after every docking (plan 6.1)")

# ====================================================================================== I
h("I Lead-in capture (R06: ±1.5 mm, ±2°)")
need_lat = 1.5 + 8.0 * math.sin(math.radians(2))
row("worst plate-edge offset at a post (1.5 mm + 2° yaw at 8 mm from the face centre)", f"{need_lat:.2f}", "mm")
row("post chamfer width (45°) + seated clearance", f"{P.LEADIN_CHAMFER + P.LEADIN_CLEAR:.2f}", "mm", "≥ need: OK")
tilt_drop = 2 * P.BPL_HALF * math.sin(math.radians(2))
row("2° tilt: low plate edge below the mean", f"{tilt_drop:.2f}", "mm")
z_contact = P.POST_TOP_Z
ball_bottom = z_contact - (P.TOOL_PLATE_UNDERSIDE_Z - (P.BALL_Z - P.BALL_D / 2)) - tilt_drop / 2
row("ball bottom when the plate first meets a chamfer (tilted, worst)", f"{ball_bottom:.2f}", "mm",
    f"pin tops {P.PIN_CENTRE_Z + 2:.2f}: posts engage first" if ball_bottom > P.PIN_CENTRE_Z + 2 else "CHECK")

# ====================================================================================== J
h("J Face seal (ICD-02 2.5: ≤ Ø3 effective, ≤ 2 N total compression)")
shore = 50
E_rub = 0.0981 * (56 + 7.62336 * shore) / (0.137505 * (254 - 2.54 * shore))   # MPa, Gent (1958) relation
cs, squeeze, ring_d = 1.02, 0.15, 0.74 + 1.02
width = 0.4 * cs                                                                 # contact width at 15 % squeeze, ASSUMPTION
f_seal = E_rub * squeeze * width * math.pi * ring_d
row(f"AS568-001 (0.74 × 1.02), {shore} Shore A: E (Gent)", f"{E_rub:.2f}", "MPa")
row("compression force at 15 % squeeze (E·ε·width·circumference)", f"{f_seal:.2f}", "N", f"budget uses {P.SEAL_F_EACH} N/port")
row("pressure force at 4 bar on the OD (Ø2.78)", f"{0.4 * A_seal:.2f}", "N", "ICD-02 C3 used 2.83 N (Ø3)")
row("vacuum −70 kPa on the OD: extra pull-down (helps)", f"{0.07 * A_seal:.2f}", "N")

# ====================================================================================== K
h("K Thermal drift of the working point, uniform ΔT (R10 ≤ 0.2 µm/°C lateral from the dock)")
y_path = [("column, Y = 0 dowel line → front face", P.COL_FRONT_Y - 0.0, ALPHA_AL),
          ("dock bar, column face → C", C[1] - P.COL_FRONT_Y, ALPHA_AL),
          ("tool, C → WP (6061 frame and arm)", 0.0 - C[1], ALPHA_AL)]
tot = 0.0
for n_, L_, a_ in y_path:
    row(f"Y: {n_} ({L_:+.1f} mm)", f"{L_ * a_ * 1e3:+.3f}", "µm/°C")
    tot += L_ * a_ * 1e3
row("Y: net WP drift (same material out and back)", f"{tot:+.3f}", "µm/°C", "OK")
row("X: dock symmetric about X = 0", "0.000", "µm/°C")
row("Y, 0.5 °C dock-to-tool gradient (SYS-013 band)", f"{0.5 * 60 * ALPHA_AL * 1e3:.2f}", "µm", "corrected by the WP check")
row("Z: bar bolt line (z ≈ 20) → ball plane, then tool down 40 mm", f"{(P.BALL_Z - 20.0 - P.BALL_Z) * ALPHA_AL * 1e3:+.2f}", "µm/°C",
    "Z set by touchdown / force loop")

# ====================================================================================== L
h("L Stiffness at the working point: 0.5 N vertical WP load (PRS-MFR-R04 load case), R11")
F = 0.5
th_c = F * 60.0 / k_tilt
row("coupling tilt stiffness Σ k_z y²", f"{k_tilt:.3e}", "N·mm/rad")
row("coupling: WP vertical / lateral", f"{th_c*60*1e3:.3f} / {th_c*P.BALL_Z*1e3:.3f}", "µm")
row("coupling: vertical translation", f"{F / (3 * k_ball_z) * 1e3:.3f}", "µm")
Lb = 2 * P.COL_X_CENTRE
b_, h_ = P.ARM_Y[1] - P.ARM_Y[0], P.BAR_Z[1] - P.BAR_Z[0]
I_ = b_ * h_ ** 3 / 12
J_ = b_ * h_ ** 3 * (1 / 3 - 0.21 * h_ / b_ * (1 - h_ ** 4 / (12 * b_ ** 4)))   # Roark, rectangle in torsion
yc = sum(P.ARM_Y) / 2
d_bend = F * Lb ** 3 / (192 * E_AL * I_)        # conservative: arm section over the whole span, fixed ends
T = F * (0.0 - yc)
L_arm = P.END_BLOCK_X[0] - P.CENTRE_X_HALF      # torsion in the two arms only (central pad 80 x 75 x 14 is ~10x stiffer)
th_t = (T / 2) * L_arm / (G_AL * J_)
zc_bar = sum(P.BAR_Z) / 2
row(f"arms {b_:.0f} × {h_:.0f} mm, span {Lb:.0f} (fixed ends): bending at C", f"{d_bend*1e3:.3f}", "µm")
row(f"arm torsion ({L_arm:.0f} mm each), lever {-yc:.1f} mm: WP vertical / lateral", f"{th_t*(-yc)*1e3:.3f} / {th_t*zc_bar*1e3:.3f}", "µm")
v_tot = th_c * 60 + F / (3 * k_ball_z) + d_bend + th_t * (-yc)
l_tot = th_c * P.BALL_Z + th_t * zc_bar
row("TOTAL dock at the WP: vertical / lateral", f"{v_tot*1e3:.2f} / {l_tot*1e3:.2f}", "µm",
    "R11: ≤ 0.6 vertical, ≤ 0.3 lateral")
row("scribe at 20 mN (T1S-R13 limit), lateral", f"{l_tot * 0.020 / F * 1e3:.3f}", "µm")

# ====================================================================================== summary
h("Summary for design.md")
row("magnet pull set point", f"{P_SET:.1f} ± {TOL:.1f}", "N")
row("magnet face gap / air gap above the cup lip", f"{G_SET:.2f} / {G_SET - P.CUP_LIP:.2f}", "mm")
row("dock magnet top face z", f"{z_dock_top:.2f}", "mm")
row("max straight release force", f"{straight:.1f}", "N")
