#!/usr/bin/env python3
"""ARM-INT park pose and park cradle (MCORE-240; owner direction 2026-12-15; SW-UI park finding; SW-ORC-R37).

The arm parks resting on a fixed padded cradle, so removing power moves nothing. Cradle rule (owner decision
2026-12-15, item 25 of ../../03-review/review.md): the seated park and the fixed final 15 mm approach leg are the
cradle's designed fit, as a tool in its rack cradle. Only the designed link3 / link6 sections touch the TPU pad faces;
every other link and tool keeps >= 1.0 mm from the cradle there and through the power-off sag (deviation from the
2.5 mm floor, accepted by the owner with the funnel lead-in); every other path keeps 10 mm (ICD-03 own station) from
the cradle and the riser; the arm self rule stays 5 mm (SW-ORC-R37).

Geometry: the vendor B601-DM collision meshes at full resolution (Seeed-Projects/reBot-DevArm @ 99255f66,
meshes/collision/*.STL, 7-100 k triangles per link, no decimation; VENDOR_MESHES overrides their folder). The cradle
heads are exact prisms of the profile below (planar faces), so the fcl mesh distances here are exact on the geometry
we have. The tools are the SW-ORC twin envelopes (their tessellation deviation is subtracted).

  A  park pose and joint margins (soft limits 5 deg inside the URDF limits, design R02; repeatability +-0.2 mm, R10)
  B  self-collision on the SW-ORC twin (twin/selfcol.py, 5 mm), every tool state
  C  cell rules on the SW-ORC twin (ICD-03 3.4) and the pair that sets the margin
  D  parked envelope: radius, top vs the FFU (30 mm rule)
  E  vee seats on the local link sections, the head profile (90 deg vee, 3 mm TPU pads, 120 deg funnel lead-in)
     -> data/park.json (read by ../cad/arm_int_cad.py, which extrudes the same profile)
  F  gravity torque per joint (vendor URDF masses and CoM, arm_model.py) and the cradle reaction (LP, mu 0.3)
  G  pad load, TPU stress and compression
  H  cradle to the non-contact links and tools at the seat
  I  fixed final approach leg (15 mm, joint line), speed, Cat 1 stopping distance, funnel capture range
  J  power-off sag from the seat and from points on the final leg: the unpowered arm accelerates along M^-1 tau
     (two bounds on the inertia: link point masses; gear-dominated = identity), slides on the pad flanks it reaches
     (no penetration) until the active contacts hold it (static equilibrium with mu 0.3, LP). Non-contact clearance on the way, end pose vs the park.
     -> data/park_sag.json (the paths, for the exact BRep check ../cad/park_cradle_brep.py)

Run (needs the SW-ORC package with twin/selfcol.py, PR #77; MCORE_ORC overrides its path):
    nice -n 15 python3 park_cradle.py > park_cradle_output.txt
"""
import json
import math
import os
import sys
from pathlib import Path

import fcl
import numpy as np
import trimesh
from scipy.optimize import linprog

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[5]
sys.path.insert(0, os.environ.get("MCORE_ORC", str(ROOT / "platform/software/units/orchestrator/02-design/orc")))
sys.path.insert(0, str(HERE))
import arm_model as AM  # noqa: E402
from mcore_orc import kinematics as K  # noqa: E402
from mcore_orc.twin.selfcol import LINKS, SelfCheck, link_poses_mm  # noqa: E402
from mcore_orc.twin.validator import Twin, sample_path  # noqa: E402

VENDOR = Path(os.environ.get("VENDOR_MESHES", str(HERE / ".rebot_cache/Rebot_Arm_description/DM/meshes/collision")))
DECK = 186.18
PARK = [-147.5, -80.0, -30.0, -8.0, -8.0, -90.0]  # deg (search: park_cradle_search.md). J4/J5 -8 (was 0/0 in the owner pack):
# on the exact tool envelopes the link6 seat must sit clear of the changer, and there J4 is carried only with J4/J5 -8
ACCEPTED = [-147.5, -80.0, -30.0, 0.0, 0.0, -90.0]   # owner pack 2026-12-15
OLD_PARK = [0.0, -75.0, -10.0, 70.0, 0.0, 0.0]
# seat: link, apex guess (deck mm), head extent along the link axis (mm). The link6 seat is on the J5-side half of
# link6, clear of the ARM-ATC master and tool envelopes (they overlap the flange-side half). The link3 head spans
# -14..-4 mm from its apex guess, away from the link4 clevis (PM 2026-12-15: the +-6 head let link4 close to 0.57 mm
# on the flank tip in a power-off sag).
SEAT_LINKS = [("link6", (615.1, 188.8, 326.1), -5.0, 5.0), ("link3", (565.5, 266.6, 401.5), -6.0, 6.0)]
PAD_T = 3.0                       # TPU 95A pad, mm (normal to the face)
HEAD_M = 1.0                      # 90 deg flank past the contact line before the funnel starts, mm
HEAD_B = 8.0                      # metal below the metal apex, mm
LEAD, LEAD_ANG, LIP_T = 10.0, 60.0, 7.0   # funnel: 10 mm long, 60 deg from vertical (120 deg included), lip depth
LEADS = [float(v) for v in os.environ.get("LEADS", "10,7.5,5,2.5,0").split(",")]  # lead-in lengths tried per side (largest that keeps the floor wins)
COL_W = 19.05                     # 3/4 in square column under each head
import cradle_support as CS  # noqa: E402
SUPPORT_SEATS = json.loads((HERE / "data" / "park.json").read_text())["seats"]
SUPPORT = CS.support_meshes(SUPPORT_SEATS)       # deck frame, grouped by the head they carry
MU = 0.3                          # TPU on the printed link shell (lower bound, UNVERIFIED)
FLOOR, FLOOR_PICK = 1.0, 1.2      # owner: >= 1.0 mm exact; the lead-in choice keeps 1.2 at the seat and on the leg
STACK = 0.56                      # worst-case stack: repeatability 0.2 + pad print 0.2 + compression 0.06 + deck 0.1
APPROACH, V_FINAL = 15.0, 20.0    # mm, mm/s at the TCP: fixed final leg 15 mm at 20 mm/s (PM 2026-12-16, option b)
FIT_LEG, LEG_FLOOR = 15.0, 5.0     # designed-fit floor (FLOOR) on the whole 15 mm leg; the approach into the pre-seat
#                                   is planned by SW-ORC at >= 5 mm inside the cradle approach zone (review.md item 29)
APPROACH_ZONE = 60.0              # mm: the cradle approach zone = within 60 mm of the pre-seat
TPU_E, TPU_ALLOW = 26.0, 1.0      # MPa: TPU 95A tensile modulus (Ultimaker TDS), long-term allowable (UNVERIFIED)
STRAIN_MAX = 0.125                # peak sag-hit strain: half the ISO 815 test strain (PM 2026-12-16)
R_HIT = 30.0                      # mm, link shell radius for the sag hit (sections measure 28-30 mm half width)
PATCH = (10.0, 3.0)               # mm, conservative flank contact patch
STATES = [("fork", False), ("fork", True), ("none", False), ("docking", False)]
HUB_R, HUB_TOL = 45.0, 0.35       # J4 housing: within 45 mm of the J4 axis, within 0.35 mm over the band (PM 2026-12-15;
#                                   measured rim runout 0.3 mm over park +-20 deg)
HUB_SWEEP = 20.0                  # deg of J4 turn the housing must be symmetric over (park +-)
TOOLS = {"none": (0.165, np.array([0.0, 0.0, 0.0175])),
         "fork": (0.165 + 0.159, np.array([0.006, -0.006, 0.060])),
         "docking": (0.165 + 0.250, np.array([0.0, 0.060, 0.065]))}
G = np.array([0, 0, -9.81])
OUT = {}
REQ = fcl.DistanceRequest()


def h(t):
    print(f"\n{t}", flush=True)


# ---------------------------------------------------------------- arm geometry (full-resolution vendor meshes)
MESH = {}
for ln in LINKS:
    m = trimesh.load(VENDOR / f"{ln}.STL", force="mesh")
    m.apply_scale(1000.0)
    bv = fcl.BVHModel()
    bv.beginModel(len(m.vertices), len(m.faces))
    bv.addSubModel(np.asarray(m.vertices, float), np.asarray(m.faces, np.int64))
    bv.endModel()
    MESH[ln] = (np.asarray(m.vertices, float), bv)


def j4_hub():
    """link4 faces that act as a body of revolution about the J4 axis over the J4 motion of a parked arm (PM decision
    2026-12-15, review.md item 27): faces within HUB_R of the J4 axis that stay within HUB_TOL of the link4 surface
    when link4 turns by up to +-HUB_SWEEP deg about J4 (measured rim runout 0.3 mm).
    Deterministic test (selection = proof): the exact outer radius of link4 from mesh slices every 0.1 mm along J4,
    rays every 0.25 deg against the slice segments; every candidate face subdivided to <= 0.2 mm edges; each point
    turned through the band in 0.5 deg steps and compared with the outer radius there (the larger of the two
    neighbouring slices, the smaller of the two neighbouring ray angles: resolution = surface slope x 0.1 mm). A face
    is kept when all its points stay within HUB_TOL. The rest of link4 stays under rule 2."""
    m = trimesh.load(VENDOR / "link4.STL", force="mesh")
    m.apply_scale(1000.0)
    a = np.array(K.URDF_JOINTS[3][2], float)
    a /= np.linalg.norm(a)
    e1 = np.cross(a, [1.0, 0, 0]) if abs(a[0]) < 0.9 else np.cross(a, [0, 1.0, 0])
    e1 /= np.linalg.norm(e1)
    e2 = np.cross(a, e1)

    def cyl(P):
        return P @ a, np.hypot(P @ e1, P @ e2), np.degrees(np.arctan2(P @ e2, P @ e1))
    V, F = np.asarray(m.vertices), np.asarray(m.faces)
    vt, vr, _ = cyl(V)
    cand = np.where((vr[F] <= HUB_R).all(1))[0]
    sub = trimesh.Trimesh(V, F[cand], process=False)
    pv, pf, idx = trimesh.remesh.subdivide_to_size(sub.vertices, sub.faces, max_edge=0.2, return_index=True)
    pt_, pr_, pp_ = cyl(pv)
    dt, dp = 0.1, 0.25
    tg = np.arange(np.floor(vt.min() / dt) * dt - dt, vt.max() + 2 * dt, dt)
    ang = np.radians(np.arange(0, 360, dp))
    ux, uy = np.cos(ang), np.sin(ang)
    RM = np.zeros((len(tg), len(ang)))
    for i, tv in enumerate(tg):
        seg = trimesh.intersections.mesh_plane(m, a, a * tv)
        if len(seg) == 0:
            continue
        P0 = np.c_[seg[:, 0] @ e1, seg[:, 0] @ e2]
        P1 = np.c_[seg[:, 1] @ e1, seg[:, 1] @ e2]
        d = P1 - P0                                          # ray s u from the axis vs segment P0 + w d
        den = ux[:, None] * d[None, :, 1] - uy[:, None] * d[None, :, 0]
        with np.errstate(divide="ignore", invalid="ignore"):
            w = (P0[None, :, 0] * uy[:, None] - P0[None, :, 1] * ux[:, None]) / den
            sr = (P0[None, :, 0] * d[None, :, 1] - P0[None, :, 1] * d[None, :, 0]) / den
        hit = (w >= 0) & (w <= 1) & (sr > 0) & np.isfinite(sr)
        RM[i] = np.where(hit, sr, 0).max(1)
    ti = np.clip(np.floor((pt_ - tg[0]) / dt).astype(int), 0, len(tg) - 2)
    ex = np.full(len(pv), -np.inf)
    for dd in np.arange(-HUB_SWEEP, HUB_SWEEP + 0.25, 0.5):
        aj = np.floor(((pp_ + dd) % 360) / dp).astype(int) % len(ang)
        a2 = (aj + 1) % len(ang)
        r_s = np.maximum(np.minimum(RM[ti, aj], RM[ti, a2]), np.minimum(RM[ti + 1, aj], RM[ti + 1, a2]))
        ex = np.maximum(ex, pr_ - r_s)
    # per sub-face: its three vertices; per original face: all its sub-faces
    fex = ex[pf].max(1)
    worst_c = np.full(len(cand), -np.inf)
    np.maximum.at(worst_c, idx, fex)
    hub = np.zeros(len(F), bool)
    hub[cand[worst_c <= HUB_TOL]] = True
    excess = float(worst_c[worst_c <= HUB_TOL].max()) if (worst_c <= HUB_TOL).any() else 0.0
    PROOF.update(points=int(len(pv)), slices=int(len(tg)), rays=int(len(tg) * len(ang)), candidates=int(len(cand)))
    area = m.area_faces
    return hub, dict(faces=int(hub.sum()), share_faces=float(hub.mean()), share_area=float(area[hub].sum() / area.sum()),
                     excess=excess, sweep_deg=HUB_SWEEP, t=[float(vt[F[hub]].min()), float(vt[F[hub]].max())],
                     r=[float(vr[F[hub]].min()), float(vr[F[hub]].max())])


PROOF = {}
HUB, HUB_INFO = j4_hub()
HUB_INFO.update(proof=PROOF)
_v4 = MESH["link4"][0]
_f4 = np.asarray(trimesh.load(VENDOR / "link4.STL", force="mesh").faces)[~HUB]
_bv = fcl.BVHModel()
_bv.beginModel(len(_v4), len(_f4))
_bv.addSubModel(_v4, _f4.astype(np.int64))
_bv.endModel()
LINK4_REST = _bv                                  # link4 without the J4 housing (rule 2 against the link3 head)
tw = Twin()
sc = SelfCheck(tw)
TOOL_NAMES = ("tool-fork", "tool-none", "tool-docking", "fork-neck", "fork-tines", "wafer")


def moving(q, tool, wafer):
    """(name, fcl object, deviation, 4x4) for links 2-6 and the tool bodies"""
    P = link_poses_mm(q)
    out = []
    for ln in ("link2", "link3", "link4", "link5", "link6"):
        v, bv = MESH[ln]
        out.append((ln, fcl.CollisionObject(bv, fcl.Transform(P[ln][:3, :3], P[ln][:3, 3])), 0.0, P[ln]))
    for body, mm in tw.placed_moving(q, tool, wafer):
        if body.name in TOOL_NAMES:
            out.append((body.name, fcl.CollisionObject(body.geom, fcl.Transform(mm[:3, :3], mm[:3, 3])),
                        body.deviation, mm))
    return out


def joint_axes(q):
    fr = K.fk_frames(K.rad(q))
    return [(fr[j + 1][:3, :3] @ np.array(K.URDF_JOINTS[j][2], float), fr[j + 1][:3, 3]) for j in range(6)]


def loads(q, tool):
    fr = K.fk_frames(K.rad(q))
    out = [(i, AM.URDF_MASS[i], fr[i][:3, :3] @ (np.array(AM.URDF_COM[i]) if AM.URDF_COM[i] else np.zeros(3))
            + fr[i][:3, 3]) for i in range(1, 7)]
    m, c = TOOLS[tool]
    f = K.flange(K.rad(q))
    out.append((7, m, f[:3, :3] @ c + f[:3, 3]))
    return out


def gravity(q, tool):
    tau = np.zeros(6)
    L = loads(q, tool)
    for j, (ax, o) in enumerate(joint_axes(q)):
        for i, mi, p in L:
            if i >= j + 1:
                tau[j] += np.dot(np.cross(p - o, mi * G), ax)
    return tau


def mass_matrix(q, tool):
    """point masses at the link and tool CoMs (kg m^2); the link rotational inertia and the reflected rotor inertia
    are left out here and bounded by the identity metric in J"""
    J = joint_axes(q)
    M = np.zeros((6, 6))
    for i, mi, p in loads(q, tool):
        Jv = np.array([np.cross(ax, p - o) if (j + 1) <= i else np.zeros(3) for j, (ax, o) in enumerate(J)]).T
        M += mi * Jv.T @ Jv
    return M + np.eye(6) * 1e-4                  # regulariser (well below any reflected rotor inertia)


# ---------------------------------------------------------------- head profile (seat frame: x along the link axis,
# y across, z up; origin = the pad-surface vee apex). One function feeds the calc and the CAD (via park.json).
def offset_polyline(P, d):
    """polyline P (list of (y, z), left to right along the top) offset by d along the downward normal"""
    P = np.asarray(P, float)
    nrm = []
    for a, b in zip(P[:-1], P[1:]):
        t = (b - a) / np.linalg.norm(b - a)
        nrm.append(np.array([t[1], -t[0]]))          # right-hand normal of a left-to-right top = downward
    out = [P[0] + nrm[0] * d]
    for k in range(1, len(P) - 1):
        n1, n2 = nrm[k - 1], nrm[k]
        bis = n1 + n2
        bis /= np.linalg.norm(bis)
        out.append(P[k] + bis * d / np.dot(bis, n1))
    out.append(P[-1] + nrm[-1] * d)
    return out


def profile(yb_n, yb_p, lead_n, lead_p, k=1.0):
    """top surface (pads), metal top, and the closed convex pieces of the metal + pad section.
    yb_n / yb_p: half widths to the end of the 90 deg flank on the -y / +y side; lead_*: funnel length (mm)."""
    sa, ca = math.sin(math.radians(LEAD_ANG)), math.cos(math.radians(LEAD_ANG))
    top = []
    if lead_n > 0:
        top.append((-yb_n - lead_n * sa, k * yb_n + lead_n * ca))
    top += [(-yb_n, k * yb_n), (0.0, 0.0), (yb_p, k * yb_p)]
    if lead_p > 0:
        top.append((yb_p + lead_p * sa, k * yb_p + lead_p * ca))
    metal = offset_polyline(top, PAD_T)
    zbot = -PAD_T * math.sqrt(1 + k * k) - HEAD_B      # metal apex PAD_T / cos(flank angle) below the surface
    pieces = [[(-yb_n, zbot), (0.0, zbot), (0.0, 0.0), (-yb_n, k * yb_n)],
              [(0.0, zbot), (yb_p, zbot), (yb_p, k * yb_p), (0.0, 0.0)]]     # body halves up to the pad surface
    if lead_n > 0:
        e = top[0]
        pieces.append([(-yb_n, k * yb_n - LIP_T), (-yb_n, k * yb_n), e, (e[0], e[1] - LIP_T)])
    if lead_p > 0:
        e = top[-1]
        pieces.append([(yb_p, k * yb_p - LIP_T), (e[0], e[1] - LIP_T), e, (yb_p, k * yb_p)])
    return dict(top=[tuple(map(float, p)) for p in top], metal_top=[tuple(map(float, p)) for p in metal],
                zbot=zbot, pieces=pieces, lead=[lead_n, lead_p], yb=[yb_n, yb_p])


def seat_world(s):
    """4x4 seat frame -> bench mm"""
    T = np.eye(4)
    T[:3, 0], T[:3, 1], T[:3, 2] = s["axis"], s["sdir"], [0, 0, 1.0]
    T[:3, 3] = s["apex"]
    return T


def head_bvh(s):
    """fcl BVH of the head (convex prisms of the profile pieces over the head span) and its support, seat frame"""
    V, F = [], []
    for pc in s["prof"]["pieces"]:
        pts = [(x, y, z) for x in (s["xlo"], s["xhi"]) for (y, z) in pc]
        hm = trimesh.convex.convex_hull(np.array(pts))
        F.append(np.asarray(hm.faces) + sum(len(v) for v in V))
        V.append(np.asarray(hm.vertices))
    # the support under this head (MCORE-240 Step 0, option A'): its cantilever plate, column section and spigot,
    # from calcs/cradle_support.py on the seats of data/park.json (asserted unchanged at the end of this run)
    sv, sf = CS.support_in_seat_frame(seat_world(s), SUPPORT[s["link"]], DECK)
    F.append(sf + sum(len(v) for v in V))
    V.append(sv)
    V, F = np.vstack(V), np.vstack(F)
    bv = fcl.BVHModel()
    bv.beginModel(len(V), len(F))
    bv.addSubModel(V.astype(float), F.astype(np.int64))
    bv.endModel()
    return bv


def surf_dist(yz, top):
    """signed distance of points (y, z) from the pad-surface polyline (positive above), and whether over it"""
    top = np.asarray(top)
    d = np.full(len(yz), np.inf)
    for a, b in zip(top[:-1], top[1:]):
        ab = b - a
        t = np.clip(((yz - a) @ ab) / (ab @ ab), 0, 1)
        d = np.minimum(d, np.linalg.norm(yz - (a + t[:, None] * ab), axis=1))
    zs = np.interp(yz[:, 0], top[:, 0], top[:, 1])
    over = (yz[:, 0] >= top[0, 0]) & (yz[:, 0] <= top[-1, 0])
    return np.where(yz[:, 1] >= zs, d, -d), over


def local_verts(q, ln, s):
    P = link_poses_mm(q)[ln]
    v = MESH[ln][0] @ P[:3, :3].T + P[:3, 3]
    r = v - s["apex"]
    return np.c_[r @ s["axis"], r @ s["sdir"], r[:, 2]]


def pad_gap(q, s):
    """smallest signed distance of the designed link section from its pad surface (<= 0: on the pads)"""
    L = local_verts(q, s["link"], s)
    m = (L[:, 0] >= s["xlo"]) & (L[:, 0] <= s["xhi"])
    d, over = surf_dist(L[m][:, 1:], s["prof"]["top"])
    return float(d[over].min()) if over.any() else 9e9


def own_clear(q, s):
    """designed link vs its own head away from the pad faces. A vertex over the pad surface (y within the top, above
    it) can only meet the head on the pad face, which is the designed contact (pad_gap); every other vertex of the
    designed link (beside, below or under the head, the column) is measured to the head prism, signed."""
    L = local_verts(q, s["link"], s)
    top = np.asarray(s["prof"]["top"])
    near = (L[:, 0] > s["xlo"] - 30) & (L[:, 0] < s["xhi"] + 30) & (np.abs(L[:, 1]) < 80) & (L[:, 2] < 40)
    L = L[near]
    over = (L[:, 1] >= top[0, 0]) & (L[:, 1] <= top[-1, 0])
    above = over & (L[:, 2] >= np.interp(L[:, 1], top[:, 0], top[:, 1]) - 0.05)
    L = L[~above]
    if not len(L):
        return 9e9
    best = 9e9
    for pc in s["prof"]["pieces"]:
        pc = np.asarray(pc)
        d2 = np.full(len(L), np.inf)
        inside = np.ones(len(L), bool)
        for k in range(len(pc)):
            a, b = pc[k], pc[(k + 1) % len(pc)]
            ab = b - a
            t = np.clip(((L[:, 1:] - a) @ ab) / (ab @ ab), 0, 1)
            d2 = np.minimum(d2, np.linalg.norm(L[:, 1:] - (a + t[:, None] * ab), axis=1))
            inside &= (ab[0] * (L[:, 2] - a[1]) - ab[1] * (L[:, 1] - a[0])) >= 0
        ex = np.maximum(np.maximum(s["xlo"] - L[:, 0], L[:, 0] - s["xhi"]), 0)
        d = np.where(inside, np.where(ex > 0, ex, -d2), np.hypot(d2, ex))
        best = min(best, float(d.min()))
    return best


def clearance(q, tool, wafer, seats, which=None, own=True):
    """smallest distance from the cradle (heads, pads, columns) to every non-contact body: (mm, body, head).
    own=False leaves out each seating link against its own head (power-off rule 2, review.md item 26)"""
    best = (9e9, "", "")
    mv = moving(q, tool, wafer)
    for k, s in enumerate(seats):
        if which is not None and k != which:
            continue
        T = seat_world(s)
        head = fcl.CollisionObject(s["bvh"], fcl.Transform(T[:3, :3], T[:3, 3]))
        for name, obj, dev, mm in mv:
            if name == s["link"]:
                if not own:
                    continue
                d = own_clear(q, s)
            elif not own and name == "link4" and s["link"] == "link3":     # the J4 housing counts as link3
                d = fcl.distance(fcl.CollisionObject(LINK4_REST, obj.getTransform()), head, REQ, fcl.DistanceResult())
            else:
                d = fcl.distance(obj, head, REQ, fcl.DistanceResult()) - dev
            if d < best[0]:
                best = (float(d), name, f"{s['link']} head")
    return best


def reaction(q, tool, seats):
    tg = gravity(q, tool)
    J = joint_axes(q)
    cols, own, dirs = [], [], []
    for si, st in enumerate(seats):
        for side, c in enumerate((st["cL"], st["cR"])):
            pos = (c - st["apex"]) @ st["sdir"] > 0
            phi = math.atan(st.get("vk", 1.0))                  # flank normal from vertical
            n = np.array([0, 0, 1.0]) * math.cos(phi) + (-1 if pos else 1) * st["sdir"] * math.sin(phi)
            pm = (c - [0, 0, DECK]) / 1000.0
            t1 = st["axis"]
            t2 = np.cross(n, t1)
            for fd in (t1, -t1, t2, -t2):
                d = n + MU * fd
                d /= np.linalg.norm(d)
                cols.append([np.dot(np.cross(pm - o, d), ax) if (j + 1) <= st["k"] else 0.0
                             for j, (ax, o) in enumerate(J)])
                own.append(2 * si + side)
                dirs.append(d)
    A = np.array(cols).T
    n = A.shape[1]
    res = linprog(np.r_[np.zeros(n), 1.0], A_ub=np.vstack([np.c_[A, -np.ones(6)], np.c_[-A, -np.ones(6)]]),
                  b_ub=np.r_[-tg, tg], bounds=[(0, None)] * (n + 1), method="highs")
    lam = res.x[:n]
    D, own = np.array(dirs), np.array(own)
    F = [np.sum(lam[own == k, None] * D[own == k], 0) for k in range(4)]
    return tg, tg + A @ lam, F


def seat_load_envelope(q, tool, seats):
    """Worst static seat loads (for the column check, arm_calcs L): the friction LP split between the vees is not
    unique, so per seat the largest force any equilibrium allows (joint torques balanced exactly, flank normals with
    the mu 0.3 pyramid): the vertical and the lateral component (16 horizontal directions), N."""
    tg = gravity(q, tool)
    J = joint_axes(q)
    cols, own, dirs = [], [], []
    for si, st in enumerate(seats):
        for side, c in enumerate((st["cL"], st["cR"])):
            pos = (c - st["apex"]) @ st["sdir"] > 0
            phi = math.atan(st.get("vk", 1.0))
            n = np.array([0, 0, 1.0]) * math.cos(phi) + (-1 if pos else 1) * st["sdir"] * math.sin(phi)
            pm = (c - [0, 0, DECK]) / 1000.0
            t1 = st["axis"]
            t2 = np.cross(n, t1)
            for fd in (t1, -t1, t2, -t2):
                d = n + MU * fd
                d /= np.linalg.norm(d)
                cols.append([np.dot(np.cross(pm - o, d), ax) if (j + 1) <= st["k"] else 0.0
                             for j, (ax, o) in enumerate(J)])
                own.append(si)
                dirs.append(d)
    A, D, own = np.array(cols).T, np.array(dirs), np.array(own)
    out = []
    for si in range(len(seats)):
        best = {"vertical": 0.0, "lateral": 0.0, "total": 0.0}
        dirs_ = [np.array([0, 0, 1.0])] + [np.array([math.cos(a), math.sin(a), 0.0])
                                            for a in np.radians(np.arange(0, 360, 22.5))]
        for u in dirs_:
            c = -np.where(own == si, D @ u, 0.0)
            r = linprog(c, A_eq=A, b_eq=-tg, bounds=[(0, None)] * A.shape[1], method="highs")
            if not r.success:
                continue
            f = np.sum(r.x[own == si, None] * D[own == si], 0)
            best["vertical" if u[2] else "lateral"] = max(best["vertical" if u[2] else "lateral"],
                                                         float(f @ u))
            best["total"] = max(best["total"], float(np.linalg.norm(f)))
        out.append(best)
    return out


def seat_at(ln, p, xlo, xhi, k=1.0):
    """90 deg vee on the local section of link ln near p (bench mm), axis = horizontal principal direction"""
    P0 = link_poses_mm(PARK)[ln]
    V = MESH[ln][0] @ P0[:3, :3].T + P0[:3, 3]
    _, _, vt = np.linalg.svd(V - V.mean(0), full_matrices=False)
    a = vt[0].copy()
    a[2] = 0
    a /= np.linalg.norm(a)
    s = np.cross([0, 0, 1.0], a)
    s /= np.linalg.norm(s)
    rel = V - p
    S = V[(rel @ a >= xlo) & (rel @ a <= xhi) & (np.abs(rel @ s) < 35) & (rel[:, 2] < 40)]
    sc_, zc = (S - p) @ s, S[:, 2]
    best = None
    for s0 in np.linspace(-10, 10, 161):
        val = zc - k * np.abs(sc_ - s0)
        z0 = val.min()
        L, R = sc_ < s0 - 5, sc_ > s0 + 5
        if not L.any() or not R.any():
            continue
        iL = np.argmin(np.where(L, val, 1e9))
        iR = np.argmin(np.where(R, val, 1e9))
        g = max(val[iL], val[iR]) - z0
        if best is None or g < best[0]:
            best = (g, s0, z0, S[iL], S[iR])
    g, s0, z0, cL, cR = best
    apex = p + s * s0
    apex[2] = z0
    ycL, ycR = (cL - apex) @ s, (cR - apex) @ s
    return dict(link=ln, k=int(ln[-1]), vk=k, axis=a, sdir=s, apex=apex, cL=cL, cR=cR, w=abs(ycL - ycR), gap=g,
                xlo=xlo, xhi=xhi, yc=(min(ycL, ycR), max(ycL, ycR)))


def set_profile(s, lead_n, lead_p):
    s["prof"] = profile(-s["yc"][0] + HEAD_M, s["yc"][1] + HEAD_M, lead_n, lead_p, s.get("vk", 1.0))
    s["bvh"] = head_bvh(s)


# ================================================================= A-D
print("ARM-INT park pose and park cradle (MCORE-240)")
print(f"  park {PARK} deg (was {OLD_PARK}); arm geometry: vendor collision meshes at full resolution")

print(f"  link4 J4 housing (sag rule, counts as link3 at the link3 head): {HUB_INFO['faces']} faces = "
      f"{HUB_INFO['share_faces'] * 100:.1f} % of the link4 faces, {HUB_INFO['share_area'] * 100:.1f} % of its area; t "
      f"{HUB_INFO['t'][0]:.1f}..{HUB_INFO['t'][1]:.1f} mm along J4, r {HUB_INFO['r'][0]:.1f}..{HUB_INFO['r'][1]:.1f} mm; "
      f"turned +-{HUB_INFO['sweep_deg']:.0f} deg about J4 it stays within {HUB_INFO['excess']:.3f} mm of the link4 surface "
      f"(limit {HUB_TOL}; exact slices: {PROOF.get('points')} points, {PROOF.get('slices')} slices, {PROOF.get('rays')} rays)")
OUT["j4_housing"] = {k: (round(v, 4) if isinstance(v, float) else v) for k, v in HUB_INFO.items()}
np.save(HERE / "data" / "link4_j4_housing_faces.npy", np.where(HUB)[0].astype(np.int32))

h("A  Joint margins (URDF limits; soft limits 5 deg inside, design R02)")
lim = [(math.degrees(j[3][0]), math.degrees(j[3][1])) for j in K.URDF_JOINTS]
for i, (v, (lo, hi)) in enumerate(zip(PARK, lim)):
    print(f"  J{i + 1} {v:7.1f}  URDF {lo:7.1f} .. {hi:6.1f}   margin {min(v - lo, hi - v):6.1f} deg "
          f"(soft limit {min(v - lo, hi - v) - 5:5.1f})")
jm = K.joint_margin_deg(K.rad(PARK))
rep = math.degrees(0.2e-3 / 0.30)
print(f"  smallest {jm:.1f} deg (J1; rule >= 10). Repeatability +-0.2 mm at 0.30 m = +-{rep:.3f} deg -> >= {jm - rep:.2f} "
      f"deg. J1 is held constant on the final leg (I).")
OUT["joint_margin_deg"] = round(jm, 2)

h("B  Self-collision, SW-ORC twin (SW-ORC-R37: >= 5 mm, contact red)")
OUT["self_min"] = 99.0
for t, w in STATES:
    r = sc.check(PARK, t, w)
    mn = min((p for p in r if p.rule_mm > 0), key=lambda p: p.distance_mm)
    bad = [p for p in r if p.status != "ok"]
    print(f"  tool {t:8s} wafer {w!s:5s}: min {mn.distance_mm:6.2f} mm ({mn.a}-{mn.b_part}) {'PASS' if not bad else 'FAIL'}")
    OUT["self_min"] = round(min(OUT["self_min"], mn.distance_mm), 2)
r_old = [p for p in sc.check(OLD_PARK, "fork", False) if p.status != "ok"]
print(f"  old park (fork): {len(r_old)} pairs fail, e.g. " +
      ", ".join(f"{p.a}-{p.b_part} {p.distance_mm:.1f}" for p in r_old[:4]))

h("C  Cell rules on the SW-ORC twin (ICD-03 3.4), no exclusions")
cmin = (9e9, "")
for t, w in STATES:
    c = tw.check_pose(PARK, t, w)
    pr = min((p for p in c.min_by_pair if p.rule_mm > -1e8), key=lambda p: p.distance_mm - p.rule_mm)
    print(f"  tool {t:8s} wafer {w!s:5s}: {c.status}; tightest {pr.a} -> {pr.b} {pr.b_part[:30]}: "
          f"{pr.distance_mm:.1f} mm (rule {pr.rule_mm:.0f}, +{pr.distance_mm - pr.rule_mm:.1f})")
    if pr.distance_mm - pr.rule_mm < cmin[0]:
        cmin = (pr.distance_mm - pr.rule_mm, f"{pr.a} -> {pr.b} ({pr.b_part}), tool {t}")
print(f"  -> smallest margin above the rule: +{cmin[0]:.1f} mm, set by {cmin[1]}")
OUT["cell_margin"] = [round(cmin[0], 1), cmin[1]]


def arm_cloud(q, tool, wafer):
    pts = []
    P = link_poses_mm(q)
    for ln in LINKS:
        pts.append(MESH[ln][0] @ P[ln][:3, :3].T + P[ln][:3, 3])
    for body, mm in tw.placed_moving(q, tool, wafer):
        if body.kind != "link":
            pts.append(body.local_verts @ mm[:3, :3].T + mm[:3, 3])
    return np.vstack(pts)


h("D  Parked envelope (vendor meshes + tool bodies)")
A_ = np.vstack([arm_cloud(PARK, t, w) for t, w in (("fork", True), ("docking", False))])
rr = float(np.hypot(A_[:, 0] - 480, A_[:, 1] - 400).max())
top = float(A_[:, 2].max() - DECK)
Ao = np.vstack([arm_cloud(OLD_PARK, t, w) for t, w in (("fork", True), ("docking", False))])
ffu = 1100 - DECK - 120
print(f"  radius from the base axis {rr:.0f} mm (old park {np.hypot(Ao[:, 0] - 480, Ao[:, 1] - 400).max():.0f} on the "
      f"same meshes; the 140 mm of design R06 was the ARM-INT point model). Top {top:.0f} mm above the deck (old "
      f"{Ao[:, 2].max() - DECK:.0f}); FFU underside {ffu:.1f}: {ffu - top:.1f} mm (rule >= 30)")
print(f"  extent x {A_[:, 0].min():.0f}..{A_[:, 0].max():.0f}, y {A_[:, 1].min():.0f}..{A_[:, 1].max():.0f}, "
      f"z {A_[:, 2].min() - DECK:.0f}..{top:.0f} (deck)")
OUT.update(envelope_r=round(rr), top=round(top), ffu_margin=round(ffu - top, 1),
           extent=[[round(float(A_[:, i].min()), 1) for i in range(3)], [round(float(A_[:, i].max()), 1) for i in range(3)]])

# ================================================================= E
h("E  Vee seats on the local link sections; head profile with the funnel lead-in")
seats = [seat_at(ln, np.array([x, y, z + DECK]), xlo, xhi) for ln, (x, y, z), xlo, xhi in SEAT_LINKS]
for s in seats:
    print(f"  {s['link']}: pad apex ({s['apex'][0]:.1f}, {s['apex'][1]:.1f}, {s['apex'][2] - DECK:.1f}) deck, axis "
          f"heading {math.degrees(math.atan2(s['axis'][1], s['axis'][0])):.1f} deg, flank contacts at y "
          f"{s['yc'][0]:.1f} / {s['yc'][1]:.1f} mm ({s['w']:.1f} apart); both flanks touch within {s['gap']:.2f} mm")

# pre-seat pose of the fixed final leg: both seats lifted APPROACH mm along a joint line (J2-J4)
J = joint_axes(PARK)
rows = []
for s in seats:
    pm = (s["apex"] - [0, 0, DECK]) / 1000.0
    rows.append([np.cross(ax, pm - o) if (j + 1) <= s["k"] else np.zeros(3) for j, (ax, o) in enumerate(J)])
Mlift = np.vstack([np.array([rows[i][j] for j in (1, 2, 3)]).T for i in range(2)])
dqv, *_ = np.linalg.lstsq(Mlift, np.r_[0, 0, 1.0, 0, 0, 1.0] * APPROACH / 1000.0, rcond=None)
PRE = list(PARK)
for k, j in enumerate((1, 2, 3)):
    PRE[j] += math.degrees(dqv[k])
lift = Mlift @ dqv * 1000
LEG = {t: sample_path([PRE, PARK], t, 1.0) for t in ("fork", "none", "docking")}
FIT_START = list(np.array(PARK) + (np.array(PRE) - np.array(PARK)) * FIT_LEG / APPROACH)


def leg_height(q):
    """mm up the final leg (the joint line is linear in the seat lift)"""
    d = np.array(PRE) - np.array(PARK)
    return float(np.dot(np.array(q) - PARK, d) / np.dot(d, d) * APPROACH)

print(f"  lead-in per side (tried {LEADS} mm): the longest that keeps >= {FLOOR_PICK} mm at the seat and on the leg")
for k, s in enumerate(seats):
    best = None
    for ln_ in LEADS:
        for lp_ in LEADS:
            set_profile(s, ln_, lp_)
            d = min(clearance(q, t, w, seats, which=k)[0] for t, w in STATES for q in LEG[t])
            if d >= FLOOR_PICK and (best is None or ln_ + lp_ > best[0] + best[1] or
                                    (ln_ + lp_ == best[0] + best[1] and min(ln_, lp_) > min(best[:2]))):
                best = (ln_, lp_, d)
    if best is None:
        best = (0.0, 0.0, None)
    set_profile(s, best[0], best[1])
    print(f"  {s['link']} head: lead-in -y {best[0]:.1f} mm, +y {best[1]:.1f} mm; section y "
          f"{s['prof']['top'][0][0]:.1f} .. {s['prof']['top'][-1][0]:.1f} mm, z {s['prof']['zbot']:.1f} .. "
          f"{max(p[1] for p in s['prof']['top']):.1f} mm from the pad apex", flush=True)

# ================================================================= F, G
h("F  Gravity torque per joint and the cradle reaction (LP, mu 0.3); residual = unsupported joint torque")
Fmax, resid_max = 0.0, 0.0
for tool in ("none", "fork", "docking"):
    tg, res, F = reaction(PARK, tool, seats)
    Fmax = max(Fmax, max(np.linalg.norm(f) for f in F))
    resid_max = max(resid_max, float(np.abs(res).max()))
    print(f"  {tool:8s} gravity  " + " ".join(f"J{i + 1} {v:+6.2f}" for i, v in enumerate(tg)) + " N m")
    print("           residual " + " ".join(f"J{i + 1} {v:+6.3f}" for i, v in enumerate(res)) +
          "   flank forces " + ", ".join(f"{np.linalg.norm(f):.1f}" for f in F) + " N")
print(f"  -> largest residual {resid_max:.3f} N m; largest flank force {Fmax:.1f} N")
OUT.update(resid_max=round(resid_max, 3), flank_force_max=round(Fmax, 1))
SEAT_LOADS = {}
for tool in ("none", "fork", "docking"):
    for s_, env in zip(seats, seat_load_envelope(PARK, tool, seats)):
        cur = SEAT_LOADS.setdefault(s_["link"], {"vertical": 0.0, "lateral": 0.0, "total": 0.0})
        for k_ in ("vertical", "lateral", "total"):
            if env[k_] > cur[k_]:
                cur[k_], cur[k_ + "_tool"] = round(env[k_], 2), tool
print("  worst static seat load over every equilibrium the friction allows (column check, arm_calcs L): " + "; ".join(
    f"{k_}: vertical {v['vertical']:.1f} N ({v['vertical_tool']}), lateral {v['lateral']:.1f} N ({v['lateral_tool']}), "
    f"total {v['total']:.1f} N" for k_, v in SEAT_LOADS.items()))
OUT["seat_loads"] = SEAT_LOADS

h("G  Pad load, TPU stress, compression")
p_ = Fmax / (PATCH[0] * PATCH[1])
dz = p_ / TPU_E * PAD_T
print(f"  patch {PATCH[0]} x {PATCH[1]} mm (conservative): {p_:.2f} MPa vs {TPU_ALLOW} MPa (x {TPU_ALLOW / p_:.1f}); "
      f"compression {dz:.3f} mm")
OUT.update(pad_stress=round(p_, 2), pad_margin=round(TPU_ALLOW / p_, 2), pad_defl=round(dz, 3))

# ================================================================= H
h(f"H  Cradle to the non-contact links and tools at the seat (floor {FLOOR} mm, exact meshes)")
cl_seat = (9e9, "", "")
for t, w in STATES:
    d = clearance(PARK, t, w, seats)
    cl_seat = min(cl_seat, d)
    print(f"  tool {t:8s} wafer {w!s:5s}: {d[0]:5.2f} mm ({d[1]} -> {d[2]}); "
          f"{'meets' if d[0] >= FLOOR else 'BELOW'} {FLOOR}; with the worst-case stack {d[0] - STACK:5.2f} mm")
print("  pads: " + ", ".join(f"{s['link']} {pad_gap(PARK, s):+.3f} mm" for s in seats) + " (designed contact, 0 = on the pad)")
print(f"  stack {STACK} mm: repeatability 0.2 + pad print 0.2 + pad compression {dz:.2f} + deck placement 0.1 "
      f"(3-2-1 pin, ICD-01 1.4)")
OUT["seat_clearance"] = [round(cl_seat[0], 2), cl_seat[1], cl_seat[2]]

# ================================================================= I
h(f"I  Fixed final approach leg: {APPROACH:.0f} mm, {V_FINAL:.0f} mm/s at the TCP; funnel capture")
print(f"  pre-seat {np.round(PRE, 3).tolist()} deg: seat lift {lift[2]:.1f} / {lift[5]:.1f} mm, side drift "
      f"{np.hypot(lift[0], lift[1]):.1f} / {np.hypot(lift[3], lift[4]):.1f} mm")
lmin, lmin_up, smin, cmin_l = (9e9, "", ""), (9e9, "", ""), 9e9, 9e9
for t, w in STATES:
    for q in LEG[t]:
        if leg_height(q) <= FIT_LEG + 1e-6:
            lmin = min(lmin, clearance(q, t, w, seats))
        else:
            lmin_up = min(lmin_up, clearance(q, t, w, seats))
        smin = min(smin, min(p.distance_mm for p in sc.check(q, t, w) if p.rule_mm > 0))
        c = tw.check_pose(q, t, w)
        cmin_l = min(cmin_l, min(p.distance_mm - p.rule_mm for p in c.min_by_pair if p.rule_mm > -1e8))
stop = V_FINAL * 0.050 + V_FINAL ** 2 / (2 * 2000.0)
upper = (f"; {APPROACH:.0f} to {FIT_LEG:.0f} mm: >= {lmin_up[0]:.2f} mm ({lmin_up[1]} -> {lmin_up[2]}; floor {LEG_FLOOR}) "
         f"{'meets' if lmin_up[0] >= LEG_FLOOR else 'BELOW'}") if APPROACH > FIT_LEG else ""
print(f"  along the leg (1 mm steps, all tool states): cradle to non-contact >= {lmin[0]:.2f} mm ({lmin[1]} -> {lmin[2]}; "
      f"floor {FLOOR}){upper}; self >= {smin:.1f} mm, cell rules +{cmin_l:.1f} mm")
print(f"  the approach into the pre-seat is planned by SW-ORC (after PR #77) at >= {LEG_FLOOR:.0f} mm inside the cradle "
      f"approach zone (within {APPROACH_ZONE:.0f} mm of the pre-seat), 10 mm elsewhere")
pre_c = min(clearance(PRE, t, w, seats, own=False) for t, w in STATES)
print(f"  the pre-seat itself: every body >= {pre_c[0]:.2f} mm from the cradle ({pre_c[1]} -> {pre_c[2]})")
OUT["preseat_clearance"] = [round(pre_c[0], 2), pre_c[1], pre_c[2]]
print(f"  leg time {APPROACH / V_FINAL:.2f} s at {V_FINAL:.0f} mm/s; designed fit from {np.round(FIT_START, 3).tolist()} deg")
print(f"  Cat 1 stop at {V_FINAL:.0f} mm/s: 50 ms detection + 2 m/s2 = {stop:.2f} mm (arm_calcs F1). At 25 mm/s: "
      f"{25 * 0.05 + 25 ** 2 / 4000:.2f} mm.")
cap = []
for s in seats:
    for side, (yb, ld) in enumerate(zip(s["prof"]["yb"], s["prof"]["lead"])):
        yc = -s["yc"][0] if side == 0 else s["yc"][1]
        cap.append((s["link"], ("-y", "+y")[side], yb - yc + ld * math.sin(math.radians(LEAD_ANG))))
drift = max(np.hypot(lift[0], lift[1]), np.hypot(lift[3], lift[4]))
# the side drift is the least-squares residual of the J2-J4 lift at the pre-seat (15 mm up); it falls linearly to 0
# at the seat, where the contact happens: lateral error at first contact = the stack only
Pp = link_poses_mm(PARK)
row_ = []
for fr_ in (1.0, 2 / 3, 1 / 3, 2 / 15, 1 / 15, 0.0):
    qf = list(np.array(PARK) + (np.array(PRE) - np.array(PARK)) * fr_)
    Pq = link_poses_mm(qf)
    dd = []
    for s in seats:
        loc = Pp[s["link"]][:3, :3].T @ (s["apex"] - Pp[s["link"]][:3, 3])
        dv = Pq[s["link"]][:3, :3] @ loc + Pq[s["link"]][:3, 3] - s["apex"]
        dd.append((dv[2], abs(dv @ s["sdir"])))
    row_.append(f"{fr_ * APPROACH:4.1f} mm along: lift {dd[0][0]:.1f}/{dd[1][0]:.1f}, across {dd[0][1]:.2f}/{dd[1][1]:.2f}")
print("  seat apexes along the leg (link6/link3, mm; FK): " + "; ".join(row_))
need = STACK
print("  capture: the contact line may land this far out and still meet a padded face: " +
      ", ".join(f"{a} {b} {c:.1f} mm" for a, b, c in cap) +
      f". Needed at contact: the stack {STACK} mm (the Cat 1 stop acts along the leg, the drift is 0 at the seat) "
      f"-> smallest margin {min(c for *_, c in cap) - need:+.2f} mm")
OUT.update(preseat=[round(v, 3) for v in PRE], fit_start=[round(v, 3) for v in FIT_START],
           leg_clearance=[round(lmin[0], 2), lmin[1], lmin[2]],
           leg_self=round(smin, 1), leg_cell=round(cmin_l, 1), stop_mm=round(stop, 2),
           capture_mm=[[a, b, round(c, 2)] for a, b, c in cap], capture_need_mm=round(need, 2))

# ================================================================= J
h("J  Power-off sag from the seat and from points on the final leg (sliding on the pads until friction holds)")
P0 = link_poses_mm(PARK)
for s in seats:
    R_, t_ = P0[s["link"]][:3, :3], P0[s["link"]][:3, 3]
    s["ploc"] = R_.T @ (s["apex"] - t_)
    L0 = local_verts(PARK, s["link"], s)
    top_ = np.asarray(s["prof"]["top"])
    s["vidx"] = np.where((L0[:, 0] > s["xlo"] - 25) & (L0[:, 0] < s["xhi"] + 25) & (L0[:, 1] > top_[0, 0] - 20) &
                         (L0[:, 1] < top_[-1, 0] + 20) & (L0[:, 2] < top_[:, 1].max() + 30))[0]


def probe(q):
    P = link_poses_mm(q)
    out = [P[s["link"]][:3, :3] @ s["ploc"] + P[s["link"]][:3, 3] for s in seats]
    fl = K.flange(K.rad(q))
    out.append(fl[:3, 3] * 1000)
    return np.array(out)


def flank_gaps(q):
    """per seat and side (-y, +y): signed gap of the designed link to the pad surface, contact point (bench mm) and the
    pad normal there"""
    P = link_poses_mm(q)
    out = []
    for s in seats:
        v = MESH[s["link"]][0][s["vidx"]] @ P[s["link"]][:3, :3].T + P[s["link"]][:3, 3]
        r = v - s["apex"]
        L = np.c_[r @ s["axis"], r @ s["sdir"], r[:, 2]]
        m = (L[:, 0] >= s["xlo"]) & (L[:, 0] <= s["xhi"])
        top_ = np.asarray(s["prof"]["top"])
        d, over = surf_dist(L[:, 1:], top_)
        for side in (-1, 1):
            sel = m & over & (np.sign(L[:, 1]) == side)
            if not sel.any():
                out.append((9e9, None, None))
                continue
            i = np.where(sel)[0][np.argmin(d[sel])]
            y = L[i, 1]
            k = min(max(np.searchsorted(top_[:, 0], y) - 1, 0), len(top_) - 2)
            dy, dz = top_[k + 1] - top_[k]
            n2 = np.array([-dz, dy]) / math.hypot(dy, dz)
            out.append((float(d[i]), v[i], n2[0] * s["sdir"] + n2[1] * np.array([0, 0, 1.0])))
    return out


def held(q, tool, act, fg):
    """static equilibrium with the active pad contacts (normal + friction pyramid, mu 0.3): max joint residual (N m)"""
    tg = gravity(list(q), tool)
    if not act:
        return float(np.abs(tg).max())
    J = joint_axes(list(q))
    cols = []
    for c in act:
        k = seats[c // 2]["k"]
        _, p, n = fg[c]
        t1 = np.cross(n, [0, 0, 1.0]) if abs(n[2]) < 0.99 else np.array([1.0, 0, 0])
        t1 /= np.linalg.norm(t1)
        t2 = np.cross(n, t1)
        pm = (p - [0, 0, DECK]) / 1000.0
        for fd in (t1, -t1, t2, -t2):
            d = n + MU * fd
            d /= np.linalg.norm(d)
            cols.append([np.dot(np.cross(pm - o, d), ax) if (j + 1) <= k else 0.0 for j, (ax, o) in enumerate(J)])
    A = np.array(cols).T
    n = A.shape[1]
    res = linprog(np.r_[np.zeros(n), 1.0], A_ub=np.vstack([np.c_[A, -np.ones(6)], np.c_[-A, -np.ones(6)]]),
                  b_ub=np.r_[-tg, tg], bounds=[(0, None)] * (n + 1), method="highs")
    return float(res.x[-1]) if res.success else float(np.abs(tg).max())


def sag(q0, tool, wafer, metric):
    q = np.array(q0, float)
    path, first, hit = [list(q)], None, None
    V0 = potential(q, tool)
    it, why = 0, "max steps"
    for it in range(3000):
        fg = flank_gaps(q)
        act = [c for c, f in enumerate(fg) if f[0] <= 0.03]
        if act and first is None:
            first = f"{seats[act[0] // 2]['link']} {'-+'[act[0] % 2]}y"
            c0 = act[0]
            E = V0 - potential(q, tool)                       # J, all of it kinetic at the first hit (no losses)
            Jp = point_jacobian(q, fg[c0][1], seats[c0 // 2]["k"])
            n0 = fg[c0][2]
            meff = 1.0 / float(n0 @ Jp @ np.linalg.inv(mass_matrix(list(q), tool)) @ Jp.T @ n0)
            hit = dict(link=first, energy_mJ=round(E * 1000, 2), m_eff_kg=round(meff, 3),
                       v_n_mm_s=round(math.sqrt(max(2 * E / meff, 0)) * 1000, 1), q=[round(v, 4) for v in q])
        if held(q, tool, act, fg) < 2e-3:
            why = "held (friction LP)"
            break
        tg = gravity(list(q), tool)
        Minv = np.linalg.inv(mass_matrix(list(q), tool)) if metric == "inertial" else np.eye(6)
        u = Minv @ tg
        grads = {}
        if act:
            base = np.array([f[0] for f in fg])
            for j in range(6):
                dq = np.zeros(6)
                dq[j] = 0.004
                gj = (np.array([f[0] for f in flank_gaps(q + dq)]) - base) / 0.004
                for c in act:
                    grads.setdefault(c, np.zeros(6))[j] = gj[c]
        for _ in range(30):                       # project off the active flanks (sliding, no penetration)
            moved = False
            for c in act:
                gk = grads[c]
                if np.dot(gk, u) < -1e-12:
                    u = u - np.dot(gk, u) / np.dot(gk, Minv @ gk) * (Minv @ gk)
                    moved = True
            if not moved:
                break
        pr0 = probe(list(q))
        disp = np.linalg.norm(probe(list(q + u * 1e-3)) - pr0, axis=1).max() / 1e-3
        if disp < 1e-9:
            why = "stalled"
            break
        gmin = min(f[0] for f in fg)
        q = q + u * ((0.02 if gmin < 1.0 else 0.1) / disp)
        for _ in range(3):                      # Newton back onto a flank if the step went in
            fg2 = flank_gaps(q)
            c = int(np.argmin([f[0] for f in fg2]))
            if fg2[c][0] >= -0.005:
                break
            gk = np.zeros(6)
            for j in range(6):
                dq = np.zeros(6)
                dq[j] = 0.004
                gk[j] = (flank_gaps(q + dq)[c][0] - fg2[c][0]) / 0.004
            q = q - fg2[c][0] / np.dot(gk, Minv @ gk) * (Minv @ gk)
        if np.abs(np.array(path[-1]) - q).max() > 0.25:
            path.append(list(q))
    path.append(list(q))
    fg = flank_gaps(q)
    # rule 2 (review.md item 26): every pair except a seating link against its own head, exact meshes (fcl), at
    # every saved path point (<= 0.25 deg apart); the own-head contact is reported for information (vertex model)
    mn = min(clearance(pp, tool, wafer, seats, own=False) for pp in path)
    own = min(min(own_clear(pp, s_) for s_ in seats) for pp in path)
    return dict(path=path, min=mn, own=own, first=first, hit=hit, gaps=[f[0] for f in fg], steps=it, why=why,
                end_dq=float(np.abs(q - PARK).max()))


def potential(q, tool):
    return float(sum(mi * 9.81 * p[2] for _, mi, p in loads(list(q), tool)))


def point_jacobian(q, p_mm, k):
    """3x6 position Jacobian (m/rad) of a bench point fixed to link k"""
    pm = (np.asarray(p_mm) - [0, 0, DECK]) / 1000.0
    return np.array([np.cross(ax, pm - o) if (j + 1) <= k else np.zeros(3) for j, (ax, o) in enumerate(joint_axes(list(q)))]).T


SAG = []
worst = (9e9, "", "")
CASES = [("inertial", h_, t_, w_) for h_ in (0.0, 3.0, 6.0, 9.0, 12.0, 15.0)
         for t_, w_ in (("none", False), ("fork", True), ("docking", False))]
CASES += [("identity", h_, t_, w_) for h_ in (0.0, 3.0) for t_, w_ in (("none", False), ("fork", True), ("docking", False))]
CASES += [("identity", 6.0, "none", False)]       # PM 2026-12-15: the identity bound stops at its first 7 runs

if os.environ.get("SAG_QUICK"):
    CASES = [CASES[3]]
DONE = []
if os.environ.get("SAG_RESUME") and (HERE / "data" / "park_sag.jsonl").exists():   # keep runs of an earlier pass
    DONE = [json.loads(x) for x in (HERE / "data" / "park_sag.jsonl").read_text().splitlines() if x.strip()]
SAG.extend(DONE)
worst = min([worst] + [tuple(x["min"]) for x in DONE])
log = open(HERE / "data" / "park_sag.jsonl", "a" if DONE else "w")
for metric, s_mm, tool, w in CASES:
    if any((x["metric"], x["from_mm"], x["tool"]) == (metric, s_mm, tool) for x in DONE):
        continue
    q0 = np.array(PARK) + (np.array(PRE) - np.array(PARK)) * s_mm / APPROACH
    r = sag(q0, tool, w, metric)
    worst = min(worst, r["min"])
    dj4 = float(np.max(np.abs(np.array(r["path"])[:, 3] - PARK[3])))
    rec = dict(metric=metric, from_mm=s_mm, tool=tool, wafer=w, min=[round(r["min"][0], 3), *r["min"][1:]], dj4=round(dj4, 3),
               own_min=round(r["own"], 3), first=r["first"], hit=r["hit"], why=r["why"],
               end_gaps=[round(g, 3) for g in r["gaps"]], end_dq_deg=round(r["end_dq"], 3),
               path=[[round(v, 4) for v in pp] for pp in r["path"]])
    SAG.append(rec)
    log.write(json.dumps(rec) + "\n")
    log.flush()
    hit = r["hit"] or {}
    print(f"  {metric:8s} from {s_mm:4.1f} mm, {tool:8s}: first {r['first'] or '-'} "
          f"({hit.get('energy_mJ', 0):.1f} mJ, v_n {hit.get('v_n_mm_s', 0):.0f} mm/s), {r['why']} after {r['steps']} steps, "
          f"end {r['end_dq']:.2f} deg from the park, J4 moves <= {dj4:.2f} deg{' (OVER +-10: STOP)' if dj4 > 10 else ''}; rule 2 >= {r['min'][0]:.2f} mm ({r['min'][1]} -> {r['min'][2]}) "
          f"{'meets' if r['min'][0] >= FLOOR else 'BELOW'} {FLOOR}; own head {r['own']:+.2f} mm", flush=True)
print(f"  -> rule 2 (every pair but a seating link on its own head): smallest {worst[0]:.2f} mm ({worst[1]} -> {worst[2]}); "
      f"floor {FLOOR}")
OUT["sag_min_clear"] = [round(worst[0], 2), worst[1], worst[2]]
OUT["sag_end_dq_max"] = round(max(x["end_dq_deg"] for x in SAG), 3)
OUT["sag_dj4_max"] = round(max(x["dj4"] for x in SAG), 3)
print(f"  largest J4 motion in any sag: {OUT['sag_dj4_max']:.2f} deg (band +-{HUB_SWEEP:.0f}, stop at +-10)")
hits = [x["hit"] for x in SAG if x["hit"]]
OUT["sag_hit_by_head"] = {}
for x in hits:   # the first hit lands on this seat's head (column check, arm_calcs L)
    k_ = x["link"].split()[0]
    OUT["sag_hit_by_head"][k_] = max(OUT["sag_hit_by_head"].get(k_, 0.0), x["energy_mJ"])
hmax = max(hits, key=lambda x: x["energy_mJ"]) if hits else None
if hmax:
    # sag hit on the TPU head, all the potential energy to the first contact into the TPU (no gear friction, no
    # losses: an upper bound; the energy does not depend on the inertia). Contact: a cylinder of radius R_HIT (the
    # link shell, smaller than the measured sections = conservative) on a Winkler TPU layer PAD_T deep over the head
    # span L: p(y) = E (d - y^2 / 2R) / t, F = (4/3) E L / t * d * sqrt(2 R d), energy = (8/15) E L / t sqrt(2R) d^2.5
    # TPU depth under the flank contacts: the whole head is TPU, the nearest rigid part is the column end in the
    # socket (|y| <= COL_W/2, z <= zbot + 6) and the sunk M3 screws below it; depth = the distance from the contact
    # line to that rigid region (the smaller over both seats and sides)
    def depth(s_):
        out = []
        for yc_ in s_["yc"]:
            zc_ = s_.get("vk", 1.0) * abs(yc_)
            dy = max(abs(yc_) - COL_W / 2, 0.0)
            dz = max(zc_ - (s_["prof"]["zbot"] + 6.0), 0.0)
            out.append(math.hypot(dy, dz))
        return min(out)
    T_ = min(depth(s_) for s_ in seats)
    L_, R_ = min(s_["xhi"] - s_["xlo"] for s_ in seats), R_HIT
    res_hit = {}
    for tt, lab in ((PAD_T, "3 mm layer (first estimate)"), (T_, f"real depth {T_:.1f} mm")):
        dd = (hmax["energy_mJ"] / ((8 / 15) * TPU_E * L_ / tt * math.sqrt(2 * R_))) ** 0.4
        res_hit[lab] = (dd, dd / tt, TPU_E * dd / tt, (4 / 3) * TPU_E * L_ / tt * dd * math.sqrt(2 * R_ * dd))
    dmax, strain, sig, Fpk = res_hit[f"real depth {T_:.1f} mm"]
    print("  TPU under the worst hit (Winkler layer, E 26 MPa, R 30 over the head span): " + "; ".join(
        f"{k}: indent {v[0]:.2f} mm, strain {v[1] * 100:.1f} %, {v[2]:.1f} MPa, {v[3]:.0f} N" for k, v in res_hit.items()))
    print(f"  criterion (PM 2026-12-16): peak strain <= {STRAIN_MAX * 100:.1f} % = half the ISO 815 test strain (25 %); "
          f"BASF Ultrafuse TPU 95A compression set 38 % (72 h, 23 C), TDS v1.0 -> strain {strain * 100:.1f} % "
          f"(x {STRAIN_MAX / strain:.1f}) {'meets' if strain <= STRAIN_MAX else 'OVER: thicken the head below the flanks'}")
    OUT.update(sag_hit_depth=round(T_, 1), sag_hit_strain=round(strain, 4), sag_hit_strain_margin=round(STRAIN_MAX / strain, 2))
    vmax = max(x["v_n_mm_s"] for x in hits)
    print(f"  worst sag hit: {hmax['energy_mJ']:.1f} mJ on {hmax['link']} (m_eff {hmax['m_eff_kg']} kg; all the potential "
          f"energy, no losses); largest normal speed {vmax:.0f} mm/s; at the real depth: indent {dmax:.2f} mm, peak "
          f"{Fpk:.0f} N, {sig:.1f} MPa")
    OUT.update(sag_hit_mJ=hmax["energy_mJ"], sag_hit_v=vmax, sag_hit_stress=round(sig, 2))
(HERE / "data" / "park_sag.json").write_text(json.dumps(SAG))

data = dict(q_deg=PARK, preseat_deg=[round(v, 3) for v in PRE], approach_mm=APPROACH, v_final_mm_s=V_FINAL,
            fit_start_deg=[round(v, 3) for v in FIT_START], fit_leg_mm=FIT_LEG, leg_floor_mm=LEG_FLOOR,
            pad_t=PAD_T, floor_mm=FLOOR,
            head=dict(flank_margin=HEAD_M, below_apex=HEAD_B, lead_mm=LEAD, lead_angle_from_vertical=LEAD_ANG,
                      lip_t=LIP_T, col_w=COL_W),
            seats=[dict(link=s["link"], apex_deck=[round(float(s["apex"][0]), 3), round(float(s["apex"][1]), 3),
                                                   round(float(s["apex"][2] - DECK), 3)],
                        axis_deg=round(math.degrees(math.atan2(s["axis"][1], s["axis"][0])), 4),
                        width=round(s["w"], 2), x_range=[s["xlo"], s["xhi"]],
                        contacts_y=[round(float(v), 2) for v in s["yc"]],
                        profile=dict(top=[[round(a, 3), round(b, 3)] for a, b in s["prof"]["top"]],
                                     metal_top=[[round(a, 3), round(b, 3)] for a, b in s["prof"]["metal_top"]],
                                     zbot=round(s["prof"]["zbot"], 3), lead=s["prof"]["lead"],
                                     yb=[round(v, 3) for v in s["prof"]["yb"]],
                                     pieces=[[[round(a, 3), round(b, 3)] for a, b in pc] for pc in s["prof"]["pieces"]]),
                        contacts_deck=[[round(float(c[0]), 1), round(float(c[1]), 1), round(float(c[2] - DECK), 1)]
                                       for c in (s["cL"], s["cR"])]) for s in seats],
            summary=OUT)
for s_new in data["seats"]:   # the support was built on the committed seats: they must not have moved
    s_old = next(x for x in SUPPORT_SEATS if x["link"] == s_new["link"])
    assert np.allclose(s_new["apex_deck"], s_old["apex_deck"], atol=0.01) and \
        abs(s_new["axis_deg"] - s_old["axis_deg"]) < 0.01, f"{s_new['link']} seat moved: re-run with the new park.json"
(HERE / "data" / "park.json").write_text(json.dumps(data, indent=1))
print("\nwrote data/park.json, data/park_sag.json")
