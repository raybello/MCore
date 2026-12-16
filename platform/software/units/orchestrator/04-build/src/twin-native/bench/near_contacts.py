"""Randomised parity and safety study near contacts (MCORE-54 PR #82 review).

Short paths around poses where something is close to its rule or touching: every hand-off and tool-change path
waypoint (with its station, lid open, seat or tool contact allowed, as the engine checks them) and random poses whose
smallest slack to a rule is within [-3, +5] mm. Each is perturbed by a few joint-space steps of 0.3, 1 and 3 deg.
Both twins (strict = the real cell, sim = with the simulation-only allowances). Every path is checked by Python and
by the native checker (pair by pair with memo and motion bound, on 1 and on 4 threads), and compared with
`differences` (parity) and `never_less` (native never reports less than Python).

    python bench/near_contacts.py [--random 300] [--json out.json]
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

ORCH = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ORCH / "02-design" / "orc"))

import mcore_orc.kinematics as K
import numpy as np
from mcore_orc import poses as P
from mcore_orc.cli import SIM_EXCLUSIONS
from mcore_orc.twin.validator import Twin

from mcore_twin_native import NativeTwin, differences, never_less

TOOLS_AT = {"fork": "FLANGE", "scribe": "RCK:1", "probe": "RCK:2", "dispense": "RCK:3", "nozzle": "RCK:4"}
LIDS = {"CTS-SPN": "CTS-SPN.lid", "WET-BNC": "WET-BNC.lid", "CUR-HOT": "CUR-HOT.lid"}
CASES = [("fork", False, None, False), ("fork", True, None, False), ("none", False, None, False),
         ("docking", False, None, False), (None, False, None, False)]


def handoff_cases():
    """(waypoints, tool, wafer, own, contact, lid) for every hand-off and tool-change segment."""
    out = []
    for st in P.handoffs():
        for kind in ("place", "pick"):
            try:
                plan = P.wafer_path(st, kind)
            except Exception as e:  # noqa: BLE001 - a station without that hand-off
                print(f"no {kind} path at {st}: {e}", file=sys.stderr)
                continue
            if not plan.ok:
                continue
            for seg in plan.segments:
                out.append((seg.q, "fork", seg.wafer, P.twin_station(st), "seat", LIDS.get(st)))
    for where in ["RCK:1", "RCK:2", "RCK:3", "RCK:4", "PRS-DCK"]:
        for kind in ("couple", "release"):
            plan = P.tool_path(where, kind)
            if plan.ok:
                for seg in plan.segments:
                    out.append((seg.q, "none" if kind == "couple" else "docking", False, P.twin_station(where), "tool",
                                None))
    return out


def near_random(twin: Twin, n: int, rng) -> list:
    lo, hi = np.degrees(K.Q_LO) + 8, np.degrees(K.Q_HI) - 8
    out, tries = [], 0
    while len(out) < n and tries < 40 * n:
        tries += 1
        q = np.clip(np.array(K.PARK_EXIT_DEG) + rng.normal(0, 45, 6), lo, hi) if tries % 2 else rng.uniform(lo, hi)
        q = [round(float(v), 3) for v in q]
        case = CASES[tries % len(CASES)]
        r = twin.check_pose(q, case[0], case[1])
        slack = min((p.distance_mm - (p.rule_mm if p.rule_mm > -1e9 else 0) for p in r.min_by_pair), default=99)
        if -3.0 <= slack <= 5.0:
            out.append((q, *case))
    return out


def perturbed(q, rng, sigma):
    a = np.asarray(q, float)
    return [list(a), [round(float(v), 3) for v in a + rng.normal(0, sigma, 6)],
            [round(float(v), 3) for v in a + rng.normal(0, sigma, 6)]]


def seat_only(ref, got) -> bool:
    """The difference is the seat rule only (native stricter than Python before MCORE-249): every pair that differs is one Python excused as
    designed seat contact (rule -inf) and native reports worse, and native reports everything else Python does."""
    a = {(p.a, p.b, p.b_part if p.b == "SELF" else ""): p for p in ref.min_by_pair}
    b = {(p.a, p.b, p.b_part if p.b == "SELF" else ""): p for p in got.min_by_pair}
    diff = [k for k in a.keys() & b.keys() if (a[k].status, a[k].rule_mm) != (b[k].status, b[k].rule_mm)]
    return a.keys() == b.keys() and bool(diff) and all(
        a[k].rule_mm == float("-inf") and {"ok": 0, "amber": 1, "red": 2}[b[k].status] >
        {"ok": 0, "amber": 1, "red": 2}[a[k].status] for k in diff) and never_less(ref, got)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--random", type=int, default=300)
    ap.add_argument("--json", default="")
    a = ap.parse_args()
    rng = np.random.default_rng(54)
    out = {"twins": {}}
    for name, excl in (("strict", ()), ("sim", SIM_EXCLUSIONS)):
        twin = Twin(exclusions=excl)
        twin.sync_tools(TOOLS_AT)
        natives = {"1 thread": NativeTwin(twin, threads=1), "4 threads": NativeTwin(twin, threads=4)}
        paths = []
        for q, tool, wafer, own, contact, lid in handoff_cases():
            paths.append((q, tool, wafer, own, contact, lid))  # the segment itself
            for sigma in (0.3, 1.0, 3.0):
                for k in range(0, len(q), max(1, len(q) // 3)):
                    paths.append((perturbed(q[k], rng, sigma), tool, wafer, own, contact, lid))
        for q, tool, wafer, own, contact in near_random(twin, a.random, rng):
            for sigma in (0.3, 1.0, 3.0):
                paths.append((perturbed(q, rng, sigma), tool, wafer, own, contact, None))
        stats = {"paths": len(paths), "samples": 0, "verdicts": {"ok": 0, "amber": 0, "red": 0},
                 "mismatched": {k: 0 for k in natives}, "seat_rule_only": {k: 0 for k in natives}, "unsafe": {k: 0 for k in natives}, "examples": []}
        t0 = time.time()
        for path, tool, wafer, own, contact, lid in paths:
            if lid:
                twin.set_articulation(lid, 1.0)
            ref = twin.check_path(path, tool, wafer, own, contact)
            stats["samples"] += int(ref.messages[0].split()[0])
            stats["verdicts"][ref.status] += 1
            for k, nt in natives.items():
                got = nt.check_path(path, tool, wafer, own, contact)
                d = differences(ref, got)
                if d:
                    stats["mismatched"][k] += 1
                    if seat_only(ref, got):
                        stats["seat_rule_only"][k] += 1
                    elif k == "1 thread":
                        stats.setdefault("other", []).append(
                            {"path": [[float(v) for v in q] for q in path], "tool": tool, "wafer": wafer, "own": own,
                             "contact": contact, "lid": lid, "diff": d[:6]})
                    if len(stats["examples"]) < 10:
                        stats["examples"].append({"variant": k, "path": path, "tool": tool, "own": own,
                                                  "contact": contact, "diff": d[:5]})
                if not never_less(ref, got):
                    stats["unsafe"][k] += 1
            if lid:
                twin.set_articulation(lid, 0.0)
        stats["seconds"] = round(time.time() - t0, 1)
        out["twins"][name] = stats
        print(name, json.dumps({k: v for k, v in stats.items() if k != "examples"}), flush=True)
        for e in stats["examples"]:
            print("  ", e, flush=True)
    if a.json:
        Path(a.json).write_text(json.dumps(out, indent=1))
    bad = sum(sum(s["unsafe"].values()) for s in out["twins"].values())
    sys.exit(2 if bad else 0)


if __name__ == "__main__":
    main()
