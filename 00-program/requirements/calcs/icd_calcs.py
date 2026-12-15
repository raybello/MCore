#!/usr/bin/env python3
"""PGM-REQ (MCORE-61) interface and budget calculations.

Every derived number quoted in 00-program/requirements/system-requirements.md and
00-program/interfaces/ICD-0x-*.md comes from this script. Run:

    python3 00-program/requirements/calcs/icd_calcs.py > 00-program/requirements/calcs/icd_calcs.out

Inputs are plan.md requirement values (cited by ID) or stated assumptions marked ASSUME.
Standard library only.
"""
from math import pi, sqrt, sin, cos, radians, degrees, asin

G = 9.81  # m/s^2


def h(title):
    print(f"\n## {title}")


def row(name, value, unit="", note=""):
    print(f"{name:<58} {value:>12} {unit:<6} {note}")


# ---------------------------------------------------------------- C1 deck grid
h("C1  ICD-01 deck grid (FRM-BAS-R01/R02, plan.md 3.1)")
deck_x, deck_y, pitch, first = 1000.0, 850.0, 25.0, 12.5  # 2 plates 500 x 850 side by side
nx = int((deck_x - 2 * first) // pitch) + 1
ny = int((deck_y - 2 * first) // pitch) + 1
row("grid columns (x = 12.5 ... 987.5)", nx)
row("grid rows (y = 12.5 ... 837.5)", ny)
row("total grid holes", nx * ny)
row("edge distance to plate split at x = 500", 500 - (first + pitch * 19), "mm", "hole at 487.5 / 512.5")
t_plate, d = 6.35, 6.0
row("M6 thread engagement in 6.35 mm plate / d", round(t_plate / d, 2), "x d", "aluminium guidance 1.5-2 d -> captive nut / insert preferred")
rho_al = 2.70e-3  # g/mm^3, 6061
m_deck = rho_al * deck_x * deck_y * t_plate / 1000
row("deck plate mass (6061, 2 plates)", round(m_deck, 1), "kg")
# H7/g6 fit, d = 8 mm (ISO 286: H7 0/+15 um, g6 -5/-14 um)
row("Ø8 H7/g6 locating fit, max clearance", 15 + 14, "um", "ISO 286-2 table values")
row("Ø8 H7/g6 locating fit, min clearance", 0 + 5, "um")

# ---------------------------------------------------------------- C2 dock vee geometry
h("C2  ICD-02 ball-on-two-pins vee (PRS-DCK-R01)")
R_ball, r_pin, theta = 3.0, 2.0, radians(45)  # Ø6 ball, Ø4 pins, 45° contact angle (ASSUME, standard Maxwell choice)
c = R_ball + r_pin
s = 2 * c * sin(theta)
row("pin centre spacing", round(s, 3), "mm")
row("gap between pins", round(s - 2 * r_pin, 3), "mm")
row("ball centre height above pin-centre plane", round(c * cos(theta), 3), "mm")
bc = 40.0
row("ball circle Ø (proposed)", bc, "mm")
row("ball-to-ball chord on Ø40 circle", round(bc * sin(radians(60)), 2), "mm")

# ---------------------------------------------------------------- C3 dock preload
h("C3  ICD-02 preload budget (PRS-DCK-R03: >= 3 x (weight + max process force), release <= 25 N)")
m_tool = 0.250  # kg, PRS-DCK-R07
W = m_tool * G
row("tool weight at 250 g", round(W, 2), "N")
seal_d = 3.0  # mm, effective O-ring seal diameter of a face-seal port (ASSUME, proposal)
p_air = 0.4  # MPa = 4 bar, PRS-T3D-R01 max
F_air = p_air * pi * (seal_d / 2) ** 2
row("air separating force, 4 bar on Ø3 effective seal", round(F_air, 2), "N")
F_air4 = p_air * pi * 2.0 ** 2
row("  same with Ø4 effective seal (for comparison)", round(F_air4, 2), "N")
needle_f = 0.10  # N per needle at 50 um over-travel, ASSUME (UNVERIFIED, TBD-PRS-T2P)
tools = {
    "scribe (overload stop 300 mN, PRS-T1S-R08)": 0.300,
    "probe (16 needles x 0.10 N ASSUME)": 16 * needle_f,
    "dispense (air 4 bar on seal)": F_air,
    "nozzle (1.0 N place PRS-T4N-R03 + blow-off on seal)": 1.0 + F_air,
}
worst = 0
for k, f in tools.items():
    need = 3 * (W + f)
    worst = max(worst, need)
    row(f"required preload, {k}", round(need, 2), "N")
row("worst-case required preload", round(worst, 2), "N")
row("proposed magnet preload at seated gap", "20 +/- 2", "N")
row("release force = preload_max + weight", round(22 + W, 2), "N", "<= 25 N OK")

# ---------------------------------------------------------------- C4 tool ID resistors
h("C4  ICD-02/04 resistor tool ID (10 k pull-up to 3.3 V, ADC on ID pin)")
vref, rpu = 3.3, 10e3
ids = [("1 scribe", 1.0e3), ("2 probe", 2.2e3), ("3 dispense", 4.7e3), ("4 nozzle", 10e3),
       ("5 wafer fork", 22e3), ("6 teach pin tool", 47e3), ("none (open)", None)]
prev = None
for name, r in ids:
    v = vref if r is None else vref * r / (r + rpu)
    gap = "" if prev is None else f"step {v - prev:.3f} V"
    row(f"tool {name} R = {r if r else 'open'} ohm", round(v, 3), "V", gap)
    prev = v
# worst case with 1 % resistors
lo = vref * 1.0e3 * 0.99 / (1.0e3 * 0.99 + rpu * 1.01)
row("tool 1 min with 1 % parts", round(lo, 3), "V")

# ---------------------------------------------------------------- C5 wafer & paddle
h("C5  ICD-03 wafer / paddle geometry (SYS-002, DR-04, ARM-WEE-R01/R02)")
r_w, excl = 50.0, 3.0
flat_len = 32.5  # SEMI M1 100 mm primary flat (UNVERIFIED: confirm on supplier spec)
row("primary flat distance from centre", round(sqrt(r_w**2 - (flat_len / 2) ** 2), 2), "mm")
row("edge-exclusion annulus", f"{r_w - excl}-{r_w}", "mm r")
t_w = 0.525  # mm, mid of 500-550 um
m_w = pi * (r_w / 10) ** 2 * (t_w / 10) * 2.33
row("wafer mass (Ø100, 525 um, Si 2.33 g/cm3)", round(m_w, 2), "g", "ARM-INT-R03 uses 100 g: very conservative")
span, seat = 86.0, 80.0
row("radial clearance seat edge -> tine inner edge", (span - seat) / 2, "mm", ">= DR-03 capture 1.5 mm")
row("wafer overhang beyond tine inner edge", r_w - span / 2, "mm")
x_pad, r_pad = 45.5, 48.5
y_pad = sqrt(r_pad**2 - x_pad**2)
row("tine pad centre (x, y)", f"±{x_pad}, {y_pad:.1f}", "mm", "r = 48.5 inside exclusion")
row("root pad centre (x, y)", f"0, -{r_pad}", "mm")
centroid_y = (2 * y_pad - r_pad) / 3
row("pad-triangle centroid y (wafer CG at 0)", round(centroid_y, 2), "mm", "CG inside triangle -> stable")
cas_pitch = 4.76  # mm, 3/16 in, common 100 mm cassette pitch (UNVERIFIED: measure chosen cassette)
gap = cas_pitch - t_w
row("cassette slot free height (pitch - wafer)", round(gap, 2), "mm")
row("free height left around 3 mm paddle (total)", round(gap - 3.0, 2), "mm", "tight -> see ICD-03 open issue")

# ---------------------------------------------------------------- C6 DFT array
h("C6  ICD-05 pad array and probe touchdown budget (SYS-008, PRS-T2P)")
pitch_um, pad = 300, 150
row("array outline X (8 pads)", 7 * pitch_um + pad, "um")
row("array outline Y (2 rows)", 1 * pitch_um + pad, "um")
half = pad / 2
tipxy, reg, tip_r = 10, 5, 10  # PRS-T2P-R02, SYS-006, PRS-T2P-R01
row("allowance for scrub + margin per side", half - tipxy - reg - tip_r, "um", "scrub length TBD-PRS-T2P")
row("FOV width (PRS-OPT-R02) vs array X", 850, "um", "array > FOV -> local fiducials needed")

# ---------------------------------------------------------------- C7 utilities
h("C7  ICD-07 utilities")
p_atm = 101.3
row("vacuum supply -70 kPa(g) absolute", round(p_atm - 70, 1), "kPa a")
row("margin to chuck hold-down 60 kPa (PRS-CHK-R04)", 70 - 60, "kPa")
Q = 120 / 3600  # m3/s, WET-EXH-R02
A_duct = pi * 0.05**2
row("duct velocity, 120 m3/h in Ø100", round(Q / A_duct, 2), "m/s")
row("max wet access opening at 0.4 m/s face velocity", round(Q / 0.4, 4), "m2")
A_ffu = 0.3 * 0.3
for v in (0.1, 0.3):
    row(f"FFU supply at {v} m/s over 300 x 300 mm", round(A_ffu * v * 3600, 1), "m3/h")
row("FFU supply deficit vs extraction at 0.3 m/s", round(120 - A_ffu * 0.3 * 3600, 1), "m3/h", "cell goes negative -> conflict with FRM-ENC-R03")
row("FFU velocity needed to supply 120 m3/h alone", round(Q / A_ffu, 2), "m/s")
# a precision regulator needs supply > outlet; ASSUME >= 0.5 bar headroom
row("max dispense pressure from 4.0 bar supply (0.5 bar headroom ASSUME)", 3.5, "bar", "PRS-T3D-R01 asks 0-4 bar")

# preliminary valve / sensor count against ELC-IOB-R04 (16 valves, 6 sensors)
valves = {
    "PRS chuck vacuum": 1, "dispense pressure pulse": 1, "dispense suck-back": 1,
    "nozzle vacuum": 1, "nozzle blow-off": 1, "wafer paddle vacuum": 1, "prealigner chuck vacuum": 1,
    "coater chuck vacuum": 1, "resist dispense": 1, "EBR solvent": 1, "wet chuck vacuum": 1,
    "wet chemistry lines (WET-BNC-R02)": 4, "wet N2/air knife": 1, "wet drain diverter (3 waste)": 2,
    "cure N2 purge": 1,
}
row("preliminary solenoid valve count", sum(valves.values()), "", "ELC-IOB-R04 provides 16")
sensors = ["vacuum supply", "air supply", "PRS chuck vac", "nozzle vac", "paddle vac", "prealigner vac",
           "coater vac", "wet chuck vac", "wet pressure pot"]
row("preliminary pressure/vacuum sensor count", len(sensors), "", "ELC-IOB-R04 provides 6")

# ---------------------------------------------------------------- C8 power
h("C8  SYS-018 power budget (ELC-PWR-R02)")
rails = {"24 V motion/arm": 600, "24 V heaters": 480, "12 V fans/valves": 100, "5 V logic": 50}
s_out = sum(rails.values())
row("sum of rail nameplate outputs", s_out, "W", "SYS-018 <= 1200 W peak")
eff = 0.90  # ASSUME typical PSU efficiency
row("AC input if all rails at nameplate, eta 0.90", round(s_out / eff), "W")
row("heater demand CTS-HOT 250 + CUR-HOT 250", 500, "W", "> 480 W heater rail if simultaneous")
row("AC budget for rails at 1200 W, eta 0.90", round(1200 * eff), "W DC")
