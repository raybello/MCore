# WET shutter window (SW-ORC-R11; PM review round 1, Q11, F5, F7): the shutter opens only at the staging pose outside
# the shutter band, closes at the exit staging pose, the window is timed, and a slow hand-off retracts the arm out of
# the band before the FW-IO 20 s auto-close.
import json
import os
from pathlib import Path

import pytest

from mcore_orc.actions import WET_WINDOW_GUARD_S, StepError, handoff

from .conftest import run, sim_cell


async def _wafer_in_bowl(twin):
    c = await sim_cell(twin)
    (w,) = c.model.load_cassette([1])
    c.model.move_wafer(w.id, "PADDLE")
    c.model.move_wafer(w.id, "WET-BNC")
    return c, w


def windows(c):
    return [d["window_s"] for _, k, d in c.events if k == "wet_window"]


def test_wet_pick_window_and_band(twin):
    async def go():
        c, w = await _wafer_in_bowl(twin)
        try:
            out = await handoff(c, "pick", "WET-BNC", None, w.id)
            # hard limits: out of the band and closed by command within the 15 s guard (FW-IO auto-close 20 s); the
            # window is the planned in-band motion + the two shutter strokes (0.5 s each) + read-back polling
            assert out["shutter_window_s"] <= WET_WINDOW_GUARD_S, out
            assert out["shutter_window_s"] <= out["band_plan_s"] + 1.5, out
            assert await c.iob.get("wet/shutter") == "closed"
            assert not c.twin.in_band(c.arm.state().q_deg, "fork", True)
            assert not [a for a in c.alarms if a.code == "ORC_SHUTTER_AUTOCLOSED"]
            assert c.model.wafer_at("PADDLE") is w
            if os.environ.get("MCORE_ORC_WET_TIMING_OUT"):   # the slow-zone timing comparison (MCORE-266)
                Path(os.environ["MCORE_ORC_WET_TIMING_OUT"]).write_text(
                    json.dumps({k: out.get(k) for k in ("shutter_window_s", "band_plan_s")}))
        finally:
            await c.close()
    run(go())


def test_slow_handoff_retracts_before_autoclose(twin):
    async def go():
        c, w = await _wafer_in_bowl(twin)
        try:
            c.run_flags["sim_wet_retry_s"] = 9.0  # e.g. a vacuum retry at the seat
            with pytest.raises(StepError) as e:
                await handoff(c, "pick", "WET-BNC", None, w.id)
            assert e.value.code == "ORC_WET_WINDOW"
            (win,) = windows(c)
            assert win <= WET_WINDOW_GUARD_S  # out of the band and closed by command, well before the 20 s auto-close
            assert await c.iob.get("wet/shutter") == "closed"
            assert not [a for a in c.alarms if a.code == "ORC_SHUTTER_AUTOCLOSED"]
            assert not c.twin.in_band(c.arm.state().q_deg, "fork", False)
            assert c.model.wafer_at("WET-BNC") is w          # the wafer stays in the bowl
        finally:
            await c.close()
    run(go())
