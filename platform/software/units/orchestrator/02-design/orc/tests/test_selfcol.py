# Arm self-collision (SW-ORC-R37, owner direction 2026-12-15): vendor B601-DM meshes posed by the twin kinematics;
# red on contact, amber below 5 mm, adjacent pairs excluded, links one apart contact-only; start-up validation.
import pytest

from mcore_orc import kinematics as K
from mcore_orc.cell import TaughtPoseError
from mcore_orc.engine import dry_run
from mcore_orc.packml import Mode
from mcore_orc.twin.selfcol import LINKS, SELF_RULE_MM, SelfCheck

from .conftest import run, sim_cell

PLANTED = [90.0, -170.0, -20.0, 0.0, 0.0, 0.0]  # upper arm folded down onto the base: link3 / link4 hit base_link
CLEAR = [0.0, -62.5, -45.0, 70.0, 0.0, 0.0]     # the proposed park (SW-UI calcs/park_search.out.md)


def bad(results):
    return {(p.a, p.b_part): p.status for p in results if p.status != "ok"}


def test_arm_int_park_self_collides_on_the_strict_twin(strict_twin):
    r = bad(strict_twin.selfcheck.check(list(K.PARK_DEG), "fork", False))
    assert r[("link2", "link6")] == "red" and r[("base_link", "link6")] == "red"
    assert r[("base_link", "tool-fork")] == "red"                     # the changer hangs into the arm base
    c = strict_twin.check_pose(list(K.PARK_DEG), "fork", False)
    assert c.status == "red" and any(v.b == "SELF" for v in c.violations)
    assert not strict_twin.pose_ok(list(K.PARK_DEG), "fork", False)


def test_proposed_park_is_clean_and_rules(strict_twin):
    for tool, wafer in (("fork", False), ("fork", True), (None, False), ("docking", False)):
        res = strict_twin.selfcheck.check(CLEAR, tool, wafer)
        assert not bad(res), (tool, wafer, bad(res))
    pairs = SelfCheck(strict_twin).pairs({"tool-fork": 1})
    assert ("link1", "link2") not in pairs and ("link4", "link6") in pairs          # adjacent excluded, one apart in
    assert ("link6", "tool-fork") not in pairs and ("link5", "tool-fork") in pairs  # the changer sits on link6
    assert len([p for p in pairs if p[1] in LINKS]) == 15 and SELF_RULE_MM == 5.0


def test_planted_self_collision_refused_in_every_mode_and_reported(twin):
    assert bad(twin.selfcheck.check(PLANTED, "fork", False))[("base_link", "link3")] == "red"  # not an allowed pair

    async def go():
        c = await sim_cell(twin)
        try:
            c.packml.set_mode(Mode.MANUAL)
            d = dry_run(c, [{"action": "move_joints", "args": {"q_deg": PLANTED}}])
            assert d["status"] == "red"
            v = [v for m in d["steps"][0]["motions"] for v in m["violations"] if v["b"] == "SELF"]
            assert {"a": "base_link", "b_part": "link3"}.items() <= next(x for x in v if x["b_part"] == "link3").items()
        finally:
            await c.close()
    run(go())


def test_startup_refuses_self_colliding_park_without_the_named_exclusion():
    async def go():
        from mcore_orc.cell import Cell
        with pytest.raises(TaughtPoseError, match="park tool=fork"):
            await Cell.simulated(twin_exclusions=("rck-slot5-fork-cradle", "cts-lid-arm-int-neck"))
    run(go())


def test_named_exclusions_are_scoped_and_logged(twin):
    assert any("arm-self-fold-arm-int-r06" in w for w in twin.geo.warnings)
    assert any("cts-handoff-link4-base" in w for w in twin.geo.warnings)
    assert not bad(twin.selfcheck.check(list(K.PARK_DEG), "fork", False))   # the fold family only, in simulation
    assert frozenset(("base_link", "link3")) not in twin.selfcheck.allowed
