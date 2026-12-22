"""Hand-off and tool-change paths (SW-ORC-R19, R21), solved on the ARM-INT model.

Each path is a list of segments; a segment is a list of joint vectors (degrees) and a speed class. Cartesian
segments (descents, entries, retreats) are straight TCP lines sampled every 4 mm with continuous IK (ICD-03 path
rule); the free-space move to the first point is a joint move (PTP). On the cell, ARM-INT teaches the end points
(`config/poses.yaml`, ARM-INT-R04); here they come from placements.yaml `handoffs:` and the ARM-RCK / PRS-DCK
positions, seeded with the ARM-INT draft poses.
"""
from __future__ import annotations

import itertools
import math
import os
from dataclasses import dataclass, field
from functools import lru_cache

import numpy as np
import yaml

from . import kinematics as K
from . import paths

DECK = 186.18
# ARM-INT calcs/poses_draft.yaml hand-off joints, used only as IK seeds. CTS-SPN and RCK:3 re-taught for layout E
# (ADR-0023, MCORE-38): the CTS seed is the approach pose of the solution the layout study kept (cts-spn-study.md 4.1,
# out/cand_E.json: self 6.7 mm, joint margin 27.7 deg); the RCK:3 seed is the slot 3 approach at (485, 675).
SEEDS = {"WIO-CAS": [113.3, -129.8, -35.0, -63.6, -14.8, -8.8], "WIO-PAL": [110.0, -125.6, -28.1, -56.6, -40.2, -29.2],
         "CTS-SPN": [107.4, -137.2, -64.9, 49.1, -54.2, -126.9], "WET-BNC": [11.2, -125.8, -48.7, 50.3, 51.0, 134.6],
         "CUR-HOT": [-119.0, -120.0, -45.0, -15.0, -52.0, -50.0], "PRS-CHK": [-36.3, -93.2, -62.9, 70.5, -59.4, -102.5],
         "PRS-DCK": [60.0, -100.0, -70.0, 50.0, 0.0, 0.0], "RCK:1": [108.4, -117.0, -55.4, 28.5, 0.0, 78.4],
         "RCK:2": [114.8, -105.4, -36.6, 21.2, 0.0, 54.8], "RCK:3": [-0.3, -115.5, -45.0, 15.1, 2.5, -150.4],
         "RCK:4": [92.7, -122.1, -57.5, 22.0, 3.7, -132.4], "RCK:5": [-72.9, -79.0, -28.8, 35.0, 1.5, -163.0]}
# ARM-RCK design slots (MCORE-35, ADR-0023 slot 3, MCORE-257 slots 3, 4, 5)
RACK = {1: ((170, 280), 120.0, -90.0), 2: ((290, 310), 120.0, -90.0), 3: ((435, 675), 120.0, -120.0),
        4: ((170, 385), 120.0, -45.0), 5: ((650, 450), 200.0, 180.0)}
# PRS dock: MCORE-257 PRS at (210, 650) rot +90 -> local (0, -120) maps to bench (330, 650), plate top deck z 392
DOCK = ((330.0, 650.0), 392.0, -105.0)  # yaw with 14.2 deg joint margin; lift +30 mm
WET_ENTRY = 143.0  # mm (WET-BNC design 3). At its end the wafer edge is still in the shutter plane (x 696-715):
                   # the shutter closes only after the arm has gone back to park (finding F5)
WIO_PICK_EXIT = 115.0  # mm along -heading at Z_s + 2 with the wafer before the 50 mm lift (MCORE-257: clears carrier & PRS col)
WIO_PICK_RISE_AT = 70.0  # mm: slot 1 exit level to here, then rising to the slot-2 exit height at WIO_PICK_EXIT
CTS_TURN_DEG = 4.0  # CTS retreat turn, counter-clockwise seen from above, in the coater frame (rotates with the coater)
CTS_ENTRY = 140.0  # mm: the wafer starts outside the raised CTS lid (lid half-width ~95 + wafer radius 50)
PRS_ZS = 289.18 + 240.0 - 0.55 - DECK  # ICD-08 H_w = 240 above the granite top; seat = wafer underside (deck mm)


@dataclass
class Segment:
    q: list[list[float]]
    speed: str
    label: str
    cartesian: bool = True
    wafer: bool = False


@dataclass
class PathPlan:
    name: str
    station: str
    tool: str
    segments: list[Segment] = field(default_factory=list)
    ok: bool = True
    error: str = ""

    def all_q(self) -> list[list[float]]:
        return [q for s in self.segments for q in s.q]


class PoseError(Exception):
    pass


# Hand-off slow zone (MCORE-266, SW-ORC Q18): a lead-in rest at the zone entry, the first point after the free approach;
# every later segment of the plan runs at <= 100 mm/s in the slow-zone drive mode (devices/arm.SLOW_ZONE_CLASSES).
SLOW_ZONE_LEAD_IN = os.environ.get("MCORE_ORC_SLOW_ZONE", "1") != "0"   # "0": no lead-in (the timing comparison)

# Re-teach offsets in the twin (MCORE-266, coordinator 2026-12-21, SW-ORC Q18), deck frame [mm], per station:
#   "seat"     moves the hand-off point (and the whole plan with it), xy; ICD-03 3.4: the seat capture is +-1.5 mm and
#              the arm repeats to +-0.2 mm, so |seat| <= TEACH_SEAT_MAX_MM (a larger move goes to the coordinator);
#   "approach" moves every point above or beside the seat (approach height, entry, retreat), xyz; the seat-level
#              points (hover, release, under) stay;
#   "first"    moves the plan's first point (the zone entry the free transit arrives at) on top of "approach", xyz;
#   "seed"     the IK seed (joint degrees): another arm configuration through the same Cartesian path (ICD-neutral);
#   "heading"  an insertion heading offset [deg]: an ICD-03 3.4 change, owner decision only.
# Chosen by twin-native/bench/reteach.py (before / after clearance in bench/reteach.json).
TEACH: dict[str, dict[str, list[float]]] = {   # bench/reteach.py, coordinator 2026-12-21 (SW-ORC Q18)
    "WET-BNC": {"first": [0.0, 0.0, 0.0], "approach": [-4.0, 0.0, 0.0], "seat": [-1.0, 0.0]},   # shortfall 4.15 -> 0.0 mm
    "CTS-SPN": {"first": [0.0, 0.0, 0.0], "approach": [-6.0, -2.0, 0.0], "seat": [-1.0, 0.0]},   # shortfall 1.24 -> 0.0 mm
    # CUR: 2.54 -> 0.82 mm, OPEN (owner): no ICD-neutral teach clears link2 to cradle head P08; heading -3 deg clears it
    # (bench/reteach_alt.json), an ICD-03 change
    # CUR: the approach -4 mm put the fork 0.97 mm into the M02 tine channel once the fork lost its seat excuse
    # (closed rule, ADR-0025); back to the ICD teach until the CUR option is decided (owner)
    "CUR-HOT": {"first": [0.0, 0.0, 0.0], "approach": [0.0, 0.0, 0.0], "seat": [0.0, 0.0]},
    "PRS-CHK": {"first": [0.0, 0.0, 0.0], "approach": [1.0, 0.0, 0.0], "seat": [0.0, 0.0]},   # 0.48 -> 0.0 mm, ICD A kept
    "WIO-PAL": {"first": [0.0, -4.0, 0.0], "approach": [4.0, 4.0, 0.0], "seat": [0.5, 1.0]},   # shortfall 1.34 -> 0.0 mm
    "WIO-CAS": {"first": [0.0, 0.0, -2.0], "approach": [2.0, -0.5, 0.0], "seat": [0.0, 0.0]},   # shortfall 2.66 -> 0.0 mm
}
TEACH_SEAT_MAX_MM = 1.3


def _teach(station: str, key: str, n: int = 3) -> np.ndarray:
    v = (TEACH.get(station) or {}).get(key) or [0.0] * n
    return np.array(list(v) + [0.0] * (3 - len(v)), float)[:3]
LEAD_IN_LABEL = "slow-zone lead-in: rest while the settle integral removes the sag"


def _dir(heading_deg: float) -> np.ndarray:
    h = math.radians(heading_deg)
    return np.array([math.cos(h), math.sin(h), 0.0])


def _line(p0, p1, R, tool, q_seed, step=4.0) -> list[list[float]]:
    """IK every ≤ step mm along a straight TCP line (deck mm in, deck metres to the solver)."""
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    n = max(1, math.ceil(np.linalg.norm(p1 - p0) / step))
    out, q = [], K.rad(q_seed)
    for i in range(n + 1):
        p = (p0 + (p1 - p0) * i / n) / 1000.0
        q, ok = K.ik(p, R, tool, q)
        if not ok:
            raise PoseError(f"no IK at {np.round(p * 1000, 1).tolist()}")
        out.append(K.deg(q))
    return out


TWIN_STATION = {"WIO-CAS": "WIO", "WIO-PAL": "WIO", "PRS-CHK": "PRS", "PRS-DCK": "PRS", "CTS-SPN": "CTS-SPN",
                "CUR-HOT": "CUR-HOT", "WET-BNC": "WET-BNC"}


def twin_station(where: str) -> str:
    return "RCK" if where.startswith("RCK") else TWIN_STATION.get(where, where)


def handoffs() -> dict:
    return yaml.safe_load(paths.placements().read_text())["handoffs"]


def _seat(station: str, slot: int | None = None) -> tuple[np.ndarray, float, dict]:
    h = handoffs()[station]
    x, y = h["xy"]
    zs = h["z_s"]
    if station == "PRS-CHK":
        zs = PRS_ZS
    elif isinstance(zs, list):
        zs = zs[(slot or 1) - 1]
    return np.array([x, y, float(zs)]), float(h["heading"]), h


@lru_cache(maxsize=64)
def wafer_path(station: str, kind: str, slot: int | None = None, shift_mm: float = 0.0) -> PathPlan:
    """kind = 'pick' | 'place'. Returns the segments from the free-space start point to the lift-out point."""
    seat, heading, h = _seat(station, slot)
    heading = heading + float((TEACH.get(station) or {}).get("heading", 0.0))   # an ICD-03 change if non-zero
    d = _dir(heading)
    seat = seat + d * shift_mm  # lot-diameter feed-forward (SW-ORC-R15) moves the pick point along the heading
    t_seat = _teach(station, "seat", 2)
    if float(np.linalg.norm(t_seat[:2])) > TEACH_SEAT_MAX_MM + 1e-9:
        raise ValueError(f"{station}: re-teach of the seat {t_seat[:2]} mm exceeds the ICD-03 tolerance")
    seat = seat + t_seat
    R = K.R_flange_fork(heading)
    fork = K.tool_model("fork")
    plan = PathPlan(f"{kind} {station}" + (f" slot {slot}" if slot else ""), station, "fork")
    try:
        seed = (TEACH.get(station) or {}).get("seed") or SEEDS[station]   # the IK branch (arm configuration)
        W, N = True, False  # wafer on the paddle during the segment that ends at this point
        if station == "WIO-CAS":
            back = 90.0
            if kind == "place":
                seat = seat - d * 3.0  # returned wafers set down 3 mm short of the stops (SW-ORC-R16)
                pts = [(seat - d * back + [0, 0, 2], "corridor", W), (seat + [0, 0, 2], "final", W),
                       (seat, "final", W), (seat + [0, 0, -3], "final", N),
                       (seat - d * back + [0, 0, -3], "corridor", N), (seat - d * back + [0, 0, 47], "corridor", N)]
            else:  # with the wafer on the paddle the exit is 125 mm so the wafer clears the carrier plates (finding F2)
                ex = WIO_PICK_EXIT
                # the exit ends no lower than the slot-2 exit: from the lowest slot it rises WIO_PICK_RISE over its
                # last part, once the wafer is out of the slot, so the real fork's neck keeps 20 mm above the closed
                # CUR-HOT lid (MCORE-38); the slot 2 path is the same and already clear
                rise = max(0.0, float(h["z_s"][1]) - float(seat[2])) if isinstance(h["z_s"], list) else 0.0
                pts = [(seat - d * back + [0, 0, -3], "corridor", N), (seat + [0, 0, -3], "final", N),
                       (seat, "final", N), (seat + [0, 0, 2], "final", W)]
                if rise > 0:
                    pts.append((seat - d * WIO_PICK_RISE_AT + [0, 0, 2], "corridor", W))
                pts += [(seat - d * ex + [0, 0, 2 + rise], "corridor", W), (seat - d * ex + [0, 0, 52], "corridor", W)]
        else:
            A = float(h["A"]) if not isinstance(h["A"], str) else 30.0
            retreat = {"WIO-PAL": 70.0, "CTS-SPN": 60.0, "WET-BNC": 60.0, "CUR-HOT": 90.0, "PRS-CHK": 180.0}[station]
            # PRS: out from between the bridge columns to y 450 (assumption until PRS-CXY fixes the load position)
            lift = {"WIO-PAL": 30.0, "WET-BNC": 25.0}.get(station, A)
            rd = -d
            if station == "CTS-SPN":  # 60 mm retreat turned 4° counter-clockwise in the coater's own frame, away from
                a = math.atan2(rd[1], rd[0])  # its drive motor (CTS-SPN design 3; ICD-03 3.4 after ADR-0023). Same as
                a += math.radians(CTS_TURN_DEG)  # "toward deck +X" for the coater as placed before layout E
                rd = np.array([math.cos(a), math.sin(a), 0.0])
            appr = seat + [0, 0, A]
            low = seat + [0, 0, -3]
            out = low + rd * retreat
            if station == "WET-BNC":  # straight entry through the shutter opening at Z_s + A, and out again
                entry = appr - d * WET_ENTRY
                if kind == "place":
                    pts = [(entry, "corridor", W), (appr, "opening", W), (seat + [0, 0, 2], "corridor", W),
                           (seat, "final", W), (low, "final", N), (out, "corridor", N),
                           (out + [0, 0, lift + 3], "corridor", N), (entry, "opening", N)]
                else:
                    pts = [(entry, "corridor", N), (out + [0, 0, lift + 3], "opening", N), (out, "corridor", N),
                           (low, "corridor", N), (seat, "final", N), (seat + [0, 0, 2], "final", W),
                           (appr, "corridor", W), (entry, "opening", W)]
            elif kind == "place":
                if station == "PRS-CHK":    # in from the front between the bridge columns
                    pts = [(appr + rd * retreat, "corridor", W)]
                elif station == "CTS-SPN":  # under the raised lid: horizontal entry at Z_s + A (finding F4)
                    pts = [(appr - d * CTS_ENTRY, "corridor", W)]
                else:
                    pts = []
                pts += [(appr, "corridor", W), (seat + [0, 0, 2], "corridor", W), (seat, "final", W), (low, "final", N),
                        (out, "corridor", N), (out + [0, 0, lift + 3], "corridor", N)]
                if station == "CTS-SPN":
                    pts.append((out + [0, 0, lift + 3] + rd * (CTS_ENTRY - retreat), "corridor", N))
            else:
                pts = [(out + [0, 0, lift + 3], "corridor", N), (out, "corridor", N), (low, "corridor", N),
                       (seat, "final", N), (seat + [0, 0, 2], "final", W), (appr, "corridor", W)]
                if station == "CTS-SPN":
                    pts.insert(0, (out + [0, 0, lift + 3] + rd * (CTS_ENTRY - retreat), "corridor", N))
                    pts.append((appr - d * CTS_ENTRY, "corridor", W))
                else:  # out of the station horizontally before its lid closes (CUR) or the next transit
                    pts.append((appr + rd * retreat, "corridor", W))
        t_app, t_first = _teach(station, "approach"), _teach(station, "first")
        if t_app.any() or t_first.any():   # re-teach: every point off the seat level moves; the first point more
            lvl = {round(float(z), 3) for z in (seat[2] - 3.0, seat[2], seat[2] + 2.0)}
            moved = []
            for k, (pt, sp, w) in enumerate(pts):
                at_seat = (float(np.linalg.norm(pt[:2] - seat[:2])) < 1e-6 and round(float(pt[2]), 3) in lvl)
                off = (np.zeros(3) if at_seat else t_app) + (t_first if k == 0 else np.zeros(3))
                moved.append((pt + off, sp, w))
            pts = moved
        q = K.deg(K.ik(pts[0][0] / 1000.0, R, fork, K.rad(seed))[0])
        first = _line(pts[0][0], pts[0][0], R, fork, q)
        plan.segments.append(Segment(first, "free", "approach", cartesian=False, wafer=(kind == "place")))
        if SLOW_ZONE_LEAD_IN:
            plan.segments.append(Segment([first[-1]], "lead-in", LEAD_IN_LABEL, wafer=(kind == "place")))
        q = first[-1]
        for (p0, _, _), (p1, sp, w) in itertools.pairwise(pts):
            seg = _line(p0, p1, R, fork, q)
            plan.segments.append(Segment(seg, sp, f"{sp} {np.round(p1, 1).tolist()}", wafer=w))
            q = seg[-1]
    except PoseError as e:
        plan.ok, plan.error = False, str(e)
    return plan


@lru_cache(maxsize=16)
def tool_path(where: str, kind: str) -> PathPlan:
    """Couple ('couple') or release ('release') at a rack slot ('RCK:<n>') or the PRS dock ('PRS-DCK').
    Rack: vertical latched descent, last 2 mm at the dock speed (2 mm/s). Dock: side slide-in (MCORE-202): down at
    Fz x −34, slide +X 34 mm at a 4.5 mm lift, drop 4.5 mm (last 2 mm at 2 mm/s); after coupling the 3° rock and a
    5 mm tilted lift are wrist moves (geometry within the 4 mm sampling), then ≥ 30 mm vertical (SW-ORC-R19)."""
    if where == "PRS-DCK":
        (x, y), zt, yaw = DOCK
    else:
        (x, y), zt, yaw = RACK[int(where.split(":")[1])]
    R = K.R_down(yaw)
    tool = K.tool_model("none")  # the changer (interface T) is the TCP for both couple and release
    top = np.array([x, y, zt])
    plan = PathPlan(f"{kind} {where}", where, "none")
    try:
        seed = SEEDS[where]
        if where == "PRS-DCK":  # MCORE-257 PRS rot +90: in from +X (front of PRS) at +30, side slide-in from -Y (local -X)
            side = top + [0.0, -34.0, 0.0]
            pts = [(side + [100.0, 0.0, 30], "free"), (side + [0, 0, 30], "corridor"), (side + [0, 0, 4.5], "corridor"),
                   (top + [0, 0, 4.5], "corridor"), (top + [0, 0, 2.0], "final"), (top, "dock")]
        else:
            pts = [(top + [0, 0, 60], "free"), (top + [0, 0, 2.0], "corridor"), (top, "dock")]
        if kind == "release":  # the same path; the engine releases at the bottom and lifts out (reverse)
            pass
        q = K.deg(K.ik(pts[0][0] / 1000.0, R, tool, K.rad(seed))[0])
        plan.segments.append(Segment([q], "free", "approach", cartesian=False))
        if SLOW_ZONE_LEAD_IN:
            plan.segments.append(Segment([q], "lead-in", LEAD_IN_LABEL))
        for (p0, _), (p1, sp) in itertools.pairwise(pts):
            seg = _line(p0, p1, R, tool, q)
            plan.segments.append(Segment(seg, sp, f"{sp} {np.round(p1, 1).tolist()}"))
            q = seg[-1]
        out = _line(top, top + [0, 0, 30 if where == "PRS-DCK" else 60], R, tool, q)
        plan.segments.append(Segment(out, "corridor", "lift ≥ 30 mm vertical"))
        if where == "PRS-DCK":  # out to the front (+X) again
            back = _line(top + [0, 0, 30], top + [100.0, 0.0, 30], R, tool, out[-1])
            plan.segments.append(Segment(back, "corridor", "lift out to the front"))
    except PoseError as e:
        plan.ok, plan.error = False, str(e)
    return plan
