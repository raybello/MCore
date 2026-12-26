#!/usr/bin/env python3
"""Phase 4: train one generation of ``MCoreArmTransit-v0`` with RSL-RL PPO and a Lagrangian cost multiplier.

Plane: [MCORE-266](https://plane.raybello.com/voltpak/browse/MCORE-266/) (SW-ORC)

Asymmetric actor-critic PPO (rsl_rl 3.1.2, ``p4_spec.PPO``); the reward the learner sees is the CMDP reward minus
lambda x the summed CMDP cost, and lambda is updated once per iteration from the mean episode cost
(``p4_spec.Lagrangian``, cost limit 0). Runs in resumable chunks: ``--iterations`` more iterations from the newest
checkpoint of ``--run`` (or from ``--init``, the previous generation's policy). Every iteration appends a line to
``<run>/metrics.jsonl``: reward, cost, lambda, success / collision / violation / drop rates, smallest clearance, max
slip and tilt, cycle time of the successful episodes, env-steps/s, GPU-hours.

    set CUDA_VISIBLE_DEVICES=0
    C:\\venvs\\mcore-isaac\\Scripts\\python.exe scripts\\p4_train.py --gen 0 --iterations 200 --run .work\\p4\\gen0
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


def train_cfg(seed: int, ppo_overrides: dict | None = None) -> dict:
    from mcore_isaac_rl import p4_spec as S
    P = dict(S.PPO)
    if ppo_overrides:
        P.update(ppo_overrides)
    return {
        "num_steps_per_env": P["num_steps_per_env"], "save_interval": 50, "seed": seed,
        "obs_groups": {"policy": ["policy"], "critic": ["critic"]},
        "policy": {"class_name": "ActorCritic", "actor_obs_normalization": True, "critic_obs_normalization": True,
                   "actor_hidden_dims": P["actor_hidden"], "critic_hidden_dims": P["critic_hidden"],
                   "activation": P["activation"], "init_noise_std": P["init_noise_std"]},
        "algorithm": {"class_name": "PPO", "num_learning_epochs": P["num_learning_epochs"],
                      "num_mini_batches": P["num_mini_batches"], "clip_param": P["clip_param"], "gamma": P["gamma"],
                      "lam": P["lam"], "value_loss_coef": P["value_loss_coef"], "entropy_coef": P["entropy_coef"],
                      "learning_rate": P["learning_rate"], "max_grad_norm": P["max_grad_norm"],
                      "schedule": P["schedule"], "desired_kl": P["desired_kl"]},
        "logger": "tensorboard",
    }


def summarize(st: dict | None) -> dict:
    if st is None or len(st["steps"]) == 0:
        return {"episodes": 0}
    n = len(st["steps"])
    succ = st["success"] > 0
    w = st["wafer"] > 0
    out = {"episodes": n, "success": float(succ.double().mean()), "violation": float(st["violation"].mean()),
           "collision": float(st["red"].mean()), "drop": float(st["drop"].mean()),
           "slip_fail": float(st["slip_fail"].mean()), "mean_cost": float(st["cost"].mean()),
           "cost_rate": float((st["cost"] > 0).double().mean()),
           "gate_active_share": float(st["gate_steps"].sum() / max(1.0, float(st["steps"].sum()))),
           "cost_rate_by_term": {k[2:]: round(float(st[k].mean()), 4) for k in st if k.startswith("c_")},
           "min_clear_mm": (float(st["min_clear"][st["min_clear"] < 1e9].min())
                            if (st["min_clear"] < 1e9).any() else None),
           "max_slip_mm": float(st["max_slip"].max()),
           "max_tilt_wafer_deg": float(st["max_tilt"][w].max()) if w.any() else 0.0,
           "vac_loss_episodes": int(st["vac_loss"].sum())}
    out["cycle_s"] = float(st["steps"][succ].mean() / 20.0) if succ.any() else None
    import torch

    from mcore_isaac_rl import cmdp_spec as C
    for k in ("best_qerr", "final_qerr", "start_qerr", "final_tcp_mm", "track_max_deg", "ref_progress"):
        v = st[k][torch.isfinite(st[k])]
        if len(v):
            q = torch.quantile(v.double(), torch.tensor([0.1, 0.5, 0.9], dtype=torch.float64))
            out[k] = [round(float(x), 3) for x in q]
    names = {0: "time_out", 1: "success", 2: "slip", 3: "drop", 4: "interlock"}
    causes: dict[str, int] = {}
    for c in st["cause"].tolist():
        c = int(c)
        name = names.get(c) or ("viol:" + C.BARRIER_CLASSES[c - 10].name if c >= 10 else str(c))
        causes[name] = causes.get(name, 0) + 1
    out["causes"] = {k: round(v / n, 4) for k, v in sorted(causes.items(), key=lambda x: -x[1])}
    return out


def speed_only_init(src: Path, run: Path) -> Path:
    """A residual policy's checkpoint (7 outputs: 6 offsets + speed) cut to the speed output (owner decision
    2026-12-20, Gen 3 / 4): the actor's last layer row 6, its std entry 6; everything else unchanged."""
    import torch
    ck = torch.load(str(src), map_location="cpu", weights_only=False)
    sd = ck["model_state_dict"]
    last = max((k for k in sd if k.startswith("actor.") and k.endswith(".weight")), key=lambda k: int(k.split(".")[1]))
    if sd[last].shape[0] == 1:
        return src
    b = last[:-len("weight")] + "bias"
    sd[last], sd[b] = sd[last][6:7].clone(), sd[b][6:7].clone()
    for k in ("std", "log_std"):
        if k in sd and sd[k].shape[0] == 7:
            sd[k] = sd[k][6:7].clone()
    out = run / f"init_speed_only_{src.stem}.pt"
    torch.save(ck, out)
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--gen", type=int, required=True)
    ap.add_argument("--iterations", type=int, required=True, help="iterations in this chunk")
    ap.add_argument("--run", type=Path, required=True, help="run directory (metrics, state.json)")
    ap.add_argument("--ckpt-dir", type=Path, default=None, help="checkpoint directory (default: --run)")
    ap.add_argument("--ppo-json", type=Path, default=None, help="optional JSON with ppo / lagrangian overrides")
    ap.add_argument("--init", type=Path, default=None, help="policy checkpoint to start from (previous generation)")
    ap.add_argument("--num_envs", type=int, default=None)
    ap.add_argument("--seed", type=int, default=266)
    ap.add_argument("--store", type=Path, nargs="+", required=True, help="reference store files (p4_refs.py)")
    args = ap.parse_args()
    from mcore_isaac_rl.framework.hashes import check_jsonl_hashes
    check_jsonl_hashes(args.store)
    from isaaclab.app import AppLauncher

    app = AppLauncher({"headless": True}).app
    try:
        import torch
        from isaaclab_rl.rsl_rl import RslRlVecEnvWrapper
        from rsl_rl.runners import OnPolicyRunner

        from mcore_isaac_rl import p4_spec as S
        from mcore_isaac_rl.rl.transit_env import MCoreArmTransitEnv, make_cfg

        torch.manual_seed(args.seed)
        run = args.run.resolve()
        run.mkdir(parents=True, exist_ok=True)
        ckpt_dir = args.ckpt_dir.resolve() if args.ckpt_dir is not None else run
        ckpt_dir.mkdir(parents=True, exist_ok=True)
        overrides = json.loads(args.ppo_json.read_text(encoding="utf-8")) if args.ppo_json else {}
        ppo_ov = overrides.get("ppo") or {}
        lag_ov = overrides.get("lagrangian") or {}
        ckpts = sorted(ckpt_dir.glob("model_*.pt"), key=lambda p: int(p.stem.split("_")[1]))
        state_p = run / "state.json"
        default_lam = float(lag_ov.get("lam", S.Lagrangian().lam))
        state = (
            json.loads(state_p.read_text())
            if state_p.exists()
            else {"gpu_s": 0.0, "lam": default_lam, "iteration": 0}
        )
        lag_kw = {k: v for k, v in lag_ov.items() if k in ("floor", "kp", "ki", "leak", "lam_max", "limit")}
        lag = S.Lagrangian(lam=min(float(state["lam"]), float(lag_kw.get("lam_max", S.Lagrangian().lam_max))),
                           integral=float(state.get("lam_integral", 0.0)), **lag_kw)
        n_env = args.num_envs or int(ppo_ov.get("num_envs", S.PPO["num_envs"]))
        env = MCoreArmTransitEnv(make_cfg(args.gen, n_env, seed=args.seed + state["iteration"], store=args.store))
        env.lam = lag.lam
        env.sampler.max_goal_dist_deg = float(state.get("goal_dist_deg", env.sampler.max_goal_dist_deg))
        venv = RslRlVecEnvWrapper(env)
        metrics_p = run / "metrics.jsonl"

        class P4Runner(OnPolicyRunner):
            def log(self, locs, width=80, pad=35):
                super().log(locs, width, pad)
                st = summarize(env.core.pop_stats())
                if st.get("episodes", 0):
                    env.lam = lag.update(st["cost_rate"])
                    if args.gen == 0 and st["success"] > 0.6:   # Gen 0 distance curriculum
                        env.sampler.max_goal_dist_deg = min(180.0, env.sampler.max_goal_dist_deg * 1.15)
                state["goal_dist_deg"] = env.sampler.max_goal_dist_deg
                it_s = locs["collection_time"] + locs["learn_time"]
                state["gpu_s"] += it_s
                state["iteration"] = int(locs["it"]) + 1
                state["lam"] = lag.lam
                state["lam_integral"] = lag.integral
                st["gravity_only_episodes"] = env.sampler.gravity_only_episodes
                rec = {"it": int(locs["it"]), "gen": args.gen, "lambda": lag.lam,
                       "goal_dist_deg": env.sampler.max_goal_dist_deg,
                       "reward_mean": float(sum(locs["rewbuffer"]) / max(1, len(locs["rewbuffer"]))),
                       "len_mean": float(sum(locs["lenbuffer"]) / max(1, len(locs["lenbuffer"]))),
                       "env_steps_per_s": round(self.num_steps_per_env * env.num_envs / max(it_s, 1e-6), 1),
                       "gpu_hours": round(state["gpu_s"] / 3600.0, 4),
                       "noise_std": float(self.alg.policy.action_std.mean()), **st}
                with metrics_p.open("a") as f:
                    f.write(json.dumps(rec) + "\n")
                state_p.write_text(json.dumps(state))

            def save(self, path, infos=None):
                super().save(path, dict(infos or {}, lam=lag.lam, gen=args.gen))

        runner = P4Runner(venv, train_cfg(args.seed, ppo_ov), log_dir=str(ckpt_dir), device=str(env.device))
        if ckpts:
            runner.load(str(ckpts[-1]))
            runner.current_learning_iteration = int(ckpts[-1].stem.split("_")[1]) + 1
            print(f"resumed {ckpts[-1].name} (lambda {lag.lam:.3f})", flush=True)
        elif args.init is not None:
            init = args.init
            if not S.generation(args.gen).residual:   # speed only: keep the speed row of a 7-output actor
                init = speed_only_init(args.init, ckpt_dir)
            runner.load(str(init), load_optimizer=False)
            print(f"initialised from {args.init}", flush=True)
        t0 = time.time()
        runner.learn(num_learning_iterations=args.iterations, init_at_random_ep_len=not ckpts and args.init is None)
        print(f"chunk done: {args.iterations} iterations in {(time.time() - t0) / 60:.1f} min", flush=True)
    except Exception:  # noqa: BLE001 - print it: os._exit below would hide it
        import traceback
        traceback.print_exc()
        sys.stdout.flush()
        sys.stderr.flush()
        os._exit(1)
    finally:
        sys.stdout.flush()
        os._exit(0)   # Kit's app.close() can hang on Windows; checkpoints and metrics are written
    _ = app


if __name__ == "__main__":
    main()
