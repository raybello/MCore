# End-to-end simulated runs on one code path (SW-ORC-R07, R34): every device simulated (FW-IO IOB simulator, MCB,
# TMB, arm, cameras), every hand-off checked on the twin, every interlock checked.
import json

from mcore_orc.cli import simulate
from mcore_orc.record import Recorder
from mcore_orc.timeline import bars, gantt

from .conftest import run


def test_e2e_smoke_wio_pal_cts_cur_prs_wet_back(tmp_path):
    out = run(simulate("e2e-smoke", [1], tmp_path))
    assert out["state"] == "Complete", out["error"]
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
    rec = Recorder(tmp_path)
    acts = [s["action"] for s in rec.steps(out["run_id"]) if s["status"] == "done"]
    for a in ("coat", "soft_bake", "scribe", "wet_process", "inspect", "dispense", "place_parts", "cure",
              "probe_test"):
        assert a in acts
    scribe = next(json.loads(s["result_json"]) for s in rec.steps(out["run_id"]) if s["action"] == "scribe")
    assert scribe["tiles"] == 16 and scribe["max_tile_offset_um"] < 10      # SW-ORC-R09 offsets applied
    rec.close()
