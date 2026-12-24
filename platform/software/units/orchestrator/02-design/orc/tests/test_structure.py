# Fixed structure as hard collision bodies (owner direction 2026-12-15, SW-UI PR #77): every part of the arm riser
# (ARM-INT, by name), the FRM-BAS pedestal and deck plates, the enclosure (FRM-ENC) and the electronics within reach;
# rules ARM 10 / ENC 30 / DECK 10 / ELC 20 mm for every moving body; only the named link1 mount contact is excluded.
import numpy as np

from mcore_orc import kinematics as K
from mcore_orc.engine import dry_run
from mcore_orc.packml import Mode
from mcore_orc.twin.geometry import Part, load_cell
from mcore_orc.twin.validator import Twin

from .conftest import run, sim_cell

# a level wafer on the fork inside the riser tube C01 (MCORE-266: the wafer sits on the true paddle frame; the old
# pose [0, -120, -30, 30, 0, 0] holds the paddle vertical, which no longer puts the wafer in the tube)
THROUGH_RISER = [-98.6, -128.7, -54.0, 73.5, -18.4, -168.9]


def _only_tilt(c) -> bool:
    """Refused by the paddle tilt rule with a wafer and nothing else (MCORE-266, owner decision 2026-12-19: the arm
    holds a wafer at the level wafer hub, never at park)."""
    return not c.ok and [v.b for v in c.violations] == ["paddle-tilt"]


def parts_of(twin, station):
    return {n for b in twin.static if b.station == station for n in b.part_of_face}


def test_structure_bodies_and_rules(strict_twin):
    arm = parts_of(strict_twin, "ARM")
    assert {"ARM-INT-C01 riser tube", "ARM-INT-P01 riser top plate", "ARM-INT-P02 riser bottom plate",
            "ARM-INT-P07 park cradle base plate", "ARM-INT-P08 park cradle head link3",
            "ARM-INT-P09 park cradle head link6", "arm_pedestal"} <= arm
    assert not any(n.startswith(("B601-DM", "ARM-ATC master")) for n in arm)       # moving-body placeholders
    assert {"hood_canopy_5052", "door_L_pc", "guard_lock_L_PSENmlock"} <= parts_of(strict_twin, "ENC")
    assert {"deck_plate_1", "deck_plate_2"} <= parts_of(strict_twin, "DECK")
    assert parts_of(strict_twin, "ELC")                                                # e.g. the roof detectors
    assert all(n.startswith(("ELC-", "FRM-")) for n in strict_twin.out_of_reach)      # only parts under the deck
    assert strict_twin.cfg["structure"]["rules"] == {"ARM": 10.0, "ENC": 30.0, "DECK": 10.0, "ELC": 20.0,
                                                     "KEEPOUT": 0.0}   # MCORE-168 detector keep-out boxes
    assert "ARM-ATC" in strict_twin.cfg["ignore"] and "tool-none" in strict_twin.tools.get("none").name


def test_a_new_arm_int_part_is_picked_up_by_name():
    geo = load_cell()
    v = np.array([[400, 300, 200], [420, 300, 200], [420, 320, 200], [400, 320, 200],
                  [400, 300, 260], [420, 300, 260], [420, 320, 260], [400, 320, 260]], float)
    f = np.array([[0, 2, 1], [0, 3, 2], [4, 5, 6], [4, 6, 7], [0, 1, 5], [0, 5, 4], [1, 2, 6], [1, 6, 5],
                  [2, 3, 7], [2, 7, 6], [3, 0, 4], [3, 4, 7]])
    geo.parts.append(Part("ARM-INT", "ARM-INT-P07 park cradle (test)", v, f, 0.0, "glb"))
    assert "ARM-INT-P07 park cradle (test)" in parts_of(Twin(geo=geo), "ARM")


def test_planted_move_through_the_riser_is_refused_with_the_pair_named(twin):
    c = twin.check_pose(THROUGH_RISER, "fork", True)
    hits = {(v.a, v.b_part) for v in c.violations if v.b.startswith("ARM-INT")}
    assert ("wafer", "ARM-INT-C01 riser tube") in hits and c.status == "red"
    path = twin.check_path([list(K.PARK_DEG), THROUGH_RISER], "fork", True)        # a joint (PTP) arc, sampled
    assert path.status == "red" and any(v.b_part == "ARM-INT-C01 riser tube" for v in path.violations)
    assert not twin.pose_ok(THROUGH_RISER, "fork", True)

    async def go():
        c = await sim_cell(twin)
        try:
            c.packml.set_mode(Mode.MANUAL)
            d = dry_run(c, [{"action": "move_joints", "args": {"q_deg": [0, -110, -20, 40, 0, 0]}}])
            v = [x for m in d["steps"][0]["motions"] for x in m["violations"] if x["b"].startswith("ARM-INT")]
            assert d["status"] == "red" and {x["a"] for x in v} & {"tool-fork", "link5", "link6"}
        finally:
            await c.close()
    run(go())


def test_mount_contact_and_cradle_designed_fit(twin, strict_twin):
    """SW-ORC-R37 park cradle (ARM-INT MCORE-240): at park and on the fixed 15 mm leg the seating links rest on their
    own heads and every other body keeps 1.0 mm; it is the default twin (the real cell), not an exclusion."""
    park, exit_ = list(K.PARK_DEG), list(K.PARK_EXIT_DEG)
    assert not [v for v in twin.check_pose(park, "fork", False).violations if v.a == "link1"]   # mount on P01
    for t in (strict_twin, twin):
        for tool, wafer in (("fork", False), ("fork", True), (None, False), ("docking", False)):
            c = t.check_pose(park, tool, wafer)
            assert (c.ok or (wafer and _only_tilt(c))) and "seated (designed fit)" in c.messages, \
                (tool, wafer, [v.as_dict() for v in c.violations])
        for tool in ("fork", None, "docking"):
            assert t.check_path([exit_, park], tool, False).ok, tool           # the fixed final leg
    near = [x for x in strict_twin.check_pose(park, "fork", False).min_by_pair if "park cradle" in x.b]
    assert min(x.distance_mm for x in near) >= 1.0 and {x.rule_mm for x in near} == {1.0}
    assert strict_twin.cradle_zone(park) == "fit" and strict_twin.cradle_zone(exit_) == "fit"
    lift = list(exit_)
    lift[1] += 10.0
    assert strict_twin.cradle_zone(lift) == "approach"                          # 5 mm inside the approach zone
    assert strict_twin.cradle_zone([0.0, -75.0, -10.0, 70.0, 0.0, 0.0]) is None  # 10 mm elsewhere
    off = list(park)
    off[0] += 4.0                                                               # beside the cradle, off the leg
    c = strict_twin.check_pose(off, "fork", False)
    assert not c.ok and any("park cradle" in v.b_part for v in c.violations)


def test_cts_handoff_needs_no_allowance_and_the_riser_stays_hard(twin, strict_twin):
    """Layout E (ADR-0023, MCORE-38): the CTS-SPN hand-off passes the full rules on the real-cell twin; the riser
    is a hard body everywhere (no scoped contact left), the planted move through it is still refused."""
    from mcore_orc import poses as P
    assert not twin.scoped_contacts and not strict_twin.scoped_contacts and not twin.exclusions
    strict_twin.set_articulation("CTS-SPN.lid", 1.0)
    try:
        for kind in ("place", "pick"):
            plan = P.wafer_path("CTS-SPN", kind, None)
            assert plan.ok, plan.error
            prev = None
            for seg in plan.segments:
                r = strict_twin.check_path(seg.q, "fork", seg.wafer, "CTS-SPN", "seat", q_start=prev)
                prev = seg.q[-1]
                assert r.ok, (kind, seg.label, [v.as_dict() for v in r.violations])
    finally:
        strict_twin.set_articulation("CTS-SPN.lid", 0.0)
    assert not strict_twin.pose_ok(THROUGH_RISER, "fork", True)
    c = strict_twin.check_pose(THROUGH_RISER, "fork", True, "CTS-SPN", True)
    assert ("wafer", "ARM-INT-C01 riser tube") in {(v.a, v.b_part) for v in c.violations}


def test_park_leg_is_the_cradle_final_leg(strict_twin):
    from mcore_orc.twin.exclusions import on_park_exit_leg
    park, exit_ = list(K.PARK_DEG), list(K.PARK_EXIT_DEG)
    assert [round(e - p, 3) for p, e in zip(park, exit_)] == list(K.PARK_EXIT_DELTA)
    for tool, wafer in (("fork", False), ("fork", True), (None, False), ("docking", False)):
        r = strict_twin.check_path([park, exit_], tool, wafer)                       # the real cell, no exclusion
        assert r.ok or (wafer and _only_tilt(r)), (tool, wafer)
    mid = [p + 0.5 * (x - p) for p, x in zip(park, exit_)]
    off = list(mid)
    off[0] += 3.0                                                               # near park, off the leg
    assert on_park_exit_leg(mid) and not on_park_exit_leg(off)
    assert strict_twin.cradle_zone(off) == "approach"                           # off the leg: 5 mm, not 1 mm


def test_only_the_park_leg_is_fixed():
    """The CTS staging leg went with layout E (MCORE-38): park is the only fixed leg."""
    from mcore_orc.cell import _leg_outer
    from mcore_orc.twin.exclusions import fixed_legs
    assert fixed_legs() == [(list(K.PARK_DEG), list(K.PARK_EXIT_DEG))]
    assert _leg_outer(list(K.PARK_DEG)) == list(K.PARK_EXIT_DEG)
