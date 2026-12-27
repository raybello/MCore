# End-to-end simulated runs on one code path (SW-ORC-R07, R34): every device simulated (FW-IO IOB simulator, MCB,
# TMB, arm, cameras), every hand-off checked on the twin, every interlock checked.
import json

from mcore_orc.cli import simulate
from mcore_orc.record import Recorder
from mcore_orc.timeline import bars, gantt

from .conftest import run

# The cell clock at the end of each simulated run (design 8.5, geometry fbef6b459b9172db, plan rules
# dede1cecd902ca7a, with the MCORE-261 slow-zone 0.12 rad/s joint cap and s=0 departure lead-in enforced).
# The run's own duration (`cycle_s`, the performance read-out, MCORE-261) is 0.6 s less: the clock reads 0.6 s at the
# first step (IOB settle at cell start). A timing or re-plan change that shifts these updates design 8.5 too.
CLOCK_END_S = {("e2e-smoke", (1,)): 1257.2, ("tv1", (1,)): 4567.7, ("tv1", (1, 2)): 7582.6}
IOB_SETTLE_S = 0.6


def check_read_out(out: dict, recipe: str, slots: tuple) -> None:
    """MCORE-261: virtual cycle time as re-planned, timing classic, no amber or red, slip null, bounded trajectory."""
    assert out["virtual_s"] == CLOCK_END_S[(recipe, slots)]
    assert out["cycle_s"] == round(CLOCK_END_S[(recipe, slots)] - IOB_SETTLE_S, 1)
    assert out["timing"] == "classic"
    s = out["summary"]
    assert s["status"] == "ok" and s["amber_motions"] == 0 and s["red_motions"] == 0 and s["slip"] is None
    assert s["min_clearance"]["slack_mm"] >= 0 and s["tilt_deg"] <= s["tilt_bound_deg"]
    assert 0 < out["frames"] <= 10 * out["cycle_s"]


def test_e2e_smoke_wio_pal_cts_cur_prs_wet_back(tmp_path):
    out = run(simulate("e2e-smoke", [1], tmp_path))
    assert out["state"] == "Complete", out["error"]
    check_read_out(out, "e2e-smoke", (1,))
    assert out["steps_done"] == out["steps"]
    rec = Recorder(tmp_path)
    steps = rec.steps(out["run_id"])
    assert [s["action"] for s in steps][:2] == ["di_check", "transfer"]
    wet = next(json.loads(s["result_json"]) for s in steps if s["action"] == "transfer"
           and json.loads(s["args_json"])["to"] == "WET-BNC")
    # SW-ORC-R11 budget: measured and alarmed. Finding F7 (design Q11): at ICD-03 speeds the hand-off exceeds the
    # 20 s budget and the FW-IO auto-close; the engine detects and records both
    assert wet["place"]["shutter_s"] > 0
    alarms = [json.loads(e["data_json"]) for e in rec.table("events", out["run_id"]) if e["kind"] == "alarm"]
    if wet["place"]["shutter_s"] > 20.0:
        assert any(a["code"] == "ORC_WET_HANDOFF" for a in alarms)
    assert rec.table("images", out["run_id"])                    # SYS-019 images
    assert rec.table("measurements", out["run_id"])
    procs = [json.loads(e["data_json"]) for e in rec.table("events", out["run_id"]) if e["kind"] == "process"]
    assert {p["station"] for p in procs} == {"CTS-SPN", "CUR-HOT", "WET-BNC"}
    rec.close()
    assert gantt(tmp_path, out["run_id"], tmp_path / "g.png").exists()
    assert bars(tmp_path, out["run_id"])


def test_tv1_full_run_one_wafer(tmp_path):
    out = run(simulate("tv1", [1], tmp_path))
    assert out["state"] == "Complete", out["error"]
    check_read_out(out, "tv1", (1,))
    rec = Recorder(tmp_path)
    acts = [s["action"] for s in rec.steps(out["run_id"]) if s["status"] == "done"]
    for a in ("coat", "soft_bake", "scribe", "wet_process", "inspect", "dispense", "place_parts", "cure",
              "probe_test"):
        assert a in acts
    scribe = next(json.loads(s["result_json"]) for s in rec.steps(out["run_id"]) if s["action"] == "scribe")
    assert scribe["tiles"] == 16 and scribe["max_tile_offset_um"] < 10      # SW-ORC-R09 offsets applied
    rec.close()


def test_tv1_two_wafers_cycle_time(tmp_path):
    """MCORE-261: TV-1 slots 1-2 end to end on the simulators, at the #129 re-planned cycle time."""
    out = run(simulate("tv1", [1, 2], tmp_path))
    assert out["state"] == "Complete", out["error"]
    assert out["steps_done"] == out["steps"]
    check_read_out(out, "tv1", (1, 2))
