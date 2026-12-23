"""Hand-off slow zones (MCORE-266, coordinator 2026-12-21; SW-ORC design 8.3, Q18): a 1 s lead-in rest at the zone
entry, in the reference, before every station and tool plan's slow segments.

Plane: [MCORE-266](https://plane.raybello.com/voltpak/browse/MCORE-266/) (SW-ORC)
"""
from mcore_orc import poses as P
from mcore_orc.actions import path_time
from mcore_orc.devices.arm import LEAD_IN_S, SLOW_ZONE_CLASSES


def test_every_station_plan_has_the_lead_in_at_the_zone_entry():
    assert P.SLOW_ZONE_LEAD_IN
    for st in ("WET-BNC", "CTS-SPN", "CUR-HOT", "PRS-CHK", "WIO-PAL"):
        for kind in ("place", "pick"):
            p = P.wafer_path(st, kind)
            assert p.ok, p.error
            assert p.segments[0].speed == "free" and p.segments[1].speed == "lead-in"
            assert p.segments[1].q == [p.segments[0].q[-1]]               # a rest at the end of the approach
            assert p.segments[1].wafer == p.segments[0].wafer              # no vacuum switching on the lead-in
            assert all(s.speed in SLOW_ZONE_CLASSES for s in p.segments[1:])  # the rest of the plan is slow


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
    from mcore_orc import kinematics as K
    from mcore_orc.cli import SIM_EXCLUSIONS
    from mcore_orc.twin.validator import Twin
    tw = Twin(exclusions=SIM_EXCLUSIONS, checker="python")
    tw.sync_tools({"scribe": "FLANGE", "probe": "RCK:2", "dispense": "RCK:3", "nozzle": "RCK:4", "fork": "RCK:5"})
    assert tw.slow_zone_at(list(K.PARK_DEG), "docking")            # the park cradle (fit)
    assert not tw.slow_zone_at(list(K.HUB_DEG), "docking")         # the transit hub: free
    assert tw.slow_zone_at(P.SEEDS["RCK:1"], "docking")            # the scribe at its own slot's approach
    assert not tw.slow_zone_at(P.SEEDS["RCK:3"], "docking")        # a distant slot of another tool: free
