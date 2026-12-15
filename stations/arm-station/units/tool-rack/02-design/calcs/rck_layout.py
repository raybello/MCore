#!/usr/bin/env python3
"""ARM-RCK slot layout search (design Q2): where can five docking tools (ICD-02 80 x 80 body 60 mm off the plate axis,
working arm to 126 mm) and the fork (ARM-WEE, slot 5 at yaw 90, fixed) park so that

  G  every parked tool + cradle is >= 20 mm from every other station body (FRM-ENC scene), >= 30 mm inside the walls,
     outside the r 100 arm-base keep-out (ICD-01 1.5), >= 43 mm from the CUR-HOT plate and lid (R13);
  P  parked tools and cradles of different slots are >= 10 mm apart (R12);
  A  the pick path at every slot passes the arm check (rck_paths.slot_path, R11).

Method: candidates on a 10 mm x 10 mm x 15 deg grid; G filters each candidate; a beam search (width BEAM) picks 5
mutually compatible candidates (P on a 4 mm plan raster of each candidate's footprint dilated by 10 mm, conservative:
it ignores height differences) minimising the footprint outside the RCK zone and the ARM-WEE bay; the best layouts
are then walked with the arm (A), candidates that fail are dropped and the search repeats.

    python3 rck_layout.py > rck_layout_output.txt          # ~25 min; run from this folder
"""
import json
import math
import time

import numpy as np

import rck_model as M
import rck_params as P
import rck_paths as RP

t0 = time.time()
M.use_scene(lid_open=False)
BOX_CLOSED = M.station_boxes()
M.use_scene(lid_open=True)
BOX_OPEN = [b for b in M.station_boxes() if b.station == "CUR"]
M.use_scene(lid_open=False)
HOT = [b for b in BOX_CLOSED + BOX_OPEN if b.station == "CUR" and ("lid" in b.name or "plate" in b.name)]

TOOL_D = M.parked_tool_fm("D")
CRAD_D = M.cradle_fm("D")
FORK = M.slot_clouds({5: P.SLOT_FORK_ARM_WEE})[5]
FORK_ALL = np.vstack([FORK["tool"], FORK["cradle"]])

# plan raster (4 mm) over the search region (only used to pre-filter against the fork)
X0, X1, Y0, Y1, RES = 40.0, 700.0, 40.0, 700.0, 4.0
NX, NY = int((X1 - X0) / RES), int((Y1 - Y0) / RES)
XR, YR = (110.0, 600.0), (110.0, 610.0)        # plate-centre search window: RCK zone + the open arm corridor (ICD-01 1.5)
VOX = 6.0                                      # 3D voxel size for the tool-to-tool check (P)


def raster(pts, dilate=0.0):
    m = np.zeros((NX, NY), bool)
    ix = ((pts[:, 0] - X0) / RES).astype(int)
    iy = ((pts[:, 1] - Y0) / RES).astype(int)
    ok = (ix >= 0) & (ix < NX) & (iy >= 0) & (iy < NY)
    m[ix[ok], iy[ok]] = True
    if dilate > 0:
        r = int(math.ceil((dilate + 2 * M.RAD) / RES))
        out = np.zeros_like(m)
        xs, ys = np.nonzero(m)
        for dx in range(-r, r + 1):
            for dy in range(-r, r + 1):
                if dx * dx + dy * dy <= r * r:
                    xx, yy = xs + dx, ys + dy
                    k = (xx >= 0) & (xx < NX) & (yy >= 0) & (yy < NY)
                    out[xx[k], yy[k]] = True
        m = out
    return m


def in_zone(xy):
    x, y = xy[:, 0], xy[:, 1]
    rck = (x >= 155) & (x <= 395) & (y >= 185) & (y <= 435) & ~((x < 260) & (y > 338))
    bay = (x >= 132) & (x <= 314) & (y >= 186) & (y <= 264)        # ARM-WEE hanging bay (MCORE-187)
    return rck | bay


def geom_ok(pts):
    """G: (ok, min to stations, min to walls, min to arm-base circle, min to hot)."""
    d_st = min(M.box_dist_mm(pts, b) for b in BOX_CLOSED)
    if d_st < P.CLR_OTHER:
        return False, d_st, 0, 0, 0
    d_w = M.walls_dist_mm(pts)
    bx, by, br = P.ARM_BASE
    d_b = float(np.min(np.hypot(pts[:, 0] - bx, pts[:, 1] - by))) - M.RAD - br
    d_h = min(M.box_dist_mm(pts, b) for b in HOT)
    d_open = min(M.box_dist_mm(pts, b) for b in BOX_OPEN)
    ok = d_w >= P.WALL_IN and d_b >= 0 and d_h >= P.HOT_MIN and d_open >= P.CLR_OTHER
    return ok, d_st, d_w, d_b, d_h


def vox(pts, dil=0.0):
    """encoded 5 mm voxel indices of a cloud, optionally dilated by dil + 2 RAD (conservative by <= 1 voxel)."""
    ijk = np.floor((pts - np.array([0.0, 0.0, -100.0])) / VOX).astype(np.int64)
    ijk = np.unique(ijk, axis=0)
    if dil > 0:
        r = int(math.ceil((dil + 2 * M.RAD) / VOX))
        g = np.arange(-r, r + 1)
        off = np.array([(a, b, c) for a in g for b in g for c in g if a * a + b * b + c * c <= r * r])
        ijk = np.unique((ijk[:, None, :] + off[None, :, :]).reshape(-1, 3), axis=0)
    return np.sort(ijk[:, 0] * 1_000_000 + ijk[:, 1] * 1_000 + ijk[:, 2])


def clash(a, bd):
    return np.isin(a, bd, assume_unique=True).any()


print("ARM-RCK slot layout search")
print(f"  window for plate centres x {XR[0]:.0f}..{XR[1]:.0f}, y {YR[0]:.0f}..{YR[1]:.0f}, yaw step 15 deg, 10 mm grid; "
      f"tool-to-tool check on {VOX:.0f} mm voxels dilated by {P.CLR_TOOL_TOOL:.0f} mm + 2 x {M.RAD:.2f}")
TOOL_F = M.parked_tool_fm("F")
CRAD_F = M.cradle_fm("F")
CACHE = M.HERE / "rck_layout_cache2.pkl"     # git-ignored: candidate voxels (regenerated when missing)
import pickle
if CACHE.exists():
    cands = pickle.loads(CACHE.read_bytes())
    print(f"  candidates from {CACHE.name}")
else:
    def gen_column(x):
        out_ = []
        for y in np.arange(YR[0], YR[1] + 1, 10.0):
            if math.hypot(x - 480, y - 400) < 120:
                continue
            for yaw in np.arange(-180, 180, 15.0):
                for cls, tl, cr in (("D", TOOL_D, CRAD_D), ("F", TOOL_F, CRAD_F)):
                    z = P.Z_T_CLS[cls]
                    pts = np.vstack([M.fm_to_deck(tl, (x, y), yaw, z), M.fm_to_deck(cr, (x, y), yaw, z)])
                    ok, d_st, d_w, d_b, d_h = geom_ok(pts)
                    if not ok:
                        continue
                    out = int(np.count_nonzero(~in_zone(pts[:, :2])))
                    out_.append(dict(cls=cls, xy=(float(x), float(y)), yaw=float(yaw), out=out, d_st=d_st, d_h=d_h,
                                     v=vox(pts), vd=vox(pts, P.CLR_TOOL_TOOL)))
        return out_

    import multiprocessing as mp
    with mp.get_context("fork").Pool(8) as pool:
        cols = pool.map(gen_column, list(np.arange(XR[0], XR[1] + 1, 10.0)))
    cands = {"D": [], "F": []}
    for col in cols:
        for c in col:
            cands[c["cls"]].append(c)
    CACHE.write_bytes(pickle.dumps(cands))
print(f"  G: {len(cands['D'])} docking-tool and {len(cands['F'])} fork candidates pass the station, wall, arm-base and "
      f"hot-surface checks; voxels done ({time.time() - t0:.0f} s)")
POOL_D = 2500                                   # the docking candidates with the fewest points outside the zone
# (no pruning: the beam search below needs the whole pool)

# the ARM-WEE slot 5 pose is off the 10 mm grid (x 275): add it as its own candidate
_pts = np.vstack([M.fm_to_deck(TOOL_F, P.SLOT_FORK_ARM_WEE[2], P.SLOT_FORK_ARM_WEE[3], 200.0),
                  M.fm_to_deck(CRAD_F, P.SLOT_FORK_ARM_WEE[2], P.SLOT_FORK_ARM_WEE[3], 200.0)])
_ok = geom_ok(_pts)
FORK_FIXED = [dict(cls="F", xy=tuple(P.SLOT_FORK_ARM_WEE[2]), yaw=float(P.SLOT_FORK_ARM_WEE[3]), out=int(np.count_nonzero(~in_zone(_pts[:, :2]))),
                   d_st=_ok[1], d_h=_ok[4], v=vox(_pts), vd=vox(_pts, P.CLR_TOOL_TOOL))] if _ok[0] else []
print(f"  ARM-WEE slot 5 {P.SLOT_FORK_ARM_WEE[2]} yaw {P.SLOT_FORK_ARM_WEE[3]:.0f} is a valid fork candidate: {bool(FORK_FIXED)}")

# A0: arm end-point prefilter (no rack bodies yet): IK at T + 60 (empty master) and at T (carried tool); both must meet
# the study rules (joint margin, other stations, walls, sigma_min) with score >= 0.05. The full path with the rack is
# walked later (A). Cached in rck_layout_arm.pkl (git-ignored).
ARMC = M.HERE / "rck_layout_arm2.pkl"


def endpoint_score(c):
    p = np.array([c["xy"][0] * 1e-3, c["xy"][1] * 1e-3, P.Z_T_CLS[c["cls"]] * 1e-3])
    R = RP.R_slot(c["yaw"])
    tool = RP.CARRIED[c["cls"]]
    best = -9.0
    for q0 in M.study.solve_pose(p, R, M.MOUNT, tool, M.study.MAP, k=6)[:3]:
        e = M.study.evaluate(q0, M.MOUNT, tool, "RCK")
        s0 = M.study.score(e)
        q1 = M.study.follow(q0, p + np.array([0, 0, .060]), R, M.MOUNT, tool)
        if q1 is None:
            continue
        s1 = M.study.score(M.study.evaluate(q1, M.MOUNT, tool, "RCK"))
        best = max(best, min(s0, s1))
    return best


def _score_chunk(chunk):
    return [endpoint_score(c) for c in chunk]


if ARMC.exists():
    sc = pickle.loads(ARMC.read_bytes())
else:
    import multiprocessing as mp
    allc = cands["D"] + cands["F"] + FORK_FIXED
    chunks = [allc[i::8] for i in range(8)]
    with mp.get_context("fork").Pool(8) as pool:
        res = pool.map(_score_chunk, chunks)
    sc = {}
    for ch, r in zip(chunks, res):
        for c, v in zip(ch, r):
            sc[(c["cls"], c["xy"], c["yaw"])] = v
    ARMC.write_bytes(pickle.dumps(sc))
for cls in ("D", "F"):
    n0 = len(cands[cls])
    cands[cls] = [c for c in cands[cls] if sc.get((cls, c["xy"], c["yaw"]), -9) >= 0.05]
    print(f"  A0: {len(cands[cls])} of {n0} class {cls} candidates reach T and T + 60 with score >= 0.05")
FORK_FIXED = [c for c in FORK_FIXED if sc.get(("F", c["xy"], c["yaw"]), -9) >= 0.05] or FORK_FIXED
print(f"  ({time.time() - t0:.0f} s)")

# S: every other station's swept path (rck_sweep.py: arm links + tool + wafer along each accepted hand-off path) must
# stay >= 20 mm from the parked tool and its cradle (R11, second sentence). Voxel centres +- half the 6 mm diagonal.
from scipy.spatial import cKDTree
SW = np.load(M.HERE / "rck_sweep.npz")["pts"]
SWT = cKDTree(SW[:, :3])


def sweep_clear(v):
    c = np.column_stack([(v // 1_000_000) * VOX + VOX / 2, ((v // 1_000) % 1_000) * VOX + VOX / 2,
                         (v % 1_000) * VOX - 100.0 + VOX / 2])
    d, i = SWT.query(c, k=6, distance_upper_bound=80.0)
    ok = np.isfinite(d)
    if not ok.any():
        return 80.0
    return float(np.min(np.where(ok, d - SW[np.minimum(i, len(SW) - 1), 3], 9e9)) - VOX * math.sqrt(3) / 2)


for cls in ("D",):
    n0 = len(cands[cls])
    for c in cands[cls]:
        c["sw"] = sweep_clear(c["v"])
    cands[cls] = [c for c in cands[cls] if c["sw"] >= P.CLR_OTHER]
    print(f"  S: {len(cands[cls])} of {n0} class {cls} candidates keep >= 20 mm from every other station's swept path")
# The fork is parked only while a docking tool is on the arm: it must clear the docking-tool paths (PRS dock, feeders,
# trays, up-camera), not the wafer paths it serves itself (CUR, CTS, WET, WIO, PRS chuck).
_L = np.load(M.HERE / "rck_sweep_labelled.npz")
_wafer = [i for i, n in enumerate(_L["labels"]) if not (str(n).startswith("PRS dock") or str(n).startswith("FDR"))]
_m = ~np.isin(_L["pts"][:, 4], _wafer)
SWF = _L["pts"][_m][:, :4].copy()
SWF[:, 3] += 2.0 * math.sqrt(3)
SWFT = cKDTree(SWF[:, :3])


def sweep_clear_fork(v):
    c = np.column_stack([(v // 1_000_000) * VOX + VOX / 2, ((v // 1_000) % 1_000) * VOX + VOX / 2,
                         (v % 1_000) * VOX - 100.0 + VOX / 2])
    d, i = SWFT.query(c, k=6, distance_upper_bound=80.0)
    ok = np.isfinite(d)
    if not ok.any():
        return 80.0
    return float(np.min(np.where(ok, d - SWF[np.minimum(i, len(SWF) - 1), 3], 9e9)) - VOX * math.sqrt(3) / 2)


for c in cands["F"]:
    c["sw"] = sweep_clear_fork(c["v"])
_nF = len(cands["F"])
cands["F"] = [c for c in cands["F"] if c["sw"] >= P.CLR_OTHER]
print(f"  S (fork, docking-tool paths only): {len(cands['F'])} of {_nF} fork candidates keep >= 20 mm")
for c in FORK_FIXED:
    c["sw"] = sweep_clear_fork(c["v"])
    print(f"  S: the ARM-WEE fork at slot 5 is {c['sw']:.1f} mm from the swept paths")
print(f"  ({time.time() - t0:.0f} s)")

# plan bitsets (5 mm) for the beam search: footprint and footprint dilated by the 10 mm rule. Plan-only is slightly
# conservative (heights ignored); the frozen layout is re-checked in 3D by rck_arm_check.py P.
BR = 5.0


def bits_of(v, dil):
    """plan bitset (Python int) from encoded voxels (i * 1e6 + j * 1e3 + k at VOX mm), projected at BR mm."""
    i = ((v // 1_000_000) * VOX // BR).astype(int)
    j = (((v // 1_000) % 1_000) * VOX // BR).astype(int)
    m = np.zeros((160, 160), bool)
    m[np.clip(i, 0, 159), np.clip(j, 0, 159)] = True
    return int.from_bytes(np.packbits(m).tobytes(), "big")


for cls in cands:
    for c in cands[cls]:
        c["b"], c["bd"] = bits_of(c["v"], 0), bits_of(c["vd"], 0)
for c in FORK_FIXED:
    c["b"], c["bd"] = bits_of(c["v"], 0), bits_of(c["vd"], 0)


def _dil(v, clr):
    """re-dilate encoded voxels by clr + 2 RAD (R12 static gap CLR_PARKED, not the 10 mm path rule)."""
    ijk = np.column_stack([v // 1_000_000, (v // 1_000) % 1_000, v % 1_000])
    r = int(math.ceil((clr + 2 * M.RAD) / VOX))
    g_ = np.arange(-r, r + 1)
    off = np.array([(a, b, c) for a in g_ for b in g_ for c in g_ if a * a + b * b + c * c <= r * r])
    ijk = np.unique((ijk[:, None, :] + off[None, :, :]).reshape(-1, 3), axis=0)
    return ijk[:, 0] * 1_000_000 + ijk[:, 1] * 1_000 + ijk[:, 2]


for c in cands["D"] + cands["F"] + FORK_FIXED:
    c["bd"] = bits_of(_dil(c["v"], P.CLR_PARKED), 0)
print(f"  plan bitsets done, parked-envelope gap {P.CLR_PARKED:.0f} mm (R12) ({time.time() - t0:.0f} s)")
BAD = set()
ARM_CACHE = {}


N_DOCK = 4                                       # see S/P: 4 is the most that fit (random-restart check)


def restarts(trials=20000, seed=35, forks=None):
    """random-restart greedy (the beam's cost ordering misses the sparse 4-sets): distinct N_DOCK-sets, by cost."""
    rng = np.random.default_rng(seed)
    D = [c for c in cands["D"] if (c["xy"], c["yaw"]) not in BAD]
    found = {}
    F = [f for f in (forks or []) if (f["xy"], f["yaw"], "F") not in BAD]
    for _ in range(trials):
        sel = [F[rng.integers(len(F))]] if F else []
        for i in rng.permutation(len(D)):
            c = D[i]
            if any(c["b"] & s_["bd"] or c["bd"] & s_["b"] for s_ in sel):
                continue
            sel.append(c)
            if len(sel) == N_DOCK + (1 if F else 0):
                break
        if len(sel) == N_DOCK + (1 if F else 0):
            key = frozenset((c["xy"], c["yaw"]) for c in sel)
            found[key] = (sum(c["out"] for c in sel), tuple(sel))
    return sorted(found.values(), key=lambda t: t[0])


def beam(fork_choices, width=600, per=120, obstacle=None):
    """beam search: the fork first, then 5 docking tools; cost = footprint points outside the RCK zone + bay."""
    D = sorted([c for c in cands["D"] if (c["xy"], c["yaw"]) not in BAD], key=lambda c: c["out"])
    for i, c in enumerate(D):
        c["i"] = i
    states = [((), obstacle["b"] if obstacle else 0, obstacle["bd"] if obstacle else 0, 0)] if fork_choices is None else []
    for f in (fork_choices or []):
        if (f["xy"], f["yaw"], "F") in BAD:
            continue
        states.append(((f,), f["b"], f["bd"], f["out"]))
    states = sorted(states, key=lambda t: t[3])[:width]
    for depth in range(N_DOCK):
        nxt, seen = [], set()
        for sel, occ, occd, cost in states:
            n = 0
            last = max((c["i"] for c in sel if c["cls"] == "D"), default=-1)

            for i in range(last + 1, len(D)):
                c = D[i]
                if c["b"] & occd or c["bd"] & occ:
                    continue
                key = frozenset((x["xy"], x["yaw"]) for x in sel + (c,))
                if key in seen:
                    continue
                seen.add(key)
                nxt.append((sel + (c,), occ | c["b"], occd | c["bd"], cost + c["out"]))
                n += 1
                if n >= per:
                    break
        nxt.sort(key=lambda t: t[3])
        states = nxt[:width]
        print(f"    depth {depth + 1}: {len(nxt)} states, best cost {states[0][3] if states else '-'}")
        if not states:
            return []
    return [(cost, sel) for sel, _, _, cost in states]


def arm_ok(slots, k):
    key = (k, tuple(sorted((kk, v[2], v[3]) for kk, v in slots.items())))
    if key not in ARM_CACHE:
        rack = RP.Rack(M.slot_clouds(slots))
        ARM_CACHE[key] = RP.slot_path(rack, k)
    return ARM_CACHE[key]


NAMES = [(1, "scribe"), (2, "probe"), (3, "dispense"), (4, "nozzle"), (6, "spare")][:N_DOCK]
result = None
FORK_ALLPOS = list(FORK_FIXED)          # the ARM-WEE pose, kept as an obstacle when no fork position clears S
FORK_FIXED = [c for c in FORK_FIXED if c["sw"] >= P.CLR_OTHER]
MODES = [("fork fixed at slot 5 (ARM-WEE)", FORK_FIXED), ("fork moved", cands["F"])]
if True:

    MODES = [("4 docking tools + the fork at the ARM-WEE slot 5 pose", FORK_FIXED),
             ("4 docking tools + the fork moved", cands["F"])]
for fork_mode, choices in MODES:
    print(f"\n  --- {fork_mode}")
    for it in range(10):
        lays = restarts(forks=choices) if choices else []
        print(f"  iteration {it + 1}: {len(lays)} distinct layouts pass G, S and P")
        if not lays:
            break
        cost, sel = lays[0]
        fork = ([c for c in sel if c["cls"] == "F"] or [dict(xy=tuple(P.SLOT_FORK_ARM_WEE[2]), yaw=P.SLOT_FORK_ARM_WEE[3])])[0]
        dock = sorted([c for c in sel if c["cls"] == "D"],
                      key=lambda c: math.atan2(c["xy"][1] - 400, c["xy"][0] - 480))
        slots = {k: (nm, "D", c["xy"], c["yaw"]) for (k, nm), c in zip(NAMES, dock)}
        slots[5] = ("fork", "F", fork["xy"], fork["yaw"])
        print(f"    best: {cost} footprint points outside the RCK zone + ARM-WEE bay")
        fails = 0
        for k in sorted(slots):
            r = arm_ok(slots, k)
            nm, cls, xy, yaw = slots[k]
            s_ = "no continuous IK path" if r is None else f"{r[0]:6.2f} {'pass' if r[0] >= 0 else 'FAIL'} {r[2]}: {RP.fmt(r[1])}"
            print(f"    slot {k} {nm:9s} {str(xy):14s} yaw {yaw:6.0f}  {s_}")
            if r is None or r[0] < 0:
                BAD.add((xy, yaw) if cls == "D" else (xy, yaw, "F"))
                fails += 1
        if fails == 0:
            result = (slots, fork_mode)
            break
    if result:
        break

if result:
    slots, mode = result
    print(f"\n  -> layout ({mode}) passes G, P and the arm check at every slot. Frozen into rck_params.SLOTS:")
    for k in sorted(slots):
        nm, cls, xy, yaw = slots[k]
        print(f"     {k}: ({nm!r}, {cls!r}, ({xy[0]:.1f}, {xy[1]:.1f}), {yaw:.1f}),")
    json.dump({str(k): [v[0], v[1], list(v[2]), v[3]] for k, v in slots.items()},
              open(M.HERE / "rck_layout_result.json", "w"), indent=1)
else:
    print("\n  -> no layout found")
print(f"\n({time.time() - t0:.0f} s)")
