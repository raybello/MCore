"""Shadow mode over whole simulated runs: MCORE_ORC_TWIN_CHECKER=shadow, so every check_path and every transit
planned by RRT in the dry run and the run is answered by Python and re-done by the native checker; any disagreement
is logged and refuses the motion (the run would then not complete).

    python bench/shadow_runs.py e2e-smoke tv1 [--json out.json]
"""
from __future__ import annotations

import argparse
import asyncio
import json
import os
import sys
import tempfile
import time
from pathlib import Path

os.environ["MCORE_ORC_TWIN_CHECKER"] = "shadow"
ORCH = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ORCH / "02-design" / "orc"))

from mcore_orc import cli


def shadow_run(recipe: str) -> dict:
    cells = []
    original = cli._sim_cell

    async def capture(*a, **kw):
        c = await original(*a, **kw)
        cells.append(c)
        return c

    cli._sim_cell = capture
    t0 = time.time()
    try:
        with tempfile.TemporaryDirectory() as d:
            out = asyncio.run(cli.simulate(recipe, [1], Path(d)))
    finally:
        cli._sim_cell = original
    tw = cells[0].twin
    return {"recipe": recipe, "checker": tw.checker, "state": out["state"], "steps": f"{out['steps_done']}/{out['steps']}",
            "plan_status": out["plan_status"], "check_path_compared": tw.shadow_log["check_path"],
            "rrt_compared": tw.shadow_log["rrt_connect"], "disagreements": tw.shadow_log["disagreements"],
            "wall_s": round(time.time() - t0, 1)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("recipes", nargs="*", default=["e2e-smoke", "tv1"])
    ap.add_argument("--json", default="")
    a = ap.parse_args()
    res = []
    for r in a.recipes:
        res.append(shadow_run(r))
        print(json.dumps(res[-1]), flush=True)
    if a.json:
        Path(a.json).write_text(json.dumps(res, indent=1))
    ok = all(r["state"] == "Complete" and not r["disagreements"] and r["check_path_compared"] > 0 for r in res)
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
