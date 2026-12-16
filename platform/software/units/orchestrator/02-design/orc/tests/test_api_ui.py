# What the SW-UI app (Plane: MCORE-57) reads besides design §10: the twin's own bodies for the 3D view (GET /twin/arm,
# /twin/mesh/{UNIT}.glb, scene.seats, scene.articulations_resolved), the per-body poses in every /ws/state frame, and
# the web build served at / (SW-UI-R03, R05, R08). Display only: nothing here changes a check.
import numpy as np
import pytest
from fastapi.testclient import TestClient

from mcore_orc import kinematics as K
from mcore_orc.api import create_app
from mcore_orc.auth import Auth
from mcore_orc.twin import export

from .conftest import sim_cell
from .test_api import USERS, login


@pytest.fixture(scope="module")
def ui_client(twin, tmp_path_factory):
    ui = tmp_path_factory.mktemp("ui")
    (ui / "index.html").write_text("<!doctype html><title>MCore</title>")
    app = create_app(lambda: sim_cell(twin), tmp_path_factory.mktemp("data"), auth=Auth(dict(USERS)), ui_dir=ui)
    with TestClient(app) as c:
        yield c


def test_arm_model_and_poses_match_the_twin(ui_client, twin):
    h, tok = login(ui_client, "view", "pw-view")
    arm = ui_client.get("/api/v1/twin/arm", headers=h).json()
    names = set(arm["bodies"])
    assert {"link1", "link6", "tool-fork", "fork-tines", "fork-neck", "wafer"} <= names
    for b in arm["bodies"].values():
        assert len(b["vertices"]) % 3 == 0 and len(b["faces"]) % 3 == 0 and max(b["faces"]) < len(b["vertices"]) // 3
    assert len(arm["joints"]) == 6 and arm["park_deg"] == list(K.PARK_DEG)
    with ui_client.websocket_connect(f"/api/v1/ws/state?token={tok}") as ws:
        bodies = ws.receive_json()["data"]["arm"]["bodies"]
    placed = {b.name: m for b, m in twin.placed_moving(list(K.PARK_DEG), "fork", False)}
    assert set(bodies) == set(placed)
    assert np.allclose(np.array(bodies["link4"]).reshape(4, 4), placed["link4"], atol=1e-2)


def test_unit_meshes_seats_and_articulations(ui_client, twin):
    h, _ = login(ui_client, "view", "pw-view")
    sc = ui_client.get("/api/v1/twin/scene", headers=h).json()
    prs = next(u for u in sc["units"] if u["id"] == "PRS-MFR")
    assert prs["glb"] is None and prs["mesh"] == "/api/v1/twin/mesh/PRS-MFR.glb"   # STEP-cache unit gets a mesh
    assert ui_client.get(prs["mesh"], headers=h).content[:4] == b"glTF"
    assert ui_client.get("/api/v1/twin/mesh/NOPE.glb", headers=h).status_code == 404
    assert {"WIO-CAS:1", "WIO-CAS:5", "WIO-PAL", "CTS-SPN", "CUR-HOT", "WET-BNC", "PRS-CHK"} <= set(sc["seats"])
    assert sc["seats"]["CTS-SPN"]["xyz"][:2] == [535.0, 728.0]
    art = sc["articulations_resolved"]
    assert art["CTS-SPN.lid"]["translate"] == [0.0, 0.0, 55.0] and art["CTS-SPN.lid"]["parts"]
    assert art["CUR-HOT.lid"]["rotate_y_deg"] == -85.0 and len(art["CUR-HOT.lid"]["pivot"]) == 3


def test_web_build_served_at_root(ui_client):
    assert "MCore" in ui_client.get("/").text
    assert ui_client.get("/api/v1/health").json()["ok"]      # API routes still win over the static mount


def test_glb_export_roundtrip(twin):
    import io

    import trimesh
    data = export.unit_glb(twin.geo, "CTS-SPN")
    sc = trimesh.load(io.BytesIO(data), file_type="glb", force="scene")
    names = set(sc.graph.nodes_geometry)
    assert names == {p.name for p in twin.geo.parts if p.unit == "CTS-SPN"}
    assert export.unit_glb(twin.geo, "NOPE") is None


def test_display_geometry_materials_and_tool_mounts(ui_client, twin):
    import io

    import trimesh
    h, _ = login(ui_client, "view", "pw-view")
    sc = ui_client.get("/api/v1/twin/scene", headers=h).json()
    mounts = sc["tool_mounts"]
    assert set(mounts) == {"fork", "scribe", "probe", "dispense", "nozzle"}
    m = np.array(mounts["probe"]["flange_at_park"]).reshape(4, 4)
    assert np.allclose(m[:3, :3] @ m[:3, :3].T, np.eye(3), atol=1e-3)            # a rigid pose
    assert abs(m[0, 3] - 290) < 60 and abs(m[1, 3] - 310) < 60                    # above rack slot 2 (ARM-RCK)
    # the view shows every part of the unit's current export (display geometry, no simulation exclusions)
    shown = {p.name for p in export.display_geometry().parts if p.unit == "ARM-RCK"}
    data = ui_client.get("/api/v1/twin/mesh/ARM-RCK.glb", headers=h).content
    names = set(trimesh.load(io.BytesIO(data), file_type="glb", force="scene").graph.nodes_geometry)
    assert shown and shown == names and {p.name for p in twin.geo.parts if p.unit == "ARM-RCK"} <= names
    assert export.part_look("PRS-MFR", "granite top")["colour"] == "#232427"     # materials.yaml library: granite
    assert export.part_look("PRS-T2P", "PRS-T2P envelope")["opacity"] < 1

    rf = sc["rigid_followers"]
    assert [f["body"] for f in rf["follow"]] == ["link1", "link2", "link3", "link4", "link5", "link6", "flange"]
    assert rf["hidden"][0]["parts"] == ["ARM-ATC master (ref envelope)"]


def test_status_lists_the_named_simulation_exclusions(ui_client, strict_twin):
    h, _ = login(ui_client, "view", "pw-view")
    ex = ui_client.get("/api/v1/status", headers=h).json()["twin_exclusions"]
    from mcore_orc.cli import SIM_EXCLUSIONS
    assert sorted(e["name"] for e in ex) == sorted(SIM_EXCLUSIONS) and len(ex) == 4   # F10 closed by the park cradle
    assert all(e["simulation_only"] and e["reason"] and e["removed_when"] and e["finding"] for e in ex)
    from mcore_orc.twin import exclusions
    assert exclusions.describe(strict_twin) == []            # the default (real-cell) twin applies none
