"""Benchmark the native checker against the Python one and write results.json (then: python bench/plot.py).

Every figure is one run on the machine recorded in the file. Each checker gets a fresh Twin, so the Python memo
caches fill only as they do during a real simulated run; for the planner they are cleared before every query.
"""
from __future__ import annotations

import json
import os
import platform
import time
from pathlib import Path

import fcl
from corpus import ORCH, apply_scene, record
from mcore_orc.cli import SIM_EXCLUSIONS
from mcore_orc.twin import validator
from mcore_orc.twin.planner import rrt_connect
from mcore_orc.twin.validator import Twin
from queries import planner_queries

from mcore_twin_native import NativeTwin, _core

LOCATIONS = {"fork": "FLANGE", "scribe": "RCK:1", "probe": "RCK:2", "dispense": "RCK:3", "nozzle": "RCK:4"}
OUT = Path(__file__).with_name("results.json")


def timed(fn, *args, **kwargs):
    t = time.perf_counter()
    r = fn(*args, **kwargs)
    return time.perf_counter() - t, r


def signature(r):
    """What must agree: verdict, messages, and per pair the status, the rule and any positive distance (0.02 mm)."""
    pairs = {(p.a, p.b, p.b_part if p.b == "SELF" else ""): (p.status, p.rule_mm, p.distance_mm)
             for p in r.min_by_pair}
    return r.ok, r.status, r.messages, pairs, sorted((p.a, p.b) for p in r.violations)


def agree(a, b) -> bool:
    x, y = signature(a), signature(b)
    if (x[0], x[1], x[2], x[4]) != (y[0], y[1], y[2], y[4]) or x[3].keys() != y[3].keys():
        return False
    return all(v[:2] == y[3][k][:2] and (v[2] <= 0 or abs(v[2] - y[3][k][2]) <= 0.02) for k, v in x[3].items())


def bench_check_path(calls):
    variants = {"Python + FCL": None, "C++ + Coal, straight port": {"prune": False},
                "C++ + Coal, early exit": {}, "C++ + Coal, early exit, 2 threads": {"threads": 2}}
    times, results = {}, {}
    for name, kw in variants.items():
        twin = Twin(exclusions=calls[0]["exclusions"])
        check = twin.check_path if kw is None else NativeTwin(twin, **kw).check_path
        times[name], results[name] = [], []
        for c in calls:
            apply_scene(twin, c)
            dt, r = timed(check, **c["kwargs"])
            times[name].append(dt)
            results[name].append(r)
        print(name, round(sum(times[name]), 1), "s", flush=True)
    ref = results["Python + FCL"]
    mismatches = {n: sum(not agree(a, b) for a, b in zip(ref, r)) for n, r in results.items() if n != "Python + FCL"}
    return {"seconds": times, "calls": len(calls), "mismatched_calls": mismatches,
            "samples": [int(r.messages[0].split()[0]) for r in ref]}


def bench_engine(calls, n_paths: int = 60):
    """The same distance queries the Python checker makes, answered by python-fcl and by Coal (no early exit)."""
    log = []
    original = fcl.distance

    def spy(a, b, *args):
        log.append((a, b, a.getRotation().copy(), a.getTranslation().copy(), b.getRotation().copy(),
                    b.getTranslation().copy()))
        return original(a, b, *args)

    twin = Twin(exclusions=calls[0]["exclusions"])
    meshes: dict[int, object] = {}
    geoms: dict[int, tuple] = {}
    real_bvh = validator._bvh

    def keep_bvh(v, f):
        m = real_bvh(v, f)
        geoms[id(m)] = (v, f)
        return m

    real_object = fcl.CollisionObject
    owner: dict[int, int] = {}

    def keep_object(geom, *args):
        o = real_object(geom, *args)
        owner[id(o)] = id(geom)
        keep.append(o)
        return o

    keep: list = []
    validator._bvh, fcl.CollisionObject = keep_bvh, keep_object
    try:
        twin = Twin(exclusions=calls[0]["exclusions"])
        fcl.distance = spy
        for c in calls[:n_paths]:
            apply_scene(twin, c)
            twin.check_path(**c["kwargs"])
    finally:
        validator._bvh, fcl.CollisionObject, fcl.distance = real_bvh, real_object, original

    def coal_mesh(obj):
        g = owner[id(obj)]
        if g not in meshes:
            v, f = geoms[g]
            meshes[g] = _core.mesh(v.astype(float), f.astype("int64"))
        return meshes[g]

    def mat(r, t):
        import numpy as np

        m = np.eye(4)
        m[:3, :3], m[:3, 3] = r, t
        return m

    usable = [q for q in log if id(q[0]) in owner and id(q[1]) in owner and owner[id(q[0])] in geoms
              and owner[id(q[1])] in geoms]
    ours = [(coal_mesh(a), mat(ra, ta), coal_mesh(b), mat(rb, tb)) for a, b, ra, ta, rb, tb in usable]
    req, res_t = fcl.DistanceRequest, fcl.DistanceResult
    t = 0.0
    for a, b, ra, ta, rb, tb in usable:
        a.setTransform(fcl.Transform(ra, ta))
        b.setTransform(fcl.Transform(rb, tb))
        t0 = time.perf_counter()
        fcl.distance(a, b, req(), res_t())
        t += time.perf_counter() - t0
    t_coal, _ = timed(lambda: [_core.distance(*q) for q in ours])
    return {"queries": len(usable), "of": len(log), "seconds": {"python-fcl": t, "Coal 3.0.3": t_coal}}


def bench_planner():
    twin = Twin(exclusions=SIM_EXCLUSIONS)
    twin.sync_tools(LOCATIONS)
    native = {"C++ + Coal, straight port": NativeTwin(twin, prune=False), "C++ + Coal, early exit": NativeTwin(twin)}
    rows = []
    for a, b, tool, wafer in planner_queries(twin):
        row = {"seconds": {}}
        twin._pose_cache.clear()
        twin.selfcheck._cache.clear()
        row["seconds"]["Python + FCL"], ref = timed(rrt_connect, twin, a, b, tool, wafer, iters=300, step=10.0)
        for name, nv in native.items():
            row["seconds"][name], got = timed(nv.rrt_connect, a, b, tool, wafer, iters=300, step=10.0)
            row.setdefault("same_path", {})[name] = got == ref
        row["found"] = ref is not None
        rows.append(row)
        print(row, flush=True)
    return rows


def main():
    calls = record()
    cpu = platform.processor() or platform.machine()
    info = Path("/proc/cpuinfo")
    if info.exists():
        cpu = next((ln.split(":", 1)[1].strip() for ln in info.read_text().splitlines() if "model name" in ln), cpu)
    out = {"machine": {"cpu": cpu, "cores": os.cpu_count(), "system": platform.system(),
                       "arch": platform.machine(), "python": platform.python_version()},
           "recipe": "tv1, slot 1", "repo": str(ORCH.name)}
    out["check_path"] = bench_check_path(calls)
    OUT.write_text(json.dumps(out, indent=1))
    out["engine"] = bench_engine(calls)
    print(out["engine"], flush=True)
    OUT.write_text(json.dumps(out, indent=1))
    out["planner"] = bench_planner()
    OUT.write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
