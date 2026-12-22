# The seat-contact excuse is the wafer's, not the paddle's (MCORE-266, ADR-0025, SW-ORC design 8.3).
# Plane: [MCORE-266](https://plane.raybello.com/voltpak/browse/MCORE-266/) (SW-ORC)
#
# The fork (neck, tines) may touch seat faces only where that is designed: its own rack cradle (ARM-RCK slot 5) and
# a wafer modelled in a station's CAD (the PRS-CHK "WAFER" stand-in: the paddle under the wafer it carries). Against
# any other seat part (hotplate, chucks, pins, guides, shelves, nests) the fork keeps rule 0. The gap this closes: the
# CUR 72 deg check put the fork 0.97 mm into the M02 hotplate tine channels and the twin excused it.
import numpy as np
import pytest

from mcore_orc import kinematics as K
from mcore_orc import poses as P
from mcore_orc.cell import LIDS
from mcore_orc.twin.validator import fork_seat_faces

FORK = {"fork": "FLANGE", "scribe": "RCK:1", "probe": "RCK:2", "dispense": "RCK:3", "nozzle": "RCK:4"}
STATIONS = ("WET-BNC", "CTS-SPN", "CUR-HOT", "PRS-CHK", "WIO-PAL", "WIO-CAS")
FORK_BODIES = ("fork-tines", "fork-neck")


def open_all(t, v=1.0):
    for k in LIDS.values():
        t.set_articulation(k, v)
    t.set_articulation("WET-EXH.shutter", v)


def _seat_only(sb):
    """fcl model of a static's wafer-seat faces (seat faces the fork may not touch), and their part names."""
    import fcl
    keep = np.asarray(sb.seat_faces, bool) & ~fork_seat_faces(sb)
    if not keep.any():
        return None, []
    f = np.asarray(sb.faces)[keep]
    m = fcl.BVHModel()
    m.beginModel(len(sb.verts), len(f))
    m.addSubModel(np.asarray(sb.verts, float), np.asarray(f, np.int32))
    m.endModel()
    return m, [n for n, k in zip(sb.part_of_face, keep) if k]


def fork_into_seat(t, st, depth_mm=0.5, step_mm=0.25, max_mm=4.0):
    """From the released seat pose (wafer off), move the fork's TCP along the nearest-point vector from the closest
    fork body to the closest wafer-seat part of its own station until the check reports a fork contact deeper than
    0.1 mm. Returns (the seat part aimed at, the fork-to-station pair results at that pose, that pose [deg])."""
    import fcl

    from mcore_orc.twin.validator import _rot
    own = P.twin_station(st)
    plan = P.wafer_path(st, "place", 1 if st == "WIO-CAS" else None)
    seg = next(s for s in plan.segments if s.speed == "final" and not s.wafer)
    q0 = list(seg.q[-1])
    best = None
    for sb in t.static:
        if sb.station != own and sb.unit != own:
            continue
        sub, parts = _seat_only(sb)
        if sub is None:
            continue
        pose = sb.pose if sb.pose is not None else np.eye(4)
        so = fcl.CollisionObject(sub, _rot(pose[:3, :3], pose[:3, 3]))
        for body, m in t.placed_moving(q0, "fork", False):
            if body.name not in FORK_BODIES:
                continue
            res = fcl.DistanceResult()
            d = fcl.distance(fcl.CollisionObject(body.geom, _rot(m[:3, :3], m[:3, 3])), so,
                             fcl.DistanceRequest(enable_nearest_points=True), res)
            if best is None or d < best[0]:
                best = (d, np.asarray(res.nearest_points[0]), np.asarray(res.nearest_points[1]),
                        parts[res.b2] if 0 <= res.b2 < len(parts) else "")
    assert best is not None, f"{st}: no wafer-seat part"
    d, pa, pb, part = best
    u = (pb - pa) / max(1e-9, np.linalg.norm(pb - pa))
    fork = K.tool_model("fork")
    q = K.rad(q0)
    p0, R = K.tcp(q, fork)
    Rt = R @ K.tool_R(fork)
    s_mm = max(0.0, d) + depth_mm
    while s_mm <= max(0.0, d) + max_mm:
        q, ok = K.ik(p0 + u * s_mm / 1000.0, Rt, fork, q)
        assert ok, (st, s_mm)
        r = t.check_pose([float(v) for v in K.deg(q)], "fork", False, own, "seat")
        hit = [p for p in r.min_by_pair if p.a in FORK_BODIES and p.b.split("|")[0] in _units(t, own)
               and p.distance_mm < -0.1]
        if hit:
            return part, hit, [float(v) for v in K.deg(q)]
        s_mm += step_mm
    return part, [], None


def _units(t, own):
    return {s.unit for s in t.static if s.station == own or s.unit == own}


@pytest.mark.parametrize("st", STATIONS)
def test_fork_into_a_seat_part_is_red(twin, st):
    twin.sync_tools(FORK)
    open_all(twin)
    try:
        part, hit, _ = fork_into_seat(twin, st)
        assert hit, f"{st}: the fork never got into {part}"
        for p in hit:
            assert p.rule_mm > -1e8 and p.status == "red", f"{st}: fork contact with {p.b} {p.b_part} excused ({p})"
    finally:
        open_all(twin, 0.0)


def test_cur_hotplate_channel_contact_is_red(twin):
    # the CUR case: the first fork contact below the CUR seat is the M02 hotplate (a seat part, tine channels)
    twin.sync_tools(FORK)
    open_all(twin)
    try:
        part, hit, _ = fork_into_seat(twin, "CUR-HOT")
        assert "M02 hotplate" in part and any("M02 hotplate" in p.b_part and p.status == "red" for p in hit), (part, hit)
    finally:
        open_all(twin, 0.0)


def test_designed_fork_and_wafer_contacts_keep_the_excuse(twin):
    # every hand-off passes under the closed rule (the wafer on its pins/guides; PRS: paddle under its wafer)
    twin.sync_tools(FORK)
    open_all(twin)
    try:
        for st in STATIONS:
            for kind in ("place", "pick"):
                p = P.wafer_path(st, kind, 1 if st == "WIO-CAS" else None)
                for seg in p.segments:
                    r = twin.check_path(seg.q, "fork", seg.wafer, P.twin_station(st), "seat")
                    assert r.ok, (st, kind, seg.label, [v.as_dict() for v in r.violations])
    finally:
        open_all(twin, 0.0)
    # the fork in its own slot-5 cradle (designed fit, ARM-RCK rck_lift_check)
    twin.sync_tools(FORK)
    for kind in ("couple", "release"):
        p = P.tool_path("RCK:5", kind)
        assert p.ok, (kind, p.error)
        for seg in p.segments:
            r = twin.check_path(seg.q, "fork", False, "RCK", "tool")
            assert not [v for v in r.violations if v.a in FORK_BODIES and v.b == "ARM-RCK"], (kind, seg.label)
