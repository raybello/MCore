#!/usr/bin/env python3
"""Isaac Lab TiledCamera mode for vision-in-the-loop RL (MCORE-270): 128 x 128 per env across 64-256 envs.

Plane: [MCORE-270](https://plane.raybello.com/voltpak/browse/MCORE-270/) (SW-ORC)

Each env: a 100 mm wafer (9.6 g, 0.525 mm, wee_params) resting on a fork plate under one TiledCamera (RGB + depth,
128 x 128) looking straight down, the view an optical wafer-slip detector would use. Physics steps at the training
rate (1/240 s) with one render per step. Reports env-frames/s, step time and nvidia-smi VRAM, one process per env
count. This is the throughput mode only; the realtime operator streams are ``camera_bridge.py``.

Usage (RBPC): ``python scripts/bench_tiled_camera.py --num_envs 64 128 256``
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
PACKAGE_ROOT = SCRIPT_DIR.parent
if str(PACKAGE_ROOT) not in sys.path:
    sys.path.insert(0, str(PACKAGE_ROOT))

OUT = PACKAGE_ROOT / "benchmarks" / "p2b_tiled_camera.json"


def _vram_mib() -> int:
    try:
        out = subprocess.run(["nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader,nounits", "-i", "0"],
                             capture_output=True, text=True, timeout=10).stdout.strip()
        return int(out.splitlines()[0])
    except Exception:
        return -1


def run_one(num_envs: int, steps: int, res: int) -> None:
    from isaaclab.app import AppLauncher

    app = AppLauncher({"headless": True, "enable_cameras": True, "kit_args": "--/app/vulkan=false"}).app
    try:
        import isaaclab.sim as sim_utils
        import torch
        from isaaclab.assets import AssetBaseCfg, RigidObjectCfg
        from isaaclab.scene import InteractiveScene, InteractiveSceneCfg
        from isaaclab.sensors import TiledCameraCfg
        from isaaclab.utils import configclass

        from mcore_isaac_rl.sources import wafer_mass_kg, wafer_thickness_m

        m, t = float(wafer_mass_kg().value), float(wafer_thickness_m().value)

        @configclass
        class SceneCfg(InteractiveSceneCfg):
            ground = AssetBaseCfg(prim_path="/World/ground", spawn=sim_utils.GroundPlaneCfg())
            light = AssetBaseCfg(prim_path="/World/light", spawn=sim_utils.DomeLightCfg(intensity=2000.0))
            fork = AssetBaseCfg(
                prim_path="{ENV_REGEX_NS}/fork",
                spawn=sim_utils.CuboidCfg(size=(0.16, 0.04, 0.004),
                                          collision_props=sim_utils.CollisionPropertiesCfg(),
                                          visual_material=sim_utils.PreviewSurfaceCfg(diffuse_color=(0.25, 0.25, 0.3))),
                init_state=AssetBaseCfg.InitialStateCfg(pos=(0.0, 0.0, 0.10)),
            )
            wafer = RigidObjectCfg(
                prim_path="{ENV_REGEX_NS}/wafer",
                spawn=sim_utils.CylinderCfg(
                    radius=0.05, height=max(t, 0.001),
                    rigid_props=sim_utils.RigidBodyPropertiesCfg(),
                    mass_props=sim_utils.MassPropertiesCfg(mass=m),
                    collision_props=sim_utils.CollisionPropertiesCfg(),
                    visual_material=sim_utils.PreviewSurfaceCfg(diffuse_color=(0.55, 0.55, 0.6), metallic=0.8),
                ),
                init_state=RigidObjectCfg.InitialStateCfg(pos=(0.0, 0.0, 0.1025)),
            )
            camera = TiledCameraCfg(
                prim_path="{ENV_REGEX_NS}/camera",
                offset=TiledCameraCfg.OffsetCfg(pos=(0.0, 0.0, 0.40), rot=(0.7071068, 0.0, 0.7071068, 0.0),
                                                convention="world"),
                data_types=["rgb", "depth"],
                spawn=sim_utils.PinholeCameraCfg(focal_length=24.0, horizontal_aperture=20.955,
                                                 clipping_range=(0.05, 5.0)),
                width=res,
                height=res,
            )

        sim = sim_utils.SimulationContext(sim_utils.SimulationCfg(dt=1.0 / 240.0, device="cuda:0"))
        scene = InteractiveScene(SceneCfg(num_envs=num_envs, env_spacing=0.5))
        sim.reset()
        cam = scene["camera"]
        for _ in range(10):
            sim.step()
            scene.update(sim.get_physics_dt())
        torch.cuda.synchronize()
        t0 = time.perf_counter()
        for _ in range(steps):
            sim.step()
            scene.update(sim.get_physics_dt())
            rgb = cam.data.output["rgb"]
        torch.cuda.synchronize()
        dt = time.perf_counter() - t0
        out = {
            "num_envs": num_envs,
            "resolution": [res, res],
            "steps": steps,
            "step_ms": round(dt / steps * 1e3, 2),
            "env_frames_per_s": round(num_envs * steps / dt, 1),
            "rgb_shape": list(rgb.shape),
            "rgb_mean": round(float(rgb.float().mean()), 2),
            "vram_mib": _vram_mib(),
        }
        print(f"[tiled] {json.dumps(out)}", flush=True)
        # Write the result and leave without app.close(): measured on RBPC, Kit's shutdown of a TiledCamera scene
        # hung for > 10 min after the 64-env run, which blocked the next env count.
        Path(os.environ["MCORE_TILED_OUT"]).write_text(json.dumps(out), encoding="utf-8")
        sys.stdout.flush()
        os._exit(0)
    finally:
        app.close()


def main(argv: list[str] | None = None) -> int:
    os.environ.setdefault("CUDA_VISIBLE_DEVICES", "0")
    os.environ.setdefault("OMNI_KIT_ACCEPT_EULA", "YES")
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--num_envs", type=int, nargs="+", default=[64, 128, 256])
    ap.add_argument("--steps", type=int, default=200)
    ap.add_argument("--res", type=int, default=128)
    ap.add_argument("--child", type=int, default=0, help=argparse.SUPPRESS)
    args = ap.parse_args(argv)
    if args.child:
        try:
            run_one(args.child, args.steps, args.res)  # writes MCORE_TILED_OUT and exits
            return 1
        except Exception:
            import traceback

            traceback.print_exc()
            sys.stdout.flush()
            os._exit(1)
    results = []
    for n in args.num_envs:  # one Kit process per env count
        tmp = PACKAGE_ROOT / "outputs" / f"tiled_{n}.json"
        tmp.parent.mkdir(parents=True, exist_ok=True)
        env = dict(os.environ, MCORE_TILED_OUT=str(tmp))
        subprocess.run([sys.executable, __file__, "--child", str(n), "--steps", str(args.steps), "--res",
                        str(args.res)], env=env, check=False)
        if tmp.exists():
            results.append(json.loads(tmp.read_text(encoding="utf-8")))
    OUT.write_text(json.dumps({"plane_item": "MCORE-270", "results": results}, indent=2) + "\n", encoding="utf-8")
    print(f"[tiled] wrote {OUT}", flush=True)
    return 0 if len(results) == len(args.num_envs) else 1


if __name__ == "__main__":
    sys.exit(main())
