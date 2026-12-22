"""Plan and store the transit legs the slow SW-ORC tests would otherwise plan online (MCORE-266, coordinator 2026-12-22).

Plane: [MCORE-266](https://plane.raybello.com/voltpak/browse/MCORE-266/) (SW-ORC)

The orc CI job ran past 50 min: a few tests plan legs online with the Python checker because no recipe dry run
(``plan-transits`` e2e-smoke / TV-1) stores them. This plans the same contexts with the native checker under the
shipped rules and saves them into ``twin/data/transits.json``. The file's geometry and plan-rules hashes invalidate
them like every other stored leg; each leg is re-checked before use. ``tests/test_online_plan.py`` keeps one short
leg planned online through the Python checker.

The contexts:
- ``tests/test_tilt_plan_margin.py``: the wafer leg ``LEG`` (fork, wafer on, own RCK);
- ``tests/test_engine.py::test_dry_run_reports_pairs_and_mode``: the transfer WIO-CAS slot 1 -> CTS-SPN (manual mode);
- ``tests/test_wet_window.py``: park -> the WET pick entry (fork, no wafer, WET-BNC lid open).

    MCORE_ORC_TWIN_CHECKER=native PYTHONPATH=<native build>:<orc> python bench/store_test_legs.py
"""
from __future__ import annotations

import asyncio
import sys
from pathlib import Path

ORC = Path(__file__).resolve().parents[4] / "02-design" / "orc"
sys.path.insert(0, str(ORC))
sys.path.insert(0, str(ORC / "tests"))


async def main() -> None:
    from test_tilt_plan_margin import LEG

    from mcore_orc import poses as P
    from mcore_orc.cell import Cell
    from mcore_orc.cli import SIM_EXCLUSIONS
    from mcore_orc.engine import dry_run
    from mcore_orc.packml import Mode
    from mcore_orc.paths import import_iob_sim
    import_iob_sim()
    out = []
    # 1. the tilt test's wafer leg
    c = await Cell.simulated(twin_exclusions=SIM_EXCLUSIONS)
    try:
        _path, chk = c.plan_transit(LEG["q0"], LEG["q1"], "fork", True, locs=LEG["loc"], own=LEG["own"])
        out.append(("tilt LEG", chk.status))
        # 2. the engine test's direct transfer
        c.packml.set_mode(Mode.MANUAL)
        c.model.load_cassette([1])
        d = dry_run(c, [{"action": "transfer", "args": {"from": "WIO-CAS", "slot": 1, "to": "CTS-SPN"}}])
        out.append(("engine WIO-CAS -> CTS-SPN", d["status"]))
        c.save_transits()
    finally:
        await c.close()
    # 3. the WET window test's transit (a fresh cell, as the test builds one)
    c = await Cell.simulated(twin_exclusions=SIM_EXCLUSIONS)
    try:
        (w,) = c.model.load_cassette([1])
        c.model.move_wafer(w.id, "PADDLE")
        c.model.move_wafer(w.id, "WET-BNC")
        plan = P.wafer_path("WET-BNC", "pick")
        _via, chk = c.plan_transit(c.arm.state().q_deg, plan.segments[0].q[0], "fork", False,
                                   own=tuple(sorted({c.last_station, "WET-BNC"})), lids={"WET-BNC": 1.0},
                                   from_station=c.last_station, to_station="WET-BNC")
        out.append(("WET entry from park", chk.status))
        c.save_transits()
    finally:
        await c.close()
    for name, status in out:
        print(f"{name}: {status}")


if __name__ == "__main__":
    asyncio.run(main())
