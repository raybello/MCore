# Live Isaac Sim camera bridge (MCORE-270): frame hub, IsaacCamera, /ws/camera stream and /cameras/stats.
import socket
import time

import numpy as np
import pytest
from fastapi.testclient import TestClient

from mcore_orc.api import create_app
from mcore_orc.auth import Auth, hash_password
from mcore_orc.devices.isaac_camera import (
    FrameHub,
    IsaacCamera,
    encode_frame,
    isaac_cameras,
    parse_endpoint,
    read_frame,
)

from .conftest import sim_cell

USERS = {"op": {"role": "operator", "hash": hash_password("pw-op")}}


def _frame(role="cam-scope", fid=1, w=8, h=4, val=7):
    hdr = {"role": role, "frame_id": fid, "t_glass_ns": time.time_ns(), "w": w, "h": h, "encoding": "gray8"}
    return hdr, bytes([val]) * (w * h)


def _push(port: int, frames) -> None:
    with socket.create_connection(("127.0.0.1", port), timeout=2) as s:
        for hdr, px in frames:
            s.sendall(encode_frame(hdr, px))


def test_wire_roundtrip():
    a, b = socket.socketpair()
    with a, b:
        hdr, px = _frame(w=5, h=3, val=9)
        a.sendall(encode_frame(hdr, px))
        h2, p2 = read_frame(b)
    assert h2["w"] == 5 and h2["h"] == 3 and p2 == px


def test_wire_rejects_bad_frames():
    a, b = socket.socketpair()
    with a, b:
        a.sendall(encode_frame({"role": "cam-up", "frame_id": 1, "t_glass_ns": 0, "w": 2, "h": 2, "encoding": "rgb"},
                               b"\0" * 4))
        with pytest.raises(ValueError):
            read_frame(b)
    a, b = socket.socketpair()
    with a, b:
        a.close()
        with pytest.raises(ConnectionError):
            read_frame(b)


def test_hub_latest_wait_and_stats():
    hub = FrameHub(port=0).start()
    try:
        _push(hub.port, [_frame(fid=i, val=i) for i in range(1, 6)])
        cur = hub.wait_new("cam-scope", -1, timeout=2.0)
        deadline = time.monotonic() + 2.0
        while int(cur.header["frame_id"]) != 5 and time.monotonic() < deadline:
            cur = hub.wait_new("cam-scope", int(cur.header["frame_id"]), timeout=0.5) or cur
        assert int(cur.header["frame_id"]) == 5 and cur.pixels.shape == (4, 8) and int(cur.pixels[0, 0]) == 5
        assert "t_orc_ns" in cur.header
        assert hub.wait_new("cam-scope", 5, timeout=0.05) is None  # nothing newer
        assert hub.wait_new("cam-up", -1, timeout=0.05) is None
        s = hub.summary()["cam-scope"]
        assert s["frames"] == 5 and s["bridge_to_orc_ms_p50"] is not None
    finally:
        hub.close()


def test_isaac_camera_falls_back_until_frames_arrive():
    hub = FrameHub(port=0)  # not started: no frames
    cam = IsaacCamera("cam-up", hub)
    assert cam.latest() is None and cam.frame().shape == (240, 320)  # CameraSim fallback
    hub.put(*_frame("cam-up", 3, w=6, h=2, val=200))
    assert cam.frame().shape == (2, 6) and cam.png().startswith(b"\x89PNG")
    assert set(isaac_cameras(hub)) == {"cam-scope", "cam-up", "cam-spare"}


def test_rgb8_frames_and_colour_png():
    a, b = socket.socketpair()
    with a, b:
        hdr = {"role": "cam-spare", "frame_id": 2, "t_glass_ns": 0, "w": 4, "h": 2, "encoding": "rgb8"}
        a.sendall(encode_frame(hdr, bytes(range(24))))
        h2, p2 = read_frame(b)
    hub = FrameHub(port=0)
    hub.put(h2, p2)
    cam = IsaacCamera("cam-spare", hub)
    f = cam.frame()
    assert f.shape == (2, 4, 3) and f[0, 1].tolist() == [3, 4, 5]
    png = cam.png()
    assert png.startswith(b"\x89PNG") and png[25] == 2  # IHDR colour type 2 = RGB


def test_parse_endpoint():
    assert parse_endpoint("5571") == ("127.0.0.1", 5571)
    assert parse_endpoint("0.0.0.0:6000") == ("0.0.0.0", 6000)


@pytest.fixture(scope="module")
def hub():
    h = FrameHub(port=0).start()
    yield h
    h.close()


@pytest.fixture(scope="module")
def client(twin, hub, tmp_path_factory):
    app = create_app(lambda: sim_cell(twin, cameras=isaac_cameras(hub)), tmp_path_factory.mktemp("data"),
                     auth=Auth(dict(USERS)), camera_hub=hub)
    with TestClient(app) as c:
        yield c


def _token(c):
    r = c.post("/api/v1/auth/login", json={"username": "op", "password": "pw-op"})
    return r.json()["token"]


def test_ws_camera_streams_bridge_frames_with_timestamps(client, hub):
    tok = _token(client)
    with client.websocket_connect(f"/api/v1/ws/camera/cam-spare?token={tok}") as ws:
        _push(hub.port, [_frame("cam-spare", 41, w=16, h=9, val=128)])
        msg = ws.receive_bytes()
    n = int.from_bytes(msg[:4], "big")
    import json
    hdr = json.loads(msg[4:4 + n])
    px = np.frombuffer(msg[4 + n:], np.uint8).reshape(hdr["h"], hdr["w"])
    assert hdr["frame_id"] == 41 and px.shape == (9, 16) and int(px.mean()) == 128
    assert hdr["t_glass_ns"] <= hdr["t_orc_ns"] <= hdr["t_send_ns"]
    st = client.get("/api/v1/cameras/stats", headers={"Authorization": f"Bearer {tok}"}).json()
    assert st["source"] == "isaac" and st["roles"]["cam-spare"]["frames"] >= 1
    # the PNG endpoint serves the same live frame
    png = client.get("/api/v1/cameras/cam-spare/frame", headers={"Authorization": f"Bearer {tok}"})
    assert png.status_code == 200 and png.content.startswith(b"\x89PNG")


def test_ws_camera_auth_and_unknown_role(client):
    from starlette.websockets import WebSocketDisconnect
    with pytest.raises(WebSocketDisconnect), client.websocket_connect("/api/v1/ws/camera/cam-up?token=bad") as ws:
        ws.receive_bytes()
    tok = _token(client)
    with pytest.raises(WebSocketDisconnect), client.websocket_connect(f"/api/v1/ws/camera/cam-x?token={tok}") as ws:
        ws.receive_bytes()


def test_ws_camera_synthetic_without_bridge(twin, tmp_path):
    app = create_app(lambda: sim_cell(twin), tmp_path, auth=Auth(dict(USERS)))
    with TestClient(app) as c:
        tok = _token(c)
        with c.websocket_connect(f"/api/v1/ws/camera/cam-scope?token={tok}") as ws:
            msg = ws.receive_bytes()
        n = int.from_bytes(msg[:4], "big")
        import json
        hdr = json.loads(msg[4:4 + n])
        assert hdr["synthetic"] is True and hdr["w"] == 320 and len(msg) == 4 + n + 320 * 240
        assert c.get("/api/v1/cameras/stats", headers={"Authorization": f"Bearer {tok}"}).json()["source"] == \
            "synthetic"
