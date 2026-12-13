#!/usr/bin/env python3
"""PGM-RSK (MCORE-63) supporting calculations for ADRs and the risk register.

Run:  python3 00-program/decisions/calcs/pgm_rsk_calcs.py > 00-program/decisions/calcs/pgm_rsk_calcs.out.txt

Every input is either taken from plan.md (cited by section / requirement ID), from a public
datasheet or handbook value (cited inline), or is a planning ASSUMPTION (marked ASSUMPTION and
listed as UNVERIFIED in calcs/README.md). Change an input here, re-run, and update the ADR/risk
that quotes the result.
"""
import math

def h(title):
    print(f"\n## {title}")

def row(name, value, unit="", note=""):
    print(f"  {name:<58} {value:>12} {unit:<8} {note}")

# --------------------------------------------------------------------------------------------
h("C1 Arm vs micron work (ADR-0001)")
reach_mm = 600.0                     # typical lever arm inside the cell (plan 3.1: work radius <= 480 mm, arm reach 767 mm)
err_um = 1.0
ang_rad = math.atan(err_um * 1e-3 / reach_mm)
row("joint angle error giving 1 um at 600 mm", f"{ang_rad*206264.8:.2f}", "arcsec")
cte_al = 23.1e-6                     # 6061-T6, 23.6e-6/K (ASM MatWeb); 23.1e-6 pure Al (CRC). Use 23.1e-6.
row("thermal growth of 600 mm aluminium link per K", f"{cte_al*reach_mm*1e3:.1f}", "um/K")
row("arm repeatability (plan 1.2 / 6.2) vs need", "±200 / ±1", "um", "ratio 200x")

# --------------------------------------------------------------------------------------------
h("C2 Placement field geometry (ADR-0002, ADR-0011)")
travel = 50.0                        # PRS-CXY-R01
offset = 22.0                        # plan 6.1 tool geometry / PRS-T4N
# Wafer coordinate under a fixed tool at lateral position t, stage displacement s in [-25, 25]: p = t - s
opt = (-travel/2, travel/2)
noz = (offset - travel/2, offset + travel/2)
lo, hi = max(opt[0], noz[0]), min(opt[1], noz[1])
row("patterning field along nozzle-offset axis", f"[{opt[0]:.0f}, {opt[1]:.0f}]", "mm")
row("reachable under nozzle along offset axis", f"[{noz[0]:.0f}, {noz[1]:.0f}]", "mm")
row("placement field = intersection", f"{hi-lo:.0f} x {travel:.0f}", "mm", f"centre at {(hi+lo)/2:+.0f} mm from wafer centre")
tv = 20.0; gap = 5.0                 # PRC-TVY-R02 TV-1 fits 20 x 20; ASSUMPTION 5 mm street between sites
row("TV-1 sites (20 mm + 5 mm street) in placement field", f"{int((hi-lo+gap)//(tv+gap))} x {int((travel+gap)//(tv+gap))}", "sites")
row("TV-0 coupons (20 mm + 5 mm street) in 50 x 50 field", f"{int((travel+gap)//(tv+gap))} x {int((travel+gap)//(tv+gap))}", "sites")
corner_r = math.hypot(travel/2, travel/2)
row("field corner radius vs chuck seat radius (PRS-CHK-R01 Ø80)", f"{corner_r:.1f} / 40", "mm", "corners supported")

# --------------------------------------------------------------------------------------------
h("C3 Arm work radius to station points (risk R29)")
base = (480.0, 400.0)                # plan 3.1
r_work = 480.0                       # plan 3.1
pts = {
    "WIO centre (165, 75)": (165, 75), "WIO front-left corner (0, 0)": (0, 0),
    "RCK centre (125, 225)": (125, 225), "CUR centre (125, 425)": (125, 425),
    "WET centre (165, 700)": (165, 700), "WET far corner (0, 850)": (0, 850),
    "CTS centre (475, 750)": (475, 750), "PRS centre (810, 575)": (810, 575),
    "PRS far corner (1000, 850)": (1000, 850), "FDR centre (810, 150)": (810, 150),
}
for k, (x, y) in pts.items():
    d = math.hypot(x - base[0], y - base[1])
    row(k, f"{d:.0f}", "mm", "OK" if d <= r_work else "OUTSIDE 480 mm")

# --------------------------------------------------------------------------------------------
h("C4 Microscope resolution vs PRS-OPT-R03 (Proposed plan change P4)")
lam = 0.590                          # um, PRS-OPT-R04 amber LED
na = 0.28                            # PRS-OPT-R01 (Mitutoyo M Plan Apo 10x: NA 0.28, WD 33.5 mm, f 20 mm)
px = 3.45 / 10.0                     # PRS-OPT-R02
row("Rayleigh limit 0.61 λ/NA", f"{0.61*lam/na:.2f}", "um")
row("incoherent cut-off period λ/(2NA)", f"{lam/(2*na):.2f}", "um")
row("coherent (σ→0) cut-off period λ/NA", f"{lam/na:.2f}", "um")
row("camera Nyquist period 2 px", f"{2*px:.2f}", "um")
def usaf(g, e):
    return 2 ** (g + (e - 1) / 6.0)  # lp/mm, USAF 1951 definition
for g, e in [(8, 3), (8, 6), (9, 4)]:
    f = usaf(g, e)
    row(f"USAF G{g}E{e}", f"{f:.0f} lp/mm", "", f"period {1000/f:.2f} um, line {500/f:.2f} um")
row("FOV (2448 x 2048 px Sony IMX264 class)", f"{2448*px/1000:.2f} x {2048*px/1000:.2f}", "mm")

# --------------------------------------------------------------------------------------------
h("C5 Scribe mechanics (ADR-0008, risk R2/R17)")
t_resist = 1.3                       # um, CTS-SPN-R05
H_resist = 0.3                       # GPa, ASSUMPTION (novolac resist nanoindentation hardness 0.2-0.4 GPa)
for R in (2.0, 5.0):                 # PRS-T1S tip radius 2-5 um
    a = math.sqrt(2 * R * t_resist - t_resist ** 2)      # contact radius of sphere at depth = resist thickness
    A_front = math.pi * a * a / 2.0                       # sliding: front half of projected contact
    F = H_resist * 1e9 * A_front * 1e-12 * 1e3            # mN
    row(f"tip R={R:.0f} um: line width at resist bottom", f"{2*a:.1f}", "um")
    row(f"tip R={R:.0f} um: force to clear resist (H·A_front)", f"{F:.1f}", "mN", "±10 % = ±" + f"{0.1*F:.2f} mN")
row("PRS-T1S-R01 force resolution", "0.5", "mN", "> ±10 % band at low set-points")
k_lo, k_hi = 50.0, 200.0             # N/m, PRS-T1S-R03
row("flexure deflection for 0.1 mN at 50 / 200 N/m", f"{0.1e-3/k_lo*1e6:.1f} / {0.1e-3/k_hi*1e6:.1f}", "um")
row("flexure deflection at 300 mN stop, 50 N/m", f"{0.3/k_lo*1e3:.1f}", "mm")
# passes to open a 20 um gap
for w in (3.0, 8.0):
    overlap = 0.3                    # ASSUMPTION 30 % overlap between adjacent passes
    n = math.ceil((20.0 - w) / (w * (1 - overlap))) + 1
    row(f"passes for 20 um gap with {w:.0f} um line, 30 % overlap", f"{n}", "")
outline_mm = 600.0                   # ASSUMPTION: TV-1 (555 blinker, ~15 nets) isolation outline length
for n, v in ((4, 1.0), (4, 5.0), (10, 1.0), (10, 5.0)):
    L = outline_mm * n / 1000
    row(f"TV-1 scribe: {n} passes at {v:.0f} mm/s", f"{L:.1f} m", "", f"{L*1000/v/60:.0f} min; wafers per 50 m tip: {50/L:.0f}")

# --------------------------------------------------------------------------------------------
h("C6 Thin-film resistance (ADR-0010, risk R5)")
rho_au_film = (2.4e-8, 3.0e-8)       # Ω·m, ASSUMPTION thin-film (bulk 2.21e-8, CRC Handbook) +10…+35 %
t_au = 200e-9                        # plan 14 #2
for rho in rho_au_film:
    Rs = rho / t_au
    row(f"Au sheet resistance (ρ={rho:.1e})", f"{Rs:.3f}", "Ω/sq")
Rs = rho_au_film[1] / t_au
for w_um, L_mm in ((20, 20), (200, 20), (500, 20)):
    sq = L_mm * 1e3 / w_um
    row(f"trace {w_um} um x {L_mm} mm", f"{sq*Rs:.1f}", "Ω", f"{sq:.0f} squares")
I = 0.020; V = 5.0                   # ASSUMPTION TV-1 supply 5 V, 20 mA (555 + LED)
drop = (20e3 / 200) * Rs * I * 2     # supply + return, 200 um x 20 mm each
row("TV-1 supply+return drop, 200 um x 20 mm each, 20 mA", f"{drop*1000:.0f} mV", "", f"{100*drop/V:.1f} % of 5 V (SW-CAM-R03 limit 5 %)")

# --------------------------------------------------------------------------------------------
h("C7 Isolation measurement vs relay leakage (risk R18)")
V_iso = 10.0; R_iso = 1e9            # SYS-009 / ELC-TMB-R02
I_iso = V_iso / R_iso
leak = 1e-9                          # ELC-TMB-R03 leakage <= 1 nA
row("current at 1 GΩ, 10 V", f"{I_iso*1e9:.0f}", "nA")
row("error from 1 nA leakage", f"{100*leak/I_iso:.0f}", "%", "SYS-009 asks ±1 %")
row("leakage allowed for ±1 % at 1 GΩ", f"{0.01*I_iso*1e12:.0f}", "pA")

# --------------------------------------------------------------------------------------------
h("C8 Electrical power budget vs SYS-018 1.2 kW (risk R15)")
rails = {"24 V motion/arm": 600, "24 V heaters": 480, "12 V fans/valves": 100, "5 V logic": 50}  # ELC-PWR-R02
cap = sum(rails.values())
row("sum of DC rail capacities", f"{cap}", "W")
eff = 0.90                           # ASSUMPTION typical 24 V DIN-rail PSU efficiency at full load
row("AC input if all rails at rating (η=0.90)", f"{cap/eff:.0f}", "W", "before any AC loads")
heaters = 250 + 250                  # CTS-HOT-R03 ≤ 250 W; CUR-HOT-R01 = second instance
row("CTS-HOT + CUR-HOT heater rating vs heater rail", f"{heaters} / {rails['24 V heaters']}", "W", "over rail if both full on")
ac = {"PC (N100 class)": 30, "vacuum pump": 150, "compressor": 300, "extraction fan": 60, "FFU": 60}  # ASSUMPTION
row("assumed AC loads outside DC rails", f"{sum(ac.values())}", "W", "UNVERIFIED (PGM-BOM to quote)")
# realistic peak: heaters ramping both + arm moving + stages + AC loads
peak_dc = 500 + 150 + 60 + 40 + 20   # heaters, arm (ASSUMPTION 150 W moving), stages, fans/valves, logic
row("plausible simultaneous peak (DC/η + AC)", f"{peak_dc/eff + sum(ac.values()):.0f}", "W", "vs 1200 W")

# --------------------------------------------------------------------------------------------
h("C9 Air balance: FFU supply vs wet extraction (risk R14)")
ffu_area = 0.30 * 0.30               # FRM-ENC-R03 ~300 x 300 mm
for v in (0.1, 0.3):
    row(f"FFU supply at {v} m/s", f"{ffu_area*v*3600:.0f}", "m³/h")
ext = 120.0                          # WET-EXH-R02 ≥ 120 m³/h
row("wet extraction (minimum)", f"{ext:.0f}", "m³/h", "> FFU max → cell runs negative vs room")
row("max wet access opening at 0.4 m/s with 120 m³/h", f"{ext/3600/0.4:.3f}", "m²", f"= {math.sqrt(ext/3600/0.4)*1000:.0f} mm square")

# --------------------------------------------------------------------------------------------
h("C10 Acetone vapour in the wet sub-enclosure (risk R13)")
vol_ml = 5.0                         # WET-BNC-R02 puddle 3-5 ml
rho_ac = 0.784; M_ac = 58.08         # g/ml, g/mol (CRC)
Vm = 24.47                           # L/mol at 25 °C, 1 atm
vap_L = vol_ml * rho_ac / M_ac * Vm
row("vapour from one 5 ml acetone puddle (25 °C)", f"{vap_L:.2f}", "L")
LEL = 0.025                          # acetone LEL 2.5 % v/v (NIOSH Pocket Guide)
for H_mm in (400, 600):              # ASSUMPTION wet sub-enclosure height; footprint plan 3.1 330 x 300 mm
    V = 0.33 * 0.30 * H_mm / 1000 * 1000  # litres
    row(f"mean conc. in 330x300x{H_mm} mm closed zone", f"{100*vap_L/V:.1f}", "% v/v", f"LEL 2.5 % → {'ABOVE' if vap_L/V > LEL else 'below'}")
row("dilution with 120 m³/h if evaporated over 60 s", f"{100*vap_L/1000/(ext/60):.2f}", "% v/v", "well below LEL while extraction runs")

# --------------------------------------------------------------------------------------------
h("C11 Hotplate heat-up (cross-check CTS-HOT-R04)")
m = 0.150 * 0.150 * 0.012 * 2700     # kg, 6061 plate CTS-HOT-R01
cp = 896                             # J/kgK 6061 (MatWeb)
for T, P in ((115, 250), (150, 250)):
    t = m * cp * (T - 25) / P
    row(f"25 → {T} °C at {P} W, no losses", f"{t/60:.1f}", "min", "≤ 8 min OK" if t < 480 else "")

# --------------------------------------------------------------------------------------------
h("C12 Cell air temperature rise from internal heat (risk R16)")
rho_air, cp_air = 1.2, 1005
for P in (100, 300):                 # ASSUMPTION internal dissipation (hotplate losses, motors, drivers, lighting)
    for Q in (ffu_area*0.3, ext/3600):
        row(f"{P} W into {Q*3600:.0f} m³/h of air", f"{P/(rho_air*cp_air*Q):.1f}", "K rise")

# --------------------------------------------------------------------------------------------
h("C13 Wafer budget for the program (risk R20)")
use = {  # ASSUMPTION planning numbers, per gate; resist can be stripped and re-coated, metal cannot
    "CTS spin curve + bake (re-coatable)": 2,
    "M2 scribe/etch DOE on TV-0 (4 coupons/wafer)": 8,
    "M4 TV-1 bring-up": 5,
    "M5 10 consecutive TV-1 + 3 aborted": 13,
    "M5 TV-2": 2,
    "M6 beta acceptance 2 cells x 2": 4,
    "launch demo / video / samples": 3,
}
for k, v in use.items():
    row(k, f"{v}", "wafers")
row("total need vs plan 9 (25 wafers)", f"{sum(use.values())} / 25", "wafers", f"shortfall {sum(use.values())-25}")

# --------------------------------------------------------------------------------------------
h("C14 Owner workload (risk R24)")
units = 39                            # staged units (tools/gate_check.py reports 39)
reviews = units                       # one human design review each (plan 12.2)
weeks = 26
row("human design reviews over program", f"{reviews}", "", f"{reviews/weeks:.1f} per week average; most fall in S02-S06")
row("reviews per week if concentrated in S02-S06 (10 weeks)", f"{0.8*reviews/10:.1f}", "per week", "ASSUMPTION 80 % of units reviewed by M3")

# --------------------------------------------------------------------------------------------
h("C15 Wafer mass (cross-check ARM-INT-R03 '100 g wafer')")
m_w = math.pi * 5.0 ** 2 * 0.0525 * 2.329   # g, Ø100 mm, 525 um, Si 2.329 g/cm³
row("4-inch Si wafer, 525 um", f"{m_w:.1f}", "g")
row("chuck (PRS-CHK-R02) + wafer vs PRS-FST-R04 150 g", f"{90 + m_w:.0f} / 150", "g")
