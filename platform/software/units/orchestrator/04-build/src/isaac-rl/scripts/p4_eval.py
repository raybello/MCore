#!/usr/bin/env python3
"""Phase 4: roll out a trained policy on a randomised batch and record every episode for the native check.

Plane: [MCORE-266](https://plane.raybello.com/voltpak/browse/MCORE-266/) (SW-ORC)

``--episodes`` envs of generation ``--gen`` run the deterministic policy (the actor mean) on the **held-out** pairs of
``--store`` (random pairs of another seed, every stored transit leg and every recipe transit leg, references planned
fresh by ``twin-native/bench/p4_refs.py`` for this evaluation; Gen 0: held-out proven straight pairs), one pair per
env in order (the set repeats when there are more envs than pairs), with the generation's DR and a seed different from
training, until each env has finished its first episode; every first episode is kept, so the batch is not biased
toward short episodes. Each record holds the scene (tool, wafer, tool locations, stations served,
lids, mu_s, vacuum, vacuum-loss time), the joint trajectory at every 20 Hz policy step (the PhysX joint state) and
the GPU outcome. ``twin-native/bench/policy_eval.py`` then checks every trajectory with ``mcore_twin_native`` and the
interval proof.

    set CUDA_VISIBLE_DEVICES=0
    C:\\venvs\\mcore-isaac\\Scripts\\python.exe scripts\\p4_eval.py --gen 0 --ckpt <model.pt> --episodes 1000 \\
        --out <dir> --store <heldout.jsonl>
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path

os.environ.setdefault("CUDA_VISIBLE_DEVICES", "0")
os.environ.setdefault("OMNI_KIT_ACCEPT_EULA", "YES")
HERE = Path(__file__).resolve().parent
PKG = HERE.parent
sys.path.insert(0, str(PKG))
sys.path.insert(0, str(HERE))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--gen", type=int, required=True)
    ap.add_argument("--ckpt", type=Path, required=True)
    ap.add_argument("--episodes", type=int, default=1000)
    ap.add_argument("--seed", type=int, default=9266)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--store", type=Path, nargs="+", required=True, help="held-out reference store (p4_refs.py)")
    args = ap.parse_args()
    from isaaclab.app import AppLauncher

    app = AppLauncher({"headless": True}).app
    try:
        import torch
        from isaaclab_rl.rsl_rl import RslRlVecEnvWrapper
        from p4_train import train_cfg
        from rsl_rl.runners import OnPolicyRunner

        from mcore_isaac_rl.rl.transit_env import MCoreArmTransitEnv, make_cfg

        env = MCoreArmTransitEnv(make_cfg(args.gen, args.episodes, seed=args.seed, record=True, store=args.store,
                                                   split="heldout"))
        ck = torch.load(str(args.ckpt), map_location=env.device, weights_only=False)
        env.lam = float(ck.get("infos", {}).get("lam", 0.0) if isinstance(ck.get("infos"), dict) else 0.0)
        venv = RslRlVecEnvWrapper(env)
        runner = OnPolicyRunner(venv, train_cfg(args.seed), log_dir=None, device=str(env.device))
        runner.load(str(args.ckpt), load_optimizer=False)
        policy = runner.get_inference_policy(device=env.device)
        env.records.clear()
        first: dict[int, dict] = {}
        obs = venv.get_observations()
        t0 = time.time()
        steps = 0
        with torch.inference_mode():
            while len(first) < env.num_envs and steps < 10 * env.max_episode_length:
                n_before = len(env.records)
                obs, _, _, _ = venv.step(policy(obs))
                steps += 1
                for rec in env.records[n_before:]:
                    first.setdefault(rec["env"], rec)
        recs = [first[i] for i in sorted(first)]
        args.out.mkdir(parents=True, exist_ok=True)
        meta = {"plane_item": "MCORE-266", "gen": args.gen, "ckpt": str(args.ckpt), "seed": args.seed,
                "store": [str(p) for p in args.store], "heldout_pairs": len(env.sampler.rows),
                "episodes": len(recs), "policy": "deterministic (actor mean)", "control_hz": 1.0 / env.step_dt,
                "wall_s": round(time.time() - t0, 1)}
        (args.out / "episodes.json").write_text(json.dumps({"meta": meta, "episodes": recs}))
        ok = sum(r["outcome"]["success"] > 0 for r in recs)
        print(json.dumps(dict(meta, gpu_success=ok / max(1, len(recs)))), flush=True)
    except Exception:  # noqa: BLE001 - print it: os._exit below would hide it
        import traceback
        traceback.print_exc()
        sys.stdout.flush()
        os._exit(1)
    finally:
        sys.stdout.flush()
        os._exit(0)
    _ = app


if __name__ == "__main__":
    main()
