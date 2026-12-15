#!/usr/bin/env python3
"""ARM-ATC design calculations (numpy only).   python3 atc_calcs.py > atc_calcs_output.txt

Sections (quoted in design.md as calcs A ... L):
  A  load cases at interface T            B  clamp force and margins       C  strength
  D  latch drive torque and time          E  fail-safe (power loss)        F  repeatability (pins in radial slots)
  G  capture (DR-03)                      H  cycle life                    I  mass and payload
  J  electrical pass-through and ID       K  pneumatic pass-through        L  IEC/UL 61010-1 and safety margins
Inputs: atc_params.py (design values), ../cad/cad_report.json (CAD volumes and masses), ICD-02/04, ARM-INT design.
"""
import itertools
import json
import math
from pathlib import Path

import numpy as np

import atc_params as P

HERE = Path(__file__).resolve().parent
CAD = json.loads((HERE.parent / "cad" / "cad_report.json").read_text())
FLAGS = []


def h(t):
    print(f"\n{t}\n" + "-" * len(t))


def row(name, val, unit="", note=""):
    print(f"  {name:62s} {val:>12s} {unit:6s} {note}")


def margin(name, have, need, thin=1.5, unit="N", note=""):
    sf = have / need
    tag = "OK" if sf >= thin else ("THIN" if sf >= 1.0 else "FAIL")
    if tag != "OK":
        FLAGS.append(f"{name}: {have:.3g} vs {need:.3g} {unit} (x{sf:.2f}, {tag})")
    row(name, f"{have:.3g}/{need:.3g}", unit, f"factor {sf:.2f} {tag} {note}")
    return sf


# ================================================================= A
h("A  Load cases at interface T (forces trying to separate the tool plate from the master)")
F_int = P.SPRING_PIN_N * P.SPRING_PIN_F + P.SEAL_F
row("internal: 12 spring pins x 0.30 N + 2 face seals 1.6 N", f"{F_int:.1f}", "N", "push the plate off (ICD-02 2.2/2.4)")
F_R01 = P.M_PAYLOAD_R01 * P.ACC_R01_G * P.G * P.SF_R01
row("R01: 0.6 kg at 2 g, SF 3 (ICD-04 4.3)", f"{F_R01:.1f}", "N", "applied on the axis")
F_req_R01 = F_R01 + F_int
row("R01 clamp needed incl. internal forces", f"{F_req_R01:.1f}", "N")
# dock release: magnet pull acts at C, 60 mm from the plate centre on the plate's +Y (pin 1) side (ICD-02 2.10).
# Rigid plate on 3 pads; the lug clamp L acts on the axis; tipping about the pad opposite C (270 deg, y = -PAD_R).
yp = -P.PAD_R
ys = P.SPRING_PIN_STRIP_XY[1]
def L_nogap(F):
    """Clamp at which the two pads on the C side (y = +PAD_R/2) just unload (moments about the 270 pad)."""
    return (F * (P.DOCK_OFFSET - yp) + P.SPRING_PIN_N * P.SPRING_PIN_F * (ys - yp)
            + P.SEAL_F * (P.PORTS["U1"][1] - yp)) / (0 - yp)
L_straight = L_nogap(P.F_DOCK_STRAIGHT + P.M_TOOL_MAX * P.G)
row("dock straight lift 24.4 N + tool weight at C, 60 mm off: clamp for no gap", f"{L_straight:.1f}", "N",
    "fallback release (ICD-02 2.9 rule 6)")
# rocked release: the tool pivots on the ball 2-3 line (rel y +10); the interface sees the moment that holds the
# magnet: M = F_mag x 10 mm about that line, transferred by the arm through interface T at 70 mm
M_rock = 0.17
row("rocked release: wrist moment (ARM-INT design 4.4, ICD-02 2.9 rule 6)", f"{M_rock:.2f}", "N m",
    "force on the plate ~ M / 0.070 m")
F_rock_eq = M_rock / 0.070 + P.M_TOOL_MAX * P.G
L_rock = M_rock * 1e3 / (0 - yp) + F_rock_eq + F_int
row("rocked release (default): clamp for no gap", f"{L_rock:.1f}", "N", "moment 0.17 N m + 2.4 N + internal")
# lateral: tool weight at 2 g sideways with the CoG 60 mm below / 60 mm beside T (docking tool on its bracket)
F_lat = P.M_TOOL_MAX * P.ACC_R01_G * P.G
M_lat = F_lat * 0.060 + P.M_TOOL_MAX * P.G * 0.060
L_lat = (M_lat * 1e3) / (0 - yp) + F_int
row("2 g lateral + gravity, tool CoG 60 mm below and 60 mm beside T", f"{L_lat:.1f}", "N", "no-gap clamp")
# arm collision stop (ARM-INT R05): 2 m/s2 controlled stop, collision current limit -> take 20 m/s2 crash on the tool
F_crash = P.M_TOOL_MAX * 20.0
row("crash: 250 g tool at 20 m/s2 (10x the Cat 1 stop deceleration)", f"{F_crash:.1f}", "N", "strength case (C)")

# ================================================================= B
h("B  Clamp force from the wave spring (ring pushed down DELTA by the lug inserts when locked)")
F_lock_nom = P.SPRING_F0 + P.SPRING_K * P.DELTA
F_lock_min = P.SPRING_F0 - P.SPRING_F0_TOL + P.SPRING_K * (P.DELTA - P.DELTA_TOL)
F_lock_max = P.SPRING_F0 + P.SPRING_F0_TOL + P.SPRING_K * (P.DELTA + P.DELTA_TOL)
row("spring preload at the up-stop F0 (no tool)", f"{P.SPRING_F0:.0f} +-{P.SPRING_F0_TOL:.0f}", "N", "wave spring spec")
row("spring rate around the working height", f"{P.SPRING_K:.0f}", "N/mm")
row("locked compression DELTA (height stack +-0.08)", f"{P.DELTA:.2f}", "mm")
row("clamp locked: min / nominal / max", f"{F_lock_min:.0f}/{F_lock_nom:.0f}/{F_lock_max:.0f}", "N")
print()
margin("R01 hold (clamp min vs 35.3 N + internal)", F_lock_min, F_req_R01, thin=1.5)
margin("rocked dock release, no gap (default)", F_lock_min, L_rock, thin=1.5)
row("straight dock lift, no gap: NOT PERMITTED (PM review Q6, 3 deg rock mandatory)", f"{F_lock_min:.0f}/{L_straight:.0f}", "N",
    f"factor {F_lock_min / L_straight:.2f}; information only")
margin("2 g lateral, no gap", F_lock_min, L_lat, thin=1.5)
# beyond the no-gap load the ring tilts against the spring: opening at the C-side pads
k_tilt = P.SPRING_K * (P.RING_R_SHOULDER + 1.5) ** 2 / 2          # N mm / rad, spring around a ring of radius ~26.5
row("ring tilt stiffness on the spring (k r^2 / 2)", f"{k_tilt / 1e3:.1f}", "N m/rad")
M_excess = max(0.0, (L_straight - F_lock_min) * (0 - yp))
gap = M_excess / k_tilt * (P.PAD_R * 1.5)
row("straight lift with the minimum clamp: gap at the C-side pads", f"{gap * 1e3:.1f}", "um",
    "transient during the <= 1 s lift; pins stay engaged 4 mm")

# ================================================================= C
h("C  Strength (6061-T6 Sy 276 MPa: ASM / MatWeb; steel dowel ISO 8734 hardened)")
SY = {"6061": 276.0, "A2-70 M2": 450.0, "A2-70 M3": 450.0}
F_design = max(F_lock_max, F_lock_min + F_crash) * 1.0
row("design load on the bayonet (max clamp, or min clamp + crash)", f"{F_design:.0f}", "N", "shared by 3 lugs")
w_ins = math.radians(P.INS_W - P.RAMP_W) * 0.5 * (P.LUG_R[0] + P.LUG_R[1])      # dwell arc length at mid radius
overl = P.LUG_R[1] - P.INS_R[0]
t_lug = P.LUG_T
t_ins = P.INS_Z[1] - P.INS_Z[0] - P.CHAMFER_IN * 0.5
F1 = F_design / 3
for nm, t, sy in (("tool-plate lug (6061)", t_lug, SY["6061"]), ("lug insert (6061, Carvera rev 1)", t_ins, SY["6061"])):
    sig = 6 * F1 * (overl / 2) / (w_ins * t ** 2)
    margin(f"{nm} root bending, F/3 at overlap/2", sy, sig, thin=3.0, unit="MPa")
p_brg = F1 / (w_ins * overl)
margin("lug bearing pressure (6061 hard-anodised)", 0.5 * SY["6061"], p_brg, thin=3.0, unit="MPa", note="0.5 Sy limit")
As_m2 = 2.07   # mm2 stress area M2 (ISO 898-1)
margin("insert screws 2 x M2 A2-70 in tension (F/3)", 2 * As_m2 * SY["A2-70 M2"], F1, thin=3.0)
# ring section at the insert screws (6061): hoop/axial from the clamp is a direct tension through the ring wall
A_ring = math.pi * (P.RING_R_OUT ** 2 - P.RING_R_IN_LOW ** 2)
margin("ring wall axial tension (6061, 1.6 mm wall)", SY["6061"], F_design / A_ring, thin=3.0, unit="MPa")
# pins in shear: lateral crash load on one pin (pads friction ignored)
F_lat_crash = F_crash
A_pin = math.pi * P.PIN_D ** 2 / 4
margin("one Ø4 pin in shear, lateral crash 5 N (hardened, tau 0.6 x 1000 MPa)", 600 * A_pin, F_lat_crash, thin=3.0)
mu_hold = P.MU_PADS * F_lock_min
margin("pad friction holds the lateral 2 g load without loading the pins", mu_hold, F_lat, thin=1.5)
# flange bolts: 6 x M3 on Ø27, worst moment = straight dock lift at 60 mm + 2 g lateral
M_fl = (P.F_DOCK_STRAIGHT + P.M_TOOL_MAX * P.G) * P.DOCK_OFFSET / 1e3 + M_lat
F_bolt = (M_fl * 1e3) / (3 * P.FLANGE_BOLT_PCD / 2 * 0.75)          # 3 bolts on the tension side, mean lever 0.75 r
As_m3 = 5.03
row("flange moment, straight dock lift at 60 mm + lateral", f"{M_fl:.2f}", "N m")
margin("worst flange bolt M3 A2-70 (preload ignored)", As_m3 * SY["A2-70 M3"], F_bolt, thin=3.0)
# base posts: 3 x M3 carry the whole clamp reaction (spring on the base flange, ring stop on the housing)
margin("3 x M3 base-to-housing screws carry the clamp", 3 * As_m3 * SY["A2-70 M3"], F_lock_max, thin=3.0)

# ================================================================= D
h("D  Latch drive: ring torque along the stroke, crank (scotch yoke) and worm gearmotor")
alpha = math.atan(P.RAMP_RISE / (math.radians(P.RAMP_W) * 0.5 * (P.LUG_R[0] + P.LUG_R[1])))
r_m = 0.5 * (P.LUG_R[0] + P.INS_R[1]) / 1e3
row("ramp angle (0.50 rise over 12 deg at r 27)", f"{math.degrees(alpha):.2f}", "deg")


def ring_torque(phi, F_spring_end):
    """Ring torque [N m] at ring angle phi with a seated plate. Contact starts when the insert leading edge reaches
    the plate-lug trailing edge; on the ramp the ring is driven down (spring force rises to F0 + k*delta)."""
    c = P.insert_centre(phi)
    lead = c + P.INS_W / 2
    trail_lug = P.LUG_ANG[0] - P.LUG_W / 2
    on = lead - trail_lug                                   # deg of insert under the lug
    if on <= 0:
        return 0.0, "free", 0.0
    if on < P.RAMP_W:                                       # lug edge on the ramp
        z = max(0.0, P.RAMP_RISE * on / P.RAMP_W - (P.RAMP_RISE - P.DELTA))
        F = (F_spring_end + P.SPRING_K * z) if z > 0 else 0.0
        T = F * r_m * (math.tan(alpha) + P.MU_RAMP) / (1 - P.MU_RAMP * math.tan(alpha)) if z > 0 else 0.0
        T += F * 0.0265 * P.MU_SPRING_END
        return T, "ramp", F
    F = F_spring_end + P.SPRING_K * P.DELTA
    return F * r_m * P.MU_RAMP + F * 0.0265 * P.MU_SPRING_END, "dwell", F


psi_max = math.degrees(math.acos(-P.CRANK_E / P.MOTOR_AXIS_R))
worst = (0, 0, 0, 0)
print(f"  {'psi':>6s} {'phi':>6s} {'zone':>6s} {'F':>6s} {'T_ring':>7s} {'dphi/dpsi':>9s} {'T_motor':>8s}")
for psi in np.linspace(-psi_max, psi_max, 43):
    phi = P.phi_of_psi(psi)
    T, zone, F = ring_torque(phi, P.SPRING_F0 + P.SPRING_F0_TOL)
    d = (P.phi_of_psi(psi + 0.01) - P.phi_of_psi(psi - 0.01)) / 0.02
    Tm = T * max(d, 0.0)
    if Tm > worst[0]:
        worst = (Tm, psi, phi, T)
    if abs(round(psi) % 15) < 3 or zone == "ramp":
        print(f"  {psi:6.1f} {phi:6.2f} {zone:>6s} {F:6.1f} {T:7.3f} {d:9.3f} {Tm:8.4f}")
row("max motor torque (spring at F0 max, mu 0.10)", f"{worst[0]:.3f}", "N m", f"at psi {worst[1]:.0f}, phi {worst[2]:.1f}")
margin("gearmotor stall torque vs max demand (spec 0.60 N m, UNVERIFIED)", P.MOTOR_STALL_NM, worst[0], thin=3.0, unit="N m")
mu_hi = 0.20
T_hi = (P.SPRING_F0 + P.SPRING_F0_TOL + P.SPRING_K * P.DELTA) * r_m * (math.tan(alpha) + mu_hi) * 0.21
margin("same with mu 0.20 on the ramp (dry, worn)", P.MOTOR_STALL_NM, T_hi, thin=2.0, unit="N m")
t_stroke = (2 * psi_max / 360) / (P.MOTOR_RPM * P.MOTOR_V / 6.0 / 60)
row("crank travel OPEN -> LOCKED", f"{2 * psi_max:.0f}", "deg", "ring 30 deg")
row("stroke time at 5 V (30 rpm at 6 V, linear)", f"{t_stroke:.2f}", "s", "couple + latch check < 2 s (R12)")

# ================================================================= E
h("E  Fail-safe: what holds the tool with the motor unpowered (R05)")
T_back_dwell = 0.0
row("back-drive torque on the ring from the clamp in the dwell (flat, 0 deg)", f"{T_back_dwell:.2f}", "N m",
    "a flat dwell makes no torque; the lugs sit 2 deg inside the dwell at LOCKED")
d_dc = (P.phi_of_psi(psi_max + 0.01) - P.phi_of_psi(psi_max - 0.01)) / 0.02
row("crank at LOCKED: dphi/dpsi (dead centre)", f"{d_dc:.4f}", "", "a ring torque cannot turn the crank")
lead_angle = math.degrees(math.atan(0.5 * math.pi / (math.pi * 6.0)))   # m 0.5 single start, Ø6 worm (typical)
phi_f = math.degrees(math.atan(0.10))
row("worm lead angle (m 0.5, 1 start, Ø6 worm: typical micro worm gearbox)", f"{lead_angle:.2f}", "deg",
    f"< friction angle {phi_f:.1f} deg at mu 0.10: not back-drivable (UNVERIFIED part)")
row("independent holds in series", "3", "", "flat dwell, dead-centre crank, self-locking worm")
# vibration: ring would need a torque to leave the dwell; friction torque that holds it
T_hold = F_lock_min * r_m * P.MU_RAMP
row("friction torque holding the ring in the dwell (min clamp)", f"{T_hold:.3f}", "N m")
I_ring = 0.0216 * (0.030 ** 2 + 0.0284 ** 2) / 2
row("ring angular acceleration to slip it (no crank)", f"{T_hold / I_ring:.0f}", "rad/s2",
    "arm J6 max ~ 200 rad/s x 1/0.1 s = 2000 rad/s2 (URDF)")

# ================================================================= F
h("F  Repeatability tool-to-flange (R02): 3 pins Ø4 h6 in 3 radial slots 4 H7, pads lapped")
c_max = (P.H7[1] - P.H6[0])             # largest diametral clearance
c_min = (P.H7[0] - P.H6[1])
row("slot/pin clearance min / max", f"{c_min * 1e3:.0f}/{c_max * 1e3:.0f}", "um", "ISO 286-2 4 mm H7/h6")
# Each pin allows tangential play +-c/2; the plate motion (dx, dy, dth) satisfies |t_i . (d + dth x r_i)| <= c/2.
ang = np.radians(P.PIN_ANG)
r = P.PIN_PCD / 2
best_d, best_t = 0.0, 0.0
for s in itertools.product((-1, 1), repeat=3):
    A = np.array([[-math.sin(a), math.cos(a), r] for a in ang])
    x = np.linalg.solve(A, np.array(s) * c_max / 2)
    best_d = max(best_d, math.hypot(x[0], x[1]))
    best_t = max(best_t, abs(x[2]))
row("worst plate-centre shift (all pins at the clearance limit)", f"{best_d * 1e3:.1f}", "um")
row("worst plate rotation", f"{math.degrees(best_t) * 3600:.0f}", "arcsec", f"{best_t * 1e6:.0f} urad")
pad_flat = 0.005
tilt = pad_flat / (P.PAD_R * math.sqrt(3))
row("pad height scatter 5 um (lapped) -> tilt between re-seats <= ", f"{tilt * 1e6:.0f}", "urad", "re-seats on the same pads: repeats")
margin("R02 at the tool-plate centre (interface T, the requirement's reference)", 0.050, best_d + tilt * 0, thin=1.5,
       unit="mm", note=f"worst-case {best_d * 1e3:.1f} um")
margin("R02 rotation about the axis (ARM-ATC-R02b <= 0.6 mrad)", 0.6e-3, best_t, thin=1.0, unit="rad")
print("  Lever effect of the worst rotation (information for the ARM-INT capture budget, ARM-INT design R10):")
for nm, Lh, Lv in (("docking tool at C (60 mm), tool tip 90 mm below T", 60.0, 90.0),
                   ("fork wafer centre (ARM-INT 4.3: 170 ahead, 60 below the flange)", 170.0, 95.0)):
    e = best_d + best_t * Lh + tilt * Lv
    row(f"  worst-case error at the {nm}", f"{e * 1e3:.0f}", "um",
        f"ARM-INT budget sum 0.78 -> {0.78 - 0.05 + e:.2f} mm vs capture 1.5")
row("RSS-style typical (clearance random, half the worst)", f"{best_d / 2 * 1e3:.1f}", "um", "plate centre")
print("  Note: the clamp preloads the plate on its 3 pads, so Z and tilt repeat to the pad lapping; in-plane play is the"
      " pin/slot clearance. The ring's sliding friction turns the plate in the latch direction while it locks, which"
      " tends to put every pin on the same flank (typical far below the worst case); measured in 05 (50 cycles).")
row("Carvera capability for a 4 H7 slot (+12 um)", "marginal", "", "mill 3.95, finish to a Ø4.000 go / Ø4.012 no-go gauge pin (build plan)")

# ================================================================= G
h("G  Capture (DR-03: +-1.5 mm and +-2 deg before anything binds)")
radial = (P.INS_R[0] - P.TP_R) + P.CHAMFER_IN
row("radial: ring insert bore r 25.5 over plate r 25.0 + 2.0 x 45 deg chamfer", f"{radial:.2f}", "mm", "")
margin("radial capture", radial, 1.5, thin=1.0, unit="mm")
tip_r = P.PIN_D / 2 - P.PIN_CONE * math.tan(math.radians(30))
tang = (P.SLOT_W / 2 - tip_r) + 0.5
row("tangential at the pin: slot half-width - tip radius + 0.5 slot chamfer", f"{tang:.2f}", "mm")
ang_capture = math.degrees(tang / (P.PIN_PCD / 2))
margin("angular capture at the pins (Ø40)", ang_capture, 2.0, thin=1.0, unit="deg")
gap_deg = min(abs((P.LUG_ANG[0] - P.LUG_W / 2) - (P.insert_centre(P.PHI_OPEN) + P.INS_W / 2)),
              abs((P.insert_centre(P.PHI_OPEN) + 120 - P.INS_W / 2) - (P.LUG_ANG[0] + P.LUG_W / 2)))
margin("angular: plate lug passes the OPEN ring inserts", gap_deg, 2.0, thin=1.0, unit="deg")
row("order of engagement on descent: ring chamfer (z -6.1) before the pin cones touch the slots (z -4.3)",
    f"{-6.1:.1f}/{P.TP_BOT:.1f}", "mm", "the rim centres first, then the pins clock the plate")

# ================================================================= H
h("H  Cycle life (R06: >= 20 000 couple/decouple cycles)")
margin("spring pins (ICD-02 2.4 spec >= 100 k)", P.SPRING_PIN_CYCLES, P.CYCLES_REQ, thin=2.0, unit="cyc")
run_h = P.CYCLES_REQ * 2 * t_stroke / 3600
row("gearmotor run time for 20 k cycles (2 strokes each)", f"{run_h:.1f}", "h", "brushed micro motor life ~ 300+ h (UNVERIFIED)")
margin("gearmotor life", 300.0, run_h, thin=10.0, unit="h")
s_ws = 0.5   # stress range ratio estimate for a wave spring cycled 0.3 mm around its working height (Smalley guide)
row("wave spring cycling: 0.3 mm stroke at working height (no-tool <-> locked)", f"{P.DELTA:.2f}", "mm",
    "specify >= 1e6 cycles at this stroke (Smalley 'cyclic' rating); UNVERIFIED part")
p_pin = (F_lat) / (P.PIN_D * 4.0)
row("pin/slot contact pressure at a 2 g side load on one pin", f"{p_pin:.2f}", "MPa", "negligible wear; pins hardened 60 HRC")
p_ins = F_lock_max / 3 / (w_ins * overl)
row("insert/lug pressure while sliding (max clamp)", f"{p_ins:.1f}", "MPa", "hard-anodised + PTFE film: < 10 MPa class")
row("sliding distance per stroke on the dwell", f"{math.radians(30) * r_m * 1e3:.1f}", "mm",
    f"{math.radians(30) * r_m * P.CYCLES_REQ * 2:.0f} m over 20 k cycles; 2 000-cycle test in 05")

# ================================================================= I
h("I  Mass (ICD-04 4.3: master + adapter <= 350 g; ARM-INT-R08: tool + changer <= 0.6 kg)")
cots = {"worm gearmotor (N20-class, UNVERIFIED)": 12.0, "spring-pin strip 2 x 6": 3.0, "2 push-in fittings M5": 6.0,
        "cable gland + 0.3 m of cable/tubes carried by the master": 12.0, "screws (6 M3, 3 M3, 6 M2)": 4.0,
        "O-rings, magnets, washer": 1.0}
m_made = CAD["mass_made_master_g"]
m_master = m_made + sum(cots.values())
row("made parts + pins + spring + PCB (CAD)", f"{m_made:.1f}", "g")
for k, v in cots.items():
    row(f"  + {k}", f"{v:.0f}", "g", "estimate")
margin("master (ICD-04 4.3 cap 350 g)", P.MASS_CAP_MASTER, m_master, thin=1.5, unit="g")
row("tool plate ATC-TP (CAD), inside each tool's 250 g", f"{CAD['mass_tool_plate_g']:.1f}", "g",
    "PRS-T1S design carried a 30.5 g estimate")
m_pay = m_master / 1e3 + P.M_TOOL_MAX
margin("payload on the flange: master + heaviest tool (ARM-INT-R08 0.6 kg)", 0.600, m_pay, thin=1.2, unit="kg")
row("share of the 1.5 kg B601-DM rating", f"{m_pay / 1.5 * 100:.0f}", "%")

# ================================================================= J
h("J  Electrical pass-through and tool ID (R03, R04; ICD-02 2.4, 2.7)")
R_cond = 0.0172 / 0.14   # ohm/m for 0.14 mm2 Cu
L_cab = 2.0
row("conductors: 12 tool positions 1:1 + changer 6 (+5V_ATC, GND_ATC, IN1, IN2, LOCKED, OPEN)", "18", "",
    "ARM-INT C05 is 12-core: Q3")
dv = 1.0 * R_cond * L_cab * 2
row("drop on +24V / GND at 1 A, 2 m of 0.14 mm2", f"{dv:.2f}", "V", "pins 1/2 only if a tool ever draws 1 A on the arm")
r_contact = 0.10   # ohm per spring-pin contact (typ. < 50 mOhm, UNVERIFIED)
r_loop = R_cond * L_cab * 2 + 2 * r_contact
worst_shift = 0.0
codes = sorted(list(P.ID_CODES.values()) + list(P.ID_RESERVED.values()))   # 6 codes incl. 47 k = teach pin tool (ICD-02 2.7)
for rid in codes:
    v0 = 3.3 * rid / (rid + P.ID_PULLUP)
    v1 = 3.3 * (rid * 1.01 + r_loop) / (rid * 1.01 + r_loop + P.ID_PULLUP * 0.99)
    worst_shift = max(worst_shift, abs(v1 - v0))
row("ID: worst shift (1 % R, 1 % pull-up, cable + contacts)", f"{worst_shift * 1e3:.0f}", "mV",
    "window half-width >= 0.295/2 V (ICD-02 2.7)")
margin("ID decision window vs worst shift", 0.295 / 2, worst_shift, thin=3.0, unit="V")
row("motor stall current at 5 V", f"{P.MOTOR_I_STALL * P.MOTOR_V / 6.0:.2f}", "A",
    "DRV8837-class H-bridge on the master PCB (1.8 A); IOB 5 V branch fused 0.75 A")
row("Halls LOCKED / OPEN (omnipolar, DRV5032 class) on the PCB under the ring tab magnet", "2", "",
    "gap PCB top z 8.0 -> tab z 9.0: 1 mm + magnet")

# ================================================================= K
h("K  Pneumatic pass-through (ICD-04 4.5)")
row("ports U1 vacuum, U2 air: face seals AS568-001 on the master, flat on the plate", "2", "", "same seal as the dock")
d_tube, L_tube = 2.5e-3, 2.0
V_tube = math.pi * d_tube ** 2 / 4 * L_tube
row("arm-side tube volume (2 m of 4/2.5 PU)", f"{V_tube * 1e6:.1f}", "cm3")
mu_air, dp = 1.81e-5, 70e3
Q_lam = math.pi * d_tube ** 4 * dp / (128 * mu_air * L_tube)
row("laminar conductance-limited flow at 70 kPa (upper bound)", f"{Q_lam * 6e4:.0f}", "L/min", "")
tau = V_tube / (Q_lam / 3)
row("pressure settling at the tool after a seal change (V / (Q/3))", f"{tau * 1e3:.0f}", "ms",
    "fork vacuum loss detection <= 50 ms is at the IOB sensor (ARM-WEE-R03)")
seal_leak = 2.0
row("seal leak spec (ICD-02 3: decay <= 2 kPa / 10 s capped)", f"{seal_leak:.0f}", "kPa", "T in 05")

# ================================================================= L
h("L  IEC/UL 61010-1 (ADR-0020) and safety margins")
row("highest voltage in the changer: +24 V tool rail (pin 1)", "24", "V DC",
    "below the 60 V DC dry 'hazardous live' threshold of 61010-1 6.3.1 (b): no shock protection needed")
row("tool rails (pins 1, 3) on the arm: OFF unless LOCKED and ID valid", "rule", "", "mirror of ICD-02 2.9 rule 3")
row("energy: fused <= 1 A at 24 V and 0.75 A at 5 V", f"{24 * 1:.0f}", "VA", "limited-energy circuit class (61010-1 9.4); SAF-HAZ to confirm")
F_pinch = P.MOTOR_STALL_NM / (P.CRANK_E / 1e3) * (P.CRANK_E / P.MOTOR_AXIS_R)
T_ring_stall = P.MOTOR_STALL_NM / 0.206
F_edge = T_ring_stall / (P.LUG_R[0] / 1e3)
row("pinch force at an insert edge with the motor stalled (min MA 0.206)", f"{F_edge:.0f}", "N",
    "inside the cell behind interlocked doors; ring gap 4 deg, finger cannot enter (< 4 mm)")
row("tool drop on power loss", "none", "", "E: three holds in series (61010-1 7.7 expelled / falling parts)")
row("surface temperature: motor runs < 1 s per stroke", "< 5", "K rise", "61010-1 10.1: far below limits")
row("unlatch interlock: OPEN only with dock SEATED or rack cradle PRESENT and the arm at a taught hand-off pose", "rule",
    "", "SW-ORC + IOB (ICD-02 2.9 rule 2), Q4")

h("Summary of thin margins (factor < the target in each row)")
for f in FLAGS:
    print("  - " + f)
if not FLAGS:
    print("  none")
