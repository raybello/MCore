"""Vectorised CMDP core of the Phase 3 arm-motion environment (torch, GPU) (MCORE-265).

Plane: [MCORE-265](https://plane.raybello.com/voltpak/browse/MCORE-265/) (SW-ORC)

``CmdpCore`` holds the batched state of ``E`` envs and applies one control step: the policy action is filtered and
bounded (``cmdp_spec.filter_action``), scaled to the TCP speed cap, overridden by the Cat 1 stop when a door opens
(``safety_spec``), integrated, and then checked: twin rules on GPU (``GpuClearanceEvaluator``), shutter band,
wafer friction cone and slip (non-inertial fork-frame model of Phase 2, ``wafer_physics``), kinetic energy. It
returns the asymmetric observations, the reward terms, the CMDP costs and the terminations, all computed by the
``cmdp_spec`` functions the unit tests cover.

Joint dynamics here are the filtered kinematic integration (the action is the joint step). ``isaaclab_env``
runs the same core inside an Isaac Lab ``DirectRLEnv`` with the PhysX B601-DM articulation tracking the targets.

Training aid only (ADR-0025): no output of this module reaches the arm. A deployed policy's targets go through
``mcore_orc.twin`` / ``mcore_twin_native`` first, and the hardware chain (ELC-PWR / SAF-HAZ) stays independent.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Any

import numpy as np
import torch

from .. import cmdp_spec as C
from ..kinematics_ref import URDF_COM_M, URDF_MASS_KG
from ..physics_spec import PEEK_STATIC_FRICTION_NOMINAL, STANDARD_GRAVITY_M_S2, TRAINING_SOLVER_SPEC
from ..safety_spec import SafetySpec, load_safety_spec
from ..sources import sw_orc_joint_speed_rad_s
from ..twin_rules import RuleClass
from ..wafer_physics import VACUUM_HOLD_FORCE_N, WAFER_MASS_KG
from .clearance import ClearanceResult, GpuClearanceEvaluator, Scene

LIDS = ("CTS-SPN.lid", "WET-BNC.lid", "CUR-HOT.lid", "WET-EXH.shutter")
# barrier scale per rule class: margins are mm, except the joint margin (deg -> 1 deg ~ 1 mm) and sigma (m/rad:
# 0.01 m/rad ~ 10 mm); design parameters of the reward, not safety numbers
_CLASS_SCALE = {RuleClass.JOINT_MARGIN: 1.0, RuleClass.SIGMA_MIN: 1000.0, RuleClass.SHUTTER_BAND: 1.0,
                RuleClass.PADDLE_TILT: 1.0}   # paddle tilt margin: 1 deg ~ 1 mm (MCORE-266)


@dataclass
class CoreConfig:
    num_envs: int = 256
    episode_steps: int = 600                      # 10 s at the 60 Hz control step
    action: C.ActionSpec | None = None
    reward: C.RewardSpec = field(default_factory=C.RewardSpec)
    cost: C.CostSpec = field(default_factory=C.CostSpec)
    mu_s: float = PEEK_STATIC_FRICTION_NOMINAL    # wee_params MU_PEEK_SI nominal (UNVERIFIED there)
    vacuum_on: bool = True
    goal_tol_m: float = 0.005                     # design parameter: success radius of the TCP goal
    door_event_prob: float = 0.0                  # per-step probability of a door opening (curriculum / DR)


class CmdpCore:
    def __init__(self, ev: GpuClearanceEvaluator, cfg: CoreConfig, safety: SafetySpec | None = None):
        self.ev, self.cfg = ev, cfg
        self.dev = ev.device
        self.safety = safety or load_safety_spec()
        dt = TRAINING_SOLVER_SPEC.control_dt_s
        self.act = cfg.action or C.ActionSpec(float(sw_orc_joint_speed_rad_s().value), dt)
        self.dt = self.act.control_dt_s
        E = cfg.num_envs
        f64 = dict(dtype=torch.float64, device=self.dev)
        self.q = torch.zeros(E, 6, **f64)
        self.hist = torch.zeros(3, E, 6, **f64)          # q at t-1, t-2, t-3 (jerk)
        self.v = torch.zeros(E, 6, **f64)
        self.last_a = torch.zeros(E, 6, **f64)
        self.tool = torch.zeros(E, dtype=torch.long, device=self.dev)
        self.wafer = torch.zeros(E, dtype=torch.bool, device=self.dev)
        self.lids = torch.zeros(E, len(LIDS), **f64)
        self.door = torch.zeros(E, dtype=torch.bool, device=self.dev)
        self.dev_mode = torch.zeros(E, dtype=torch.bool, device=self.dev)
        self.t_door = torch.zeros(E, **f64)
        self.v0_door = torch.zeros(E, **f64)
        self.goal = torch.zeros(E, 3, **f64)
        self.step_i = torch.zeros(E, dtype=torch.long, device=self.dev)
        self.slip = torch.zeros(E, 2, **f64)             # wafer slip on the pads (paddle x, y) [m]
        self.slip_v = torch.zeros(E, 2, **f64)
        self.own_mask = torch.zeros(E, len(ev.tables_np.station_names), dtype=torch.bool, device=self.dev)
        self.absent = torch.zeros(E, len(ev.tables_np.unit_names), dtype=torch.bool, device=self.dev)
        self.prev = {}
        self.mass = torch.as_tensor(URDF_MASS_KG[1:], **f64)                         # link1..link6
        self.com = torch.as_tensor(URDF_COM_M[1:], **f64)
        self.art_idx = [ev.tables_np.art_names.index(k) if k in ev.tables_np.art_names else -1 for k in LIDS]
        self.class_scale = torch.ones(len(C.BARRIER_CLASSES), **f64)
        for c, s in _CLASS_SCALE.items():
            self.class_scale[C.BARRIER_CLASSES.index(c)] = s
        self.class_weight = torch.as_tensor(C.BARRIER_WEIGHT, **f64)
        self.slip_limit_m = float(self.safety.wafer_slip_mm.value) * 1e-3

    # ------------------------------------------------------------------ scene and kinematics
    def scene(self) -> Scene:
        art = torch.zeros(self.q.shape[0], len(self.ev.tables_np.art_names), dtype=torch.float64, device=self.dev)
        for j, ai in enumerate(self.art_idx):
            if ai >= 0:
                art[:, ai] = self.lids[:, j]
        return Scene(torch.rad2deg(self.q), self.tool, self.wafer, self.own_mask, art, self.absent)

    def _kin(self, scene: Scene) -> dict[str, torch.Tensor]:
        F = self.ev.frames(scene)
        fr = F["_fr"]                                                               # deck m
        com = torch.einsum("eiab,ib->eia", fr[:, 1:, :3, :3], self.com) + fr[:, 1:, :3, 3]
        pad = F["paddle"].clone()
        pad[:, :3, 3] = (pad[:, :3, 3] - torch.tensor([0, 0, self.ev.dz], dtype=pad.dtype, device=self.dev)) * 1e-3
        return {"tcp": F["_tcp"], "com": com, "paddle": pad, "R": F["_flange"][:, :3, :3]}

    # ------------------------------------------------------------------ reset
    def reset(self, env_ids: torch.Tensor, q0_rad: torch.Tensor, goal_m: torch.Tensor, tool: torch.Tensor,
              wafer: torch.Tensor, lids: torch.Tensor, own_mask: torch.Tensor, absent: torch.Tensor) -> None:
        self.q[env_ids] = q0_rad
        self.hist[:, env_ids] = q0_rad[None]
        self.v[env_ids] = 0.0
        self.last_a[env_ids] = 0.0
        self.goal[env_ids] = goal_m
        self.tool[env_ids], self.wafer[env_ids] = tool, wafer
        self.lids[env_ids] = lids
        self.own_mask[env_ids], self.absent[env_ids] = own_mask, absent
        self.door[env_ids] = False
        self.dev_mode[env_ids] = False
        self.step_i[env_ids] = 0
        self.slip[env_ids] = 0.0
        self.slip_v[env_ids] = 0.0
        m0 = self._measure(self.scene(), first=True)
        if not self.prev:
            self.prev = m0
        else:   # partial reset: only the reset envs take the fresh measurement
            for k, v in m0.items():
                if isinstance(v, torch.Tensor) and v.shape[:1] == self.q.shape[:1]:
                    self.prev[k][env_ids] = v[env_ids]

    # ------------------------------------------------------------------ step
    @torch.no_grad()
    def step(self, action: torch.Tensor) -> dict[str, Any]:
        """Kinematic step: the joints reach the commanded targets (``command`` then ``update``)."""
        return self.update(self.command(action))

    @torch.no_grad()
    def command(self, action: torch.Tensor) -> torch.Tensor:
        """Joint position targets [rad] for this control step: the filtered, bounded action, scaled to the TCP speed
        cap and, while a door is open (AUTO, or DEV without the enabling device), to the Cat 1 stop envelope."""
        E, dt = self.q.shape[0], self.dt
        p = self.prev
        # door events (curriculum / DR): Cat 1 stop from the trigger on (ICD-09 9.5)
        if self.cfg.door_event_prob > 0:
            new = (~self.door) & (torch.rand(E, device=self.dev) < self.cfg.door_event_prob)
            self.v0_door = torch.where(new, p["v_tcp"], self.v0_door)
            self.t_door = torch.where(new, 0.0, self.t_door)
            self.door |= new
        dq, v = C.filter_action(torch, action.double(), self.v, self.act)
        cap = float(self.safety.tcp_speed_cap_mm_s.value) * 1e-3
        # TCP speed cap: scale this step by the speed it would give (linearised: Jacobian of the last step)
        v_pred = p["v_tcp"] * (dq.norm(dim=1) / torch.clamp(p["dq_norm"], min=1e-9))
        k = C.tcp_speed_scale(torch, v_pred, cap * 0.98)
        stopping = self.door & ~self.dev_mode
        a_stop = torch.where(self.wafer, float(self.safety.cat1_decel_wafer_m_s2.value),
                             float(self.safety.cat1_decel_m_s2.value))
        v_allowed = torch.clamp(self.v0_door - a_stop * (self.t_door + dt), min=0.0)
        v_allowed = torch.where(self.t_door + dt >= float(self.safety.k5_open_s.value), 0.0, v_allowed)
        k_stop = torch.clamp(v_allowed / torch.clamp(v_pred, min=1e-9), max=1.0)
        k = torch.where(stopping, torch.minimum(k, k_stop), k)
        dq = dq * k[:, None]
        v = v * k[:, None]
        self.v, self.last_a = v, action.double().clamp(-1, 1)
        self._stopping, self._a_stop, self._cap = stopping, a_stop, cap
        return torch.clamp(self.q + dq, torch.deg2rad(self.ev.q_lo), torch.deg2rad(self.ev.q_hi))

    @torch.no_grad()
    def update(self, q_actual: torch.Tensor) -> dict[str, Any]:
        """Measure the state the joints reached (the targets in the kinematic core, the PhysX joint state in Isaac
        Lab): twin rules, wafer, interlocks; returns observations, reward terms, costs and terminations."""
        dt, rs = self.dt, self.cfg.reward
        p = self.prev
        stopping, a_stop, cap = self._stopping, self._a_stop, self._cap
        self.hist = torch.stack([self.q, self.hist[0], self.hist[1]])
        self.q = q_actual.double()
        self.t_door = torch.where(self.door, self.t_door + dt, self.t_door)
        self.step_i += 1
        m = self._measure(self.scene(), prev=p)
        # rewards
        jerk2 = C.jerk_sq(torch, self.q, self.hist[0], self.hist[1], self.hist[2], dt)
        acc = (self.q - 2 * self.hist[0] + self.hist[1]) / dt ** 2
        acc_prev = (self.hist[0] - 2 * self.hist[1] + self.hist[2]) / dt ** 2
        inertia = self.mass.sum() * 0.1 ** 2      # design proxy: torque ~ I * qdd (I of the whole arm at 0.1 m)
        tr2 = C.torque_rate_sq(torch, inertia * acc, inertia * acc_prev, dt)
        success = (m["d_goal"] < self.cfg.goal_tol_m).double()
        rew = C.reward(torch, rs, p["d_goal"], m["d_goal"], p["barrier"], m["barrier"], jerk2, tr2, m["eta"],
                       m["tilt_margin"], success)
        # costs and terminations
        band_breach = m["res"].in_band & (self.lids[:, LIDS.index("WET-EXH.shutter")] < 1.0)
        env_v = torch.where(stopping, torch.clamp(self.v0_door - a_stop * self.t_door, min=0.0), math.inf)
        env_v = torch.where(stopping & (self.t_door >= float(self.safety.k5_open_s.value)), 0.0, env_v) + 0.002
        breach = C.interlock_breach(torch, self.door, self.dev_mode, m["v_tcp"], env_v, band_breach)
        cost = C.costs(torch, m["res"].status, band_breach, m["v_tcp"], torch.full_like(m["v_tcp"], cap), m["eta"],
                       m["ke"], self.cfg.cost)
        term = C.terminations(torch, m["res"].status, self.slip.norm(dim=1), self.slip_limit_m, m["drop"], breach)
        trunc = self.step_i >= self.cfg.episode_steps
        self.prev = m
        return {"obs": self.observations(m), "reward": rew, "cost": cost, "terminated": term,
                "truncated": trunc, "success": success.bool(), "metrics": m}

    def _measure(self, scene: Scene, prev: dict | None = None, first: bool = False) -> dict[str, Any]:
        res: ClearanceResult = self.ev.evaluate(scene)
        kin = self._kin(scene)
        dt = self.dt
        tcp, com, pad = kin["tcp"], kin["com"], kin["paddle"]
        if first or prev is None:
            v_tcp = torch.zeros(tcp.shape[0], dtype=tcp.dtype, device=self.dev)
            vel_pad = torch.zeros_like(tcp)
            v_com = torch.zeros_like(com)
            acc_pad = torch.zeros_like(tcp)
        else:
            v_tcp = (tcp - prev["tcp"]).norm(dim=1) / dt
            vel_pad = (pad[:, :3, 3] - prev["pad"][:, :3, 3]) / dt
            acc_pad = (vel_pad - prev["vel_pad"]) / dt
            v_com = (com - prev["com"]) / dt
        ke = 0.5 * (self.mass[None] * (v_com * v_com).sum(-1)).sum(-1)
        # wafer on the pads: non-inertial friction cone (wafer_physics.evaluate_friction_cone, vectorised; the
        # rotational transport terms are dropped at the pad centre, where r_w = 0)
        n_hat = pad[:, :3, 2]
        g = torch.tensor([0.0, 0.0, -STANDARD_GRAVITY_M_S2], dtype=tcp.dtype, device=self.dev)
        a_eff = acc_pad - g
        a_perp = (a_eff * n_hat).sum(-1)
        a_par = a_eff - a_perp[:, None] * n_hat
        f_vac = VACUUM_HOLD_FORCE_N if self.cfg.vacuum_on else 0.0
        eff_n = a_perp + f_vac / WAFER_MASS_KG
        mu = self.cfg.mu_s
        eta = torch.where(eff_n > 0, a_par.norm(dim=1) / (mu * torch.clamp(eff_n, min=1e-9)), math.inf)
        eta = torch.where(self.wafer, eta, 0.0)
        # slip (mu_d = mu_s, Phase 2 model decision): excess tangential acceleration integrates on the pads
        R = pad[:, :3, :3]
        a_par_p = torch.einsum("eji,ej->ei", R, a_par)[:, :2]
        excess = torch.clamp(a_par.norm(dim=1) - mu * torch.clamp(eff_n, min=0.0), min=0.0)
        dirn = a_par_p / torch.clamp(a_par_p.norm(dim=1, keepdim=True), min=1e-12)
        slipping = self.wafer & (eta > 1.0) & (not first)
        if not first:
            self.slip_v = torch.where(slipping[:, None], self.slip_v + dirn * excess[:, None] * dt, 0.0 * self.slip_v)
            self.slip = self.slip + self.slip_v * dt
        drop = self.wafer & (eff_n <= 0.0)
        tilt = torch.acos(torch.clamp(n_hat[:, 2], -1.0, 1.0))
        crit = math.atan(mu) if f_vac == 0 else math.radians(90.0)
        tilt_margin = torch.where(self.wafer, crit - tilt, math.pi)
        d_goal = (tcp - self.goal).norm(dim=1)
        cm = res.class_margin[:, [int(c) for c in C.BARRIER_CLASSES]]
        barrier = C.barrier_potential(torch, cm, self.cfg.reward, self.class_scale, self.class_weight)
        dq_norm = (self.q - self.hist[0]).norm(dim=1)
        return {"res": res, "tcp": tcp, "com": com, "pad": pad, "vel_pad": vel_pad, "v_tcp": v_tcp, "ke": ke,
                "eta": torch.where(torch.isinf(eta), 1e3, eta), "drop": drop, "tilt_margin": tilt_margin,
                "d_goal": d_goal, "barrier": barrier, "class_margin": cm, "dq_norm": dq_norm}

    # ------------------------------------------------------------------ observations
    def observations(self, m: dict[str, Any]) -> dict[str, torch.Tensor]:
        lo, hi = torch.deg2rad(self.ev.q_lo), torch.deg2rad(self.ev.q_hi)
        qn = 2 * (self.q - lo) / (hi - lo) - 1
        tool1h = torch.nn.functional.one_hot(self.tool, 3).double()
        actor = torch.cat([qn, self.v / self.act.joint_speed_cap_rad_s, self.goal - m["tcp"],
                           torch.zeros_like(m["tcp"]), tool1h, self.wafer.double()[:, None], self.lids,
                           torch.stack([self.door, self.dev_mode], 1).double(), self.last_a], 1)
        cm = torch.clamp(m["class_margin"] * 1e-3, -0.05, 0.1)
        dr = torch.tensor([self.cfg.mu_s, 1.0, WAFER_MASS_KG, 1.0, 0.0, 1.0], dtype=torch.float64,
                          device=self.dev).expand(self.q.shape[0], 6)
        critic = torch.cat([actor, cm, self.slip, m["eta"][:, None].clamp(max=10.0),
                            m["tilt_margin"][:, None], dr], 1)
        return {"policy": actor.float(), "critic": critic.float()}


def obs_dims() -> tuple[int, int]:
    """(actor, critic) observation sizes (cmdp_spec terms)."""
    a = C.obs_dim(C.ACTOR_TERMS)
    return a, a + C.obs_dim(C.PRIVILEGED_TERMS)


__all__ = ["CmdpCore", "CoreConfig", "obs_dims", "np"]
