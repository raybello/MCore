#!/usr/bin/env python3
"""CTS-SPN spin coater design calculations (plain Python 3, no packages).

    python3 cts_calcs.py > cts_calcs_output.txt

Sections: A placement and envelope, B spin speed and drive, C vacuum chuck, D wafer hand-off (ICD-03), E strength
and rotating-part safety, F dispense, G vapour and exhaust (LEL), H power and heat, I mass and cost, J cycle time,
K IEC/UL 61010-1 summary. Every input is a parameter in cts_params.py, a cited source (in the comment) or marked
ASSUMPTION / UNVERIFIED with what would verify it. Results feed design.md (section letters in brackets).
"""
import csv
import json
import math
from pathlib import Path

import cts_params as P

HERE = Path(__file__).resolve().parent
G = 9.81
R_GAS = 8.314
T20 = 293.15
VM20 = 24.06e-3          # m3/mol ideal gas at 20 C, 1 atm


def h(t):
    print(f"\n## {t}")


def row(name, val, unit="", note=""):
    print(f"  {name:62s} {val:>16s} {unit:8s} {note}")


def check(name, value, limit, unit, ok, note=""):
    row(name, f"{value}", unit, f"{'PASS' if ok else 'FAIL'} vs {limit}. {note}")
    return ok


RES = []

# ================================================================= A
h("A  Placement and envelope (ICD-01 1.3, 1.5; ARM-INT hand-off allocation)")
cad = json.loads((HERE.parent / "cad" / "cad_report.json").read_text())
bmin, bmax = cad["assembly"]["bench_min"], cad["assembly"]["bench_max"]
x0, y0, x1, y1 = P.ZONE
row("spindle axis (wafer centre) in the bench frame", f"({P.STATION_XY[0]:.0f}, {P.STATION_XY[1]:.0f})", "mm",
    "ARM-INT allocation (510, 775), x >= 510 (PR #34 design 3); moved per cts_arm_check.py")
RES.append(check("A1 x of the wafer centre >= 510 (ARM-INT, elbow vs WET wall; 535 for the path margin)", f"{P.STATION_XY[0]:.0f}", ">= 510", "mm",
                 P.STATION_XY[0] >= 510))
RES.append(check("A2 footprint x inside the CTS zone 330-620", f"{bmin[0]:.0f}-{bmax[0]:.0f}", "330-620", "mm",
                 bmin[0] >= x0 and bmax[0] <= x1))
RES.append(check("A3 footprint y inside the zone, in front of the 40 mm band", f"{bmin[1]:.0f}-{bmax[1]:.0f}", "650-810",
                 "mm", bmin[1] >= y0 and bmax[1] <= y1))
gap_wall = 810 - bmax[1]
row("A4 gap to the enclosure inner face (y 810)", f"{gap_wall:.0f}", "mm",
    "ICD-01 1.5 asks >= 30; 5 mm for CTS accepted (PM review Q3, ICD-01 change via PGM-REQ intake)")
prs_tray_x = 790 - 162.75          # PRS-MFR tray 325.5 square about the axis (790, 640) (ARM-INT scene.py)
row("A5 clearance from the coater (x max) to the PRS-MFR tray edge", f"{prs_tray_x - bmax[0]:.1f}", "mm",
    f"tray edge x {prs_tray_x:.1f}")
top_closed = cad["assembly"]["bbox_max"][2]
lid_top_raised = cad["assembly"]["lid_raised_top_z"]
RES.append(check("A6 height above the deck, lid raised (nozzle tubes on the lid)", f"{lid_top_raised:.1f}",
                 f"<= {P.HEIGHT_CAP:.0f}", "mm", lid_top_raised <= P.HEIGHT_CAP, f"lid closed: {top_closed:.0f}"))

# ================================================================= B
h("B  Spin speed, film thickness and drive (R01, R05, R06)")
# S1813 thickness vs speed after soft bake, manufacturer table quoted by UCR Nanofab S1813 procedure
# (https://nanofab.ucr.edu/media/606/download): 3000 1.6, 4000 1.4, 5000 1.25, 6000 1.15, 7000 1.0 um.
# S1800 G2 data sheet: best uniformity 3500-5500 rpm (https://kayakuam.com/wp-content/uploads/2019/10/S1800_Photoresist.pdf)
tab = [(3000, 1.6), (4000, 1.4), (5000, 1.25), (6000, 1.15)]
n_exp = math.log(tab[0][1] / tab[-1][1]) / math.log(tab[-1][0] / tab[0][0])
k = sum(t * w ** n_exp for w, t in tab) / len(tab)
w13 = (k / 1.3) ** (1 / n_exp)
row("B1 fit t = k * rpm^-n over 3000-6000 rpm", f"n = {n_exp:.3f}", "", f"k = {k:.1f}")
row("B2 speed for 1.3 um (R05)", f"{w13:.0f}", "rpm", "inside 3500-5500 best-uniformity band and R01 300-6000")
row("B3 thickness sensitivity to speed", f"{n_exp:.2f}", "%/%", "R01 +-1 % speed -> +-0.48 % thickness (of the +-3 %)")
row("B4 thickness sensitivity to the speed set point +-1 %", f"+-{n_exp * 1.0:.2f}", "%", "")
# inertia at the spindle
rho_peek, rho_316, rho_al, rho_si = 1320, 8000, 2700, 2329
r_ch = P.CHUCK_D / 2e3
J_chuck = 0.5 * (cad["parts"]["M05 vacuum chuck"]["mass_g"] / 1e3) * r_ch ** 2
J_wafer = 0.5 * (P.WAFER_MASS_G / 1e3) * (P.WAFER_D / 2e3) ** 2
m_sh = cad["parts"]["J01 spindle shaft"]["mass_g"] / 1e3
J_shaft = 0.5 * m_sh * ((P.SHAFT_FLANGE_D / 2e3) ** 2 * 0.5 + (P.SHAFT_D / 2e3) ** 2 * 0.5)   # bounding mix
J_disc = 0.5 * (cad["parts"]["M09 tach index disc"]["mass_g"] / 1e3) * (P.TACH_DISC_D / 2e3) ** 2
J_pul_s = 0.5 * 0.008 * 0.0078 ** 2            # 20T aluminium pulley ~8 g, r 7.8 mm (ASSUMPTION, catalogue class)
J_pul_m = 0.5 * 0.020 * 0.0142 ** 2            # 40T aluminium pulley ~20 g, r 14.2 mm (ASSUMPTION)
i_ratio = P.Z_MOTOR / P.Z_SPINDLE              # spindle speed / motor speed
J_motor_ref = (P.MOTOR["J_kgm2"] + J_pul_m) / i_ratio ** 2
J_tot = J_chuck + J_wafer + J_shaft + J_disc + J_pul_s + J_motor_ref
for nm, v in (("chuck (PEEK, CAD mass)", J_chuck), ("wafer", J_wafer), ("shaft", J_shaft), ("tach disc", J_disc),
              ("spindle pulley", J_pul_s), ("motor rotor + pulley reflected /i^2", J_motor_ref)):
    row(f"B5 inertia: {nm}", f"{v * 1e6:.2f}", "kg mm2", "")
row("B5 total inertia at the spindle", f"{J_tot * 1e6:.1f}", "kg mm2", "motor rotor 4.8e-6 kg m2 is an ASSUMPTION (OI-2)")
w6000 = 6000 * 2 * math.pi / 60
alpha = 3000 * 2 * math.pi / 60
T_acc = J_tot * alpha
# drag torque of a disc both sides, laminar (Re < 3e5): Cm = 3.87 / sqrt(Re) (Schlichting, rotating disk)
nu_air, rho_air = 1.5e-5, 1.2
Re = w6000 * (P.WAFER_D / 2e3) ** 2 / nu_air
Cm = 3.87 / math.sqrt(Re)
T_drag = 0.5 * Cm * rho_air * w6000 ** 2 * (P.WAFER_D / 2e3) ** 5
T_seal = 0.030      # ASSUMPTION: PTFE lip seal on Ø10 at 3 m/s, worst case; measure at 04-build (OI-3)
T_brg = 2 * 0.002   # ASSUMPTION: 2 x shielded 61800 bearing friction, ~2 N mm each at low load
T_run = T_drag + T_seal + T_brg
row("B6 Reynolds number of the wafer at 6000 rpm", f"{Re:.2e}", "", "laminar (< 3e5)")
row("B7 aerodynamic drag torque at 6000 rpm", f"{T_drag * 1e3:.2f}", "N mm", f"Cm = {Cm:.4f}")
row("B8 running torque at the spindle (drag + seal + bearings)", f"{T_run * 1e3:.1f}", "N mm", "seal dominates")
row("B9 torque for the 3000 rpm/s ramp (R01)", f"{T_acc * 1e3:.1f}", "N mm", f"alpha {alpha:.0f} rad/s2")
T_sp = T_run + T_acc
T_mot = T_sp / i_ratio
row("B10 peak motor torque (ramp at 6000 rpm, belt eff. 0.95)", f"{T_mot / 0.95 * 1e3:.1f}", "N mm",
    f"motor rated {P.MOTOR['T_rated'] * 1e3:.0f} N mm (StepperOnline 42BLR83-24-01 page)")
sf_T = P.MOTOR["T_rated"] / (T_mot / 0.95)
RES.append(check("B11 motor torque margin (rated / required)", f"{sf_T:.2f}", ">= 1.5", "", sf_T >= 1.5))
n_mot = 6000 / i_ratio
n_avail = P.MOTOR["n_noload"] - (P.MOTOR["n_noload"] - P.MOTOR["n_rated"]) * (T_mot / 0.95) / P.MOTOR["T_rated"]
row("B12 motor speed at 6000 rpm spindle (i = 2)", f"{n_mot:.0f}", "rpm", "")
RES.append(check("B13 motor speed available at that torque on 24 V (linear model)", f"{n_avail:.0f}", f">= {n_mot:.0f}",
                 "rpm", n_avail >= n_mot * 1.2, f"no-load {P.MOTOR['n_noload']:.0f}, rated {P.MOTOR['n_rated']:.0f}; margin "
                 f"{(n_avail / n_mot - 1) * 100:.0f} %"))
# direct drive comparison
T_dd = P.MOTOR["T_rated"] * (P.MOTOR["n_noload"] - 6000) / (P.MOTOR["n_noload"] - P.MOTOR["n_rated"])
row("B14 (rejected) direct drive: torque left at 6000 rpm on the line", f"{T_dd * 1e3:.0f}", "N mm",
    f"< {T_sp * 1e3:.0f} needed -> belt 1:2 step-up chosen")
kt = P.MOTOR["T_rated"] / P.MOTOR["I"]
I_pk = (T_mot / 0.95) / kt
row("B15 motor current at the peak (kt from rated T / I)", f"{I_pk:.2f}", "A", f"kt {kt * 1e3:.1f} mN m/A; rated 5 A")
# belt
r_sp = P.Z_SPINDLE * P.GT2_PITCH / math.pi / 2e3
F_belt = T_sp / 0.95 / r_sp
v_belt = w6000 * r_sp
C = math.hypot(*P.MOTOR_XY)
L_belt = 2 * C + math.pi * (P.Z_SPINDLE + P.Z_MOTOR) * P.GT2_PITCH / math.pi / 2 + \
    ((P.Z_MOTOR - P.Z_SPINDLE) * P.GT2_PITCH / math.pi) ** 2 / (4 * C)
row("B16 belt effective tension at the peak", f"{F_belt:.1f}", "N", "GT2 6 mm glass-fibre belts carry tens of N "
    "working load (UNVERIFIED, Gates PowerGrip GT2 rating table): check at 04-build")
row("B17 belt speed at 6000 rpm", f"{v_belt:.2f}", "m/s", "")
row("B18 centre distance / belt pitch length", f"{C:.1f} / {L_belt:.1f}", "mm",
    f"-> 280 mm (140 T) standard loop: centre distance +{(280 - L_belt) / 2:.1f} mm, inside the +-4 mm motor slots")
# speed measurement and regulation
for rpm in (300, round(w13, -1), 6000):
    f = rpm / 60 * (P.TACH_SLOTS - 1)
    res = 1e-6 / (1 / f) * 100
    row(f"B19 tach at {rpm:.0f} rpm: {P.TACH_SLOTS - 1} slots/rev pulse rate, period resolution (1 us timer)",
        f"{f:.0f} Hz", "", f"{res:.3f} % per period; 1 rev average removes slot pitch error")
# coast and stop
t_ramp_dn = 6000 / 3000
a_coast = T_run / J_tot
t_coast = w6000 / a_coast
row("B20 controlled stop 6000 -> 0 at 3000 rpm/s", f"{t_ramp_dn:.1f}", "s", "")
row("B21 coast to 0 from 6000 rpm with drive power off (Cat 0)", f"{t_coast:.2f}", "s",
    f"decel {a_coast:.0f} rad/s2 from friction alone; lid stays locked (SF-04)")
# index stop
w_creep = 60 * 2 * math.pi / 60
t_lat = 0.010     # ASSUMPTION: IOB reaction + driver brake latency
ang_lat = math.degrees(w_creep * t_lat)
T_brake = P.MOTOR["T_rated"] * i_ratio      # spindle-side braking torque with rated motor torque
ang_brake = math.degrees(w_creep ** 2 / (2 * (T_brake + T_run) / J_tot))
row("B22 index stop from 60 rpm creep: latency + braking angle", f"{ang_lat + ang_brake:.1f}", "deg",
    f"latency {t_lat * 1e3:.0f} ms ASSUMPTION; brake {ang_brake:.2f} deg; slot pitch {360 / P.TACH_SLOTS:.0f} deg")

# ================================================================= C
h("C  Vacuum chuck (R02, ICD-07, SF-09)")
A_vac = math.pi * (P.VAC_R_OUT / 1e3) ** 2
VSW = 45e3   # vacuum switch set point (SF-09), this design
for dp, nm in ((65e3, "supply at the worst consumer, ICD-07 7.1"), (VSW, "vacuum switch set point (SF-09)")):
    row(f"C1 hold-down force at {dp / 1e3:.0f} kPa ({nm})", f"{dp * A_vac:.0f}", "N", f"area inside r {P.VAC_R_OUT:.0f}")
mu = 0.20          # ASSUMPTION: Si on machined PEEK, dry (literature range 0.2-0.4 for PEEK on smooth hard faces)
for e_mm, nm in ((P.PLACE_ERR, "ARM-INT worst case"), (P.PLACE_ERR_DR03, "DR-03 envelope")):
    F_imb = P.WAFER_MASS_G / 1e3 * e_mm / 1e3 * w6000 ** 2
    sf = VSW * A_vac * mu / F_imb
    RES.append(check(f"C2 lateral hold at 6000 rpm, wafer {e_mm} mm off centre ({nm}), at {VSW / 1e3:.0f} kPa",
                     f"SF {sf:.1f}", ">= 3", "", sf >= 3, f"imbalance {F_imb:.2f} N vs friction {VSW * A_vac * mu:.1f} N"))
dp_min = P.WAFER_MASS_G / 1e3 * P.PLACE_ERR_DR03 / 1e3 * w6000 ** 2 / (mu * A_vac)
row("C3 minimum vacuum that still holds at 6000 rpm (1.5 mm off centre, SF 1)", f"{dp_min / 1e3:.1f}", "kPa",
    "the hold-on-de-energise valve + check valve must keep this through the coast (B21)")
# vacuum line pull-down with the Ø0.3 restrictor (same arrangement as PRS-CHK, ICD-07 7.5)
Cd, d_or = 0.6, 0.3e-3
A_or = math.pi / 4 * d_or ** 2
V_line = math.pi / 4 * (2.5e-3) ** 2 * 1.2 + math.pi / 4 * (P.SHAFT_BORE / 1e3) ** 2 * 0.10 + 2e-6
p_hdr = 101.3e3 - 70e3
p, t, dt = 101.3e3, 0.0, 1e-4
while p > 101.3e3 - 60e3 and t < 10:
    # choked flow through the orifice from the line (p) to the header (p_hdr) while p_hdr/p < 0.528
    mdot = Cd * A_or * p * math.sqrt(1.4 / (287 * T20)) * (2 / 2.4) ** (2.4 / 0.8) if p_hdr / p < 0.528 else \
        Cd * A_or * math.sqrt(2 * 1.2 * max(p - p_hdr, 0))
    p -= mdot * 287 * T20 / V_line * dt
    t += dt
row("C4 line volume (4 mm tube 1.2 m + shaft bore + chuck)", f"{V_line * 1e6:.1f}", "ml", "")
row("C5 pull-down to -60 kPa through the Ø0.3 restrictor", f"{t:.2f}", "s", "same restrictor as V1 (ICD-07 7.5)")
q_open = Cd * A_or * 101.3e3 * math.sqrt(1.4 / (287 * T20)) * (2 / 2.4) ** (2.4 / 0.8) * 287 * T20 / 101.3e3 * 60e3
row("C6 open-chuck draw from the header (no wafer)", f"{q_open:.2f}", "l/min", "S7 then reads ~0 kPa: wafer-present check")
leak = 0.05      # ASSUMPTION: rotary lip-seal leak, l/min at 60 kPa differential; measure (OI-3)
row("C7 rotary lip seal leak allowance", f"{leak:.2f}", "l/min", f"{leak / q_open * 100:.0f} % of the open-chuck draw: "
    "S7 still separates wafer / no wafer")
t_hold = (VSW - dp_min) / (101.3e3) * V_line / (leak / 60e3)
row("C8 time to decay from the switch point to C3 through the seal leak (check valve closed)", f"{t_hold:.2f}", "s",
    f"vs coast {t_coast:.2f} s (B21)")
RES.append(check("C9 vacuum outlasts the coast after a power loss", f"{t_hold / t_coast:.1f}x", ">= 2x", "",
                 t_hold >= 2 * t_coast))

# ================================================================= D
h("D  Wafer hand-off (ICD-03 3.3, 3.4; DR-03, DR-04)")
RES.append(check("D1 seat diameter (DR-04, ICD-03 spin chuck)", f"{P.CHUCK_D:.0f}", "<= 80 (Ø60 per ICD-03)", "mm",
                 P.CHUCK_D <= 60))
proud = P.Z_S - P.BOWL_RIM_Z
RES.append(check("D2 seat proud of the bowl rim (the only structure in the paddle footprint)", f"{proud:.1f}",
                 f">= {P.PROUD_MIN:.0f}", "mm", proud >= P.PROUD_MIN, "collar/chuck skirt are inside r 28 < tine 43"))
tine_bot_rel = P.Z_S - P.RELEASE_DEPTH - P.TINE_T
RES.append(check("D3 tine bottom over the rim at release (pad top Z_s - 3)", f"{tine_bot_rel - P.BOWL_RIM_Z:.1f}",
                 ">= 2 (ICD-03 margin)", "mm", tine_bot_rel - P.BOWL_RIM_Z >= 2))
skirt_raised = P.SKIRT_BOT_Z + P.LID_STROKE
wafer_top_app = P.Z_S + P.A_APPROACH + P.WAFER_T   # pad top = wafer underside at Z_s + A (ICD-03 3.4, TCP in the pad-top plane)
RES.append(check("D4 raised lid skirt over the wafer top at approach (Z_s + A)", f"{skirt_raised - wafer_top_app:.1f}",
                 ">= 10", "mm", skirt_raised - wafer_top_app >= 10, f"skirt bottom {skirt_raised:.0f}, A = {P.A_APPROACH:.0f}"))
noz_raised = P.NOZZLE_TIP_Z + P.LID_STROKE
RES.append(check("D5 raised nozzle tips over the wafer top at approach", f"{noz_raised - 2 - wafer_top_app:.1f}", ">= 10",
                 "mm", noz_raised - 2 - wafer_top_app >= 10))
neck_level_r = -P.ROOT_Y + P.NECK_LEVEL_L
row("D6 paddle level out to r (root 44 + level neck 60)", f"{neck_level_r:.0f}", "mm",
    f"beyond the bowl wall r {P.BOWL_OD / 2:.0f}: the rising neck never meets the bowl")
# D7: the -x tine moves L sin(th) toward +x_p during the turned retreat (PM review Q1), so its inner tip must clear the
# wafer outline before the vertical lift. ARM-WEE tips are full rounds (centre at y_tip - r, x = +-48).
def tip_gap(L, th=P.RETREAT_TH):
    xc = -(P.TINE_X[0] + P.TINE_X[1]) / 2 + L * math.sin(math.radians(th))
    yc = P.TINE_TIP_Y - P.TINE_TIP_R - L * math.cos(math.radians(th))
    return math.hypot(xc, yc) - P.TINE_TIP_R - P.WAFER_D / 2


L_min = next(L / 10 for L in range(300, 1500) if tip_gap(L / 10) >= 2.0)
RES.append(check("D7 round tine tip outside the wafer edge at the lift point (60 mm retreat turned 4 deg)",
                 f"{tip_gap(P.RETREAT_L):.2f}", ">= 2 (L >= %.1f)" % L_min, "mm", tip_gap(P.RETREAT_L) >= 2.0,
                 "ARM-WEE tips (PR #61); a square tip at y +30 would sit 1.0 mm INSIDE the wafer (lift would catch it)"))
cap_r = (P.BOWL_ID - P.CHUCK_D) / 2
row("D8 radial room between the chuck and the bowl wall for the tines", f"{(P.BOWL_ID / 2) - P.TINE_X[1]:.1f}", "mm",
    f"tine outer edge r {P.TINE_X[1]:.0f}, bowl wall r {P.BOWL_ID / 2:.0f}")
RES.append(check("D9 tine inner edge to the chuck edge (lateral capture)", f"{P.TINE_X[0] - P.CHUCK_D / 2:.1f}",
                 ">= 1.5 + 0.78 (DR-03 + ARM-INT worst)", "mm", P.TINE_X[0] - P.CHUCK_D / 2 >= 2.28))
lat = P.RETREAT_L * math.sin(math.radians(P.RETREAT_TH))
RES.append(check("D9b tine-chuck gap after the angled retreat (sideways shift 60 sin 4 deg)",
                 f"{P.TINE_X[0] - P.CHUCK_D / 2 - lat:.1f}", ">= 2.28 (DR-03 + ARM-INT worst)", "mm",
                 P.TINE_X[0] - P.CHUCK_D / 2 - lat >= 2.28, f"sideways {lat:.1f} mm toward +X (PM review Q1)"))
# index: flat must not sit on the root pad (flat chord |x| <= 16.25 at 47.29 from the centre; pad at r 48.5)
half_flat = math.degrees(math.atan(P.FLAT_HALF_CHORD / P.FLAT_DIST))
half_pad = math.degrees(math.atan(P.PAD_D / 2 / abs(P.ROOT_PAD[1])))
row("D10 flat half-angle seen from the centre", f"{half_flat:.1f}", "deg", "")
row("D11 root pad half-angle (Ø8 pad ASSUMPTION at r 48.5)", f"{half_pad:.1f}", "deg", "")
win = 180 - half_flat - half_pad
row("D12 index window: flat may sit anywhere within +-", f"{win:.0f}", "deg", "of +Y_p and still miss the root pad")
idx_tol = 15.0
RES.append(check("D13 index stop tolerance chosen (R08)", f"+-{idx_tol:.0f}", f"<= +-{win:.0f}", "deg", idx_tol <= win,
                 f"index stop error {ang_lat + ang_brake:.1f} deg (B22)"))
row("D14 orientation at the PRS after coat", "not kept to +-0.5", "",
    "SW-VIS needs +-0.5 deg (design 236): re-prealign at WIO-PAL after the bake (open question Q2)")

# ================================================================= E
h("E  Strength and rotating-part safety (IEC/UL 61010-1 7.3, 7.7)")
sig_peek = (3 + 0.40) / 8 * rho_peek * w6000 ** 2 * r_ch ** 2
RES.append(check("E1 PEEK chuck max hoop stress at 6000 rpm (solid disc)", f"{sig_peek / 1e6:.2f}",
                 "97 MPa PEEK tensile (Victrex 450G data sheet)", "MPa", 97e6 / sig_peek >= 10,
                 f"SF {97e6 / sig_peek:.0f}"))
sig_si = (3 + 0.28) / 8 * rho_si * w6000 ** 2 * (P.WAFER_D / 2e3) ** 2
RES.append(check("E2 wafer max stress at 6000 rpm", f"{sig_si / 1e6:.2f}",
                 "100 MPa (ASSUMPTION: edge-damaged Si, conservative)", "MPa", 100e6 / sig_si >= 10,
                 f"SF {100e6 / sig_si:.0f}"))
# shaft: bending from belt pull at the pulley overhang + torsion
F_shaft = 2 * F_belt + 20.0        # tight + slack side with 20 N static belt preload (ASSUMPTION)
M_b = F_shaft * ((P.BRG_Z[0] - sum(P.PULLEY_Z) / 2) / 1e3)
D, d = P.SHAFT_D / 1e3, P.SHAFT_BORE / 1e3
Zb = math.pi * (D ** 4 - d ** 4) / (32 * D)
Zt = 2 * Zb
s_b, s_t = M_b / Zb, T_sp / Zt
s_vm = math.sqrt(s_b ** 2 + 3 * s_t ** 2)
RES.append(check("E3 shaft von Mises (belt bending + torque) at the lower bearing", f"{s_vm / 1e6:.1f}",
                 "205 MPa 316 yield (ASTM A276 annealed)", "MPa", 205e6 / s_vm >= 5, f"SF {205e6 / s_vm:.0f}; "
                 f"fatigue: 316 endurance ~ 240 MPa (UNVERIFIED) >> {s_vm / 1e6:.1f}"))
E316 = 193e9
I_sh = math.pi * (D ** 4 - d ** 4) / 64
L_over = (P.Z_S - P.BRG_Z[1] - P.BRG["B"]) / 1e3
m_over = (cad["parts"]["M05 vacuum chuck"]["mass_g"] + P.WAFER_MASS_G + 15) / 1e3
k_over = 3 * E316 * I_sh / L_over ** 3
f_n = math.sqrt(k_over / m_over) / (2 * math.pi)
RES.append(check("E4 first bending mode of the overhung chuck (rigid bearings)", f"{f_n:.0f}",
                 f">= 2 x {6000 / 60:.0f} Hz", "Hz", f_n >= 2 * 100, f"= {f_n * 60:.0f} rpm"))
Fr = F_shaft * 1.0
L10 = (P.BRG["C_kN"] * 1e3 / Fr) ** 3 * 1e6
row("E5 bearing L10 at the belt load", f"{L10 / (6000 * 60):.2e}", "h at 6000 rpm",
    f"C {P.BRG['C_kN']} kN (SKF 61800-2Z, UNVERIFIED); limiting speed 34 000 r/min (UNVERIFIED) vs 6000")
# bearing retention and preload (open seats, PR #71 / ORD-018, owner decision 2026-12-15): cross-located pair, inner
# rings clamped by the spacer sleeves between the shaft flange and the pulley (cts_params SLEEVE_*, PRELOAD_N)
C0 = P.BRG["C0_kN"] * 1e3
m_rot = (cad["parts"]["J01 spindle shaft"]["mass_g"] + cad["parts"]["M05 vacuum chuck"]["mass_g"] + P.WAFER_MASS_G) / 1e3
F_arm = 40.0        # ARM-INT collision threshold at the TCP (ARM-WEE design 6 'Snag'): the largest push or pull the fork
                    # can put on the chuck at a hand-off (place: down; a wafer held by residual vacuum at pick: up)
F_down = m_rot * 9.81 + F_arm + P.PRELOAD_N
F_up = F_arm + P.PRELOAD_N - m_rot * 9.81
RES.append(check("E5a axial load into the upper bearing -> shoulder z 97 (rotor weight + arm 40 N + preload)",
                 f"{F_down:.1f}", f"0.5 C0 = {0.5 * C0:.0f} N (deep-groove static axial limit, SKF rule)", "N",
                 F_down <= 0.5 * C0, f"s0 = {C0 / F_down:.0f}"))
RES.append(check("E5b axial load into the lower bearing -> shoulder z 49 (arm pull 40 N + preload - weight)",
                 f"{F_up:.1f}", f"0.5 C0 = {0.5 * C0:.0f} N", "N", F_up <= 0.5 * C0, f"s0 = {C0 / F_up:.0f}"))
F_hold = 1710.0     # #8 (~M4) cup-point set screw axial holding power on a steel shaft: 385 lbf (Unbrako holding-power
                    # table, UNVERIFIED); two screws on the pulley, one counted
RES.append(check("E5c pulley set-screw holding vs the up load through the lower sleeve", f"{F_up:.1f}",
                 f"{F_hold:.0f} N (one M4 cup-point set screw)", "N", F_hold / F_up >= 5, f"SF {F_hold / F_up:.0f}"))
a_sh = math.pi / 4 * (P.BRG["D"] ** 2 - 16.8 ** 2)   # outer-ring face on the shoulder: r 8.4 ... 9.5 (D2 ~16.8,
                                                      # SKF 61800, UNVERIFIED); shoulder bore Ø12.5 is inside it
RES.append(check("E5d outer-ring contact pressure on a housing shoulder (worst axial load)",
                 f"{max(F_down, F_up) / a_sh:.2f}", "276 MPa 6061-T6 yield (ASM)", "MPa",
                 276 / (max(F_down, F_up) / a_sh) >= 10, f"contact area {a_sh:.0f} mm2"))
T_clamp = 0.15 * P.PRELOAD_N * (P.SLEEVE_OD + P.SHAFT_D) / 4 / 1e3
RES.append(check("E5e inner-ring creep: friction torque of the preload on a sleeve face vs bearing drag",
                 f"{T_clamp * 1e3:.1f}", f"{T_brg / 2 * 1e3:.1f} N mm per bearing (B8)", "N mm",
                 T_clamp >= 2 * T_brg / 2, "mu 0.15 steel on steel (ASSUMPTION); the g6 seats are a clearance fit, "
                 "so the clamp, not the fit, stops the inner rings turning on the shaft"))
d_th = (P.BRG_Z[1] - (P.BRG_Z[0] + P.BRG["B"])) * (23.6e-6 - 16.0e-6) * 30.0 * 1e3
row("E5f preload change for +30 K (6061 housing 23.6, 316 shaft 16.0 um/m/K over the 48 mm shoulder span)",
    f"{d_th:.1f}", "um", "the housing grows more: the clamp relaxes by this much; light preload may go to zero, "
    "location in both directions stays (each bearing still bears on its shoulder under its load direction)")
P_eq = F_shaft if P.PRELOAD_N / F_shaft <= 0.19 else 0.56 * F_shaft + 2.3 * P.PRELOAD_N
L10p = (P.BRG["C_kN"] * 1e3 / P_eq) ** 3 * 1e6
RES.append(check("E5g bearing L10 with the preload (P = X Fr + Y Fa, SKF deep-groove factors)",
                 f"{L10p / (6000 * 60):.2e}", ">= 2e4 h (design life ASSUMPTION)", "h at 6000 rpm",
                 L10p / (6000 * 60) >= 2e4, f"Fa/Fr = {P.PRELOAD_N / F_shaft:.2f}"))
# imbalance: the off-centre wafer at full speed into the station and the deck
F_imb = P.WAFER_MASS_G / 1e3 * P.PLACE_ERR / 1e3 * w6000 ** 2
row("E6 rotating imbalance force (0.78 mm off centre, 6000 rpm, 100 Hz)", f"{F_imb:.2f}", "N",
    "SW-ORC rule: no PRS fine step while the coater spins > 1000 rpm (open question Q5)")
# kinetic energy and fragment containment
KE = 0.5 * J_wafer * w6000 ** 2
KE_half = 0.5 * (P.WAFER_MASS_G / 2e3) * (w6000 * 4 * (P.WAFER_D / 2e3) / (3 * math.pi)) ** 2
row("E7 wafer kinetic energy at 6000 rpm (whole wafer)", f"{KE:.2f}", "J", "")
row("E8 translational energy of a half-wafer fragment (centroid 4R/3pi)", f"{KE_half:.2f}", "J", "largest single fragment")
tau_pp, L_contact = 20e6, 4e-3   # ASSUMPTIONS: PP-H shear strength ~0.6 x 33 MPa yield; 1 x 1 mm corner contact
W_bowl = tau_pp * L_contact * (P.BOWL_WALL / 1e3) ** 2 / 2
W_skirt = tau_pp * L_contact * (P.SKIRT_WALL / 1e3) ** 2 / 2
W_pp = W_bowl + W_skirt
row("E9 shear-plug energy of skirt 3 mm + bowl 4 mm PP (screening model)", f"{W_pp:.2f}", "J",
    f"skirt {W_skirt:.2f} + bowl {W_bowl:.2f}")
RES.append(check("E10 containment of the largest fragment by lid skirt + bowl", f"{W_pp / KE_half:.1f}x", ">= 2x", "",
                 W_pp / KE_half >= 2, "second barrier: 4 mm solid PC front doors (FRM-ENC-R01, SAF-HAZ M-06); "
                 "deliberate-break test at 6000 rpm in 05 (IEC 61010-1 7.7)"))
# lid actuator forces
A_up = 2 * math.pi / 4 * P.CYL_BORE ** 2
A_dn = 2 * math.pi / 4 * (P.CYL_BORE ** 2 - P.CYL_ROD ** 2)
m_lid = (cad["parts"]["M07 lid"]["mass_g"] + cad["parts"]["M08 lid arm"]["mass_g"] + 30) / 1e3
F_up = A_up * P.P_LID_BAR * 0.1 - m_lid * G
F_dn = A_dn * P.P_LID_BAR * 0.1 + m_lid * G
row("E11 lid lift force at 1.5 bar(g) net of the lid weight", f"{F_up:.1f}", "N", f"moving mass {m_lid * 1e3:.0f} g")
RES.append(check("E12 lid closing force (pinch)", f"{F_dn:.1f}", "<= 75 N (power-operated guard limit, ISO 14120 "
                 "class; reference UNVERIFIED)", "N", F_dn <= 75))
v_lid = 0.05
KE_lid = 0.5 * m_lid * v_lid ** 2
row("E13 lid kinetic energy at 50 mm/s (meter-out flow controls)", f"{KE_lid * 1e3:.2f}", "mJ", "")
tau_pin = (A_up * P.P_SUPPLY_BAR * 0.1) / (math.pi / 4 * 6 ** 2)
row("E14 lock bolt Ø6 shear if the lid valve fires at full 5 bar supply", f"{tau_pin:.1f}", "MPa",
    f"force {A_up * P.P_SUPPLY_BAR * 0.1:.0f} N; steel bolt SF > 100")

# ================================================================= F
h("F  Dispense (R04): time-pressure from vented reservoirs, check valve at the nozzle")
mu_s = [0.015, 0.020, 0.030]   # Pa s. ASSUMPTION: S1813 ~20 cSt (range 15-30); UNVERIFIED, read the S1800 G2 table
d_line, L_line, dp = 1.6e-3, 0.8, 30e3
for m in mu_s:
    Q = math.pi * dp * (d_line / 2) ** 4 / (8 * m * L_line)
    row(f"F1 resist flow, PFA ID 1.6 mm x 0.8 m at 0.3 bar, mu {m * 1e3:.0f} mPa s", f"{Q * 1e6:.2f}", "ml/s",
        f"2 ml in {2e-6 / Q:.1f} s")
row("F2 viscosity change per kelvin (resists ~ -2 %/K, ASSUMPTION)", "2", "%/K",
    "+-1 K cell stability (FRM-ENC) -> +-2 % volume; gravimetric calibration daily (SOP)")
head = 0.105 * 970 * G
row("F3 reservoir head change from full to empty (105 mm)", f"{head:.0f}", "Pa", f"{head / dp * 100:.1f} % of 0.3 bar")
t_v = 0.010
row("F4 valve timing error 10 ms on a 5 s shot", f"{t_v / 5 * 100:.1f}", "%", "")
tol = math.sqrt(2 ** 2 + (head / dp * 100 / 2) ** 2 + (t_v / 5 * 100) ** 2 + 1.0 ** 2)
RES.append(check("F5 dispense volume error RSS (viscosity, head, timing, regulator 1 %)", f"+-{tol:.1f}", "+-5 % (R04)",
                 "%", tol <= 5))
h_noz = P.NOZZLE_TIP_Z - (P.TRAY_Z0 + 5 + 75)
row("F6 nozzle tip above the highest reservoir level (barrel filled to 75 mm)", f"{h_noz:.0f}", "mm",
    "vented reservoir below the tip: no siphon drip; check valve (7 kPa crack) keeps the line primed")
row("F7 check valve crack vs line suction from the head", f"{7e3:.0f} vs {h_noz / 1e3 * 970 * G:.0f}", "Pa",
    "the column cannot fall back or drip")

# ================================================================= G
h("G  Solvent vapour, exhaust and LEL (SAF-HAZ-R05, R09; WET-EXH-R06 rule <= 25 % LEL)")
# PGMEA: LEL 1.3 % (OSHA chemical data 820; Sigma-Aldrich SDS), VP 3.37 hPa = 2.53 mmHg at 20 C (Sigma-Aldrich SDS),
# MW 132.16, density 0.97 (NOAA CAMEO), flash point 43-46 C, AIT 315 C (SAF-HAZ calc 4).
LEL, VP_mmHg, MW = 0.013, 2.53, 132.16
A_wet_m2 = math.pi * P.BOWL_ID / 1e3 * (P.BOWL_RIM_Z - P.BOWL_FLOOR_Z[1]) / 1e3 + math.pi / 4 * (
    (P.BOWL_ID / 1e3) ** 2 - (P.COLLAR_OD / 1e3) ** 2) + math.pi * P.SKIRT_OD / 1e3 * (P.LID_UNDERSIDE_Z - P.SKIRT_BOT_Z) / 1e3
A_ft2 = A_wet_m2 * 10.764
for U in (1.0, 5.0):
    QR_lbmin = 0.284 * U ** 0.78 * MW ** (2 / 3) * A_ft2 * VP_mmHg / (82.05 * T20)  # EPA RMP OCA guidance eq. D-1
    g_s = QR_lbmin * 453.6 / 60
    row(f"G1 PGMEA evaporation, all bowl + skirt surfaces wet, air {U:.0f} m/s (EPA RMP)", f"{g_s * 1e3:.1f}", "mg/s",
        f"wetted area {A_wet_m2 * 1e4:.0f} cm2")
vap = g_s / MW * VM20                             # m3/s of vapour at 5 m/s (g_s in g/s)
Q_ex = 15 / 3600
for mult in (1, 3):
    c = mult * vap / Q_ex
    RES.append(check(f"G2 exhaust concentration at 15 m3/h, {mult}x the 5 m/s rate", f"{c / LEL * 100:.1f}", "<= 25",
                     "% LEL", c / LEL <= 0.25))
dose = 3.0e-6 * 970 * 0.75 + 1.0e-6 * 970   # kg solvent per wafer: 3 ml resist (75 % PGMEA, ASSUMPTION) + 1 ml EBR
t_all = dose / (g_s / 1e3)
row("G3 solvent per wafer (3 ml S1813 at 75 % PGMEA + 1 ml EBR)", f"{dose * 1e3:.2f}", "g", "")
row("G4 time to evaporate it at the 5 m/s rate", f"{t_all:.0f}", "s", "the lid stays closed and exhausted for the coat")
c_bound = dose * 1e3 / MW * VM20 / 30 / Q_ex
row("G5 bounding case: all of it in 30 s (physically far above the EPA rate)", f"{c_bound / LEL * 100:.0f}", "% LEL",
    "above 25 %: why the exhaust is proven (WET PERMIT) before V9/V10 can open")
gap_A = math.pi * (P.BOWL_ID / 1e3) * ((P.BOWL_ID - P.SKIRT_OD) / 2e3)
row("G6 inflow velocity through the skirt/bowl gap, lid closed", f"{Q_ex / gap_A:.1f}", "m/s",
    ">= 0.4 m/s containment criterion of WET-EXH-R01")
open_A = math.pi / 4 * (P.BOWL_ID / 1e3) ** 2
row("G7 inflow velocity over the open bowl, lid raised", f"{Q_ex / open_A:.2f}", "m/s",
    "below 0.4: no dispense with the lid open (lid switch in series with V9/V10)")
row("G8 share of the FFU supply (32-97 m3/h, ICD-07 7.4) taken by the coater exhaust", f"{15 / 97 * 100:.0f}-{15 / 32 * 100:.0f}",
    "%", "FRM-ENC balance must include it (open question Q4)")
duct_v = Q_ex / (math.pi / 4 * ((P.EXHAUST_D - 3) / 1e3) ** 2)
row("G9 duct velocity in the Ø32 PP stub", f"{duct_v:.1f}", "m/s", "")

# ================================================================= H
h("H  Power and heat (ELC-PWR-R06, DR-06, DR-10)")
P_mech = T_sp * w6000
P_el = P_mech / 0.95 / 0.75     # belt 0.95, motor+driver 0.75 (ASSUMPTION)
row("H1 peak mechanical power at the spindle (ramp at 6000 rpm)", f"{P_mech:.1f}", "W", "")
row("H2 peak electrical draw from the 24 V motion rail", f"{P_el:.0f}", "W", f"{P_el / 24:.1f} A")
P_run = T_run * w6000 / 0.95 / 0.75
row("H3 steady 6000 rpm draw", f"{P_run:.0f}", "W", "")
row("H4 lid valves, lock (24 V 0.5 A ASSUMPTION, pulsed), sensors", "<= 15", "W", "")
row("H5 seal friction heat at 6000 rpm (worst)", f"{T_seal * w6000:.0f}", "W",
    "steel seal block sinks it; PTFE seal rated > 200 C; outside the vapour space")
row("H6 hot surfaces (> 60 C) in the unit", "none expected", "", "motor case at <= 25 % duty: measure in 05 (DR-06, "
    "IEC 61010-1 10.1); no printed parts in the unit")
row("H7 voltage on the unit", "24", "V DC", "DR-10; SELV / ES1 (IEC 61010-1 6.3: <= 60 V DC in normal condition)")

# ================================================================= I
h("I  Mass and cost")
made = cad["made_parts_mass_g"] / 1e3
cots_mass = {"motor": P.MOTOR["mass_kg"], "cylinder": 0.25, "fasteners+fittings": 0.20, "pulleys+belt+bearings": 0.06,
             "reservoirs, bottles, tubing": 0.15, "sensors, lock, switch": 0.12, "standoffs": 0.06}
m_tot = made + sum(cots_mass.values())
row("I1 made parts (CAD volumes x density)", f"{made:.2f}", "kg", "")
row("I2 bought parts on the station (ASSUMPTIONS, catalogue classes)", f"{sum(cots_mass.values()):.2f}", "kg", "")
RES.append(check("I3 station mass (dry)", f"{m_tot:.2f}", "<= 5 kg ICD-01 CTS allocation (ADR-0021)", "kg",
                 m_tot <= 5))
cost = 0.0
with open(HERE.parent / "bom.csv") as f:
    rows_ = list(csv.DictReader(f))
for r in rows_:
    if r["unit_cost_usd"]:
        cost += float(r["unit_cost_usd"]) * float(r["qty"])
row("I4 BOM cost (bom.csv, listings + estimates)", f"{cost:.0f}", "USD",
    "plan 9 'coat + wet + cure' line 840-1470 USD (ADR-0021 H6) shared by CTS-SPN, WET-BNC, WET-EXH, CUR-HOT")

# ================================================================= J
h("J  Cycle time per wafer (SYS-010)")
steps = [("arm approach + place (ICD-03 speeds)", 20), ("lid down", 1.5), ("resist dispense 2 ml", 5), ("spread 500 rpm", 5),
         ("ramp + spin 4640 rpm", 31.5), ("EBR at 1000 rpm, 0.5 ml", 6), ("dry 2000 rpm", 10), ("stop + index", 3),
         ("lid up", 1.5), ("arm pick + retreat", 20)]
for nm, s in steps:
    row(f"J1 {nm}", f"{s:.1f}", "s", "")
row("J2 total", f"{sum(s for _, s in steps):.0f}", "s", "vs SYS-010 8 h for TV-1: < 0.4 %")

# ================================================================= summary
h("Summary")
row("checks passed", f"{sum(RES)}/{len(RES)}", "", "")
