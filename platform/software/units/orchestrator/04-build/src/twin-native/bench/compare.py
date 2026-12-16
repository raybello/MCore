"""Time one native variant on the corpus and compare every call with the cached Python answers.

    python bench/compare.py                      # default NativeTwin()
    python bench/compare.py --threads 4 --no-memo --name "..." --json out.json

Parity: verdict, messages, per pair status, rule and positive distance (0.02 mm), the violation keys
(`run_bench.agree`). Safety: the native violation set is never smaller than Python's and the native verdict is never
better (a call where native passes and Python refuses is a blocker and makes the script exit 2).
"""
from __future__ import annotations

import argparse
import json
import sys
import time

from corpus import apply_scene
from mcore_orc.twin.validator import Twin
from reference import corpus, python_reference

from mcore_twin_native import NativeTwin, differences, never_less


def run(kw: dict, calls, ref, repeat: int = 1):
    twin = Twin(exclusions=calls[0]["exclusions"])
    nt = NativeTwin(twin, **kw)
    best = None
    for _ in range(repeat):
        nt.clear_cache() if hasattr(nt, "clear_cache") else None
        secs, res = [], []
        for c in calls:
            apply_scene(twin, c)
            t = time.perf_counter()
            res.append(nt.check_path(**c["kwargs"]))
            secs.append(time.perf_counter() - t)
        if best is None or sum(secs) < sum(best[0]):
            best = (secs, res)
    secs, res = best
    mism = [i for i, (a, b) in enumerate(zip(ref, res)) if differences(a, b)]
    unsafe = [i for i, (a, b) in enumerate(zip(ref, res)) if not never_less(a, b)]
    for i in mism[:5]:
        print(i, differences(ref[i], res[i])[:5], file=sys.stderr)
    return secs, mism, unsafe, nt.stats()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--threads", type=int, default=1)
    ap.add_argument("--no-prune", action="store_true")
    ap.add_argument("--no-memo", action="store_true")
    ap.add_argument("--by-pose", action="store_true", help="the pose-by-pose early exit of PR #82")
    ap.add_argument("--limit", type=int, default=0, help="first N calls only")
    ap.add_argument("--repeat", type=int, default=1)
    ap.add_argument("--name", default="")
    ap.add_argument("--json", default="")
    a = ap.parse_args()
    calls = corpus()
    py_secs, ref = python_reference(calls)
    if a.limit:
        calls, ref, py_secs = calls[:a.limit], ref[:a.limit], py_secs[:a.limit]
    kw = {"threads": a.threads, "prune": not a.no_prune, "memo": not a.no_memo,
          "by_pose": a.by_pose}
    secs, mism, unsafe, stats = run(kw, calls, ref, a.repeat)
    out = {"name": a.name or json.dumps(kw), "kwargs": kw, "calls": len(calls), "python_s": round(sum(py_secs), 2),
           "native_s": round(sum(secs), 2), "ratio": round(sum(py_secs) / sum(secs), 2),
           "mismatched": mism, "unsafe": unsafe, "stats": stats, "seconds": secs}
    print(json.dumps({k: v for k, v in out.items() if k != "seconds"}))
    if a.json:
        with open(a.json, "w") as f:
            json.dump(out, f)
    sys.exit(2 if unsafe else (1 if mism else 0))


if __name__ == "__main__":
    main()
