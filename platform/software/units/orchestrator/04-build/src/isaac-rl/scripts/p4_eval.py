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
    ap.add_argument("--corner-dv", type=float, default=None, help="corner joint-velocity jump limit [rad/s] (study)")
    ap.add_argument("--ff-error", choices=["on", "off"], default=None, help="feedforward model errors (study)")
    ap.add_argument("--gate-scale", type=float, default=None, help="heuristic gate scale [mm] (study)")
    ap.add_argument("--gate-mode", choices=["provable", "heuristic", "off"], default=None, help="margin gate (study)")
    ap.add_argument("--gate-self", choices=["global", "pair"], default=None,
                    help="self-pair bound of the margin-bound gate (MCORE-274: per-pair S_pair; default global 2 S)")
    ap.add_argument("--gate-refine", type=float, default=None,
                    help="evaluator refine margin of the gate profile [mm] (MCORE-274 study; default 5)")
    ap.add_argument("--plant-dr", choices=["on", "off"], default=None, help="joint friction / damping DR (study)")
    ap.add_argument("--ff-scale", type=float, default=None, help="fixed feedforward scale (drive-accuracy study)")
    ap.add_argument("--settle", choices=["on", "off"], default=None, help="settle integral (default: speed-only gens)")
    ap.add_argument("--keep-traj", type=str, default=None,
                    help="first_n,margin_mm: keep the paths only of the natively graded subset (split gate)")
    ap.add_argument("--vac-hold-s", type=float, default=None, help="vacuum force decays over this time after a loss")
    ap.add_argument("--speed-floor", type=float, default=None, help="minimum path speed x the joint cap (0 = off)")
    ap.add_argument("--k0", type=int, default=0, help="first episode index (replay an episode's DR draws)")
    ap.add_argument("--int-mode", choices=("rest", "always", "off"), default=None,
                    help="sag control study: the drive integral at rest only (default), at every speed, or off")
    ap.add_argument("--int-leak", type=float, default=None, help="--int-mode always: integral leak [1/s] (default: "
                    "drive mode (c), 0.5/s, for the speed-only gens)")
    ap.add_argument("--gcorr", choices=("on", "off"), default=None,
                    help="online gravity-model correction (default: on for the speed-only gens, drive mode (c))")
    ap.add_argument("--dwell-s", type=float, default=0.0, help="rest at the start before the leg [s]")
    ap.add_argument("--post-hold-s", type=float, default=0.0, help="hold at the goal after arrival [s] (overshoot)")
    ap.add_argument("--settle-v", type=float, default=None,
                    help="the settle integral stays on below this commanded joint speed [rad/s] (slow-zone study)")
    ap.add_argument("--track-skip-s", type=float, default=0.0,
                    help="--track-stats: ignore the first seconds of each episode (settle-in of the integral)")
    ap.add_argument("--track-stats", action="store_true",
                    help="record the cross-track joint error per margin class (track_stats.json; SW-ORC plan margin)")
    ap.add_argument("--trace", type=int, default=0, help="record the policy's actions and observations, N steps")
    ap.add_argument("--vac-mode", choices=["loss", "gravity"], default=None,
                    help="vacuum loss at a random point of every wafer leg, or gravity-only hold (Gen 2 re-gate)")
    ap.add_argument("--mu", type=float, default=None, help="one friction coefficient for every episode (control)")
    ap.add_argument("--strict-corners", action="store_true", help="strict corner speeds (Gen 3 / 4 semantics)")
    ap.add_argument("--baseline", type=Path, default=None,
                    help="play back the TOPP-RA baseline timing (scripts/p4_baseline.py) with zero offsets")
    ap.add_argument("--nominal", type=float, default=None,
                    help="no policy: zero offsets at this fixed speed fraction along the reference (0-1; tracking "
                         "and speed studies)")
    args = ap.parse_args()
    from mcore_isaac_rl.framework.hashes import check_jsonl_hashes
    check_jsonl_hashes(args.store)
    from isaaclab.app import AppLauncher

    app = AppLauncher({"headless": True}).app
    try:
        import torch
        from isaaclab_rl.rsl_rl import RslRlVecEnvWrapper
        from p4_train import train_cfg
        from rsl_rl.runners import OnPolicyRunner

        from mcore_isaac_rl.rl.transit_env import MCoreArmTransitEnv, make_cfg

        cfg = make_cfg(args.gen, args.episodes, seed=args.seed, record=True, store=args.store, split="heldout")
        cfg.corner_dv = args.corner_dv
        cfg.gate_scale = args.gate_scale
        cfg.gate_mode = args.gate_mode
        cfg.gate_refine = args.gate_refine
        cfg.gate_self = args.gate_self
        cfg.strict_corners = True if args.strict_corners else None
        cfg.ff_scale_fixed = args.ff_scale
        cfg.settle = None if args.settle is None else args.settle == "on"
        cfg.keep_traj = None if args.keep_traj is None else tuple(float(x) for x in args.keep_traj.split(","))
        cfg.vac_hold_s = args.vac_hold_s
        cfg.k0 = args.k0
        cfg.speed_floor = args.speed_floor
        cfg.settle_v_rad_s = args.settle_v
        cfg.int_mode = args.int_mode
        cfg.int_leak_per_s = args.int_leak
        cfg.gcorr = None if args.gcorr is None else args.gcorr == "on"
        cfg.dwell_s = args.dwell_s
        cfg.post_goal_hold_s = args.post_hold_s
        cfg.eval_vac = args.vac_mode
        cfg.mu_override = args.mu
        if args.baseline is not None:
            legs = json.loads(args.baseline.read_text())["legs"]
            cfg.baseline = {k: (v["t"], v["s"]) for k, v in legs.items() if v["feasible"]}
            if args.nominal is None:
                args.nominal = 1.0
        cfg.ff_error = None if args.ff_error is None else args.ff_error == "on"
        cfg.plant_dr = None if args.plant_dr is None else args.plant_dr == "on"
        env = MCoreArmTransitEnv(cfg)
        if args.track_stats:
            env.core.enable_track_stats()
            env.core.track_skip_s = float(args.track_skip_s)
        ck = torch.load(str(args.ckpt), map_location=env.device, weights_only=False)
        env.lam = float(ck.get("infos", {}).get("lam", 0.0) if isinstance(ck.get("infos"), dict) else 0.0)
        venv = RslRlVecEnvWrapper(env)
        runner = OnPolicyRunner(venv, train_cfg(args.seed), log_dir=None, device=str(env.device))
        ck_path = args.ckpt
        from mcore_isaac_rl import p4_spec as S_
        if not S_.generation(args.gen).residual:   # a residual checkpoint cut to its speed output (speed only)
            from p4_train import speed_only_init
            args.out.mkdir(parents=True, exist_ok=True)
            ck_path = speed_only_init(args.ckpt, args.out)
        runner.load(str(ck_path), load_optimizer=False)
        policy = runner.get_inference_policy(device=env.device)
        if args.nominal is not None:
            def policy(_obs, _n=env.num_envs, _v=2.0 * args.nominal - 1.0):
                a = torch.zeros(_n, env.action_manager.total_action_dim, device=env.device)
                a[:, -1] = _v   # the speed (the last output; the only one of the speed-only generations)
                return a
        env.records.clear()
        trace: list[dict] = []
        first: dict[int, dict] = {}
        obs = venv.get_observations()
        t0 = time.time()
        steps = 0
        with torch.inference_mode():
            while len(first) < env.num_envs and steps < 10 * env.max_episode_length:
                n_before = len(env.records)
                act = policy(obs)
                if steps < args.trace:   # diagnostics: the policy's output and its observation per env
                    o = obs if isinstance(obs, torch.Tensor) else obs["policy"]
                    trace.append({"step": steps, "action": act.detach().cpu().numpy().round(4).tolist(),
                                  "obs": o.detach().cpu().numpy().round(4).tolist(),
                                  "s": env.core.s.cpu().numpy().round(5).tolist(),
                                  "sd": env.core.sd.cpu().numpy().round(5).tolist()})
                obs, _, _, _ = venv.step(act)
                steps += 1
                for rec in env.records[n_before:]:
                    first.setdefault(rec["env"], rec)
        recs = [first[i] for i in sorted(first)]
        args.out.mkdir(parents=True, exist_ok=True)
        meta = {"plane_item": "MCORE-266", "gen": args.gen, "ckpt": str(args.ckpt), "seed": args.seed,
                "store": [str(p) for p in args.store], "heldout_pairs": len(env.sampler.rows),
                "episodes": len(recs), "control_hz": 1.0 / env.step_dt,
                "policy": "deterministic (actor mean)" if args.nominal is None else
                (f"TOPP-RA baseline timing ({args.baseline.name}), zero offsets" if args.baseline is not None else
                 f"nominal: zero offsets, speed {args.nominal:g} of the joint cap"),
                "corner_dv_rad_s": env.core.tcfg.corner_dv_rad_s,
                "ff_error": cfg.ff_error, "plant_dr": cfg.plant_dr,
                "gate_mode": env.core.tcfg.gate_mode, "gate_scale_mm": env.core.tcfg.gate_scale_mm,
                "gate_refine_mm": env.core.tcfg.gate_refine_mm,
                "gate_self_bound": env.core.tcfg.gate_self_bound,
                "vac_mode": args.vac_mode, "mu_override": args.mu, "vac_hold_s": args.vac_hold_s,
                "strict_corners": env.core.tcfg.strict_corners, "ff_scale_fixed": args.ff_scale,
                "settle": args.settle, "speed_floor": env.core.tcfg.speed_floor, "settle_v_rad_s": args.settle_v,
                "int_mode": args.int_mode, "int_leak": args.int_leak,
                "gcorr": args.gcorr, "dwell_s": args.dwell_s, "post_hold_s": args.post_hold_s,
                "track_skip_s": args.track_skip_s,
                "gate_S_mm_per_rad": env.core.tcfg.gate_S_mm_per_rad, "gate_gap_mm": env.core.tcfg.gate_gap_mm,
                "wall_s": round(time.time() - t0, 1)}
        (args.out / "episodes.json").write_text(json.dumps({"meta": meta, "episodes": recs}))
        if args.track_stats:
            (args.out / "track_stats.json").write_text(json.dumps(dict(env.core.track_stats_summary(), meta=meta),
                                                                  indent=1))
        if trace:
            (args.out / "trace.json").write_text(json.dumps(trace))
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
