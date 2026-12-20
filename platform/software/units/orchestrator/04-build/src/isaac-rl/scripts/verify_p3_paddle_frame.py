#!/usr/bin/env python3
"""The GPU evaluator and the CMDP take the wafer's frame, tilt and friction cone from the true paddle frame (MCORE-266).

Plane: [MCORE-266](https://plane.raybello.com/voltpak/browse/MCORE-266/) (SW-ORC), Step 0b

Before Step 0b the evaluator (``gpu/clearance.py``) copied the twin's level paddle (drawn level at the fork TCP with
the heading of the flange axis), so ``CmdpCore`` saw a level wafer in every pose: tilt 0 and a friction cone without
gravity's tangential part. The paddle is rigid on the flange. Checked here on every sample of the stored wafer
transits (paddle tilts up to 70 deg) and at the hand-off seats:

1. ``ev.frames()["paddle"]`` against ARM-WEE's own definition (``wee_params.flange_in_fp``: the flange in Fp), from the
   evaluator's flange frame: rotation and origin;
2. ``CmdpCore`` at rest at those poses (zero velocity and acceleration): its tilt margin equals ``crit - tilt`` with
   the reference tilt, and its friction-cone use equals the static closed form
   ``g sin(tilt) / (mu_s (g cos(tilt) + F_vac / m))`` (vacuum on) for the reference tilt.

Writes ``benchmarks/p3_paddle_frame.json``.

    set CUDA_VISIBLE_DEVICES=0
    C:\\venvs\\mcore-isaac\\Scripts\\python.exe scripts\\verify_p3_paddle_frame.py
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import math
import os
import sys
from pathlib import Path

os.environ.setdefault("CUDA_VISIBLE_DEVICES", "0")
HERE = Path(__file__).resolve().parent
PKG = HERE.parent
sys.path.insert(0, str(PKG))
sys.path.insert(0, str(HERE))

import numpy as np  # noqa: E402
import torch  # noqa: E402
from p3_cmdp_episode import legs, setup  # noqa: E402

from mcore_isaac_rl.physics_spec import STANDARD_GRAVITY_M_S2  # noqa: E402
from mcore_isaac_rl.sources import find_repo_root  # noqa: E402
from mcore_isaac_rl.twin_pack import load_twin_pack  # noqa: E402
from mcore_isaac_rl.twin_rules import load_twin_rules  # noqa: E402
from mcore_isaac_rl.wafer_physics import VACUUM_HOLD_FORCE_N, WAFER_MASS_KG  # noqa: E402

WEE = "stations/arm-station/units/wafer-end-effector/02-design/calcs/wee_params.py"


def _wee(root: Path):
    spec = importlib.util.spec_from_file_location("wee_params", root / WEE)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--json", type=Path, default=PKG / "benchmarks" / "p3_paddle_frame.json")
    args = ap.parse_args()
    from mcore_isaac_rl.gpu.clearance import GpuClearanceEvaluator
    from mcore_isaac_rl.gpu.cmdp_core import CmdpCore, CoreConfig

    root = find_repo_root()
    rules = load_twin_rules(root)
    ev = GpuClearanceEvaluator(load_twin_pack(rules=rules), rules)
    dev = ev.device
    W = _wee(root)
    Rf, o = W.flange_in_fp()
    fp_in_fl = np.eye(4)
    fp_in_fl[:3, :3] = Rf.T
    fp_in_fl[:3, 3] = -Rf.T @ np.asarray(o, float)
    envs = []
    for leg in legs(root, True):   # every sample of every stored wafer transit leg
        for q in leg["path"]:
            envs.append(dict(leg, path=[q, q]))
    E = len(envs)
    q = np.array([e["path"][0] for e in envs], float)
    sc = ev.scene([{"q_deg": list(x), "tool": "fork", "wafer": True} for x in q])
    F = ev.frames(sc)
    pad = F["paddle"].double().cpu().numpy()
    fl = F["flange"].double().cpu().numpy()
    ref = fl @ fp_in_fl
    rot_err = float(np.abs(pad[:, :3, :3] - ref[:, :3, :3]).max())
    pos_err = float(np.abs(pad[:, :3, 3] - ref[:, :3, 3]).max())
    tilt_ref = np.degrees(np.arccos(np.clip(ref[:, 2, 2], -1.0, 1.0)))

    core = CmdpCore(ev, CoreConfig(num_envs=E))
    setup(core, ev, envs, dev)
    m = core._measure(core.scene(), prev=core.prev)   # same pose: zero velocity and acceleration
    tilt_core = np.degrees(math.radians(90.0) - m["tilt_margin"].cpu().numpy())   # vacuum on: crit = 90 deg
    eta = m["eta"].cpu().numpy()
    g, mu = STANDARD_GRAVITY_M_S2, core.cfg.mu_s
    th = np.radians(tilt_ref)
    eta_ref = g * np.sin(th) / (mu * (g * np.cos(th) + VACUUM_HOLD_FORCE_N / WAFER_MASS_KG))
    out = {"plane_item": "MCORE-266", "samples": E, "tilt_max_deg": round(float(tilt_ref.max()), 2),
           "tilt_mean_deg": round(float(tilt_ref.mean()), 2),
           "paddle_rotation_max_err": rot_err, "paddle_origin_max_err_mm": pos_err,
           "cmdp_tilt_max_err_deg": float(np.abs(tilt_core - tilt_ref).max()),
           "cmdp_eta_max_err": float(np.abs(eta - eta_ref).max()), "eta_max": round(float(eta.max()), 4),
           "mu_s": mu, "vacuum_hold_force_n": VACUUM_HOLD_FORCE_N, "wafer_mass_kg": WAFER_MASS_KG,
           "reference": "wee_params.flange_in_fp (ARM-WEE), composed with the evaluator's flange frame"}
    out["pass"] = rot_err < 1e-9 and pos_err < 1e-6 and out["cmdp_tilt_max_err_deg"] < 1e-6 and \
        out["cmdp_eta_max_err"] < 1e-6
    args.json.write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))
    torch.cuda.synchronize()


if __name__ == "__main__":
    main()
