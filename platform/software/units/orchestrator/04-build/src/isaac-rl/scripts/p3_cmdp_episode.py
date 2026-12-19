#!/usr/bin/env python3
"""Phase 3 CMDP core: a sample episode with barrier potentials, and env-step throughput (MCORE-265).

Plane: [MCORE-265](https://plane.raybello.com/voltpak/browse/MCORE-265/) (SW-ORC)

* **Episode**: env 0 follows a stored SW-ORC transit (``twin/data/transits.json``, fork with a wafer) with a
  waypoint-tracking controller as the "policy"; env 1 follows the same path with a joint-2 offset growing to
  ``--offset`` deg along it (an unsafe policy, the sign that brings the arm closer to the cell), so its barrier
  potentials rise and the episode ends at the first termination. Every step logs q, TCP, the per-class margins,
  the barrier potential, rewards, costs and
  terminations to ``outputs/p3/episode.json`` (rendered by ``render_p3_visuals.py``).
* **Throughput**: ``CmdpCore.step`` with random actions at 256 and 1024 envs, states drawn from the transits.

    set CUDA_VISIBLE_DEVICES=0
    C:\\venvs\\mcore-isaac\\Scripts\\python.exe scripts\\p3_cmdp_episode.py
"""
from __future__ import annotations

import argparse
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

import numpy as np  # noqa: E402
import torch  # noqa: E402

from mcore_isaac_rl.sources import find_repo_root  # noqa: E402
from mcore_isaac_rl.twin_pack import load_twin_pack  # noqa: E402
from mcore_isaac_rl.twin_rules import load_twin_rules  # noqa: E402

TRANSITS = "platform/software/units/orchestrator/02-design/orc/mcore_orc/twin/data/transits.json"


def legs(root: Path, want_wafer: bool = True) -> list[dict]:
    out = []
    for key, val in json.loads((root / TRANSITS).read_text())["legs"].items():
        k = json.loads(key)
        if k[0] != "fork" or bool(k[1]) != want_wafer:
            continue
        for entry in val:
            path = [entry[0]] + list(entry[2]) + [entry[1]]
            out.append({"path": path, "locations": dict(k[2]), "own": list(k[4]),
                        "arts": {(a if "." in a else f"{a}.lid"): float(v) for a, v in k[5]}})
    return out


def setup(core, ev, envs: list[dict], torch_dev) -> None:
    from mcore_isaac_rl.gpu.cmdp_core import LIDS

    E = len(envs)
    t = ev.tables_np
    own = torch.zeros(E, len(t.station_names), dtype=torch.bool, device=torch_dev)
    absent = torch.zeros(E, len(t.unit_names), dtype=torch.bool, device=torch_dev)
    lids = torch.zeros(E, len(LIDS), dtype=torch.float64, device=torch_dev)
    for i, e in enumerate(envs):
        for s in e["own"]:
            if s in t.station_names:
                own[i, t.station_names.index(s)] = True
        for name, tu in ev.rules.config.get("tool_units", {}).items():   # twin.sync_tools
            if e["locations"].get(name) != tu["at"] and tu["unit"] in t.unit_names:
                absent[i, t.unit_names.index(tu["unit"])] = True
        for j, k in enumerate(LIDS):
            lids[i, j] = e["arts"].get(k, 0.0)
    q0 = torch.as_tensor(np.radians([e["path"][0] for e in envs]), dtype=torch.float64, device=torch_dev)
    qg = torch.as_tensor(np.radians([e["path"][-1] for e in envs]), dtype=torch.float64, device=torch_dev)
    sc = ev.scene([{"q_deg": list(np.degrees(q.cpu().numpy())), "tool": "fork", "wafer": True} for q in qg])
    goal = ev.frames(sc)["_tcp"]
    core.reset(torch.arange(E, device=torch_dev), q0, goal, torch.zeros(E, dtype=torch.long, device=torch_dev),
               torch.ones(E, dtype=torch.bool, device=torch_dev), lids, own, absent)


def track(core, wps: list[torch.Tensor], idx: torch.Tensor) -> torch.Tensor:
    """Waypoint tracking: full speed toward the current waypoint, next one within 0.5 deg."""
    tgt = torch.stack([wps[e][min(int(idx[e]), len(wps[e]) - 1)] for e in range(len(wps))])
    err = tgt - core.q
    near = err.abs().amax(1) < math.radians(0.5)
    idx += near.long()
    return torch.clamp(err / core.act.dq_max_rad / 2.0, -1.0, 1.0)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", type=Path, default=PKG / "outputs" / "p3" / "episode.json")
    ap.add_argument("--bench", type=Path, default=PKG / "benchmarks" / "p3_cmdp_core.json")
    ap.add_argument("--leg", type=int, default=7)
    ap.add_argument("--offset", type=float, default=12.0)
    args = ap.parse_args()
    from mcore_isaac_rl.gpu.clearance import GpuClearanceEvaluator
    from mcore_isaac_rl.gpu.cmdp_core import CmdpCore, CoreConfig, obs_dims

    root = find_repo_root()
    rules = load_twin_rules(root)
    ev = GpuClearanceEvaluator(load_twin_pack(rules=rules), rules)
    dev = ev.device
    L = legs(root)
    leg = L[args.leg % len(L)]
    path0 = [torch.as_tensor(np.radians(q), dtype=torch.float64, device=dev) for q in leg["path"]]
    best = None
    for sign in (1.0, -1.0):   # pick the offset direction that lowers the clearance more
        bad = [q.clone() for q in path0]
        for i, q in enumerate(bad):
            q[1] += sign * math.radians(args.offset) * i / max(1, len(bad) - 1)
        sc = ev.scene([{"q_deg": list(np.degrees(q.cpu().numpy())), "tool": "fork", "wafer": True,
                        "own_station": leg["own"], "articulations": leg["arts"],
                        "absent": [tu["unit"] for n_, tu in ev.rules.config["tool_units"].items()
                                   if leg["locations"].get(n_) != tu["at"]]} for q in bad])
        m = float(ev.evaluate(sc).class_margin.amin().item())
        if best is None or m < best[0]:
            best = (m, bad)
    paths = [path0, best[1]]
    core = CmdpCore(ev, CoreConfig(num_envs=2, episode_steps=2000))
    setup(core, ev, [leg, leg], dev)
    idx = torch.zeros(2, dtype=torch.long, device=dev)
    alive = torch.ones(2, dtype=torch.bool, device=dev)
    log = []
    classes = [c.name for c in __import__("mcore_isaac_rl.cmdp_spec", fromlist=["x"]).BARRIER_CLASSES]
    for t in range(2000):
        a = track(core, paths, idx) * alive[:, None]
        out = core.step(a)
        m = out["metrics"]
        rec = {"t": round(t * core.dt, 4), "q_deg": torch.rad2deg(core.q).tolist(), "tcp": m["tcp"].tolist(),
               "barrier": m["barrier"].tolist(), "class_margin": m["class_margin"].tolist(),
               "status": m["res"].status.tolist(), "v_tcp": m["v_tcp"].tolist(), "eta": m["eta"].tolist(),
               "ke": m["ke"].tolist(), "reward": out["reward"]["total"].tolist(),
               "r_barrier": out["reward"]["barrier"].tolist(),
               "cost": {k: v.tolist() for k, v in out["cost"].items()},
               "terminated": {k: v.tolist() for k, v in out["terminated"].items()}, "alive": alive.tolist()}
        log.append(rec)
        alive &= ~out["terminated"]["any"]
        done = (idx >= torch.tensor([len(p_) for p_ in paths], device=dev)) | ~alive
        if bool(done.all()):
            break
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps({"leg": args.leg, "leg_meta": {k: leg[k] for k in ("own", "arts")},
                                    "classes": classes, "dt": core.dt, "offset_deg": args.offset, "log": log}))
    ends = [next((r["t"] for r in log if not r["alive"][e]), None) for e in range(2)]
    print(f"episode: {len(log)} steps, env0 terminated at {ends[0]}, env1 at {ends[1]}; "
          f"min barrier-class margin env0 {min(min(r['class_margin'][0]) for r in log):.2f}")
    # ---------------------------------------------------------------- throughput
    rows = []
    for n in (256, 1024):
        core = CmdpCore(ev, CoreConfig(num_envs=n))
        rng = np.random.default_rng(n)
        envs = [L[i] for i in rng.integers(0, len(L), n)]
        for e in envs:
            e = dict(e)
        setup(core, ev, envs, dev)
        for _ in range(3):
            core.step(torch.rand(n, 6, device=dev) * 2 - 1)
        torch.cuda.synchronize()
        torch.cuda.reset_peak_memory_stats()
        t0 = time.perf_counter()
        steps = 20
        for _ in range(steps):
            core.step(torch.rand(n, 6, device=dev) * 2 - 1)
        torch.cuda.synchronize()
        dt = (time.perf_counter() - t0) / steps
        rows.append({"envs": n, "s_per_step": round(dt, 4), "env_steps_per_s": round(n / dt, 1),
                     "torch_peak_mib": round(torch.cuda.max_memory_allocated() / 2**20, 1)})
        print(rows[-1], flush=True)
    a_dim, c_dim = obs_dims()
    args.bench.write_text(json.dumps({"plane_item": "MCORE-265", "gpu": torch.cuda.get_device_name(0),
                                      "obs_dims": {"actor": a_dim, "critic": c_dim}, "action_dim": 6,
                                      "control_dt_s": core.dt, "throughput": rows,
                                      "note": "states from the stored transits (fork + wafer), random actions; "
                                              "kinematic joint integration (no PhysX); includes the full twin-rule "
                                              "evaluation every step"}, indent=1))


if __name__ == "__main__":
    main()
