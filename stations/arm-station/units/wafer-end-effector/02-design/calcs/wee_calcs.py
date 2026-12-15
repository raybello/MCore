#!/usr/bin/env python3
"""ARM-WEE design calculations. Every number comes from wee_params.py, the CAD report (../cad/cad_report.json, written
by cad/wee_cad.py) or a cited source. Sections are quoted in design.md as "calcs A ... P".

    python3 wee_calcs.py > wee_calcs_output.txt      # numpy only; < 5 s

  A  geometry against ICD-03 3.2 / 3.3 (from the CAD checks)
  B  wafer on the pads: contact band, stability, pad loads, the flat
  C  retention (R03): vacuum force, friction, factor on 1 g lateral; vacuum lost
  D  vacuum circuit: wafer / no-wafer discrimination, loss detection time (R03 <= 50 ms), release (vent) time
  E  strength: tines, root, tail, neck strut, plate screws, base screws; snag and fatigue
  F  stiffness (R05 tine sag <= 0.3 mm) and the first bending mode
  G  wafer sag, bow and the tine-to-wafer gap; contact pressure and sliding (R04 particles / scratches)
  H  cassette slot clearance (ICD-03 3.5)
  I  hot wafers: 115 C soft-bake pick, <= 60 C cure pick, paddle over the plate
  J  ESD / static
  K  mass and payload (ARM-INT-R08, ICD-02 2.3, B601-DM 1.5 kg)
  L  retreat lengths per station (tines leave the wafer)
  N  rack: hanging fork, centre of mass inside the vee triangle
  O  IEC/UL 61010-1 and safety margins
  P  cost against the allocation (AGENTS.md 4a)
"""
import json
import math
from pathlib import Path

import numpy as np

import wee_params as P

HERE = Path(__file__).resolve().parent
CAD = json.loads((HERE.parent / "cad" / "cad_report.json").read_text())
CK = CAD["checks"]
G = P.G
W_WAFER = P.WAFER_MASS_G * 1e-3 * G


def sec(t):
    print(f"\n{t}\n" + "-" * len(t))


def row(name, val, unit="", note=""):
    v = f"{val:10.4g}" if isinstance(val, (int, float, np.floating)) else f"{str(val):>10s}"
    print(f"  {name:68s} {v} {unit:8s} {note}")


def stadium_area(L, W):
    return (L - W) * W + math.pi * (W / 2) ** 2


print("ARM-WEE wafer fork: design calculations (wee_params.py, cad/cad_report.json)")

# ================================================================= A
sec("A  Geometry against ICD-03 3.2 / 3.3 (CAD checks, wee_cad.py)")
row("inner span between the tines", CK["inner_span"], "mm", "ICD-03 86.0 +0.2/-0")
row("tine thickness incl. pads (pad top - paddle bottom)", CK["thickness_incl_pads"], "mm", "R01 <= 3.0")
row("paddle metal thickness (4 mm stock faced both sides)", CK["paddle_metal_t"], "mm", "")
row("pad top above the paddle top", P.PAD_PROUD, "mm", "ICD-03 proposal 0.5")
row("tine tip y in Fp", CK["tine_tip_y"], "mm", "<= 30 assumed by CTS-SPN / CUR-HOT")
row("fork volume between the tines at y > -44 (root line)", CK["volume_between_tines_y_gt_-44_mm3"], "mm3", "ICD-03: 0")
row("highest fork point over the PRS dock footprint (Fp z)", CK["max_z_under_prs_dock_footprint_fp"], "mm",
    f"<= {CK['prs_dock_rule_fp_z_at_approach_A15']:.2f} at approach A 15 (H_w + 20.7)")
row("margin under the dock pad at approach (A = 15)",
    CK["prs_dock_rule_fp_z_at_approach_A15"] - CK["max_z_under_prs_dock_footprint_fp"], "mm", "")
row("neck material outside Ø49 between the plate and z -7.0 (ARM-ATC keep-out)", CK["keepout_violation_mm3"], "mm3", "0")
row("lowest fork point (Fp z): tine bottom at release = Z_s - 3 - 3", CK["fork_min_z_fp"], "mm", "ICD-03 3.4: Z_s - 6")

# ================================================================= B
sec("B  Wafer on the pads")
r_pads = [math.hypot(x, y) for x, y in P.PADS]
row("pad centre radius", r_pads[0], "mm", "ICD-03 48.5")
band = (r_pads[0] - P.PAD_W / 2, r_pads[0] + P.PAD_W / 2)
row("contact band (land) inner radius", band[0], "mm", f"edge exclusion r >= {50 - P.EDGE_EXCL:.0f}")
row("contact band outer radius", band[1], "mm", "wafer edge 50 (bevel ~0.3)")
slot_out = math.hypot(r_pads[0], P.SLOT_L / 2 - P.SLOT_W / 2) + P.SLOT_W / 2
row("vacuum slot outer edge radius (incl. its rounded ends)", slot_out, "mm", "must stay under the flat backside, r <= 49.7")
e_allow = min(band[0] - (50 - P.EDGE_EXCL), 49.7 - slot_out)
row("allowed wafer centre offset on the paddle (contact r >= 47, slot sealed)", e_allow, "mm",
    "placed wafers: arm +-0.2 + prealigner +-0.1 = 0.3 -> OK; cassette pick: WIO-CAS to centre <= 0.4 (Q6)")
row("land outside the wafer edge (r > 49.7) when the wafer is off by 0.4", max(0.0, band[1] + 0.4 - 49.7), "mm",
    "no contact there; the slot stays sealed")
(x1, y1), (x2, y2), (x3, y3) = P.PADS
cy_tri = (y1 + y2 + y3) / 3
row("pad-triangle centroid y", cy_tri, "mm", "")
row("stability margin: wafer CG (0,0) to the tine-pad line y = 16.8", y1, "mm", "CG inside the triangle")
R_root = W_WAFER * y1 / (y1 - y3)
R_tine = (W_WAFER - R_root) / 2
row("pad reaction, root pad (wafer weight only)", R_root * 1e3, "mN", "")
row("pad reaction, each tine pad", R_tine * 1e3, "mN", "")
row("flat chord |x| (flat toward +Y, 47.29 from the centre)", P.FLAT_HALF_CHORD, "mm", "pads at |x| 45.5 or x 0, y -48.5: none under the flat")

# ================================================================= C
sec("C  Retention (ARM-WEE-R03): vacuum >= 50 kPa, 1 g lateral with factor 3")
a_slot = stadium_area(P.SLOT_L, P.SLOT_W)
a_land = stadium_area(P.PAD_L, P.PAD_W)
a_eff = a_slot + 0.5 * (a_land - a_slot)     # pressure falls linearly across a lapped land (half the land counts)
row("vacuum slot area per pad (6 x 0.8 stadium)", a_slot, "mm2", "")
row("land area per pad (8 x 2.2 stadium)", a_land, "mm2", "")
row("effective vacuum area per pad (slot + half the land)", a_eff, "mm2", "linear pressure drop across the land")
need = 3 * W_WAFER * 1.0
row("required lateral hold: 3 x 1 g x 9.6 g", need, "N", "R03")
for dp in (50.0, 65.0):
    for basis, a in (("effective", a_eff), ("slot only (lower bound)", a_slot)):
        Fv = 3 * a * 1e-6 * dp * 1e3
        for mu in P.MU_PEEK_SI[:2]:
            hold = mu * (Fv + W_WAFER)
            row(f"  {dp:.0f} kPa, {basis}, mu {mu:.2f}: clamp {Fv:.2f} N -> lateral hold", hold, "N",
                f"factor {hold / (W_WAFER):.1f} on 1 g ({'meets' if hold >= need else 'BELOW'} 3)")
F_eff50 = 3 * a_eff * 1e-6 * 50e3
row("design case: 50 kPa, effective area, mu 0.20 -> factor on 1 g", 0.20 * (F_eff50 + W_WAFER) / W_WAFER, "", "R03 >= 3")
row("transfer acceleration with a wafer (ARM-INT-R03)", P.A_TRANSFER, "m/s2", "")
row("  factor at 1.0 m/s2, 50 kPa, effective, mu 0.20", 0.20 * (F_eff50 + W_WAFER) / (P.WAFER_MASS_G * 1e-3 * P.A_TRANSFER),
    "", "")
row("vacuum lost: friction alone holds up to (mu 0.20 x g)", 0.20 * G, "m/s2", "ARM-INT limit 1.0 -> factor 1.96")

# ================================================================= D
sec("D  Vacuum circuit (ICD-07 V6 / S5): discrimination, loss detection <= 50 ms, release")
R_AIR, T_K, MU_AIR, GAM = 287.0, 293.0, 1.81e-5, 1.4
P_ATM = 101.325e3
P_HDR = P_ATM + P.U1_SUPPLY_KPA * 1e3


def orifice(pu, pd, d, cd=0.6):
    """mass flow [kg/s] through a sharp orifice from pu to pd (compressible, choked when pd/pu < 0.528)."""
    if pu <= pd:
        return -orifice(pd, pu, d, cd)
    A = math.pi * d * d / 4
    r = max(pd / pu, ((2 / (GAM + 1)) ** (GAM / (GAM - 1))))
    return cd * A * pu * math.sqrt(2 * GAM / ((GAM - 1) * R_AIR * T_K) * (r ** (2 / GAM) - r ** ((GAM + 1) / GAM)))


def tube_flow(p1, p2, d, L):
    """laminar compressible flow p1 -> p2 [kg/s] in a tube (Hagen-Poiseuille, isothermal)."""
    return math.pi * d ** 4 / (256 * MU_AIR * L * R_AIR * T_K) * (p1 * p1 - p2 * p2)


ch_len = 0.0
bx, by = P.BASE_FP
paths = [[(bx + P.BASE_FIT[0], by + P.BASE_FIT[1]), (bx + P.BASE_FIT[0], P.CH_ROOT_Y)],
         [(-P.CH_TINE_X, P.CH_ROOT_Y), (P.CH_TINE_X, P.CH_ROOT_Y)],
         [(P.CH_TINE_X, P.CH_ROOT_Y), (P.CH_TINE_X, P.PADS[0][1]), P.PADS[0][:2]],
         [(-P.CH_TINE_X, P.CH_ROOT_Y), (-P.CH_TINE_X, P.PADS[1][1]), P.PADS[1][:2]]]
for pth in paths:
    ch_len += sum(math.dist(a, b) for a, b in zip(pth[:-1], pth[1:]))
V_fork = (ch_len * P.CH_W * P.CH_D + 60 * math.pi * 1.0 ** 2 + 2 * 8 * math.pi * 0.8 ** 2) * 1e-9
row("fork channel length (underside groove)", ch_len, "mm", "")
row("fork internal volume (groove + 60 mm Ø2 tube + drillings)", V_fork * 1e9, "mm3", "")
D_RES, D_PADHOLE, D_VENT = 0.3e-3, P.PAD_HOLE_D * 1e-3, 0.8e-3   # restrictor (as PRS-CHK V1/S3), pad hole, V6 exhaust
LEAK_SEATED = 0.10e-3      # equivalent leak of 3 seated pads on an etched backside (ASSUMPTION, measured in 05)


def steady(n_open, leak=LEAK_SEATED):
    lo, hi = P_HDR, P_ATM
    for _ in range(80):
        p = (lo + hi) / 2
        inflow = n_open * orifice(P_ATM, p, D_PADHOLE) + orifice(P_ATM, p, leak)
        out = orifice(p, P_HDR, D_RES)
        lo, hi = (p, hi) if inflow > out else (lo, p)
    return p


p_w, p_0 = steady(0), steady(3)
row("pad / S5 pressure, wafer seated (restrictor Ø0.3 at the S5 tee)", (p_w - P_ATM) / 1e3, "kPa(g)", "R03 >= 50 below ambient")
row("pad / S5 pressure, no wafer (3 pad holes open)", (p_0 - P_ATM) / 1e3, "kPa(g)", "")
row("discrimination wafer / no wafer", (p_0 - p_w) / 1e3, "kPa", "threshold -50 kPa(g)")
row("air drawn with the paddle open", orifice(p_0, P_HDR, D_RES) / 1.2 * 6e4, "l/min", "header load")


def detect(L_tube, d_tube=2.5e-3, n_open=1, dt=2e-5):
    """Sensor S5 at the far end of L_tube from the fork (2 nodes: fork volume, sensor-side volume incl. the tube).
    One pad opens at t = 0 (wafer lifts / slips off a pad). Returns ms until S5 reads above -50 kPa(g)."""
    Vt = math.pi * d_tube ** 2 / 4 * L_tube
    V1, V2 = V_fork + Vt / 2, Vt / 2 + 0.2e-6
    p1 = p2 = p_w
    t = 0.0
    while t < 0.5:
        m_in = n_open * orifice(P_ATM, p1, D_PADHOLE) + orifice(P_ATM, p1, LEAK_SEATED)
        m_12 = tube_flow(p1, p2, d_tube, L_tube)
        m_out = orifice(p2, P_HDR, D_RES)
        p1 += (m_in - m_12) * R_AIR * T_K / V1 * dt
        p2 += (m_12 - m_out) * R_AIR * T_K / V2 * dt
        t += dt
        if p2 - P_ATM > -50e3:
            return t * 1e3
    return float("nan")


t_wrist = detect(0.35)
t_deck = detect(2.0)
row("loss detection, one pad open, S5 on the forearm 0.35 m from U1", t_wrist, "ms", "R03 <= 50")
row("loss detection, one pad open, S5 under the deck 2.0 m away", t_deck, "ms", "R03 <= 50")
row("loss detection, wafer gone (3 pads open), S5 at 0.35 m", detect(0.35, n_open=3), "ms", "")


def vent(L_tube, d_tube=2.5e-3, dt=2e-5):
    """V6 switches to exhaust (Ø0.8 effective) at the S5 tee: time until the pads are above -5 kPa(g) (wafer free)."""
    Vt = math.pi * d_tube ** 2 / 4 * L_tube
    V1, V2 = V_fork + Vt / 2, Vt / 2 + 0.2e-6
    p1 = p2 = p_w
    t = 0.0
    while t < 2.0:
        m_12 = tube_flow(p1, p2, d_tube, L_tube)
        m_in2 = orifice(P_ATM, p2, D_VENT)
        p1 += (-m_12) * R_AIR * T_K / V1 * dt
        p2 += (m_12 + m_in2) * R_AIR * T_K / V2 * dt
        t += dt
        if p1 - P_ATM > -5e3:
            return t * 1e3
    return float("nan")


row("release: pads above -5 kPa(g) after V6 vents, S5/V6 tee at 0.35 m", vent(0.35), "ms", "hand-off waits 300 ms")
row("release with the tee under the deck (2.0 m)", vent(2.0), "ms", "")

# ================================================================= E
sec("E  Strength (6061-T6 yield 276 MPa, fatigue 96 MPa at 5e8, ASM)")
m_paddle = CAD["parts"]["WEE-M02 paddle"]["mass_g"] * 1e-3
m_neck = CAD["parts"]["WEE-M01 neck"]["mass_g"] * 1e-3
t, wt = P.PADDLE_T, P.TINE_X[1] - P.TINE_X[0]
L_tine = P.TINE_TIP_Y - P.ROOT_Y
Z_tine = wt * t * t / 6
M_tine = R_tine * (P.PADS[0][1] - P.ROOT_Y) + (wt * t * L_tine * 1e-9 * P.RHO_AL * G) * L_tine / 2
row("tine: bending moment at the root, wafer + own weight, 1 g", M_tine, "N mm", "")
s_t = 3 * M_tine / Z_tine
row("tine: stress at 3 g (vertical shock of a stop)", s_t, "MPa", f"factor {P.SY_AL / 1e6 / s_t:.0f} on yield")
row("tine: tip load that yields the tine (snag, out of plane)", P.SY_AL / 1e6 * Z_tine / L_tine, "N", "")
row("tine: tip load that yields the tine (in plane)", P.SY_AL / 1e6 * (t * wt * wt / 6) / L_tine, "N", "")
# paddle tail at the base-pad front edge (narrowest section behind the root: x 19..53 at y -92)
w_tail = P.TAIL[0][0] - P.TAIL[3][0]
Z_tail = w_tail * t * t / 6
y_front = P.BASE_FP[1] + P.BASE_SIZE[1] / 2
arm_w = (0.0 - y_front)                                   # wafer centre ahead of the base-pad front edge
arm_p = 0.55 * (P.TINE_TIP_Y - y_front)                   # paddle mass centre ahead of the edge (approx.)
M_tail = W_WAFER * arm_w + m_paddle * 0.8 * G * arm_p     # ~80 % of the paddle mass lies ahead of the base pad
row("paddle tail section at the base-pad front edge (34 x 2.5)", Z_tail, "mm3", "")
row("tail: bending moment, wafer + paddle, 1 g", M_tail, "N mm", "")
s_tail = 3 * M_tail / Z_tail
row("tail: stress at 3 g", s_tail, "MPa", f"factor {P.SY_AL / 1e6 / s_tail:.0f} on yield; "
    f"{P.FATIGUE_AL / 1e6 / (M_tail / Z_tail * (1 + P.A_TRANSFER / G)):.0f} on fatigue at 1.1 g")
# neck strut: smallest section ~ 13 x 18 (STRUT_LAND / STRUT_ROOT sizes); lever = horizontal distance to the load
b_s, h_s = 13.0, 18.0
Z_strut = b_s * h_s * h_s / 6
lever = 0.0 - P.BASE_FP[1] + 30.0
M_strut = (W_WAFER + m_paddle * G) * lever
row("neck strut: moment at the collar, wafer + paddle, 1 g (lever to the wafer)", M_strut, "N mm", "")
row("neck strut: stress at 3 g", 3 * M_strut / Z_strut, "MPa", f"factor {P.SY_AL / 1e6 / (3 * M_strut / Z_strut):.0f}")
# plate screws: 3 x M3, moment about the plate from the whole fork + wafer in the hand-off pose
cg_fp = np.array(CK["cg_fp"])              # fork CG incl. plate and COTS, Fp (wee_cad.py)
T = P.T_PM
m_fork = m_paddle + m_neck
M_plate = np.linalg.norm(np.cross((np.array([0, 0, 0]) - T) * 1e-3, [0, 0, -W_WAFER]) +
                         np.cross((cg_fp - T) * 1e-3, [0, 0, -m_fork * G])) * 1e3
row("moment on the tool-plate joint, fork + wafer, 1 g", M_plate, "N mm", "")
F_scr = 3 * M_plate / (2 * P.TP_SCREW * math.sqrt(2)) + 3 * (m_fork * G + W_WAFER) / 3
row("worst screw tension at 3 g (3 x M3, lever ~ the 42 mm diagonal)", F_scr, "N", "")
F_pre = 0.6 * 450e6 * 5.03e-6                            # A2-70 proof 450 MPa
row("M3 A2-70 preload at 60 % of proof 450 MPa (As 5.03 mm2)", F_pre, "N", f"factor {F_pre / F_scr:.0f} on joint opening")
row("thread strip, M3 in the tapped 6061 plate, 3.5 mm engaged (~0.5 x pi x d x L x 0.6 x Su)",
    0.5 * math.pi * 3 * 3.5 * 0.6 * P.SU_AL / 1e6, "N", "vs the screw preload: torque M3 to 0.8 N m")
row("base-pad screws: 3 x M3 flat head, tension from the tail moment at 3 g", 3 * M_tail / 20.0, "N", "vs > 1000 N each")

# ================================================================= F
sec("F  Stiffness: tine / paddle sag (ARM-WEE-R05 <= 0.3 mm loaded)")
E = P.E_AL


def width(y):
    if y > P.ROOT_Y:
        return 2 * wt                            # two tines
    if y > P.TAIL[0][1]:
        return 2 * P.TINE_X[1]                   # root bar 106 wide
    if y > P.TAIL[3][1]:                         # diagonal from (-53, -62) to (19, -92)
        f = (y - P.TAIL[3][1]) / (P.TAIL[0][1] - P.TAIL[3][1])
        return P.TAIL[0][0] - (P.TAIL[3][0] + f * (P.TAIL[4][0] - P.TAIL[3][0]))
    return P.TAIL[0][0] - P.TAIL[3][0]


ys = np.linspace(y_front, P.TINE_TIP_Y, 600)
dy = ys[1] - ys[0]
q = np.array([width(y) * t * 1e-9 * P.RHO_AL * G for y in ys])            # N/mm self weight
# wafer: root pad load at y3, tine pads at y1
M = np.zeros_like(ys)
for i, y in enumerate(ys):
    M[i] = np.sum(q[i:] * (ys[i:] - y)) * dy
    if P.PADS[2][1] > y:
        M[i] += R_root * (P.PADS[2][1] - y)
    if P.PADS[0][1] > y:
        M[i] += 2 * R_tine * (P.PADS[0][1] - y)
EI = np.array([E * 1e-6 * width(y) * t ** 3 / 12 for y in ys])           # N mm2
kappa = M / EI
slope = np.cumsum(kappa) * dy
defl = np.cumsum(slope) * dy
d_pad = float(np.interp(P.PADS[0][1], ys, defl))
d_tip = float(defl[-1])
row("paddle sag at the tine pads (clamped at the base pad, 1 g)", d_pad, "mm", "R05 <= 0.3")
row("paddle sag at the tine tips", d_tip, "mm", "")
row("  of which the tines alone (cantilever from the root bar)", R_tine * (P.PADS[0][1] - P.ROOT_Y) ** 3 / (3 * E * 1e-6 * wt * t ** 3 / 12), "mm", "")
k_neck = 3 * E * 1e-6 * (b_s * h_s ** 3 / 12) / 45.0 ** 3                # strut as a 45 mm cantilever, N/mm
rot = (W_WAFER + m_paddle * G) * lever * 45.0 / (E * 1e-6 * b_s * h_s ** 3 / 12)   # rad at the strut end
row("neck strut: deflection + rotation x lever at the wafer centre", (W_WAFER + m_paddle * G) / k_neck + rot * lever, "mm", "")
total = d_pad + (W_WAFER + m_paddle * G) / k_neck + rot * lever
row("total sag at the tine pads, 1 g + 1.0 m/s2 vertical", total * (1 + P.A_TRANSFER / G), "mm",
    f"R05 <= 0.3: factor {0.3 / (total * (1 + P.A_TRANSFER / G)):.0f}")
f1 = 1 / (2 * math.pi) * math.sqrt(G * 1e3 / max(d_tip + rot * lever, 1e-9))
row("first bending mode (Rayleigh estimate, sqrt(g / tip sag))", f1, "Hz", ">> 1/0.1 s ramp rate (ARM-INT-R03)")

# ================================================================= G
sec("G  Wafer sag, bow, tine gap; contact (R04 particles, scratches)")
D_si = P.E_SI * (P.WAFER_T * 1e-3) ** 3 / (12 * (1 - P.NU_SI ** 2))
q_si = P.RHO_SI * G * P.WAFER_T * 1e-3
w_ss = (5 + P.NU_SI) / (64 * (1 + P.NU_SI)) * q_si * 0.050 ** 4 / D_si * 1e3
row("wafer centre sag, edge simply supported (Timoshenko)", w_ss, "mm", "")
row("wafer sag on 3 pads (x 4, conservative for point supports)", 4 * w_ss, "mm", "")
gap = P.PAD_PROUD - P.BOW_MAX - 4 * w_ss - 0.05
row("tine top to wafer underside, worst (bow 40 um, sag, 0.05 pad height tolerance)", gap, "mm", "nothing but the pads touches")
F_eff65 = 3 * a_eff * 1e-6 * 65e3
row("land contact pressure at 65 kPa (clamp / land area outside the slot)", (F_eff65 + W_WAFER) / (3 * (a_land - a_slot)), "MPa",
    "<< PEEK 100 MPa; polished face never touched")
row("backside sliding at the pads while a 115 C wafer cools to 25 C (alpha Si 2.6e-6)", 2.6e-6 * 90 * 48.5 * 1e3, "um",
    "vacuum off within 0.3 s of the placement")

# ================================================================= H
sec("H  Cassette slot (ICD-03 3.5, pitch 4.76 UNVERIFIED)")
for pitch, nm in ((P.CASSETTE_PITCH, "every slot"), (2 * P.CASSETTE_PITCH, "alternate slots (WIO-CAS-R01)")):
    free = pitch - P.WAFER_T_MAX
    row(f"{nm}: free height between wafers", free, "mm", "")
    row(f"{nm}: clearance around the 3.0 mm paddle, each side", (free - CK["thickness_incl_pads"]) / 2, "mm",
        "arm +-0.2 + sag + bow: need >= 1.0")

# ================================================================= I
sec("I  Hot wafers (ICD-03 3.4: soft bake place/pick at 115 C, cure pick <= 60 C; DR-06)")
k_peek = 0.30
g_pad = k_peek * a_land * 1e-6 / (P.PAD_H * 1e-3)
Q_pads = 3 * g_pad * (P.T_WAFER_MAX - 25)
row("conductance wafer -> paddle through 3 PEEK pads", 3 * g_pad * 1e3, "mW/K", "")
row("heat from a 115 C wafer into the paddle", Q_pads, "W", "")
A_over = (2 * wt * (P.TINE_TIP_Y + 70) + 2 * P.TINE_X[1] * 18) * 1e-6
h_gap = 0.03 / 0.002 + 4 * 0.1 * 5.67e-8 * ((115 + 273) ** 3)
Q_plate = h_gap * A_over * (115 - 25)
row("heat from the 115 C plate into the tines / root (2 mm air + radiation e 0.1)", Q_plate, "W", f"{A_over * 1e6:.0f} mm2")
dT = (Q_plate * P.DWELL_HOT_S + Q_pads * 30) / (m_paddle * 1e3 * 0.896)
row("paddle temperature rise per hot hand-off (<= 10 s dwell + 30 s with the wafer)", dT, "K", "paddle stays < 40 C")
row("pad contact temperature (= wafer)", P.T_WAFER_MAX, "C", f"ESD PEEK service {P.PEEK_TMAX:.0f} C (UNVERIFIED per grade), Tg 143 C")
row("polyimide channel film rating", 260, "C", "silicone adhesive")
row("cure pick (wafer <= 60 C)", 60, "C", "no constraint")

# ================================================================= J
sec("J  ESD / static")
C_w = 8.854e-12 * math.pi * 0.05 ** 2 / 0.5e-3 * 1.0
row("wafer-to-paddle capacitance (Ø100 over 0.5 mm, upper bound)", C_w * 1e12, "pF", "")
for R in P.ESD_R:
    row(f"charge decay time constant through the pads, R = {R:.0e} ohm", R * C_w * 1e3, "ms", "")
row("pad material: static-dissipative PEEK (surface 1e6-1e9 ohm/sq, Semitron ESd 480 class)", "-", "", "UNVERIFIED grade")
row("ground path: pads -> bare 6061 paddle/neck -> ground lead to ATC-TP pad-PCB GND (pin 2)", "-", "", "intake to ARM-ATC")

# ================================================================= K
sec("K  Mass and payload")
m_made = CAD["mass_made_g"]
m_cots = 2 * 3.5 + 1.0 + 3 * 0.7 + 3 * 0.6 + 2 * 0.4 + 0.5 + CAD["mass_film_g"]   # fittings, tube, screws, dowels, O-rings
m_tool = m_made + m_cots + P.TP_MASS_G
row("made parts (neck, paddle, 3 pads) from the CAD", m_made, "g", "")
row("COTS: 2 fittings, tube, 6 screws, 2 dowels, O-rings, film, ground lead", m_cots, "g", "")
row("ATC-TP tool plate (ARM-ATC)", P.TP_MASS_G, "g", "")
row("fork total incl. its tool plate", m_tool, "g", f"ARM-INT allocation <= {P.FORK_MASS_CAP_G:.0f}; ICD-02 <= 250")
row("fork + wafer + ARM-ATC master (165 g)", m_tool + P.WAFER_MASS_G + 165, "g", "ARM-INT-R08 <= 600; B601-DM 1500")
row("share of the B601-DM 1.5 kg rating", (m_tool + P.WAFER_MASS_G + 165) / 1500 * 100, "%", "")

# ================================================================= L
sec("L  Retreat lengths (tines leave the wafer before the lift)")
x_in = P.TINE_X[0]
L_min = P.TINE_TIP_Y + math.sqrt(50 ** 2 - x_in ** 2) + P.DR03
row("tine tips clear the wafer edge after (tip + chord at x 43 + DR-03 1.5)", L_min, "mm", "")
for st, L in (("CTS-SPN (60, turned 4 deg)", 60), ("CUR-HOT (90)", 90), ("WIO prealigner (ICD-03 90)", 90),
              ("WIO prealigner proposed (arm check V, 70)", 70), ("WIO cassette proposed (arm check V, 90)", 90),
              ("WIO cassette (ICD-03 110)", 110), ("PRS (130 along -Y)", 130), ("WET proposed (arm check W, 60)", 60)):
    row(f"  {st}: margin", L - L_min, "mm", "")

# ================================================================= N
sec("N  Rack: hanging fork")
cg_fm = np.array(CK["cg_fm"][:2])
v = [np.array((P.VEE_R * math.cos(math.radians(a)), P.VEE_R * math.sin(math.radians(a)))) for a in P.VEE_ANG]


def dist_line(p, a, b):
    d = b - a
    return float((d[0] * (p[1] - a[1]) - d[1] * (p[0] - a[0])) / np.linalg.norm(d))


ds = [dist_line(cg_fm, v[i], v[(i + 1) % 3]) for i in range(3)]
row("fork CG in Fm (x, y) with the tool plate (wee_cad.py masses)", f"{cg_fm[0]:.1f},{cg_fm[1]:.1f}", "mm", "")
row("smallest distance CG -> edge of the vee triangle (positive = inside)", min(ds), "mm", "stable on 3 vees, gravity only")
row("rack vee load, heaviest of the 3 (fork 155 g)", m_tool * 1e-3 * G * 0.6, "N", "")
row("lowest point of the hanging fork below the plate (Fm z)", CK["rack_min_z_fm"], "mm", "plate top at deck z 200")

# ================================================================= O
sec("O  IEC/UL 61010-1 (ADR-0020) and safety margins")
row("electrical parts on the fork", "none", "", "only a ground lead; S5 sensor on the arm side at 5 V (ICD-09)")
row("sharp edges: tine tips full R5, edges broken 0.3 x 45 deg", "-", "", "61010-1 8.2.1 (no sharp edges)")
row("hot surfaces: paddle < 40 C (I); wafer 115 C held only inside the closed cell", "-", "", "61010-1 10.1")
row("moving-part hazard: the arm's (ARM-INT / SAF-HAZ); fork mass 0.16 kg", "-", "", "61010-1 7.3")
row("falling wafer on vacuum loss: friction holds at the 1.0 m/s2 limit (C); ARM_E06 stops the arm", "-", "", "")
row("thin margins: retention on the slot-only bound (C), bridge plate 4 mm at A 15 (arm check P)", "-", "", "flagged")

# ================================================================= P
sec("P  Cost against the allocation (AGENTS.md 4a; bom.csv)")
import csv  # noqa: E402
tot, rows = 0.0, list(csv.DictReader((HERE.parent / "bom.csv").open()))
for r in rows:
    c = float(r["unit_cost_usd"] or 0) * float(r["qty"])
    tot += c
    if c:
        row(f"  {r['part_id']:8s} {r['name'][:56]}", c, "USD", r["supplier"][:30])
row("BOM total", tot, "USD", "allocation $45 (cost-allocations.md)")
row("over the allocation", tot - 45.0, "USD", "accepted at the design review (Q8): MV cost-down study; S5 on ELC-IOB")
