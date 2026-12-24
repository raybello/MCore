# API for SW-UI and scripts (SW-ORC-R06, R29-R32, R35, R36): auth, control lock, schemas, compile, plan, runs,
# live state stream rate, events, twin scene.
import io
import time

import pytest
from fastapi.testclient import TestClient
from starlette.websockets import WebSocketDisconnect

from mcore_orc.api import create_app
from mcore_orc.auth import Auth, hash_password, verify_password

from .conftest import sim_cell

USERS = {"op": {"role": "operator", "hash": hash_password("pw-op")},
         "eng": {"role": "engineer", "hash": hash_password("pw-eng")},
         "view": {"role": "viewer", "hash": hash_password("pw-view")}}


@pytest.fixture(scope="module")
def client(twin, tmp_path_factory):
    app = create_app(lambda: sim_cell(twin), tmp_path_factory.mktemp("data"), auth=Auth(dict(USERS)))
    with TestClient(app) as c:
        yield c


def login(c, user, pw):
    r = c.post("/api/v1/auth/login", json={"username": user, "password": pw})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['token']}"}, r.json()["token"]


def test_password_hashing():
    h = hash_password("x")
    assert verify_password("x", h) and not verify_password("y", h) and not verify_password("x", "bad")


def test_auth_required_and_roles(client):
    assert client.get("/api/v1/health").json()["ok"]
    assert client.get("/api/v1/status").status_code == 401
    assert client.post("/api/v1/auth/login", json={"username": "op", "password": "no"}).status_code == 401
    hv, _ = login(client, "view", "pw-view")
    st = client.get("/api/v1/status", headers=hv).json()
    assert st["packml"]["state"] == "Stopped" and st["simulated"] and st["safety"]["state"] == "ok"
    assert client.post("/api/v1/control/acquire", json={}, headers=hv).status_code == 403   # viewers never control
    assert client.get("/api/v1/openapi.json").status_code == 200


def test_control_lock_takeover(client):
    h1, _ = login(client, "op", "pw-op")
    h2, _ = login(client, "op", "pw-op")
    he, _ = login(client, "eng", "pw-eng")
    assert client.post("/api/v1/control/acquire", json={}, headers=h1).json()["granted"]
    r = client.post("/api/v1/control/acquire", json={}, headers=h2).json()
    assert not r["granted"] and r["pending"]
    assert client.get("/api/v1/control", headers=h1).json()["pending_request_by"] == "op"
    assert client.post("/api/v1/command", json={"command": "Reset"}, headers=h2).status_code == 403  # no lock
    assert client.post("/api/v1/control/respond", json={"allow": True}, headers=h1).json()["ok"]
    assert client.get("/api/v1/control", headers=h2).json()["you"]
    r = client.post("/api/v1/control/acquire", json={"force": True}, headers=h1).json()
    assert not r["granted"]                                                   # operators cannot force
    assert client.post("/api/v1/control/acquire", json={"force": True}, headers=he).json()["forced"]
    client.post("/api/v1/control/release", headers=he)
    assert client.get("/api/v1/control", headers=he).json()["holder"] is None


def test_schemas_actions_compile_upload(client):
    h, _ = login(client, "view", "pw-view")
    names = client.get("/api/v1/schemas", headers=h).json()["schemas"]
    assert {"recipe", "sequence", "graph"} <= set(names)
    assert client.get("/api/v1/schemas/recipe", headers=h).json()["title"].startswith("MCore recipe")
    assert client.get("/api/v1/schemas/none", headers=h).status_code == 404
    acts = {a["name"] for a in client.get("/api/v1/actions", headers=h).json()["actions"]}
    assert {"transfer", "dock_tool", "scribe", "move_joints"} <= acts
    r = client.post("/api/v1/sequences/compile", json={"kind": "script", "source": "park\nwait s=1"}, headers=h)
    assert [s["action"] for s in r.json()["steps"]] == ["park", "wait"]
    r = client.post("/api/v1/sequences/compile", json={"kind": "json", "source": {"steps": [{"action": "lid",
                    "args": {"station": "X", "position": "open"}}]}}, headers=h)
    assert r.status_code == 422 and r.json()["detail"]["errors"][0]["path"] == "steps[0].args.station"
    f = {"file": ("seq.msl", io.BytesIO(b"park\n"), "text/plain")}
    assert client.post("/api/v1/sequences/upload", files=f, headers=h).json()["kind"] == "script"
    f = {"file": ("evil.exe", io.BytesIO(b"MZ"), "application/octet-stream")}
    assert client.post("/api/v1/sequences/upload", files=f, headers=h).status_code == 422
    f = {"file": ("g.json", io.BytesIO(b'{"nodes":[{"id":"s","type":"start"},{"id":"a","data":{"action":"park"}}],'
                                       b'"edges":[{"source":"s","target":"a"}]}'), "application/json")}
    assert client.post("/api/v1/sequences/upload", files=f, headers=h).json()["kind"] == "graph"
    f = {"file": ("bad.json", io.BytesIO(b"{oops"), "application/json")}
    assert client.post("/api/v1/sequences/upload", files=f, headers=h).status_code == 422


def test_recipes_and_plan(client):
    h, _ = login(client, "op", "pw-op")
    rs = {r["name"] for r in client.get("/api/v1/recipes", headers=h).json()["recipes"]}
    assert "tv1" in rs
    assert client.get("/api/v1/recipes/tv1", headers=h).json()["version"] == "0.2.0"
    assert client.get("/api/v1/recipes/nope", headers=h).status_code == 404
    text = b"name: mine\nversion: 1.0.0\nflow:\n  - {action: wait, args: {s: 1}}\n"
    r = client.post("/api/v1/recipes", files={"file": ("mine.yaml", io.BytesIO(text), "application/yaml")},
                    headers=h)
    assert r.json()["name"] == "mine"
    assert client.get("/api/v1/recipes/mine?version=1.0.0", headers=h).json()["sha256"]
    r = client.post("/api/v1/recipes", files={"file": ("x.yaml", io.BytesIO(b"name: Bad\n"), "application/yaml")},
                    headers=h)
    assert r.status_code == 422
    d = client.post("/api/v1/plan", json={"steps": [{"action": "move_joints", "args": {"q_deg": [0, -75, -10,
                    70, 0, 0]}}]}, headers=h).json()
    assert d["status"] == "red" and d["steps"][0]["errors"]           # not allowed in Production: highlighted
    d = client.post("/api/v1/plan", json={"steps": [{"action": "wait", "args": {"s": 2}}]}, headers=h).json()
    assert d["ok"] and d["est_total_s"] == 2


def test_runs_modes_manual_and_ws(client):
    h, tok = login(client, "op", "pw-op")
    assert client.post("/api/v1/control/acquire", json={"force": False}, headers=h).json()["granted"]
    r = client.post("/api/v1/runs", json={"recipe": "e2e-smoke", "cassette_slots": [1]}, headers=h)
    assert r.status_code == 422 and r.json()["detail"]["errors"][0]["path"] == "wafer_d_mm"  # SW-ORC-R15
    r = client.post("/api/v1/mode", json={"mode": "Maintenance"}, headers=h)
    assert r.status_code == 409                                        # no key switch: no development mode
    assert client.post("/api/v1/mode", json={"mode": "Manual"}, headers=h).json()["mode"] == "Manual"
    r = client.post("/api/v1/manual/action", json={"action": "set_io", "args": {"path": "env/light",
                    "value": True}}, headers=h)
    assert r.status_code == 200, r.text
    rid = r.json()["run_id"]
    for _ in range(100):
        if client.get(f"/api/v1/runs/{rid}", headers=h).json()["run"]["state"] == "Stopped":
            break
        time.sleep(0.05)
    assert client.get(f"/api/v1/runs/{rid}", headers=h).json()["steps"][0]["status"] == "done"
    assert "<h1>Run" in client.get(f"/api/v1/runs/{rid}/report", headers=h).text
    assert client.get("/api/v1/runs", headers=h).json()["runs"]
    assert client.post("/api/v1/command", json={"command": "Bogus"}, headers=h).status_code == 422
    with client.websocket_connect(f"/api/v1/ws/state?token={tok}&hz=60") as ws:
        t0 = time.monotonic()
        msgs = [ws.receive_json() for _ in range(30)]
        dt = time.monotonic() - t0
    assert msgs[0]["type"] == "state" and "joints_deg" in msgs[0]["data"]["arm"]
    assert msgs[-1]["data"]["seq"] == msgs[0]["data"]["seq"] + 29
    assert 30 / dt > 25                                                # SW-ORC-R30: 30-60 Hz
    with client.websocket_connect(f"/api/v1/ws?token={tok}") as ws:
        client.post("/api/v1/control/acquire", json={}, headers=h)
        assert ws.receive_json()["type"] in ("control", "packml", "step", "process", "alarm", "wafer", "safe_state")
    with pytest.raises(WebSocketDisconnect), client.websocket_connect("/api/v1/ws/state?token=bad") as ws:
        ws.receive_json()


def test_stations_twin_cameras_alarms(client):
    h, _ = login(client, "eng", "pw-eng")
    st = client.get("/api/v1/stations", headers=h).json()
    assert st["tools"]["fork"] == "FLANGE"
    assert client.get("/api/v1/stations/CUR-HOT", headers=h).json()["id"] == "CUR-HOT"
    assert client.get("/api/v1/stations/NOPE", headers=h).status_code == 404
    sc = client.get("/api/v1/twin/scene", headers=h).json()
    cts = next(u for u in sc["units"] if u["id"] == "CTS-SPN")
    assert cts["glb"].endswith("CTS-SPN.glb") and len(cts["matrix"]) == 4
    assert client.get(cts["glb"], headers=h).content[:4] == b"glTF"
    assert client.get("/api/v1/twin/assets/NOPE.glb", headers=h).status_code == 404
    assert client.get("/api/v1/cameras/cam-scope/frame", headers=h).content[:4] == b"\x89PNG"
    assert client.get("/api/v1/cameras/x/frame", headers=h).status_code == 404
    assert "alarms" in client.get("/api/v1/alarms", headers=h).json()
    assert client.post("/api/v1/alarms/ack", headers=h).json()["ok"]
    client.post("/api/v1/control/acquire", json={"force": True}, headers=h)
    assert client.post("/api/v1/sim/speed?speed=5", headers=h).json()["speed"] == 5
    client.post("/api/v1/sim/speed?speed=1e9", headers=h)
    client.post("/api/v1/auth/logout", headers=h)
    assert client.get("/api/v1/status", headers=h).status_code == 401


def test_timings_performance_and_trajectory(client):
    """MCORE-261: GET /timings; an unknown or unavailable timing is refused with the valid names (never replaced by
    classic); a run's performance read-out and its recorded trajectory, both matching their schemas."""
    import json as _json

    import jsonschema

    from mcore_orc.recipes_lib import SCHEMAS
    h, _ = login(client, "op", "pw-op")
    t = client.get("/api/v1/timings", headers=h).json()
    jsonschema.validate(t, _json.loads((SCHEMAS / "timings.schema.json").read_text()))
    assert t["default"] == "classic" and [x["name"] for x in t["timings"] if x["available"]] == ["classic"]
    for bad in ("warp", "rl-policy"):
        r = client.post("/api/v1/plan", json={"steps": [{"action": "wait", "args": {"s": 1}}], "timing": bad}, headers=h)
        assert r.status_code == 400 and r.json()["detail"]["valid"] == ["classic"]
        assert r.json()["detail"]["errors"][0]["path"] == "timing"
    d = client.post("/api/v1/plan", json={"steps": [{"action": "wait", "args": {"s": 1}}], "timing": "classic"},
                    headers=h).json()
    assert d["timing"] == "classic" and d["summary"]["slip"] is None
    assert client.post("/api/v1/control/acquire", json={"force": False}, headers=h).json()["granted"]
    client.post("/api/v1/mode", json={"mode": "Manual"}, headers=h)
    r = client.post("/api/v1/runs", json={"steps": [{"action": "wait", "args": {"s": 1}}], "timing": "warp"}, headers=h)
    assert r.status_code == 400
    r = client.post("/api/v1/runs", json={"steps": [{"action": "wait", "args": {"s": 1}}], "timing": "classic"},
                    headers=h)
    assert r.status_code == 200, r.text
    rid = r.json()["run_id"]
    for _ in range(200):
        if client.get(f"/api/v1/runs/{rid}", headers=h).json()["run"]["state"] in ("Stopped", "Complete"):
            break
        time.sleep(0.05)
    p = client.get(f"/api/v1/runs/{rid}/performance", headers=h).json()
    jsonschema.validate(p, _json.loads((SCHEMAS / "performance.schema.json").read_text()))
    assert p["timing"] == "classic" and p["cycle_s"] == pytest.approx(1.0, abs=0.1)
    tr = client.get(f"/api/v1/runs/{rid}/trajectory?max_frames=2", headers=h).json()
    jsonschema.validate(tr, _json.loads((SCHEMAS / "trajectory.schema.json").read_text()))
    assert tr["frames_total"] >= 2 and len(tr["frames"]) == 2 and "link2" in tr["frames"][0]["arm"]["bodies"]
    assert client.get("/api/v1/runs/nope/performance", headers=h).status_code == 404
    assert client.get("/api/v1/runs/nope/trajectory", headers=h).status_code == 404
    client.post("/api/v1/control/release", headers=h)
