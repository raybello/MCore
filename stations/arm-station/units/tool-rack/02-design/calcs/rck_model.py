"""ARM-RCK geometry model for the layout search and the arm check (deck frame D, mm unless noted).

* slot frames (Fs = Fm of the parked tool) from rck_params.SLOTS;
* point clouds (4 mm grid, conservative radius) of every parked tool and every cradle:
    - docking tool (class D): the reference envelope of rck_params (ICD-02 80 x 80 body around C 60 mm from the plate
      axis, working arm to 126 mm, plate + collar tabs) -- an envelope, not a real tool;
    - fork (class F): the designed ARM-WEE fork (wee_arm_check.fork_points_fp, PR #61) in its rack pose;
    - cradle: yoke ring sector, ball pedestals, lead-in posts, magnet boss, column (rck_params);
* the FRM-ENC scene (enc_arm_check.py, PR #56) with ARM-INT's "RCK rack" box removed: the rack is checked with the
  point clouds instead (rck_arm_check.py), so every other station body stays exactly as merged.

Imported by rck_layout.py and rck_arm_check.py. Loading the ARM-INT model takes ~10 s.
"""
import math
import sys
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[5]
WEEC = REPO / "stations/arm-station/units/wafer-end-effector/02-design/calcs"
sys.path.insert(0, str(HERE))
import rck_params as P  # noqa: E402

# ARM-WEE check head = FRM-ENC scene + ARM-ATC master + designed fork (definitions only, nothing is run)
_src = (WEEC / "wee_arm_check.py").read_text().split("# ================================================================= H")[0]
W = {"__file__": str(WEEC / "wee_arm_check.py"), "__name__": "wee_arm_check_head"}
_argv = sys.argv[:]
exec(compile(_src, "wee_arm_check_head", "exec"), W)
sys.argv = _argv
GE, GA = W["ge"], W["ga"]                 # FRM-ENC head (scene), ARM-ATC head (master, R_T, wedge)
S, study, MOUNT, AM = W["S"], W["study"], W["MOUNT"], W["AM"]
MM = 1e-3
GRID = 4.0
RAD = GRID * math.sqrt(3) / 2              # 3.46 mm: every point of a filled 4 mm cell is within RAD of its centre


# ---------------------------------------------------------------- frames
def rot(yaw):
    c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.0]])


def fm_to_deck(pts_fm, xy, yaw, z_t=P.Z_T):  # noqa: B008
    """Fm points (N x 3, mm) of a tool parked at plate centre xy with yaw -> deck mm."""
    return (rot(yaw) @ np.asarray(pts_fm, float).T).T + np.array([xy[0], xy[1], z_t])


# ---------------------------------------------------------------- primitive samplers (Fm, mm)
def box_fm(x0, x1, y0, y1, z0, z1, g=None):
    g = g or GRID
    xs = np.arange(min(x0, x1) + g / 2, max(x0, x1), g)
    ys = np.arange(min(y0, y1) + g / 2, max(y0, y1), g)
    zs = np.arange(min(z0, z1) + g / 2, max(z0, z1), g)
    if len(zs) == 0:
        zs = np.array([(z0 + z1) / 2])
    X, Y, Z = np.meshgrid(xs, ys, zs, indexing="ij")
    return np.column_stack([X.ravel(), Y.ravel(), Z.ravel()])


def tab_fm(ang, r0, r1, w, z0, z1, g=None):
    """radial bar of width w along angle ang from r0 to r1."""
    pts = box_fm(r0, r1, -w / 2, w / 2, z0, z1, g)
    return (rot(ang) @ pts.T).T


def ring_fm(r0, r1, a0, a1, z0, z1, g=None):
    """annular sector a0 -> a1 (deg, counter-clockwise)."""
    pts = box_fm(-r1, r1, -r1, r1, z0, z1, g)
    r = np.hypot(pts[:, 0], pts[:, 1])
    a = np.degrees(np.arctan2(pts[:, 1], pts[:, 0]))
    span = (a1 - a0) % 360
    ok = (r >= r0) & (r <= r1) & (((a - a0) % 360) <= span)
    return pts[ok]


def cyl_fm(cx, cy, r, z0, z1, g=None):
    pts = box_fm(cx - r, cx + r, cy - r, cy + r, z0, z1, g)
    return pts[np.hypot(pts[:, 0] - cx, pts[:, 1] - cy) <= r]


def polar(r, a):
    return r * math.cos(math.radians(a)), r * math.sin(math.radians(a))


# ---------------------------------------------------------------- parked tools
def collar_fm(cls):
    parts = [cyl_fm(0, 0, P.ATC.TP_R + 3.0, P.ATC.TP_BOT, 0.0)]          # plate + lugs (Ø56)
    for a in P.VEE_ANG[cls]:
        r1 = P.TAB_R_MAG if P.MAG_TAB[cls] == a else P.TAB_R[1]
        parts.append(tab_fm(a, 20.0, r1, P.TAB_W, P.COLLAR_Z[1], P.COLLAR_Z[0]))
    return np.vstack(parts)


def docking_tool_fm():
    """Reference docking tool envelope (R12): plate + collar, 80 x 80 body around C, working arm, bracket."""
    c = P.PLATE_TO_C
    return np.vstack([
        collar_fm("D"),
        box_fm(-P.BODY_HALF, P.BODY_HALF, c - P.BODY_HALF, c + P.BODY_HALF, P.BODY_Z[0], P.BODY_Z[1]),
        box_fm(-P.ARM_HALF, P.ARM_HALF, c, P.ARM_Y1, P.ARM_Z[0], P.ARM_Z[1]),
        box_fm(-12, 12, 0, c - P.BODY_HALF, P.ATC.TP_BOT, -14.0),                # bracket from the plate toward C
    ])


def fork_fm():
    """Designed ARM-WEE fork (no wafer) in Fm, from its own model (Fp -> flange -> Fm)."""
    pts_fl = W["fp_to_flange"](W["fork_points_fp"](False)) / MM            # flange frame, mm
    a, Rft = GA["wedge_frame"](P.ATC.WEDGE_DEG)
    L = P.ATC.L_ATC
    # flange frame -> tool frame (inverse of atc make_tools tilt) -> Fm (x, -y, L - z)
    tool = (Rft.T @ (pts_fl - L * a).T).T + np.array([0, 0, L])
    return np.column_stack([tool[:, 0], -tool[:, 1], L - tool[:, 2]])


def parked_tool_fm(cls):
    return docking_tool_fm() if cls == "D" else np.vstack([collar_fm("F"), fork_fm()])


# ---------------------------------------------------------------- cradle (rack side)
def yoke_span(cls):
    """Yoke sector: from the first vee through the back to the last, the long way round (never the body side)."""
    a = P.VEE_ANG[cls]
    return (a[1], a[0] + 360.0)          # F: 140 -> 400 (= 40), D: 165 -> 375 (= 15)


def cradle_fm(cls):
    """yoke (laser blank, top face = ball plane), balls, lead-in dowels, column tube (magnet is inside the yoke)."""
    a0, a1 = yoke_span(cls)
    zt = P.YOKE_TOP[cls]
    ring = ring_fm(P.YOKE_R[cls][0], P.YOKE_R[cls][1], a0 - 8, a1 + 8, zt - P.YOKE_T, zt)
    if cls == "F":                                    # contoured bore outside the fork's lift shadow (rck_fork_shadow)
        ang = np.degrees(np.arctan2(ring[:, 1], ring[:, 0]))
        ring = ring[np.hypot(ring[:, 0], ring[:, 1]) >= np.array([P.yoke_bore("F", v) for v in ang])]
    else:                                             # trimmed out of the ICD-02 body envelope
        ring = ring[ring[:, 1] <= P.YOKE_D_YMAX]
    parts = [ring]
    if P.MAG_TAB[cls] is not None:
        x, y = polar(P.TARGET_R, P.MAG_TAB[cls])
        parts.append(cyl_fm(x, y, 7.0, zt - P.YOKE_T, zt))                     # lobe around the magnet
    for a in P.VEE_ANG[cls]:
        x, y = polar(P.VEE_R, a)
        parts.append(cyl_fm(x, y, P.BALL_R[cls], zt, P.BALL_Z[cls] + P.BALL_R[cls]))
        for sd in P.POST_SIDES[cls][a]:
            px, py = polar(P.POST_R, a)
            tx, ty = -math.sin(math.radians(a)) * sd * P.POST_OFF, math.cos(math.radians(a)) * sd * P.POST_OFF
            parts.append(cyl_fm(px + tx, py + ty, P.POST_D / 2, zt, P.POST_TOP))
    cx, cy = polar(P.COL_R, P.COL_ANG[cls])
    h = P.COL_W / 2
    col = box_fm(-h, h, -h, h, P.BASE_TOP - P.Z_T_CLS[cls], zt - P.YOKE_T)
    col = (rot(P.COL_ANG[cls]) @ col.T).T + np.array([cx, cy, 0])
    parts.append(col)
    return np.vstack(parts)


# ---------------------------------------------------------------- slot clouds in the deck (mm)
def slot_clouds(slots=None):
    """{k: dict(tool=deck pts, cradle=deck pts)} for every slot."""
    slots = slots or P.SLOTS
    out = {}
    cache = {}
    for k, (name, cls, xy, yaw) in slots.items():
        if cls not in cache:
            cache[cls] = (parked_tool_fm(cls), cradle_fm(cls))
        t, c = cache[cls]
        z = P.Z_T_CLS[cls]
        out[k] = dict(name=name, cls=cls, xy=xy, yaw=yaw, z=z, tool=fm_to_deck(t, xy, yaw, z),
                      cradle=fm_to_deck(c, xy, yaw, z))
    return out


def min_dist(a, b):
    """minimum surface distance (mm) between two point clouds of radius RAD."""
    if len(a) == 0 or len(b) == 0:
        return 9e9
    d, _ = cKDTree(b).query(a, k=1)
    return float(d.min() - 2 * RAD)


# ---------------------------------------------------------------- scene
# WIO bodies of the WIO-CAS / WIO-PAL designs (PR #66, approved WIO zone change: y <= 185 for x <= 200, <= 260 high over
# the carrier), exported by rck_wio_bodies.py; they replace ARM-INT's placeholder WIO boxes everywhere, also inside the
# ARM-WEE / FRM-ENC path helpers (GE["use"] is wrapped).
import json as _json  # noqa: E402

WIO_JSON = _json.loads((HERE / "rck_wio_bodies.json").read_text())
WIO_BOXES = [AM.Box(b["name"], tuple(v * MM for v in b["lo"]), tuple(v * MM for v in b["hi"]), "WIO")
             for b in WIO_JSON["boxes"]]
_ENC_USE = GE["use"]


def _use_with_wio(lid_open, with_enc, *a, **k):
    _ENC_USE(lid_open, with_enc, *a, **k)
    bodies = [b for b in S.other_boxes() if b.station != "WIO"] + WIO_BOXES
    S.other_boxes = lambda: bodies
    study.BOXES = S.boxes()


GE["use"] = _use_with_wio
WIO_ZONE = [(0.0, 0.0, 330.0, 150.0), (0.0, 150.0, 200.0, 185.0)]   # ICD-01 1.3 with the PR #66 extension


def use_scene(lid_open=False, with_enc=True):
    """FRM-ENC scene with ARM-INT's RCK box removed (the rack is the point clouds) and the PR #66 WIO bodies."""
    GE["g"]["rck_boxes"] = lambda: []
    GE["use"](lid_open, with_enc)


def station_boxes():
    return [b for b in S.boxes() if b.station != "RCK"]


def box_dist_mm(pts_mm, b):
    return float(AM.box_dist(pts_mm * MM, np.full(len(pts_mm), RAD * MM), b) / MM)


def walls_dist_mm(pts_mm):
    x0, x1, y0, y1, zt = [v / MM for v in S.WALLS]
    p = pts_mm
    return float(np.min(np.minimum.reduce([p[:, 0] - x0, x1 - p[:, 0], p[:, 1] - y0, y1 - p[:, 1], zt - p[:, 2]])) - RAD)
