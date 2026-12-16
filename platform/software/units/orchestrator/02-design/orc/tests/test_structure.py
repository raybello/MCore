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

THROUGH_RISER = [0.0, -120.0, -30.0, 30.0, 0.0, 0.0]   # wafer on the fork inside the riser tube C01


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
    assert strict_twin.cfg["structure"]["rules"] == {"ARM": 10.0, "ENC": 30.0, "DECK": 10.0, "ELC": 20.0}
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
            assert c.ok and "seated (designed fit)" in c.messages, (tool, wafer, [v.as_dict() for v in c.violations])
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


def test_cts_and_wet_handoff_allowances_are_scoped(twin, strict_twin):
    from mcore_orc import poses as P
    for t in (twin, strict_twin):
        t.set_articulation("CTS-SPN.lid", 1.0)
    cts = P.wafer_path("CTS-SPN", "place", None)
    approach = cts.segments[0].q
    strict = strict_twin.check_path(approach, "fork", True, "CTS-SPN", "seat")
    assert strict.status == "red" and {"ARM-INT-C01 riser tube", "ARM-INT-P01 riser top plate"} <= \
        {v.b_part for v in strict.violations}                                    # the real cell refuses
    assert twin.check_path(approach, "fork", True, "CTS-SPN", "seat").ok         # simulation: on the hand-off only
    # the same pairs on another move away from the CTS hand-off end poses stay hard (planted riser arc)
    assert not twin.pose_ok(THROUGH_RISER, "fork", True)
    # only the named bodies: the wafer through the riser is refused even on the CTS hand-off
    c = twin.check_pose(THROUGH_RISER, "fork", True, "CTS-SPN", True)
    assert ("wafer", "ARM-INT-C01 riser tube") in {(v.a, v.b_part) for v in c.violations}
    names = {e["name"] for e in twin.scoped_contacts}
    assert names == {"cts-handoff-riser-arm-int"}                              # F10 closed by the park cradle
    assert not strict_twin.scoped_contacts
    for t in (twin, strict_twin):
        t.set_articulation("CTS-SPN.lid", 0.0)


def test_park_leg_is_the_cradle_final_leg(strict_twin):
    from mcore_orc.twin.exclusions import on_park_exit_leg
    park, exit_ = list(K.PARK_DEG), list(K.PARK_EXIT_DEG)
    assert [round(e - p, 3) for p, e in zip(park, exit_)] == list(K.PARK_EXIT_DELTA)
    for tool, wafer in (("fork", False), ("fork", True), (None, False), ("docking", False)):
        assert strict_twin.check_path([park, exit_], tool, wafer).ok, (tool, wafer)   # the real cell, no exclusion
    mid = [p + 0.5 * (x - p) for p, x in zip(park, exit_)]
    off = list(mid)
    off[0] += 3.0                                                               # near park, off the leg
    assert on_park_exit_leg(mid) and not on_park_exit_leg(off)
    assert strict_twin.cradle_zone(off) == "approach"                           # off the leg: 5 mm, not 1 mm


def test_cts_staging_leg_is_fixed_bounded_and_keeps_the_wafer_rule(twin, strict_twin):
    from mcore_orc.cell import _leg_outer
    from mcore_orc.twin.exclusions import CTS_STAGE_DELTA, fixed_legs
    (approach, stage), = fixed_legs("cts-stage")
    assert [round(s - a, 3) for a, s in zip(approach, stage)] == list(CTS_STAGE_DELTA)
    assert _leg_outer(approach) == stage and _leg_outer(list(K.PARK_DEG)) == list(K.PARK_EXIT_DEG)
    e = next(c for c in twin.scoped_contacts if c["name"] == "cts-handoff-riser-arm-int")
    assert -1.0 <= e["measured_worst_mm"] < 0
    for wafer in (True, False):
        assert twin.check_path([stage, approach], "fork", wafer, ("CTS-SPN", "RCK")).ok
        assert strict_twin.check_path([stage, approach], "fork", wafer, ("CTS-SPN", "RCK")).status == "red"
    # the wafer is never in the allowance: it keeps the full rule against every ARM-INT part on the leg
    assert "wafer" not in e["bodies"]
    assert twin.pose_ok(stage, "fork", True, ("CTS-SPN", "RCK"))               # CTS_STAGE itself is fully clear
