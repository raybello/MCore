"""Start / goal pairs and reference paths for ``MCoreArmTransit-v0`` (MCORE-266 Phase 4, coordinator decision C+A).

Plane: [MCORE-266](https://plane.raybello.com/voltpak/browse/MCORE-266/) (SW-ORC)

Gen 0 stalled at 56 % training success with a scalar-margin actor on random pairs. The straight joint line alone was
clean on 84 % of the pairs at 30 deg, 64 % at 92 deg and 47 % at 180 deg, and the policy could not learn the
detours. The coordinator decision (2026-12-20) is in two parts:

* **C (Gen 0, ``gen0``).** Reach on pairs whose *straight* joint path is clean on the native twin with the interval
  proof, in the Gen 0 minimal cell (stations absent). Every candidate pair is kept in the store with its outcome, so
  the filtered share is reported per distance bin.
* **A (Gen 1-4, ``plan``).** The reference path comes only from the SW-ORC planner. That is ``Cell.plan_transit``
  with an empty transit store: the direct move, the lift / retract / swing candidates, then ``rrt_connect`` plus
  shortcut, with the cell's code and settings. Each reference is checked by the native twin with the interval
  proof before use. The policy tracks it with a bounded residual. The *executed* path is graded.

Splits: ``train`` = random pairs (random collision-free start -> hub, both directions in training); ``heldout`` =
random pairs from another seed, plus every stored transit leg and every recipe transit leg. A recipe transit leg is
any top-level ``plan_transit`` call of the cell's dry run of each recipe. The policy never trains on these.
Held-out references are planned fresh by ``p4_eval`` at evaluation time; this tool is what plans them.

Output: JSON lines, one per pair (resumable: pairs already in the file are skipped), and ``--summary`` writes the
precompute report (pairs, CPU-hours, planner failure rate, proof counts, store size).

    PYTHONPATH=<native build> python bench/p4_refs.py gen0 --n 3000 --out store_gen0.jsonl --workers 2
    PYTHONPATH=<native build> python bench/p4_refs.py plan --split train --n 1200 --out store_train.jsonl --workers 2
    PYTHONPATH=<native build> python bench/p4_refs.py plan --split heldout --n 200 --out store_heldout.jsonl
    python bench/p4_refs.py summary store_*.jsonl --json p4_refs_summary.json
"""
from __future__ import annotations

import argparse
import asyncio
import json
import math
import os
import sys
import time
import types
from multiprocessing import Pool
from pathlib import Path

import numpy as np

ORCH = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ORCH / "02-design" / "orc"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

PARKED = {"fork": "RCK:5", "scribe": "DOCK", "probe": "RCK:2", "dispense": "RCK:3", "nozzle": "RCK:4"}
TOOLS = ("fork", "none", "probe")          # fork, no tool, a docking tool (the probe) on the flange
LIDS = ("CTS-SPN.lid", "WET-BNC.lid", "CUR-HOT.lid", "WET-EXH.shutter")
STRUCTURE_GROUPS = ("ARM", "DECK", "ENC", "ELC")   # isaac-rl rl/tasks.py: the Gen 0 minimal cell keeps these
MARGIN_DEG = 15.0                          # random poses: twin joint rule 10 deg + 5 deg (p4_spec.random_q)
LID_OPEN_SHARE = 0.3                       # share of planned pairs with lids drawn open (Gen 3/4 articulated cell)
LID_OPEN_P = 0.3                           # each lid of such a pair open with this probability (tasks.py)
WAFER_SHARE = 0.5                          # fork pairs with a wafer on the paddle

_CTX: dict = {}


# ---------------------------------------------------------------------------------------------- worker context
def _init() -> None:
    from mcore_orc.cell import Cell
    from policy_eval import _twin
    from twin_hashes import current
    tw = _twin()
    cell = asyncio.run(Cell.simulated(twin=tw))
    _CTX.update(tw=tw, cell=cell, hashes=current())


def _stamp(rows: list[dict]) -> list[dict]:
    """Every row carries the twin hashes it was planned and proven at (``twin_hashes``, MCORE-266): a store at other
    hashes is refused, never reused."""
    for r in rows:
        r.update(_CTX["hashes"])
    return rows


def _station_units(tw) -> list[str]:
    st = tw.cfg.get("stations", {})
    return sorted({p.unit for p in tw.geo.parts if st.get(p.unit, "ARM") not in STRUCTURE_GROUPS})


def random_loc(tool: str) -> dict:
    return dict(PARKED, **({tool: "FLANGE"} if tool in PARKED else {}))


def cell_time_s(ref: list[list[float]], tool) -> float:
    """Duration of a joint path with the cell's own timing law (``ArmDriver.estimate_s``, speed class "free")."""
    from mcore_orc.devices.arm import ArmDriver
    shim = types.SimpleNamespace(b=types.SimpleNamespace(tool=tool))
    return float(ArmDriver.estimate_s(shim, ref[1:], "free", q_start=ref[0])) if len(ref) > 1 else 0.0


def max_tilt_deg(ref, tool) -> float:
    from mcore_orc.twin.validator import Twin, sample_path
    if tool != "fork":
        return 0.0
    return round(max(Twin.paddle_tilt_deg(q) for q in sample_path(ref, tool)), 3)


def crosses_band(tw, path, tool, wafer, arts) -> bool:
    """Any sample of the path in the WET-EXH shutter band (x 696-715 + 10 mm, twin.yaml ``shutter_band``, PM review
    Q11) while the shutter is not fully open: the training env's interlock (Phase 3 CMDP). SW-ORC applies the band
    in the WET hand-off; its stored and planned transits do not cross it (0 of 62 stored legs), but straight Gen 0
    lines in the minimal cell (no shutter body) do."""
    from mcore_orc.twin.validator import sample_path
    if (arts or {}).get("WET-EXH.shutter", 0.0) >= 1.0:
        return False
    return any(tw.in_band(q, tool, wafer) for q in sample_path(path, tool))


def _pose_ok(tw, q, tool, wafer, own) -> bool:
    return (not tw.in_band(q, tool, wafer)) and tw.check_path([q, q], tool, wafer, own).ok


def _pool(rng, tool, wafer, own, n) -> list[list[float]]:
    from mcore_orc import kinematics as K
    tw = _CTX["tw"]
    lo, hi = K.Q_LO / K.D2R + MARGIN_DEG, K.Q_HI / K.D2R - MARGIN_DEG
    out, tries = [], 0
    while len(out) < n and tries < max(3000, 400 * n):   # a wafer start: ~0.8 % of random poses pass
        tries += 1
        q = [float(v) for v in rng.uniform(lo, hi)]
        if _pose_ok(tw, q, tool, wafer, own):
            out.append(q)
    return out


# ---------------------------------------------------------------------------------------------- jobs
def job_gen0(spec: dict) -> dict:
    """Gen 0: one tool, a pool of valid poses in the minimal cell, then pairs at uniformly drawn joint distances
    whose straight joint path is proven (or not)."""
    from policy_eval import planner_tool, prove, set_scene
    tw = _CTX["tw"]
    rng = np.random.default_rng(spec["seed"])
    tool = spec["tool"]
    loc = random_loc(tool)
    absent = _station_units(tw)
    base = {"loc": loc, "own": ["RCK"], "arts": {}, "absent": absent, "tool": tool, "wafer": False}
    set_scene(tw, base)
    pt = planner_tool(tool)
    t0, c0 = time.time(), time.process_time()
    pool = _pool(rng, pt, False, ("RCK",), spec["pool"])
    rows = []
    P = np.asarray(pool)
    for k in range(spec["n"]):
        i = int(rng.integers(len(P)))
        d = np.abs(P - P[i]).max(1)
        target = float(rng.uniform(5.0, 180.0))
        j = int(np.argmin(np.abs(d - target) + (d < 1.0) * 1e9))
        q0, q1 = P[i].tolist(), P[j].tolist()
        t1, c1 = time.time(), time.process_time()
        set_scene(tw, base)
        pr = prove([q0, q1], pt, False, ("RCK",), "gen0")
        band = crosses_band(tw, [q0, q1], pt, False, {})
        ok = not pr["violation"] and not band
        rows.append(dict(base, id=f"{spec['split']}-g0-{tool}-{spec['seed']}-{k:05d}", split=spec["split"],
                         kind="gen0", q0=q0, q1=q1, ref=[q0, q1] if ok else None,
                         status="ok" if ok else ("straight_blocked" if pr["violation"] else "band"), dist_deg=round(float(d[j]), 3),
                         plan_s=0.0, wall_s=round(time.time() - t1, 3), cpu_s=round(time.process_time() - c1, 3),
                         ref_s=round(cell_time_s([q0, q1], pt), 4), max_tilt_deg=0.0, proof=pr))
    rows[0]["pool_wall_s"] = round(time.time() - t0, 1)
    rows[0]["pool_cpu_s"] = round(time.process_time() - c0, 1)
    return {"rows": rows}


NEAR_MIN_DEG, NEAR_MAX_DEG = 5.0, 20.0   # near-station starts: this far from the anchor (largest joint)
HELDOUT_MIN_DEG = 5.0                    # and at least this far from every held-out leg end (largest joint)


def _near_start(spec: dict, pt, wafer: bool):
    """A valid pose 5-20 deg (largest joint) from a taught station-side pose, >= 5 deg from every held-out leg end."""
    tw = _CTX["tw"]
    rng = np.random.default_rng(spec["seed"])
    anchor = np.asarray(spec["anchor"], float)
    avoid = np.asarray(spec["avoid"], float)
    for _ in range(3000):
        d = rng.uniform(-1.0, 1.0, 6)
        q = anchor + d / max(1e-9, np.abs(d).max()) * rng.uniform(NEAR_MIN_DEG, NEAR_MAX_DEG)
        dmin = float(np.abs(avoid - q).max(1).min()) if len(avoid) else 1e9
        if dmin < HELDOUT_MIN_DEG:
            continue
        ql = [float(v) for v in q]
        if _pose_ok(tw, ql, pt, wafer, tuple(spec["own"])):
            spec["heldout_min_deg"] = round(dmin, 3)
            spec["anchor_deg"] = round(float(np.abs(q - anchor).max()), 3)
            return ql
    return None


def job_plan(spec: dict) -> dict:
    """One planned pair: ``Cell.plan_transit`` (empty transit store), then ``prove`` on the whole reference."""
    from policy_eval import planner_tool, prove, set_scene
    tw, cell = _CTX["tw"], _CTX["cell"]
    pt = planner_tool(spec["tool"])
    wafer = bool(spec["wafer"]) and pt == "fork"
    set_scene(tw, spec)
    q0 = spec.get("q0")
    t0, c0 = time.time(), time.process_time()
    if q0 is None and spec.get("anchor") is not None:   # a near-station start: the anchor pose perturbed
        q0 = _near_start(spec, pt, wafer)
        if q0 is None:
            return {"rows": [dict(spec, status="no_start", ref=None, plan_s=0.0, avoid=None,
                                  cpu_s=round(time.process_time() - c0, 2), wall_s=round(time.time() - t0, 2),
                                  proof=None)]}
    if q0 is None:      # a random start in this pair's scene
        rng = np.random.default_rng(spec["seed"])
        got = _pool(rng, pt, wafer, tuple(spec["own"]), 1)
        if not got:
            return {"rows": [dict(spec, status="no_start", ref=None, plan_s=0.0, cpu_s=round(time.process_time() - c0, 2),
                                  wall_s=round(time.time() - t0, 2), proof=None)]}
        q0 = got[0]
    q1 = spec["q1"]
    cell.transit_store = {}
    cell._motion_cache = {}
    t1, c1 = time.time(), time.process_time()
    try:
        path, chk = cell.plan_transit(list(q0), list(q1), pt, wafer, locs=spec["loc"], own=tuple(spec["own"]),
                                      lids={k.split(".")[0] if k.endswith(".lid") else k: v
                                            for k, v in (spec.get("arts") or {}).items()},
                                      from_station=spec.get("from_station"), to_station=spec.get("to_station"))
        err = None
    except Exception as e:  # noqa: BLE001 - a planner exception is a planner failure, recorded
        path, chk, err = None, None, f"{type(e).__name__}: {e}"
    plan_s = time.time() - t1
    plan_cpu = time.process_time() - c1
    row = dict(spec, q0=[float(v) for v in q0], q1=[float(v) for v in q1], plan_s=round(plan_s, 3),
               plan_cpu_s=round(plan_cpu, 3), error=err)
    row.pop("avoid", None)
    if path is None or chk is None or not chk.ok:
        row.update(status="plan_failed", ref=None, proof=None,
                   plan_status=None if chk is None else chk.status)
    else:
        ref = [list(map(float, q0))] + [list(map(float, q)) for q in path]
        set_scene(tw, spec)
        pr = prove(ref, pt, wafer, tuple(spec["own"]), spec["id"])
        band = crosses_band(tw, ref, pt, wafer, spec.get("arts"))
        ok = not pr["violation"] and not band
        row.update(status="ok" if ok else ("proof_failed" if pr["violation"] else "band"), ref=ref if ok else None,
                   ref_raw=None if ok else ref,
                   proof=pr, waypoints=len(ref), ref_s=round(cell_time_s(ref, pt), 4),
                   max_tilt_deg=max_tilt_deg(ref, pt))
    row["wall_s"] = round(time.time() - t0, 3)
    row["cpu_s"] = round(time.process_time() - c0, 3)
    return {"rows": [row]}


def reprove(files) -> None:
    """Re-run ``prove`` and the band check on every planned reference of the stores (``ref`` or ``ref_raw``) and set
    their status again; used when the proof changes and the plans do not (the near-pair certificate, 2026-12-23)."""
    from collections import Counter

    from policy_eval import _twin, planner_tool, prove, set_scene
    from twin_hashes import check_rows
    tw = _twin()
    base_absent = set(tw.absent)
    for f in files:
        rows = [json.loads(x) for x in f.read_text().splitlines() if x.strip()]
        check_rows(rows, str(f))   # a re-proof keeps the plans: they must be at this geometry and these rules
        before, after = Counter(r["status"] for r in rows), Counter()
        for r in rows:
            ref = r.get("ref") or r.get("ref_raw")
            if r["status"] in ("ok", "proof_failed", "band") and ref:
                tw.absent = set(base_absent)
                set_scene(tw, r)
                pt = planner_tool(r["tool"])
                wafer = bool(r["wafer"]) and pt == "fork"
                pr = prove(ref, pt, wafer, tuple(r["own"]), r["id"])
                band = crosses_band(tw, ref, pt, wafer, r.get("arts"))
                ok = not pr["violation"] and not band
                r.update(status="ok" if ok else ("proof_failed" if pr["violation"] else "band"),
                         ref=ref if ok else None, ref_raw=None if ok else ref, proof=pr)
            after[r["status"]] += 1
        f.write_text("".join(json.dumps(r) + "\n" for r in rows))
        print(f"{f.name}: before {dict(before)} after {dict(after)}", flush=True)


# ---------------------------------------------------------------------------------------------- pair specs
def plan_specs(split: str, n: int, seed: int) -> list[dict]:
    from mcore_orc import kinematics as K
    rng = np.random.default_rng(seed)
    out = []
    for k in range(n):
        tool = TOOLS[int(rng.integers(3))]
        wafer = bool(tool == "fork" and rng.random() < WAFER_SHARE)
        arts = {}
        if rng.random() < LID_OPEN_SHARE:
            arts = {x: 1.0 for x in LIDS if rng.random() < LID_OPEN_P}
        out.append({"id": f"{split}-rnd-{seed}-{k:05d}", "split": split, "kind": "random", "seed": seed * 100003 + k,
                    "tool": tool, "wafer": wafer, "loc": random_loc(tool), "own": ["RCK"], "arts": arts,
                    "absent": [], "q1": [float(v) for v in K.hub(wafer)]})
    return out


def near_specs(seed: int, per_anchor: int, heldout: Path) -> list[dict]:
    """Near-station training starts (coordinator decision C, Gen 1 re-gate): the station-side end of every stored
    transit leg and recipe transit leg (the hub ends excluded) is an anchor; each gives ``per_anchor`` starts 5-20 deg
    away in the leg's scene (tool, wafer, tool locations, stations served, lids), planned to the hub. Disjoint from the
    held-out set: every start is >= 5 deg (largest joint) from every start and goal of the held-out store (checked per
    pair, recorded as ``heldout_min_deg``), and the pairs end at the hub, so no pair equals a held-out leg."""
    from mcore_orc import kinematics as K
    hubs = [np.asarray(K.hub(False), float), np.asarray(K.hub(True), float)]
    from twin_hashes import check_rows
    rows = [json.loads(x) for x in heldout.read_text().splitlines() if x.strip()]
    check_rows(rows, str(heldout))   # the held-out set the starts stay away from: planned at these hashes too
    avoid = []
    for r in rows:
        for q in (r.get("q0"), r.get("q1")):
            if q is not None and min(np.abs(np.asarray(q) - h).max() for h in hubs) > 0.5:
                avoid.append([round(float(v), 4) for v in q])
    legs = stored_specs() + recipe_specs()
    seen, out = set(), []
    rng = np.random.default_rng(seed)
    for lg in legs:
        for end in (lg["q0"], lg["q1"]):
            e = np.asarray(end, float)
            if min(np.abs(e - h).max() for h in hubs) <= 0.5:
                continue
            key = (tuple(np.round(e).astype(int)), lg["tool"], bool(lg["wafer"]))
            if key in seen:
                continue
            seen.add(key)
            wafer = bool(lg["wafer"]) and lg["tool"] == "fork"
            for k in range(per_anchor):
                out.append({"id": f"train-near-{seed}-{len(out):05d}", "split": "train", "kind": "near",
                            "seed": int(rng.integers(1 << 30)), "tool": lg["tool"], "wafer": wafer,
                            "loc": dict(lg["loc"]), "own": list(lg["own"]), "arts": dict(lg.get("arts") or {}),
                            "absent": [], "anchor": [float(v) for v in e], "avoid": avoid,
                            "q1": [float(v) for v in K.hub(wafer)]})
    return out


def stored_specs() -> list[dict]:
    from mcore_orc.cell import TRANSITS
    from twin_hashes import current
    d = json.loads(TRANSITS.read_text(encoding="utf-8"))
    want = current()
    if (d.get("geometry"), d.get("plan_rules")) != (want["geometry"], want["plan_rules"]):
        sys.exit(f"{TRANSITS.name}: stored legs at geometry {d.get('geometry')} / rules {d.get('plan_rules')}, the "
                 f"checkout is at {want['geometry']} / {want['plan_rules']}: re-plan transits.json first")
    out = []
    for key, legs in d["legs"].items():
        tool, wafer, locs, _excl, own, lids = json.loads(key)
        for i, (qa, qb, _path) in enumerate(legs):
            out.append({"id": f"heldout-stored-{len(out):04d}", "split": "heldout", "kind": "stored",
                        "tool": tool or "none", "wafer": bool(wafer), "loc": dict(locs), "own": list(own),
                        "arts": {(a if "." in a else f"{a}.lid"): float(v) for a, v in lids}, "absent": [],
                        "q0": list(qa), "q1": list(qb), "leg": i})
    return out


def recipe_specs() -> list[dict]:
    """Every top-level ``plan_transit`` call of the cell's dry run of each recipe (one wafer, slot 1)."""
    from mcore_orc.cell import Cell
    from mcore_orc.engine import dry_run
    from mcore_orc.recipes_lib import list_recipes, load_recipe, schedule
    from policy_eval import _twin
    calls: list[dict] = []
    for r in list_recipes():
        cell = asyncio.run(Cell.simulated(twin=_twin()))
        orig = cell.plan_transit
        depth = [0]

        def rec(q_from, q_to, tool, wafer, locs=None, own=(), lids=None, from_station=None, to_station=None,
                _orig=orig, _cell=cell, _name=r["name"], _depth=depth):
            if _depth[0] == 0:
                locs_ = dict(locs) if locs is not None else {n: t.location for n, t in _cell.model.tools.items()}
                calls.append({"recipe": _name, "q0": [float(v) for v in q_from], "q1": [float(v) for v in q_to],
                              "tool": tool or "none", "wafer": bool(wafer), "loc": locs_, "own": list(own),
                              "arts": {(k if "." in k else f"{k}.lid"): float(v) for k, v in (lids or {}).items()},
                              "from_station": from_station, "to_station": to_station})
            _depth[0] += 1
            try:
                return _orig(q_from, q_to, tool, wafer, locs, own, lids, from_station, to_station)
            finally:
                _depth[0] -= 1
        cell.plan_transit = rec
        rcp = load_recipe(r["name"])
        cell.model.load_cassette([1])
        steps = schedule(rcp, [1], cell, 100.0)
        dry_run(cell, steps, lot_d_mm=100.0, use_cache=False)
    seen, out = set(), []
    for c in calls:
        key = json.dumps([[round(v, 2) for v in c["q0"]], [round(v, 2) for v in c["q1"]], c["tool"], c["wafer"],
                          sorted(c["loc"].items()), c["own"], sorted(c["arts"].items())])
        if key in seen or np.allclose(c["q0"], c["q1"], atol=0.05):
            continue
        seen.add(key)
        out.append(dict(c, id=f"heldout-recipe-{len(out):04d}", split="heldout", kind="recipe", absent=[]))
    return out


# ---------------------------------------------------------------------------------------------- driver
def _done_ids(path: Path) -> set[str]:
    if not path.exists():
        return set()
    return {json.loads(line)["id"] for line in path.read_text().splitlines() if line.strip()}


def _stamped(job: dict, fn=None) -> dict:
    res = fn(job)
    _stamp(res["rows"])
    return res


def run(jobs: list[dict], fn, out: Path, workers: int) -> None:
    from functools import partial

    from twin_hashes import check_rows, read_rows
    if out.exists():   # resuming: the rows already there must be at this checkout's hashes
        check_rows(read_rows(out), str(out))
    fn = partial(_stamped, fn=fn)
    done = _done_ids(out)
    todo = [j for j in jobs if j.get("id") not in done]
    print(f"{len(jobs)} jobs, {len(jobs) - len(todo)} already in {out.name}, {len(todo)} to run", flush=True)
    t0 = time.time()
    with out.open("a") as f:
        if workers > 1:
            with Pool(workers, initializer=_init) as pool:
                for k, res in enumerate(pool.imap_unordered(fn, todo)):
                    for row in res["rows"]:   # stamped in the worker (_stamp)
                        f.write(json.dumps(row) + "\n")
                    f.flush()
                    if k % 10 == 0:
                        print(f"  {k + 1}/{len(todo)}  {time.time() - t0:.0f} s", flush=True)
        else:
            _init()
            for k, j in enumerate(todo):
                for row in fn(j)["rows"]:
                    f.write(json.dumps(row) + "\n")
                f.flush()
                if k % 10 == 0:
                    print(f"  {k + 1}/{len(todo)}  {time.time() - t0:.0f} s", flush=True)


def summary(files: list[Path]) -> dict:
    from twin_hashes import KEYS
    rows = [json.loads(line) for p in files for line in p.read_text().splitlines() if line.strip()]
    hashes = sorted({tuple(r.get(k) for k in KEYS) for r in rows}, key=str)
    if len(hashes) != 1 or None in hashes[0]:
        sys.exit(f"summary: the store rows carry {len(hashes)} different twin hash pairs {hashes}; one store, one hash")
    out: dict = {"plane_item": "MCORE-266", **dict(zip(KEYS, hashes[0])),
                 "files": {p.name: p.stat().st_size for p in files},
                 "store_bytes": sum(p.stat().st_size for p in files), "groups": {}}
    groups: dict = {}
    for r in rows:
        groups.setdefault(f"{r['split']}:{r['kind']}", []).append(r)
    for g, rs in sorted(groups.items()):
        st = {}
        for r in rs:
            st[r["status"]] = st.get(r["status"], 0) + 1
        proofs = [r["proof"] for r in rs if r.get("proof")]
        s = {"pairs": len(rs), "status": st, "ok": st.get("ok", 0),
             "cpu_h": round(sum(r.get("cpu_s", 0) + r.get("pool_cpu_s", 0) for r in rs) / 3600, 3),
             "job_wall_h": round(sum(r.get("wall_s", 0) for r in rs) / 3600, 3),
             "plan_s_mean": round(float(np.mean([r["plan_s"] for r in rs])), 2) if rs else None,
             "plan_s_p95": round(float(np.percentile([r["plan_s"] for r in rs], 95)), 2) if rs else None,
             "intervals": sum(p["intervals"] for p in proofs), "bisected": sum(p["bisected"] for p in proofs),
             "min_margin_mm": min((r["proof"]["min_margin_mm"] for r in rs if r["status"] == "ok"
                                   and r["proof"]["min_margin_mm"] is not None), default=None)}
        if rs[0]["kind"] == "gen0":
            bins = {}
            for r in rs:
                b = int(min(r["dist_deg"], 179.9) // 30) * 30
                bins.setdefault(b, [0, 0, 0])
                bins[b][0] += 1
                bins[b][1] += r["status"] != "straight_blocked"     # twin-clean (native + interval proof)
                bins[b][2] += r["status"] == "ok"                   # and outside the shutter band
            s["kept_by_distance"] = {f"{b}-{b + 30}": {"pairs": v[0], "kept": v[1], "kept_share": round(v[1] / v[0], 4),
                                                       "usable": v[2]} for b, v in sorted(bins.items())}
            s["filtered_out"] = len(rs) - st.get("ok", 0)
        else:
            plan_fail = st.get("plan_failed", 0)
            s["planner_failure_rate"] = round(plan_fail / max(1, len(rs) - st.get("no_start", 0)), 4)
            s["proof_failed"] = st.get("proof_failed", 0)
            s["ref_s_mean"] = round(float(np.mean([r["ref_s"] for r in rs if r["status"] == "ok"])), 3) \
                if st.get("ok") else None
        s["band"] = st.get("band", 0)
        out["groups"][g] = s
    out["cpu_h_total"] = round(sum(g["cpu_h"] for g in out["groups"].values()), 3)
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("mode", choices=["gen0", "plan", "near", "summary", "band", "reprove"])
    ap.add_argument("--heldout", type=Path, default=None, help="near: the held-out store to stay away from")
    ap.add_argument("--per-anchor", type=int, default=6)
    ap.add_argument("files", nargs="*", type=Path)
    ap.add_argument("--split", default="train", choices=["train", "heldout"])
    ap.add_argument("--n", type=int, default=100)
    ap.add_argument("--seed", type=int, default=266)
    ap.add_argument("--out", type=Path)
    ap.add_argument("--json", type=Path)
    ap.add_argument("--workers", type=int, default=1)
    ap.add_argument("--no-stored", action="store_true")
    ap.add_argument("--no-recipe", action="store_true")
    ap.add_argument("--for-gen", type=int, default=None,
                    help="plan only the pairs this generation's sampler uses (Gen 1: no wafer, lids closed; Gen 2: "
                         "fork with a wafer, lids closed; Gen 3 / 4: all); specs are drawn as without it, then kept")
    ap.add_argument("--plan-margin", type=float, default=None,
                    help="study only, on a scratch store: twin.yaml rules.plan_margin_mm for this run (MCORE-273)")
    a = ap.parse_args()
    os.environ.setdefault("MCORE_ORC_TWIN_THREADS", "1")
    if a.plan_margin is not None:
        os.environ["P4_PLAN_MARGIN_MM"] = str(a.plan_margin)   # read by policy_eval._twin in every worker
    if a.mode == "summary":
        s = summary(a.files)
        if a.json:
            a.json.write_text(json.dumps(s, indent=1))
        print(json.dumps(s, indent=1))
        return
    if a.mode == "band":   # apply the band check to stores built before it existed (in place)
        from policy_eval import _twin, planner_tool, set_scene
        from twin_hashes import check_rows
        tw = _twin()
        for f in a.files:
            rows = [json.loads(x) for x in f.read_text().splitlines() if x.strip()]
            check_rows(rows, str(f))
            n = 0
            for r in rows:
                if r["status"] == "ok":
                    set_scene(tw, r)
                    pt = planner_tool(r["tool"])
                    if crosses_band(tw, r["ref"], pt, bool(r["wafer"]) and pt == "fork", r.get("arts")):
                        r.update(status="band", ref_raw=r["ref"], ref=None)
                        n += 1
            f.write_text("".join(json.dumps(r) + "\n" for r in rows))
            print(f.name, "band:", n)
        return
    if a.mode == "reprove":   # the proof again on every planned reference (no re-planning), in place (MCORE-266)
        reprove(a.files)
        return
    if a.mode == "gen0":
        batch = min(100, max(1, math.ceil(a.n / len(TOOLS))))
        per = math.ceil(a.n / len(TOOLS) / batch)
        pool = max(24, int(math.ceil(batch * 1.2)))
        jobs = [{"id": f"gen0-{tool}-{k}", "split": a.split, "tool": tool, "seed": a.seed * 1000 + 10 * k + i,
                 "n": batch, "pool": pool} for i, tool in enumerate(TOOLS) for k in range(per)]
        done = {r.rsplit("-", 1)[0] for r in _done_ids(a.out)} if a.out.exists() else set()
        jobs = [j for j in jobs if f"{a.split}-g0-{j['tool']}-{j['seed']}" not in done]
        for j in jobs:
            j.pop("id")
        run(jobs, job_gen0, a.out, a.workers)
        return
    if a.mode == "near":
        _init()
        jobs = near_specs(a.seed, a.per_anchor, a.heldout)
        print(f"{len(jobs)} near-station starts from {len(jobs) // max(1, a.per_anchor)} anchors", flush=True)
        run(jobs, job_plan, a.out, a.workers)
        return
    jobs = plan_specs(a.split, a.n, a.seed)
    if a.split == "heldout":
        if not a.no_stored:
            jobs += stored_specs()
        if not a.no_recipe:
            _init()
            jobs += recipe_specs()
    if a.for_gen == 1:
        closed = [j for j in jobs if not any(v > 0 for v in (j.get("arts") or {}).values())]
        jobs = [j for j in closed if not (bool(j["wafer"]) and j["tool"] == "fork")]
    elif a.for_gen == 2:   # every wafer-on-fork leg, lids as the leg needs them (static during the leg; coordinator)
        jobs = [j for j in jobs if bool(j["wafer"]) and j["tool"] == "fork"]
    run(jobs, job_plan, a.out, a.workers)


if __name__ == "__main__":
    main()
