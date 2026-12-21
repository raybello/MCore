#!/usr/bin/env python3
"""Check the PRC-RCP draft recipe against SW-ORC and against process-windows.yaml (PRC-RCP-R08, R11). Run from the
repo root with the shared venv:

    python3 platform/process/units/recipes/02-design/calcs/validate_recipes.py > \
        platform/process/units/recipes/02-design/calcs/validate_recipes_output.txt

1. the recipe validates with SW-ORC's own loader (recipe.schema.json + each action's argument schema);
2. every window entry with `orc: <action>.<arg>` is in the recipe at its nominal, and the whole window lies inside the
   action's argument limits (so the DOE can run every level without an SW-ORC change);
3. plate setpoints (recipe value + SW-ORC offset) stay <= 195 °C (R11);
4. SW-ORC dry run (`mcore-orc plan` logic) on the simulated cell: every step plans, the one-hotplate rule holds.
Nothing in SW-ORC is changed; its package is imported read-only from its 02-design folder.
"""
from __future__ import annotations

import asyncio
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[6]
UNIT = ROOT / "platform/process/units/recipes/02-design"
ORC = ROOT / "platform/software/units/orchestrator/02-design/orc"
sys.path.insert(0, str(ORC))

from mcore_orc import actions as A  # noqa: E402
from mcore_orc.recipes_lib import parse_recipe, schedule  # noqa: E402

fails = 0


def check(name, ok, note=""):
    global fails
    fails += 0 if ok else 1
    print(f"  {'PASS' if ok else 'FAIL'}  {name}{('  ' + note) if note else ''}")


text = (UNIT / "recipes/prc-tv1.yaml").read_text()
rec = parse_recipe(text)
print(f"## 1 SW-ORC loader: {rec.name} {rec.version}, {len(rec.data['flow'])} flow steps, sha256 {rec.sha256[:12]}")
check("recipe.schema.json + action argument schemas", True)
check("status draft and signed_by null until the owner signs (R06)", rec.data.get("status") == "draft" and
      rec.data.get("signed_by") is None)

base = yaml.safe_load((ORC / "mcore_orc/recipes/tv1.yaml").read_text())
same = [(s["id"], s["action"], s.get("segment")) for s in base["flow"]] == \
    [(s["id"], s["action"], s.get("segment")) for s in rec.data["flow"]]
check("same steps, actions and segments as SW-ORC tv1.yaml (so its generated path visuals apply)", same)

win = yaml.safe_load((UNIT / "recipes/process-windows.yaml").read_text())
steps = rec.data["start"] + rec.data["flow"]
print("\n## 2 windows vs recipe values and action limits")
counts = {"exposed": 0, "fixed": 0, "none": 0}
for sec, params in win["steps"].items():
    for pname, p in params.items():
        orc = p["orc"]
        if orc in ("fixed", "none"):
            counts[orc] += 1
            continue
        counts["exposed"] += 1
        act, arg = orc.split(".")
        cand = [s for s in steps if s["action"] == act]
        if act == "hotplate":
            cand = [s for s in cand if s.get("args", {}).get("process") == sec]
        props = A.ACTIONS[act].schema["properties"][arg]
        lo, hi = props.get("minimum", float("-inf")), props.get("maximum", float("inf"))
        val = cand[0].get("args", {}).get(arg) if cand else None
        check(f"{sec}.{pname} -> {orc} = {val} (nominal {p['nominal']})", val == p["nominal"])
        check(f"{sec}.{pname} window {p['window']} inside the action limits [{lo}, {hi}]",
              lo <= p["window"][0] and p["window"][1] <= hi)
print(f"  parameters: {counts['exposed']} reach SW-ORC as recipe args, {counts['fixed']} are fixed in actions.py, "
      f"{counts['none']} are set outside the recipe (Q12)")

print("\n## 3 plate setpoints (R11)")
for s in steps:
    if s["action"] == "hotplate":
        a = s["args"]
        off = A.SOFTBAKE_OFFSET_C if a["process"] == "soft_bake" else A.CURE_OFFSET_C
        sp = a.get("temp_c", 115.0 if a["process"] == "soft_bake" else 150.0) + off
        check(f"{s['id']}: plate setpoint {sp:.1f} °C <= 195", sp <= 195.0)

print("\n## 4 SW-ORC dry run on the simulated cell (one wafer)")


async def go():
    from mcore_orc.cli import _sim_cell
    from mcore_orc.engine import dry_run
    cell = await _sim_cell()
    try:
        cell.model.load_cassette([1])
        st = schedule(rec, [1], cell, 100.0)
        return dry_run(cell, st, lot_d_mm=100.0, force_recompute=False,
                       recipe_meta={"name": rec.name, "version": rec.version, "sha256": rec.sha256, "slots": [1]})
    finally:
        await cell.close()


try:
    d = asyncio.run(go())
    bad = [s for s in d["steps"] if s["errors"]]
    check(f"{len(d['steps'])} steps planned, status {d['status']}, estimated {d['est_total_s'] / 60:.1f} min",
          d["ok"] and not bad, "; ".join(f"{s['id']}: {s['errors']}" for s in bad))
except Exception as e:  # noqa: BLE001 - report, do not hide
    check("dry run", False, f"{type(e).__name__}: {e}")

print(f"\n{fails} failures")
sys.exit(1 if fails else 0)
