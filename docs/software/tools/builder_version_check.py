"""TV-1 saved from the recipe builder as a new version plans and runs exactly like the built-in (MCORE-261).

For each case (slot 1, slots 1-2), on a fresh simulated cell served in-process (the same app and cell as
`mcore-orc serve --sim`):

1. upload the builder's YAML export (`POST /recipes`, SW-ORC validates it);
2. dry run the built-in (`/plan {recipe}`) and the upload (`/plan {recipe, version}`): the plans must be identical
   step by step (id, action, status, start, estimate, tightest clearance) apart from the resolved recipe;
3. run the upload in Production at the maximum simulation speed and read `GET /runs/{id}/performance`.

    python docs/software/tools/builder_version_check.py .work/builder-tv1-0.2.1.yaml --out .work/builder-version.json

The YAML comes from the Playwright project `builder` (it writes `.work/builder-tv1-0.2.1.yaml`). Without the file the
script makes the same document from tv1.yaml (data re-emitted, version bumped). Needs the SW-ORC package importable.
"""
from __future__ import annotations

import argparse
import io
import json
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
ORC = ROOT / "platform/software/units/orchestrator/02-design/orc"
sys.path.insert(0, str(ORC))

CLOCK_END_S = {(1,): 4567.7, (1, 2): 7582.6}   # MCORE-261 slow-zone cap & departure settle, mcore-orc run (design 8.5)
IOB_SETTLE_S = 0.6


def strip(plan: dict) -> dict:
    return {"status": plan["status"], "est_total_s": plan["est_total_s"],
            "steps": [(s["id"], s["action"], s["status"], s.get("start_s"), s.get("est_s"),
                       ((s.get("perf") or {}).get("min_clearance") or {}).get("distance_mm")) for s in plan["steps"]]}


def case(yaml_text: str, version: str, slots: list[int]) -> dict:
    from fastapi.testclient import TestClient

    from mcore_orc.api import create_app
    from mcore_orc.auth import Auth, hash_password
    from mcore_orc.cli import _sim_cell

    data = Path(tempfile.mkdtemp(prefix="builder-check-", dir=ROOT / ".work"))
    app = create_app(lambda: _sim_cell(), data, auth=Auth({"op": {"role": "operator", "hash": hash_password("x")}}))
    with TestClient(app) as c:
        c.headers["Authorization"] = "Bearer " + c.post("/api/v1/auth/login", json={"username": "op", "password": "x"}).json()["token"]
        r = c.post("/api/v1/recipes", files={"file": ("tv1.yaml", io.BytesIO(yaml_text.encode()), "application/yaml")})
        assert r.status_code == 200, r.text
        body = {"recipe": "tv1", "cassette_slots": slots, "wafer_d_mm": 100.0, "timing": "classic"}
        t0 = time.time()
        builtin = c.post("/api/v1/plan", json=body).json()
        mine = c.post("/api/v1/plan", json={**body, "version": version}).json()
        plan_s = time.time() - t0
        assert builtin["recipe"]["source"] == "built-in", builtin.get("recipe")
        assert mine["recipe"]["version"] == version and mine["recipe"]["source"] == "upload", mine.get("recipe")
        same_plan = strip(builtin) == strip(mine)
        c.post("/api/v1/control/acquire", json={})
        c.post("/api/v1/command", json={"command": "Reset"})
        run = c.post("/api/v1/runs", json={**body, "version": version}).json()
        rid = run["run_id"]
        while True:
            st = c.get("/api/v1/status").json()["packml"]["state"]
            if st in ("Complete", "Stopped", "Aborted"):
                break
            time.sleep(2)
        perf = c.get(f"/api/v1/runs/{rid}/performance").json()
        rec = c.get(f"/api/v1/runs/{rid}").json()["run"]
    want = CLOCK_END_S[tuple(slots)] - IOB_SETTLE_S
    return {"slots": slots, "state": st, "run_recipe": run["recipe"], "record": {"recipe": rec["recipe"], "version": rec["version"]},
            "same_plan_as_builtin": same_plan, "plan_status": mine["status"], "plan_est_s": mine["est_total_s"],
            "steps": len(mine["steps"]), "cycle_s": perf["cycle_s"], "builtin_cycle_s": round(want, 1),
            "same_cycle_as_builtin": abs(perf["cycle_s"] - want) < 0.05, "amber": perf["summary"]["amber_motions"],
            "red": perf["summary"]["red_motions"], "plan_wall_s": round(plan_s, 1)}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("yaml", nargs="?", type=Path)
    ap.add_argument("--out", type=Path)
    ap.add_argument("--slots", default="1;1,2", help="cases separated by ';' (default '1;1,2')")
    a = ap.parse_args()
    import yaml

    if a.yaml and a.yaml.exists():
        text = a.yaml.read_text()
    else:
        from mcore_orc.recipes_lib import load_recipe
        text = yaml.safe_dump(dict(load_recipe("tv1").data, version="0.2.1"), sort_keys=False)
    version = yaml.safe_load(text)["version"]
    out = [case(text, version, [int(x) for x in s.split(",")]) for s in a.slots.split(";")]
    print(json.dumps(out, indent=1))
    if a.out:
        a.out.write_text(json.dumps(out, indent=1))
    return 0 if all(x["same_plan_as_builtin"] and x["same_cycle_as_builtin"] and x["state"] == "Complete" for x in out) else 1


if __name__ == "__main__":
    sys.exit(main())
