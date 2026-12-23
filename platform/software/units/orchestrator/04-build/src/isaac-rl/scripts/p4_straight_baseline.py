#!/usr/bin/env python3
"""Phase 4 straight-line baseline: how often the straight joint line between two random valid poses is twin-clean.

Plane: [MCORE-266](https://plane.raybello.com/voltpak/browse/MCORE-266/) (SW-ORC)

The Gen 0 stall evidence (coordinator decision C+A, 2026-12-20). Random collision-free poses of the Gen 0 minimal
cell (stations absent; structure, walls, deck, self) per tool, pairs with the goal within ``D`` deg (largest joint)
as the Gen 0 sampler drew them. The kinematic ``TransitCore`` (GPU evaluator, no PhysX) then follows the straight
joint line with no residual at full speed. Success = goal reached with no twin violation on the way; the first
violated rule class is recorded. At the stall (it 20-50, D 92 deg) the trained policy reached 56 % while this line
reached 64 %: the policy had learned no detours.

    set CUDA_VISIBLE_DEVICES=0
    C:\\venvs\\mcore-isaac\\Scripts\\python.exe scripts\\p4_straight_baseline.py
"""
from __future__ import annotations

import argparse
import collections
import json
import math
import os
import sys
import time
from pathlib import Path

os.environ.setdefault("CUDA_VISIBLE_DEVICES", "0")
HERE = Path(__file__).resolve().parent
PKG = HERE.parent
sys.path.insert(0, str(PKG))

DISTANCES = (30.0, 60.0, 92.0, 120.0, 150.0, 180.0)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--json", type=Path, default=PKG / "benchmarks" / "p4_straight_baseline.json")
    ap.add_argument("--pairs", type=int, default=512)
    ap.add_argument("--seed", type=int, default=266)
    a = ap.parse_args()
    import numpy as np
    import torch

    from mcore_isaac_rl import cmdp_spec as C
    from mcore_isaac_rl import p4_spec as S
    from mcore_isaac_rl.gpu.clearance import GpuClearanceEvaluator
    from mcore_isaac_rl.gpu.cmdp_core import CoreConfig
    from mcore_isaac_rl.gpu.transit_core import ACTION_DIM, TransitConfig, TransitCore
    from mcore_isaac_rl.rl.tasks import STRUCTURE_GROUPS, TOOLS, random_loc
    from mcore_isaac_rl.twin_pack import load_twin_pack
    from mcore_isaac_rl.twin_rules import load_twin_rules

    t0 = time.time()
    rules = load_twin_rules()
    ev = GpuClearanceEvaluator(load_twin_pack(rules=rules), rules)
    dev, t = ev.device, ev.tables_np
    f64 = dict(dtype=torch.float64, device=dev)
    rng = np.random.default_rng(a.seed)
    stations = ev.rules.config.get("stations", {})
    station_units = [u for u in t.unit_names if stations.get(u, "ARM") not in STRUCTURE_GROUPS]
    q_lo, q_hi = ev.q_lo.cpu().numpy(), ev.q_hi.cpu().numpy()

    def absent_for(loc):
        x = np.zeros(len(t.unit_names), bool)
        for name, tu in ev.rules.config.get("tool_units", {}).items():
            if loc.get(name) != tu["at"] and tu["unit"] in t.unit_names:
                x[t.unit_names.index(tu["unit"])] = True
        for u in station_units:
            x[t.unit_names.index(u)] = True
        return x

    pools = {}
    for ti in range(3):
        loc = random_loc(ti)
        out = []
        while sum(len(x) for x in out) < 2000:
            q = S.random_q(rng, 2048, q_lo, q_hi)
            st = [{"q_deg": list(x), "tool": TOOLS[ti], "wafer": False, "own_station": ["RCK"],
                   "absent": [u for u, f in zip(t.unit_names, absent_for(loc)) if f]} for x in q]
            res = ev.evaluate(ev.scene(st))
            out.append(q[((res.status == 0) & ~res.in_band).cpu().numpy()])
        pools[ti] = np.concatenate(out)[:2000]

    rows = {}
    E = a.pairs
    for D in DISTANCES:
        tool_i = rng.integers(0, 3, E)
        q0s, q1s = [], []
        for ti in tool_i:
            pool = pools[int(ti)]
            q0 = pool[rng.integers(len(pool))]
            cand = pool[rng.integers(len(pool), size=256)]
            near = cand[np.abs(cand - q0).max(1) <= D]
            if len(near):
                q1 = near[0]
            else:
                c = cand[0]
                q1 = q0 + (c - q0) * D / max(1e-9, np.abs(c - q0).max())
            q0s.append(q0)
            q1s.append(q1)
        core = TransitCore(ev, CoreConfig(num_envs=E), TransitConfig(episode_steps=200))
        core.dt = 1.0 / S.CONTROL_HZ
        core.act = type(core.act)(core.act.joint_speed_cap_rad_s, core.dt, core.act.filter_alpha)
        q0 = torch.as_tensor(np.radians(q0s), **f64)
        q1 = torch.as_tensor(np.radians(q1s), **f64)
        tool = torch.as_tensor(tool_i, device=dev)
        absent = torch.as_tensor(np.stack([absent_for(random_loc(int(ti))) for ti in tool_i]), device=dev)
        own = torch.zeros(E, len(t.station_names), dtype=torch.bool, device=dev)
        own[:, t.station_names.index("RCK")] = True
        z = torch.zeros(E, **f64)
        core.reset_transit(torch.arange(E, device=dev), q0, q1, tool, torch.zeros(E, dtype=torch.bool, device=dev),
                           torch.zeros(E, 4, **f64), own, absent, torch.full((E,), 0.25, **f64),
                           torch.ones(E, dtype=torch.bool, device=dev), torch.full((E,), 9.6e-3, **f64),
                           torch.zeros(E, dtype=torch.long, device=dev), torch.full((E,), math.inf, **f64),
                           torch.zeros(E, 2, **f64), z, torch.zeros(E, 6, **f64), None)
        act = torch.zeros(E, ACTION_DIM, device=dev)
        act[:, 6] = 1.0
        alive = torch.ones(E, dtype=torch.bool, device=dev)
        succ = torch.zeros(E, dtype=torch.bool, device=dev)
        first = collections.Counter()
        for _ in range(200):
            out = core.update(core.command(act))
            cm = out["metrics"]["class_margin"]
            viol = out["terminated"]["violation"] & alive
            for e in viol.nonzero().flatten().tolist():
                bad = [C.BARRIER_CLASSES[j].name for j in range(cm.shape[1]) if cm[e, j] < 0
                       and C.BARRIER_CLASSES[j].name not in ("SIGMA_MIN", "SHUTTER_BAND")]
                first["+".join(bad) or "other"] += 1
            alive &= ~viol
            succ |= out["success"] & alive
            alive &= ~out["success"]
        n_viol = sum(first.values())
        rows[f"{D:g}"] = {"pairs": E, "success": round(float(succ.double().mean()), 4),
                          "violation": round(n_viol / E, 4),
                          "first_violation": {k: round(v / E, 4) for k, v in first.most_common()}}
        print(D, rows[f"{D:g}"]["success"], rows[f"{D:g}"]["violation"], flush=True)
    out = {"plane_item": "MCORE-266", "what": "straight joint line, Gen 0 minimal cell, GPU evaluator, kinematic core "
           "(no residual, full speed)", "seed": a.seed, "pairs_per_distance": E,
           "tools": "fork / none / docking, uniform", "goal_within_deg": list(DISTANCES), "by_distance": rows,
           "at_stall": {"policy_success": 0.56, "iterations": "20-50", "goal_dist_deg": 92,
                        "source": "runs/p4/gen0_stall/metrics.jsonl"},
           "wall_s": round(time.time() - t0, 1)}
    a.json.parent.mkdir(parents=True, exist_ok=True)
    a.json.write_text(json.dumps(out, indent=1))
    print(a.json)


if __name__ == "__main__":
    main()
