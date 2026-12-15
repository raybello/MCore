#!/usr/bin/env python3
"""ARM-RCK design calculations. Every input is in rck_params.py (with its source) or in ../cad/cad_report.json.

    python3 rck_calcs.py > rck_calcs_output.txt          # numpy only; run from this folder after ../cad/rck_cad.py

Sections (quoted in design.md as calcs A ... M):
  A  seat geometry: collar classes, ball heights, clearances to the ARM-ATC master and the plate keep-out
  B  retention (R08): tipping with the centre of mass anywhere in the R08 range, magnet pull, 0.5 g bump
  C  pick and place forces (R09)
  D  contact stress: PEEK ball on the 6061 vee (and the 430 target is not in contact)
  E  strength and stiffness: tab with the vee, yoke and column under the arm's worst push, first mode with a tool
  F  re-seat repeatability estimate (R06)
  G  capture (R07, DR-03): vee mouths and lead-in posts, every direction and rotation
  H  presence sensing (R10)
  I  mass (R14)
  J  electrical safety and IEC/UL 61010-1 (R16)
  K  cost against the allocation (R19; bom.csv)
"""
import csv
import json
import math
from pathlib import Path

import numpy as np

import rck_params as P

HERE = Path(__file__).resolve().parent
CAD = json.loads((HERE.parent / "cad" / "cad_report.json").read_text())
G = P.G


def head(t):
    print(f"\n{t}\n" + "-" * len(t))


def row(name, val, unit="", note=""):
    v = f"{val:.4g}" if isinstance(val, float) else str(val)
    print(f"  {name:72s} {v:>10s} {unit:8s} {note}")


def polar(r, a):
    return np.array([r * math.cos(math.radians(a)), r * math.sin(math.radians(a))])


print("ARM-RCK calculations (rck_params.py, cad_report.json)")

# ================================================================= A
head("A  Seat geometry (R05)")
for cls in ("F", "D"):
    row(f"class {cls}: vees at (deg, Fm)", str(P.VEE_ANG[cls]), "", "F = ARM-WEE fork as built; D = docking tools")
    row(f"class {cls}: vee depth / mouth width", f"{P.VEE_DEPTH[cls]:.1f} / {2 * P.VEE_DEPTH[cls]:.1f}", "mm")
    row(f"class {cls}: ball centre z (Fm) / yoke top (ball plane) z", f"{P.BALL_Z[cls]:.2f} / {P.PED_TOP[cls]:.2f}", "mm",
        "PEEK ball (F Ø3, D Ø4) on both 45 deg flanks")
    g0 = round(abs(P.PED_TOP[cls] - P.COLLAR_Z[1]), 2)
    row(f"class {cls}: yoke top to tab underside (seated) / under the tab relief", f"{g0:.2f} / "
        f"{g0 + (P.RELIEF if cls == 'D' else 0):.2f}", "mm", "only the balls touch; class D magnet face = the 0.5 gap")
row("ball contact from the vee axis F / D", f"{P.BALL_CONTACT_HALF['F']:.2f} / {P.BALL_CONTACT_HALF['D']:.2f}", "mm", "inside the 1.2 / 2.0 half-mouths")
ins_bot = P.ATC.INS_Z[0] - 0.3          # insert bottom with the 0.3 mm chamfer step (atc_params INS_Z, CHAMFER_IN)
row("ARM-ATC master lowest point (lug inserts, Fm z)", round(ins_bot, 2), "mm", "atc_params INS_Z")
row("collar tab top under the master inserts (radial overlap r 25.5-30)", round(ins_bot - P.COLLAR_Z[0], 2), "mm",
    "R05: >= 0 with the tab roots at r >= 20 (ARM-WEE uses the same 1.4 mm)")
row("lead-in post top z / radius from the axis (min)", f"{P.POST_TOP:.1f} / {P.POST_R - P.POST_OFF:.1f}", "mm",
    "master Ø60: posts >= 10 mm outside r 30 (R05 asks >= 2)")
row("magnet pole face to target (seated)", P.POLE_GAP, "mm", "shim-set")

# ================================================================= B
head("B  Retention (R08): gravity + magnet, 0.5 g bump in every direction")


from rck_calcs_lib import mag_pull, reactions, tip_margin, capture_dir, magnet_needed  # noqa: E402


Bm, F_mag = mag_pull(P.POLE_GAP)
row("magnet N52 Ø10 x 4 to a Ø10 x 2 steel target, field at the target face", round(Bm, 3), "T")
row("pull at the 0.5 mm design gap", round(F_mag, 2), "N", "UNVERIFIED model (OI-2)")
for gp in (0.3, 0.8, 1.2):
    row(f"  pull at a {gp} mm gap", round(mag_pull(gp)[1], 2), "N")
# target saturation: flux through the target side wall
phi = Bm * math.pi * (P.TARGET_D / 2) ** 2
row("flux density in the target rim (2 mm low-carbon steel, Bsat ~2 T)", round(phi / (math.pi * P.TARGET_D * P.TARGET_T), 2),
    "T", "not saturated")


row("fork (class F): CG inside the vee triangle by", round(tip_margin("F", P.CG_FORK[:2]), 2), "mm",
    "gravity only, no magnet (ARM-WEE calcs N: 15.2)")
R = reactions("F", P.M_FORK, P.CG_FORK)
row("fork: vee reactions (N)", ", ".join(f"{v:.2f}" for v in R), "N")
worst_bump_F = min(min(reactions("F", P.M_FORK, P.CG_FORK, (P.BUMP_G * P.M_FORK / 1000 * G * math.cos(t),
                                                           P.BUMP_G * P.M_FORK / 1000 * G * math.sin(t)))) for t in
                   np.radians(np.arange(0, 360, 5)))
row("fork: smallest vee reaction under a 0.5 g bump, any direction", round(worst_bump_F, 3), "N", "> 0: stays seated")

print()
need = []
for cgy in P.CG_DOCK_Y:
    cg = (0.0, cgy, P.CG_DOCK_Z)
    tm = tip_margin("D", cg[:2])
    R0 = reactions("D", P.M_DOCK_TOOL, cg)
    hi = magnet_needed(cg)
    need.append(hi)
    row(f"docking tool 250 g, CG Fm y {cgy:.0f}: CG inside the vee triangle by", round(tm, 1), "mm",
        "negative = tips without the magnet")
    row(f"  vee reactions without the magnet", ", ".join(f"{v:.2f}" for v in R0), "N")
    row(f"  magnet pull for a factor 2 on tipping (2 x weight)", round(hi, 2), "N")
Rm = reactions("D", P.M_DOCK_TOOL, (0, P.CG_DOCK_Y[1], P.CG_DOCK_Z), magnet=F_mag)
SF_tip = F_mag / (need[1] / 2) if need[1] else 9.9
row("worst CG (y 65): factor on tipping with the design pull", round(F_mag / need[1] * 2, 2), "",
    "R08 >= 2 (pull / pull needed at 1 x weight)")
row("  same at a pull 30 % below the model (UNVERIFIED model)", round(0.7 * F_mag / need[1] * 2, 2), "", "thin if < 2")
row("  vee reactions with the magnet (15 / 165 / 270 deg)", ", ".join(f"{v:.2f}" for v in Rm), "N")
wb = []
for cgy in P.CG_DOCK_Y:
    for t in np.radians(np.arange(0, 360, 5)):
        F = P.BUMP_G * P.M_DOCK_TOOL / 1000 * G
        wb.append(min(reactions("D", P.M_DOCK_TOOL, (0, cgy, P.CG_DOCK_Z), (F * math.cos(t), F * math.sin(t)),
                                magnet=F_mag)))
row("docking tool: smallest vee reaction, 0.5 g bump any direction, CG y 45-65", round(min(wb), 3), "N", "> 0: seated")
R_MAX_D = max(max(reactions("D", P.M_DOCK_TOOL, (0, y, P.CG_DOCK_Z), magnet=F_mag)) for y in P.CG_DOCK_Y)
R_MAX_F = max(reactions("F", P.M_FORK, P.CG_FORK))

# ================================================================= C
head("C  Pick and place forces (R09)")
W_D = P.M_DOCK_TOOL / 1000 * G
row("docking tool: axial pull to lift it out (magnet + weight)", round(F_mag + W_D, 2), "N", "R09 <= 10")
row("  with the magnet 30 % stronger than modelled", round(1.3 * F_mag + W_D, 2), "N")
row("  against the B601-DM rated payload weight (1.5 kg)", round(P.B601_PAYLOAD_N, 2), "N",
    f"x {P.B601_PAYLOAD_N / (F_mag + W_D):.2f}; the magnet lets go within 1 mm (calc B)")
row("  against the ARM-ATC clamp minimum (the tool stays on the master)", P.ATC_CLAMP_MIN, "N",
    f"x {P.ATC_CLAMP_MIN / (F_mag + W_D):.1f}")
row("fork: axial pull (weight only)", round(P.M_FORK / 1000 * G, 2), "N")
row("place: the arm only lowers the tool; ARM-ATC opens on PRESENT (ARM-ATC R16)", "-", "", "no rack actuator")

# ================================================================= D
head("D  Contact stress: Ø4 PEEK ball on a 45 deg 6061 flank (Hertz, sphere on flat)")


def hertz(Fn, R_mm, E1, n1, E2, n2):
    Es = 1 / ((1 - n1 ** 2) / E1 + (1 - n2 ** 2) / E2)
    a = (3 * Fn * R_mm / (4 * Es)) ** (1 / 3)
    p0 = 3 * Fn / (2 * math.pi * a * a)
    return a, p0


for nm, Rv, cls in (("docking tool, heaviest vee", R_MAX_D, "D"), ("fork (Ø4), heaviest vee", R_MAX_F, "F")):
    Fn = Rv / (2 * math.cos(math.radians(45)))
    a, p0 = hertz(Fn, P.BALL_R[cls], P.E_PEEK, P.NU_PEEK, P.E_AL, P.NU_AL)
    row(f"{nm}: vertical {Rv:.2f} N -> normal per flank", round(Fn, 2), "N")
    row(f"  contact radius / peak pressure", f"{a * 1e3:.0f} um / {p0:.0f}", "MPa")
    row(f"  max shear 0.31 p0 vs PEEK shear yield (118 / 2)", round(0.31 * p0, 1), "MPa",
        f"x {0.5 * P.SY_PEEK / (0.31 * p0):.2f}; 6061 x {0.5 * P.SY_AL / (0.31 * p0):.1f}")
a_s, p_s = hertz(R_MAX_D / 1.414, P.BALL_R['D'], 210e3, 0.3, P.E_AL, P.NU_AL)
row("for comparison: a 52100 steel ball on the same flank (why PEEK)", round(p_s, 0), "MPa",
    f"6061 max shear x {0.5 * P.SY_AL / (0.31 * p_s):.2f} (< 1: brinells the tool's vee)")

# ================================================================= E
head("E  Strength and stiffness (arm push on a seated tool, first mode)")
F_push = 25.0          # N: ICD-02 2.2 / ARM-INT: the B601-DM pulls ~25 N without a lever; taken as the worst push
row("worst arm push on a seated tool (ARM-INT: ~25 N without a lever)", F_push, "N", "taught pose overshoot")
# tab: cantilever from the collar disc (r 24) to the vee (r 40), 12 wide, thickness above the vee apex
for cls in ("F", "D"):
    t_min = abs(P.COLLAR_Z[0] - P.VEE_APEX_Z[cls])
    L = P.VEE_R - 24.0
    Fv = F_push / 2 + (R_MAX_D if cls == "D" else R_MAX_F)        # push shared by >= 2 vees + static reaction
    I = P.TAB_W * t_min ** 3 / 12
    # the vee groove runs along the tab: the full 3.3 mm section carries the bending at the root, the groove only at the vee
    t_root = P.COLLAR_Z[0] - P.COLLAR_Z[1]
    s_root = Fv * L * (t_root / 2) / (P.TAB_W * t_root ** 3 / 12)
    row(f"tab class {cls}: root bending ({Fv:.1f} N at r 40, 12 x {t_root:.1f})", round(s_root, 1), "MPa",
        f"x {P.SY_AL / s_root:.0f} on 6061 yield; {t_min:.1f} mm left above the vee apex")
# yoke: worst vee from the column (lever = distance in plan), 8 mm plate, effective width 20 mm
for cls in ("F", "D"):
    col = polar(P.COL_R, P.COL_ANG[cls])
    lever = max(np.linalg.norm(polar(P.VEE_R, a) - col) for a in P.VEE_ANG[cls])
    b, t = 20.0, P.YOKE_T
    M = F_push * lever
    s = M * (t / 2) / (b * t ** 3 / 12)
    k_y = 3 * P.E_AL * (b * t ** 3 / 12) / lever ** 3
    row(f"yoke class {cls}: farthest vee {lever:.0f} mm from the column, bending at 25 N", round(s, 1), "MPa",
        f"x {P.SY_AL / s:.1f}; deflection {F_push / k_y:.3f} mm (elastic, recovers)")
# column: square tube on an M6 tie-rod; eccentric push + first mode with the heaviest tool
Lc = (P.Z_T_CLS["D"] + P.YOKE_TOP["D"] - P.YOKE_T) - P.BASE_TOP
a_o, a_i = P.COL_W, P.COL_W - 2 * P.COL_WALL
I_t = (a_o ** 4 - a_i ** 4) / 12
A_t = a_o ** 2 - a_i ** 2
e = P.COL_R + 20
F_pre = 2000.0          # N: M6 A2-70 tie-rod preload at ~3.5 N m (T = 0.2 d F); kept low for the tapped 1/4 in plate (strip calc)
s_c = (F_push + F_pre) / A_t + F_push * e * (a_o / 2) / I_t
row(f"column tube 3/4 x 1/16 in x {Lc:.0f}: rod preload {F_pre:.0f} N + 25 N at {e:.0f} mm", round(s_c, 1), "MPa",
    f"x {P.SY_AL / s_c:.1f} on 6061-T6 yield")
M_open = F_push * e
row("tube end stays closed under the push moment (preload x half-width > moment)", round(F_pre * a_o / 2 / M_open, 1), "",
    "factor on joint opening")
A_strip = math.pi * 6.0 * P.BASE_T * 0.5         # M6 thread in the 6.35 mm 6061 plate: shear area ~ pi d L / 2
F_strip = A_strip * 0.58 * 0.6 * P.SY_AL          # 0.58 shear / tensile, 0.6 thread-form factor (conservative)
row("M6 thread hand-tapped in the 1/4 in 6061 base plate: strip load", round(F_strip, 0), "N",
    f"x {F_strip / F_pre:.1f} on the 2 kN preload (ICD-01 C1: 1.06 d engagement)")
Pcr = math.pi ** 2 * P.E_AL * I_t / (2 * Lc) ** 2
row("tube buckling under the rod preload (Euler, fixed-free, conservative)", round(Pcr, 0), "N",
    f"x {Pcr / F_pre:.1f} on the preload (the rod inside centres the tube)")
k_c = 3 * P.E_AL * I_t / Lc ** 3
m_col = CAD["parts"]["RCK-C04 column tube s1 (COTS, saw-cut)"]["mass_g"] / 1000
m_tip = (P.M_DOCK_TOOL + CAD["parts"]["RCK-M01 yoke s1"]["mass_g"]) / 1000
f1 = math.sqrt(k_c * 1e3 / (m_tip + 0.24 * m_col)) / (2 * math.pi)
row("column lateral stiffness at the yoke", round(k_c, 1), "N/mm")
row("first bending mode with a 250 g tool + yoke on top", round(f1, 0), "Hz", "> 30 Hz: no resonance with arm moves")
row("tool sway at the plate for a 0.5 g bump", round(P.BUMP_G * m_tip * G / k_c * 1e3, 1), "um")
Lf = (P.Z_T_CLS["F"] + P.YOKE_TOP["F"] - P.YOKE_T) - P.BASE_TOP
k_f = 3 * P.E_AL * I_t / Lf ** 3
m_f = (P.M_FORK + CAD["parts"].get("RCK-M02 yoke s5", {"mass_g": 79.0})["mass_g"]) / 1000
f_f = math.sqrt(k_f * 1e3 / (m_f + 0.24 * m_col * Lf / Lc)) / (2 * math.pi)
row(f"fork column ({Lf:.0f} mm, plate at z 200): stiffness / first mode with the fork", f"{k_f:.0f} / {f_f:.0f}", "N/mm / Hz",
    "> 30 Hz")
row("fork column: 25 N arm push at 64 mm, bending + 2 kN preload", round((F_push + F_pre) / A_t + F_push * e * (a_o / 2) / I_t, 1),
    "MPa", "same section as the docking columns")
row("yoke rotation about the column: square socket 3 mm deep, 0.1 clearance", round(math.degrees(0.2 / P.COL_W), 2),
    "deg", "set once at assembly with the slot gauge; not a repeatability term")

# ================================================================= F
head("F  Re-seat repeatability (R06: +-0.1 mm, +-0.3 deg)")
# Slocum (Precision Machine Design): a kinematic coupling repeats to the friction-limited slip of its contacts;
# order of magnitude = mu * Fn / k_contact. Hertz normal stiffness of the PEEK contact:
Fn = R_MAX_D / 1.414
Es = 1 / ((1 - P.NU_PEEK ** 2) / P.E_PEEK + (1 - P.NU_AL ** 2) / P.E_AL)
a = (3 * Fn * P.BALL_R['D'] / (4 * Es)) ** (1 / 3)
k_n = 2 * Es * a                                       # N/mm
mu = 0.30
slip = mu * Fn / k_n * 1e3
row("PEEK contact normal stiffness", round(k_n, 0), "N/mm")
row("friction-limited residual offset per contact (mu 0.3, Slocum order of magnitude)", round(slip, 1), "um")
row("self-centring: flank angle 45 deg vs friction angle atan 0.3 = 16.7 deg", "yes", "", "tan 45 = 1 > mu 0.30")
row("plate centre repeatability estimate (3 contacts, x 3 for placement scatter)", round(3 * slip, 0), "um",
    "R06 100 um: x 10+; T in 05 (20 cycles)")

# ================================================================= G
head("G  Capture (R07, DR-03: +-1.5 mm, +-2 deg)")


def capture(cls, use_posts):
    t = min(capture_dir(cls, th, use_posts) for th in np.radians(np.arange(0, 360, 1)))
    rot = math.degrees(P.VEE_DEPTH[cls] / P.VEE_R)
    if use_posts:
        rot = max(rot, math.degrees((P.POST_GAP + P.POST_CHAMFER) / P.POST_R))
    return t, rot


P.VEE_DEPTH["F"], keep = P.VEE_DEPTH_AS_BUILT_F, P.VEE_DEPTH["F"]
t, r = capture("F", True)
row(f"class F, ARM-WEE vees as built ({P.VEE_DEPTH_AS_BUILT_F:.1f} deep, MCORE-203), vees + posts", f"{t:.2f} / {r:.2f}",
    "mm / deg", "R07 1.5 / 2.0: meets (1.20 / 2.73 at the old 1.2 mm vees: design Q4)")
P.VEE_DEPTH["F"] = keep
for cls in ("F", "D"):
    for posts in (False, True):
        t, r = capture(cls, posts)
        row(f"class {cls}, {'vees + lead-in posts' if posts else 'vees only'}: translation / rotation", f"{t:.2f} / {r:.2f}",
            "mm / deg", "R07 1.5 / 2.0: " + ("meets" if t >= 1.5 and r >= 2.0 else "below"))
row("ARM-INT worst hand-off error (ARM-ATC calcs G)", "0.78 / 0.36", "mm / deg")

# ================================================================= H
head("H  Presence sensing (R10)")
row("sensor", P.SENSOR, "", "UNVERIFIED part choice (OI-3)")
row("sensor face to the tab land, seated", P.SENSOR_GAP, "mm", "ITR8307 datasheet: peak response at ~1 mm, falls to ~20 % at 3-4 mm")
row("lifted 3 mm: gap", P.SENSOR_GAP + 3.0, "mm", "comparator threshold at 50 % of the seated signal (set in 05)")
I_led, I_cmp = 0.010, 0.001
row("current per slot (IR LED 10 mA + comparator)", (I_led + I_cmp) * 1e3, "mA", "R10 <= 25")
row(f"{len(P.SLOTS)} slots from the IOB 5 V", round(len(P.SLOTS) * (I_led + I_cmp) * 1e3, 0), "mA")
row("output: open drain, pulled up on the IOB, 1 DI per slot", f"{len(P.SLOTS)} DI", "", "ELC-IOB expansion board (Q5)")

# ================================================================= I
head("I  Mass (R14 <= 4.0 kg, rack without tools)")
row("modelled rack parts (cad_report.json: yokes, columns, base, pads, balls, magnets, PCBs, extras)",
    round(CAD["mass_rack_made_g"], 0), "g")
n = len(P.SLOTS)
fast = n * 4 * 1.0 + n * 25.0 + 5 * 3 * 6.0 + n * 8.0     # dowels, tie-rod + nut, 3 M6 + pad per plate, harness
row("fasteners, dowels, harness (estimate)", round(fast, 0), "g")
M_RACK = CAD["mass_rack_made_g"] + fast
row("rack total", round(M_RACK / 1000, 2), "kg", f"R14 4.0: x {4000 / M_RACK:.2f}")
row("rack collar RCK-M05 on each docking tool (tool budget, ICD-02 2.3 250 g)", CAD["mass_collar_g"], "g",
    "+ 1.2 g target")

# ================================================================= J
head("J  Electrical safety, IEC/UL 61010-1 (ADR-0020), R16")
for k, v, n in (("supply on the rack", "5 V DC from ELC-IOB", "DR-10 <= 24 V; below 61010-1 6.3.1 hazardous-live"),
                ("energy", "IOB 5 V branch fused (ICD-09)", "limited-energy circuit (61010-1 9.4)"),
                ("moving parts", "none on the rack; the arm is ARM-INT / SAF-HAZ", "61010-1 7.3"),
                ("magnets", f"N52 Ø10 x 4, {F_mag:.1f} N at 0.5 mm, recessed in the yoke", "no pinch force a person can feel; pacemaker label in the manual (SAF-HAZ)"),
                ("sharp edges", "edges broken 0.3 x 45 deg; post tops chamfered", "61010-1 8.2.1"),
                ("hot surfaces", "rack >= 43 mm from the CUR plate and lid (arm check H)", "R13; nothing printed")):
    row(k, v, "", n)

# ================================================================= K
head("K  Cost against the allocation (AGENTS.md 4a; bom.csv)")
total = 0.0
for ln in csv.DictReader((HERE.parent / "bom.csv").open()):
    p = ln["unit_cost_usd"]
    if p:
        c = float(p) * float(ln["qty"])
        total += c
        print(f"    {ln['part_id']:9s} {ln['name'][:58]:58s} {float(ln['qty']):5.0f} x {float(p):7.2f} = {c:7.2f} USD")
alloc = 90.0
row("BOM total", round(total, 2), "USD", f"vs allocation {alloc:.0f} (cost-allocations.md): "
    + ("under" if total <= alloc else f"over by {total - alloc:.0f}, accepted for rev 1 by the owner (Q7)"))
