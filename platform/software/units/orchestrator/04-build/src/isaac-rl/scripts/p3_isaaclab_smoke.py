#!/usr/bin/env python3
"""Phase 3: run the CMDP environment in Isaac Lab headless and measure it (MCORE-265).

Plane: [MCORE-265](https://plane.raybello.com/voltpak/browse/MCORE-265/) (SW-ORC)

Starts ``MCoreCmdpEnv`` (PhysX B601-DM + the GPU twin-rule core) at each ``--num_envs``, steps it with random
actions, and records env-steps/s, peak VRAM (nvidia-smi, GPU 0), NaN checks, terminations by cause, and the mean
CMDP costs. Writes ``benchmarks/p3_isaaclab_env.json``.

    set CUDA_VISIBLE_DEVICES=0
    C:\\venvs\\mcore-isaac\\Scripts\\python.exe scripts\\p3_isaaclab_smoke.py --num_envs 256
    C:\\venvs\\mcore-isaac\\Scripts\\python.exe scripts\\p3_isaaclab_smoke.py --num_envs 1024 --append
    (one env count per process: Kit keeps one simulation context per process)
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import threading
import time
from pathlib import Path

os.environ.setdefault("CUDA_VISIBLE_DEVICES", "0")
os.environ.setdefault("OMNI_KIT_ACCEPT_EULA", "YES")
HERE = Path(__file__).resolve().parent
PKG = HERE.parent
sys.path.insert(0, str(PKG))


class VramPoller:
    def __init__(self):
        self.peak = 0.0
        self._stop = False
        self._t = threading.Thread(target=self._run, daemon=True)

    def _run(self):
        while not self._stop:
            try:
                out = subprocess.run(["nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader,nounits",
                                      "-i", "0"], capture_output=True, text=True, timeout=5).stdout
                self.peak = max(self.peak, float(out.strip().splitlines()[0]))
            except Exception:  # noqa: BLE001
                pass
            time.sleep(0.5)

    def __enter__(self):
        self._t.start()
        return self

    def __exit__(self, *a):
        self._stop = True


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--num_envs", type=int, nargs="+", default=[256, 1024])
    ap.add_argument("--steps", type=int, default=60)
    ap.add_argument("--append", action="store_true", help="keep other env counts already in --out")
    ap.add_argument("--out", type=Path, default=PKG / "benchmarks" / "p3_isaaclab_env.json")
    args = ap.parse_args()
    from isaaclab.app import AppLauncher

    app = AppLauncher({"headless": True}).app
    rows = []
    try:
        import torch

        from mcore_isaac_rl.gpu.isaaclab_env import MCoreCmdpEnv, MCoreCmdpEnvCfg

        for n in args.num_envs:
            cfg = MCoreCmdpEnvCfg()
            cfg.scene.num_envs = n
            with VramPoller() as vp:
                t0 = time.perf_counter()
                env = MCoreCmdpEnv(cfg)
                t_init = time.perf_counter() - t0
                obs, _ = env.reset()
                for _ in range(5):
                    env.step(torch.rand(n, 6, device=env.device) * 2 - 1)
                torch.cuda.synchronize()
                term = {}
                costs = {}
                nan = 0
                t0 = time.perf_counter()
                for _ in range(args.steps):
                    obs, rew, done, trunc, extras = env.step(torch.rand(n, 6, device=env.device) * 2 - 1)
                    nan += int(torch.isnan(obs["policy"]).any()) + int(torch.isnan(rew).any())
                    for k, v in extras.get("termination", {}).items():
                        term[k] = term.get(k, 0) + int(v.sum())
                    for k, v in extras.get("cost", {}).items():
                        costs[k] = costs.get(k, 0.0) + float(v.mean())
                torch.cuda.synchronize()
                dt = (time.perf_counter() - t0) / args.steps
                obs_dims = {k: list(v.shape) for k, v in obs.items()}
            rows.append({"envs": n, "init_s": round(t_init, 1), "s_per_step": round(dt, 4),
                         "env_steps_per_s": round(n / dt, 1), "nvidia_smi_peak_mib": vp.peak,
                         "nan_steps": nan, "terminations": term,
                         "mean_cost_per_step": {k: round(v / args.steps, 4) for k, v in costs.items()},
                         "obs": obs_dims})
            print(rows[-1], flush=True)
            prev = json.loads(args.out.read_text())["runs"] if args.out.exists() and args.append else []
            prev = [r for r in prev if r["envs"] != n] + rows[-1:]
            args.out.write_text(json.dumps({"plane_item": "MCORE-265", "gpu": torch.cuda.get_device_name(0),
                                            "physics": "PhysX TGS 240 Hz, decimation 4 (60 Hz control)",
                                            "policy": "uniform random actions", "steps": args.steps,
                                            "runs": sorted(prev, key=lambda r: r["envs"])}, indent=1))
    finally:
        os._exit(0)   # Kit's app.close() can hang on Windows after the run; the results are already written
    _ = app


if __name__ == "__main__":
    main()
