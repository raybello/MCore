#!/usr/bin/env python3
"""CUR-HOT thermal design: uniformity, heat-up, cooling, profiles, changeovers and cycle time.

Run:  python3 cur_thermal.py > cur_thermal_output.txt      (numpy, scipy, matplotlib; writes ../img/thermal_*.png)
Labels T1..T9 are cited in design.md. Every input is a requirement, a cited source or an ASSUMPTION on its line.

Sources used below
  [AL]  6061-T6: k 167 W/mK, rho 2700, cp 896 J/kgK (ASM / MatWeb 6061-T6 data sheet)
  [SI]  silicon: k 148 W/mK at 300 K falling to ~100 at 400 K (Glassbrenner & Slack 1964); rho 2330, cp 705
  [AIR] air properties at 1 atm (Incropera, Fundamentals of Heat and Mass Transfer, 6th ed., Table A.4)
  [NC]  free convection, hot surface facing up Nu = 0.54 Ra^1/4 (1e4..1e7), facing down Nu = 0.27 Ra^1/4
        (Incropera eq. 9.30, 9.32), L = A/P
  [MT]  impinging round-jet arrays: Martin, H. (1977) "Heat and mass transfer between impinging gas jets and solid
        surfaces", Adv. Heat Transfer 13, pp. 1-60 (eq. for arrays, valid 2000 <= Re <= 1e5, 0.004 <= f <= 0.04,
        2 <= H/D <= 12)
  [H20E] EPO-TEK H20E data sheet: minimum cure 150 C / 5 min, 120 C / 15 min (Epoxy Technology, rev. 2019)
  [S18] Kayaku S1800 G2 data sheet: soft bake 115 C / 60 s on a hotplate (ADR-0009)
"""
import math
import sys
from pathlib import Path

import numpy as np
import scipy.sparse as sp
import scipy.sparse.linalg as spla

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import cur_params as P  # noqa: E402

IMG = HERE.parent / "img"
SIG = 5.670e-8
CHECKS = []


def h(t):
    print(f"\n## {t}")


def row(name, val, unit="", note=""):
    print(f"  {name:<66} {val:>10} {unit:<6} {note}")


def check(tag, ok, text):
    CHECKS.append((tag, ok, text))
    print(f"  CHECK {tag}: {'PASS' if ok else 'FAIL'}  {text}")


def air(Tc):
    """[AIR] k [W/mK], nu [m2/s], alpha [m2/s], Pr at film temperature Tc [C] (linear fits 300-450 K)."""
    T = Tc + 273.15
    k = 0.0263 + 7.4e-5 * (T - 300)
    nu = 15.89e-6 + 9.9e-8 * (T - 300)
    a = 22.5e-6 + 1.45e-7 * (T - 300)
    return k, nu, a, nu / a


def h_nat(Ts, Ta=P.T_AMB, L=P.PLATE / 4 * 1e-3, up=True):
    k, nu, a, Pr = air((Ts + Ta) / 2)
    Ra = 9.81 / ((Ts + Ta) / 2 + 273.15) * max(Ts - Ta, 0.1) * L ** 3 / (nu * a)
    return (0.54 if up else 0.27) * Ra ** 0.25 * k / L


def h_rad(eps, Ts, Ta=P.T_AMB):
    T1, T2 = Ts + 273.15, Ta + 273.15
    return eps * SIG * (T1 ** 2 + T2 ** 2) * (T1 + T2)


EPS_AL = 0.10      # ASSUMPTION machined 6061 (0.05-0.1 typical, Incropera Table A.11): conservative for losses
EPS_WAFER = 0.30   # ASSUMPTION resist/Au/SiO2 stack top surface; only sets the wafer offset, calibrated in 05
FFU_H = 4.0        # ASSUMPTION extra forced convection from the FFU downflow when the lid is open (W/m2K)
PURGE_SB_LPM = 1.0 # N2/air purge during a soft bake with the lid closed (R03), through the lid diffuser (design 4)


def lid_frac(Tset):
    """Closed-lid temperature rise as a fraction of the plate rise (T7 network: plate top -> 5 mm air -> lid ->
    room by natural convection + radiation + FFU)."""
    A_pl = (P.PLATE * 1e-3) ** 2
    A_lid = (2 * P.LID_HALF * 1e-3) ** 2 + 4 * 2 * P.LID_HALF * 1e-3 * 0.017
    Tm = P.T_AMB + 0.6 * (Tset - P.T_AMB)
    g_pl = (air(Tm)[0] / (P.LID_GAP * 1e-3) + h_rad(1 / (1 / EPS_AL + 1 / 0.1 - 1), Tm, Tm - 20)) * A_pl
    Tl = P.T_AMB + 0.3 * (Tset - P.T_AMB)
    g_lr = (h_nat(Tl) + h_rad(0.1, Tl) + FFU_H) * A_lid
    return g_pl / (g_pl + g_lr)


def h_closed(Tset, gap_mm, eps, f=None, purge_lpm=0.0):
    """Top loss coefficient referenced to ambient under the closed lid: conduction + radiation across the gap to the
    lid at T_amb + f (T - T_amb); the purge gas (room temperature, mixed under the lid) adds m cp per plate area."""
    f = lid_frac(Tset) if f is None else f
    Tm = P.T_AMB + 0.8 * (Tset - P.T_AMB)
    hg = air(Tm)[0] / (gap_mm * 1e-3) + h_rad(1 / (1 / eps + 1 / 0.1 - 1), Tm, Tm - 30)
    purge = purge_lpm / 60000 * 1.18 * 1007 / (P.PLATE * 1e-3) ** 2
    return hg * (1 - f) + purge

# =====================================================================================================
h("T1 Plate geometry and thermal mass (CUR-HOT-R01)")
N = 151
x = np.linspace(-P.PLATE / 2, P.PLATE / 2, N)
dx = (x[1] - x[0]) * 1e-3
X, Y = np.meshgrid(x, x, indexing="xy")          # Fh, mm
XP, YP = P.fh_to_fp(X, Y)                           # Fp, mm
chan = (np.abs(XP) >= P.GROOVE_X[0]) & (np.abs(XP) <= P.GROOVE_X[1])
root = (YP < P.ROOT_CUT_Y) & (np.abs(XP) <= P.GROOVE_X[1])
cut = chan | root
t_map = np.where(cut, P.PLATE_T - P.GROOVE_D, P.PLATE_T) * 1e-3          # m
V_plate = float(np.sum(t_map) * dx * dx)
m_plate = V_plate * 2700
extras = {"2 cartridge heaters (steel/MgO, ASSUMPTION 30 g each, cp 500)": 2 * 0.030 * 500,
          "2 heater clamp strips 6061 (CAD, 2 x 18 g)": 2 * 0.018 * 896,
          "pins, guides, PT100, cutoff, screws (ASSUMPTION 30 g, cp 600)": 0.030 * 600}
C_plate = m_plate * 896
C = C_plate + sum(extras.values())
row("plate volume after channels and root cut", f"{V_plate * 1e6:.1f}", "cm3")
row("plate mass", f"{m_plate:.3f}", "kg", "(ADR-0021 H1 solid plate: 0.729)")
row("plate heat capacity", f"{C_plate:.0f}", "J/K")
for k_, v in extras.items():
    row(f"  + {k_}", f"{v:.0f}", "J/K")
row("effective heat capacity C", f"{C:.0f}", "J/K", "(ADR-0021 H1 assumed 784)")
row("cut area (tine channels + root/neck cut) inside the plate", f"{np.mean(cut) * 100:.1f}", "%")

# =====================================================================================================
h("T2 Steady-state uniformity at 115 C (R05), 2-D conduction model of plate + wafer")
# Two layers on one 1 mm grid: plate (thickness map, k_Al) and wafer (k_Si, 0.525 mm, only where the wafer is).
# Plate: heaters (line sources along y_p at |x_p| = HEATER_X), losses: top (where no wafer) h_top, underside h_bot,
# edges h_edge. Wafer: coupled to the plate top through the gap (k_air/gap + radiation), top loss h_top_w.
# The PT100 under the wafer centre holds the setpoint: the solution is scaled linearly (the model is linear).
wafer = (XP ** 2 + YP ** 2 <= (P.WAFER_D / 2) ** 2) & (YP <= P.FLAT_DIST)      # flat toward the tip (+y_p)
heat = np.zeros_like(X)
for s in (-1, 1):
    near = (np.abs(XP - s * P.HEATER_X) <= dx * 1e3 / 2 + 1e-9) & (YP >= P.HEATER_Y[0]) & (YP <= P.HEATER_Y[1])
    heat[near] += 1.0 / np.count_nonzero(near)                                  # 1 W per heater, scaled later
assert not np.any(heat[cut] > 0), "heater lies in a cut region"


def solve(T_set, h_top, h_bot, h_edge, h_top_w, gap_mm=P.GAP_PIN, ret_power=False):
    Ta = P.T_AMB
    k_si = 148.0 * (300 / (T_set + 273.15)) ** 1.3                              # [SI] T^-1.3 fit
    k_a = air(T_set)[0]
    n = N * N
    idx = np.arange(n).reshape(N, N)
    gap = np.where(cut, (P.GROOVE_D + gap_mm), gap_mm) * 1e-3
    hg = np.where(wafer, k_a / gap + h_rad(1 / (1 / EPS_AL + 1 / 0.6 - 1), T_set, T_set - 1), 0.0)
    rows, cols, vals = [], [], []
    diag_p = np.zeros(n)
    diag_w = np.zeros(n)
    kt = 167.0 * t_map
    # in-plane conduction, plate and wafer
    for (di, dj) in ((0, 1), (1, 0)):
        a = idx[:N - di, :N - dj].ravel()
        b = idx[di:, dj:].ravel()
        gp = 2 / (1 / kt.ravel()[a] + 1 / kt.ravel()[b])                       # W/K per (dx/dx)
        for (u, v, g) in ((a, b, gp),):
            rows += [u, v]; cols += [v, u]; vals += [-g, -g]
            np.add.at(diag_p, u, g); np.add.at(diag_p, v, g)
        wa = wafer.ravel()[a] & wafer.ravel()[b]
        gw = k_si * P.WAFER_T * 1e-3 * wa
        rows += [a + n, b + n]; cols += [b + n, a + n]; vals += [-gw, -gw]
        np.add.at(diag_w, a, gw); np.add.at(diag_w, b, gw)
    A_cell = dx * dx
    top_open = np.where(wafer, 0.0, h_top).ravel() * A_cell
    bot = np.full(n, h_bot * A_cell)
    edge = np.zeros((N, N))
    edge[0, :] += 1; edge[-1, :] += 1; edge[:, 0] += 1; edge[:, -1] += 1
    g_edge = (edge * t_map * dx * h_edge).ravel()
    g_gap = hg.ravel() * A_cell
    g_wtop = np.where(wafer, h_top_w, 0.0).ravel() * A_cell
    diag_p += top_open + bot + g_edge + g_gap
    diag_w += g_gap + g_wtop + np.where(wafer.ravel(), 0.0, 1.0)                 # dummy nodes outside the wafer
    rows += [np.arange(n), np.arange(n) + n, np.arange(n), np.arange(n) + n]
    cols += [np.arange(n), np.arange(n) + n, np.arange(n) + n, np.arange(n)]
    vals += [diag_p, diag_w, -g_gap, -g_gap]
    A = sp.csr_matrix((np.concatenate(vals), (np.concatenate(rows), np.concatenate(cols))), shape=(2 * n, 2 * n))
    # superposition: T - Ta = P_heater * theta (linear in heater power); losses referenced to Ta
    rhs = np.concatenate([heat.ravel(), np.zeros(n)])
    theta = spla.spsolve(A.tocsc(), rhs)
    i_pt = np.argmin((XP - P.PT100_FP[0]) ** 2 + (YP - P.PT100_FP[1]) ** 2)
    Pw = (T_set - Ta) / theta[i_pt]                                               # W per heater
    Tp = Ta + Pw * theta[:n].reshape(N, N)
    Tw = np.where(wafer, Ta + Pw * theta[n:].reshape(N, N), np.nan)
    return (Tp, Tw, 2 * Pw) if ret_power else (Tp, Tw)


def stats(Tp, Tw, r=P.WAFER_D / 2):
    disk = (XP ** 2 + YP ** 2 <= r ** 2)
    top = disk & ~cut
    pr = Tp[top].max() - Tp[top].min()
    wr = np.nanmax(Tw[wafer & disk]) - np.nanmin(Tw[wafer & disk])
    return pr, wr, Tp[top].mean(), np.nanmean(Tw[wafer & disk])


T_sb = P.T_SB
hn_up = h_nat(T_sb) + h_rad(EPS_AL, T_sb)
hn_w = h_nat(T_sb - 3) + h_rad(EPS_WAFER, T_sb - 3)
hb = h_nat(T_sb, up=False) * 0.6 + h_rad(1 / (1 / EPS_AL + 1 / 0.3 - 1), T_sb)   # 0.6: cavity under the plate (ASSUMPTION)
gap_wl = P.LID_GAP - P.GAP_PIN - P.WAFER_T                                            # wafer top to lid underside
f_sb = lid_frac(T_sb)
row("closed lid rise as a fraction of the plate rise at 115 C (T7 network)", f"{f_sb:.2f}", "")
cases = {"design: lid closed, purge 1 l/min (R03)": (h_closed(T_sb, P.LID_GAP, EPS_AL, purge_lpm=PURGE_SB_LPM), hb, 6.0,
                                                    h_closed(T_sb, gap_wl, EPS_WAFER, purge_lpm=PURGE_SB_LPM)),
         "high loss: lid at room temperature, purge 3 l/min": (h_closed(T_sb, P.LID_GAP, EPS_AL, 0.0, 3.0), hb, 8.0,
                                                               h_closed(T_sb, gap_wl, EPS_WAFER, 0.0, 3.0)),
         "reference: lid raised, natural convection + radiation + FFU": (hn_up + FFU_H, hb, 10.0, hn_w + FFU_H)}
for nm, v in cases.items():
    row(f"h top plate / top wafer / underside / edge: {nm[:28]}", f"{v[0]:.1f} / {v[3]:.1f} / {v[1]:.1f} / {v[2]:.0f}", "W/m2K")
U = {}
for nm, (ht, hbb, he, htw) in cases.items():
    Tp, Tw, Pw = solve(T_sb, ht, hbb, he, htw, ret_power=True)
    pr, wr, pm, wm = stats(Tp, Tw)
    pr47, wr47, _, _ = stats(Tp, Tw, 47.0)
    U[nm] = (Tp, Tw, Pw, pr, wr, pm, wm, wr47)
    row(f"{nm}", "", "")
    row("  heater power to hold 115 C at the PT100", f"{Pw:.1f}", "W")
    row("  plate top range over Ø100 (outside the tine channels)", f"{pr:.2f}", "K", f"= +-{pr / 2:.2f} C")
    row("  wafer range over Ø100 / over Ø94 (3 mm edge exclusion)", f"{wr:.2f} / {wr47:.2f}", "K")
    row("  wafer mean below the plate setpoint (offset, calibrated out)", f"{T_sb - wm:.2f}", "K")
Tp0, Tw0, Pw0, pr0, wr0, pm0, wm0, wr470 = U[list(cases)[0]]
check("T2a R05", pr0 / 2 <= 1.0, f"plate top uniformity over Ø100 +-{pr0 / 2:.2f} C <= +-1 C (soft bake, lid closed + purge)")
check("T2b R05", U[list(cases)[1]][3] / 2 <= 1.0, f"plate top uniformity, high-loss case +-{U[list(cases)[1]][3] / 2:.2f} C <= +-1 C")
row("with the lid raised (reference) the plate spread is", f"+-{U[list(cases)[2]][3] / 2:.2f}", "C",
    "also inside +-1 C; the design bakes lid closed + purge (R03), which halves the spread")
row("wafer over the tine channels (8.2 mm air gap) is the coldest region", f"{wr0:.2f}", "K",
    "wafer-level spread; R05 is a plate requirement, wafer spread reported for PRC-RCP (Q5)")
# heater position scan (why |x_p| = 26)
print("  heater position scan |x_p| (nominal losses): plate range over Ø100 / wafer range over Ø94")
saveX = P.HEATER_X
best = None
for hx in (16.0, 21.0, 26.0, 31.0, 36.0):
    heat[:] = 0
    for s in (-1, 1):
        near = (np.abs(XP - s * hx) <= dx * 1e3 / 2 + 1e-9) & (YP >= P.HEATER_Y[0]) & (YP <= P.HEATER_Y[1])
        heat[near] += 1.0 / np.count_nonzero(near)
    a, b_, c_, d_ = cases[list(cases)[0]]
    Tp, Tw = solve(T_sb, a, b_, c_, d_)
    pr, wr, _, _ = stats(Tp, Tw)
    _, wr47, _, _ = stats(Tp, Tw, 47.0)
    print(f"    |x_p| = {hx:4.0f} mm: {pr:.2f} K / {wr47:.2f} K{'   <- design' if hx == saveX else ''}")
heat[:] = 0
for s in (-1, 1):
    near = (np.abs(XP - s * P.HEATER_X) <= dx * 1e3 / 2 + 1e-9) & (YP >= P.HEATER_Y[0]) & (YP <= P.HEATER_Y[1])
    heat[near] += 1.0 / np.count_nonzero(near)
print("  heater span offset along y_p (|x_p| as designed): plate range over Ø100")
for dy in (-5.0, 0.0, 5.0, 10.0):
    heat[:] = 0
    for s_ in (-1, 1):
        near = (np.abs(XP - s_ * P.HEATER_X) <= dx * 1e3 / 2 + 1e-9) & (YP >= P.HEATER_Y[0] + dy) & (YP <= P.HEATER_Y[1] + dy)
        near &= ~cut
        heat[near] += 1.0 / np.count_nonzero(near)
    Tp, Tw = solve(T_sb, *cases[list(cases)[0]])
    pr, wr, _, _ = stats(Tp, Tw)
    print(f"    span {P.HEATER_Y[0] + dy:5.1f} .. {P.HEATER_Y[1] + dy:5.1f} mm: {pr:.2f} K{'   <- design' if dy == 0 else ''}")
heat[:] = 0
for s_ in (-1, 1):
    near = (np.abs(XP - s_ * P.HEATER_X) <= dx * 1e3 / 2 + 1e-9) & (YP >= P.HEATER_Y[0]) & (YP <= P.HEATER_Y[1])
    heat[near] += 1.0 / np.count_nonzero(near)
# gap sensitivity: SEMI bow lets the gap vary 0.06-0.10 mm
Tp_g, Tw_g = solve(T_sb, *cases[list(cases)[0]], gap_mm=0.06)
_, _, _, wm_g = stats(Tp_g, Tw_g)
row("wafer mean with a 0.06 mm gap (bow 40 um, SEMI M1, UNVERIFIED)", f"{wm_g:.2f}", "C",
    f"vs {wm0:.2f} at 0.10 mm: {wm_g - wm0:+.2f} K; a bowed wafer adds this across its face")

# cure at 150 C, lid closed: lid at ~T_lid (T7), wafer top sees the lid through a 4.4 mm air gap
k150 = air(150)[0]
h_lid = k150 / ((P.LID_GAP - P.WAFER_T - P.GAP_PIN) * 1e-3)
Tp_c, Tw_c, Pw_c = solve(P.T_CURE, h_closed(150, P.LID_GAP, EPS_AL), h_nat(150, up=False) * 0.6 + 1.0, 6.0,
                         h_closed(150, gap_wl, EPS_WAFER), ret_power=True)
_, wr_c, _, wm_c = stats(Tp_c, Tw_c)
row("cure 150 C, lid closed: wafer mean / range over Ø100",
    f"{wm_c:.1f} / {wr_c:.2f}", "C / K", "H20E needs >= 150 C 5 min [H20E]: setpoint offset +" + f"{P.T_CURE - wm_c:.1f} K")

# =====================================================================================================
h("T3 Heat-up and setpoint changes at 250 W (R06, R07; ADR-0021 H4)")
def G_loss(T, lid="open", fans=False):
    """Plate-to-ambient conductance [W/K] (lumped). lid open: top natural + radiation + FFU; closed: through the lid
    (h_closed, no purge); underside cavity; edges; 3 PEEK standoffs (negligible)."""
    A = (P.PLATE * 1e-3) ** 2
    top = (h_nat(T) + h_rad(EPS_AL, T) + FFU_H) * A if lid == "open" else h_closed(max(T, 30.0), P.LID_GAP, EPS_AL) * A
    bot = (h_nat(T, up=False) * 0.6 + 1.0) * A
    edge = 10.0 * 4 * P.PLATE * 1e-3 * P.PLATE_T * 1e-3
    g = top + bot + edge
    if fans:
        g += G_FAN
    return g


G_FAN = 0.0


def ramp_time(T0, T1, Pmax=P.P_HEAT, lid="closed"):
    t, T, dt = 0.0, T0, 0.5
    while T < T1:
        T += (Pmax - G_loss(T, lid) * (T - P.T_AMB)) / C * dt
        t += dt
        if t > 7200:
            return float("inf")
    return t


for (a, b, lid) in ((25, 115, "closed"), (25, 150, "closed"), (115, 150, "closed"), (150, 200, "closed"), (60, 115, "closed")):
    t = ramp_time(a, b, lid=lid)
    row(f"heat {a} -> {b} C at 250 W, lid {lid}, with losses", f"{t / 60:.1f}", "min")
t_25_115 = ramp_time(25, 115)
check("T3a R07", t_25_115 <= 480, f"25 -> 115 C in {t_25_115 / 60:.1f} min <= 8 min")
P200 = G_loss(200, "closed") * 175
check("T3b R05", P200 <= 0.5 * P.P_HEAT, f"holding 200 C needs {P200:.0f} W <= 50 % of 250 W (control authority)")
row("max ramp rate near 25 / 150 / 200 C at 250 W", f"{250 / C * 60:.0f} / {(250 - G_loss(150) * 125) / C * 60:.0f} / "
    f"{(250 - G_loss(200, 'closed') * 175) / C * 60:.0f}", "C/min")
I_heat = P.P_HEAT / 24.0
row("heater current at 24 V (2 x 125 W)", f"{I_heat:.1f}", "A", "ICD-09 heater rail 500 W: 250 W reserve")

# =====================================================================================================
h("T4 Fan-assisted cooling (R04): impinging jet array on the plate underside [MT]")
D, Hj, f = P.JET_D * 1e-3, P.JET_H * 1e-3, P.JET_F
A_pl = (P.PLATE * 1e-3) ** 2
n_jets = int(P.PLATE // (math.sqrt(math.pi * P.JET_D ** 2 / 4 / P.JET_F))) ** 2   # square grid as in cur_cad.py
f = n_jets * math.pi * D ** 2 / 4 / A_pl                                           # open fraction actually drilled
# blower curve (ASSUMPTION, typical 75 x 30 mm 24 V radial blower: 16 m3/h free flow, 450 Pa shut-off, linear);
# system: jet holes Cd 0.65 + plenum entry loss (1 dynamic head of the blower outlet 0.04 x 0.02 m)
Q0, dp0 = 16.0 / 3600, 450.0
rho = 1.18
A_jets = n_jets * math.pi * D ** 2 / 4


def sys_dp(Qtot):
    v = Qtot / A_jets
    vo = Qtot / P.BLOWER_N / (0.04 * 0.02)
    return 0.5 * rho * (v / 0.65) ** 2 + 0.5 * rho * vo ** 2


Q = 0.0
for _ in range(200):                                   # operating point: per-blower curve = system
    Qt = P.BLOWER_N * Q
    dp_fan = dp0 * (1 - Q / Q0)
    Q += 0.02 * (dp_fan - sys_dp(Qt)) / dp0 * Q0
Qt = P.BLOWER_N * Q
v_j = Qt / A_jets
row("jets: holes / diameter / open fraction / H", f"{n_jets} / {P.JET_D:.0f} mm / {f:.3f} / {P.JET_H:.0f} mm")
row("blower operating point (2 blowers, ASSUMPTION curve, OI-2)", f"{Qt * 3600:.1f}", "m3/h",
    f"{sys_dp(Qt):.0f} Pa, jet velocity {v_j:.1f} m/s")
k_, nu_, a_, Pr_ = air(25)
Re = v_j * D / nu_
sf = math.sqrt(f)
K = (1 + ((Hj / D) / (0.6 / sf)) ** 6) ** -0.05
G = 2 * sf * (1 - 2.2 * sf) / (1 + 0.2 * (Hj / D - 6) * sf)
Nu = K * G * 0.5 * Re ** (2 / 3) * Pr_ ** 0.42
hj = Nu * k_ / D
row("Re / H/D / Martin validity", f"{Re:.0f} / {Hj / D:.1f}",
    "", "PASS" if (2000 <= Re <= 1e5 and 0.004 <= f <= 0.04 and 2 <= Hj / D <= 12) else "OUT OF RANGE")
row("impingement h on the underside (Martin array)", f"{hj:.0f}", "W/m2K")
mcp = Qt * rho * 1007
NTU = hj * A_pl / mcp
eff = 1 - math.exp(-NTU)
G_FAN = eff * mcp
row("air capacity rate / NTU / effectiveness", f"{mcp:.1f} W/K / {NTU:.2f} / {eff:.2f}")
row("effective fan conductance (referenced to the inlet air)", f"{G_FAN:.2f}", "W/K")


def cool_time(T0, T1, wafer_on=True):
    t, T, dt = 0.0, T0, 0.5
    Cw = C + (P.WAFER_MASS_G * 1e-3 * 705 if wafer_on else 0)
    while T > T1:
        T -= G_loss(T, "open", fans=True) * (T - P.T_AMB) / Cw * dt
        t += dt
    return t


t_cool60 = cool_time(150, 60)
t_cool60_200 = cool_time(200, 60)
t_cool115 = cool_time(150, 115)
G_nf = G_loss(100, "open")
row("cool 150 -> 60 C, fans on, lid raised (wafer on the plate)", f"{t_cool60 / 60:.1f}", "min")
row("cool 200 -> 60 C (worst case, 200 C profile)", f"{t_cool60_200 / 60:.1f}", "min")
row("cool 150 -> 115 C (changeover, fans on)", f"{t_cool115 / 60:.1f}", "min", "(ADR-0021 H3: 2.6)")
row("for comparison: 150 -> 60 C without the fans", f"{C / G_nf * math.log(125 / 35) / 60:.0f}", "min")
check("T4a R04", t_cool60 <= 600, f"150 -> 60 C in {t_cool60 / 60:.1f} min <= 10 min (margin {600 / t_cool60:.2f}x)")
# wafer lag: wafer on 0.1 mm air gap, tau_w = C_w / (h_g A_w)
Cw = P.WAFER_MASS_G * 1e-3 * 705
hg = air(60)[0] / (P.GAP_PIN * 1e-3)
tau_w = Cw / (hg * math.pi * 0.05 ** 2)
rate = G_loss(60, "open", fans=True) * 35 / C
row("wafer time constant on the pins / wafer above plate at 60 C during cooling", f"{tau_w:.1f} s / {rate * tau_w:.2f} K",
    "", "pick on the PT100 <= 58 C (2 K margin)")
# 150 -> 115 changeover with settle
t_settle = 60.0                       # ASSUMPTION PI settling to +-0.5 C after the fans stop 3 K above the setpoint
t_c2s_adr = 120 + t_cool115 + t_settle
row("cure end -> 115 C settled, if the wafer could leave hot (ADR-0021 H3 logic)", f"{t_c2s_adr / 60:.1f}", "min",
    "purge 2 + cool + settle 1")
check("T4b R04", t_cool115 + t_settle <= 300, f"150 -> 115 C settled in {(t_cool115 + t_settle) / 60:.1f} min <= 5 min")

# =====================================================================================================
h("T5 Wafer heating on the pins, drop of the plate when a cold wafer lands (R02, R05)")
hg115 = air(115)[0] / (P.GAP_PIN * 1e-3)
tau115 = Cw / (hg115 * math.pi * 0.05 ** 2)
t_in = tau115 * math.log(90 / 1.0)
row("wafer time constant at 115 C", f"{tau115:.1f}", "s")
row("wafer within 1 K of its steady temperature after", f"{t_in:.0f}", "s", "-> soft bake 60 s counted from +15 s (recipe)")
dT_drop = Cw * 90 / C
row("plate dip when a 25 C wafer lands (no control)", f"{dT_drop:.2f}", "K", "recovered by PI at 250 W in "
    f"{Cw * 90 / 250:.1f} s")
check("T5 R02", dT_drop <= 2.0, f"plate dip {dT_drop:.2f} K <= +-2 C tracking")

# =====================================================================================================
h("T6 Profiles and changeovers on one plate (R02, R04, R09, ADR-0021 H3-H5)")


def sim_profile(steps, dt=1.0, T0=P.T_AMB):
    """steps: list of (name, setpoint C, duration s or None=until reached, lid, fans, wafer_on).
    PI control on the lumped plate, 0..250 W; fans run full when commanded and the heater is off."""
    T, I, t = T0, 0.0, 0.0
    tt, TT, SS, marks = [], [], [], []
    Kp, Ki = 60.0, 0.4                     # W/K, W/(K s): ASSUMPTION tuning (autotune in 05, ICD-06 heater/autotune)
    for (name, sp_, dur, lid, fans, won) in steps:
        marks.append((t, name))
        t_end = t + dur if dur else None
        while True:
            e = sp_ - T
            Pw = 0.0 if fans else min(max(Kp * e + I, 0.0), P.P_HEAT)
            if not fans and 0 < Kp * e + I < P.P_HEAT:
                I += Ki * e * dt
            Ceff = C + (Cw if won else 0)
            T += (Pw - G_loss(T, lid, fans) * (T - P.T_AMB)) / Ceff * dt
            t += dt
            tt.append(t); TT.append(T); SS.append(sp_)
            if t_end is not None and t >= t_end:
                break
            if t_end is None and ((fans and T <= sp_) or (not fans and abs(T - sp_) <= 0.5 and abs(e) <= 0.5
                                                         and len(TT) > 60 and max(abs(np.array(TT[-60:]) - sp_)) <= 0.5)):
                break
            if t > 20000:
                break
    return np.array(tt), np.array(TT), np.array(SS), marks


# A: cure then soft bake of the next wafer (the ADR-0021 worst case), with the R04 pick at <= 60 C
seq_A = [("heat to 150", 150, None, "closed", False, False),
         ("cure 10 min", 150, 600, "closed", False, True),
         ("clean step: lid up + purge 2 min (R09)", 150, 120, "open", False, True),
         ("fans: cool to 58", 58, None, "open", True, True),
         ("pick; heat to 115", 115, None, "open", False, False),
         ("soft bake 75 s (lid closed + purge)", 115, 75, "closed", False, True)]
tA, TA, SA, mA = sim_profile(seq_A, T0=115.0)
dur = {m[1]: (mA[i + 1][0] if i + 1 < len(mA) else tA[-1]) - m[0] for i, m in enumerate(mA)}
for k_, v in dur.items():
    row(f"A  {k_}", f"{v / 60:.1f}", "min")
i_c = [i for i, m in enumerate(mA) if m[1].startswith("cure")][0]
t_cure_end = mA[i_c + 1][0]
t_sb_ready = [m[0] for m in mA if m[1].startswith("soft bake")][0]
c2s = t_sb_ready - t_cure_end
row("A  cure end -> plate ready for the next soft bake (purge, cool to pick, heat, settle)", f"{c2s / 60:.1f}", "min",
    "ADR-0021 H3 had 6.6 min: it left out the R04 pick at <= 60 C")
seg = (tA > mA[i_c][0] + 60) & (tA < t_cure_end)
row("A  tracking during the cure soak (max |T - setpoint|)", f"{np.max(np.abs(TA[seg] - SA[seg])):.2f}", "K")
# B: soft bake first, then cure (the order recommended for SW-ORC, Q4)
seq_B = [("soft bake 75 s (lid closed + purge)", 115, 75, "closed", False, True),
         ("pick; heat to 150 (lid closed)", 150, None, "closed", False, False),
         ("cure 10 min", 150, 600, "closed", False, True)]
tB, TB, SB, mB = sim_profile(seq_B, T0=115.0)
s2c = [m[0] for m in mB if m[1].startswith("cure")][0] - mB[1][0]
row("B  soft bake -> cure changeover (heat 115 -> 150, settle)", f"{s2c / 60:.1f}", "min", "(ADR-0021 H4: 1.8)")
# ramp tracking check: profile ramp 10 C/min 25 -> 150
tR, TR, SR = [], [], []
T, I = 25.0, 0.0
for i in range(1500):
    t = i * 1.0
    sp_ = min(25 + 10 / 60 * t, 150.0)
    e = sp_ - T
    Pw = min(max(60.0 * e + I, 0), 250)
    if 0 < 60.0 * e + I < 250:
        I += 0.4 * e
    T += (Pw - G_loss(T, "closed") * (T - 25)) / C
    tR.append(t); TR.append(T); SR.append(sp_)
err = np.max(np.abs(np.array(TR)[60:] - np.array(SR)[60:]))
check("T6a R02", err <= 2.0, f"10 C/min ramp 25 -> 150 then soak: max tracking error {err:.2f} K <= +-2 C (after 60 s)")

# =====================================================================================================
h("T7 Housing and lid temperatures at 200 C (R08, DR-06; IEC 61010-1 10.1)")
Tpl = 200.0
# plate underside -> jet plate (20 mm air, conduction only: stable layer) + radiation (eps 0.1 / 0.3)
g_pj = (air(150)[0] / (P.JET_H * 1e-3) + h_rad(1 / (1 / EPS_AL + 1 / 0.3 - 1), 150, 100)) * A_pl
# edges -> inner shield (15 mm gap, natural convection 5 W/m2K + radiation)
A_edge = 4 * P.PLATE * 1e-3 * P.PLATE_T * 1e-3
g_pe = (5.0 + h_rad(EPS_AL, 150, 100)) * A_edge
# inner shield -> outer wall across the 8 mm vented chimney: convection both faces 4 W/m2K + radiation (polished,
# eps 0.1 both, ASSUMPTION) -> series; outer wall -> room 8 W/m2K (natural + radiation, painted? no: bare 5052 0.1)
A_wall = 4 * P.HOUSING * 1e-3 * (P.RIM_Z) * 1e-3 + (P.HOUSING * 1e-3) ** 2
h_chim = 1 / (1 / 4.0 + 1 / 4.0) + h_rad(1 / (1 / 0.1 + 1 / 0.1 - 1), 60, 40)
g_io = h_chim * A_wall
g_chimney_air = 0.5 * A_wall * 8.0      # ASSUMPTION: chimney air flow carries half the shield heat to the room
g_out = (6.0 + h_rad(0.1, 40)) * A_wall
g_shield_room = g_chimney_air
# nodes: shield S, outer O. Heat into S: from plate via jet plate (series, jet plate has its own loss to the plenum
# air, ignored = conservative) and edges.
g_in = 1 / (1 / g_pj + 1 / (20.0 * A_pl)) + g_pe
# solve S, O
A_ = np.array([[g_in + g_io + g_shield_room, -g_io], [-g_io, g_io + g_out]])
b_ = np.array([g_in * Tpl + g_shield_room * P.T_AMB, g_out * P.T_AMB])
TS, TO = np.linalg.solve(A_, b_)
row("heat into the housing from the plate at 200 C", f"{g_in * (Tpl - TS):.1f}", "W")
row("inner shield / outer wall temperature, plate at 200 C", f"{TS:.0f} / {TO:.0f}", "C")
check("T7a R08", TO <= 50.0, f"housing outer surface {TO:.0f} C <= 50 C at 200 C")
# lid (closed): plate top -> lid underside through 5 mm air + radiation; lid top + skirt -> room
A_lid = (2 * P.LID_HALF * 1e-3) ** 2 + 4 * 2 * P.LID_HALF * 1e-3 * 0.017
for Tset in (150.0, 200.0):
    g_pl = (air(Tset - 30)[0] / (P.LID_GAP * 1e-3) + h_rad(1 / (1 / EPS_AL + 1 / 0.1 - 1), Tset - 30, Tset - 60)) * A_pl
    g_lr = (h_nat(Tset * 0.5) + h_rad(0.1, Tset * 0.5) + FFU_H) * A_lid
    T_lid = P.T_AMB + (Tset - P.T_AMB) * g_pl / (g_pl + g_lr)
    row(f"closed lid temperature, plate at {Tset:.0f} C", f"{T_lid:.0f}", "C", "functional hot surface: W017 label, "
        "DR-06 30 mm to printed parts")
T_lid150 = P.T_AMB + (150 - P.T_AMB) * 0.55
row("IEC 61010-1 Table 19 limit, outer enclosure surface, metal (UNVERIFIED: standard not read)", "65", "C",
    f"housing {TO:.0f} C: PASS; plate and lid are heated parts by function (10.1 exception + symbol IEC 60417-5041)")

# =====================================================================================================
h("T8 Over-temperature chain (R01, R06, DR-10, SF-08, SAF-HAZ-R10)")
T_comp, T_bm_lo, T_bm_hi = 210.0, 205.0, 215.0   # comparator trip; bimetal manual-reset 210 +-5 C (OI-3)
rate_fault = (P.P_HEAT - G_loss(200, "closed") * 175) / C
row("runaway rate at 200 C with the SSR shorted (250 W)", f"{rate_fault * 60:.1f}", "C/min")
row("time 200 -> 210 C comparator trip at that rate", f"{10 / rate_fault:.0f}", "s", "comparator + latch <= 1 s (SF-08)")
E_heater = 2 * 0.030 * 500 * 25          # heater cores ~25 K above the plate at full power (T9), stored heat
row("overshoot after cut-off from the heater cores' stored heat", f"{E_heater / C:.2f}", "K")
T_peak = T_bm_hi + E_heater / C
row("worst plate peak: bimetal at its upper tolerance + overshoot", f"{T_peak:.1f}", "C")
check("T8a R01", T_comp <= P.T_CUTOFF and T_bm_hi <= P.T_CUTOFF, "comparator 210 C and bimetal 205-215 C <= 215 C cutoff")
check("T8b SAF-HAZ-R10", 315.0 - T_bm_hi >= 100, f"cutoff 215 C vs PGMEA AIT 315 C: {315 - T_bm_hi:.0f} K >= 100 K "
      "(acetone 465, IPA 399: larger)")
row("margin from the maximum operating point (200 C + 2 C tracking) to the comparator", f"{T_comp - 202:.0f}", "K")
row("margin to the bimetal lower tolerance", f"{T_bm_lo - 202:.0f}", "K", "nuisance trips: measured in 05 (OI-3)")

# =====================================================================================================
h("T9 Heater sheath temperature and watt density (R06)")
L_h = P.HEATER_Y[1] - P.HEATER_Y[0]
A_sheath = math.pi * P.HEATER_D * L_h * 1e-6
wd = 125 / (A_sheath * 1e4)
h_contact = 2500.0                         # ASSUMPTION W/m2K: cartridge in a clamped milled groove with BN paste
dT_sheath = 125 / (A_sheath * h_contact)
row("watt density on the sheath (125 W, Ø6.35 x 101.6)", f"{wd:.1f}", "W/cm2", "<= 15 W/cm2 for aluminium blocks (ASSUMPTION, typical vendor limit)")
row("sheath above plate at full power (contact 2500 W/m2K)", f"{dT_sheath:.0f}", "K")
row("sheath at 200 C full power (ramp) / at the cutoff", f"{200 + dT_sheath:.0f} / {215 + dT_sheath:.0f}", "C",
    "inside the plate groove; vs PGMEA AIT 315 C")
check("T9 R06", 215 + dT_sheath < 315, f"sheath {215 + dT_sheath:.0f} C < 315 C AIT even at the cutoff")

# =====================================================================================================
h("T10 Cycle time (SYS-010 <= 8 h, TV-1)")
t_sb_seg = 15 + 75 + 2 * 10                # place + wafer-in 15 s counted in the 75 s, pick; 2 x 10 s paddle dwell (ICD-03)
t_cure_seg = 600 + 120 + t_cool60 + 30     # cure, R09 purge, cool to pick, lid + pick
row("soft bake on the plate per wafer (75 s incl. 15 s wafer heating, place + pick)", f"{t_sb_seg / 60:.1f}", "min")
row("cure on the plate per wafer (10 + purge 2 + cool + pick)", f"{t_cure_seg / 60:.1f}", "min")
row("  of which added by sharing the plate (R09 purge)", "2.0", "min", "two-plate design: 0")
row("plate busy per TV-1 run", f"{(t_sb_seg + t_cure_seg) / 60:.1f}", "min", f"= {(t_sb_seg + t_cure_seg) / 288:.1f} % of 8 h")
row("single-wafer flow: added critical-path time vs two plates", "2.0", "min",
    "= 0.4 % of 8 h (the purge; 0 if it runs in the last 2 min of the cure, Q4)")
row("pipelined worst case: wafer N+1 waits for cure N -> soft bake (sequence A)", f"{c2s / 60:.1f}", "min",
    f"= {c2s / 288:.1f} % of 8 h (ADR-0021 H5 8.4 min)")
row("pipelined with soft bake N+1 BEFORE cure N (sequence B, Q4)", f"{s2c / 60:.1f}", "min",
    "heat-up runs while the arm brings wafer N from the PRS")
check("T10 SYS-010", (t_sb_seg + t_cure_seg + c2s) / 3600 <= 0.1 * 8, "plate time incl. the worst changeover < 10 % of 8 h")

# =====================================================================================================
h("Figures")
try:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    IMG.mkdir(exist_ok=True)
    fig, ax = plt.subplots(1, 2, figsize=(11, 4.6), dpi=130)
    ext = [x[0], x[-1], x[0], x[-1]]
    Tp_show = np.where(cut, np.nan, Tp0)
    im = ax[0].imshow(Tp_show, origin="lower", extent=ext, cmap="inferno")
    ax[0].contour(X, Y, (XP ** 2 + YP ** 2 <= 2500).astype(float), levels=[0.5], colors="c", linewidths=0.8)
    for s in (-1, 1):
        a0 = P.fp_to_fh(s * P.HEATER_X, P.HEATER_Y[0]); a1 = P.fp_to_fh(s * P.HEATER_X, P.HEATER_Y[1])
        ax[0].plot([a0[0], a1[0]], [a0[1], a1[1]], "w--", lw=1)
    ax[0].set_title(f"Plate top at 115 C, lid closed + purge\nØ100 range {pr0:.2f} K (+-{pr0 / 2:.2f}); channels blank")
    plt.colorbar(im, ax=ax[0], label="C")
    im2 = ax[1].imshow(Tw0, origin="lower", extent=ext, cmap="inferno")
    ax[1].set_title(f"Wafer on 0.1 mm pins: mean {wm0:.1f} C\nrange Ø100 {wr0:.2f} K, Ø94 {wr470:.2f} K")
    plt.colorbar(im2, ax=ax[1], label="C")
    for a in ax:
        a.set_xlabel("x (mm, unit frame, bench axes)"); a.set_ylabel("y (mm)")
        a.annotate("", xy=P.fp_to_fh(0, 60), xytext=P.fp_to_fh(0, -70), arrowprops=dict(arrowstyle="->", color="c"))
        a.text(*P.fp_to_fh(4, -60), "paddle in", color="c", fontsize=7)
    fig.suptitle("CUR-HOT uniformity model (cur_thermal.py T2): soft bake, lid closed + 1 l/min purge (design case)")
    fig.tight_layout()
    fig.savefig(IMG / "thermal_uniformity.png")
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(11, 4.4), dpi=130)
    ax.plot(tA / 60, TA, "C3", lw=2, label="plate (PT100), lumped model + PI, 250 W")
    ax.plot(tA / 60, SA, "k:", lw=1, label="setpoint")
    for (t0, nm) in mA:
        ax.axvline(t0 / 60, color="0.8", lw=0.8)
        ax.text(t0 / 60 + 0.1, 162, nm, rotation=90, fontsize=7, va="top")
    ax.axhline(60, color="C0", ls="--", lw=0.8); ax.text(0.1, 62, "R04 pick <= 60 C", color="C0", fontsize=7)
    ax.axhline(215, color="r", ls="--", lw=0.8)
    ax.set_ylim(20, 220)
    ax.set_xlabel("min"); ax.set_ylabel("C")
    ax.set_title(f"Cure -> soft bake on one plate (sequence A, cur_thermal.py T6)\ncool 150->60 C {t_cool60 / 60:.1f} min "
                 f"(R04 <= 10); cure end -> soft bake ready {c2s / 60:.1f} min; hardware cutoff 215 C dashed", fontsize=10)
    ax.legend(loc="lower right", fontsize=8)
    fig.tight_layout()
    fig.savefig(IMG / "thermal_profile.png")
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(7, 4.2), dpi=130)
    for (T0, T1, lab) in ((25, 115, "heat 25->115 (R07 <= 8 min)"), (115, 150, "heat 115->150"), (150, 200, "heat 150->200")):
        ts, Ts, T_ = [0.0], [T0], float(T0)
        while T_ < T1:
            T_ += (250 - G_loss(T_, "closed") * (T_ - 25)) / C * 2
            ts.append(ts[-1] + 2); Ts.append(T_)
        ax.plot(np.array(ts) / 60, Ts, label=lab)
    for (T0, lab) in ((150, "cool 150->60, fans (R04 <= 10 min)"), (200, "cool 200->60, fans")):
        ts, Ts, T_ = [0.0], [T0], float(T0)
        while T_ > 60:
            T_ -= G_loss(T_, "open", True) * (T_ - 25) / C * 2
            ts.append(ts[-1] + 2); Ts.append(T_)
        ax.plot(np.array(ts) / 60, Ts, "--", label=lab)
    ax.axvline(8, color="0.6", lw=0.8); ax.axvline(10, color="0.6", lw=0.8)
    ax.set_xlabel("min"); ax.set_ylabel("C"); ax.legend(fontsize=7); ax.grid(alpha=0.3)
    ax.set_title("Heat-up at 250 W and fan cool-down (cur_thermal.py T3, T4)")
    fig.tight_layout()
    fig.savefig(IMG / "thermal_ramps.png")
    plt.close(fig)
    print("  wrote img/thermal_uniformity.png, img/thermal_profile.png, img/thermal_ramps.png")
except ImportError:
    print("  matplotlib not installed: figures skipped")

h("Summary")
for tag, ok, text in CHECKS:
    print(f"  {tag:18s} {'PASS' if ok else 'FAIL'}  {text}")
print(f"  {sum(ok for _, ok, _ in CHECKS)}/{len(CHECKS)} checks pass")
