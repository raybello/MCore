#!/usr/bin/env python3
"""ARM-INT design calculations (numpy only).   python3 arm_calcs.py > arm_calcs_output.txt   (~2-4 min)

Every number in design.md that is not a datasheet, ICD or CAD value is computed here. Inputs cite their source;
UNVERIFIED = waits for a datasheet or a measurement on the delivered arm. Geometry: arm_model.py (B601-DM URDF),
scene.py (bench layout and hand-off targets).

  A  arm model, reach envelopes, PRS axis placement, riser height (R01, R02, R09)
  B  pose study: approach / hand-off / release / retreat at every station; dock plate offset (R02, R04, R09)
  C  repeatability and capture budget vs DR-03 (R10)
  D  payload, joint torques, dock release pull, base moment (R01, R08)
  E  wafer retention: acceleration and jerk limits (R03)
  F  stopping (Cat 1), collision detection, park pose and park rest (R05, R06, R12)
  G  arm-induced motion at the PRS (R01)
  H  power on the 24 V motion rail (R13)
  I  riser stiffness and fasteners (R01)
  J  cable service loops (R14)
  K  transfer timing vs SYS-010 (R03, R04)
  L  park cradle support (MCORE-240, outboard column + two cantilevers, Step 0 option A'): 3D frame model
     (cradle_frame.py): seat deflection, TPU compression, power-off hit, natural frequency, members, joints, tie-rod,
     spigots, P07 and its deck screws (loads from park_cradle.py data/park.json, sections from ../cad)
"""
import json
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import arm_model as AM  # noqa: E402
from arm_model import (ATC, D2R, FORK_CRANK, FORK_LH, FORK_PITCH, FORK_V, Q_HI, Q_LO, SOFT_MARGIN, TOOLS,  # noqa: E402
                       URDF_JOINTS, URDF_MASS, Box, Mount, R_down, R_flange_fork, base_moment, clearances,
                       fk_frames, flange, gravity_torques, ik, jac_pos, tcp, world_points)
from reach import fk_batch  # noqa: E402
import scene as S  # noqa: E402
import study  # noqa: E402
from study import joint_margin, sample_map, sigma_min, solve_pose  # noqa: E402

g = 9.81
MM = 1e-3
from study import CLR_OTHER, CLR_OWN, CLR_WALL, JM_MIN, SMIN_MIN  # noqa: E402  (pose acceptance, B1)


def h(t):
    print(f"\n=== {t} ===")


def row(name, val, unit="", note=""):
    print(f"  {name:64s} {val:>14s} {unit:7s} {note}")


MAP = study.MAP = sample_map()
TL = study.TL
orientations, evaluate, score, sequence, follow, best_pose = (study.orientations, study.evaluate, study.score,
                                                              study.sequence, study.follow, study.best_pose)


# ================================================================= A
h("A1  B601-DM model (URDF, Seeed-Projects/reBot-DevArm @ 99255f66)")
row("link masses base..link6 (URDF)", f"{sum(URDF_MASS):.3f}", "kg", "vendor README: ~4.5 kg arm")
row("upper arm J2-J3 / forearm J3-J4 / J4-J5 (URDF origins)", "264 / 248 / 89", "mm", "")
row("lateral offset of the wrist from the flange axis (URDF: 54 + 37.5)", "91.5", "mm", "see B3")
for i, j in enumerate(URDF_JOINTS):
    row(f"J{i + 1} limits / effort / velocity", f"{j[3][0] / D2R:.0f}..{j[3][1] / D2R:.0f}", "deg",
        f"effort {j[4]} N·m, velocity {j[5]} rad/s (URDF); soft limits 5 deg inside")
row("flange face on link6 z (collision mesh end; UNVERIFIED)", f"{AM.FLANGE_Z6 * 1e3:.0f}", "mm", "")

h("A2  Reach (flange centre from the J2 axis), 200 000 random joint vectors")
rng = np.random.default_rng(0)
Q = rng.uniform(Q_LO, Q_HI, (200000, 6))
Q[:, 0] = 0
o, z = fk_batch(Q)
sh = fk_frames(np.zeros(6), Mount(x=0, y=0, z=0, riser=0, yaw=0))[2][:3, 3]
row("max flange distance from the J2 origin", f"{np.max(np.linalg.norm(o - sh, axis=1)) * 1e3:.0f}", "mm",
    "vendor 767 mm reach includes the 102 mm stock gripper")
row("vendor 'recommended workspace' 70 % of 767", f"{0.7 * 767:.0f}", "mm", "README")

h("A3  Orientation envelopes (q1 = 0 samples inside soft limits - 5 deg)")
lo, hi = Q_LO + SOFT_MARGIN + 5 * D2R, Q_HI - SOFT_MARGIN - 5 * D2R
Dn, Lv = [], []
for _ in range(10):
    Q = rng.uniform(lo, hi, (400000, 6))
    Q[:, 0] = 0
    o, z = fk_batch(Q)
    d = z[:, 2] < -math.cos(3 * D2R)
    Dn.append(o[d] + ATC * z[d])
    lv = np.abs(z[:, 2]) < math.sin(3 * D2R)
    tc = o[lv] + 0.12 * z[lv]
    az = np.arctan2(tc[:, 1], tc[:, 0])
    hd = np.arctan2(z[lv][:, 1], z[lv][:, 0])
    Lv.append(np.c_[tc, np.degrees((hd - az + np.pi) % (2 * np.pi) - np.pi)])
Dn, Lv = np.concatenate(Dn), np.concatenate(Lv)
print("  flange pointing down (+-3 deg), interface T: forward radius band per height above the arm base")
for zz in range(-200, 251, 50):
    s = (np.abs(Dn[:, 2] - zz / 1e3) < 0.012) & (Dn[:, 0] > 0)
    r = np.hypot(Dn[s, 0], Dn[s, 1])
    row(f"z_base {zz:+d} mm", f"{np.percentile(r, 2) * 1e3:.0f}-{r.max() * 1e3:.0f}" if s.sum() > 5 else "none",
        "mm", f"n = {s.sum()}")
lvl_rel = np.percentile(np.abs(Lv[:, 3]), 99.5)
row("level flange: heading off the radial direction, 99.5th pct", f"{lvl_rel:.0f}", "deg",
    "J5 +-90 deg caps how far a level tool can point sideways")

h("A4  PRS axis placement and the ICD-03 +Y entry")
ax, ay = S.PRS_AX
az_prs = S.heading(S.BASE_XY, (ax, ay))
row("PRS optical axis (allocation)", f"({ax * 1e3:.0f}, {ay * 1e3:.0f})", "mm", "")
row("azimuth of the axis from the arm base", f"{az_prs:.1f}", "deg", "")
row("+Y entry: paddle heading off radial", f"{90 - az_prs:.1f}", "deg", "")
row("flange heading off radial with the fork crank", f"{90 - az_prs + FORK_CRANK / D2R:.1f}", "deg",
    f"crank {FORK_CRANK / D2R:.0f} deg turns the flange back toward the base")
row("distance base -> axis", f"{math.dist(S.BASE_XY, (ax, ay)) * 1e3:.0f}", "mm", "")
for nm, (lx, ly) in {"cone": (-.13, -.12), "vee": (.13, -.12), "flat": (0, .14)}.items():
    row(f"PRS-MFR kinematic seat '{nm}' in the deck frame", f"({(ax + lx) * 1e3:.0f}, {(ay + ly) * 1e3:.0f})", "mm",
        "inside PRS zone x 620-1000, y 300-850")
row("PRS-MFR tray footprint (325.5 square)", f"x {(ax - .16275) * 1e3:.0f}-{(ax + .16275) * 1e3:.0f}, "
    f"y {(ay - .16275) * 1e3:.0f}-{(ay + .16275) * 1e3:.0f}", "mm", "")
row("wafer surface at the PRS above the deck", f"{S.Z_WAFER_PRS * 1e3:.1f}", "mm", "granite top 103.0 + H_w 240")

h("A5  Riser height: worst of hand-off + approach/release/retreat at the critical stations")
crit = ["PRS dock", "PRS chuck", "CTS coater", "WIO prealigner", "WIO cassette slot 1", "CUR hotplate", "FDR tray A"]
for hr in (0.0, 0.10, 0.15, 0.20, 0.25):
    m = Mount(riser=hr)
    worst = []
    for t in S.TARGETS:
        if t["name"] in crit:
            b = best_pose(t, m, k=6, n_seq=4)
            worst.append((t["name"], b[0] if b else None))
    fails = [n for n, s in worst if s is None or s < 0]
    row(f"riser {hr * 1e3:.0f} mm", f"{len(crit) - len(fails)}/{len(crit)} ok", "",
        "fail: " + (", ".join(fails) if fails else "none"))
MOUNT = Mount(riser=S.RISER)
row("chosen riser (R01)", f"{S.RISER * 1e3:.0f}", "mm", f"arm base plane at deck + {(MOUNT.z + MOUNT.riser) * 1e3:.1f}")

# ================================================================= B
h("B1  Pose study at the chosen riser: every station (hand-off pose; result covers the whole sequence)")
print(f"  acceptance: joint margin >= {JM_MIN / D2R:.0f} deg, other stations >= {CLR_OTHER * 1e3:.0f} mm, own station "
      f">= {CLR_OWN * 1e3:.0f} mm, walls >= {CLR_WALL * 1e3:.0f} mm, sigma_min >= {SMIN_MIN * 1e3:.0f} mm/rad")
print(f"  {'target':22s} {'p deck (mm)':>18s} {'hd':>5s} {'jm':>5s} {'own':>6s} {'oth':>6s} {'wall':>6s} "
      f"{'smin':>5s}  joints (deg)                      result")
RESULTS = {}
for t in S.TARGETS:
    b = best_pose(t, MOUNT)
    if b is None:
        print(f"  {t['name']:22s} NO IK")
        RESULTS[t["name"]] = None
        continue
    s, q, d, R, e, wseq = b
    RESULTS[t["name"]] = (q, d, R, e)
    p = t["p"]
    print(f"  {t['name']:22s} ({p[0] * 1e3:4.0f},{p[1] * 1e3:4.0f},{p[2] * 1e3:4.0f}) {d:5.0f} {e['jm'] / D2R:5.1f} "
          f"{e['own'] * 1e3:6.1f} {e['oth'] * 1e3:6.1f} {e['wall'] * 1e3:6.1f} {e['smin'] * 1e3:5.0f}  "
          f"{np.array2string(np.round(q / D2R), separator=' ')[1:-1]:33s} "
          f"{'OK' if s >= 0 else 'FAIL at ' + wseq + ' (hand-off worst: ' + e['worst'] + ')'}")

h("B2  Approach, release and retreat poses (seeded from the hand-off)")
seq_fail = []
SEQ = {}
for t in S.TARGETS:
    r = RESULTS[t["name"]]
    if r is None:
        seq_fail.append(t["name"])
        continue
    q, d, R, e = r
    tool = TL[t["kind"]]
    worst = (9, "")
    SEQ[t["name"]] = {"hand-off": q}
    for nm, pp in sequence(t, d).items():
        qq = follow(q, pp, R, MOUNT, tool)
        if qq is None:
            worst = (-1, f"{nm}: no IK")
            break
        SEQ[t["name"]][nm] = qq
        ee = evaluate(qq, MOUNT, tool, t["station"])
        s = score(ee)
        dq = np.max(np.abs(qq - q)) / D2R
        if s < worst[0]:
            worst = (s, f"{nm}: jm {ee['jm'] / D2R:.1f} deg, own {ee['own'] * 1e3:.1f}, oth {ee['oth'] * 1e3:.1f}, "
                        f"wall {ee['wall'] * 1e3:.1f} mm, max joint change {dq:.1f} deg")
    row(t["name"], "OK" if worst[0] >= 0 else "FAIL", "", "worst " + worst[1])
    if worst[0] < 0:
        seq_fail.append(t["name"])
row("stations failing anywhere in the sequence", f"{len(seq_fail)}", "", ", ".join(seq_fail) or "none")

h("B3  PRS dock: ICD-04 plate offset in front of C (PRS-DCK design PR #28: plate over C)")
zT = S.Z_GRANITE + S.H_W + 0.0495
for dy in (0.0, 0.03, 0.06, 0.08, 0.10):
    t = dict(name="dock", station="PRS", kind="T", p=(ax, ay - .060 - dy, zT), A=.02, dir=0, slot=False)
    b = best_pose(t, MOUNT)
    if b is None:
        row(f"plate {dy * 1e3:.0f} mm in front of C", "NO IK")
        continue
    e = b[4]
    row(f"plate {dy * 1e3:.0f} mm in front of C (y {(-60 - dy * 1e3):.0f} from the axis)",
        f"{min(e['own'], e['oth']) * 1e3:.1f}", "mm",
        f"min clearance ({e['worst']}), jm {e['jm'] / D2R:.1f} deg, sequence {'OK' if b[0] >= 0 else 'FAIL'}")
qd = RESULTS["PRS dock"][0]
fr = fk_frames(qd, MOUNT)
f6 = flange(qd, MOUNT)[:3, 3]
w5 = fr[5][:3, 3]
row("J5 centre offset from the flange axis at the dock pose (horizontal)", f"{np.hypot(*(w5 - f6)[:2]) * 1e3:.0f}", "mm",
    "the wrist motors hang beside the descending changer")
wp = world_points(qd, MOUNT, TOOLS["T"])
P = np.concatenate([w for _, w, _ in wp])
rr = np.concatenate([x for _, _, x in wp])
sel = P[:, 2] > zT
row("arm +Y extent above the tool plate at the dock pose (from the axis)", f"{(np.max(P[sel, 1] + rr[sel]) - ay) * 1e3:.0f}",
    "mm", "PRS-OPT envelope starts at y -23")

# ================================================================= C
h("C  Repeatability and capture budget at a hand-off (DR-03: +-1.5 mm, +-2 deg)")
budget = [
    ("arm repeatability (vendor README < +-0.2 mm)", 0.20),
    ("ARM-ATC tool-to-flange repeatability (ARM-ATC-R02)", 0.05),
    ("fork: wafer on the pads (pad pocket play, ARM-WEE allocation)", 0.20),
    ("teach error with the teach pin + jig, per pose (R04 procedure)", 0.20),
    ("station re-seat on the deck (ICD-01 type P, H7/g6 at Ø8: 29 µm)", 0.03),
    ("deck change when a station is removed (FRM-BAS R10: 0.283 mm, vertical)", 0.00),
    ("arm thermal: 0.6 m of aluminium x 23.6e-6/K x 5 K", 0.6 * 23.6e-6 * 5 * 1e3),
    ("riser + pedestal deflection under the 2 x static base moment (section I)", 0.0),
]
# section I numbers are needed here: compute them first
E_AL = 69e9
TUBE_B, TUBE_T = 0.090, 0.003   # riser: 6061-T6 square tube 90 x 90 x 3 (EN 755-2 size; UNVERIFIED stock pn)
I_TUBE = (TUBE_B ** 4 - (TUBE_B - 2 * TUBE_T) ** 4) / 12
L_RISER = S.RISER
Mmax = 0.0
for nm, r in RESULTS.items():
    if r is not None:
        Mmax = max(Mmax, base_moment(r[0], MOUNT, 0.60, np.array([0, 0, 0.06])))
M_design = 2 * Mmax
th = M_design * L_RISER / (E_AL * I_TUBE)
budget[-1] = ("riser + pedestal deflection under the 2 x static base moment (section I)", th * 0.55 * 1e3)
tot = sum(v for _, v in budget)
rss = math.sqrt(sum(v * v for _, v in budget))
for n, v in budget:
    row(n, f"{v:.3f}", "mm")
row("worst-case sum (horizontal)", f"{tot:.2f}", "mm", f"capture +-1.5 mm: margin {1.5 - tot:.2f} mm")
row("RSS", f"{rss:.2f}", "mm", f"{1.5 / rss:.1f}x inside the capture")
row("angular: 0.2 mm over the 64 mm master pin circle", f"{math.degrees(math.atan(0.4 / 64)):.2f}", "deg",
    "capture +-2 deg (DR-03)")

# ================================================================= D
h("D1  Payload (R08)")
row("heaviest tool incl. tool plate (PRS-DCK-R07, ICD-02 2.3)", "0.250", "kg", "")
row("ARM-ATC master + adapter (ICD-04 4.3 allocation)", "0.350", "kg", "")
row("total on the flange", "0.600", "kg", f"{0.6 / 1.5 * 100:.0f} % of 1.5 kg rated (R08 limit 40 %)")
row("fork tool mass (allocation to ARM-WEE incl. plate) + wafer 9.6 g", "0.180", "kg", "")

h("D2  Static joint torque over every hand-off pose, 0.6 kg at 60 mm past the flange")
RATED = np.array([9, 9, 9, 3, 3, 3.0])   # Damiao DM-J4340P / DM-J4310 rated torque, UNVERIFIED (SAF-HAZ source)
PEAK = np.array([j[4] for j in URDF_JOINTS], float)
tmax = np.zeros(6)
for nm, r in RESULTS.items():
    if r is not None:
        tmax = np.maximum(tmax, np.abs(gravity_torques(r[0], MOUNT, 0.60, np.array([0, 0, 0.06]))))
for i in range(6):
    row(f"J{i + 1} max static torque", f"{tmax[i]:.2f}", "N·m",
        f"{tmax[i] / RATED[i] * 100:.0f} % of rated {RATED[i]:.0f} (UNVERIFIED), {tmax[i] / PEAK[i] * 100:.0f} % of URDF effort")

h("D3  Dock release pull (PRS-DCK: 24.4 N straight, 22.9 N with a 3 deg rock; 25 N used)")
J = jac_pos(qd, MOUNT, TOOLS["T"])
tau_hold = -gravity_torques(qd, MOUNT, 0.60, np.array([0, 0, 0.06]))
tau_pull = J.T @ np.array([0, 0, 25.0])
tau = tau_hold + tau_pull
for i in range(6):
    row(f"J{i + 1} motor torque: hold {tau_hold[i]:+.2f} + pull {tau_pull[i]:+.2f}", f"{tau[i]:+.2f}", "N·m",
        f"{abs(tau[i]) / PEAK[i] * 100:.0f} % of URDF effort {PEAK[i]:.0f}")
row("verdict", "feasible as a short peak (< 1 s)" if np.all(np.abs(tau) < 0.8 * PEAK) else "NOT feasible", "",
    "above rated on J2/J3: pull only for the release stroke, then hold")

h("D4  Base overturning moment (FRM-BAS-R11 assumed 28.8 N·m static, CoG radius 0.38 m)")
row("max static base moment over all hand-off poses (arm + 0.6 kg)", f"{Mmax:.1f}", "N·m", "")
row("design moment (x 2 for dynamics)", f"{M_design:.1f}", "N·m", "FRM-BAS designed the M4/M6 joint for 57.6 N·m")
row("horizontal inertial force at 2 m/s² on ~4.3 kg moving mass x riser height", f"{4.3 * 2 * S.RISER:.2f}",
    "N·m", "added at the pedestal by the riser")

# ================================================================= E
h("E  Wafer retention on the paddle (R03)")
m_w = 9.6e-3     # ICD-03 3.1
mu = 0.2         # PEEK on Si, dry, conservative (UNVERIFIED; PRS-CHK used the same class)
a_noVac = mu * g
row("wafer mass (ICD-03 C5)", f"{m_w * 1e3:.1f}", "g", "")
row("slip acceleration with vacuum lost (friction only, mu 0.2)", f"{a_noVac:.2f}", "m/s²", "")
pad_d = 6e-3
F_vac = 50e3 * 3 * math.pi * pad_d ** 2 / 4
row("vacuum clamp, 3 pads Ø6 effective at 50 kPa (ARM-WEE-R03)", f"{F_vac:.2f}", "N", "pad size UNVERIFIED")
row("slip acceleration with vacuum", f"{mu * (F_vac + m_w * g) / m_w:.0f}", "m/s²", "not limiting")
A_WAFER = 1.0
row("R03 limit with a wafer on the paddle (vacuum-loss safe, 2x)", f"{A_WAFER:.1f}", "m/s²",
    f"margin {a_noVac / A_WAFER:.1f}x to friction-only slip")
row("time to reach 250 mm/s at that limit", f"{0.25 / A_WAFER:.3f}", "s", f"{0.25 ** 2 / 2 / A_WAFER * 1e3:.0f} mm travelled")
row("jerk limit: acceleration ramp >= 100 ms (section G)", f"{A_WAFER / 0.1:.0f}", "m/s³", "")

# ================================================================= F
h("F1  Stopping (R05, owner decision 2026-12-14: arm Cat 1 stop)")
v = 0.25
t_det = 0.050
a_stop = 2.0     # controlled stop deceleration (vacuum on; 1.0 with a wafer and vacuum lost would double it)
row("detection (current-based collision or safety input) <= 50 ms at 250 mm/s", f"{v * t_det * 1e3:.1f}", "mm", "")
row(f"controlled decel at {a_stop} m/s²", f"{v ** 2 / 2 / a_stop * 1e3:.1f}", "mm", f"{v / a_stop:.3f} s")
row("Cat 1 stop distance (TCP)", f"{(v * t_det + v ** 2 / 2 / a_stop) * 1e3:.1f}", "mm",
    f"time {t_det + v / a_stop:.3f} s; power removed after a 0.5 s safety-relay delay (ELC-PWR)")
row("corridor speed 20 mm/s: stop distance", f"{(0.02 * t_det + 0.02 ** 2 / 2 / a_stop) * 1e3:.2f}", "mm", "")

h("F2  Park pose (R06, R12, SF-11): first search folded over the riser (record), then the seated park in use")
top = MOUNT.z + MOUNT.riser
best = None
for q2 in np.arange(-170, -55, 5):
    for q3 in np.arange(-60, -9, 5):
        for q4 in np.arange(-100, 86, 10):
            qp = np.array([0, q2, q3, q4, 0, 0]) * D2R
            e = evaluate(qp, MOUNT, TOOLS["fork"], "ARM")
            if min(e["oth"], e["wall"]) < 0.04 or e["jm"] < JM_MIN or e["deck"] < 0.03:
                continue
            fr = fk_frames(qp, MOUNT)
            low = np.vstack([(fr[i][:3, :3] @ AM.LINK_PTS[AM.LINK_NAMES[i]][:, :3].T).T + fr[i][:3, 3] for i in (3, 4)])
            pl = low[np.argmin(low[:, 2])]
            P = np.concatenate([w for _, w, _ in world_points(qp, MOUNT, TOOLS["fork"])])
            ext = np.max(np.hypot(P[:, 0] - MOUNT.x, P[:, 1] - MOUNT.y))
            key = ext + 0.5 * max(0.0, pl[2] - top - 0.2)
            if best is None or key < best[0]:
                best = (key, qp, pl, ext, e, np.max(P[:, 2]))
_, QPARK, pl, ext, e, zmax = best
r_c = math.hypot(pl[0] - MOUNT.x, pl[1] - MOUNT.y)
az_c = math.degrees(math.atan2(pl[1] - MOUNT.y, pl[0] - MOUNT.x))
row("park joints (fork attached)", np.array2string(np.round(QPARK / D2R), separator=" "), "deg", "")
row("horizontal radius of the parked arm + fork from the base axis", f"{ext * 1e3:.0f}", "mm", "")
row("top of the parked arm above the deck", f"{zmax * 1e3:.0f}", "mm", f"roof allocation {S.WALLS[4] * 1e3:.0f}")
row("min clearance to stations / walls; joint margin", f"{min(e['oth'], e['wall']) * 1e3:.0f}", "mm",
    f"{e['jm'] / D2R:.0f} deg")
row("lowest forearm point (park-rest contact), deck frame", f"({pl[0] * 1e3:.0f}, {pl[1] * 1e3:.0f}, {pl[2] * 1e3:.0f})",
    "mm", f"r {r_c * 1e3:.0f} mm at heading {az_c:.0f} deg from the base, {(pl[2] - top) * 1e3:.0f} mm above the riser top")
tau_park = gravity_torques(QPARK, MOUNT, 0.18, np.array([0, 0, 0.10]))
row("park gravity torque J2 / J3 / J4 (fork on the arm)",
    f"{abs(tau_park[1]):.2f} / {abs(tau_park[2]):.2f} / {abs(tau_park[3]):.2f}", "N·m",
    "unpowered, J3 turns <= 10 deg to its 0 deg stop; the rest stops it within 2 mm (R12)")
# F2 is the first (point-model) park search. The park pose and the cradle now come from park_cradle.py (vendor meshes,
# MCORE-240), which owns data/park.json; F2 keeps its rows for the record and writes data/park_f2.json only.
(Path(__file__).resolve().parent / "data" / "park_f2.json").write_text(json.dumps(dict(
    q_deg=[round(float(v / D2R), 1) for v in QPARK], contact_r=round(r_c * 1e3, 1), contact_z=round(pl[2] * 1e3, 1),
    contact_az_deg=round(az_c, 1)), indent=1))
QF2 = QPARK
# The park in use: the seated park on the cradle (park_cradle.py, data/park.json; MCORE-240, MCORE-277). Same point
# model and the same rows as the search above, so other units can quote it (ELC-PWR calc N park rule).
QPARK = np.array(json.loads((Path(__file__).resolve().parent / "data" / "park.json").read_text())["q_deg"]) * D2R
row("rows above: the first F2 search (record, retired 2026-12-16; self-collides on the vendor meshes)",
    np.array2string(np.round(QF2 / D2R, 1), separator=" "), "deg", "data/park_f2.json")
e_s = evaluate(QPARK, MOUNT, TOOLS["fork"], "ARM")
P_s = np.concatenate([w for _, w, _ in world_points(QPARK, MOUNT, TOOLS["fork"])])
row("seated park in use (data/park.json, park_cradle.py; fork attached)", np.array2string(np.round(QPARK / D2R, 1),
    separator=" "), "deg", "MCORE-240")
row("  horizontal radius of the parked arm + fork from the base axis",
    f"{np.max(np.hypot(P_s[:, 0] - MOUNT.x, P_s[:, 1] - MOUNT.y)) * 1e3:.0f}", "mm", "")
row("  top of the parked arm above the deck", f"{np.max(P_s[:, 2]) * 1e3:.0f}", "mm",
    f"roof allocation {S.WALLS[4] * 1e3:.0f}")
row("  min clearance to other stations / walls (point model; own cradle excluded); joint margin",
    f"{min(e_s['oth'], e_s['wall']) * 1e3:.0f}", "mm", f"{e_s['jm'] / D2R:.0f} deg; nearest: {e_s['worst']}")
tau_s = gravity_torques(QPARK, MOUNT, 0.18, np.array([0, 0, 0.10]))
row("  park gravity torque J2 / J3 / J4 (fork on the arm)",
    f"{abs(tau_s[1]):.2f} / {abs(tau_s[2]):.2f} / {abs(tau_s[3]):.2f}", "N·m",
    "held by the two cradle seats when unpowered (section L, park_cradle.py)")

# ================================================================= G
h("G  Arm-induced motion at the PRS tip-to-wafer (R01)")
m_mov = sum(URDF_MASS[2:]) + 0.6
a_free = 2.0     # free-space limit without a wafer (R03)
F_r = m_mov * a_free
M_cell = 144.9   # PGM-REQ mass roll-up v1.1 lower bound (ICD-01 1.3)
a_cell = F_r / M_cell
fn_iso, q_iso = 10.0, 2.5     # PRS-MFR isolators 10-12 Hz; Sorbothane Q ~ 2.5 (UNVERIFIED)
f1 = 196.0                    # PRS-MFR rev. B bridge f1 196-210 Hz (PR #30, lowest value)
f_arm = 2.0                   # dominant arm excitation with >= 100 ms ramps (sinc null at 10 Hz)
T_iso = 1 / abs(1 - (f_arm / fn_iso) ** 2)
a_gr = a_cell * T_iso
x_rel = a_gr / (2 * math.pi * f1) ** 2
row("moving mass links 2-6 + 0.6 kg", f"{m_mov:.2f}", "kg", "")
row(f"base reaction at {a_free} m/s²", f"{F_r:.1f}", "N", "")
row("cell rigid-body acceleration (cell >= 144.9 kg)", f"{a_cell * 1e3:.1f}", "mm/s²", "")
row(f"isolator transmissibility at {f_arm} Hz (fn {fn_iso} Hz)", f"{T_iso:.2f}", "", "")
row("granite acceleration", f"{a_gr * 1e3:.1f}", "mm/s²", "")
row("relative tip-to-wafer motion a/(2 pi f1)², f1 = 196 Hz", f"{x_rel * 1e9:.1f}", "nm",
    f"R01 limit 50 nm ({50 / (x_rel * 1e9):.1f}x)")
x_res = a_cell * q_iso / (2 * math.pi * f1) ** 2
row("same, if the arm excited the isolator resonance (Q 2.5)", f"{x_res * 1e9:.1f}", "nm",
    "why R03 asks for >= 100 ms acceleration ramps; R06 parks the arm during fine operations anyway")

# ================================================================= H
h("H  Power (24 V motion rail, ELC-PWR-R02 600 W)")
P_arm_peak = 24 * 10      # ORD-001: arm spec DC 24 V 10 A
P_arm_move = 150          # decisions/calcs C8 (UNVERIFIED datasheet)
P_arm_hold = 60           # estimate: 6 motors holding the parked arm (UNVERIFIED, measure in 05)
row("arm peak (vendor supply rating 24 V x 10 A)", f"{P_arm_peak}", "W", "ORD-001")
row("arm while moving (decisions C8)", f"{P_arm_move}", "W", "UNVERIFIED")
row("arm holding (estimate)", f"{P_arm_hold}", "W", "measure in 05-verification")
other = {"MCB-A + MCB-B (D3 stages)": 60, "spin ESC (one spinning at a time, allocation)": 200}
tot = P_arm_peak + sum(other.values())
for k, vv in other.items():
    row(k, f"{vv}", "W", "")
row("motion-rail worst case (arm peak + stages + one spin motor)", f"{tot}", "W",
    f"<= 600 W, margin {600 - tot} W")
row("arm peak current at 24 V", f"{P_arm_peak / 24:.1f}", "A", "fuse / cable on the arm branch: 15 A")
E_reg = 0.5 * 4.3 * 0.5 ** 2
row("kinetic energy returned in a stop (4.3 kg at 0.5 m/s, generous)", f"{E_reg:.2f}", "J",
    "the Seeed power discharge module (B601-DM) absorbs it")

# ================================================================= I
h("I  Riser (R01): 6061 square tube 90 x 90 x 3, 200 mm, clamped by 4 x M4 rods (pedestal -> arm base)")
row("riser height (top of the arm plate above the pedestal)", f"{S.RISER * 1e3:.0f}", "mm", "")
row("tube second moment of area I", f"{I_TUBE * 1e12:.3e}", "mm^4", "(b^4 - (b - 2t)^4) / 12")
A_TUBE = TUBE_B ** 2 - (TUBE_B - 2 * TUBE_T) ** 2
row("tube mass (2.70 g/cm³)", f"{A_TUBE * L_RISER * 2700:.3f}", "kg", "ADR-0017 cap 0.8 kg for the riser")
row("tilt at the arm base under the design moment", f"{th * 1e6:.1f}", "µrad", f"M {M_design:.1f} N·m")
row("TCP shift at 0.55 m reach from that tilt", f"{th * 0.55 * 1e3:.3f}", "mm", "inside the C budget")
k_rot = E_AL * I_TUBE / L_RISER
J_arm = sum(mm * 0.25 ** 2 for mm in URDF_MASS[2:]) + 0.6 * 0.5 ** 2
row("rocking frequency of the arm on the riser (lumped)", f"{math.sqrt(k_rot / J_arm) / 2 / math.pi:.0f}", "Hz",
    "far above the arm servo bandwidth")
F_pre = 2000.0   # N per M4 rod, A2-70 at ~ 1.7 N·m (VDI 2230 class value; UNVERIFIED for the thread-formed arm base)
row("M4 rod tension increment at M_design (2 rods on each side, 64 mm lever)", f"{M_design / 0.064 / 2:.0f}", "N",
    f"preload {F_pre:.0f} N per rod keeps the joints closed ({F_pre / (M_design / 0.064 / 2):.1f}x)")
row("tube end-face bearing stress under 4 x preload", f"{4 * F_pre / A_TUBE / 1e6:.1f}", "MPa", "6061-T6 yield 276 MPa")
row("same rods through the FRM-BAS pedestal (C10 pattern, Ø9 deck reliefs for the nuts)", "4 x M4", "", "no FRM-BAS change")

# ================================================================= J
h("J  Cable service loops (R14, DR-12)")
q_used = np.array([r[0] for r in RESULTS.values() if r is not None] + [QPARK])
span = (q_used.max(0) - q_used.min(0)) / D2R
for i in range(6):
    row(f"J{i + 1} range used by the study", f"{q_used[:, i].min() / D2R:.0f} .. {q_used[:, i].max() / D2R:.0f}", "deg",
        f"span {span[i]:.0f}")
r_loop = {0: 0.060, 3: 0.035, 5: 0.030}
for i, r in r_loop.items():
    travel = (Q_HI[i] - Q_LO[i] - 2 * SOFT_MARGIN)
    row(f"J{i + 1} loop length for the full soft range at r {r * 1e3:.0f} mm", f"{(travel * r + 0.05) * 1e3:.0f}", "mm",
        "r x travel + 50 mm slack")
row("changer harness: 12 conductors + 2 x PU 4 mm, base to master", "≈ 1.4", "m", "upper arm 264 + forearm 247 + "
    "wrist 150 + loops + 300 to the riser bulkhead")

# ================================================================= K
h("K  Transfer timing (R03 speeds) vs SYS-010")


def move_time(d, vmax, a):
    if d < vmax ** 2 / a:
        return 2 * math.sqrt(d / a)
    return d / vmax + vmax / a


t_free = move_time(0.60, 0.25, A_WAFER)
t_corr = 2 * move_time(0.040, 0.020, A_WAFER)
t_final = 2 * move_time(0.005, 0.005, A_WAFER)
t_vac = 0.6 + 0.1   # PRS-CHK R10: hold-down 0.61 s, release 0.087 s
t_xfer = t_free + t_corr + t_final + t_vac + 2 * 0.13 / 0.02
row("free-space move 600 mm at 250 mm/s, 1 m/s²", f"{t_free:.2f}", "s", "")
row("corridor 40 mm down and up at 20 mm/s", f"{t_corr:.2f}", "s", "")
row("final 5 mm down and up at 5 mm/s", f"{t_final:.2f}", "s", "")
row("insert + retreat 130 mm at 20 mm/s", f"{2 * 0.13 / 0.02:.1f}", "s", "")
row("one wafer transfer (place or pick incl. vacuum)", f"{t_xfer:.1f}", "s", "")
n_xfer = 2 * 11
row("transfers per wafer (plan 3.2 flow: 11 station visits, pick + place)", f"{n_xfer}", "", "")
row("arm time per wafer", f"{n_xfer * t_xfer / 60:.1f}", "min", "SYS-010: <= 8 h per TV-1 run")
t_swap = 2 * (move_time(0.5, 0.25, 2.0) + 2 * 0.06 / 0.02 + 2.0)
row("tool swap rack -> dock (2 moves, 2 couplings at 2 s)", f"{t_swap:.0f}", "s", "")

# ================================================================= L
h("L  Park cradle support (MCORE-240; outboard column + two cantilevers, Step 0 option A', MCORE-265)")
PK = json.loads((Path(__file__).resolve().parent / "data" / "park.json").read_text())
CAD = json.loads((Path(__file__).resolve().parent.parent / "cad" / "cad_report.json").read_text())
PS = PK["summary"]
import cradle_frame as CF  # noqa: E402

SY_6061, E_6061 = CF.SY_6061, CF.E_6061   # 6061-T6 yield, modulus (ASM Aerospace Specification Metals data sheet)
TPU_E, TPU_R, TPU_T = 26e6, 0.030, PS.get("sag_hit_depth", 38.1) * 1e-3   # park_cradle.py J (Winkler TPU model)
M6_AS, M5_AS, A2_70_SY = 20.1e-6, 14.2e-6, 450e6   # ISO 898-1 stress areas; ISO 3506-1 A2-70 yield 450 MPa
F_PRE = 3000.0                            # N, M6 A2-70 tie-rod at ~5 N·m (VDI 2230 class value; UNVERIFIED)
DECK_BOLT_CAP = A2_70_SY * M6_AS          # M6 A2-70 at yield, N
STRIP_DECK = 0.5 * math.pi * 6e-3 * 6.35e-3 * 0.58 * SY_6061   # M6 tapped in the 6.35 mm 6061 deck (ICD-01 1.2: 1.06 d)
P07_T = None                              # set from the CAD report below
V_FINAL = 0.020                           # m/s, fixed final park leg (park_cradle.py V_FINAL, PM 2026-12-16)
FX = CAD["cradle_fixing"]
COLD, PL, SPG = FX["column"], FX["plate"], FX["spigot"]
P07_T = FX["p07_t"] * MM                  # P07 thickness (cad: 3/8 in)
STRIP_P07 = 0.5 * math.pi * 6e-3 * P07_T * 0.58 * SY_6061   # tie-rod M6 tapped through P07
SEATS_L = {s_["link"]: s_ for s_ in PK["seats"]}
tube = CF.tube_props(COLD["b"] * MM, COLD["t"] * MM)
bar = CF.bar_props(PL["width"] * MM, PL["thickness"] * MM)
spig = CF.bar_props(SPG["b"] * MM, SPG["b"] * MM)
stiff = CF.bar_props(0.05, 0.05)
cx, cy = (v * MM for v in COLD["xy"])


def build(arm_mass: bool = False):
    fr = CF.Frame()
    base = fr.node([cx, cy, COLD["foot_z"] * MM])
    nodes, cont = {}, {}
    for link in ("link6", "link3"):
        cv = FX["cantilevers"][link]
        zc = (cv["z_top"] - PL["thickness"] / 2) * MM
        nodes[link] = (fr.node([cx, cy, zc]), fr.node([cv["head_xy"][0] * MM, cv["head_xy"][1] * MM, zc]))
        czz = np.mean([c_[2] for c_ in SEATS_L[link]["contacts_deck"]]) * MM
        cont[link] = fr.node([cv["head_xy"][0] * MM, cv["head_xy"][1] * MM, czz])
    c6, t6 = nodes["link6"]
    c3, t3 = nodes["link3"]
    fr.beam(base, c6, tube, "column lower")
    fr.beam(c6, c3, tube, "column upper")
    fr.beam(c6, t6, bar, "cantilever link6 (P11)")
    fr.beam(c3, t3, bar, "cantilever link3 (P10)")
    fr.beam(t6, cont["link6"], spig, "spigot link6", rigid=True)
    cv3 = FX["cantilevers"]["link3"]          # the link3 head stands on a C15 post (P10_DROP): flexible up to the head
    hb3 = fr.node([cv3["head_xy"][0] * MM, cv3["head_xy"][1] * MM, cv3["head_z"] * MM])
    fr.beam(t3, hb3, spig, "post link3 (C15)")
    fr.beam(hb3, cont["link3"], spig, "head link3", rigid=True)
    m = lambda key: CAD[[k for k in CAD if k.startswith(key)][0]]["mass"] / 1000   # noqa: E731
    lower = m("ARM-INT-C12 park cradle column lower")
    fr.mass = {c6: lower / 2 + m("ARM-INT-P11") / 2 + m("ARM-INT-C12 park cradle column upper") / 2,
               c3: m("ARM-INT-C12 park cradle column upper") / 2 + m("ARM-INT-P10") / 2,
               t6: m("ARM-INT-P11") / 2 + m("ARM-INT-C15 park cradle spigot link6") + m("ARM-INT-P09"),
               t3: m("ARM-INT-P10") / 2 + m("ARM-INT-C15 park cradle spigot link3") + m("ARM-INT-P08")}
    if arm_mass:
        for link, tn in (("link6", t6), ("link3", t3)):
            fr.mass[tn] += PS["seat_loads"][link]["vertical"] / g
    return fr, base, cont


fr, BASE, CONT = build()


def compliance(node: int) -> np.ndarray:
    C = np.zeros((3, 3))
    for j in range(3):
        f = np.zeros(6)
        f[j] = 1.0
        u = fr.solve(BASE, {node: f})
        C[:, j] = u[6 * node:6 * node + 3]
    return C


def flank_normal(link: str, side: float) -> np.ndarray:
    """45 deg flank contact normal into the head: across the link axis and down (park_cradle.py J, 90 deg vee)."""
    a = math.radians(SEATS_L[link]["axis_deg"])
    across = np.array([-math.sin(a), math.cos(a), 0.0]) * side
    return (across + np.array([0, 0, -1.0])) / math.sqrt(2)


def tpu_C(link: str) -> float:
    L_head = (SEATS_L[link]["x_range"][1] - SEATS_L[link]["x_range"][0]) * MM
    return 4 / 3 * TPU_E * L_head / TPU_T * math.sqrt(2 * TPU_R)


def hit_force(E: float, k_n: float, C: float) -> float:
    lo, hi = 0.0, 1e5
    for _ in range(200):
        F = 0.5 * (lo + hi)
        d = (F / C) ** (2 / 3)
        if 0.4 * C * d ** 2.5 + F ** 2 / (2 * k_n) < E:
            lo = F
        else:
            hi = F
    return lo


static = {}
for link in ("link6", "link3"):
    ld = PS["seat_loads"][link]
    C3 = compliance(CONT[link])
    worst = 0.0
    for ang in np.radians(np.arange(0, 360, 15)):
        f = np.array([ld["lateral"] * math.cos(ang), ld["lateral"] * math.sin(ang), -ld["vertical"]])
        worst = max(worst, float(np.linalg.norm(C3 @ f)))
    d_tpu = (ld["total"] / tpu_C(link)) ** (2 / 3)
    static[link] = dict(d_struct=worst, d_tpu=d_tpu, k_vert=1 / C3[2, 2], k_lat=1 / max(C3[0, 0], C3[1, 1]))
    row(f"{link} seat: static deflection, both heads seated (worst lateral direction, {ld['lateral']:.1f} N + "
        f"{ld['vertical']:.1f} N down)", f"{worst * 1e3:.3f}", "mm",
        f"lateral stiffness {static[link]['k_lat'] / 1e3:.1f} N/mm, vertical {static[link]['k_vert'] / 1e3:.1f} N/mm")
    row(f"{link} seat: TPU pad compression under {ld['total']:.1f} N (Winkler, park_cradle.py J)", f"{d_tpu * 1e3:.3f}",
        "mm", "")
# both heads seated at once: the static load case every check below adds to
F_static = {}
for link in ("link6", "link3"):
    ld = PS["seat_loads"][link]
    F_static[CONT[link]] = np.array([ld["lateral"] / math.sqrt(2), ld["lateral"] / math.sqrt(2), -ld["vertical"], 0, 0, 0])


def check_case(name: str, loads: dict) -> dict:
    u = fr.solve(BASE, loads)
    mf = fr.member_forces(u)
    worst_m, where = 1e9, ""
    for nm, (fa, fb, s_, L_) in mf.items():
        for f_ in (fa, fb):
            sig, tau = CF.stress((f_, s_))
            vm = math.sqrt(sig ** 2 + 3 * tau ** 2)
            if vm > 0 and SY_6061 / vm < worst_m:
                worst_m, where = SY_6061 / vm, nm
    fa = mf["column lower"][0]
    M_foot = math.hypot(fa[4], fa[5])
    T_foot = abs(fa[3])
    return dict(u=u, mf=mf, margin=worst_m, where=where, M_foot=M_foot, T_foot=T_foot)


cases = {"both seated (static)": dict(F_static)}
HIT = {}
for link in ("link6", "link3"):
    E = PS["sag_hit_by_head"].get(link, 0.0) * 1e-3
    best = None
    for side in (-1.0, 1.0):
        n = flank_normal(link, side)
        k_n = 1 / float(n @ compliance(CONT[link]) @ n)
        F = hit_force(E, k_n, tpu_C(link))
        if best is None or F > best[0]:
            best = (F, n, k_n)
    F, n, k_n = best
    m_seat = PS["seat_loads"][link]["vertical"] / g
    E_app = 0.5 * m_seat * V_FINAL ** 2
    F_app = hit_force(E_app, k_n, tpu_C(link))
    HIT[link] = dict(E=E, F=F, k_n=k_n, E_app=E_app, F_app=F_app)
    L_ = dict(F_static)
    L_[CONT[link]] = L_[CONT[link]] + np.r_[F * n, 0, 0, 0]
    cases[f"power-off hit on {link} ({E * 1e3:.0f} mJ) + both seated"] = L_
    row(f"{link}: power-off sag hit {E * 1e3:.0f} mJ, TPU in series with the structure "
        f"(normal stiffness {k_n / 1e3:.1f} N/mm)", f"{F:.0f}", "N",
        f"approach at {V_FINAL * 1e3:.0f} mm/s: {E_app * 1e3:.3f} mJ -> {F_app:.1f} N")
results = {k: check_case(k, v) for k, v in cases.items()}
for k, r in results.items():
    row(f"(1) {k}: smallest member margin (von Mises vs 276 MPa)", f"x {r['margin']:.1f}", "", r["where"])
# joints and fasteners under the worst case
worst_case = max(results.values(), key=lambda r: r["M_foot"])
M_open = F_PRE * COLD["b"] * MM / 2
M_f = worst_case["M_foot"]
T_rod = F_PRE if M_f <= M_open else M_f / (COLD["b"] * MM / 2)
rod_m = min(A2_70_SY * M6_AS / T_rod, STRIP_P07 / T_rod)
row("(4) column foot: moment / preload-held moment", f"{M_f:.1f} / {M_open:.1f}", "N·m",
    ("closed" if M_f <= M_open else "opens") + f": tie-rod {T_rod:.0f} N, x {rod_m:.1f} (M6 A2-70, thread in P07)")
pocket = COLD["pocket"] * MM
tw = COLD["t"] * MM
b_ = COLD["b"] * MM
M_joint = max(math.hypot(r["mf"]["column upper"][0][4], r["mf"]["column upper"][0][5]) for r in results.values())
p_bear = M_joint / (pocket ** 2 / 6 * b_)            # tube end bearing on the pocket wall (linear distribution)
row("(4) tube-in-pocket joints at P11 / P10: bearing on the pocket wall", f"{p_bear / 1e6:.0f}", "MPa",
    f"x {SY_6061 / p_bear:.1f} (10 mm pockets)")
M_sp, F_sp_lat = 0.0, 0.0
for link in ("link6", "link3"):
    h_c = np.mean([c_[2] for c_ in SEATS_L[link]["contacts_deck"]]) - FX["cantilevers"][link]["z_top"]
    F_lat = HIT[link]["F"] / math.sqrt(2) + PS["seat_loads"][link]["lateral"]
    M_sp = max(M_sp, F_lat * h_c * MM)
    F_sp_lat = max(F_sp_lat, F_lat)
s_sp = M_sp / spig["Z"]
p_sp = M_sp / ((SPG["pocket"] * MM) ** 2 / 6 * SPG["b"] * MM)
row("(4) head spigot (3/4 in bar): bending at the plate top / bearing in its 12 mm pocket",
    f"{s_sp / 1e6:.0f} / {p_sp / 1e6:.0f}", "MPa", f"x {SY_6061 / max(s_sp, p_sp):.1f}")
row("(4) spigot M5 A2-70 retaining screw: uplift only (hits push the head down into the pocket)",
    f"{A2_70_SY * M5_AS / 1e3:.1f}", "kN", "no tensile load in the park cases")
# P07 and its deck screws: the foot moment reacted by the nearest fixing
foot = np.array(COLD["xy"])
lever = min(np.hypot(*(foot - np.array(q_))) for q_ in [FX["pin"]] + FX["bolts"]) * MM
T_bolt = M_f / lever + 0.0
bolt_m = min(DECK_BOLT_CAP, STRIP_DECK) / T_bolt
s_p07 = M_f / (2 * b_ * P07_T ** 2 / 6)
row(f"(4) P07 deck screws: tension at the nearest fixing ({lever * 1e3:.0f} mm)", f"{T_bolt:.0f}", "N",
    f"x {bolt_m:.1f} (M6 A2-70 {DECK_BOLT_CAP / 1e3:.1f} kN; thread in the 6.35 mm deck {STRIP_DECK / 1e3:.1f} kN)")
row(f"(4) P07 plate bending under the column foot ({P07_T * 1e3:.3f} mm, effective width 2b)", f"{s_p07 / 1e6:.0f}", "MPa",
    f"x {SY_6061 / s_p07:.1f}")
f1 = fr.first_frequency(BASE)
fr_arm, base_arm, _ = build(arm_mass=True)
f1_arm = fr_arm.first_frequency(base_arm)
f_rock = math.sqrt(k_rot / J_arm) / 2 / math.pi          # section I
row("(3) first natural frequency, column + cantilevers + heads (empty)", f"{f1:.0f}", "Hz",
    f"with the parked arm's seat masses: {f1_arm:.0f} Hz; riser rocking mode {f_rock:.0f} Hz")
d3 = static["link3"]["d_struct"] * 1e3
d6 = static["link6"]["d_struct"] * 1e3
SEAT_CLEAR = {"link3": 2.67, "link6": 7.43}   # mm: twin (strict) at the seat, real CAD: link4 -> P08, link6 -> C15 link6
for link, cl in SEAT_CLEAR.items():
    rem = cl - static[link]["d_struct"] * 1e3 - static[link]["d_tpu"] * 1e3
    row(f"{link} seat: nearest non-seating body at park ({cl:.2f} mm) less deflection and TPU compression",
        f"{rem:.2f}", "mm", f"fit floor 1.0 mm: x {rem / 1.0:.1f}")
stack, cap3 = 0.56, 1.0
row("link3 capture after the static deflection: 1.0 - (0.56 + deflection)", f"{cap3 - stack - d3:+.2f}", "mm",
    "the deflection is a repeatable offset under the same load, taught out at park")
margins = [r["margin"] for r in results.values()] + [rod_m, SY_6061 / p_bear, SY_6061 / max(s_sp, p_sp), bolt_m,
                                                    SY_6061 / s_p07]
worst = min(margins)
row("smallest strength margin (members, tie-rod, pockets, spigots, deck screws, P07)", f"x {worst:.1f}", "",
    "target x 2 (any margin under 2 goes back to the PM)")
(Path(__file__).resolve().parent / "data" / "cradle_columns.json").write_text(json.dumps({
    "model": "3D frame (calcs/cradle_frame.py): one 1 x 1/8 in column, P10/P11 cantilevers 25 x 25, C15 spigots",
    "static": {k: {kk: round(vv, 6) for kk, vv in v.items()} for k, v in static.items()},
    "hit": {k: {kk: round(vv, 6) for kk, vv in v.items()} for k, v in HIT.items()},
    "cases": {k: dict(margin=round(r["margin"], 2), where=r["where"], M_foot=round(r["M_foot"], 3),
                      T_foot=round(r["T_foot"], 3)) for k, r in results.items()},
    "f1_hz": round(f1, 1), "f1_arm_hz": round(f1_arm, 1), "f_rock_hz": round(f_rock, 1),
    "tie_rod": dict(M_foot=round(M_f, 3), M_open=round(M_open, 3), T=round(T_rod, 1), margin=round(rod_m, 2)),
    "pocket_bearing_mpa": round(p_bear / 1e6, 2), "spigot": dict(sigma_mpa=round(s_sp / 1e6, 2),
                                                              bearing_mpa=round(p_sp / 1e6, 2)),
    "deck_screw": dict(T=round(T_bolt, 1), margin=round(bolt_m, 2)), "p07_sigma_mpa": round(s_p07 / 1e6, 2),
    "seat_clear_remaining_mm": {k: round(cl - static[k]["d_struct"] * 1e3 - static[k]["d_tpu"] * 1e3, 3)
                                for k, cl in SEAT_CLEAR.items()},
    "smallest_margin": round(worst, 2)}, indent=1))

# ================================================================= poses draft
lines = ["# DRAFT poses from calcs/arm_calcs.py (design B1/B2/F2). Joint angles in degrees, URDF zero.",
         "# Re-taught on the real cell in 04-build (R04); this file seeds config/poses.yaml.",
         f"riser_mm: {S.RISER * 1e3:.0f}", "stations:"]
for nm, poses in SEQ.items():
    lines.append(f"  {nm.replace(' ', '_')}:")
    for k, q in poses.items():
        lines.append(f"    {k}: [{', '.join(f'{v / D2R:.1f}' for v in q)}]")
lines.append(f"park: [{', '.join(f'{v / D2R:.1f}' for v in QPARK)}]")
(Path(__file__).resolve().parent / "poses_draft.yaml").write_text("\n".join(lines) + "\n")
print("\nposes_draft.yaml and data/park_f2.json written (data/park.json is park_cradle.py's).")
print("\nDone.")
