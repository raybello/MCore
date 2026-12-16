"""Record the corpus once and keep the Python checker's answers, so native variants are timed and compared without
re-running the simulation or the Python checker each time.

    python bench/reference.py            # writes $MCORE_BENCH_CACHE (default bench/.cache/) corpus.pkl, python.pkl

`python.pkl` holds, per call, the Python CheckResult and its time, measured with a fresh Twin whose memo caches fill
as they do in a real simulated run (the same protocol as run_bench.py).
"""
from __future__ import annotations

import os
import pickle
import time
from pathlib import Path

from corpus import apply_scene, record
from mcore_orc.twin.validator import Twin

CACHE = Path(os.environ.get("MCORE_BENCH_CACHE", Path(__file__).with_name(".cache")))


def corpus() -> list[dict]:
    p = CACHE / "corpus.pkl"
    if p.exists():
        return pickle.loads(p.read_bytes())
    CACHE.mkdir(parents=True, exist_ok=True)
    calls = record()
    p.write_bytes(pickle.dumps(calls))
    return calls


def python_reference(calls: list[dict]) -> tuple[list[float], list]:
    p = CACHE / "python.pkl"
    if p.exists():
        d = pickle.loads(p.read_bytes())
        return d["seconds"], d["results"]
    twin = Twin(exclusions=calls[0]["exclusions"])
    times, results = [], []
    for c in calls:
        apply_scene(twin, c)
        t = time.perf_counter()
        results.append(twin.check_path(**c["kwargs"]))
        times.append(time.perf_counter() - t)
    p.write_bytes(pickle.dumps({"seconds": times, "results": results}))
    return times, results


if __name__ == "__main__":
    calls = corpus()
    secs, _ = python_reference(calls)
    print(f"{len(calls)} calls, Python + FCL {sum(secs):.1f} s")
