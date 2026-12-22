"""Re-check and re-plan every reference under the plan clearance margin (MCORE-266, SW-ORC design Q18).

Plane: [MCORE-266](https://plane.raybello.com/voltpak/browse/MCORE-266/) (SW-ORC)

Coordinator decision 2026-12-21, before any training:
- re-plan the held-out and training sets under the new margins;
- report which legs become unplannable, with their clearance, and look hardest at the fork into the cassette slots
  and onto the paddle, the nozzle and the probe;
- re-plan the cached transits (``transits.json``) and dry-run the TV-1 and e2e recipes.

Steps (each writes its part of ``--json``):

1. ``check``: every ``status: ok`` row of the given reference stores is checked whole in plan mode. Plan mode is
   ``Twin._tilt_plan`` with the clearance table (``config/plan_clearance.yaml``). For a failure the worst pair is
   reported: body, obstacle, class, clearance over the rule, and the margin needed there.
2. ``replan`` (``--replan``): each failing row is planned again with ``p4_refs.job_plan`` under the new rules. Its
   rows are written to ``<store>.clear.jsonl``: unchanged rows, re-planned rows and ``plan_failed`` rows.
3. ``transits``: every stored leg of ``transits.json`` is checked in plan mode and re-planned when it fails
   (``Cell._plan_leg``); ``--write`` saves the store with the plan-rules hash.
4. ``recipes``: every recipe dry-run (one wafer, slot 1), as ``replan_tilt.dry_run_recipes``.

    PYTHONPATH=<native build> python bench/replan_clearance.py --json bench/replan_clearance.json \\
        --store .work/p4/refs/store_train.jsonl --store .work/p4/gen3/gate_floor/heldout.jsonl [--replan] [--write]
"""
from __future__ import annotations

import argparse
import asyncio
import json
import multiprocessing as mp
import sys
import time
from pathlib import Path

ORCH = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ORCH / "02-design" / "orc"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

_CTX: dict = {}


def _init() -> None:
    import p4_refs
    p4_refs._init()
    _CTX.update(p4_refs._CTX)
    if _CTX["tw"].plan_clearance() is None:   # a worker without the table would plan to the old rules
        raise SystemExit(f"no plan clearance table at {_CTX['tw'].PLAN_CLEARANCE}: refusing to check or re-plan")


def _worst(r) -> dict | None:
    """The plan clearance violation with the least slack, else the worst other violation."""
    vs = [v for v in r.violations if v.b_part.startswith("plan clearance margin")]
    if vs:
        v = min(vs, key=lambda v: v.distance_mm - v.rule_mm)
        return {"kind": "clearance", "a": v.a, "b": v.b, "class": v.b_part.split("(")[-1].rstrip(")"),
                "distance_mm": v.distance_mm, "need_mm": v.rule_mm, "short_mm": round(v.rule_mm - v.distance_mm, 2)}
    if r.violations:
        v = min(r.violations, key=lambda v: v.distance_mm - (v.rule_mm if v.rule_mm > -1e8 else 0))
        return {"kind": "base", "a": v.a, "b": v.b, "part": v.b_part, "distance_mm": v.distance_mm,
                "rule_mm": v.rule_mm, "status": v.status}
    return None


def _all(r) -> list[dict]:
    """Every violation of a result: the clearance ones with the pair, the distance and the need (rule + margin)."""
    out = []
    for v in r.violations:
        if v.b_part.startswith("plan clearance margin"):
            out.append({"kind": "clearance", "a": v.a, "b": v.b, "part": v.b_part.split("(", 1)[-1].rstrip(")"),
                        "distance_mm": v.distance_mm, "need_mm": v.rule_mm})
        else:
            out.append({"kind": "base", "a": v.a, "b": v.b, "part": v.b_part, "distance_mm": v.distance_mm,
                        "rule_mm": v.rule_mm, "status": v.status})
    return out


def job_check(row: dict) -> dict:
    """One reference, checked whole in plan mode."""
    from policy_eval import planner_tool, set_scene
    tw = _CTX["tw"]
    pt = planner_tool(row["tool"])
    wafer = bool(row["wafer"]) and pt == "fork"
    set_scene(tw, row)
    t0 = time.time()
    tw._tilt_plan += 1
    try:
        r = tw.check_path(row["ref"], pt, wafer, tuple(row["own"]))
    finally:
        tw._tilt_plan -= 1
    return {"id": row["id"], "kind": row.get("kind"), "tool": row["tool"], "wafer": wafer, "ok": bool(r.ok),
            "status": r.status, "worst": None if r.ok else _worst(r), "violations": [] if r.ok else _all(r),
            "check_s": round(time.time() - t0, 2)}


def job_replan(row: dict) -> dict:
    import p4_refs
    spec = {k: v for k, v in row.items() if k not in ("ref", "ref_raw", "proof", "waypoints", "ref_s", "max_tilt_deg",
                                                      "status", "plan_s", "plan_cpu_s", "wall_s", "cpu_s", "error")}
    out = p4_refs.job_plan(spec)["rows"][0]
    out["replanned"] = True
    return out


def _pool(fn, items: list, workers: int, label: str, sink: Path | None = None) -> list:
    """Map fn over items; with `sink`, every result is appended to a JSON-lines file as it arrives and items whose id
    is already there are not run again (resume after a stop)."""
    t0 = time.time()
    out = []
    if sink is not None and sink.exists():
        done = {}
        for x in sink.read_text().splitlines():
            if x.strip():
                r = json.loads(x)
                done[r["id"]] = r
        out = [done[i["id"]] for i in items if i["id"] in done]
        items = [i for i in items if i["id"] not in done]
        print(f"  {label}: {len(out)} from {sink}, {len(items)} to run", flush=True)

    def keep(r):
        out.append(r)
        if sink is not None:
            with sink.open("a") as f:
                f.write(json.dumps(r) + "\n")
    if workers <= 1:
        _init()
        for i, x in enumerate(items):
            keep(fn(x))
            if i % 20 == 0:
                print(f"  {label} {i + 1}/{len(items)} {time.time() - t0:.0f} s", flush=True)
        return out
    with mp.get_context("spawn").Pool(workers, initializer=_init) as pool:
        for i, r in enumerate(pool.imap_unordered(fn, items)):
            keep(r)
            if i % 20 == 0:
                print(f"  {label} {i + 1}/{len(items)} {time.time() - t0:.0f} s", flush=True)
    return out


def stores(paths: list[Path], workers: int, replan: bool, only: set | None = None) -> dict:
    res = {}
    for p in paths:
        rows = [json.loads(x) for x in p.read_text().splitlines() if x.strip()]
        ok_rows = [r for r in rows if r.get("status") == "ok" and r.get("ref")]
        print(f"{p}: {len(ok_rows)} references", flush=True)
        chk = _pool(job_check, ok_rows, workers, "check")
        fails = {c["id"] for c in chk if not c["ok"]}
        entry = {"rows": len(rows), "references": len(ok_rows), "pass": len(ok_rows) - len(fails),
                 "fail": len(fails), "check_s": round(sum(c["check_s"] for c in chk), 1), "checks": chk}
        todo = fails if only is None else fails & only   # --only-ids: e.g. the path-only legs (replan_endpoints)
        entry["replan_subset"] = None if only is None else sorted(todo)
        if replan and todo:
            new = _pool(job_replan, [r for r in ok_rows if r["id"] in todo], workers, "replan",
                        sink=p.with_suffix(".replan.jsonl"))
            by_id = {r["id"]: r for r in new}
            entry["replanned_ok"] = sum(r["status"] == "ok" for r in new)
            entry["unplannable"] = [{"id": r["id"], "tool": r["tool"], "wafer": r["wafer"], "status": r["status"],
                                     "plan_status": r.get("plan_status"), "old_worst": next(
                                         c["worst"] for c in chk if c["id"] == r["id"])}
                                    for r in new if r["status"] != "ok"]
            entry["replan_s"] = round(sum(r.get("wall_s", 0.0) for r in new), 1)
            out = p.with_suffix(".clear.jsonl")
            with out.open("w") as f:
                for r in rows:
                    f.write(json.dumps(by_id.get(r["id"], r)) + "\n")
            entry["written"] = str(out)
        res[str(p)] = entry
    return res


def transits(write: bool) -> dict:
    """Every stored leg of transits.json in plan mode; failing legs re-planned (Cell._plan_leg)."""
    from mcore_orc.cell import TRANSITS, Cell
    from policy_eval import _twin
    cell = asyncio.run(Cell.simulated(twin=_twin()))
    tw = cell.twin
    d = json.loads(TRANSITS.read_text())
    cell.transit_store = {k: [list(x) for x in v] for k, v in d["legs"].items()}
    legs_out = []
    for ctx in list(cell.transit_store):
        tool, wafer, locs, _excl, own, lids = json.loads(ctx)
        for qa, qb, path in list(cell.transit_store[ctx]):
            cell._set_scene(dict(locs), dict(lids))
            tw._tilt_plan += 1
            try:
                r = tw.check_path([qa] + path, tool=tool, wafer=wafer, own_station=tuple(own))
                row = {"tool": tool, "wafer": wafer, "own": own, "q0": qa, "q1": qb, "ok": bool(r.ok),
                       "worst": None if r.ok else _worst(r)}
                if not r.ok:
                    cell.transit_store[ctx] = [x for x in cell.transit_store[ctx] if x[0] != qa or x[1] != qb]
                    t0 = time.time()
                    _new, r2 = cell._plan_leg(list(qa), list(qb), tool, wafer, dict(locs), tuple(own), dict(lids))
                    row.update(replan_s=round(time.time() - t0, 1), replanned_ok=bool(r2.ok), replan_status=r2.status,
                               replan_worst=None if r2.ok else _worst(r2))
            finally:
                tw._tilt_plan -= 1
            legs_out.append(row)
    if write:
        cell.save_transits()
    return {"legs": len(legs_out), "pass": sum(x["ok"] for x in legs_out),
            "replanned_ok": sum(bool(x.get("replanned_ok")) for x in legs_out),
            "unplannable": sum(not x["ok"] and not x.get("replanned_ok") for x in legs_out), "detail": legs_out,
            "written": bool(write)}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--json", type=Path, required=True)
    ap.add_argument("--store", type=Path, action="append", default=[])
    ap.add_argument("--workers", type=int, default=1)
    ap.add_argument("--replan", action="store_true")
    ap.add_argument("--transits", action="store_true")
    ap.add_argument("--write", action="store_true", help="save the re-planned transits.json (with the plan-rules hash)")
    ap.add_argument("--recipes", action="store_true")
    ap.add_argument("--only-ids", type=Path, default=None,
                    help="re-plan only these ids (JSON list), e.g. the legs whose end poses pass (replan_endpoints.py)")
    a = ap.parse_args()
    from mcore_orc.twin.validator import Twin, plan_rules_hash
    res = {"plane_item": "MCORE-266", "plan_rules": plan_rules_hash(),
           "plan_clearance": str(Twin.PLAN_CLEARANCE)}
    prev = json.loads(a.json.read_text()) if a.json.exists() else {}
    res.update({k: v for k, v in prev.items() if k in ("stores", "transits", "recipes")})
    if a.store:
        only = set(json.loads(a.only_ids.read_text())) if a.only_ids else None
        res["stores"] = dict(res.get("stores", {}), **stores(a.store, a.workers, a.replan, only))
        a.json.write_text(json.dumps(res, indent=1))
    if a.transits:
        res["transits"] = transits(a.write)
        a.json.write_text(json.dumps(res, indent=1))
    if a.recipes:
        from replan_tilt import dry_run_recipes
        res["recipes"] = dry_run_recipes()
    a.json.write_text(json.dumps(res, indent=1))
    brief = {k: ({kk: {x: y for x, y in vv.items() if x not in ("checks", "unplannable")} for kk, vv in v.items()}
                 if k == "stores" else ({x: y for x, y in v.items() if x != "detail"} if k == "transits" else v))
             for k, v in res.items()}
    print(json.dumps(brief, indent=1)[:6000])


if __name__ == "__main__":
    main()
