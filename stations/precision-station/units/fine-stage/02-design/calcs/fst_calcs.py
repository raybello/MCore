#!/usr/bin/env python3
"""PRS-FST design calculations (numpy; section K also uses magpylib).

Run:  python3 fst_calcs.py [UPSTREAM_DIR] > fst_calcs_output.txt
UPSTREAM_DIR defaults to /Users/raybello/Github/MicroManipulatorStepper (upstream commit 552f773).
Without the upstream folder the envelope section (which reads the upstream STL files) is skipped.

Sections
  A  kinematic model (port of upstream kinematic_model_delta3d.cpp, HW_VERSION4)
  B  workspace vs. R01 and joint range guard R13
  C  resolution R02 (Jacobian + magnetic-gearing encoder)
  D  loads: arm forces and motor torque under payload (R04) and tool load (R05)
  E  stiffness chain R05 (MVP PETG vs v1.0 6061)
  F  thermal sensitivity R06
  G  envelope / height (R12) from the upstream assembly placements and STL meshes
  H  mass budget R11
  I  vacuum spiral stiffness R09
  J  kinematic chuck seat R10 (preload 8 N, ICD-08 8.5)
  K  preload magnet pull vs gap (ICD-08 8.5: 8 N at a gap >= 0.1 mm); needs magpylib (pip install magpylib), else skipped
Every input constant carries its source in the comment next to it. "UNVERIFIED" marks an assumption
that a measurement in 05-verification (or a datasheet once the part is bought) must confirm.
"""
from __future__ import annotations

import os
import struct
import sys

import numpy as np

UP = sys.argv[1] if len(sys.argv) > 1 else "/Users/raybello/Github/MicroManipulatorStepper"
D2R = np.pi / 180
g = 9.81


def rot(axis, ang):
    a = np.asarray(axis, float)
    a = a / np.linalg.norm(a)
    K = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
    return np.eye(3) + np.sin(ang) * K + (1 - np.cos(ang)) * K @ K


# ---------------------------------------------------------------- A. kinematic model
# All constants: upstream firmware/MotionControllerRP/src/kinematic_models/kinematic_model_delta3d.cpp (HW_VERSION4)
BASE_OFFSET = np.array([-47.5, -47.5, -47.5])   # base origin in EE frame, EE at neutral
ARM_L = 36.25 * 2                                # sphere-centre distance of a linkage rod [mm]
ROTOR_R = 15.0                                   # arm attachment radius on the rotor [mm]
EE_ATT = np.array([[3.54, -11.5, 4.5], [4.5, 3.54, -11.5], [-11.5, 4.5, 3.54]])
A2B = [(rot([0, 0, 1], 90 * D2R), np.array([-21.5, 21.0, 52.0]) + BASE_OFFSET),
       (rot([1, 0, 1], 180 * D2R), np.array([52.0, -21.5, 21.0]) + BASE_OFFSET),
       (rot([-1, 0, 0], 90 * D2R), np.array([21.0, 52.0, -21.5]) + BASE_OFFSET)]
ROTOR_OFF = np.full(3, 42.0 * D2R)               # home -> centre angle offset
# MCore user frame: +Z along the body diagonal (1,1,1)/sqrt3, the upstream demo frame
# (demo_gcode_generator.cpp: rotation about (-1,1,0) by 0.955316618 rad maps z to (1,1,1)/sqrt3).
_z = np.ones(3) / np.sqrt(3)
_x = np.array([1, -1, 0]) / np.sqrt(2)
U = np.stack([_x, np.cross(_z, _x), _z], 1)      # base = U @ user


def attach(i, th, R=ROTOR_R):
    a = th - ROTOR_OFF[i]
    Rm, t = A2B[i]
    return Rm @ (np.array([np.cos(a), -np.sin(a), 0]) * R) + t


def inverse(p, L=ARM_L, R=ROTOR_R):
    """p in base-offset frame (EE frame at neutral). Returns joint angles [rad] or None."""
    th = np.zeros(3)
    for i in range(3):
        Rm, t = A2B[i]
        q = Rm.T @ (p + EE_ATT[i] - t)
        rp2 = L * L - q[2] ** 2
        if rp2 < 0:
            return None
        rp = np.sqrt(rp2)
        d = np.hypot(q[0], q[1])
        if d > R + rp or d < abs(R - rp):
            return None
        a = (R * R - rp2 + d * d) / (2 * d)
        h2 = R * R - a * a
        if h2 < 1e-8:
            return None
        h = np.sqrt(h2)
        cx, cy = q[0] * a / d, q[1] * a / d
        rx, ry = -q[1] * h / d, q[0] * h / d
        c0, c1 = np.array([cx + rx, cy + ry]), np.array([cx - rx, cy - ry])
        s = c0 if c0[0] > c1[0] else c1
        th[i] = ROTOR_OFF[i] - np.arctan2(s[1], s[0])
    return th


def inv_user(pu, **kw):
    return inverse(U @ pu, **kw)


def jac_user(pu, e=1e-5):
    """d(theta)/d(p_user) [rad/mm]"""
    J = np.zeros((3, 3))
    for k in range(3):
        dp = np.zeros(3)
        dp[k] = e
        J[:, k] = (inv_user(pu + dp) - inv_user(pu - dp)) / (2 * e)
    return J


def arm_dirs(pu=np.zeros(3)):
    th = inv_user(pu)
    p = U @ pu
    us = []
    for i in range(3):
        v = (p + EE_ATT[i]) - attach(i, th[i])
        us.append(U.T @ (v / np.linalg.norm(v)))     # user frame, rotor -> EE
    return np.stack(us, 1)


def hdr(s):
    print("\n" + "=" * 78 + f"\n{s}\n" + "=" * 78)


hdr("A. Kinematic model check")
th0 = inv_user(np.zeros(3))
print(f"neutral joint angles [deg]: {np.round(th0 / D2R, 3)}  (upstream rotor_angle_offset 42 deg)")
Um = arm_dirs()
for i in range(3):
    ang = np.degrees(np.arccos(abs(Um[2, i])))
    print(f"arm pair {i}: direction (user) {np.round(Um[:, i], 3)}, angle to vertical {ang:.2f} deg")

# ---------------------------------------------------------------- B. workspace R01 / R13
hdr("B. Workspace (R01) with joint-range guard (R13)")
CAL_RANGE = 83.0     # hw_config.h CALIBRATION_RANGE [deg from home]
MARGIN = 5.0         # R13 margin
LO, HI = MARGIN, CAL_RANGE - MARGIN


def reachable(pu, lo=LO, hi=HI):
    th = inv_user(pu)
    return th is not None and np.all(th >= lo * D2R) and np.all(th <= hi * D2R)


def z_band(r, lo=LO, hi=HI, n=72):
    zs = []
    for zz in np.arange(-30, 30.001, 0.05):
        if reachable(np.array([0, 0, zz]), lo, hi) and all(
                reachable(np.array([r * np.cos(a), r * np.sin(a), zz]), lo, hi)
                for a in np.linspace(0, 2 * np.pi, n, endpoint=False)):
            zs.append(zz)
    return (min(zs), max(zs)) if zs else None


for lo, hi, label in [(0, CAL_RANGE, "full calibrated range 0..83 deg"), (LO, HI, "R13 guarded range 5..78 deg")]:
    print(f"-- {label}")
    for r in [3 * np.sqrt(2), 5.0, 8.0]:
        b = z_band(r, lo, hi)
        print(f"   cylinder r = {r:5.2f} mm: Z {b[0]:6.2f} .. {b[1]:6.2f} mm  -> Z band {b[1] - b[0]:5.2f} mm" if b else f"   r={r}: none")
b = z_band(3 * np.sqrt(2))
print(f"R01 check (square +-3 mm = cylinder r 4.24 mm, guarded range): Z band {b[1] - b[0]:.2f} mm >= 6 mm -> "
      f"{'PASS' if b[1] - b[0] >= 6 else 'FAIL'}")
print(f"Recommended MCore work zone: r <= 4.25 mm, Z -6.0 .. +6.0 mm about neutral (12 mm), inside {b[0]:.2f}..{b[1]:.2f}")

# ---------------------------------------------------------------- C. resolution R02
hdr("C. Resolution (R02)")
J0 = jac_user(np.zeros(3))
Ji = np.linalg.inv(J0)
sv = np.linalg.svd(Ji)[1]
print(f"d(p)/d(theta) singular values at neutral [mm/rad]: {np.round(sv, 3)} (isotropic)")
worst = 0
for pu in [np.array([x, y, z]) for x in (-4.25, 0, 4.25) for y in (-4.25, 0, 4.25) for z in (-6, 0, 6)]:
    if reachable(pu):
        worst = max(worst, np.linalg.svd(np.linalg.inv(jac_user(pu)))[1].max())
print(f"max |dp/dtheta| over the work zone [mm/rad]: {worst:.2f}")
MAG_PITCH, MAG_R = 3.0, 30.0           # hw_config.h ENCODER_MAGNET_PITCH, ENCODER_MAGNET_RADIUS [mm]
rotor_per_period = MAG_PITCH * 2 / MAG_R   # rad of rotor per encoder electrical period (2 magnets)
gear = 2 * np.pi / rotor_per_period
ENC_BITS = 21                          # MT6835 resolution, 21 bit (MagnTek MT6835 datasheet, upstream datasheets/)
lsb_rotor = rotor_per_period / 2 ** ENC_BITS
print(f"magnetic gearing factor = {gear:.1f} (upstream README: 'factor of 30')")
print(f"encoder LSB -> rotor {lsb_rotor * 1e9:.1f} nrad -> EE {lsb_rotor * worst * 1e6:.2f} nm")
step = 50e-6  # mm
d_rot = step / worst
print(f"50 nm EE step = {d_rot * 1e6:.2f} urad rotor = {d_rot * gear * 180 / np.pi:.4f} deg electrical "
      f"= {d_rot / lsb_rotor:.0f} encoder LSB  (needs encoder noise < this; UNVERIFIED noise, upstream demonstrates 50 nm)")
POLE_PAIRS = 50                        # hw_config.h, 1.8 deg motors
print(f"motor electrical angle per 50 nm step: {d_rot * POLE_PAIRS * 180 / np.pi:.5f} deg")

# ---------------------------------------------------------------- D. loads R04 / R05
hdr("D. Loads: arm-pair forces and motor torques")
m_ee = 9.99e-3 * 1.27          # upstream EndEffector.stl volume 9.99 cm3 x PETG 1.27 g/cm3
m_top = 0.110                  # FST-EEA 52.3 g + FST-TOP 53.5 g (6061, v1.0 worst case) + balls/magnet ~4 g: cad/fst_cad_output.txt
m_pay = 0.150                  # R04
m_moving = m_ee + m_top + m_pay
print(f"moving mass: EE {m_ee * 1e3:.1f} g + top {m_top * 1e3:.0f} g + payload {m_pay * 1e3:.0f} g = {m_moving * 1e3:.0f} g")
cases = {"gravity, moving mass": np.array([0, 0, -m_moving * g]),
         "tool 100 mN lateral (X)": np.array([0.1, 0, 0]),
         "tool 100 mN vertical (+Z, tip pushes wafer down = -Z)": np.array([0, 0, -0.1])}
for name, F in cases.items():
    f = np.linalg.solve(Um, F)                  # F = sum f_i u_i ; f<0: arm pair in compression
    tau = Ji.T @ F                              # N*mm
    print(f"{name:52s} pair forces [N] {np.round(f, 3)}  motor torque [mN*m] {np.round(tau, 3)}")
f_grav = np.linalg.solve(Um, cases["gravity, moving mass"])
print(f"gravity puts each arm pair in {abs(f_grav[0]):.3f} N compression ({abs(f_grav[0]) / 2:.3f} N per rod): "
      "ball joints are pushed into their seats; a 100 mN tool load changes this by <= 0.08 N, so joints never unload.")
E_BRASS = 100e3   # N/mm^2, brass C260 ~ 100-110 GPa (MatWeb C26000); lower bound used
I_rod = np.pi * 2.0 ** 4 / 64
P_euler = np.pi ** 2 * E_BRASS * I_rod / ARM_L ** 2
print(f"rod Euler buckling (pinned, d=2 mm, L={ARM_L} mm): {P_euler:.0f} N  vs  {abs(f_grav[0]) / 2:.2f} N -> margin {P_euler / (abs(f_grav[0]) / 2):.0f}x")
T_HOLD = 0.28    # N*m typical NEMA17 34 mm body (17HS3401-class listings 28 N*cm); UNVERIFIED for the motor bought
tau_g = abs((Ji.T @ cases["gravity, moving mass"])[0]) * 1e-3
print(f"static motor torque under payload {tau_g * 1e3:.1f} mN*m = {tau_g / T_HOLD * 100:.1f} % of a 0.28 N*m holding torque "
      "(at the 0.4 current factor of section F: ~ {:.0f} %)".format(tau_g / (T_HOLD * 0.4 / 0.6 * 0.6) * 100))

# ---------------------------------------------------------------- E. stiffness R05
hdr("E. Stiffness chain (R05)")


def hertz_k(F, R, E1, n1, E2, n2):
    """normal stiffness of a sphere (radius R) on a flat at load F: k = (6 E*^2 R F)^(1/3) [N/mm]"""
    Es = 1 / ((1 - n1 ** 2) / E1 + (1 - n2 ** 2) / E2)
    return (6 * Es ** 2 * R * F) ** (1 / 3)


E_ST, N_ST = 210e3, 0.30          # steel ball (G10 chrome steel)
E_FR4, N_FR4 = 20e3, 0.15         # FR4 ball-joint plate (in-plane ~ 20-24 GPa, Isola FR408 class)
N_BR = 0.34
F_BAND = 1.0                      # N, PU band preload per ball. UNVERIFIED: measure band stretch x stiffness in 04-build
F_ball = F_BAND + abs(f_grav[0]) / 2
k_b_fr4 = hertz_k(F_ball, 0.5, E_ST, N_ST, E_FR4, N_FR4)
k_b_br = hertz_k(F_ball, 0.5, E_ST, N_ST, E_BRASS, N_BR)
k_ball = 1 / (1 / k_b_fr4 + 1 / k_b_br)          # each ball: one contact on the plate, one on the rod end
k_rod_ax = E_BRASS * np.pi * 1.0 ** 2 / ARM_L
k_rod = 1 / (2 / k_ball + 1 / k_rod_ax)          # ball at each end + rod
print(f"ball load {F_ball:.2f} N (band {F_BAND} N + payload share): contact k steel/FR4 {k_b_fr4:.0f}, steel/brass {k_b_br:.0f} N/mm")
print(f"rod axial {k_rod_ax:.0f} N/mm; rod incl. 2 balls {k_rod:.0f} N/mm; pair (2 rods) {2 * k_rod:.0f} N/mm")
E_SH = 200e3
I_sh = np.pi * 5.0 ** 4 / 64
L_sh = 15.0                    # mm, front bearing to horn centre (motor model: shaft 2.8..61.8, horn at -20..0) UNVERIFIED
k_shaft = 3 * E_SH * I_sh / L_sh ** 3


def horn_k(E, G):
    """horn arm as a short cantilever, 15 mm, section 20 x 8 mm (MotorHorn.stl thickness 20 mm; 8 mm web estimated)"""
    L, b, h = 15.0, 20.0, 8.0
    kb = 3 * E * (b * h ** 3 / 12) / L ** 3
    ks = 5 / 6 * G * b * h / L
    return 1 / (1 / kb + 1 / ks)


results = {}
for build, E, G in [("MVP PETG horn", 2.0e3, 0.75e3), ("v1.0 6061 horn", 68.9e3, 26e3)]:
    # PETG E ~ 2.0 GPa (Prusament PETG datasheet tensile modulus 1.9-2.1 GPa); 6061-T6 68.9 GPa (MatWeb)
    kh = horn_k(E, G)
    c_pair = 1 / (2 * k_rod) + 1 / kh + 1 / k_shaft
    kp = 1 / c_pair
    K = kp * (Um @ Um.T)              # EE stiffness, rotors held by the servo (encoder on the horn rim)
    kl, kv = np.linalg.eigvalsh(K[:2, :2]).min(), K[2, 2]
    results[build] = (kl, kv)
    print(f"{build:16s}: horn {kh:6.0f} N/mm, shaft {k_shaft:5.0f} N/mm -> pair {kp:5.0f} N/mm; EE lateral {kl:5.0f} N/mm, vertical {kv:5.0f} N/mm"
          f"  -> 100 mN: lateral {0.1 / kl * 1e3:.3f} um (R05 <= 0.2), vertical {0.1 / kv * 1e3:.3f} um (R05 <= 0.5)")
print("Not included (series, so real deflection is larger): servo stiffness (static = integrator, infinite at DC), "
      "motor bearing play, base frame, top adapter. These are verified by test (R05).")
for Fb in [1.0, 2.0, 4.0]:
    kb_ = 1 / (1 / hertz_k(Fb + abs(f_grav[0]) / 2, 0.5, E_ST, N_ST, E_FR4, N_FR4) + 1 / hertz_k(Fb + abs(f_grav[0]) / 2, 0.5, E_ST, N_ST, E_BRASS, N_BR))
    kr = 1 / (2 / kb_ + 1 / k_rod_ax)
    kp = 1 / (1 / (2 * kr) + 1 / horn_k(2.0e3, 0.75e3) + 1 / k_shaft)
    print(f"   sensitivity: band preload {Fb} N -> MVP lateral 100 mN deflection {0.1 / (kp * np.linalg.eigvalsh((Um @ Um.T)[:2, :2]).min()) * 1e3:.3f} um")
print(f"payload sag (moving mass, MVP) {m_moving * g / results['MVP PETG horn'][1] * 1e3:.2f} um vertical, constant -> calibrated out; "
      f"wafer on/off (10 g) changes Z by {0.0096 * g / results['MVP PETG horn'][1] * 1e3:.3f} um and XY by 0 (3-fold symmetry)")

# ---------------------------------------------------------------- F. thermal R06
hdr("F. Thermal sensitivity (R06)")
CTE = {"brass": 19e-6, "PETG": 68e-6, "6061": 23.6e-6, "motor": 17e-6}
# brass C260 19-20 um/m/K (MatWeb); PETG ~ 68 um/m/K (Prusament PETG datasheet); 6061 23.6 (MatWeb);
# NEMA motor housing: aluminium end caps + steel stator, 12-23 -> 17 used. UNVERIFIED


def ee_shift(dL=np.zeros(3), dR=np.zeros(3), dA=np.zeros((3, 3))):
    """EE displacement (user frame) for arm length change dL_i, rotor radius change dR_i and actuator origin shift dA_i
    at fixed joint angles: linearised constraint u_i . dp = dL_i - u_i . (d attach_i)"""
    th = inv_user(np.zeros(3))
    rhs = np.zeros(3)
    for i in range(3):
        a = th[i] - ROTOR_OFF[i]
        Rm, _ = A2B[i]
        d_att = U.T @ (Rm @ (np.array([np.cos(a), -np.sin(a), 0]) * dR[i])) + dA[i]
        rhs[i] = dL[i] + Um[:, i] @ d_att
    return np.linalg.solve(Um.T, rhs)


dT = 1.0
d_rods = ee_shift(dL=np.full(3, ARM_L * CTE["brass"] * dT))
d_horn = ee_shift(dR=np.full(3, ROTOR_R * CTE["PETG"] * dT))
# actuator origins sit 52.54 - 84.58 mm: base frame grips the motor rear caps at user Z -84.58, rotor plane at -52.54
d_motor = np.array([0, 0, (84.58 - 52.54) * CTE["motor"] * dT])
d_ee = np.array([0, 0, 24.5 * CTE["PETG"] * dT])          # EE centre to top corner 24.5 mm (EndEffector.stl)
d_top = np.array([0, 0, 12.0 * CTE["6061"] * dT])          # top adapter + plate, ~12 mm of metal above the EE apex
for n, d in [("rods (brass)", d_rods), ("horn radius (PETG)", d_horn), ("motor body", d_motor), ("EE (PETG)", d_ee), ("top plate (6061)", d_top)]:
    print(f"uniform +1 K, {n:20s}: dXY {np.hypot(*d[:2]) * 1e3:6.3f} um, dZ {d[2] * 1e3:+6.3f} um")
tot = d_rods + d_horn + d_motor + d_ee + d_top
print(f"uniform +1 K total MVP: dXY {np.hypot(*tot[:2]) * 1e3:.3f} um (symmetry), dZ {tot[2] * 1e3:+.2f} um")
one = ee_shift(dL=np.array([ARM_L * CTE["brass"], 0, 0]))
oneh = ee_shift(dR=np.array([ROTOR_R * CTE["PETG"], 0, 0]))
print(f"gradient: one arm pair +1 K vs others: dXY {np.hypot(*one[:2]) * 1e3:.3f} um; one PETG horn +1 K: dXY {np.hypot(*oneh[:2]) * 1e3:.3f} um")
lat_per_K = np.hypot(*one[:2]) + np.hypot(*oneh[:2])
print(f"R06 budget 1 um / 10 min: Z needs |dT/dt| <= {1 / (tot[2] * 1e3):.2f} K/10 min if Z is not closed by autofocus/force loop; "
      f"XY needs side-to-side temperature difference change <= {1 / (lat_per_K * 1e3):.2f} K / 10 min")
# motor heat: I = factor * V / R per phase (TB6612 H-bridge, PWM amplitude), P = I^2 R (two phases, sin/cos -> I^2 R total)
V, R_PH = 5.0, 2.8     # upstream README: 5-6 V supply; 2.8 ohm per phase typical 1.0 A 38 mm NEMA17. UNVERIFIED for the motor bought
for fac in [0.6, 0.4]:
    I = fac * V / R_PH
    print(f"current factor {fac}: phase current amplitude {I:.2f} A, dissipation {I ** 2 * R_PH:.2f} W per motor, {3 * I ** 2 * R_PH:.1f} W stage")

# ---------------------------------------------------------------- G. envelope / height R12
hdr("G. Envelope and height (R12) from upstream assembly placements")


def load_stl(path):
    d = open(path, "rb").read()
    n = struct.unpack("<I", d[80:84])[0]
    a = np.frombuffer(d[84:84 + n * 50], dtype=np.dtype([("n", "<3f4"), ("v", "<9f4"), ("a", "<u2")]))
    return a["v"].reshape(-1, 3).astype(float)


def qmat(q):
    x, y, z, w = q / np.linalg.norm(q)
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                     [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                     [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


def T(p, q):
    M = np.eye(4)
    M[:3, :3] = qmat(np.array(q, float))
    M[:3, 3] = p
    return M


r2 = np.sqrt(0.5)
# Placements read from construction/micro_manipulator/Assembly_MicroManipulator.FCStd (Document.xml, App::Link Placement)
ACT = [T([-21.5, 21.0, 52.0], [0, 0, r2, r2]), T([52.0, -21.5, 21.0], [r2, 0, r2, 0]), T([21.0, 52.0, -21.5], [-r2, 0, 0, r2])]
SUB = {"MotorMount": T([0, 0, -10.5], [r2, r2, 0, 0]), "MotorHorn": T([0, 0, -10.0], [0, 0, 0, 1])}
EEC = np.full(3, 47.5)       # Endeffector placement


def to_user(P):
    return (P - EEC) @ U


stl_dir = os.path.join(UP, "construction/v4_3dprinting_stl/machine")
if os.path.isdir(stl_dir):
    env = {}
    for i, A in enumerate(ACT):
        for n, M in SUB.items():
            v = load_stl(os.path.join(stl_dir, n + ".stl"))
            env.setdefault(n, []).append(to_user((A @ M @ np.c_[v, np.ones(len(v))].T).T[:, :3]))
        # NEMA17 body from StepperMotorNema17.FCStd: 42 x 42, z 0..40 in its frame, placed at z -55.5 -> -55.5..-15.5
        box = np.array([[x, y, z, 1] for x in (-21, 21) for y in (-21, 21) for z in (-55.5, -15.5)])
        env.setdefault("Motor body", []).append(to_user((A @ box.T).T[:, :3]))
    env["BaseBlock"] = [to_user(load_stl(os.path.join(stl_dir, "BaseBlock.stl")))]
    env["EndEffector"] = [to_user(load_stl(os.path.join(stl_dir, "EndEffector.stl")) + EEC)]
    allp = []
    for n, L in env.items():
        P = np.vstack(L)
        allp.append(P)
        print(f"{n:12s} Z {P[:, 2].min():8.2f} .. {P[:, 2].max():7.2f} mm   max radius {np.hypot(P[:, 0], P[:, 1]).max():6.2f} mm")
    P = np.vstack(allp)
    zmin, zmax = P[:, 2].min(), P[:, 2].max()
    print(f"bare v4 stage at neutral: Z {zmin:.2f} .. {zmax:.2f} -> height {zmax - zmin:.1f} mm, radius {np.hypot(P[:, 0], P[:, 1]).max():.1f} mm")
    for i, A in enumerate(ACT):
        c = to_user((A @ np.array([0, 0, -55.5, 1]))[:3])
        n = U.T @ (-A[:3, 2])
        print(f"motor {i} rear face centre (user) {np.round(c, 2)}, outward normal {np.round(n, 3)}")
    print("free space directly below the base-block corner (radius free of motor bodies):")
    grid = np.array([[x, y, z, 1] for x in np.linspace(-21, 21, 22) for y in np.linspace(-21, 21, 22) for z in np.linspace(-55.5, -15.5, 21)])
    mot = np.vstack([to_user((A @ grid.T).T[:, :3]) for A in ACT])
    for zc in (-85, -90, -95, -100, -105):
        s = mot[np.abs(mot[:, 2] - zc) < 2.5]
        print(f"   Z {zc}: {np.hypot(s[:, 0], s[:, 1]).min():5.1f} mm")
else:
    print(f"upstream STL folder not found at {stl_dir}; section skipped")

# stack height with the MCore parts (numbers from cad/fst_cad.py parameters)
Z_MOTOR_LOW = -108.83         # lowest motor corner, above (same value as cad/fst_cad.py motor_low_z)
GAP_BASE = 4.0                # clearance motor corner -> base plate top (cad/fst_cad.py base_gap)
T_BASE = 6.0                  # base plate thickness (cad/fst_cad.py base_t; the 02-design calc used 8.0, CAD 6.0)
Z_EE_APEX = 24.54             # EndEffector.stl apex (corner is truncated slightly)
T_TOP_ABOVE_APEX = 6.0        # adapter wall above the EE apex
T_PLATE = 8.0                 # top plate
z_bottom = Z_MOTOR_LOW - GAP_BASE - T_BASE
z_seat = Z_EE_APEX + T_TOP_ABOVE_APEX + T_PLATE
print(f"MCore stack at neutral: bottom interface Z {z_bottom:.2f}, top plate (seat plane) Z {z_seat:.2f} "
      f"-> bottom interface to seat plane {z_seat - z_bottom:.2f} mm; at Z +6 mm work-zone top: {z_seat - z_bottom + 6:.2f} mm")
Z_IF = 70.0       # ICD-08 8.2/8.4: interface plane above the granite (PRS-CXY top-plate pads); placeholder until the PBC stage is measured
H_CHK = 12.6      # ICD-08 8.2: seat plane -> wafer top (PRS-CHK-R07)
print(f"station frame (ICD-08 8.2): interface z {Z_IF:.1f} -> seat plane z {Z_IF + z_seat - z_bottom:.2f} (ICD 227.4) "
      f"-> wafer surface H_w {Z_IF + z_seat - z_bottom + H_CHK:.2f} (ICD 240.0); every mm the CXY stack changes moves both by 1 mm")

# ---------------------------------------------------------------- H. mass R11
hdr("H. Mass budget (R11)")
items = [  # (name, qty, unit mass g, source)
    ("NEMA17 34 mm body (upstream: <= 38 mm)", 3, 230, "17HS3401-class listings 0.23 kg; UNVERIFIED for motor bought"),
    ("BaseBlock PETG", 1, 30.89 * 1.27, "BaseBlock.stl 30.89 cm3 x 1.27 g/cm3 (100 % infill bound)"),
    ("MotorMount PETG", 3, 15.29 * 1.27, "MotorMount.stl 15.29 cm3"),
    ("MotorHorn PETG", 3, 6.32 * 1.27, "MotorHorn.stl 6.32 cm3"),
    ("EndEffector PETG", 1, 9.99 * 1.27, "EndEffector.stl 9.99 cm3"),
    ("N52 3x5 magnets", 70, np.pi * 1.5 ** 2 * 5 * 7.5e-3, "Ø3x5 mm, 7.5 g/cm3"),
    ("brass rods", 6, np.pi * 1.0 ** 2 * ARM_L * 8.5e-3, "Ø2 x 72.5 mm, 8.5 g/cm3"),
    ("ball-joint PCBs + balls + bands", 1, 15, "estimate"),
    ("MT6835 modules + encoder board", 1, 15, "estimate"),
    ("FST-BAS base frame (6061, v1.0 worst case)", 1, 382.8, "cad/fst_cad_output.txt 141.78 cm3 x 2.70 g/cm3"),
    ("FST-EEA + FST-TOP (6061) + balls + magnet", 1, 110, "cad/fst_cad_output.txt 52.3 + 53.5 g + 4 g"),
    ("FST-SPA (PETG)", 1, 15.8, "cad/fst_cad_output.txt"),
    ("fasteners, cables to first clamp, spiral", 1, 40, "estimate"),
]
tot_m = 0
for n, q, m, s in items:
    tot_m += q * m
    print(f"{n:45s} {q:3d} x {m:7.2f} g = {q * m:7.1f} g   ({s})")
print(f"total {tot_m:.0f} g  (R11 <= 1500 g -> {'PASS' if tot_m <= 1500 else 'FAIL'}); with 150 g payload {tot_m + 150:.0f} g "
      f"on the X carriage; PRS-CXY-R03 (plan.md v1.2) limits each carriage to 2.45 kg, checked in PRS-CXY calcs/cxy_budgets_results.md")

# ---------------------------------------------------------------- I. vacuum spiral R09
hdr("I. Vacuum spiral (R09)")
# helical coil of tube treated as a helical spring with a hollow wire: k = G (do^4 - di^4) / (8 D^3 n)
for name, E_t, do, di in [("PU tube 4/2.5 mm (E ~ 30 MPa, Shore 95A)", 30.0, 4.0, 2.5), ("PU tube, stiff bound E 100 MPa", 100.0, 4.0, 2.5),
                          ("silicone 4/2 mm (E ~ 3 MPa)", 3.0, 4.0, 2.0)]:
    Gt = E_t / (2 * (1 + 0.45))
    for D, n in [(30.0, 3)]:
        k_ax = Gt * (do ** 4 - di ** 4) / (8 * D ** 3 * n)
        # lateral stiffness of a helical spring with fixed ends ~ <= 2x axial for H/D ~ 1 (Wahl, Mechanical Springs)
        print(f"{name:42s} coil D {D:.0f} mm, {n} turns: axial {k_ax:.4f} N/mm, lateral <= {2 * k_ax:.4f} N/mm "
              f"-> R09 <= 0.05 N/mm {'PASS' if 2 * k_ax <= 0.05 else 'FAIL'}; force at 6 mm stroke {2 * k_ax * 6 * 1e3:.1f} mN")
print("collapse check: PU 4/2.5 is rated for vacuum service (SMC TU0425 catalogue: vacuum to -100 kPa); min bend radius 10 mm "
      "(SMC TU0425) < coil radius 15 mm. UNVERIFIED against the exact tube bought.")

# ---------------------------------------------------------------- J. chuck seat R10
hdr("J. Kinematic chuck seat (R10 / PRS-CHK-R06)")
# Seat = 3 hardened Ø6 mm 52100 balls pressed into the FST-TOP plate (the "3 pins" of R10) on a Ø40 mm pitch circle;
# chuck underside = 3 radial vees, each a pair of hardened Ø3 mm dowel pins (Maxwell, same standard as PRS-DCK-R01).
# A ball directly on a 6061 vee was rejected: at the same preload the 6061 contact reaches ~580 MPa > 276 MPa yield.
R_BALL, R_PIN = 3.0, 1.5
W_chuck = 0.110 * g       # 90 g chuck + 10 g wafer + 10 g fitting (PRS-CHK-R02)
P_mag = 8.0               # N, ICD-08 8.5 (owner decision 32): Ø10x3 N52 magnet in FST-TOP pulling the chuck's steel disc, set by shims; §K
F_tot = W_chuck + P_mag
Fn = F_tot / (3 * 2 * np.cos(45 * D2R))     # 2 contacts per ball at 45 deg
Rx = 1 / (1 / R_BALL + 1 / R_PIN)            # ball x pin, crossed: radii in the two principal planes
Ry = R_BALL
Req = np.sqrt(Rx * Ry)                       # equivalent-sphere approximation of the elliptical contact
Es = 1 / (2 * (1 - 0.3 ** 2) / 210e3)        # hardened steel on hardened steel
a = (3 * Fn * Req / (4 * Es)) ** (1 / 3)
p0 = 3 * Fn / (2 * np.pi * a ** 2)
delta = a ** 2 / Req
print(f"preload {F_tot:.2f} N (magnet {P_mag:.1f} N + chuck/wafer/fitting weight {W_chuck:.2f} N), contact normal force {Fn:.3f} N, Req {Req:.2f} mm, contact radius {a * 1e3:.1f} um, "
      f"peak pressure {p0:.0f} MPa (hardened 52100 / pin steel allow ~ 2500 MPa static) -> OK, approach {delta * 1e3:.3f} um")
Es_al = 1 / ((1 - 0.3 ** 2) / 210e3 + (1 - 0.33 ** 2) / 68.9e3)
a_al = (3 * Fn * R_BALL / (4 * Es_al)) ** (1 / 3)
print(f"rejected option, ball on 6061 vee: peak pressure {3 * Fn / (2 * np.pi * a_al ** 2):.0f} MPa vs 6061-T6 yield 276 MPa")
mu = 0.15
F_lat_slip = F_tot * (np.tan(45 * D2R) - mu) / (1 + mu * np.tan(45 * D2R))
print(f"lateral force to start the chuck sliding up a vee (mu {mu}) ~ {F_lat_slip:.2f} N  vs  200 mN tool load (PRS-CHK-R04) -> margin {F_lat_slip / 0.2:.0f}x")
print(f"preload is internal to the seat (magnet in FST-TOP, disc in the chuck): the moving mass, arm forces and payload sag of §D/§E "
      f"do not change; with the Ø10 x 3 magnet kept (§K) the R04 moving mass stays {m_moving * 1e3:.0f} g and the sag "
      f"{m_moving * g / results['MVP PETG horn'][1] * 1e3:.2f} um. Lift-off force for a chuck swap {F_tot:.1f} N (by hand).")
print("re-seat repeatability: three-groove couplings repeat to well under 1 um when clean and preloaded (Slocum, 'Design of "
      "three-groove kinematic couplings', Precision Engineering 14(2), 1992); PRS-CHK-R06 target 5 um.")

# ---------------------------------------------------------------- K. preload magnet pull (ICD-08 8.5)
hdr("K. Preload magnet pull vs gap (ICD-08 8.5: 8 N at a gap >= 0.1 mm)")
# Magnet: Ø10 x 3 mm N52, axially magnetised, top face flush with the seat plane (cad/fst_cad.py). Counterpart: the chuck's
# steel countersunk disc Ø12 x 2 (PRS-CHK design: gap 0.682 mm with no shim, shims under the disc close it).
# Method: image method -- a magnet facing an infinitely permeable, infinitely thick steel plate at gap g is pulled like
# by its mirror image at distance 2g. The force on the image is the surface integral of (magnetic charge x field of the
# real magnet) over the image's two poles (magpylib field, exact for a uniformly magnetised cylinder). This is the upper
# bound; a 2 mm Ø12 disc is finite, so a knock-down KD is applied (UNVERIFIED, closed by the shim-and-pull measurement in
# PRS-CHK 04-build step 3). Br 1.45 T: N52 grade minimum 1.42-1.48 T (MMPA 0100-00 / supplier N52 tables).
BR, KD = 1.45, 0.5
try:
    import magpylib as magpy
except ImportError:
    magpy = None
    print("magpylib not installed: section skipped (pip install magpylib)")


def pull_image(D, H, gap, nr=60, nt=72):
    mag = magpy.magnet.Cylinder(polarization=(0, 0, BR), dimension=(D, H), position=(0, 0, -H / 2))
    R = D / 2
    r = (np.arange(nr) + 0.5) / nr * R
    t = np.arange(nt) / nt * 2 * np.pi
    rr, tt = np.meshgrid(r, t)
    dA = (R / nr) * rr * (2 * np.pi / nt) * 1e-6          # m^2
    F = 0.0
    for z, sgn in ((2 * gap, -1), (2 * gap + H, 1)):     # image poles: bottom (towards the magnet) and top
        P = np.c_[(rr * np.cos(tt)).ravel(), (rr * np.sin(tt)).ravel(), np.full(rr.size, z)]
        F += sgn * BR / (4e-7 * np.pi) * np.sum(mag.getB(P)[:, 2] * dA.ravel())
    return -F                                              # attractive force, N


if magpy is not None:
    gaps = [0.05, 0.1, 0.2, 0.3, 0.4, 0.5, 0.682, 0.8, 1.0]
    print("gap mm | Ø10x3 ideal N | Ø10x3 x KD N | Ø12x3 ideal N | Ø12x3 x KD N")
    for gp in gaps:
        a, b = pull_image(10, 3, gp), pull_image(12, 3, gp)
        print(f"{gp:6.3f} | {a:13.1f} | {a * KD:12.1f} | {b:13.1f} | {b * KD:12.1f}")
    # gap at which 8 N is reached (bisection on the knocked-down curve and on the ideal curve)
    def gap_for(F, k):
        lo, hi = 0.01, 3.0
        for _ in range(40):
            mid = (lo + hi) / 2
            if pull_image(10, 3, mid) * k > F:
                lo = mid
            else:
                hi = mid
        return lo
    g_kd, g_id = gap_for(8.0, KD), gap_for(8.0, 1.0)
    print(f"Ø10x3 reaches 8 N at gap {g_kd:.2f} mm with KD {KD} (ideal plate: {g_id:.2f} mm) -> >= 0.1 mm: "
          f"{'PASS' if g_kd >= 0.1 else 'FAIL'}; pull at 0.1 mm with KD = {pull_image(10, 3, 0.1) * KD:.1f} N "
          f"(margin x{pull_image(10, 3, 0.1) * KD / 8:.2f} on 8 N)")
    print(f"KD that would still give 8 N at 0.1 mm: {8 / pull_image(10, 3, 0.1):.2f} (the disc may lose up to "
          f"{(1 - 8 / pull_image(10, 3, 0.1)) * 100:.0f} % of the ideal pull before a larger magnet is needed)")
    # disc saturation check: flux the magnet drives into the disc face vs what the 2 mm disc can carry radially
    mag = magpy.magnet.Cylinder(polarization=(0, 0, BR), dimension=(10, 3), position=(0, 0, -1.5))
    for gp in (0.1, g_kd):
        r = (np.arange(60) + 0.5) / 60 * 6.0
        Bz = mag.getB(np.c_[r, np.zeros_like(r), np.full_like(r, gp)])[:, 2]
        phi = np.sum(Bz * 2 * np.pi * r * (6.0 / 60)) * 1e-6
        cap = 2 * np.pi * 5.0 * 2.0 * 1e-6 * 1.5          # disc ring at r 5 mm, 2 mm thick, Bsat 1.5 T (low-carbon steel 1.5-2.1 T)
        print(f"gap {gp:.2f} mm: open-circuit flux into the Ø12 disc face {phi * 1e6:.1f} uWb vs radial capacity of the 2 mm disc at "
              f"r 5 mm {cap * 1e6:.1f} uWb -> {'not saturated' if phi < cap else 'SATURATES'} (the image method holds to first order)")
