"""CTS-SPN deck layout study (F9 / F11), shared code.

Builds the SW-ORC strict twin (no exclusion, the real-cell configuration) on a modified deck layout and checks
every ICD-03 wafer hand-off (place and pick, fork and wafer) the way `Cell.validate_plan` does: lids and the WET
shutter open for the station served, the fork on the flange, the other tools in their rack slots / the dock, every
segment swept at <= 4 mm TCP and <= 1 deg per joint (`validator.sample_path`), own station 10 mm (links) / 3 mm
(tool, wafer) / 10 mm (raised lid), other stations 20 mm, structure (ARM 10, DECK 10, ENC 30, ELC 20), walls 30,
deck 10, arm self 5 mm (SW-ORC-R37, contact red), joint margin 10 deg.

A layout is a dict:
    {"move": {UNIT: (dx, dy, rot_deg, (px, py))},   # rigid deck move: rotate about (px, py), then translate
     "handoffs": {STATION: {"xy": [x, y], "heading": h, ...}},   # overrides of placements.yaml handoffs
     "remove": {UNIT: [part-name patterns]},        # parts taken out (a redesigned corner)
     "add": [(UNIT, name, (lo xyz), (hi xyz))]}     # boxes added (the redesigned walls), bench mm

Run with the shared venv and the SW-ORC package on PYTHONPATH (see README in this folder).
"""
from __future__ import annotations

import fnmatch
import json
import math
from pathlib import Path

import numpy as np

from mcore_orc import kinematics as K
from mcore_orc import poses as P
from mcore_orc.twin import geometry as G
from mcore_orc.twin.validator import Twin, sample_path

HERE = Path(__file__).resolve().parent


def _patch_cts_turn() -> None:
    """The CTS-SPN retreat is turned 4 deg away from the coater's drive motor (CTS-SPN design 3). poses.py writes it
    as 'toward deck +X', which is +4 deg (counter-clockwise) for the coater as placed today; on a turned coater the
    turn must turn with it, so the study uses +4 deg CCW in every layout (identical result for today's layout)."""
    if hasattr(P, "CTS_TURN_DEG"):
        return  # poses.py states the turn in the coater frame since the placement PR (MCORE-38)
    import inspect
    src = inspect.getsource(P)
    old = "a += math.radians(4) * (1 if math.cos(a + math.radians(4)) > math.cos(a) else -1)"
    assert old in src, "poses.py CTS turn line changed"
    exec(compile(src.replace(old, "a += math.radians(4)"), P.__file__, "exec"), P.__dict__)


_patch_cts_turn()
OUT = HERE / "out"
H0 = json.loads(json.dumps(P.handoffs()))
SEEDS0 = {k: list(v) for k, v in P.SEEDS.items()}
LIDS = {"CTS-SPN": {"CTS-SPN.lid": 1.0}, "CUR-HOT": {"CUR-HOT.lid": 1.0},
        "WET-BNC": {"WET-BNC.lid": 1.0, "WET-EXH.shutter": 1.0}}
TOOLS = {"fork": "FLANGE", "scribe": "RCK:1", "probe": "RCK:2", "dispense": "RCK:3", "nozzle": "RCK:4"}
SELF_RULE = 5.0
SEED_DELTAS = ([0, 0, 0, 0, 0, 0], [0, 0, 0, 0, 30, 0], [0, 0, 0, 0, -30, 0], [0, 0, 0, 30, 0, 0],
               [0, 0, 0, -30, 0, 0], [10, 10, -10, 0, 0, 60], [-10, -10, 10, 0, 0, -60], [0, 0, 0, 0, 0, 180],
               [0, 0, 0, 180, 0, 0], [0, 0, 0, 180, 0, 180])
HANDOFFS = [("CTS-SPN", None), ("CUR-HOT", None), ("WET-BNC", None), ("WIO-CAS", 1), ("WIO-CAS", 3), ("WIO-CAS", 5),
            ("WIO-PAL", None), ("PRS-CHK", None)]


def rigid(dx, dy, rot, pivot) -> np.ndarray:
    a = math.radians(rot)
    c, s = math.cos(a), math.sin(a)
    px, py = pivot
    m = np.eye(4)
    m[:2, :2] = [[c, -s], [s, c]]
    m[0, 3] = px - (c * px - s * py) + dx
    m[1, 3] = py - (s * px + c * py) + dy
    return m


class StudyTwin(Twin):
    """The strict twin; lids of a rotated unit open about their rotated hinge."""
    unit_tf: dict[str, np.ndarray] = {}
    lid_ref: dict[str, float] = {}

    def articulation_matrix(self, key, value, body):
        a = self.cfg["articulations"][key]
        m_u = self.unit_tf.get(a["unit"])
        if m_u is None or "rotate_y_deg" not in a:
            return super().articulation_matrix(key, value, body)
        # hinge in the unit's original frame, then carried by the deck move
        ang = math.radians(a["rotate_y_deg"] * value)
        c, s = math.cos(ang), math.sin(ang)
        piv = np.array([self.lid_ref[key], 0.0, float(a.get("hinge_z", 0.0))])
        R = np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
        loc = np.eye(4)
        loc[:3, :3] = R
        loc[:3, 3] = piv - R @ piv
        return m_u @ loc @ np.linalg.inv(m_u)


def make_twin(layout: dict | None = None) -> StudyTwin:
    layout = layout or {}
    geo = G.load_cell()
    tfs = {u: rigid(*spec) for u, spec in (layout.get("move") or {}).items()}
    cfg_arts = None
    lid_ref = {}
    for p in geo.parts:
        if p.unit in tfs:
            m = tfs[p.unit]
            p.verts = p.verts @ m[:3, :3].T + m[:3, 3]
    for unit, spec in (layout.get("part_moves") or {}).items():
        pm = rigid(*spec["move"])
        for p in geo.parts:
            if p.unit == unit and any(fnmatch.fnmatch(p.name, x) for x in spec["patterns"]):
                p.verts = p.verts @ pm[:3, :3].T + pm[:3, 3]
    rm = layout.get("remove") or {}
    geo.parts = [p for p in geo.parts if not any(fnmatch.fnmatch(p.name, x) for x in rm.get(p.unit, []))]
    for unit, name, lo, hi in layout.get("add") or []:
        v, f = G.box(lo, hi)
        geo.parts.append(G.Part(unit, name, v, f, 0.0, "study box"))
    StudyTwin.unit_tf = tfs
    # hinge x of a rotating lid in the unit's original frame (the -X edge of the lid parts before the move)
    from mcore_orc.twin.validator import load_config
    cfg_arts = load_config()["articulations"]
    geo0 = G.load_cell()
    for k, a in cfg_arts.items():
        if "rotate_y_deg" in a:
            vs = [p.verts for p in geo0.parts if p.unit == a["unit"] and any(fnmatch.fnmatch(p.name, x) for x in a["parts"])]
            if vs:
                lid_ref[k] = float(np.vstack(vs)[:, 0].min())
    StudyTwin.lid_ref = lid_ref
    set_handoffs(layout.get("handoffs") or {})
    return StudyTwin(geo=geo)


def set_handoffs(over: dict) -> None:
    h = json.loads(json.dumps(H0))
    for st, v in over.items():
        h[st] = dict(h[st], **v)
    P.handoffs = lambda h=h: h
    P.wafer_path.cache_clear()


def seeds_for(st: str, n: int = 10) -> list[list[float]]:
    """IK seeds: the station's ARM-INT draft seed with deltas; for a moved seat, the seed families turned in J1 by
    the change of bearing from the arm axis (the solver is local, so J1 must start near the answer)."""
    base = SEEDS0[st]
    out = [[b + x for b, x in zip(base, d)] for d in SEED_DELTAS[:n]]
    x0, y0 = H0[st]["xy"]
    x1, y1 = P.handoffs()[st]["xy"]
    b0 = math.degrees(math.atan2(y0 - 400, x0 - 480))
    b1 = math.degrees(math.atan2(y1 - 400, x1 - 480))
    if abs(b1 - b0) > 3 or abs(float(P.handoffs()[st]["heading"]) - float(H0[st]["heading"])) > 3:
        fam = [SEEDS0["CTS-SPN"], SEEDS0["CUR-HOT"], SEEDS0["WIO-PAL"], SEEDS0["PRS-CHK"], SEEDS0["WET-BNC"],
               [-90, -125, -35, 5, -60, -95]]
        bf = [80.5, 170.3, -73.9, 37.7, 152.6, -90.0]
        rot = []
        for s, b in zip(fam, bf):
            for dj in (0, 25, -25):
                q = list(s)
                q[0] = ((q[0] + (b1 - b) + dj + 180) % 360) - 180
                rot.append(q)
        out = rot + out
    return out


def plans(st: str, kind: str, slot=None, seeds=None):
    """Every distinct IK solution of the hand-off path over the seeds (absolute joint vectors)."""
    out, seen = [], []
    base = SEEDS0[st]
    for sd in (seeds or seeds_for(st)):
        P.SEEDS[st] = list(sd)
        P.wafer_path.cache_clear()
        pl = P.wafer_path(st, kind, slot)
        if not pl.ok:
            continue
        q0 = np.array(pl.segments[1].q[-1]) if len(pl.segments) > 1 else np.array(pl.segments[0].q[0])
        if any(np.max(np.abs(q0 - s)) < 2.0 for s in seen):
            continue
        seen.append(q0)
        out.append(pl)
    P.SEEDS[st] = base
    P.wafer_path.cache_clear()
    return out


def classify(tw: Twin, p, own: str) -> str:
    if p.b == "SELF":
        return "self"
    if p.b in ("walls", "deck"):
        return p.b
    if "|part:" in p.b or "|mount:" in p.b:
        return "structure"
    unit = p.b.split("|")[0]
    return "own" if tw._station(unit) == own else "other"


def eval_plan(tw: Twin, pl, st: str, coarse: bool = False) -> dict:
    """Minimum clearance (mm) and margin to the rule per rule class with the limiting pair, over the whole path."""
    own = P.twin_station(st)
    tw.sync_tools(TOOLS)
    lids = LIDS.get(st, {})
    for k in tw.articulation_values:
        tw.set_articulation(k, lids.get(k, 0.0))
    res: dict[str, dict] = {}
    viol: dict[tuple, list] = {}
    jm, prev = 180.0, None
    step = 8.0 if coarse else 4.0
    for seg in pl.segments:
        r = tw.check_path(seg.q, "fork", seg.wafer, own, "seat", step_mm=step, q_start=prev)
        prev = seg.q[-1]
        jm = min(jm, r.joint_margin_deg)
        for p in r.min_by_pair:
            if p.rule_mm < -1e8:
                continue  # designed seat contact
            c = classify(tw, p, own)
            m = p.distance_mm - p.rule_mm
            if p.status != "ok":
                k = (c, p.a, p.b.split("|")[0] if c != "structure" else p.b_part, p.b_part if c == "self" else "")
                if k not in viol or p.distance_mm < viol[k][0]:
                    viol[k] = [p.distance_mm, p.rule_mm, p.b_part[:40]]
            if c == "self" and p.rule_mm == 0.0:
                c = "self"  # one-apart pairs: contact-only rule
            if c not in res or m < res[c]["margin"]:
                res[c] = dict(d=p.distance_mm, rule=p.rule_mm, margin=round(m, 2),
                              pair=f"{p.a} / {p.b}{(' : ' + p.b_part[:40]) if p.b_part else ''}",
                              status=p.status, bound=p.bound)
    ok = all(v["status"] == "ok" for v in res.values()) and jm >= 10.0
    return dict(ok=ok, jm=round(jm, 1), classes=res,
                viol=[[k[0], k[1], k[2], v[0], v[1], v[2]] for k, v in sorted(viol.items(), key=lambda kv: kv[1][0] - kv[1][1])],
                worst=min(v["margin"] for v in res.values()) if res else None)


def eval_station(tw: Twin, st: str, kind: str, slot=None, coarse=False, seeds=None) -> dict:
    pls = plans(st, kind, slot, seeds)
    if not pls:
        return dict(ok=False, error="no IK", n=0)
    best = None
    for pl in pls:
        r = eval_plan(tw, pl, st, coarse)
        r["approach_q"] = [round(v, 1) for v in pl.segments[0].q[0]]
        key = (r["ok"], min(r["worst"], r["jm"] - 10.0))
        if best is None or key > best[0]:
            best = (key, r, pl)
    out = best[1]
    out["n"] = len(pls)
    out["plan"] = best[2]
    return out


def summary(r: dict) -> str:
    if "error" in r:
        return r["error"]
    cs = r["classes"]
    parts = [f"{k} {cs[k]['d']:.1f}/{cs[k]['rule']:.0f}" for k in ("self", "own", "other", "structure", "walls", "deck") if k in cs]
    return ("PASS " if r["ok"] else "FAIL ") + ", ".join(parts) + f", jm {r['jm']}"


def run_all(tw: Twin, stations=HANDOFFS, coarse=False, kinds=("place", "pick")) -> dict:
    out = {}
    for st, slot in stations:
        for kind in kinds:
            key = f"{kind} {st}" + (f" {slot}" if slot else "")
            r = eval_station(tw, st, kind, slot, coarse)
            r.pop("plan", None)
            out[key] = r
            print(f"  {key:22s} {summary(r)}", flush=True)
    return out


# ---------------------------------------------------------------- in-place moves (one twin build per process)
_ORIG: dict[int, np.ndarray] = {}


def place_unit(tw: Twin, unit: str, m: np.ndarray | None) -> None:
    """Put `unit` at the deck move m (4x4, from its placements.yaml pose; None = as placed today) in an existing twin:
    the static bodies are rebuilt from their original vertices; a lid keeps opening about its moved hinge."""
    import fcl
    from mcore_orc.twin.validator import _bvh
    m = np.eye(4) if m is None else m
    for sb in tw.static:
        if sb.unit != unit:
            continue
        v0 = _ORIG.setdefault(id(sb), sb.verts.copy())
        sb.verts = v0 @ m[:3, :3].T + m[:3, 3]
        sb.obj = fcl.CollisionObject(_bvh(sb.verts, sb.faces), fcl.Transform())
        sb.lo, sb.hi = sb.verts.min(0), sb.verts.max(0)
    tfs = dict(StudyTwin.unit_tf)
    tfs[unit] = m
    StudyTwin.unit_tf = tfs
    if hasattr(tw, "_pose_cache"):
        tw._pose_cache.clear()
    tw.selfcheck._cache.clear()


def cts_move(x, y, heading):
    """Deck move that puts the CTS-SPN seat at (x, y) with the paddle heading `heading` (the coater turns with it)."""
    x0, y0 = H0["CTS-SPN"]["xy"]
    return rigid(x - x0, y - y0, heading - float(H0["CTS-SPN"]["heading"]), (x0, y0))


def unit_move(unit, x, y, heading):
    x0, y0 = H0[unit]["xy"]
    return rigid(x - x0, y - y0, heading - float(H0[unit]["heading"]), (x0, y0))


# ---------------------------------------------------------------- 2D fit (station footprints on the deck)
def _hull2(xy):
    from scipy.spatial import ConvexHull
    try:
        return xy[ConvexHull(xy).vertices]
    except Exception:
        return xy


def _seg_d(p, a, b):
    ab = b - a
    t = np.clip(((p - a) @ ab) / max(ab @ ab, 1e-9), 0, 1)
    return np.linalg.norm(p - (a + np.outer(t, ab)) if p.ndim > 1 else p - (a + t * ab), axis=-1)


def _inside(pts, poly):
    """points inside a convex CCW/CW polygon"""
    s = None
    for a, b in zip(poly, np.roll(poly, -1, 0)):
        c = (b[0] - a[0]) * (pts[:, 1] - a[1]) - (b[1] - a[1]) * (pts[:, 0] - a[0])
        s = (c >= 0) if s is None else s
        s = s & (c >= 0) if s is not None else s
    s1 = np.ones(len(pts), bool); s2 = np.ones(len(pts), bool)
    for a, b in zip(poly, np.roll(poly, -1, 0)):
        c = (b[0] - a[0]) * (pts[:, 1] - a[1]) - (b[1] - a[1]) * (pts[:, 0] - a[0])
        s1 &= c >= 0; s2 &= c <= 0
    return s1 | s2


def poly_dist(P1, P2) -> float:
    """2D distance between convex polygons; negative (-1) if they overlap."""
    if _inside(P1, P2).any() or _inside(P2, P1).any():
        return -1.0
    d = np.inf
    for a, b in zip(P2, np.roll(P2, -1, 0)):
        d = min(d, float(_seg_d(P1, a, b).min()))
    for a, b in zip(P1, np.roll(P1, -1, 0)):
        d = min(d, float(_seg_d(P2, a, b).min()))
    return d


SKIP_FIT = ("FRM-ENC", "FRM-BAS", "ELC-PWR", "ELC-IOB", "ELC-MCB", "ELC-TMB", "ARM-ATC")


def fit(tw: Twin, unit: str, deck_z: float = 187.0) -> dict:
    """Plan-view fit of `unit` on the deck: min 2D gap from its parts to every other unit's parts above the deck
    (part convex hulls) and to the enclosure inner faces (x 30/970, y 30/820)."""
    mine = [_hull2(sb.verts[:, :2]) for sb in tw.static if sb.unit == unit]
    allv = np.vstack([sb.verts for sb in tw.static if sb.unit == unit])
    wall = min(allv[:, 0].min() - 30, 970 - allv[:, 0].max(), allv[:, 1].min() - 30, 820 - allv[:, 1].max())
    best = {}
    for sb in tw.static:
        if sb.unit == unit or sb.unit.startswith(SKIP_FIT) or sb.unit in tw.absent or sb.hi[2] < deck_z or sb.lo[0] > 4000:
            continue
        # per part of the other unit
        names = np.array(sb.part_of_face)
        for nm in set(sb.part_of_face):
            if "B601-DM" in nm or "ARM-ATC master" in nm:
                continue
            fidx = np.where(names == nm)[0]
            vi = np.unique(sb.faces[fidx].ravel())
            v = sb.verts[vi]
            if v[:, 2].max() < deck_z:
                continue
            other = _hull2(v[:, :2])
            d = min(poly_dist(m, other) for m in mine)
            k = sb.unit
            if k not in best or d < best[k][0]:
                best[k] = (round(d, 1), nm[:40])
    return dict(wall=round(float(wall), 1), units=best,
                min_unit=min(((v[0], k, v[1]) for k, v in best.items()), default=None))


# ---------------------------------------------------------------- tool changes (rack slots, PRS dock)
TOOL_AT = {1: "scribe", 2: "probe", 3: "dispense", 4: "nozzle", 5: "fork"}


def eval_tool(tw: Twin, where: str, kind: str) -> dict:
    """Couple (bare changer down onto the parked tool) or release (tool on the flange down into its cradle / the
    dock), as Cell.validate_plan checks it: own station RCK (or PRS), designed tool-in-cradle contact allowed."""
    P.tool_path.cache_clear()
    pl = P.tool_path(where, kind)
    if not pl.ok:
        return dict(ok=False, error="no IK " + pl.error[:40])
    name = "scribe" if where == "PRS-DCK" else TOOL_AT[int(where.split(":")[1])]
    locs = dict(TOOLS, fork="RCK:5", scribe="RCK:1")
    if kind == "couple":
        tool = None
        locs[name] = "DOCK" if where == "PRS-DCK" else where
    else:
        tool = "fork" if name == "fork" else "docking"
        locs[name] = "FLANGE"
    tw.sync_tools(locs)
    for k in tw.articulation_values:
        tw.set_articulation(k, 0.0)
    own = "PRS" if where == "PRS-DCK" else "RCK"
    res, jm, prev = {}, 180.0, None
    for seg in pl.segments:
        r = tw.check_path(seg.q, tool, False, own, "tool", q_start=prev)
        prev = seg.q[-1]
        jm = min(jm, r.joint_margin_deg)
        for p in r.min_by_pair:
            if p.rule_mm < -1e8:
                continue
            if name == "fork" and p.b.startswith("ARM-RCK") and " s5" in p.b_part and not p.a.startswith("link"):
                continue  # the fork in its own cradle: designed fit (ARM-RCK rck_lift_check.py)
            c = classify(tw, p, own)
            m = p.distance_mm - p.rule_mm
            if c not in res or m < res[c]["margin"]:
                res[c] = dict(d=p.distance_mm, rule=p.rule_mm, margin=round(m, 2), status=p.status,
                              pair=f"{p.a} / {p.b}{(' : ' + p.b_part[:40]) if p.b_part else ''}")
    ok = all(v["status"] == "ok" for v in res.values()) and jm >= 10.0
    return dict(ok=ok, jm=round(jm, 1), classes=res, worst=min(v["margin"] for v in res.values()) if res else None)
