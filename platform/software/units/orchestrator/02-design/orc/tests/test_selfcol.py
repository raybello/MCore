# Arm self-collision (SW-ORC-R37, owner direction 2026-12-15): vendor B601-DM meshes posed by the twin kinematics;
# red on contact, amber below 5 mm, adjacent pairs excluded, links one apart contact-only; start-up validation.

from mcore_orc import kinematics as K
from mcore_orc.engine import dry_run
from mcore_orc.packml import Mode
from mcore_orc.twin.selfcol import LINKS, SELF_RULE_MM, SelfCheck

from .conftest import run, sim_cell

PLANTED = [90.0, -170.0, -20.0, 0.0, 0.0, 0.0]  # upper arm folded down onto the base: link3 / link4 hit base_link
CLEAR = [0.0, -62.5, -45.0, 70.0, 0.0, 0.0]     # the proposed park (SW-UI calcs/park_search.out.md)


def bad(results):
    return {(p.a, p.b_part): p.status for p in results if p.status != "ok"}


OLD_PARK = [0.0, -75.0, -10.0, 70.0, 0.0, 0.0]   # retired (ARM-INT MCORE-240): folds the wrist into the arm base


def test_old_park_self_collides_and_the_cradle_park_is_clean(strict_twin):
    r = bad(strict_twin.selfcheck.check(OLD_PARK, "fork", False))
    assert r[("link2", "link6")] == "red" and r[("base_link", "link6")] == "red"
    for tool, wafer in (("fork", False), ("fork", True), (None, False), ("docking", False)):
        assert not bad(strict_twin.selfcheck.check(list(K.PARK_DEG), tool, wafer)), (tool, wafer)
    assert strict_twin.pose_ok(list(K.PARK_DEG), "fork", False)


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


def test_startup_with_no_allowance_accepts_every_stored_leg():
    """Layout E (MCORE-38): the simulated cell runs the strict twin; start-up re-checks park and every stored transit
    leg (SW-ORC-R37) and accepts them all."""
    async def go():
        from mcore_orc.cell import Cell
        c = await Cell.simulated()
        try:
            assert c.twin.exclusions == [] and c.twin.self_exclusions == []
            assert c.transit_store and c.validate_taught() == []
        finally:
            await c.close()
    run(go())


def test_no_self_allowance_and_the_cts_handoff_keeps_5_mm(strict_twin):
    from mcore_orc import poses as P
    from mcore_orc.twin.selfcol import PROVISIONAL
    assert PROVISIONAL == {} and not strict_twin.selfcheck.allowed and not strict_twin.selfcheck.floors
    worst = min(p.distance_mm for kind in ("place", "pick") for seg in P.wafer_path("CTS-SPN", kind, None).segments
                for q in seg.q[:: max(1, len(seg.q) // 6)] for p in strict_twin.selfcheck.check(q, "fork", seg.wafer)
                if p.rule_mm == SELF_RULE_MM)
    assert worst >= SELF_RULE_MM
    assert not bad(strict_twin.selfcheck.check(list(K.PARK_DEG), "fork", False))
