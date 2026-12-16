# MCORE-248 (SW-ORC, Plane: https://plane.raybello.com/voltpak/browse/MCORE-248/): a dry run must never delay the
# station poll (every 0.2 s) or the FW-IO watchdog ping (at least every 1.0 s; the IOB drops its outputs after 2.0 s,
# ICD-06 6.3). A full TV-1 dry run through the API while the poll and the ping run, with the wall-clock gaps between
# polls and between pings logged (p50, p99, max) and asserted.
#
# Long (a TV-1 dry run: minutes), so it runs only with MCORE_LOAD_TEST=1. CI runs it on 4 cores (`taskset -c 0-3`,
# the N100 class); MCORE_LOAD_BURNERS=<n> adds n busy processes as other load. MCORE_LOAD_RESULTS=<file> writes the
# numbers as JSON. MCORE_LOAD_MODES=process,thread also measures the old dry-run thread (logged, not asserted).
import json
import multiprocessing as mp
import os
import time
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from mcore_orc.api import create_app
from mcore_orc.auth import Auth, hash_password
from mcore_orc.cli import SIM_EXCLUSIONS

from .conftest import sim_cell

pytestmark = pytest.mark.skipif(not os.environ.get("MCORE_LOAD_TEST"), reason="MCORE_LOAD_TEST=1 runs it (minutes)")

POLL_P99_S = 0.40   # 0.2 s period + one poll (eight requests) + scheduling: anything above means the poll was held up
POLL_MAX_S = 1.00
PING_MAX_S = 1.00   # ICD-06 6.3: a request at least every 1.0 s
MODES = [m for m in os.environ.get("MCORE_LOAD_MODES", "process").split(",") if m]


def _burn(stop):  # pragma: no cover - a busy process standing in for other load on the cell PC
    while not stop.is_set():
        sum(i * i for i in range(10000))


@pytest.mark.parametrize("mode", MODES)
def test_tv1_dry_run_never_delays_the_poll_or_the_ping(mode, tmp_path):
    users = {"op": {"role": "operator", "hash": hash_password("pw-op")}}
    app = create_app(lambda: sim_cell(speed=1.0, twin_exclusions=SIM_EXCLUSIONS), tmp_path, auth=Auth(users), plan_process=mode == "process")
    stop = mp.get_context("spawn").Event()
    burners = [mp.get_context("spawn").Process(target=_burn, args=(stop,), daemon=True)
               for _ in range(int(os.environ.get("MCORE_LOAD_BURNERS", "0")))]
    for b in burners:
        b.start()
    try:
        with TestClient(app) as c:
            tok = c.post("/api/v1/auth/login", json={"username": "op", "password": "pw-op"}).json()["token"]
            h = {"Authorization": f"Bearer {tok}"}
            time.sleep(3.0)  # the poll and ping settle; the planning child builds its twin
            before = c.get("/api/v1/status", headers=h).json()["loop"]
            t0 = time.monotonic()
            plan = c.post("/api/v1/plan", json={"recipe": "tv1", "cassette_slots": [1], "wafer_d_mm": 100.0},
                          headers=h)
            dt = time.monotonic() - t0
            st = c.get("/api/v1/status", headers=h).json()
            alarms = c.get("/api/v1/alarms", headers=h).json()["alarms"]
    finally:
        stop.set()
        for b in burners:
            b.join(5)
    assert plan.status_code == 200, plan.text
    loop = st["loop"]
    bad = [a for a in alarms if a["code"] in ("ORC_READBACK", "ORC_TIMEOUT")]
    out = {"mode": mode, "planner": st["planner"], "dry_run_s": round(dt, 1), "plan_status": plan.json()["status"],
           "cores": len(os.sched_getaffinity(0)) if hasattr(os, "sched_getaffinity") else os.cpu_count(),
           "burners": len(burners), "loop": loop, "loop_before": before,
           "alarms": [(a["code"], a["message"]) for a in bad]}
    print(json.dumps(out))
    if os.environ.get("MCORE_LOAD_RESULTS"):
        p = Path(os.environ["MCORE_LOAD_RESULTS"])
        prev = json.loads(p.read_text()) if p.exists() else []
        p.write_text(json.dumps(prev + [out], indent=1))
    if mode != "process":
        return  # the old behaviour is measured for the record, not asserted
    assert st["planner"] == "process"
    assert plan.json()["status"] == "ok"
    assert not bad, bad
    assert loop["ping"]["n"] > 10 and loop["poll"]["n"] > 50
    assert loop["ping"]["max_s"] < PING_MAX_S, loop
    assert loop["poll"]["max_s"] < POLL_MAX_S, loop
    assert loop["poll"]["p99_s"] < POLL_P99_S, loop
