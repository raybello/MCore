# Digital twin (SW-ORC-R27, R28): geometry from the CAD exports, pair rules, findings F1-F3.
import itertools

import numpy as np
import pytest

from mcore_orc import kinematics as K
from mcore_orc import poses as P
from mcore_orc.twin.validator import sample_path, wafer_prism

FORK = {"fork": "FLANGE", "scribe": "RCK:1", "probe": "RCK:2", "dispense": "RCK:3", "nozzle": "RCK:4"}


def test_geometry_sources(twin):
    src = twin.geo.sources
    assert src["CTS-SPN"] == "glb" and src["WET-BNC"] == "glb" and src["CUR-HOT"] == "glb"
    assert src["PRS-CHK"] == "step-cache" and src["PRS-OPT"] == "step-cache"
    assert src["FDR-TAP"] == "glb" and src["FDR-TRY"] == "glb" and src["FDR-UPC"] == "envelope"
    assert not [w for w in twin.geo.warnings if "stale" in w]   # committed cache matches the STEP files


def test_park_pose_is_clear(twin):
    twin.sync_tools(FORK)
    r = twin.check_pose(list(K.PARK_DEG), "fork")
    assert r.ok and r.joint_margin_deg >= 10


def test_handoff_paths_pass(twin):
    twin.sync_tools(FORK)
    for st, lid in (("WIO-PAL", None), ("CUR-HOT", "CUR-HOT.lid"), ("PRS-CHK", None)):
        if lid:
            twin.set_articulation(lid, 1.0)
        p = P.wafer_path(st, "place")
        assert p.ok
        for seg in p.segments:
            r = twin.check_path(seg.q, "fork", seg.wafer, P.twin_station(st), "seat")
            assert r.ok, (st, seg.label, [v.as_dict() for v in r.violations])
        if lid:
            twin.set_articulation(lid, 0.0)


def test_finding_f1_closed_cts_and_wet_clear_the_rack(strict_twin):
    # F1 closed by ARM-RCK PM round 3 (MCORE-226): the slot-5 fork cradle moved from (440, 580) to (720, 410); the
    # default (real-cell) config passes the CTS and WET hand-offs with every rack part present
    strict_twin.sync_tools(FORK)
    for st, lids in (("CTS-SPN", ("CTS-SPN.lid",)), ("WET-BNC", ("WET-BNC.lid", "WET-EXH.shutter"))):
        for k in lids:
            strict_twin.set_articulation(k, 1.0)
        for kind in ("place", "pick"):
            p = P.wafer_path(st, kind)
            for seg in p.segments:
                r = strict_twin.check_path(seg.q, "fork", seg.wafer, st, "seat")
                assert not [v for v in r.violations if v.b == "ARM-RCK"], (st, kind, seg.label)
                assert min(x.distance_mm for x in r.min_by_pair if x.b == "ARM-RCK") >= 20.0
        for k in lids:
            strict_twin.set_articulation(k, 0.0)


# MCORE-249 (https://plane.raybello.com/voltpak/browse/MCORE-249/): a CTS hand-off waypoint perturbed by 3 deg (found
# by the native-checker near-contact study, PR #82). At sample 10 the fork tines touch a seat face AND penetrate the
# CTS J01 spindle shaft by 0.91 mm; checking one contact triangle excused it as a designed seat fit.
# Layout E (MCORE-38): the same paddle poses carried into the coater's new pose ((535, 728) -> (528, 140), turned
# -90 deg about the spindle; TCP and flange orientation mapped, IK from the CTS seed); sample 10 is again -0.91 mm.
TINES_INTO_SPINDLE = [[132.685, -130.013, -29.669, -18.398, -59.67, -80.69],
                      [130.533, -131.687, -35.714, -20.356, -59.861, -80.883],
                      [132.076, -128.63, -31.836, -9.165, -56.83, -80.673]]


@pytest.mark.parametrize("which", ["twin", "strict_twin"])
def test_seat_contact_is_excused_only_if_every_contact_is_a_seat_face(which, request):
    t = request.getfixturevalue(which)
    t.sync_tools(FORK)
    t.set_articulation("CTS-SPN.lid", 1.0)
    try:
        q = sample_path(TINES_INTO_SPINDLE, "fork")[10]
        tines = [v for v in t.check_pose(q, "fork", False, "CTS-SPN", "seat").violations
                 if (v.a, v.b) == ("fork-tines", "CTS-SPN")]
        assert [(v.b_part, v.status) for v in tines] == [("J01 spindle shaft", "red")]
        assert tines[0].distance_mm == pytest.approx(-0.91, abs=0.02)
        r = t.check_path(TINES_INTO_SPINDLE, "fork", False, "CTS-SPN", "seat")
        assert r.status == "red" and ("fork-tines", "CTS-SPN", "red") in {(v.a, v.b, v.status) for v in r.violations}
        # the designed seat itself is still excused: the CTS place hand-off passes on the simulation twin
        if which == "twin":
            for seg in P.wafer_path("CTS-SPN", "place").segments:
                assert t.check_path(seg.q, "fork", seg.wafer, "CTS-SPN", "seat").ok, seg.label
    finally:
        t.set_articulation("CTS-SPN.lid", 0.0)


def test_collision_is_red_and_names_the_part(twin):
    twin.sync_tools(FORK)
    q = P.wafer_path("CUR-HOT", "place").segments[3].q[-1]  # at the seat, lid CLOSED -> the lid is hit
    r = twin.check_pose(q, "fork", True, "CUR-HOT", "seat")
    assert r.status == "red"
    assert any("lid" in v.b_part for v in r.violations if v.status == "red")


def test_tool_presence_and_articulation(twin):
    twin.sync_tools({**FORK, "fork": "RCK:5"})
    assert "ARM-WEE" not in twin.absent
    twin.sync_tools(FORK)
    assert "ARM-WEE" in twin.absent and "PRS-T1S" in twin.absent
    b = next(b for b in twin.static if b.articulation == "CUR-HOT.lid")
    z0 = b.hi[2]
    twin.set_articulation("CUR-HOT.lid", 1.0)
    assert b.hi[2] > z0 + 100                     # lid opens 85° (CUR-HOT design: to z 321 above the deck)
    twin.set_articulation("CUR-HOT.lid", 0.0)


def test_wafer_prism_and_sampling():
    v, _f = wafer_prism()
    assert v[:, 1].max() == pytest.approx(47.29, abs=1e-6) and v[:, 0].max() >= 50.0
    q0 = list(K.PARK_DEG)
    q1 = list(q0)
    q1[0] += 10
    s = sample_path([q0, q1], "fork")
    tcp = [K.tcp(K.rad(q), K.tool_model("fork"))[0] * 1000 for q in s]
    assert max(np.linalg.norm(b - a) for a, b in itertools.pairwise(tcp)) <= 4.0 + 1e-6


def test_dock_path_margin():
    p = P.tool_path("PRS-DCK", "couple")
    assert p.ok
    assert min(K.joint_margin_deg(K.rad(q)) for q in p.all_q()) >= 14.0  # ARM-ATC: >= 14.5 with the wedge
