"""Isaac Lab ``DirectRLEnv`` of the Phase 3 CMDP: PhysX B601-DM arm + the GPU twin-rule core (MCORE-265).

Plane: [MCORE-265](https://plane.raybello.com/voltpak/browse/MCORE-265/) (SW-ORC)

The B601-DM articulation (``outputs/usd/arm_b601dm.usd``, Phase 1 export; joints ``joint1..joint6`` on the URDF
axes, so PhysX joint angles are the twin's q) tracks the joint targets of ``CmdpCore.command`` with the Phase 2
actuator gains; ``CmdpCore.update`` then evaluates the joint state PhysX reached: every SW-ORC twin rule on GPU, the
shutter band, the wafer friction cone and slip, the door Cat 1 stop envelope. Observations are asymmetric
(``policy`` for the actor, ``critic`` with privileged state), the reward is ``reward["total"]`` and the CMDP costs
are in ``extras["cost"]`` (per-step, for a Lagrangian / PPO-Lag learner in Phase 4).

Episodes start on a stored SW-ORC transit (start pose, tool locations, lids, stations served) and the goal is its
end pose. The cell's static geometry is not simulated in PhysX: clearances are the evaluator's, which is stricter
than the twin by construction (``verify_p3_clearance.py``: 0 false negatives against ``mcore_twin_native``).

Training aid only (ADR-0025): no policy output reaches the arm except through ``mcore_orc.twin`` /
``mcore_twin_native``, and the hardware safety chain (ELC-PWR / SAF-HAZ) is independent of both.

Import only after ``isaaclab.app.AppLauncher`` has started the simulator.
"""

from __future__ import annotations

import json
from pathlib import Path

import isaaclab.sim as sim_utils
import numpy as np
import torch
from isaaclab.actuators import ImplicitActuatorCfg
from isaaclab.assets import Articulation, ArticulationCfg
from isaaclab.envs import DirectRLEnv, DirectRLEnvCfg
from isaaclab.scene import InteractiveSceneCfg
from isaaclab.sim import SimulationCfg
from isaaclab.utils import configclass

from ..actuator_spec import DEFAULT_KD_NM_S_RAD, DEFAULT_KP_NM_RAD
from ..physics_spec import TRAINING_SOLVER_SPEC
from ..sources import find_repo_root
from ..twin_pack import load_twin_pack
from ..twin_rules import load_twin_rules
from .clearance import GpuClearanceEvaluator
from .cmdp_core import LIDS, CmdpCore, CoreConfig, obs_dims

PKG = Path(__file__).resolve().parents[2]
ARM_USD = PKG / "outputs" / "usd" / "arm_b601dm.usd"
TRANSITS = "platform/software/units/orchestrator/02-design/orc/mcore_orc/twin/data/transits.json"
JOINTS = [f"joint{i}" for i in range(1, 7)]
_A, _C = obs_dims()


@configclass
class MCoreCmdpEnvCfg(DirectRLEnvCfg):
    decimation = TRAINING_SOLVER_SPEC.substeps                         # 4 x 1/240 s = 60 Hz control
    episode_length_s = 10.0
    action_space = 6
    observation_space = _A
    state_space = _C
    sim: SimulationCfg = SimulationCfg(dt=TRAINING_SOLVER_SPEC.physics_dt_s, render_interval=4)
    scene: InteractiveSceneCfg = InteractiveSceneCfg(num_envs=256, env_spacing=1.2, replicate_physics=True)
    robot: ArticulationCfg = ArticulationCfg(
        prim_path="/World/envs/env_.*/Robot",
        spawn=sim_utils.UsdFileCfg(
            usd_path=str(ARM_USD),
            # the base is already fixed by the export (root_fixed_joint); self contacts are the twin rule's job
            articulation_props=sim_utils.ArticulationRootPropertiesCfg(enabled_self_collisions=False),
        ),
        init_state=ArticulationCfg.InitialStateCfg(
            joint_pos={j: v for j, v in zip(JOINTS, np.radians([0.0, -70.0, -35.0, 60.0, 0.0, 0.0]).tolist())}),
        actuators={"arm": ImplicitActuatorCfg(
            joint_names_expr=["joint[1-6]"],
            stiffness={j: k for j, k in zip(JOINTS, DEFAULT_KP_NM_RAD)},
            damping={j: d for j, d in zip(JOINTS, DEFAULT_KD_NM_S_RAD)})},
    )
    door_event_prob: float = 0.0


class MCoreCmdpEnv(DirectRLEnv):
    cfg: MCoreCmdpEnvCfg

    def __init__(self, cfg: MCoreCmdpEnvCfg, render_mode: str | None = None, **kwargs):
        super().__init__(cfg, render_mode, **kwargs)
        rules = load_twin_rules()
        self.ev = GpuClearanceEvaluator(load_twin_pack(rules=rules), rules, device=str(self.device))
        steps = int(cfg.episode_length_s / (cfg.sim.dt * cfg.decimation))
        self.core = CmdpCore(self.ev, CoreConfig(num_envs=self.num_envs, episode_steps=steps,
                                                 door_event_prob=cfg.door_event_prob))
        self._joint_ids, _ = self.robot.find_joints(JOINTS, preserve_order=True)
        self._legs = self._load_legs()
        self._target = torch.zeros(self.num_envs, 6, device=self.device)
        self._out: dict | None = None
        self._reset_idx(torch.arange(self.num_envs, device=self.device))

    def _load_legs(self) -> list[dict]:
        out = []
        for key, val in json.loads((find_repo_root() / TRANSITS).read_text())["legs"].items():
            k = json.loads(key)
            for entry in val:
                out.append({"tool": k[0], "wafer": bool(k[1]), "loc": dict(k[2]), "own": list(k[4]),
                            "arts": {(a if "." in a else f"{a}.lid"): float(v) for a, v in k[5]},
                            "q0": entry[0], "q1": entry[1]})
        return out

    # ------------------------------------------------------------------ scene
    def _setup_scene(self):
        self.robot = Articulation(self.cfg.robot)
        self.scene.clone_environments(copy_from_source=False)
        self.scene.articulations["robot"] = self.robot
        sim_utils.DomeLightCfg(intensity=1500.0).func("/World/Light", sim_utils.DomeLightCfg(intensity=1500.0))

    # ------------------------------------------------------------------ step
    def _pre_physics_step(self, actions: torch.Tensor) -> None:
        self._target = self.core.command(actions).float()

    def _apply_action(self) -> None:
        self.robot.set_joint_position_target(self._target, joint_ids=self._joint_ids)

    def _get_dones(self) -> tuple[torch.Tensor, torch.Tensor]:
        q = self.robot.data.joint_pos[:, self._joint_ids]
        self._out = self.core.update(q)
        self.extras["cost"] = {k: v.float() for k, v in self._out["cost"].items()}
        self.extras["termination"] = {k: v for k, v in self._out["terminated"].items() if k != "any"}
        trunc = self.episode_length_buf >= self.max_episode_length - 1
        return self._out["terminated"]["any"], trunc

    def _get_rewards(self) -> torch.Tensor:
        return self._out["reward"]["total"].float()

    def _get_observations(self) -> dict:
        return self.core.observations(self.core.prev)

    # ------------------------------------------------------------------ reset
    def _reset_idx(self, env_ids: torch.Tensor | None):
        if env_ids is None:
            env_ids = self.robot._ALL_INDICES
        super()._reset_idx(env_ids)
        n = len(env_ids)
        rng = np.random.default_rng()
        legs = [self._legs[i] for i in rng.integers(0, len(self._legs), n)]
        dev, t = self.device, self.ev.tables_np
        q0 = torch.as_tensor(np.radians([g["q0"] for g in legs]), dtype=torch.float64, device=dev)
        q1 = np.radians([g["q1"] for g in legs])
        tool = torch.as_tensor([("fork", "none", "docking").index(g["tool"] if g["tool"] in ("fork", "docking")
                                                                   else "none") for g in legs], device=dev)
        wafer = torch.as_tensor([g["wafer"] and g["tool"] == "fork" for g in legs], device=dev)
        lids = torch.as_tensor([[g["arts"].get(k, 0.0) for k in LIDS] for g in legs], dtype=torch.float64,
                               device=dev)
        own = torch.zeros(n, len(t.station_names), dtype=torch.bool, device=dev)
        absent = torch.zeros(n, len(t.unit_names), dtype=torch.bool, device=dev)
        for i, g in enumerate(legs):
            for s in g["own"]:
                if s in t.station_names:
                    own[i, t.station_names.index(s)] = True
            for name, tu in self.ev.rules.config.get("tool_units", {}).items():
                if g["loc"].get(name) != tu["at"] and tu["unit"] in t.unit_names:
                    absent[i, t.unit_names.index(tu["unit"])] = True
        sc = self.ev.scene([{"q_deg": list(np.degrees(q)), "tool": ("fork", "none", "docking")[int(tl)],
                             "wafer": bool(w)} for q, tl, w in zip(q1, tool.tolist(), wafer.tolist())])
        goal = self.ev.frames(sc)["_tcp"]
        self.robot.write_joint_state_to_sim(q0.float(), torch.zeros_like(q0).float(), joint_ids=self._joint_ids,
                                            env_ids=env_ids)
        self.robot.set_joint_position_target(q0.float(), joint_ids=self._joint_ids, env_ids=env_ids)
        self.core.reset(env_ids, q0, goal, tool, wafer, lids, own, absent)
