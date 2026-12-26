# Recipe versions on /plan and /runs, and YAML sequence uploads (MCORE-261, SW-UI recipe builder; PM-approved
# 2026-12-25). A recipe saved from the builder goes to POST /recipes under a new version; /plan {recipe, version}
# must plan exactly that upload, and every plan and run answer names the recipe it resolved. Without a version /plan
# behaves as before: the built-in recipe.
import io
import json
from pathlib import Path

import jsonschema
import pytest
from fastapi.testclient import TestClient

import mcore_orc.api as api_mod
import mcore_orc.recipes_lib as rl
from mcore_orc.api import create_app
from mcore_orc.auth import Auth, hash_password

from .conftest import sim_cell

USERS = {"op": {"role": "operator", "hash": hash_password("pw-op")},
         "view": {"role": "viewer", "hash": hash_password("pw-view")}}

BUILTIN = "name: cheap\nversion: 1.0.0\ntitle: built-in\nflow:\n  - {id: w, action: wait, args: {s: 2}}\n"
UPLOAD = "name: cheap\nversion: 1.0.1\ntitle: from the builder\nflow:\n  - {id: w, action: wait, args: {s: 3}}\n"


@pytest.fixture()
def client(twin, tmp_path, monkeypatch):
    rdir = tmp_path / "builtin"
    rdir.mkdir()
    (rdir / "cheap.yaml").write_text(BUILTIN)
    monkeypatch.setattr(api_mod, "RECIPES", rdir)
    monkeypatch.setattr(rl, "RECIPES", rdir)
    app = create_app(lambda: sim_cell(twin), tmp_path / "data", auth=Auth(dict(USERS)))
    with TestClient(app) as c:
        r = c.post("/api/v1/auth/login", json={"username": "op", "password": "pw-op"})
        c.headers["Authorization"] = f"Bearer {r.json()['token']}"
        yield c


def upload(c, text: str, name="r.yaml"):
    return c.post("/api/v1/recipes", files={"file": (name, io.BytesIO(text.encode()), "application/yaml")})


def plan(c, **body):
    return c.post("/api/v1/plan", json={"cassette_slots": [1], "wafer_d_mm": 100.0, **body})


def schema(name: str) -> dict:
    return json.loads((Path(rl.SCHEMAS) / f"{name}.schema.json").read_text())


def test_plan_without_version_is_the_builtin_and_says_so(client):
    assert upload(client, UPLOAD).status_code == 200
    d = plan(client, recipe="cheap").json()
    assert d["est_total_s"] == 2                       # the built-in, as before MCORE-261
    assert d["recipe"]["version"] == "1.0.0" and d["recipe"]["source"] == "built-in"
    jsonschema.validate(d, schema("plan-result"))


def test_plan_with_version_plans_the_upload(client):
    assert upload(client, UPLOAD).status_code == 200
    d = plan(client, recipe="cheap", version="1.0.1").json()
    assert d["ok"] and d["est_total_s"] == 3            # the upload, not the built-in of the same name
    assert d["recipe"] == {"name": "cheap", "version": "1.0.1", "source": "upload",
                           "sha256": client.get("/api/v1/recipes/cheap?version=1.0.1").json()["sha256"]}
    jsonschema.validate(d, schema("plan-result"))
    jsonschema.validate({"recipe": "cheap", "version": "1.0.1", "cassette_slots": [1]}, schema("plan-request"))
    d = plan(client, recipe="cheap", version="1.0.0").json()    # the built-in's own version resolves to it
    assert d["est_total_s"] == 2 and d["recipe"]["source"] == "built-in"


def test_unknown_version_is_refused_with_the_versions_the_cell_has(client):
    upload(client, UPLOAD)
    r = plan(client, recipe="cheap", version="9.9.9")
    assert r.status_code == 404
    assert "no version 9.9.9" in r.json()["detail"] and "1.0.0, 1.0.1" in r.json()["detail"]
    r = plan(client, recipe="nope", version="1.0.0")
    assert r.status_code == 404 and "unknown recipe nope" in r.json()["detail"]
    up_only = "name: mine\nversion: 2.0.0\nflow:\n  - {action: wait, args: {s: 1}}\n"
    upload(client, up_only)
    r = plan(client, recipe="mine")                       # an upload has no built-in to fall back to
    assert r.status_code == 404 and "versions on this cell: 2.0.0" in r.json()["detail"]
    assert plan(client, recipe="mine", version="2.0.0").json()["recipe"]["source"] == "upload"


def test_upload_cannot_shadow_a_builtin_version(client):
    shadowing = BUILTIN.replace("s: 2", "s: 99")
    r = upload(client, shadowing)
    assert r.status_code == 409 and "new version" in r.json()["detail"]
    assert upload(client, BUILTIN).status_code == 200    # the same text is harmless
    assert plan(client, recipe="cheap", version="1.0.0").json()["est_total_s"] == 2


def test_upload_is_still_schema_checked(client):
    bad = UPLOAD.replace("s: 3", "s: -1")
    r = upload(client, bad)
    assert r.status_code == 422 and r.json()["detail"]["errors"][0]["path"].startswith("flow[0].args")
    r = upload(client, "name: cheap\nversion: 1.0.2\nflow: []\n")
    assert r.status_code == 422


def test_run_answer_and_record_name_the_resolved_recipe(client):
    upload(client, UPLOAD)
    assert client.post("/api/v1/control/acquire", json={}).json()["granted"]
    client.post("/api/v1/command", json={"command": "Reset"})
    plan(client, recipe="cheap", version="1.0.1")
    r = client.post("/api/v1/runs", json={"recipe": "cheap", "version": "1.0.1", "cassette_slots": [1],
                                          "wafer_d_mm": 100.0})
    assert r.status_code == 200, r.text
    assert r.json()["recipe"]["version"] == "1.0.1" and r.json()["recipe"]["source"] == "upload"
    rec = client.get(f"/api/v1/runs/{r.json()['run_id']}").json()["run"]
    assert rec["recipe"] == "cheap" and rec["version"] == "1.0.1" and rec["recipe_sha256"] == r.json()["recipe"]["sha256"]


def test_yaml_sequence_upload(client):
    f = {"file": ("seq.yaml", io.BytesIO(b"name: s\nsteps:\n  - {action: wait, args: {s: 1}}\n  - {action: park}\n"),
                  "application/yaml")}
    r = client.post("/api/v1/sequences/upload", files=f)
    assert r.status_code == 200, r.text
    assert r.json()["kind"] == "json" and [s["action"] for s in r.json()["steps"]] == ["wait", "park"]
    g = b"nodes:\n  - {id: s, type: start}\n  - {id: a, data: {action: park}}\nedges:\n  - {source: s, target: a}\n"
    r = client.post("/api/v1/sequences/upload", files={"file": ("g.yml", io.BytesIO(g), "application/yaml")})
    assert r.json()["kind"] == "graph"
    r = client.post("/api/v1/sequences/upload", files={"file": ("bad.yaml", io.BytesIO(b"steps: [\n"), "application/yaml")})
    assert r.status_code == 422 and r.json()["detail"]["errors"][0]["reason"].startswith("YAML")
    r = client.post("/api/v1/sequences/upload", files={"file": ("tv1.yaml", io.BytesIO(UPLOAD.encode()), "application/yaml")})
    assert r.status_code == 422 and "POST /recipes" in r.json()["detail"]["errors"][0]["reason"]


def test_tv1_saved_under_a_new_version_schedules_exactly_like_the_builtin():
    """What the SW-UI builder saves for TV-1 (the same data re-emitted, version bumped; comments dropped) gives the
    identical step list for slot 1 and slots 1-2, so the plan and the run are the built-in's (MCORE-261 condition 6;
    the full runs are in docs/software/recipe-builder.md)."""
    from mcore_orc.model import CellModel
    from mcore_orc.recipes_lib import load_recipe, parse_recipe, schedule

    class _Cell:
        def __init__(self):
            self.model = CellModel.default()
            self.model.tools["fork"].location = "FLANGE"

    import yaml
    b = load_recipe("tv1")
    up = parse_recipe(yaml.safe_dump(dict(b.data, version="0.2.1"), sort_keys=False))
    assert up.version == "0.2.1" and up.sha256 != b.sha256
    assert {k: v for k, v in up.data.items() if k != "version"} == {k: v for k, v in b.data.items() if k != "version"}
    for slots in ([1], [1, 2]):
        assert schedule(up, slots, _Cell()) == schedule(b, slots, _Cell())


BAD_NAMES = ["../x", "..%2Fx", "a/b", "tv1/../../etc", "x" * 61, "TV1", ".hidden"]
BAD_VERSIONS = ["../x", "1.0", "1.0.0/../../x", "1.0.0;rm", "v1.0.0", "1" * 21]


@pytest.mark.parametrize("name", BAD_NAMES)
def test_path_like_recipe_names_are_refused_before_any_file_lookup(client, name):
    assert client.post("/api/v1/control/acquire", json={}).json()["granted"]   # /runs: the lock, then the body
    assert plan(client, recipe=name).status_code == 422
    assert client.post("/api/v1/runs", json={"recipe": name, "cassette_slots": [1], "wafer_d_mm": 100.0}).status_code == 422
    r = client.get(f"/api/v1/recipes/{name}")
    assert r.status_code in (404, 422)   # a "/" (or "%2F") in the URL never matches the route; anything else is 422
    if "/" not in name and "%2F" not in name:
        assert r.status_code == 422


@pytest.mark.parametrize("version", BAD_VERSIONS)
def test_path_like_versions_are_refused_before_any_file_lookup(client, version):
    assert client.post("/api/v1/control/acquire", json={}).json()["granted"]
    assert plan(client, recipe="cheap", version=version).status_code == 422
    assert client.post("/api/v1/runs", json={"recipe": "cheap", "version": version, "cassette_slots": [1],
                                             "wafer_d_mm": 100.0}).status_code == 422
    assert client.get("/api/v1/recipes/cheap", params={"version": version}).status_code == 422


def test_request_models_and_published_schemas_agree_on_recipe_name_and_version():
    """PlanBody / RunBody enforce what plan-request / run-request publish, and both follow the recipe schema."""
    from mcore_orc.api import PlanBody, RunBody

    rec = schema("recipe")["properties"]

    def string_rule(model_schema: dict, field: str) -> dict:
        prop = model_schema["properties"][field]
        s = next(x for x in prop.get("anyOf", [prop]) if x.get("type") == "string")
        return {"pattern": s.get("pattern"), "maxLength": s.get("maxLength")}

    for model, doc in ((PlanBody, "plan-request"), (RunBody, "run-request")):
        published = schema(doc)["properties"]
        ms = model.model_json_schema()
        for field in ("recipe", "version"):
            assert string_rule(ms, field) == {"pattern": published[field]["pattern"],
                                              "maxLength": published[field]["maxLength"]}, (doc, field)
        assert published["recipe"]["pattern"] == rec["name"]["pattern"]
        assert published["version"]["pattern"] == rec["version"]["pattern"]
