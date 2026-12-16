#!/usr/bin/env python3
"""Run a command and sample CPU and memory of its whole process tree once per second (system-requirements.md).

    python3 docs/software/measure/sample_proc.py --out result.json -- <command ...>

Reports wall time, mean and peak CPU (% of one core, summed over the tree), peak and mean RSS (MiB) of the tree, and
from getrusage the CPU seconds (user, system) and the peak RSS of the largest waited-for child.
Uses `ps` only (macOS and Linux), so it needs no extra package.
"""
from __future__ import annotations

import argparse
import json
import resource
import signal
import subprocess
import sys
import time


def tree(root: int) -> list[int]:
    out = subprocess.run(["ps", "-A", "-o", "pid=,ppid="], capture_output=True, text=True).stdout
    kids: dict[int, list[int]] = {}
    for line in out.splitlines():
        p, pp = (int(x) for x in line.split())
        kids.setdefault(pp, []).append(p)
    pids, todo = [], [root]
    while todo:
        p = todo.pop()
        pids.append(p)
        todo += kids.get(p, [])
    return pids


def sample(pids: list[int]) -> tuple[float, float]:
    out = subprocess.run(["ps", "-o", "%cpu=,rss=", "-p", ",".join(map(str, pids))], capture_output=True,
                         text=True).stdout
    cpu = rss = 0.0
    for line in out.splitlines():
        c, r = line.split()
        cpu += float(c)
        rss += float(r) / 1024.0
    return cpu, rss


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--interval", type=float, default=1.0)
    ap.add_argument("--series", default="", help="also write every sample as CSV: unix time, cpu %%, rss MiB")
    ap.add_argument("cmd", nargs=argparse.REMAINDER)
    a = ap.parse_args()
    cmd = a.cmd[1:] if a.cmd and a.cmd[0] == "--" else a.cmd
    t0 = time.monotonic()
    proc = subprocess.Popen(cmd)
    signal.signal(signal.SIGTERM, lambda *_: proc.terminate())
    cpus, rsss = [], []
    series = open(a.series, "w") if a.series else None
    while proc.poll() is None:
        try:
            c, r = sample(tree(proc.pid))
            cpus.append(c)
            rsss.append(r)
            if series:
                series.write(f"{time.time():.1f},{c:.1f},{r:.1f}\n")
                series.flush()
        except Exception:  # noqa: BLE001 - a process may exit between ps calls
            pass
        time.sleep(a.interval)
    ru = resource.getrusage(resource.RUSAGE_CHILDREN)
    maxrss_mib = ru.ru_maxrss / (1024 * 1024 if sys.platform == "darwin" else 1024)  # bytes on macOS, KiB on Linux
    res = {"cmd": cmd, "cpu_user_s": round(ru.ru_utime, 1), "cpu_sys_s": round(ru.ru_stime, 1),
           "maxrss_largest_child_mib": round(maxrss_mib, 1), "exit": proc.returncode, "wall_s": round(time.monotonic() - t0, 1), "samples": len(cpus),
           "cpu_mean_pct": round(sum(cpus) / max(len(cpus), 1), 1), "cpu_peak_pct": round(max(cpus, default=0), 1),
           "rss_peak_mib": round(max(rsss, default=0), 1), "rss_mean_mib": round(sum(rsss) / max(len(rsss), 1), 1)}
    with open(a.out, "w") as f:
        json.dump(res, f, indent=1)
    print(json.dumps(res))
    return proc.returncode


if __name__ == "__main__":
    sys.exit(main())
