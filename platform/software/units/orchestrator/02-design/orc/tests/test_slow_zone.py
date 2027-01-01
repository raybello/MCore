"""Hand-off and transit slow zones (MCORE-266 Q18, MCORE-261): a 1 s lead-in rest at zone entry and on departure from
rest inside a slow zone (s = 0), and the 0.12 rad/s joint-speed cap enforced on every SLOW_ZONE_CLASSES segment
(slow_zone, corridor, final, dock) in classic_durations, segment_durations, ArmSim.plan, and ArmDriver.move_path.
WET shutter "opening" stays at 100 mm/s / 60 deg/s and is verified against the full 20-100 mm/s DR variation table.

Plane: [MCORE-261](https://plane.raybello.com/voltpak/browse/MCORE-261/) (SW-ORC),
[MCORE-266](https://plane.raybello.com/voltpak/browse/MCORE-266/) (SW-ORC)
"""
import asyncio
import math

import pytest

from mcore_orc import kinematics as K
from mcore_orc import poses as P
from mcore_orc import timing as T
from mcore_orc.actions import path_time
from mcore_orc.clock import SimClock
from mcore_orc.devices.arm import (
    JOINT_SPEED_DEG_S,
    LEAD_IN_S,
    SLOW_ZONE_CLASSES,
    SLOW_ZONE_V_RAD_S,
    SPEED_MM_S,
    ArmDriver,
    ArmSim,
)


def test_every_station_plan_has_the_lead_in_at_the_zone_entry():
    assert P.SLOW_ZONE_LEAD_IN
    assert "slow_zone" in SLOW_ZONE_CLASSES
    assert "opening" not in SLOW_ZONE_CLASSES
    for st in ("WET-BNC", "CTS-SPN", "CUR-HOT", "PRS-CHK", "WIO-PAL"):
        for kind in ("place", "pick"):
            p = P.wafer_path(st, kind)
            assert p.ok, p.error
            assert p.segments[0].speed == "free" and p.segments[1].speed == "lead-in"
            assert p.segments[1].q == [p.segments[0].q[-1]]               # a rest at the end of the approach
            assert p.segments[1].wafer == p.segments[0].wafer              # no vacuum switching on the lead-in
            if st == "WET-BNC":
                # WET shutter "opening" runs at 100 mm/s (20-100 mm/s table); corridor / final run in SLOW_ZONE_CLASSES
                assert all(s.speed in SLOW_ZONE_CLASSES or s.speed == "opening" for s in p.segments[1:])
            else:
                assert all(s.speed in SLOW_ZONE_CLASSES for s in p.segments[1:])


def test_tool_plans_have_it_too_and_it_costs_the_lead_in_time():
    p = P.tool_path("RCK:1", "couple")
    assert p.segments[1].speed == "lead-in"
    P.SLOW_ZONE_LEAD_IN = False
    try:
        P.wafer_path.cache_clear()
        without = path_time(P.wafer_path("CUR-HOT", "place"))
    finally:
        P.SLOW_ZONE_LEAD_IN = True
        P.wafer_path.cache_clear()
    assert abs(path_time(P.wafer_path("CUR-HOT", "place")) - without - LEAD_IN_S) < 1e-9


def test_transit_slow_zones_cover_the_park_cradle_and_the_tools_own_rack_slot():
    from mcore_orc.cli import SIM_EXCLUSIONS
    from mcore_orc.twin.validator import Twin
    tw = Twin(exclusions=SIM_EXCLUSIONS, checker="python")
    tw.sync_tools({"scribe": "FLANGE", "probe": "RCK:2", "dispense": "RCK:3", "nozzle": "RCK:4", "fork": "RCK:5"})
    assert tw.slow_zone_at(list(K.PARK_DEG), "docking")            # the park cradle (fit)
    assert not tw.slow_zone_at(list(K.HUB_DEG), "docking")         # the transit hub: free
    assert tw.slow_zone_at(P.SEEDS["RCK:1"], "docking")            # the scribe at its own slot's approach
    assert not tw.slow_zone_at(P.SEEDS["RCK:3"], "docking")        # a distant slot of another tool: free


@pytest.mark.parametrize("speed_class", ["slow_zone", "corridor", "final", "dock"])
def test_slow_zone_joint_cap_enforced_in_timing_sim_and_driver(speed_class):
    """MCORE-261: SLOW_ZONE_V_RAD_S (0.12 rad/s) holds in classic_durations, segment_durations, ArmSim.plan,
    ArmDriver.estimate_s, and ArmDriver.move_path (including when a backend ignores slow_zone)."""
    # A pure joint rotation (J6 +20 deg = 0.349 rad, tiny TCP length) forces the joint-speed cap to bind
    q0 = list(K.PARK_DEG)
    q1 = list(K.PARK_DEG)
    q1[5] += 20.0
    pts_rad = [K.rad(q0), K.rad(q1)]
    tm = K.tool_model("fork")
    min_dur = math.radians(20.0) / SLOW_ZONE_V_RAD_S

    # 1. classic_durations & segment_durations
    d_sz = T.classic_durations(pts_rad, SPEED_MM_S[speed_class], tm, slow_zone=True)
    assert d_sz[0] >= min_dur - 1e-9
    assert math.radians(20.0) / d_sz[0] <= SLOW_ZONE_V_RAD_S + 1e-9

    class _FastStub:
        name, description = "test-fast-sz", "asks for 10x speed"

        def durations(self, pts, spd, tool_model):
            return [0.01] * (len(pts) - 1)

    T.register(_FastStub())
    try:
        d_clamped = T.segment_durations(T.get("test-fast-sz"), pts_rad, SPEED_MM_S[speed_class], tm, slow_zone=True)
        assert d_clamped[0] >= min_dur - 1e-9

        # 2. ArmSim.plan
        sim = ArmSim(tool="fork")
        sim.timing = T.get("test-fast-sz")
        sim.plan([K.rad(q1)], SPEED_MM_S[speed_class], slow_zone=True)
        assert sim.traj.durations[0] >= min_dur - 1e-9

        # 3. ArmDriver.estimate_s & ArmDriver.move_path (and driver-side clamp against a 2-arg backend)
        async def go():
            clock = SimClock()
            arm = ArmDriver(ArmSim(tool="fork"), clock)
            arm.set_timing("test-fast-sz")
            assert arm.estimate_s([q1], speed_class) >= min_dur - 1e-9
            t0 = clock.now()
            await arm.move_path([q1], speed_class)
            assert arm.slow_zone is True
            assert arm.joint_speed_cap_rad_s == pytest.approx(SLOW_ZONE_V_RAD_S)
            assert clock.now() - t0 >= min_dur - 0.05

            # Driver-side enforcement even if a backend's plan() has a legacy 2-arg signature
            class _LegacyBackend(ArmSim):
                def plan(self, path, speed_mm_s):  # type: ignore[override]
                    super().plan(path, speed_mm_s, slow_zone=False)

            clock2 = SimClock()
            arm2 = ArmDriver(_LegacyBackend(tool="fork"), clock2)
            t1 = clock2.now()
            await arm2.move_path([q1], speed_class)
            assert clock2.now() - t1 >= min_dur - 0.05

        asyncio.run(go())
    finally:
        T.unregister("test-fast-sz")


@pytest.mark.parametrize("speed_class", ["free", "opening"])
def test_free_and_opening_keep_60_deg_s_joint_cap(speed_class):
    """WET shutter 'opening' and 'free' are outside SLOW_ZONE_CLASSES and keep JOINT_SPEED_DEG_S (60 deg/s)."""
    q0 = list(K.PARK_DEG)
    q1 = list(K.PARK_DEG)
    q1[5] += 20.0
    pts_rad = [K.rad(q0), K.rad(q1)]
    tm = K.tool_model("fork")
    d = T.classic_durations(pts_rad, SPEED_MM_S[speed_class], tm, slow_zone=speed_class in SLOW_ZONE_CLASSES)
    assert d[0] == pytest.approx(20.0 / JOINT_SPEED_DEG_S, rel=1e-6)
    assert d[0] < math.radians(20.0) / SLOW_ZONE_V_RAD_S


def test_move_transit_emits_lead_in_on_departure_from_slow_zone_and_on_entry(twin):
    """MCORE-261: Cell.move_transit emits a 1.0 s lead-in + slow_zone both when departing from rest inside a slow zone
    (s = 0, e.g. park) and when entering a slow zone from free motion, and emits no lead-in on free-only transits."""
    from .conftest import sim_cell

    async def go():
        cell = await sim_cell(twin)
        try:
            recorded: list[tuple[str, int]] = []
            orig_move = cell.arm.move_path

            async def spy(path_deg, speed_class="free", **kw):
                recorded.append((speed_class, len(path_deg)))
                await orig_move(path_deg, speed_class, **kw)

            cell.arm.move_path = spy

            # 1. Departure from park (starts inside park slow zone -> free hub)
            recorded.clear()
            via_out, chk_out = cell.plan_transit(list(K.PARK_DEG), list(K.HUB_DEG), cell.flange_tool_name(), False)
            assert chk_out.ok
            await cell.move_transit(via_out, check=chk_out)
            classes = [c for c, _ in recorded]
            assert classes[0] == "lead-in", f"expected departure lead-in at s=0, got {classes}"
            assert classes[1] == "slow_zone", f"expected slow_zone after departure lead-in, got {classes}"
            assert "free" in classes and "opening" not in classes

            # 2. Free-only transit (hub -> nearby free pose -> hub)
            q_free = list(K.HUB_DEG)
            q_free[0] += 10.0
            recorded.clear()
            await cell.move_transit([q_free])
            assert [c for c, _ in recorded] == ["free"]

            # 3. Entry into park from free motion (free -> park slow zone): entry lead-in preserved
            recorded.clear()
            via_in, chk_in = cell.plan_transit(q_free, list(K.PARK_DEG), cell.flange_tool_name(), False)
            assert chk_in.ok
            await cell.move_transit(via_in, check=chk_in)
            classes = [c for c, _ in recorded]
            assert classes[0] == "free", f"expected free approach before park zone, got {classes}"
            assert classes[1] == "lead-in", f"expected entry lead-in before park zone, got {classes}"
            assert classes[2] == "slow_zone", f"expected slow_zone into park, got {classes}"
            assert "opening" not in classes
        finally:
            await cell.close()

    asyncio.run(go())


def test_wet_opening_passes_full_20_100_variation_table_with_positive_margin(twin):
    """MCORE-261 Condition 1: WET-BNC 'opening' stays at 100 mm/s (60 deg/s) and is checked against the full
    20-100 mm/s DR variation table (not slow_zone_mm); fail if 'opening' ever drops below a positive margin there."""
    twin.sync_tools({"fork": "FLANGE", "scribe": "RCK:1", "probe": "RCK:2", "dispense": "RCK:3", "nozzle": "RCK:4"})
    twin.set_articulation("WET-BNC.lid", 1.0)
    twin.set_articulation("WET-EXH.shutter", 1.0)

    checked = 0
    for kind in ("place", "pick"):
        plan = P.wafer_path("WET-BNC", kind)
        assert plan.ok, plan.error
        prev = None
        for seg in plan.segments:
            if seg.speed == "lead-in":
                prev = seg.q[-1]
                continue
            pts = ([prev] if prev is not None else []) + list(seg.q)
            prev = seg.q[-1]
            if seg.speed != "opening":
                continue
            checked += 1
            twin._tilt_plan += 1
            twin.plan_speed_mm_s = SPEED_MM_S["opening"]
            twin.plan_slow_zone = False
            twin.zone_split = False
            try:
                res = twin.check_path(pts, tool="fork", wafer=seg.wafer, own_station="WET-BNC", contact_ok="seat")
            finally:
                twin.zone_split = True
                twin.plan_speed_mm_s = None
                twin._tilt_plan -= 1
            assert res.ok and not res.violations, (
                f"WET-BNC {kind} {seg.label} failed 20-100 mm/s table: {res.violations}"
            )
            min_slack = min(p.distance_mm - p.rule_mm for p in res.min_by_pair)
            assert min_slack > 0.0, f"WET-BNC {kind} {seg.label} has non-positive margin {min_slack:.3f} mm"
    assert checked == 4  # 2 opening segments each for WET-BNC place and pick
