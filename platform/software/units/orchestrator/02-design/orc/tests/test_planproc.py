# MCORE-248 (SW-ORC): the dry run and the step planning in their own process give the same answers as in-process,
# and the run that follows uses them (Plane: https://plane.raybello.com/voltpak/browse/MCORE-248/).
import json

from mcore_orc.engine import Engine, dry_run
from mcore_orc.planproc import PlanProcess
from mcore_orc.recipes_lib import load_recipe, schedule
from mcore_orc.record import Recorder

from .conftest import run, sim_cell


def _plain(x):
    return json.loads(json.dumps(x, default=lambda o: o.as_dict() if hasattr(o, "as_dict") else str(o)))


def test_planning_process_matches_in_process_and_feeds_the_run(twin, tmp_path):
    async def go():
        a, b = await sim_cell(twin), await sim_cell(twin)
        pp = PlanProcess(tuple(twin.exclusions) + tuple(twin.self_exclusions))
        try:
            info = await pp.start()
            for c in (a, b):
                c.model.load_cassette([1])
            steps = schedule(load_recipe("e2e-smoke"), [1], a, 100.0)
            ref = dry_run(a, steps, lot_d_mm=100.0)                      # in this process (the old thread)
            b.planner = pp
            got = await pp.plan(b, steps=steps, d_mm=100.0)              # in the planning child
            assert _plain(got) == _plain(ref)
            # every twin check the child computed is in the live cache, with the in-process value
            assert b._motion_cache and set(b._motion_cache) <= set(a._motion_cache)
            for k, v in b._motion_cache.items():
                assert _plain(v) == _plain(a._motion_cache[k]), k
            jobs = pp.jobs
            eng = Engine(b, Recorder(tmp_path), on_error="abort")
            eng.start(steps, "e2e-smoke", "x", "x", "test", 100.0, [1])
            rs = await eng.wait()
            assert rs.state == "Complete", rs.error
            assert pp.jobs >= jobs + len(steps)                         # every step was prefetched in the child
            return info
        finally:
            pp.close()
            await a.close()
            await b.close()
    info = run(go())
    assert info["pid"] and info["checker"] == twin.checker
