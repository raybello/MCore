# FW-IO-R01, R09, R21, R22: ICD-06 §6.3 framing and the resource tree, through the simulator.
# Plane: MCORE-53 (FW-IO).
import json

import pytest

from mcore_iob_sim import IobError


def test_hello_identity(iob):
    h = iob.hello()
    assert h["device"] == "iob" and h["schema"] == 1 and h["serial"] and h["fw"]


def test_every_request_answered_exactly_once(iob):
    ids = [iob.send({"op": "ping"}) for _ in range(20)] + [iob.send({"op": "get", "path": "nope"})]
    replies = [iob.wait(i) for i in ids]
    assert [r["id"] for r in replies] == ids
    assert replies[-1]["err"]["code"] == "E_PATH"


@pytest.mark.parametrize("line,code", [
    ("not json", "E_BADREQ"),
    ('{"op":"ping"}', "E_BADREQ"),            # no id
    ('{"id":"x","op":"ping"}', "E_BADREQ"),   # non-integer id
    ('{"id":7}', "E_BADREQ"),                 # no op
    ('{"id":8,"op":"dance"}', "E_BADREQ"),
])
def test_bad_requests(iob, line, code):
    iob.proc.stdin.write(line + "\n")
    iob.proc.stdin.flush()
    m = iob._read()
    assert m["ok"] is False and m["err"]["code"] == code


def test_line_longer_than_1024_bytes_refused(iob):
    iob.proc.stdin.write('{"id":9,"op":"ping","pad":"' + "x" * 1100 + '"}\n')
    iob.proc.stdin.flush()
    m = iob._read()
    assert m["err"]["code"] == "E_BADREQ" and m["id"] is None


def test_get_resource_tree(iob):
    assert iob.get("heater/1/state")["state"] == "off"
    assert iob.get("heater/0/state")["state"] == "spare"
    assert iob.get("spin/0/state")["state"] == "idle"
    assert iob.get("wet/0/latch")["slv"] is True  # HB5 power-up SET
    assert iob.get("wet/0/drain") == "none"
    assert iob.get("spin/0/lid") == "closed"
    assert iob.get("heater/1/lid") in ("open", "opening", "unknown")  # CUR lid: de-energised = OPEN
    assert iob.get("ain/3/kpa") == pytest.approx(-70.0, abs=0.1)
    assert iob.get("din/wio_carrier_seated") is True
    assert iob.get("din/rck_present_1") is False
    assert iob.get("din/cts_waste_full") is False          # census ICD alias
    assert iob.get("safety/state") == "ok"
    assert iob.get("safety/inputs")["inputs"]["fault_arm"] == "not_wired"
    assert iob.get("ffu/speed")["on"] is False
    assert iob.get("dock/state")["state"] == "EMPTY"
    assert iob.get("atc/state")["moving"] is False
    assert iob.get("env/T1/temp_c") == pytest.approx(22.0)
    assert iob.get("wet/0/rpm") == 0
    for bad in ("heater/3/temp_c", "spin/2/rpm", "ain/10/kpa", "din/V1_prs_chuck", "valve/12/on", "x/y"):
        with pytest.raises(IobError) as e:
            iob.get(bad)
        assert e.value.code == "E_PATH"


def test_set_validation(iob):
    with pytest.raises(IobError) as e:
        iob.set("heater/1/setpoint_c", "hot")
    assert e.value.code == "E_BADREQ"
    with pytest.raises(IobError) as e:
        iob.set("led/scope/current_a", 1.5)
    assert e.value.code == "E_RANGE"
    with pytest.raises(IobError) as e:
        iob.set("spin/0/ramp_rpm_s", 5000)
    assert e.value.code == "E_RANGE"
    with pytest.raises(IobError) as e:
        iob.set("valve/22/on", True)  # the shutter goes through wet/shutter
    assert e.value.code == "E_PATH"
    with pytest.raises(IobError) as e:
        iob.set("heater/1/temp_c", 3)
    assert e.value.code == "E_PATH"


def test_streams_and_stop(iob):
    assert iob.request("stream", "spin/0/rpm", rate_hz=10) == pytest.approx(10)
    iob.events.clear()
    iob.advance(1.0)
    ev = [e for e in iob.events if e["evt"] == "stream" and e["path"] == "spin/0/rpm"]
    assert 9 <= len(ev) <= 11 and all("t_ms" in e for e in ev)
    assert iob.request("stop", "spin/0/rpm") is True
    iob.events.clear()
    iob.advance(0.5)
    assert not [e for e in iob.events if e["evt"] == "stream"]
    with pytest.raises(IobError):
        iob.request("stream", "spin/0/rpm", rate_hz=1000)
    with pytest.raises(IobError):
        iob.request("stop", "spin/0/rpm")
    for k in range(16):
        iob.request("stream", f"ain/{k % 9 + 1}/kpa" if k < 9 else f"din/{['door_L','door_R','door_wet','leak_1','leak_2','airflow','estop_front'][k - 9]}", rate_hz=1)
    with pytest.raises(IobError) as e:
        iob.request("stream", "heater/1/temp_c", rate_hz=1)
    assert e.value.code == "E_BUSY"


def test_stream_rate_cap(iob):
    for k in range(4):
        iob.request("stream", f"ain/{k + 1}/kpa", rate_hz=100)
    with pytest.raises(IobError) as e:
        iob.request("stream", "ain/5/kpa", rate_hz=1)
    assert e.value.code == "E_BUSY"
    iob.request("stream", "ain/1/kpa", rate_hz=50)   # re-rating an existing stream counts it once
    iob.request("stream", "ain/5/kpa", rate_hz=1)


def test_safety_event_on_input_change(iob):
    iob.events.clear()
    iob.force("arm_stop", False)
    iob.sim("advance", s=0.002)
    ev = [e for e in iob.events if e["evt"] == "safety"]
    assert ev and ev[-1]["inputs"]["arm_stop"] is False   # within 2 ms (R17: <= 20 ms)
    iob.force("main_ok", False)
    iob.sim("advance", s=0.002)
    assert iob.get("safety/state") == "tripped"
    assert [e for e in iob.events if e["evt"] == "safety"][-1]["state"] == "tripped"


def test_fault_list_and_clear(iob):
    assert iob.faults() == []
    iob.force("heat_ok", False)
    iob.advance(0.01)
    assert any(f["code"] == "E_SAFETY" for f in iob.faults())
    iob.release("heat_ok")
    iob.advance(0.5)
    assert not any(f["code"] == "E_SAFETY" for f in iob.faults())  # not latched: gone with its cause
    with pytest.raises(IobError):
        iob.request("fault", "bogus")


def test_sim_op_errors(iob):
    for path, args in [("advance", {"s": -1}), ("input", {"name": "nope", "value": True}), ("release", {}),
                       ("param", {"name": "nope", "value": 1}), ("teleport", {})]:
        with pytest.raises(IobError):
            iob.sim(path, **args)
    with pytest.raises(IobError):
        iob.request("sim")
    assert iob.state()["wd_ok"] is True


def test_replies_are_json_lines_under_1024_bytes(iob):
    v = iob.get("safety/inputs")
    assert len(json.dumps(v)) < 1024
