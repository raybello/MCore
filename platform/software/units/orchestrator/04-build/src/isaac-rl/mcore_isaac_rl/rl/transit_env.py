"""``MCoreArmTransit-v0``: the Phase 4 Isaac Lab ManagerBasedRLEnv (MCORE-266).

Plane: [MCORE-266](https://plane.raybello.com/voltpak/browse/MCORE-266/) (SW-ORC)

The PhysX B601-DM articulation (Phase 1 USD, Phase 2 actuator gains) tracks the joint targets of
``TransitCore.command``; after the physics substeps ``TransitCore.update`` evaluates the joint state PhysX reached:
every SW-ORC twin rule on the GPU (30 deg paddle tilt bound with a wafer included), the shutter band, the wafer
friction cone and slip, the door Cat 1 envelope. Managers:

* action ``CoreJointAction``: planner-guided residual (coordinator decision C+A, 2026-12-20): DR latency, then 6
  joint offsets within the residual bound of a reference point that moves along the reference at the commanded speed
  (7th action), exact path following with the joint and TCP caps; after a vacuum loss the Phase 3 action
  (``TransitCore.command``);
* observations ``policy`` (actor) and ``critic`` (privileged), asymmetric;
* reward ``transit`` = CMDP reward - lambda x summed CMDP cost (Lagrangian; lambda set by the runner each iteration);
* terminations ``core`` (twin violation, slip > 0.5 mm, drop, interlock, success) and ``time_out``;
* event ``reset`` (start / goal / DR sampling, ``rl/tasks.py``; joint friction and damping on the articulation).

Generation ``cfg.gen`` (``p4_spec.GENERATIONS``) selects the cell, the wafer regime, the DR and the reward weights.
Training aid only (ADR-0025): nothing here reaches the arm; a deployed policy's targets go through
``mcore_orc.twin`` / ``mcore_twin_native`` first.

Import only after ``isaaclab.app.AppLauncher`` has started the simulator.
"""

from __future__ import annotations

import math
from typing import Any

import gymnasium as gym
import isaaclab.sim as sim_utils
import numpy as np
import torch
from isaaclab.actuators import ImplicitActuatorCfg
from isaaclab.assets import ArticulationCfg, AssetBaseCfg
from isaaclab.envs import ManagerBasedRLEnv, ManagerBasedRLEnvCfg
from isaaclab.managers import ActionTerm, ActionTermCfg
from isaaclab.managers import EventTermCfg as EventTerm
from isaaclab.managers import ObservationGroupCfg as ObsGroup
from isaaclab.managers import ObservationTermCfg as ObsTerm
from isaaclab.managers import RewardTermCfg as RewTerm
from isaaclab.managers import TerminationTermCfg as DoneTerm
from isaaclab.scene import InteractiveSceneCfg
from isaaclab.sim import SimulationCfg
from isaaclab.utils import configclass

from .. import p4_spec as S
from ..actuator_spec import DEFAULT_KD_NM_S_RAD, DEFAULT_KP_NM_RAD, EFFORT_LIMITS_NM
from ..gpu.clearance import GpuClearanceEvaluator
from ..gpu.cmdp_core import LIDS, CoreConfig
from ..gpu.isaaclab_env import ARM_USD, JOINTS
from ..gpu.transit_core import ACTION_DIM, TransitConfig, TransitCore
from ..physics_spec import TRAINING_SOLVER_SPEC
from ..twin_pack import load_twin_pack
from ..twin_rules import load_twin_rules
from .tasks import K_REF, TOOLS, TaskSampler, episode_record, load_store, tool_index

KI_PER_S = 0.0     # integral gain of the target-streaming loop, per Kp [1/s]. Off: tested at 5 / s (Gen 3 tracking
                   # study): the worst deviation under feedforward model errors fell from 5.9 to 3.5 mm, but with an
                   # exact model it rose from 0.03 to 0.86 mm (it integrates the ramp's own lag)
KI_SETTLE_PER_S = 5.0   # speed-only generations (Gen 3 / 4) and the baseline playback: the same integral, but it
                        # integrates only while the streamed target is at rest (|target velocity| < SETTLE_V_RAD_S),
                        # so it removes the static sag under feedforward model error at a stop (the goal) without
                        # integrating the ramp's lag; off (zero, reset) whenever the target moves; clamped to a
                        # quarter of the effort limit (anti-windup)
SETTLE_V_RAD_S = 1.0e-4
# Drive mode (c), the default for the speed-only generations and the baseline playback (coordinator decision
# 2026-12-21, MCORE-266; bench confirmation in MCORE-273): the integral on at every speed with a leak (no wind-up
# through fast reversals) plus an online per-joint scale on the gravity feedforward learned from the integral at rest
# or slow. Under the Phase 4 DR (feedforward error +-15 %) it cut the largest executed-vs-reference displacement from
# 10.8 to 2.4 mm (7 DR runs), with no anti-windup saturation and a lower settle overshoot.
DRIVE_C_LEAK_PER_S = 0.5
DRIVE_C_GCORR_TAU_S = 0.5
SPEED_FLOOR = 0.05      # speed-only gens: minimum path speed x the joint cap (3 deg/s; TransitConfig.speed_floor)


class PerEpisodeRNG:
    """Evaluation: one generator per episode, seeded by (seed, the episode's index in the held-out order), so two runs
    on the same held-out set draw the same DR values for each episode whatever order their envs reset in (the TOPP-RA
    baseline control under identical Gen 3 DR, coordinator 2026-12-20). The first axis of every draw is the episode."""

    def __init__(self, seed: int, ks):
        self.g = [np.random.default_rng([int(seed), int(k)]) for k in ks]

    def _each(self, f, size):
        n = len(self.g)
        rest = () if isinstance(size, (int, np.integer)) else tuple(size[1:])
        assert (size if isinstance(size, (int, np.integer)) else size[0]) == n
        return np.stack([np.asarray(f(g, rest or None)) for g in self.g])

    def uniform(self, lo, hi, size):
        return self._each(lambda g, r: g.uniform(lo, hi, r), size)

    def integers(self, lo, hi, size):
        return self._each(lambda g, r: g.integers(lo, hi, r), size)

    def random(self, size):
        return self._each(lambda g, r: g.random(r), size)


PHYSICS_DT = TRAINING_SOLVER_SPEC.physics_dt_s                       # 1/240 s (Phase 2 training solver)
DECIMATION = int(round(1.0 / (S.CONTROL_HZ * PHYSICS_DT)))           # 12 substeps -> 20 Hz policy


# ------------------------------------------------------------------ scene
@configclass
class TransitSceneCfg(InteractiveSceneCfg):
    robot: ArticulationCfg = ArticulationCfg(
        prim_path="{ENV_REGEX_NS}/Robot",
        spawn=sim_utils.UsdFileCfg(
            usd_path=str(ARM_USD),
            articulation_props=sim_utils.ArticulationRootPropertiesCfg(enabled_self_collisions=False)),
        init_state=ArticulationCfg.InitialStateCfg(
            joint_pos={j: v for j, v in zip(JOINTS, np.radians([0.0, -70.0, -35.0, 60.0, 0.0, 0.0]).tolist())}),
        actuators={"arm": ImplicitActuatorCfg(
            joint_names_expr=["joint[1-6]"],
            stiffness={j: k for j, k in zip(JOINTS, DEFAULT_KP_NM_RAD)},
            damping={j: d for j, d in zip(JOINTS, DEFAULT_KD_NM_S_RAD)})},
    )
    light = AssetBaseCfg(prim_path="/World/light", spawn=sim_utils.DomeLightCfg(intensity=1500.0))


# ------------------------------------------------------------------ action
class CoreJointAction(ActionTerm):
    """Policy action -> ``TransitCore.command`` -> PhysX joint position targets (held over the substeps)."""

    def __init__(self, cfg: ActionTermCfg, env: MCoreArmTransitEnv):
        super().__init__(cfg, env)
        self._ids, _ = self._asset.find_joints(JOINTS, preserve_order=True)
        self._raw = torch.zeros(env.num_envs, ACTION_DIM if S.generation(env.cfg.gen).residual else 1,
                                device=env.device)
        self._target = torch.zeros(env.num_envs, 6, device=env.device)
        self._prev = torch.zeros(env.num_envs, 6, device=env.device)   # the previous step's commanded position
        self._v_prev = torch.zeros(env.num_envs, 6, device=env.device)  # the previous substep's velocity target
        self._t_prev = torch.zeros(env.num_envs, 6, device=env.device)  # the previous substep's position target
        self._k = 0                                                     # PhysX substep within the policy step
        self._lim = torch.as_tensor(EFFORT_LIMITS_NM, dtype=torch.float32, device=env.device)
        # integral action on the position error, in the loop that streams the targets and the feedforward (the
        # feedforward model is wrong by up to +-15 % in Gen 3 / 4; a static gravity error against the PD alone sagged
        # the arm by up to 5.9 mm): Ki = KI_PER_S x Kp per joint, anti-windup at a quarter of the effort limit
        self._settle = (not S.generation(env.cfg.gen).residual) if env.cfg.settle is None else bool(env.cfg.settle)
        ki = KI_SETTLE_PER_S if self._settle else KI_PER_S
        self._ki = torch.as_tensor(DEFAULT_KP_NM_RAD, dtype=torch.float32, device=env.device) * ki
        self._int = torch.zeros(env.num_envs, 6, device=env.device)
        self._gc = torch.zeros(env.num_envs, 6, device=env.device)      # learned gravity-feedforward scale error
        self._sat = torch.zeros(env.num_envs, dtype=torch.bool, device=env.device)   # anti-windup reached (episode)
        # the drive mode: (c) by default for the speed-only gens; "rest" (the settle integral only) or the residual
        # gens' setting when asked for or when the gen has the residual
        speed_only = not S.generation(env.cfg.gen).residual
        self._mode = env.cfg.int_mode or ("always" if (speed_only and env.cfg.settle is None) else
                                          ("rest" if self._settle else ("always" if KI_PER_S > 0.0 else "off")))
        self._leak = (float(env.cfg.int_leak_per_s) if env.cfg.int_leak_per_s is not None else
                      (DRIVE_C_LEAK_PER_S if self._mode == "always" and speed_only else 0.0))
        self._gcorr = bool(env.cfg.gcorr) if env.cfg.gcorr is not None else (speed_only and env.cfg.settle is None)
        if self._mode == "always" or self._gcorr:
            self._ki = torch.as_tensor(DEFAULT_KP_NM_RAD, dtype=torch.float32, device=env.device) * KI_SETTLE_PER_S

    @property
    def action_dim(self) -> int:
        return ACTION_DIM if S.generation(self._env.cfg.gen).residual else 1

    @property
    def raw_actions(self) -> torch.Tensor:
        return self._raw

    @property
    def processed_actions(self) -> torch.Tensor:
        return self._target

    def process_actions(self, actions: torch.Tensor):
        self._raw[:] = actions
        self._prev[:] = self._env.core.q_cmd.float()
        self._target[:] = self._env.core.command(actions).float()
        self._k = 0

    def apply_actions(self):
        """The commanded path, as a servo drive follows it (B601-DM MIT mode: position target, velocity target,
        torque feedforward), at every PhysX substep:

        * position target: along the reference polyline from the step's start to its end, reference(s) + offset with
          s and the offset interpolated, so it passes exactly through every reference corner the step crosses (the
          margin-gate check found straight 20 Hz chords cutting corners); the straight ramp where the target is not
          on reference + offset (vacuum-loss mode, the cap fallback);
        * velocity target: the substep's position change / dt;
        * inverse-dynamics feedforward: gravity, Coriolis and centrifugal, and the inertial torque M dv / dt of each
          substep's velocity change (PhysX's model; with model errors in Gen 3 / 4), clipped to the URDF effort limits.

        Gen 1 tracking study (simulation): a 50 ms step target left the commanded path by up to 8 mm; ramp +
        velocity target 5.8 mm; with the feedforward 0.03 mm (SW-ORC plan margin 0.5 mm)."""
        n = max(1, self._env.cfg.decimation)
        self._k = min(self._k + 1, n)
        e = self._env
        core = e.core
        frac = self._k / n
        chord = self._prev + (self._target - self._prev) * frac
        s_k = core.s_prev + (core.s - core.s_prev) * frac
        off_k = core.off_prev + (core.off - core.off_prev) * frac
        on_path = (core.ref_at(s_k) + off_k).float()
        tgt = torch.where(core.path_ramp[:, None], on_path, chord)
        dt_p = float(e.physics_dt)
        vel = (tgt - self._t_prev) / dt_p
        self._asset.set_joint_position_target(tgt, joint_ids=self._ids)
        self._asset.set_joint_velocity_target(vel, joint_ids=self._ids)
        view = self._asset.root_physx_view
        ids = self._ids
        e = self._env
        # the feedforward model (Gen 3 / 4: with model errors, independent of the plant; ff_scale_* = 1 otherwise)
        g_ff = view.get_gravity_compensation_forces()[:, ids] * e.ff_scale_g
        tau = g_ff * (1.0 + self._gc) + \
            view.get_coriolis_and_centrifugal_compensation_forces()[:, ids] * e.ff_scale_m
        acc = (vel - self._v_prev) / dt_p   # the substep's velocity change: its inertial torque M dv / dt
        if bool((acc.abs() > 1e-6).any()):
            M = view.get_generalized_mass_matrices()[:, ids][:, :, ids]
            tau = tau + torch.einsum("eij,ej->ei", M, acc) * e.ff_scale_m
        self._t_prev, self._v_prev = tgt, vel
        if e.cfg.record:   # evaluation: the commanded and the executed path at the PhysX rate (240 Hz)
            e.record_substep(tgt, s_k, off_k, self._k)
        mode = self._mode
        if mode != "off":
            err = tgt - self._asset.data.joint_pos[:, ids]
            dtp = float(e.physics_dt)
            # anti-windup: the integral term is clamped to a quarter of the effort limit
            cap = 0.25 * self._lim / self._ki
            raw = self._int + err * dtp
            self._int = torch.maximum(torch.minimum(raw, cap), -cap)
            self._sat |= (raw.abs() > cap).any(1)
            e.core.sat_ref = self._sat
            thr = SETTLE_V_RAD_S if e.cfg.settle_v_rad_s is None else float(e.cfg.settle_v_rad_s)
            rest = vel.abs().amax(1, keepdim=True) < thr
            if mode == "rest":   # off (zero, reset) whenever the streamed target moves; integrates only at rest
                self._int = torch.where(rest, self._int, torch.zeros_like(self._int))
            elif self._leak > 0.0:   # "always": a leak, so the integral cannot wind up through reversals
                self._int = self._int * (1.0 - self._leak * dtp)
            if self._gcorr:
                # the integral's torque at rest is the gravity feedforward's error: move it into a per-joint scale on
                # the gravity feedforward (a slow second integrator), which then also acts while the arm moves
                big = g_ff.abs() > 0.5
                obs = torch.where(big & rest, self._ki * self._int / torch.where(big, g_ff, torch.ones_like(g_ff)),
                                  torch.zeros_like(g_ff))
                tau_g = float(e.cfg.gcorr_tau_s) if e.cfg.gcorr_tau_s is not None else DRIVE_C_GCORR_TAU_S
                self._gc = torch.clamp(self._gc + obs * (dtp / tau_g), -0.5, 0.5)
            tau = tau + self._ki * self._int
        # the feedforward stays within the B601-DM joint torques (URDF effort limits); the corner speed limit keeps
        # the step-boundary impulse below them (TransitConfig.corner_dv_rad_s)
        tau = torch.maximum(torch.minimum(tau, self._lim), -self._lim)
        self._asset.set_joint_effort_target(tau, joint_ids=self._ids)

    def reset(self, env_ids=None) -> None:
        q = self._env.core.q_cmd.float()
        if env_ids is None:
            self._prev[:] = q
            self._target[:] = q
            self._t_prev[:] = q
            self._v_prev[:] = 0.0
            self._int[:] = 0.0
            self._gc[:] = 0.0
            self._sat[:] = False
        else:
            self._prev[env_ids] = q[env_ids]
            self._target[env_ids] = q[env_ids]
            self._t_prev[env_ids] = q[env_ids]
            self._v_prev[env_ids] = 0.0
            self._int[env_ids] = 0.0
            self._gc[env_ids] = 0.0     # a new DR draw: a new feedforward error, learned again
            self._sat[env_ids] = False


@configclass
class CoreJointActionCfg(ActionTermCfg):
    class_type: type[ActionTerm] = CoreJointAction
    asset_name: str = "robot"


# ------------------------------------------------------------------ manager term functions
def obs_policy(env: MCoreArmTransitEnv) -> torch.Tensor:
    return env.core.observations(env.core.prev)["policy"]


def obs_critic(env: MCoreArmTransitEnv) -> torch.Tensor:
    return env.core.observations(env.core.prev)["critic"]


def term_core(env: MCoreArmTransitEnv) -> torch.Tensor:
    return env.p4_update()["terminated"]["any"]


def term_time_out(env: MCoreArmTransitEnv) -> torch.Tensor:
    """The episode's own limit (2 x its reference's time by the cell's law + 4 s, >= 10 s) or the global cap."""
    return env.p4_update()["truncated"] | (env.episode_length_buf >= env.max_episode_length - 1)


def rew_transit(env: MCoreArmTransitEnv) -> torch.Tensor:
    out = env.p4_update()
    return (out["reward"]["total"] - env.lam * out["cost_sum"]).float()


def ev_reset(env: MCoreArmTransitEnv, env_ids: torch.Tensor) -> None:
    env.p4_reset(env_ids)


# ------------------------------------------------------------------ configuration
@configclass
class ActionsCfg:
    joints: CoreJointActionCfg = CoreJointActionCfg()


@configclass
class ObservationsCfg:
    @configclass
    class PolicyCfg(ObsGroup):
        core = ObsTerm(func=obs_policy)

    @configclass
    class CriticCfg(ObsGroup):
        core = ObsTerm(func=obs_critic)

    policy: PolicyCfg = PolicyCfg()
    critic: CriticCfg = CriticCfg()


@configclass
class RewardsCfg:
    transit = RewTerm(func=rew_transit, weight=float(S.CONTROL_HZ))   # the manager multiplies by step_dt (1/20 s)


@configclass
class TerminationsCfg:
    core = DoneTerm(func=term_core)                                   # first: runs TransitCore.update once per step
    time_out = DoneTerm(func=term_time_out, time_out=True)


@configclass
class EventsCfg:
    reset = EventTerm(func=ev_reset, mode="reset")


@configclass
class MCoreArmTransitEnvCfg(ManagerBasedRLEnvCfg):
    gen: int = 0
    seed: int = 266
    lam0: float = 0.5
    record: bool = False            # keep every episode's joint trajectory (evaluation)
    k0: int = 0                     # evaluation: the first episode index (its DR draws, PerEpisodeRNG; replays)
    store: tuple = ()               # reference store files (JSON lines of twin-native/bench/p4_refs.py)
    split: str = "train"            # "heldout": evaluation on the held-out pairs, in order
    grade_native: bool = False      # evaluation: no termination on GPU twin violations (graded natively afterwards)
    corner_dv: float | None = None  # override TransitConfig.corner_dv_rad_s (tracking studies)
    gate_scale: float | None = None  # override TransitConfig.gate_scale_mm (heuristic gate studies)
    ff_scale_fixed: float | None = None  # study: every feedforward term scaled by this (all joints, gravity and
    #                                      inertia; the drive-accuracy study, coordinator 2026-12-20)
    settle: bool | None = None       # override the settle integral (default: on for the speed-only generations)
    keep_traj: tuple | None = None   # evaluation: (first_n, margin_mm) keep the 240 Hz paths only of episodes with an
    #                                  index < first_n, a GPU failure / violation, or a GPU margin < margin_mm (the
    #                                  natively graded subset of the Gen 3 / 4 split gate); None: every episode
    vac_hold_s: float | None = None  # override TransitConfig.vac_hold_s (vacuum decay after a loss; re-run option)
    eval_vac: str | None = None      # evaluation: "loss" = vacuum lost at a random point of every wafer leg,
    #                                  "gravity" = gravity-only hold (vacuum off) on every wafer leg (Gen 2 re-gate)
    mu_override: float | None = None  # evaluation: one friction coefficient for every episode (slip control)
    speed_floor: float | None = None  # override TransitConfig.speed_floor (0 = off; study)
    int_mode: str | None = None          # the drive's integral: None = the default (drive mode (c) for the speed-only
    #                                      gens: "always"); "rest" (the settle integral only, reset whenever the target
    #                                      moves: the earlier default), "always" (anti-windup clamp + the leak), "off"
    int_leak_per_s: float | None = None  # "always": leak [1/s]; None = DRIVE_C_LEAK_PER_S for the speed-only gens
    gcorr: bool | None = None            # online gravity-model correction (a per-joint scale on the gravity ff,
    #                                      learned from the integral at rest or slow, applied always); None = on for the
    #                                      speed-only gens (drive mode (c))
    gcorr_tau_s: float | None = None     # its learning time constant [s]; None = DRIVE_C_GCORR_TAU_S
    dwell_s: float = 0.0                 # TransitConfig.dwell_s (rest before the leg; study)
    post_goal_hold_s: float = 0.0        # TransitConfig.post_goal_hold_s (settle overshoot; study)
    settle_v_rad_s: float | None = None   # the settle integral stays on below this commanded joint speed (default
    #                                       SETTLE_V_RAD_S: at rest only); the slow-zone study (MCORE-266, SW-ORC Q18)
    strict_corners: bool | None = None  # override TransitConfig.strict_corners (baseline playback on Gen 0-2 legs)
    baseline: dict | None = None     # episode source -> (t [s], s [rad]) fixed timing (TOPP-RA baseline playback)
    gate_self: str | None = None     # override TransitConfig.gate_self_bound ("global", "pair"; MCORE-274)
    gate_refine: float | None = None  # override TransitConfig.gate_refine_mm (MCORE-274 study)
    gate_mode: str | None = None     # override TransitConfig.gate_mode ("provable", "heuristic", "off")
    ff_error: bool | None = None    # tracking studies: feedforward model errors on / off (None: the generation's DR)
    plant_dr: bool | None = None    # tracking studies: joint friction / damping DR on / off (None: the generation's DR)
    scene: TransitSceneCfg = TransitSceneCfg(num_envs=1024, env_spacing=1.2, replicate_physics=True)
    observations: ObservationsCfg = ObservationsCfg()
    actions: ActionsCfg = ActionsCfg()
    rewards: RewardsCfg = RewardsCfg()
    terminations: TerminationsCfg = TerminationsCfg()
    events: EventsCfg = EventsCfg()
    sim: SimulationCfg = SimulationCfg(dt=PHYSICS_DT, render_interval=DECIMATION)

    def __post_init__(self):
        self.decimation = DECIMATION
        self.episode_length_s = S.generation(self.gen).episode_s
        self.sim.render_interval = DECIMATION


# ------------------------------------------------------------------ environment
class MCoreArmTransitEnv(ManagerBasedRLEnv):
    cfg: MCoreArmTransitEnvCfg

    def load_managers(self):
        gen = S.generation(self.cfg.gen)
        self.gen = gen
        self.lam = float(self.cfg.lam0)
        rules = load_twin_rules()
        self.ev = GpuClearanceEvaluator(load_twin_pack(rules=rules), rules, device=str(self.device))
        steps = int(round(gen.episode_s * S.CONTROL_HZ))
        tcfg = TransitConfig(goal_tol_deg=gen.goal_tol_deg, goal_tol_mm=gen.goal_tol_mm, w_time=gen.w_time,
                             w_jerk=gen.w_jerk, episode_steps=steps, grade_native=self.cfg.grade_native,
                             residual=gen.residual, strict_corners=not gen.residual,
                             speed_floor=0.0 if gen.residual else SPEED_FLOOR)
        if not gen.residual:
            tcfg.gate_mode = "off"   # no position residual: nothing to gate (owner 2026-12-20)
        if self.cfg.corner_dv is not None:
            tcfg.corner_dv_rad_s = float(self.cfg.corner_dv)
        if self.cfg.gate_scale is not None:
            tcfg.gate_scale_mm = float(self.cfg.gate_scale)
        if self.cfg.gate_mode is not None:
            tcfg.gate_mode = self.cfg.gate_mode
        if self.cfg.gate_refine is not None:
            tcfg.gate_refine_mm = float(self.cfg.gate_refine)
        if tcfg.gate_mode == "provable":
            gc = S.gate_constants()
            tcfg.gate_S_mm_per_rad, tcfg.gate_gap_mm = gc["S_mm_per_rad"], gc["gap_mm"]
            tcfg.gate_gap_self_mm = gc["gap_self_mm"]
            tcfg.gate_pair_S = gc["pair_S"]
        if self.cfg.vac_hold_s is not None:
            tcfg.vac_hold_s = float(self.cfg.vac_hold_s)
        if self.cfg.speed_floor is not None:
            tcfg.speed_floor = float(self.cfg.speed_floor)
        tcfg.dwell_s = float(self.cfg.dwell_s)
        tcfg.post_goal_hold_s = float(self.cfg.post_goal_hold_s)
        if self.cfg.strict_corners is not None:
            tcfg.strict_corners = bool(self.cfg.strict_corners)
        if self.cfg.gate_self is not None:
            tcfg.gate_self_bound = self.cfg.gate_self
        store_rows = load_store(self.cfg.store)
        # Raise the ManagerBasedRLEnv global episode_length_s cap ONLY as far as the slow zones in the loaded store
        # require (Condition b: each leg's step_limit still enforces its own base + slow_zone_extra_s budget).
        max_zone_extra_s = max((TransitCore.slow_zone_extra_s(r.get("zones")) for r in store_rows), default=0.0)
        if max_zone_extra_s > 0.0:
            self.cfg.episode_length_s = float(gen.episode_s) + float(math.ceil(max_zone_extra_s))
        self.core = TransitCore(self.ev, CoreConfig(num_envs=self.num_envs), tcfg)
        self.core.dt = self.step_dt
        self.core.act = type(self.core.act)(self.core.act.joint_speed_cap_rad_s, self.step_dt,
                                            self.core.act.filter_alpha)
        self.sampler = TaskSampler(self.ev, gen, store_rows, seed=self.cfg.seed,
                                   split=self.cfg.split)
        self.sampler._next = int(self.cfg.k0)
        self.rng = np.random.default_rng(self.cfg.seed + 1)
        self.dr = S.dr_ranges()
        self.ff_scale_g = torch.ones(self.num_envs, 6, device=self.device)   # feedforward model error (Gen 3 / 4)
        self.ff_scale_m = torch.ones(self.num_envs, 6, device=self.device)
        self.robot = self.scene["robot"]
        self._ids, _ = self.robot.find_joints(JOINTS, preserve_order=True)
        self._fric0 = self.robot.data.joint_friction_coeff[:, self._ids].clone() if hasattr(
            self.robot.data, "joint_friction_coeff") else None
        self._damp0 = self.robot.data.joint_damping[:, self._ids].clone()
        self._p4_step = -1
        self._p4_out: dict[str, Any] | None = None
        self.episodes: list[dict | None] = [None] * self.num_envs
        self.records: list[dict] = []
        self._traj: list[list] = [[] for _ in range(self.num_envs)]
        self._traj_cmd: list[list] = [[] for _ in range(self.num_envs)]   # commanded joint position per step
        self._traj_s: list[list] = [[] for _ in range(self.num_envs)]
        self._traj_off: list[list] = [[] for _ in range(self.num_envs)]
        self.p4_reset(torch.arange(self.num_envs, device=self.device))
        super().load_managers()

    # ------------------------------------------------------------------ per step
    def p4_update(self) -> dict[str, Any]:
        if self._p4_step != self.common_step_counter or self._p4_out is None:
            q = self.robot.data.joint_pos[:, self._ids]
            self._p4_out = self.core.update(q)
            self._p4_step = self.common_step_counter
            if self.cfg.record:   # the executed state after the step's last substep (the rest: record_substep)
                qd = torch.rad2deg(q).cpu().numpy()
                for i in range(self.num_envs):
                    self._traj[i].append(qd[i].tolist())
        return self._p4_out

    def record_substep(self, tgt: torch.Tensor, s_k: torch.Tensor, off_k: torch.Tensor, k: int) -> None:
        """Evaluation: the commanded target, the reference position [rad of arc] and the offset [deg] at every
        substep, and the executed state before it (after the previous substep) from the second substep on."""
        qc = torch.rad2deg(tgt.double()).cpu().numpy()
        ss = s_k.cpu().numpy()
        of = torch.rad2deg(off_k).cpu().numpy()
        qd = torch.rad2deg(self.robot.data.joint_pos[:, self._ids]).cpu().numpy() if k >= 2 else None
        for i in range(self.num_envs):
            self._traj_cmd[i].append(qc[i].tolist())
            self._traj_s[i].append(float(ss[i]))
            self._traj_off[i].append(of[i].tolist())
            if qd is not None:
                self._traj[i].append(qd[i].tolist())

    # ------------------------------------------------------------------ reset
    def p4_reset(self, env_ids: torch.Tensor) -> None:
        if not isinstance(env_ids, torch.Tensor):
            env_ids = torch.as_tensor(env_ids, device=self.device)
        env_ids = env_ids.to(self.device).long()
        n = len(env_ids)
        if n == 0:
            return
        if self.cfg.record:
            self._close_records(env_ids)
        g, dev, t = self.gen, self.device, self.ev.tables_np
        f64 = dict(dtype=torch.float64, device=dev)
        dr = self.dr
        rng = self.rng if self.cfg.split == "train" else \
            PerEpisodeRNG(self.cfg.seed, self.sampler._next + np.arange(n))   # same draws per episode (control)
        if g.dr:
            mu = rng.uniform(dr["mu_s"].lo, dr["mu_s"].hi, n)
            mass = rng.uniform(dr["wafer_mass_g"].lo, dr["wafer_mass_g"].hi, n) * 1e-3
            off = rng.uniform(dr["wafer_offset_mm"].lo, dr["wafer_offset_mm"].hi, (n, 2)) * 1e-3
            lat = rng.integers(int(dr["latency_steps"].lo), int(dr["latency_steps"].hi) + 1, n)
            noise = np.full(n, math.radians(dr["q_noise_deg"].hi))
            fr = rng.uniform(dr["joint_friction_scale"].lo, dr["joint_friction_scale"].hi, n)
            dp = rng.uniform(dr["joint_damping_scale"].lo, dr["joint_damping_scale"].hi, n)
        else:
            mu = np.full(n, 0.25) if g.wafer == "none" else rng.uniform(dr["mu_s"].lo, dr["mu_s"].hi, n)
            mass = np.full(n, 9.6e-3)
            off = np.zeros((n, 2))
            lat = np.zeros(n, int)
            noise = np.zeros(n)
            fr = np.ones(n)
            dp = np.ones(n)
        if self.cfg.mu_override is not None:
            mu = np.full(n, float(self.cfg.mu_override))
        k0 = self.sampler._next
        eps = self.sampler.sample(n, mu)
        vac = np.array([ep.vac for ep in eps])
        t_loss = np.full(n, math.inf)
        is_w = np.array([bool(ep.wafer) and ep.tool == "fork" for ep in eps])
        if self.cfg.eval_vac == "gravity":
            vac = vac & ~is_w
        elif self.cfg.eval_vac == "loss":   # anywhere from 5 % to 95 % of the leg's cell-timing duration
            ref_s = np.array([max(0.5, float(ep.ref_s or 0.0)) for ep in eps])
            t_loss = np.where(is_w, rng.uniform(0.05, 0.95, n) * ref_s, math.inf)
        if g.dr:
            fault = np.array([ep.wafer and ep.vac for ep in eps]) & (rng.random(n) < dr["vacuum_fault_prob"].hi)
            t_draw = rng.uniform(0.5, 3.0, n)   # one draw per episode (the per-episode generators stay aligned)
            t_loss[fault] = t_draw[fault]
        q0 = torch.as_tensor(np.radians([ep.q0 for ep in eps]), **f64)
        q1 = torch.as_tensor(np.radians([ep.q1 for ep in eps]), **f64)
        ref = np.empty((n, K_REF, 6))
        for i, ep in enumerate(eps):
            r = np.radians(np.asarray(ep.ref, float))
            ref[i, :len(r)] = r
            ref[i, len(r):] = r[-1]
        ref = torch.as_tensor(ref, **f64)
        tool = torch.as_tensor([tool_index(ep.tool) for ep in eps], device=dev)
        wafer = torch.as_tensor([ep.wafer and tool_index(ep.tool) == 0 for ep in eps], device=dev)
        lids = torch.as_tensor([[ep.arts.get(k, 0.0) for k in LIDS] for ep in eps], **f64)
        own = torch.zeros(n, len(t.station_names), dtype=torch.bool, device=dev)
        absent = torch.as_tensor(np.stack([self.sampler.absent_for(ep.loc) for ep in eps]), device=dev)
        for i, ep in enumerate(eps):
            for s in ep.own:
                if s in t.station_names:
                    own[i, t.station_names.index(s)] = True
        dr_vec = torch.as_tensor(np.stack([mu, mass / 9.6e-3, lat / 2.0, fr, dp, vac.astype(float)], 1), **f64)
        if g.dr:
            if self.core.static_xf is None:
                self.core.static_xf = torch.eye(4, **f64).repeat(self.num_envs, len(t.static_keys), 1, 1)
            self.core.static_xf[env_ids] = self.sampler.static_offsets(
                n, {"station_yaw": (dr["station_yaw_deg"].lo, dr["station_yaw_deg"].hi),
                    "station_xy": (dr["station_xy_mm"].lo, dr["station_xy_mm"].hi)},
                rng=None if self.cfg.split == "train" else rng)
        ff_err = g.dr if self.cfg.ff_error is None else self.cfg.ff_error
        if not (g.dr if self.cfg.plant_dr is None else self.cfg.plant_dr):
            fr, dp = np.ones(n), np.ones(n)
        if self.cfg.ff_scale_fixed is not None:   # study: one fixed feedforward scale
            self.ff_scale_g[env_ids] = float(self.cfg.ff_scale_fixed)
            self.ff_scale_m[env_ids] = float(self.cfg.ff_scale_fixed)
        elif ff_err:   # the drive's feedforward model errors (coordinator 2026-12-20), independent of the plant
            fm, fp = dr["ff_model_scale"], dr["ff_payload_scale"]
            sg = rng.uniform(fm.lo, fm.hi, (n, 6)) * rng.uniform(fp.lo, fp.hi, (n, 1))
            sm = rng.uniform(fm.lo, fm.hi, (n, 6))
            self.ff_scale_g[env_ids] = torch.as_tensor(sg, dtype=torch.float32, device=dev)
            self.ff_scale_m[env_ids] = torch.as_tensor(sm, dtype=torch.float32, device=dev)
        # PhysX: joint state, targets, damping / friction DR
        self.robot.write_joint_state_to_sim(q0.float(), torch.zeros_like(q0).float(), joint_ids=self._ids,
                                            env_ids=env_ids)
        self.robot.set_joint_position_target(q0.float(), joint_ids=self._ids, env_ids=env_ids)
        damp = self._damp0[env_ids] * torch.as_tensor(dp, device=dev, dtype=torch.float32)[:, None]
        self.robot.write_joint_damping_to_sim(damp, joint_ids=self._ids, env_ids=env_ids)
        if self._fric0 is not None:
            fric = self._fric0[env_ids] * torch.as_tensor(fr, device=dev, dtype=torch.float32)[:, None]
            self.robot.write_joint_friction_coefficient_to_sim(fric, joint_ids=self._ids, env_ids=env_ids)
        self.core.reset_transit(env_ids, q0, q1, tool, wafer, lids, own, absent,
                                torch.as_tensor(mu, **f64), torch.as_tensor(vac, device=dev),
                                torch.as_tensor(mass, **f64), torch.as_tensor(lat, device=dev),
                                torch.as_tensor(t_loss, **f64), torch.as_tensor(off, **f64),
                                torch.as_tensor(noise, **f64), dr_vec, ref,
                                torch.as_tensor([ep.ref_s for ep in eps], **f64), [ep.gate for ep in eps])
        self.core.set_zones(env_ids, [ep.zones or [] for ep in eps])   # slow zones (SW-ORC Q18)
        if self.cfg.baseline is not None:
            self.core.set_schedule(env_ids, [self.cfg.baseline.get(ep.source) for ep in eps])
        for j, i in enumerate(env_ids.tolist()):
            self.episodes[i] = dict(episode_record(eps[j], float(mu[j]), bool(vac[j]), float(t_loss[j])),
                                    k=int(k0 + j))   # index in the held-out order (the DR draw, PerEpisodeRNG)
            self._traj[i] = [list(eps[j].q0)]
            self._traj_cmd[i] = [list(eps[j].q0)]
            self._traj_s[i] = [0.0]
            self._traj_off[i] = [[0.0] * 6]

    def _close_records(self, env_ids: torch.Tensor) -> None:
        """Evaluation: store the ending episode with its joint trajectory and outcome."""
        ep = self.core.ep
        for i in env_ids.tolist():
            rec = self.episodes[i]
            if rec is None or ep["steps"][i] <= 0:
                continue
            out = {k: float(v[i]) for k, v in ep.items()}
            kt = self.cfg.keep_traj
            keep = kt is None or rec.get("k", 0) < kt[0] or out["success"] <= 0 or out["violation"] > 0 or \
                out["red"] > 0 or out["min_clear"] < kt[1]
            self.records.append(dict(rec, env=i, traj=self._traj[i] if keep else None,
                                     traj_cmd=self._traj_cmd[i] if keep else None,
                                     traj_s=self._traj_s[i] if keep else None,
                                     traj_off=self._traj_off[i] if keep else None, outcome=out,
                                     dt=self.step_dt / max(1, self.cfg.decimation)))   # samples at 240 Hz


def make_cfg(gen: int, num_envs: int, seed: int = 266, record: bool = False,
             store: tuple = (), split: str = "train") -> MCoreArmTransitEnvCfg:
    cfg = MCoreArmTransitEnvCfg()
    cfg.gen = gen
    cfg.split = split
    cfg.grade_native = split != "train"
    cfg.store = tuple(str(x) for x in store)
    cfg.seed = seed
    cfg.record = record
    cfg.scene.num_envs = num_envs
    cfg.__post_init__()
    return cfg


gym.register(id="MCoreArmTransit-v0", entry_point=f"{__name__}:MCoreArmTransitEnv", disable_env_checker=True,
             kwargs={"env_cfg_entry_point": f"{__name__}:MCoreArmTransitEnvCfg"})

__all__ = ["DECIMATION", "MCoreArmTransitEnv", "MCoreArmTransitEnvCfg", "TOOLS", "make_cfg"]
