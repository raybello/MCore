#!/usr/bin/env python3
"""ARM-RCK arm check (ARM-RCK-R11, R12, R13, R18) with the ARM-INT model, for the frozen slot layout of rck_params.

Model (imported, not copied; rck_model.py): ARM-INT B601-DM URDF + collision points, 200 mm riser, study.py rules;
FRM-ENC scene (PR #56: CUR-HOT, CTS-SPN, WET-EXH, real walls/roof, enclosure bodies) with ARM-INT's "RCK rack" box
removed; ARM-ATC master with the 5 deg wedge (PR #58); the designed ARM-WEE fork (PR #61). The rack is its real
geometry: every cradle (yoke, pedestals, lead-in posts, magnet boss, column) and every parked tool (docking tools as
the ICD-02 80 x 80 + working-arm envelope, the fork as designed) as 4 mm point clouds.

Sections
  R  every slot: pick (empty master: approach 60 mm -> T; with the tool: lift 60 mm) = place reversed; 2 mm steps,
     continuous IK; links >= 10 mm from the rack, master + carried tool >= 10 mm from the other slots, other rules
  P  parked envelopes (R12): every pair of slots, other stations, arm-base keep-out, walls
  H  hot surfaces (R13): rack + parked tools to the CUR-HOT plate and lid (closed and open)
  X  accessories (R18): a docking tool on the arm dips its working point into the purge cup / brush / target
  E  every other hand-off path with the rack present (rule >= 20 mm from every rack body): the designed fork paths
     as accepted at the ARM-WEE review (CUR, CTS, WET 166 deg / 60 mm, WIO-PAL (240, 120), WIO-CAS (130, 120), PRS
     chuck) and ARM-INT's own sequence for the PRS dock, feeders, trays and up-camera
  B  baseline: the ICD-01 1.3 slot list with the same bodies (why the layout changed, design Q2)

    python3 rck_arm_check.py > rck_arm_check_output.txt      # ~20 min; run from this folder
"""
import json
import math

import numpy as np

import rck_model as M
import rck_params as P
import rck_paths as RP

AM, study, MOUNT, W, GE = M.AM, M.study, M.MOUNT, M.W, M.GE
MM = 1e-3
D2R = AM.D2R
SUMMARY, TRACES, QS = {}, {}, {}


def acc_cloud():
    acc = getattr(P, "ACC", None)
    if acc is None:
        return np.zeros((0, 3))
    (x, y), yaw, top = acc["xy"], acc["yaw"], acc["top"]
    pts = np.vstack([M.box_fm(-36, 36, -11, 11, top - 12 - P.Z_T, top - P.Z_T),
                     M.box_fm(-P.COL_W / 2, P.COL_W / 2, -P.COL_W / 2, P.COL_W / 2, P.BASE_TOP - P.Z_T, top - 12 - P.Z_T)])
    return M.fm_to_deck(pts, (x, y), yaw)


M.use_scene(False)
CL = M.slot_clouds()
ACC = acc_cloud()
if len(ACC):
    CL["acc"] = dict(name="accessories", cls="-", xy=P.ACC["xy"], yaw=P.ACC["yaw"], tool=ACC, cradle=np.zeros((0, 3)))
RACK = RP.Rack(CL)
# the wafer paths run with the fork on the arm: its slot is empty then. The fork is not a rack body for them, but its
# EMPTY cradle (yoke, column, base plate E) is. Until PM round 3 (SW-ORC finding F1, MCORE-226) this line dropped the
# whole class F slot, cradle included, so the cradle at (440, 580) was never checked against the CTS and WET paths.
RACK_NF = RP.Rack({k: (dict(v, tool=np.zeros((0, 3))) if v["cls"] == "F" else v) for k, v in CL.items()})
print("ARM-RCK arm check: ARM-INT model, FRM-ENC scene (RCK box replaced by the real rack), ARM-ATC master, ARM-WEE fork")
print(f"  rack point clouds: grid {M.GRID:.0f} mm, radius {M.RAD:.2f} mm (conservative)")
for k, (nm, cls, xy, yaw) in P.SLOTS.items():
    print(f"  slot {k} {nm:9s} class {cls}  plate centre ({xy[0]:.0f}, {xy[1]:.0f}), z {P.Z_T_CLS[cls]:.0f}, yaw {yaw:6.1f} "
          f"(tool hangs toward deck heading {yaw + 90:.0f} deg)")

# ================================================================= R
print("\nR  pick / place path at every slot (2 mm steps, continuous IK, 4 IK seeds; arm links >= 10 mm from the rack, "
      "carried tool + master >= 5 mm from the other slots)")
ok_all = True
for k in P.SLOTS:
    r = RP.slot_path(RACK, k)
    nm = P.SLOTS[k][0]
    if r is None:
        print(f"  slot {k} {nm:9s} no continuous IK path -> FAIL")
        ok_all = False
        continue
    sc, e, where, trace, q0, qs = r
    TRACES[f"slot {k}"] = trace
    QS[f"slot {k}"] = qs
    ok_all &= sc >= 0
    print(f"  slot {k} {nm:9s} {sc:6.2f} {'pass' if sc >= 0 else 'FAIL'}  worst at {where}: {RP.fmt(e)}")
    mins = {"other stations": min(t[2] for t in trace), "arm links -> rack": min(t[3] for t in trace),
            "master + tool -> other slots": min(t[4] for t in trace), "joint margin": min(t[5] for t in trace),
            "walls": min(t[6] for t in trace)}
    print("        along the whole path: " + ", ".join(f"{a} {b:.1f}" for a, b in mins.items()))
    SUMMARY[f"slot {k}"] = dict(name=nm, score=round(sc, 3), **{a: round(b, 1) for a, b in mins.items()})
print(f"  -> {'every slot passes' if ok_all else 'at least one slot FAILS'}")

# ================================================================= P
print("\nP  parked envelopes (R12): pairs >= 5 mm (static, 80 x 80 allowances), other stations >= 20, arm-base keep-out r 100, "
      "walls >= 30")
ks = list(P.SLOTS)
pmin = 9e9
for i in ks:
    for j in ks:
        if i < j:
            a = np.vstack([CL[i]["tool"], CL[i]["cradle"]])
            b = np.vstack([CL[j]["tool"], CL[j]["cradle"]])
            d = M.min_dist(a, b)
            pmin = min(pmin, d)
            print(f"  slot {i} - slot {j}: {d:6.1f} mm")
if len(ACC):
    for i in ks:
        d = M.min_dist(np.vstack([CL[i]["tool"], CL[i]["cradle"]]), ACC)
        pmin = min(pmin, d)
        print(f"  slot {i} - accessories: {d:6.1f} mm")
boxes = M.station_boxes()
allp = np.vstack([np.vstack([v["tool"], v["cradle"]]) for v in CL.values()])
st = sorted((M.box_dist_mm(allp, b), b.name) for b in boxes)[:3]
bx, by, br = P.ARM_BASE
d_base = float(np.min(np.hypot(allp[:, 0] - bx, allp[:, 1] - by))) - M.RAD - br
print(f"  nearest other stations: " + ", ".join(f"{n} {d:.1f}" for d, n in st))
print(f"  arm-base keep-out (r 100 about (480, 400)): {d_base:.1f} mm outside")
print(f"  walls: {M.walls_dist_mm(allp):.1f} mm")
SUMMARY["parked"] = dict(pairs_min=round(pmin, 1), stations_min=round(st[0][0], 1), nearest=st[0][1],
                         base_keepout=round(d_base, 1))

# ================================================================= H
print("\nH  hot surfaces (R13 >= 43 mm): CUR-HOT plate and lid")
hot = []
for lid in (False, True):
    M.use_scene(lid)
    for b in M.station_boxes():
        if b.station == "CUR" and ("lid" in b.name or "plate" in b.name):
            d = M.box_dist_mm(allp, b)
            hot.append(d)
            print(f"  {b.name:24s} ({'lid open' if lid else 'lid closed'}): {d:6.1f} mm")
M.use_scene(False)
print(f"  -> {min(hot):.1f} mm ({'meets' if min(hot) >= P.HOT_MIN else 'BELOW'} 43)")
SUMMARY["hot_min"] = round(min(hot), 1)

# ================================================================= X
print("\nX  accessories (R18): docking tool on the arm, working point 120 mm toward Fm +Y, 49.5 mm under T; approach "
      "40 mm above, dip 8 mm, back up (2 mm steps)")
if getattr(P, "ACC", None):
    acc = P.ACC
    WP = np.array([0.0, P.PLATE_TO_C + 60.0, -49.5])            # optical axis 120 mm from the plate axis (ICD-02 2.10)
    for nm, off in (("purge cup", -24.0), ("brush", 0.0), ("scribe target", 24.0)):
        c, s = math.cos(math.radians(acc["yaw"])), math.sin(math.radians(acc["yaw"]))
        tgt = np.array([acc["xy"][0] + c * off, acc["xy"][1] + s * off, acc["top"] + (2.0 if "target" in nm else -6.0)])
        best = None
        for tyaw in np.arange(-180, 180, 15.0):
            Rz = M.rot(tyaw)
            T = tgt - Rz @ WP
            p = T * MM
            R = RP.R_slot(tyaw)
            up = p + np.array([0, 0, .040])
            tool = RP.CARRIED["D"]
            for q0 in study.solve_pose(up, R, MOUNT, tool, study.MAP, k=6)[:2]:
                q, worst, ok = q0, 9.0, True
                wst = None
                for pp in RP.line(up, p) + RP.line(p, up):
                    qn = study.follow(q, pp, R, MOUNT, tool)
                    if qn is None or np.max(np.abs(qn - q)) > 15 * D2R:
                        ok = False
                        break
                    q = qn
                    e = study.evaluate(q, MOUNT, tool, "RCK")
                    e["rack_arm"] = RACK.arm_to_rack(q, tool)
                    sc = min(study.score(e), e["rack_arm"] / 10 - 1)
                    if sc < worst:
                        worst, wst = sc, e
                if ok and (best is None or worst > best[0]):
                    best = (worst, wst, tyaw)
        if best is None:
            print(f"  {nm:14s} no continuous path -> FAIL")
            continue
        sc, e, tyaw = best
        print(f"  {nm:14s} tool yaw {tyaw:6.0f}: {sc:6.2f} {'pass' if sc >= 0 else 'FAIL'}  jm {e['jm'] / D2R:5.1f}, other "
              f"{e['oth'] * 1e3:6.1f} ({e['worst']}), arm->rack {e['rack_arm']:6.1f}, wall {e['wall'] * 1e3:6.1f}")
        SUMMARY[f"acc {nm}"] = dict(score=round(sc, 3), yaw=float(tyaw))
else:
    print("  (no accessory position in rck_params.ACC)")

# ================================================================= E
print("\nE  every other hand-off path with the rack present (rule: arm + tool >= 20 mm from every rack body; the wafer "
      "paths are run by the fork, so its own slot is empty then; the docking-tool paths see the parked fork)")
X = W["X"]
CP = W["CP"]
ox, oy = CP.STATION_XY
fw, fe = W["FORK_W"], W["FORK_E"]
fork_cases = [
    ("CUR hotplate (design path, lid open)", None),
    ("CTS coater (design path)", None),
    ("WET spin-etch 166 deg, retreat 60 (ARM-WEE Q3)", ("WET", W["WET_P"], 166.0, X.APPROACH_DZ * MM, .060, 0.0, False,
                                                        False)),
    ("WIO-PAL (255, 120) -70 deg, retreat 70 (PR #66)", ("WIO", np.array((.255, .120, .160)), -70.0, .030, .070, 0.0,
                                                         False, False)),
    *[(f"WIO-CAS (130, 120) z {z}, -110 deg, retreat 90 (PR #66)", ("WIO", np.array((.130, .120, z / 1e3)), -110.0, 0.0,
                                                                    .090, 0.0, True, False)) for z in (180, 190, 200, 210, 220)],
    ("PRS chuck (A 15, retreat 130 along -Y)", None),
]
emin = 9e9
for nm, ov in fork_cases:
    GE["g"]["rck_boxes"] = lambda: []
    r = W["run_case"](nm if ov is None else "CUR hotplate (design path, lid open)", fw, fe, override=ov,
                      extra=lambda q, tl: (RACK_NF.all_to_rack(q, tl), "rack"))
    M.use_scene(False)
    if r is None:
        print(f"  {nm:58s} no continuous IK path")
        continue
    sc, e, where, xm = r
    emin = min(emin, xm[0])
    print(f"  {nm:58s} study {sc:6.2f} ({where}); rack {xm[0]:6.1f} mm at {xm[1]}  "
          f"{'pass' if xm[0] >= 20 else 'FAIL'}")
    SUMMARY[f"E {nm}"] = dict(score=round(sc, 3), rack_mm=round(xm[0], 1))
for t in M.S.TARGETS:
    if t["station"] in ("RCK", "CUR", "CTS", "WET", "WIO") or t["kind"] == "fork":
        continue
    M.use_scene(False)
    b = study.best_pose(t, MOUNT)
    if b is None:
        print(f"  {t['name']:58s} no pose")
        continue
    s, q, d, R, e, _ = b
    seq = study.sequence(t, d)
    pt = np.array(t["p"])
    w, qs = GE["walk"](q, R, study.TL[t["kind"]], [("approach", pt, seq["approach"], "q0")], t["station"])
    dr = min(RACK.all_to_rack(qq, study.TL[t["kind"]]) for qq in qs) if qs else float("nan")
    emin = min(emin, dr)
    print(f"  {t['name']:58s} study {('-' if w is None else f'{w[0]:6.2f}')}; rack {dr:6.1f} mm  "
          f"{'pass' if dr >= 20 else 'FAIL'}")
    SUMMARY[f"E {t['name']}"] = dict(rack_mm=round(dr, 1))
print(f"  -> nearest approach of any other path to the rack: {emin:.1f} mm ({'meets' if emin >= 20 else 'BELOW'} 20)")
SUMMARY["E_min"] = round(emin, 1)

# ================================================================= B
print("\nB  baseline: ICD-01 1.3 slot list with the ARM-ATC best yaws (atc_arm_check R) and the same bodies")
base = {1: ("scribe", "D", (195.0, 305.0), 150.0), 2: ("probe", "D", (275.0, 305.0), -150.0),
        3: ("dispense", "D", (355.0, 305.0), -150.0), 4: ("nozzle", "D", (355.0, 225.0), -120.0),
        5: ("fork", "F", (275.0, 225.0), 90.0), 6: ("spare", "D", (325.0, 395.0), -180.0)}
CB = M.slot_clouds(base)
worst = 9e9
for i in base:
    for j in base:
        if i < j:
            d = M.min_dist(np.vstack([CB[i]["tool"], CB[i]["cradle"]]), np.vstack([CB[j]["tool"], CB[j]["cradle"]]))
            worst = min(worst, d)
            if d < P.CLR_PARKED:
                print(f"  slot {i} - slot {j}: {d:6.1f} mm (R12 5)")
print(f"  -> worst pair {worst:.1f} mm: the ICD-01 list does not hold the docking tools with the 60 mm bracket")
SUMMARY["baseline_worst_pair"] = round(worst, 1)

(M.HERE / "rck_arm_check_traces.json").write_text(json.dumps({"traces": TRACES, "summary": SUMMARY, "q": QS},
                                                             default=str))
print("\nReading: score >= 0 meets every rule. 'other' = arm links + master + tool to the nearest other station / "
      "enclosure body (>= 20); 'arm->rack' = arm links to every rack body (own station, >= 10); 'tool->other slots' = "
      "master + carried tool to the other slots' cradles and parked tools (>= 10). Traces: rck_arm_check_traces.json.")
