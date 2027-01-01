"""Phase 4 transit core: the Phase 3 CMDP core with joint-space goals, per-env DR and vacuum-loss faults (MCORE-266).

Plane: [MCORE-266](https://plane.raybello.com/voltpak/browse/MCORE-266/) (SW-ORC)

``TransitCore`` extends ``CmdpCore`` (Phase 3) and keeps its reward, cost and termination functions
(``cmdp_spec``) and the GPU twin-rule evaluator (rules read from twin.yaml; the 30 deg paddle tilt bound is a rule
class there, so a tilted wafer costs and terminates like any twin violation). It adds:

* **Joint-space goals.** A transit leg ends at a taught joint pose (SW-ORC then runs the hand-off from it): success is
  every joint within ``goal_tol_deg`` and the TCP within ``goal_tol_mm``; progress shaping on a joint + TCP distance.
* **Per-env physics DR** (``p4_spec.dr_ranges``): static friction mu_s, vacuum on / off, wafer mass, wafer offset on
  the pads (initial slip state), action latency 0-2 steps, joint-angle noise; station pose offsets go to the
  evaluator (``Scene.static_xf``); joint friction / damping are set on the PhysX articulation by the env.
* **Vacuum-loss faults.** At ``t_loss`` the vacuum drops; the policy learns of it ``VACUUM_DETECT_S`` (50 ms,
  ARM-WEE-R03) later through the ``vacuum`` observation. From then on the task is: bring the paddle under the friction
  angle atan(mu_s) along a twin-clean motion, then stop (coordinator decision 2026-12-20); success = tilt under
  atan(mu_s) - 1 deg, TCP under 5 mm/s, joints under 1 deg/s, no drop, slip < 0.25 mm.
* **Costs.** Phase 3 costs plus ``slip`` (radial slip over 0.25 mm, MCORE-266 Gen 2). **Terminations.** Phase 3 ones
  plus any twin violation (amber or red: the shield refuses both), and success.
* **Observations.** Actor: the Phase 3 actor terms (goal orientation error filled in) + joint goal error + vacuum
  state (as SW-ORC reads it) + the twin's per-class margins (SW-ORC computes them from the joint read-back at run time:
  the shield does). Critic: actor + slip, friction-cone use, tilt margin, DR parameters, time left.

Training aid only (ADR-0025): no output reaches the arm except through ``mcore_orc.twin`` / ``mcore_twin_native``.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Any

import torch

from .. import cmdp_spec as C
from ..p4_spec import SLIP_LIMIT_P4_MM, VACUUM_DETECT_S
from ..physics_spec import STANDARD_GRAVITY_M_S2
from ..twin_rules import RuleClass
from ..wafer_physics import VACUUM_HOLD_FORCE_N, WAFER_MASS_KG
from .clearance import ClearanceResult, Scene
from .cmdp_core import LIDS, CmdpCore, CoreConfig

N_CLASS_OBS = len(C.BARRIER_CLASSES)
# distance classes (mm): the smallest clearance reported per episode
DIST_CLASSES = tuple(i for i, c in enumerate(C.BARRIER_CLASSES)
                     if c not in (RuleClass.JOINT_MARGIN, RuleClass.SIGMA_MIN, RuleClass.SHUTTER_BAND,
                                  RuleClass.SELF_NEAR, RuleClass.PADDLE_TILT))
# the margin-bound gate's margins: static pairs (arm / tool / wafer to the cell) and self pairs (both bodies move:
# the gate
# halves their margin); SELF_NEAR carries the 5 mm self rules the native twin applies (link3 - link6 at 5 mm)
GATE_STATIC_CLASSES = tuple(i for i in DIST_CLASSES if C.BARRIER_CLASSES[i] != RuleClass.SELF)
GATE_SELF_CLASSES = tuple(i for i, c in enumerate(C.BARRIER_CLASSES) if c in (RuleClass.SELF, RuleClass.SELF_NEAR))


N_REF_OBS = 6 + 6 + 6 + 1 + 1 + 1   # reference point, look-ahead points, progress, remaining arc, last speed
ACTION_DIM = 7                      # 6 bounded joint offsets about the reference point + 1 speed along it


def actor_dim() -> int:
    return C.obs_dim(C.ACTOR_TERMS) + 6 + 1 + N_CLASS_OBS + N_REF_OBS


def critic_dim() -> int:
    return actor_dim() + 3 + 1 + 6 + 1


@dataclass
class TransitConfig:
    goal_tol_deg: float = 0.5
    goal_tol_mm: float = 2.0
    w_time: float = 0.01
    w_jerk: float = 1e-6
    w_progress_q: float = 3.0      # weight of the joint distance [rad] in the progress distance (TCP in metres):
                                   # the goal is a joint pose (0.3 let the TCP term dominate; Gen 0 it 100 snapshot)
    w_near: float = 2.0            # precision shaping: w * (exp(-e/s) - exp(-e_prev/s)), e = largest joint error [deg]
    residual_gain: float = 0.5     # (record only: the Gen 0 v2 P-term toward the goal; replaced by the reference)
    residual_bound_deg: float = 3.0  # |target - reference point| per joint, tapering to 0 at both ends (decisions):
                                     # one control step of travel at the joint speed cap (60 deg/s x 50 ms)
    w_track: float = 3.0           # potential weight of the joint distance to the reference point [rad]
    carrot_wait: float = 2.0       # the reference point waits while the arm is more than this x bound behind it
    lookahead_deg: tuple = (6.0, 15.0)  # actor: reference points this far ahead along the arc [deg]
    corner_dv_rad_s: float = 0.10  # largest joint-velocity jump at a reference corner (speed x direction change);
                                   # the drive's tracking error at a corner grows with it (Gen 1 tracking study)
    path_decel_rad_s2: float = 2.0  # path acceleration / deceleration limit [rad/s^2, Chebyshev arc]: the velocity
                                    # change per 50 ms step (0.10 rad/s) matches corner_dv_rad_s, so the drive's
                                    # inertial feedforward stays inside the URDF effort limits (Gen 0 tracking: an
                                    # unlimited start step clipped it and left the path by up to 1 mm)
    offset_rate_rad_s: float = 0.20  # largest rate of change of the policy's offsets (bounds their velocity jumps)
    gate_mode: str = "provable"     # "provable": offset <= (margin - DR - gap) / S, a bound (coordinator option A);
                                    # "heuristic": b x clamp(margin / gate_scale_mm) (first Gen 1 re-gate); "off"
    gate_scale_mm: float = 10.0     # heuristic mode only
    gate_S_mm_per_rad: float = 0.0  # mode "provable": S (p4_spec.gate_constants, benchmarks/p4_gate_bound.json)
    gate_gap_mm: float = 0.0        # mode "provable": GPU-over-native gap, static pairs (benchmarks/p4_margin_gap.json)
    gate_gap_self_mm: float = 0.0   # mode "provable": the same for the self pairs
    gate_self_bound: str = "global"  # mode "provable", self pairs: "global" = 2 S; "pair" = S_pair of the joints
    #                                  between
    #                                  the two bodies (gate_bound.compute_pairs; 2 S where the table has no entry)
    gate_pair_S: dict | None = None  # "a|b" -> S_pair [mm/rad] (p4_spec.gate_constants)
    gate_points: int = 96           # reference samples for the margin profile (GPU lower bound, at reset)
    gate_refine_mm: float = 5.0     # evaluator refine margin for the gate profile (MCORE-274): pairs are exact
    #                                 only up to rule + this; above it the margin is a lower bound near it, which caps
    #                                 the gate (5 mm = the evaluator's default; 100 mm lets the gate open, a study)
    gate_dr_mm: float = 0.5         # subtracted from the profile: station-pose DR (<= 0.23 mm, 0.15 deg) not applied
    time_per_ref_s: float = 2.0     # episode time limit: this x the reference's time with the cell's timing law
    time_extra_s: float = 4.0       # + this, at least 10 s, at most episode_steps (Gen 1 gate: a fixed 10 s cut off
                                    # 16 of 278 held-out legs; recipe legs take up to 13.6 s by the cell's law and the
                                    # policy executes 1.3-1.85 x that)
    near_scale_deg: float = 2.0    # (potential-based, keeps the optimal policy; Gen 0 diagnostics: the arm stalled
                                   # 10-20 deg short of a 0.5 deg goal tolerance without it)
    episode_steps: int = 200
    terminate_on_violation: bool = True
    speed_floor: float = 0.0        # speed-only generations: the path speed is at least this x the joint cap until
    #                                 the end of the leg, before every limit (coordinator 2026-12-21: a Gen 4 leg
    #                                 stalled at rest under two DR draws); 0 = off
    strict_corners: bool = False    # True (Gen 3 / 4 and the baseline playback): a step that crosses a waypoint keeps
    #                                 its speed <= corner_dv / kink (the goal: <= corner_dv); without it the corner
    #                                 check at the step start lets a 50 ms step cross a corner up to ~3x faster
    dwell_s: float = 0.0            # sag control study: the arm rests this long at the start before the leg (the
    #                                 integral / the gravity correction learn there, as at rest before a transit)
    post_goal_hold_s: float = 0.0   # sag control study: the episode ends this long after the arrival (settle overshoot)
    vac_hold_s: float = 0.0         # vacuum loss: the pull-down force decays linearly to 0 over this time after the
    #                                 loss (0: it vanishes at once, the unmitigated case; a supply with a check valve,
    #                                 a reservoir or a valve holding on de-energise gives a hold time, coordinator)
    residual: bool = True           # False (Gen 3 / 4, owner 2026-12-20): a 1-D action, the speed along the reference;
    #                                 offsets are zero, the margin gate is off, a vacuum loss is answered by a safe
    #                                 stop on the path (no off-path motion; coordinator 2026-12-21)
    grade_native: bool = False     # evaluation: GPU twin violations / contact do not end the episode; the executed
                                   # path is graded by mcore_twin_native + the interval proof (decision C+A). The GPU
                                   # evaluator is a conservative lower bound: amber 0.05-1.8 mm under a rule on 2 %
                                   # of native-proven Gen 0 lines (nominal tracking)
    shutter_guard: bool = True     # simulator-only safety guard: halt outside WET-EXH shutter band when a
                                   # mid-transit shutter-closing interrupt triggers (MCORE-268); cell hardware
                                   # interlocks do not depend on this simulator guard
    extra: dict[str, Any] = field(default_factory=dict)


class TransitCore(CmdpCore):
    def __init__(self, ev, cfg: CoreConfig, tcfg: TransitConfig):
        cfg.reward = C.RewardSpec(w_time=tcfg.w_time, w_jerk=tcfg.w_jerk)
        cfg.episode_steps = tcfg.episode_steps
        super().__init__(ev, cfg)
        self.tcfg = tcfg
        self.link_mass = self.mass.clone()                               # link1..link6 [kg] (CmdpCore)
        E, dev = self.q.shape[0], self.dev
        f64 = dict(dtype=torch.float64, device=dev)
        self.goal_q = torch.zeros(E, 6, **f64)
        self.q_cmd = torch.zeros(E, 6, **f64)     # commanded joint position (targets integrate from it, as a drive)
        self.goal_R = torch.eye(3, **f64).repeat(E, 1, 1)
        self.mu = torch.full((E,), float(cfg.mu_s), **f64)
        self.vac = torch.ones(E, dtype=torch.bool, device=dev)          # vacuum on at the start
        self.wmass = torch.full((E,), WAFER_MASS_KG, **f64)
        self.t = torch.zeros(E, **f64)
        self.t_loss = torch.full((E,), math.inf, **f64)
        self.t_door_event = torch.full((E,), math.inf, **f64)
        self.t_shutter_event = torch.full((E,), math.inf, **f64)
        self.shutter_close_s = torch.full((E,), 0.5, **f64)
        self.shutter_init = torch.zeros(E, **f64)
        self.shutter_holding = torch.zeros(E, dtype=torch.bool, device=dev)
        self.t_shutter_held = torch.zeros(E, **f64)
        self._shutter_idx = LIDS.index("WET-EXH.shutter")
        self.lat = torch.zeros(E, dtype=torch.long, device=dev)
        self.abuf = torch.zeros(3, E, ACTION_DIM, **f64)                 # actions at t, t-1, t-2 (DR latency)
        self.q_noise = torch.zeros(E, **f64)
        self.static_xf: torch.Tensor | None = None
        self.dr_vec = torch.zeros(E, 6, **f64)                           # critic: mu, mass ratio, lat, fric, damp, vac
        from ..rl.tasks import K_REF
        self.ref = torch.zeros(E, K_REF, 6, **f64)                       # reference waypoints [rad] (padded)
        self.ref_arc = torch.zeros(E, K_REF, **f64)                      # cumulative Chebyshev arc [rad]
        self.ref_L = torch.zeros(E, **f64)
        self.s = torch.zeros(E, **f64)                                   # reference point along the arc [rad]
        self.speed = torch.zeros(E, **f64)                               # last speed command (0..1)
        self.ref_tcp = torch.zeros(E, 3, **f64)                          # TCP of the reference point [m]
        self.cmd_tcp = torch.zeros(E, 3, **f64)                          # TCP of the commanded position [m]
        self.sd = torch.zeros(E, **f64)                                  # filtered path speed [rad/s, Chebyshev]
        # fixed timing schedule (the TOPP-RA baseline, scripts/p4_baseline.py): s(t) per env replaces the speed
        self.sched_on = torch.zeros(E, dtype=torch.bool, device=dev)
        self.sched_t = torch.zeros(E, self.SCHED_POINTS, **f64)
        self.sched_s = torch.zeros(E, self.SCHED_POINTS, **f64)
        self._base_t_lim = torch.full((E,), float(cfg.episode_steps) * self.dt, **f64)
        self.step_limit = torch.full((E,), cfg.episode_steps, dtype=torch.long, device=dev)   # per-episode limit
        self.gate_s = torch.zeros(E, tcfg.gate_points, **f64)           # reference margin profile: arc positions
        self.gate_m = torch.full((E, tcfg.gate_points), 1e3, **f64)     # ... and the static margin there [mm]
        self.gate_mself = torch.full((E, tcfg.gate_points), 1e3, **f64)  # ... and the self-pair margin [mm]
        self.gate_cache: dict[str, tuple[Any, Any]] = {}                # store row id -> (arc [rad], margin [mm])
        self.corner_v = torch.zeros(E, K_REF, **f64)                     # speed limit at each waypoint [rad/s]
        self.off = torch.zeros(E, 6, **f64)                              # filtered offset from the reference [rad]
        self.s_prev = torch.zeros(E, **f64)                              # the step's start (the drive's path ramp)
        self.off_prev = torch.zeros(E, 6, **f64)
        self.path_ramp = torch.zeros(E, dtype=torch.bool, device=dev)
        self.t_held = torch.zeros(E, **f64)       # speed-only safe stop: time held at rest after a detected loss [s]
        self.slip0 = torch.zeros(E, 2, **f64)     # the wafer's initial offset (DR); slip is measured from it
        self._tcp_per_rad = torch.ones(E, **f64)  # TCP metres per radian of path, measured on the last moving step
        # episode statistics (filled until the env resets the env)
        self.ep = {k: torch.zeros(E, **f64) for k in ("cost", "steps", "min_clear", "max_slip", "max_tilt",
                                                      "violation", "red", "drop", "success", "slip_fail",
                                                      "best_qerr", "final_qerr", "start_qerr", "final_tcp_mm",
                                                      "cause", "track_max_deg", "ref_progress", "c_violation",
                                                      "c_speed", "c_friction", "c_kinetic_energy", "c_slip",
                                                      "tilt_at_loss", "tilt_rate_at_loss", "gate_steps", "gate_min_g",
                                                      "slip_x", "slip_y", "wafer_x", "wafer_y", "wafer_z",
                                                      "wafer_off", "stopped_s", "safe_stop", "disp_max_mm",
                                                      "disp_near_max_mm", "arrived", "t_arrive", "overshoot_mm",
                                                      "int_sat", "door_event", "door_stopped", "shutter_event",
                                                      "shutter_stopped", "interlock_breach")}
        self.ep["min_clear"].fill_(math.inf)
        self.ep["best_qerr"].fill_(math.inf)
        self.ep["tilt_at_loss"].fill_(-1.0)
        self.done_stats: list[dict[str, Any]] = []

    # ------------------------------------------------------------------ scene
    def scene(self) -> Scene:
        sc = super().scene()
        sc.static_xf = self.static_xf
        return sc

    # ------------------------------------------------------------------ reset
    def reset_transit(self, env_ids: torch.Tensor, q0: torch.Tensor, goal_q: torch.Tensor, tool: torch.Tensor,
                      wafer: torch.Tensor, lids: torch.Tensor, own: torch.Tensor, absent: torch.Tensor,
                      mu: torch.Tensor, vac: torch.Tensor, mass: torch.Tensor, lat: torch.Tensor,
                      t_loss: torch.Tensor, offset_m: torch.Tensor, q_noise_rad: torch.Tensor,
                      dr_vec: torch.Tensor, ref: torch.Tensor | None = None,
                      ref_s: torch.Tensor | None = None, gate_info: list | None = None) -> None:
        """``ref``: [n, K_REF, 6] reference waypoints [rad], padded by repeating the goal (None: the straight joint
        line q0 -> goal)."""
        self._harvest(env_ids)
        f64 = torch.float64
        q0, goal_q, lids = q0.to(f64), goal_q.to(f64), lids.to(f64)
        tool, lat = tool.long(), lat.long()
        wafer, vac, own, absent = wafer.bool(), vac.bool(), own.bool(), absent.bool()
        mu, mass, t_loss = mu.to(f64), mass.to(f64), t_loss.to(f64)
        offset_m, q_noise_rad, dr_vec = offset_m.to(f64), q_noise_rad.to(f64), dr_vec.to(f64)
        self.goal_q[env_ids] = goal_q
        self.q_cmd[env_ids] = q0
        if ref is None:
            K = self.ref.shape[1]
            ref = torch.cat([q0[:, None], goal_q[:, None].expand(-1, K - 1, -1)], 1)
        ref = ref.to(f64)
        arc = torch.cat([torch.zeros(len(env_ids), 1, dtype=f64, device=self.dev),
                         torch.cumsum((ref[:, 1:] - ref[:, :-1]).abs().amax(2), 1)], 1)
        self.ref[env_ids], self.ref_arc[env_ids], self.ref_L[env_ids] = ref, arc, arc[:, -1]
        # corner speed limits: the joint velocity is speed x the Chebyshev-unit direction, so at waypoint k it jumps
        # by speed x |u_k - u_(k-1)| (largest joint); limit that jump to corner_dv_rad_s. The goal is a stop.
        seg = ref[:, 1:] - ref[:, :-1]
        ln = seg.abs().amax(2, keepdim=True)
        u = torch.where(ln > 1e-9, seg / torch.clamp(ln, min=1e-12), torch.zeros_like(seg))
        # padded zero-length segments carry the last real direction (no false corner at the padding)
        for j in range(1, u.shape[1]):
            u[:, j] = torch.where((ln[:, j] > 1e-9), u[:, j], u[:, j - 1])
        kink = (u[:, 1:] - u[:, :-1]).abs().amax(2)                       # at waypoints 1 .. K-2
        cv = torch.full_like(arc, math.inf)
        cv[:, 1:-1] = self.tcfg.corner_dv_rad_s / torch.clamp(kink, min=1e-9)
        cv[:, -1] = 0.0
        self.corner_v[env_ids] = cv
        self.s[env_ids] = 0.0
        self.speed[env_ids] = 0.0
        if ref_s is not None:   # the episode's time limit from its reference (cell timing law), in policy steps
            t_lim = torch.clamp(self.tcfg.time_per_ref_s * ref_s.to(f64) + self.tcfg.time_extra_s, min=10.0) + \
                self.tcfg.dwell_s + self.tcfg.post_goal_hold_s
            self._base_t_lim[env_ids] = t_lim
            self.step_limit[env_ids] = torch.clamp((t_lim / self.dt).ceil().long(), max=self.cfg.episode_steps)
        else:
            self._base_t_lim[env_ids] = float(self.cfg.episode_steps) * self.dt
            self.step_limit[env_ids] = self.cfg.episode_steps
        self.sd[env_ids] = 0.0
        self.off[env_ids] = 0.0
        self.ref_tcp[env_ids] = self._fk_tcp(ref[:, 0], tool.long(), wafer.bool())
        self.cmd_tcp[env_ids] = self._fk_tcp(q0, tool.long(), wafer.bool())
        n = len(env_ids)
        t_ = self.ev.tables_np
        sc = Scene(torch.rad2deg(goal_q), tool, wafer,
                   torch.zeros(n, len(t_.station_names), dtype=torch.bool, device=self.dev),
                   torch.zeros(n, max(1, len(t_.art_names)), dtype=torch.float64, device=self.dev),
                   torch.zeros(n, len(t_.unit_names), dtype=torch.bool, device=self.dev))
        F = self.ev.frames(sc)
        goal_tcp = F["_tcp"]
        self.goal_R[env_ids] = F["_flange"][:, :3, :3]
        self.mu[env_ids], self.vac[env_ids], self.wmass[env_ids] = mu, vac, mass
        self.lat[env_ids], self.t_loss[env_ids], self.q_noise[env_ids] = lat, t_loss, q_noise_rad
        self.dr_vec[env_ids] = dr_vec
        self.t[env_ids] = 0.0
        self.abuf[:, env_ids] = 0.0
        self.reset(env_ids, q0, goal_tcp, tool, wafer, lids, own, absent)
        self.slip[env_ids] = offset_m
        self.slip0[env_ids] = offset_m   # the DR placement offset is where the wafer sits, not slip (Gen 3 / 4 fix)
        for k, v in self.ep.items():
            v[env_ids] = math.inf if k in ("min_clear", "best_qerr") else (-1.0 if k == "tilt_at_loss" else 0.0)
        self.ep["start_qerr"][env_ids] = torch.rad2deg((q0 - goal_q).abs()).amax(1)
        self._gate_profile(env_ids, gate_info)
        self.ep["gate_min_g"][env_ids] = self.gate_m[env_ids].amin(1)   # smallest reference margin [mm]

    def reset(self, env_ids: torch.Tensor, q0_rad: torch.Tensor, goal_m: torch.Tensor, tool: torch.Tensor,
              wafer: torch.Tensor, lids: torch.Tensor, own_mask: torch.Tensor, absent: torch.Tensor) -> None:
        """``CmdpCore.reset`` measuring only the envs being reset (the Phase 3 reset evaluated every env)."""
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
        self.t_door[env_ids] = 0.0
        self.v0_door[env_ids] = 0.0
        self.t_door_event[env_ids] = math.inf
        self.t_shutter_event[env_ids] = math.inf
        self.shutter_close_s[env_ids] = 0.5
        self.shutter_init[env_ids] = self.lids[env_ids, self._shutter_idx]
        self.shutter_holding[env_ids] = False
        self.t_shutter_held[env_ids] = 0.0
        self.step_i[env_ids] = 0
        self.slip[env_ids] = 0.0
        self.slip_v[env_ids] = 0.0
        self.t_held[env_ids] = 0.0
        full = self.scene()
        sub = Scene(full.q_deg[env_ids], full.tool[env_ids], full.wafer[env_ids], full.own_mask[env_ids],
                    full.art_val[env_ids], full.absent_unit[env_ids],
                    None if full.static_xf is None else full.static_xf[env_ids])
        m0 = self._measure_first(sub, env_ids)
        if not self.prev:
            E = self.q.shape[0]
            self.prev = {k: (torch.zeros((E, *v.shape[1:]), dtype=v.dtype, device=v.device)
                             if isinstance(v, torch.Tensor) else v) for k, v in m0.items()}
        for k, v in m0.items():
            if isinstance(v, torch.Tensor) and k in self.prev and isinstance(self.prev[k], torch.Tensor):
                self.prev[k][env_ids] = v

    def _measure_first(self, scene: Scene, ids: torch.Tensor) -> dict[str, Any]:
        """The first measurement of an episode (no velocity yet) for the envs ``ids`` only."""
        res = self.ev.evaluate(scene)
        kin = self._kin(scene)
        tcp, com, pad = kin["tcp"], kin["com"], kin["paddle"]
        z = torch.zeros(tcp.shape[0], dtype=tcp.dtype, device=self.dev)
        n_hat = pad[:, :3, 2]
        tilt = torch.acos(torch.clamp(n_hat[:, 2], -1.0, 1.0))
        vac_on = self.vac[ids] & ~(self.t[ids] >= self.t_loss[ids])
        crit = torch.where(vac_on, math.radians(90.0), torch.atan(self.mu[ids]))
        cm = res.class_margin[:, [int(c) for c in C.BARRIER_CLASSES]]
        barrier = C.barrier_potential(torch, cm, self.cfg.reward, self.class_scale, self.class_weight)
        d_goal = (tcp - self.goal[ids]).norm(dim=1)
        return {"tcp": tcp, "com": com, "pad": pad, "vel_pad": torch.zeros_like(tcp), "v_tcp": z, "ke": z,
                "eta": z, "drop": torch.zeros_like(z, dtype=torch.bool),
                "tilt_margin": torch.where(self.wafer[ids], crit - tilt, math.pi), "tilt": tilt, "d_goal": d_goal,
                "barrier": barrier, "class_margin": cm, "dq_norm": z, "R": kin["R"],
                "d_task": self.tcfg.w_progress_q * self.ref_L[ids]
                + self.tcfg.w_track * (self.q[ids] - self.ref[ids, 0]).norm(dim=1),
                "qerr": torch.rad2deg((self.q[ids] - self.goal_q[ids]).abs()).amax(1),
                "d_loss": z}

    def _harvest(self, env_ids: torch.Tensor) -> None:
        """Statistics of the episodes that end now (envs that ran at least one step)."""
        ran = env_ids[self.ep["steps"][env_ids] > 0]
        if len(ran) == 0:
            return
        e = {k: v[ran].detach().cpu() for k, v in self.ep.items()}
        e["wafer"] = self.wafer[ran].detach().cpu().double()
        e["vac_loss"] = torch.isfinite(self.t_loss[ran]).detach().cpu().double()
        self.done_stats.append(e)

    def pop_stats(self) -> dict[str, torch.Tensor] | None:
        if not self.done_stats:
            return None
        out = {k: torch.cat([d[k] for d in self.done_stats]) for k in self.done_stats[0]}
        self.done_stats.clear()
        return out

    # ------------------------------------------------------------------ step
    GATE_CACHE_STEP_RAD = math.radians(1.5)   # spacing of a cached full-reference margin profile

    def _margins(self, q_rad: torch.Tensor, ctx_env: torch.Tensor) -> torch.Tensor:
        """GPU lower-bound margins [mm] of poses ``q_rad`` [N,6], each in the scene of env ``ctx_env`` [N] (tool,
        wafer, stations served, lids, absent units), in batches: [N, 2] = (static pairs, self pairs)."""
        full = self.scene()
        ms = []
        B = 4096 if self.tcfg.gate_refine_mm <= 5.0 else 1024   # poses per call (2048 x 96 ran out of the 16 GB)
        keep = self.ev.refine_margin
        self.ev.refine_margin = float(self.tcfg.gate_refine_mm)
        try:
            pair = self.tcfg.gate_mode == "provable" and self.tcfg.gate_self_bound == "pair"
            for i in range(0, q_rad.shape[0], B):
                e = ctx_env[i:i + B]
                sc = Scene(torch.rad2deg(q_rad[i:i + B]), full.tool[e], full.wafer[e], full.own_mask[e],
                           full.art_val[e], full.absent_unit[e])
                res = self.ev.evaluate(sc)
                cm = res.class_margin
                if pair:   # per pair: (m_p - gap_self) S / S_pair, in static-equivalent mm (pairs at S_pair = 0 skip)
                    f = self._pair_factor()
                    mp = torch.where(res.self_present, res.self_d - res.self_rule[None], math.inf)
                    mp = torch.where(torch.isfinite(f)[None], (mp - self.tcfg.gate_gap_self_mm) * f[None], math.inf)
                    mself = mp.amin(1)
                else:
                    mself = cm[:, list(GATE_SELF_CLASSES)].amin(1)
                ms.append(torch.stack([cm[:, list(GATE_STATIC_CLASSES)].amin(1), mself], 1))
        finally:
            self.ev.refine_margin = keep
        return torch.cat(ms) if ms else torch.zeros(0, 2, dtype=torch.float64, device=self.dev)

    def _pair_factor(self) -> torch.Tensor:
        """Per GPU self pair: S / S_pair (inf where S_pair = 0: the two bodies are rigid together; 0.5 = the global
        2 S where the table has no entry)."""
        if getattr(self, "_pf", None) is None:
            tab = self.tcfg.gate_pair_S or {}
            S = self.tcfg.gate_S_mm_per_rad
            f = []
            for a, b in self.ev.self_keys:
                sp = tab.get(f"{a}|{b}", tab.get(f"{b}|{a}"))
                f.append(0.5 if sp is None else (math.inf if sp <= 0.0 else S / sp))
            self._pf = torch.as_tensor(f, dtype=torch.float64, device=self.dev)
        return self._pf

    SCHED_POINTS = 4096

    # The GPU twin samples once per control step on its own geometry; on the Gen 3 native subset its smallest margin
    # was up to 1.46 mm above the native one (link6 at the park cradle head, the native checker on the exact vendor
    # mesh), and the largest GPU margin of a native violation was 0.841 mm (191 native violations, none at >= 1 mm).
    # A GPU episode below this margin is not decided on the GPU: the split gate grades it natively.
    GPU_RESOLVED_MM = 1.0

    @staticmethod
    def clean_episode(violation_ep: torch.Tensor, red_ep: torch.Tensor, drop_ep: torch.Tensor | None = None,
                      slip_fail_ep: torch.Tensor | None = None) -> torch.Tensor:
        """True for episodes with no twin violation, no red, no drop and no slip over the 0.25 mm success limit at any
        step so far: only these may count as a success (coordinator 2026-12-21, MCORE-266)."""
        ok = (violation_ep <= 0) & (red_ep <= 0)
        if drop_ep is not None:
            ok = ok & (drop_ep <= 0)
        if slip_fail_ep is not None:
            ok = ok & (slip_fail_ep <= 0)
        return ok

    @staticmethod
    def limit_speed(sd: torch.Tensor, sd_prev: torch.Tensor, floor: torch.Tensor | float, a_dt: float,
                    v_ok: torch.Tensor) -> torch.Tensor:
        """The policy's path speed through the core's limits, in order: the minimum-speed floor (speed-only
        generations: the leg always starts, coordinator 2026-12-21), the path acceleration per step, the corner and
        goal deceleration ``v_ok``. The floor comes first, so every limit after it still binds; strict corners, the
        joint and TCP caps and the safe stop apply after this (``command``)."""
        sd = torch.maximum(sd, torch.as_tensor(floor, dtype=sd.dtype, device=sd.device))
        sd = torch.minimum(torch.maximum(sd, sd_prev - a_dt), sd_prev + a_dt)
        return torch.minimum(sd, v_ok)
    SAFE_STOP_TCP_DECEL = 0.12 * 9.80665   # m/s^2: mu_s at the bottom of the DR range x g (friction-only hold)
    SAFE_STOP_HOLD_S = 1.0                 # the arm holds this long at rest after the safe stop (the wafer's outcome)
    WAFER_OFF_M = 0.060                    # slip beyond this: the wafer has left the fork (wafer radius 50 mm + 10)

    def strict_speed(self, sd: torch.Tensor, dt: float) -> torch.Tensor:
        """The largest speed <= ``sd`` whose step (constant speed for ``dt``) keeps the corner speed of every waypoint
        it reaches (landing on one counts; the goal allows a stop jump <= corner_dv). Option k crosses the waypoints
        ahead up to k and stops short of k + 1: speed <= min(their corner speeds, distance to k + 1 / dt)."""
        cvs = self.corner_v.clone()
        cvs[:, -1] = self.tcfg.corner_dv_rad_s
        d = self.ref_arc - self.s[:, None]
        ahead = d >= -1e-12
        cum = torch.cummin(torch.where(ahead, cvs, torch.full_like(cvs, math.inf)), dim=1).values
        nxt = torch.cat([d[:, 1:], torch.full_like(d[:, :1], math.inf)], 1) / dt * (1.0 - 1e-6)
        opt = torch.minimum(torch.minimum(cum, nxt), sd[:, None])
        before = torch.minimum(sd, torch.clamp(d.masked_fill(~ahead, math.inf).amin(1) / dt * (1.0 - 1e-6),
                                                min=0.0))   # cross nothing
        return torch.maximum(opt.amax(1), before).clamp(min=0.0)

    # ---- slow zones (MCORE-266, SW-ORC Q18, MCORE-261): the park-cradle approach and the rack docking approach at the
    #      tool's own slot, as SW-ORC runs them (Cell.move_transit): at most ZONE_TCP_M_S of TCP speed and
    #      ZONE_JOINT_CAP_RAD_S (0.12 rad/s) of joint speed inside, after a ZONE_LEAD_IN_S (1.0 s) settle rest at every
    #      slow-zone entry — including legs starting at rest at s = 0 inside a slow zone (park / rack departure) so
    #      drive mode (c) learns gravity error before moving. Non-slow-zone legs add 0 s.
    ZONE_MAX = 4
    ZONE_TCP_M_S = 0.1
    ZONE_JOINT_CAP_RAD_S = 0.12   # the slow-zone joint speed (the drive's settle threshold, devices/arm)
    ZONE_LEAD_IN_S = 1.0
    zone: torch.Tensor | None = None

    @classmethod
    def slow_zone_extra_s(cls, zones: list | None) -> float:
        """Additional time budget [s] required by a reference's slow zones.

        Each slow zone ``[z0, z1]`` adds ``ZONE_LEAD_IN_S`` (1.0 s settle rest, including at ``s = 0``) plus its arc
        traversal time ``max(0.0, z1 - z0) / ZONE_JOINT_CAP_RAD_S``. Legs with no slow zones add ``0.0 s``.
        """
        if not zones:
            return 0.0
        extra = 0.0
        for z0, z1 in list(zones)[: cls.ZONE_MAX]:
            extra += cls.ZONE_LEAD_IN_S + max(0.0, float(z1) - float(z0)) / cls.ZONE_JOINT_CAP_RAD_S
        return extra

    def set_zones(self, env_ids: torch.Tensor, zones: list) -> None:
        """Per env: up to ZONE_MAX arc intervals [s0, s1] of the reference (bench/ref_zones.py).

        Every slow zone (including ``z0 <= 1e-9`` when starting at rest at ``s = 0`` inside a slow zone) requires a
        ``ZONE_LEAD_IN_S`` (1.0 s) settle rest before moving, matching ``mcore_orc.cell.Cell.move_transit``.
        Also adds ``slow_zone_extra_s(z)`` to ``step_limit[i]``, raising the per-env step cap only as far as the
        leg's own slow zones require so timeouts still fail.
        """
        E = self.s.shape[0]
        if self.zone is None:
            f64 = dict(dtype=torch.float64, device=self.dev)
            self.zone = torch.full((E, self.ZONE_MAX, 2), -1.0, **f64)
            self.zone_done = torch.zeros(E, self.ZONE_MAX, dtype=torch.bool, device=self.dev)
            self.zone_hold = torch.zeros(E, **f64)
        has_budget = hasattr(self, "_base_t_lim") and hasattr(self, "step_limit") and hasattr(self, "dt")
        for j, i in enumerate(env_ids.tolist()):
            z = (zones[j] or [])[: self.ZONE_MAX]
            self.zone[i] = -1.0
            self.zone_done[i] = False
            self.zone_hold[i] = 0.0
            for k, (a, b) in enumerate(z):
                self.zone[i, k, 0], self.zone[i, k, 1] = float(a), float(b)
                # Explicit rule (MCORE-261/266): every slow zone — including a <= 1e-9 at s = 0 — holds ZONE_LEAD_IN_S
                # so drive mode (c) settles gravity sag before departing park or rack. Non-zoned legs add 0 s.
                self.zone_done[i, k] = False
            if has_budget:
                extra_s = self.slow_zone_extra_s(z)
                base_cap = int(self.cfg.episode_steps)
                if extra_s > 0.0:
                    extra_steps = int(math.ceil(extra_s / float(self.dt)))
                    t_lim = float(self._base_t_lim[i]) + extra_s
                    self.step_limit[i] = min(int(math.ceil(t_lim / float(self.dt))), base_cap + extra_steps)
                else:
                    t_lim = float(self._base_t_lim[i])
                    self.step_limit[i] = min(int(math.ceil(t_lim / float(self.dt))), base_cap)

    def zone_limit(self, dt: float, a_path: float) -> tuple[torch.Tensor, torch.Tensor]:
        """(the path speed limit [rad/s] from the zones, the envs holding a lead-in now)."""
        if self.zone is None:
            inf = torch.full_like(self.s, math.inf)
            return inf, torch.zeros_like(self.s, dtype=torch.bool)
        valid = self.zone[:, :, 1] >= 0.0
        z0, z1 = self.zone[:, :, 0], self.zone[:, :, 1]
        s = self.s[:, None]
        inside = valid & (s >= z0 - 1e-9) & (s <= z1)
        v_zone = torch.clamp(self.ZONE_TCP_M_S / torch.clamp(self._tcp_per_rad, min=1e-3),
                             max=self.ZONE_JOINT_CAP_RAD_S)
        lim = torch.where(inside.any(1), v_zone, torch.full_like(self.s, math.inf))
        # a zone ahead whose lead-in is due: stop at its entry (reach it exactly, then rest ZONE_LEAD_IN_S)
        due = valid & ~self.zone_done
        d = z0 - s
        ahead = due & (d > 1e-9)
        v_stop = torch.where(ahead, torch.minimum(torch.sqrt(2.0 * a_path * torch.clamp(d, min=0.0)), d / dt),
                             torch.full_like(d, math.inf)).amin(1)
        at = due & (d.abs() <= 1e-9)
        holding = at.any(1)
        self.zone_hold = torch.where(holding, self.zone_hold + dt, torch.zeros_like(self.zone_hold))
        done_now = at & (self.zone_hold >= self.ZONE_LEAD_IN_S)[:, None]
        self.zone_done = self.zone_done | done_now
        holding = holding & ~done_now.any(1)
        lim = torch.minimum(lim, v_stop)
        lim = torch.where(holding, torch.zeros_like(lim), lim)
        return lim, holding

    def set_interrupts(
        self,
        env_ids: torch.Tensor,
        *,
        t_door: torch.Tensor | None = None,
        t_shutter: torch.Tensor | None = None,
        shutter_close_s: float = 0.5,
    ) -> None:
        """Schedule simulator-only door-open (Cat 1) and/or WET-EXH shutter-closing interrupts (MCORE-268).

        Cell hardware interlocks (ELC-PWR / SAF-HAZ / ICD-09) remain independent; these events exist solely to
        stress-test the controller and safety-stop envelopes in simulation.
        """
        f64 = dict(dtype=torch.float64, device=self.dev)
        if t_door is not None:
            self.t_door_event[env_ids] = torch.as_tensor(t_door, **f64)
        if t_shutter is not None:
            self.t_shutter_event[env_ids] = torch.as_tensor(t_shutter, **f64)
            self.shutter_close_s[env_ids] = float(shutter_close_s)
            self.shutter_init[env_ids] = self.lids[env_ids, self._shutter_idx]

    def set_schedule(self, env_ids: torch.Tensor, scheds: list) -> None:
        """Fixed timing per env (``None``: the policy's speed): ``(t [s], s [rad of arc])`` arrays, s(t) monotone, from
        rest at s = 0 to the end of the reference (the TOPP-RA baseline). Resampled to SCHED_POINTS in time."""
        import numpy as np
        for j, i in enumerate(env_ids.tolist()):
            sc = scheds[j]
            if sc is None:
                self.sched_on[i] = False
                continue
            t, s = np.asarray(sc[0], float), np.asarray(sc[1], float)
            tt = np.linspace(0.0, t[-1], self.SCHED_POINTS - 1)
            tt = np.concatenate([tt, [t[-1] + 1e3]])
            ss = np.interp(tt, t, s)
            self.sched_t[i] = torch.as_tensor(tt, dtype=torch.float64, device=self.dev)
            self.sched_s[i] = torch.as_tensor(ss, dtype=torch.float64, device=self.dev)
            self.sched_on[i] = True

    @torch.no_grad()
    def _gate_profile(self, env_ids: torch.Tensor, gate_info: list | None = None) -> None:
        """Margin profile of each new reference at ``gate_points`` arc positions: the GPU evaluator's lower-bound
        margin minus ``gate_dr_mm``; g = clamp(margin / gate_scale_mm, 0, 1). With ``gate_info`` (store row id, full
        forward reference, direction, start offset) the full reference's profile is computed once per row (1.5 deg
        spacing) and cached; an episode reads its points from it, taking the smaller margin of the two neighbouring
        samples (conservative between samples). Without it, the episode's own reference is evaluated."""
        import numpy as np
        P = self.tcfg.gate_points
        n = len(env_ids)
        if self.tcfg.gate_mode == "off" or n == 0:
            self.gate_m[env_ids] = 1e3
            self.gate_mself[env_ids] = 1e3
            return
        sj = torch.linspace(0.0, 1.0, P, dtype=torch.float64, device=self.dev)[None] * self.ref_L[env_ids, None]
        self.gate_s[env_ids] = sj
        if gate_info is None:
            s_save = self.s.clone()
            qs = []
            for j in range(P):
                self.s[env_ids] = sj[:, j]
                qs.append(self.ref_at(self.s)[env_ids])
            self.s = s_save
            q = torch.stack(qs, 1).reshape(n * P, 6)
            m = self._margins(q, env_ids.repeat_interleave(P)).reshape(n, P, 2)
        else:
            miss: dict[str, tuple[int, Any]] = {}
            for i, gi in enumerate(gate_info):
                if gi[0] not in self.gate_cache and gi[0] not in miss:
                    miss[gi[0]] = (i, gi[1])
            if miss:
                qs, ctx, spans = [], [], []
                for key, (i, full_ref) in miss.items():
                    r = np.radians(np.asarray(full_ref, float))
                    arc = np.concatenate([[0.0], np.cumsum(np.abs(np.diff(r, axis=0)).max(1))])
                    pts = np.linspace(0.0, arc[-1], max(2, int(np.ceil(arc[-1] / self.GATE_CACHE_STEP_RAD)) + 1))
                    q = np.stack([np.interp(pts, arc, r[:, j]) for j in range(6)], 1)
                    spans.append((key, pts, len(qs), len(q)))
                    qs.append(q)
                    ctx.append(np.full(len(q), int(env_ids[i])))
                qa = torch.as_tensor(np.concatenate(qs), dtype=torch.float64, device=self.dev)
                ca = torch.as_tensor(np.concatenate(ctx), dtype=torch.long, device=self.dev)
                mm = self._margins(qa, ca).cpu().numpy()
                off = 0
                for key, pts, _k, ln in spans:
                    self.gate_cache[key] = (pts, mm[off:off + ln])
                    off += ln
            sj_np = sj.cpu().numpy()
            m_np = np.empty((n, P, 2))
            for i, gi in enumerate(gate_info):
                pts, mar = self.gate_cache[gi[0]]
                L_full = pts[-1]
                s0 = math.radians(gi[3])
                sf = s0 + sj_np[i] if gi[2] > 0 else L_full - s0 - sj_np[i]
                sf = np.clip(sf, 0.0, L_full)
                k = np.clip(np.searchsorted(pts, sf, side="right"), 1, len(pts) - 1)
                m_np[i] = np.minimum(mar[k - 1], mar[k])       # [P, 2]
            m = torch.as_tensor(m_np, dtype=torch.float64, device=self.dev)
        self.gate_m[env_ids] = m[..., 0]
        self.gate_mself[env_ids] = m[..., 1]

    # ---- tracking statistics (MCORE-266, coordinator 2026-12-21): the executed joint error against the nearest point
    #      of the reference (cross-track, so lag along the path is not counted), per margin class while that class is
    #      within TRACK_NEAR_MM of its rule, per joint. The SW-ORC plan clearance margin is derived from it
    #      (orc bench/plan_clearance_margin.py).
    TRACK_NEAR_MM = 25.0
    TRACK_BIN_DEG = 0.0025
    TRACK_NBINS = 4000              # 0 .. 10 deg; the last bin holds everything above
    TRACK_WINDOW = (-0.30, 0.05)    # search window about the commanded arc position [rad]
    TRACK_K = 48
    track_skip_s = 0.0              # ignore the first seconds of each episode (the settle-in of an integral, study)
    track_hist: torch.Tensor | None = None
    sat_ref: torch.Tensor | None = None   # the drive's anti-windup flag per env (transit_env CoreJointAction._sat)

    TRACK_DISP_BIN_MM = 0.01
    TRACK_DISP_NBINS = 4000         # 0 .. 40 mm
    track_disp_hist: torch.Tensor | None = None
    # per-body displacement (coordinator 2026-12-21, A2): the largest executed-vs-reference displacement over the
    # corners of each body's bounding box (an upper bound for every point of the body, its closest-to-obstacle point
    # included: the displacement of a rigid body is convex in the point), per TCP speed class, on every moving step
    # and on the steps with a margin class within TRACK_NEAR_MM
    SPEED_EDGES_MM_S = (20.0, 100.0, 250.0, 500.0)
    SPEED_NAMES = ("<=20", "20-100", "100-250", "250-500", ">500")
    body_hist: torch.Tensor | None = None

    def _body_corners(self) -> None:
        """Bounding-box corners of every GPU model in its frame, grouped by twin body (the pair key ``report``)."""
        import itertools as _it

        import numpy as np
        ms = self.ev.models
        self.body_names = sorted({m.report for m in ms})
        cs, fi, bi, mi = [], [], [], []
        frames = sorted({m.frame for m in ms})
        self._body_frames = frames
        for k, m in enumerate(ms):
            P = m.groups.points
            r = m.groups.radius
            lo, hi = (P - r[:, None]).min(0), (P + r[:, None]).max(0)
            for c in _it.product(*zip(lo, hi)):
                cs.append(c)
                fi.append(frames.index(m.frame))
                bi.append(self.body_names.index(m.report))
                mi.append(k)
        f64 = dict(dtype=torch.float64, device=self.dev)
        self._bc = torch.as_tensor(np.asarray(cs, float), **f64)                       # [N,3] local mm
        self._bc_frame = torch.as_tensor(fi, device=self.dev)
        self._bc_body = torch.as_tensor(bi, device=self.dev)
        self._bc_model = torch.as_tensor(mi, device=self.dev)
        # self pairs: the displacement of one body's corners in the other body's frame (the relative motion, from
        # the joints between them only); one frame per body (its first model's)
        bframe = {}
        for m in ms:
            bframe.setdefault(m.report, frames.index(m.frame))
        self._b_frame = torch.as_tensor([bframe[b] for b in self.body_names], device=self.dev)
        moving = [i for i, b in enumerate(self.body_names) if b != "base_link"]
        self.pair_names = [f"{self.body_names[i]}|{self.body_names[j]}" for i, j in _it.combinations(moving, 2)]
        self._pa = torch.as_tensor([i for i, j in _it.combinations(moving, 2)], device=self.dev)
        self._pb = torch.as_tensor([j for i, j in _it.combinations(moving, 2)], device=self.dev)

    def enable_track_stats(self) -> None:
        """Allocate the per-class, per-joint error histograms (row len(DIST_CLASSES) = every moving step) and the
        per-class TCP displacement histogram (executed TCP against the TCP of the nearest reference pose)."""
        self.track_hist = torch.zeros(len(DIST_CLASSES) + 1, 6, self.TRACK_NBINS, dtype=torch.long, device=self.dev)
        self.track_disp_hist = torch.zeros(len(DIST_CLASSES) + 1, self.TRACK_DISP_NBINS, dtype=torch.long,
                                           device=self.dev)
        self._body_corners()
        # [near 0/1, speed class, body, bins]
        self.body_hist = torch.zeros(2, len(self.SPEED_NAMES), len(self.body_names), self.TRACK_DISP_NBINS,
                                     dtype=torch.long, device=self.dev)
        self.pair_hist = torch.zeros(len(self.SPEED_NAMES), len(self.pair_names), self.TRACK_DISP_NBINS,
                                     dtype=torch.long, device=self.dev)

    def ref_at_many(self, s: torch.Tensor) -> torch.Tensor:
        """``ref_at`` for K arc positions per env: s (E, K) -> (E, K, 6) [rad]."""
        s = torch.minimum(torch.clamp(s, min=0.0), self.ref_L[:, None])
        i = torch.searchsorted(self.ref_arc, s.contiguous()).clamp(1, self.ref.shape[1] - 1)
        s0, s1 = self.ref_arc.gather(1, i - 1), self.ref_arc.gather(1, i)
        u = ((s - s0) / torch.clamp(s1 - s0, min=1e-12)).clamp(0.0, 1.0)
        w0 = self.ref.gather(1, (i - 1)[:, :, None].expand(-1, -1, 6))
        w1 = self.ref.gather(1, i[:, :, None].expand(-1, -1, 6))
        return w0 + u[..., None] * (w1 - w0)

    def cross_track_err_deg(self, with_ref: bool = False):
        """|q - ref(s*)| per joint [deg], s* the reference point nearest to q (L2, joint space) in the window
        (with_ref: also ref(s*) [rad])."""
        lo, hi = self.TRACK_WINDOW
        center = self.s
        half = None
        ar = torch.arange(self.s.shape[0], device=self.dev)
        for _ in range(3):   # coarse window, then two refinements about the best sample (bias < 0.001 deg)
            if half is None:
                off = torch.linspace(lo, hi, self.TRACK_K, device=self.dev, dtype=self.s.dtype)
                step = (hi - lo) / (self.TRACK_K - 1)
            else:
                off = torch.linspace(-half, half, self.TRACK_K, device=self.dev, dtype=self.s.dtype)
                step = 2 * half / (self.TRACK_K - 1)
            sk = center[:, None] + off[None]
            dq = self.q[:, None, :] - self.ref_at_many(sk)
            j = dq.norm(dim=2).argmin(1)
            center, half = sk[ar, j], step
        e = torch.rad2deg(dq[ar, j].abs())
        return (e, self.q - dq[ar, j]) if with_ref else e

    def _track_accumulate(self, m: dict) -> None:
        e, rstar = self.cross_track_err_deg(with_ref=True)
        disp = (self._fk_tcp(self.q) - self._fk_tcp(rstar)).norm(dim=1) * 1e3                 # mm
        moving = (self.v.abs().amax(1) > math.radians(0.5)) & (self.t >= self.track_skip_s)
        b = torch.clamp((e / self.TRACK_BIN_DEG).long(), max=self.TRACK_NBINS - 1)           # (E, 6)
        near = m["class_margin"][:, list(DIST_CLASSES)] < self.TRACK_NEAR_MM                  # (E, C)
        rows = torch.cat([near, torch.ones_like(near[:, :1])], 1) & moving[:, None]           # (E, C + 1)
        _nc, nb = rows.shape[1], self.TRACK_NBINS
        ei, ci = rows.nonzero(as_tuple=True)
        if ei.numel() == 0:
            return
        jj = torch.arange(6, device=self.dev)
        flat = (ci[:, None] * 6 + jj[None]) * nb + b[ei]                                      # (n, 6)
        self.track_hist.view(-1).index_add_(0, flat.reshape(-1), torch.ones_like(flat.reshape(-1)))
        bd = torch.clamp((disp / self.TRACK_DISP_BIN_MM).long(), max=self.TRACK_DISP_NBINS - 1)
        self.track_disp_hist.view(-1).index_add_(0, ci * self.TRACK_DISP_NBINS + bd[ei], torch.ones_like(ci))
        self._body_accumulate(rstar, moving, near.any(1), m)

    def _pair_accumulate(self, Fq: dict, Fr: dict, bpres: torch.Tensor, moving: torch.Tensor,
                         sc: torch.Tensor) -> None:
        """Relative displacement of every moving body pair (a's corners in b's frame and b's in a's, the larger)."""
        Bq = torch.stack([Fq[f] for f in self._body_frames], 1)[:, self._b_frame]          # [E,B,4,4]
        Br = torch.stack([Fr[f] for f in self._body_frames], 1)[:, self._b_frame]

        def inv(T):
            Ri = T[..., :3, :3].transpose(-1, -2)
            out = torch.zeros_like(T)
            out[..., :3, :3] = Ri
            out[..., :3, 3] = -(Ri @ T[..., :3, 3:4])[..., 0]
            out[..., 3, 3] = 1.0
            return out
        nb = len(self.body_names)
        corners = [self._bc[self._bc_body == b] for b in range(nb)]
        E = Bq.shape[0]
        disp = torch.zeros(E, len(self.pair_names), dtype=Bq.dtype, device=self.dev)
        for k in range(len(self.pair_names)):
            a, b = int(self._pa[k]), int(self._pb[k])
            best = None
            for x, y in ((a, b), (b, a)):
                rq = inv(Bq[:, y]) @ Bq[:, x]
                rr = inv(Br[:, y]) @ Br[:, x]
                c = corners[x]
                d = ((rq[:, None, :3, :3] - rr[:, None, :3, :3]) @ c[None, :, :, None])[..., 0] + \
                    (rq[:, None, :3, 3] - rr[:, None, :3, 3])
                v = d.norm(dim=-1).amax(1)
                best = v if best is None else torch.maximum(best, v)
            disp[:, k] = best
        ok = bpres[:, self._pa] & bpres[:, self._pb] & moving[:, None]
        b_ = torch.clamp((disp / self.TRACK_DISP_BIN_MM).long(), max=self.TRACK_DISP_NBINS - 1)
        ei, kj = ok.nonzero(as_tuple=True)
        if ei.numel():
            flat = (sc[ei] * len(self.pair_names) + kj) * self.TRACK_DISP_NBINS + b_[ei, kj]
            self.pair_hist.view(-1).index_add_(0, flat, torch.ones_like(flat))

    def _body_accumulate(self, rstar: torch.Tensor, moving: torch.Tensor, near: torch.Tensor, m: dict) -> None:
        sq = self.scene()
        Fq = self.ev.frames(sq)
        sq.q_deg = torch.rad2deg(rstar)
        Fr = self.ev.frames(sq)
        Tq = torch.stack([Fq[f] for f in self._body_frames], 1)[:, self._bc_frame]       # [E,N,4,4]
        Tr = torch.stack([Fr[f] for f in self._body_frames], 1)[:, self._bc_frame]
        c = self._bc[None, :, :, None]
        d = ((Tq[..., :3, :3] - Tr[..., :3, :3]) @ c)[..., 0] + (Tq[..., :3, 3] - Tr[..., :3, 3])
        dn = d.norm(dim=-1)                                                             # [E,N] mm
        present = self.ev.presence[self.tool, self.wafer.long()][:, self._bc_model]     # [E,N]
        dn = torch.where(present, dn, torch.zeros_like(dn))
        nb = len(self.body_names)
        per_body = torch.zeros(dn.shape[0], nb, dtype=dn.dtype, device=self.dev)
        per_body.scatter_reduce_(1, self._bc_body[None].expand_as(dn), dn, reduce="amax")
        bpres = torch.zeros(dn.shape[0], nb, dtype=torch.long, device=self.dev)
        bpres.scatter_reduce_(1, self._bc_body[None].expand_as(present), present.long(), reduce="amax")
        bpres = bpres > 0
        v = m["v_tcp"] * 1e3
        sc = torch.bucketize(v, torch.as_tensor(self.SPEED_EDGES_MM_S, dtype=v.dtype, device=self.dev))
        b = torch.clamp((per_body / self.TRACK_DISP_BIN_MM).long(), max=self.TRACK_DISP_NBINS - 1)
        sel = bpres & moving[:, None]
        nbins = self.TRACK_DISP_NBINS
        for nf, mask in ((0, sel), (1, sel & near[:, None])):
            ei, bj = mask.nonzero(as_tuple=True)
            if ei.numel():
                flat = ((nf * len(self.SPEED_NAMES) + sc[ei]) * nb + bj) * nbins + b[ei, bj]
                self.body_hist.view(-1).index_add_(0, flat, torch.ones_like(flat))
        self._pair_accumulate(Fq, Fr, bpres, moving, sc)
        mx = torch.where(sel, per_body, torch.zeros_like(per_body)).amax(1)
        self.ep["disp_max_mm"] = torch.maximum(self.ep["disp_max_mm"], mx)
        self.ep["disp_near_max_mm"] = torch.maximum(self.ep["disp_near_max_mm"], torch.where(near, mx, 0.0))

    def track_stats_summary(self) -> dict:
        """Per class (BARRIER_CLASSES name) and "all": per joint count, p50 / p95 / p99 / max of the error [deg]."""
        h = self.track_hist.cpu().numpy()
        names = [C.BARRIER_CLASSES[i].name for i in DIST_CLASSES] + ["all"]
        out = {}
        for c, name in enumerate(names):
            row = {}
            for jn in range(6):
                hc = h[c, jn]
                n = int(hc.sum())
                if n == 0:
                    row[f"J{jn + 1}"] = {"n": 0}
                    continue
                cdf = hc.cumsum() / n
                def q(p):
                    return float((int((cdf >= p).argmax()) + 1) * self.TRACK_BIN_DEG)   # upper bin edge
                nz = hc.nonzero()[0]
                row[f"J{jn + 1}"] = {"n": n, "p50": q(0.5), "p95": q(0.95), "p99": q(0.99),
                                     "max": float((int(nz[-1]) + 1) * self.TRACK_BIN_DEG),
                                     "overflow": int(hc[-1])}
            out[name] = row
        hd = self.track_disp_hist.cpu().numpy()
        disp = {}
        for c, name in enumerate(names):
            hc = hd[c]
            n = int(hc.sum())
            if n == 0:
                disp[name] = {"n": 0}
                continue
            cdf = hc.cumsum() / n
            def qd(p):
                return float((int((cdf >= p).argmax()) + 1) * self.TRACK_DISP_BIN_MM)
            disp[name] = {"n": n, "p50": qd(0.5), "p95": qd(0.95), "p99": qd(0.99),
                          "max": float((int(hc.nonzero()[0][-1]) + 1) * self.TRACK_DISP_BIN_MM),
                          "overflow": int(hc[-1])}
        hb = self.body_hist.cpu().numpy()
        bodies = {}
        for nf, lab in ((0, "moving"), (1, "near")):
            for si, sn in enumerate(self.SPEED_NAMES):
                for bj, bn in enumerate(self.body_names):
                    hc = hb[nf, si, bj]
                    n = int(hc.sum())
                    if n == 0:
                        continue
                    cdf = hc.cumsum() / n
                    def qb(p):
                        return float((int((cdf >= p).argmax()) + 1) * self.TRACK_DISP_BIN_MM)
                    bodies.setdefault(lab, {}).setdefault(sn, {})[bn] = {
                        "n": n, "p50": qb(0.5), "p99": qb(0.99), "p999": qb(0.999),
                        "max": float((int(hc.nonzero()[0][-1]) + 1) * self.TRACK_DISP_BIN_MM), "overflow": int(hc[-1])}
        hp = self.pair_hist.cpu().numpy()
        pairs = {}
        for si, sn in enumerate(self.SPEED_NAMES):
            for kj, pn in enumerate(self.pair_names):
                hc = hp[si, kj]
                n = int(hc.sum())
                if n == 0:
                    continue
                cdf = hc.cumsum() / n
                pairs.setdefault(sn, {})[pn] = {
                    "n": n, "p999": float((int((cdf >= 0.999).argmax()) + 1) * self.TRACK_DISP_BIN_MM),
                    "max": float((int(hc.nonzero()[0][-1]) + 1) * self.TRACK_DISP_BIN_MM)}
        return {"near_mm": self.TRACK_NEAR_MM, "bin_deg": self.TRACK_BIN_DEG, "window_rad": list(self.TRACK_WINDOW),
                "classes": out, "tcp_disp_mm": disp, "speed_edges_mm_s": list(self.SPEED_EDGES_MM_S),
                "body_disp_mm": bodies, "pair_disp_mm": pairs}

    def ref_at(self, s: torch.Tensor) -> torch.Tensor:
        """Reference joint vector [rad] at arc position ``s`` [rad] (piecewise linear in joint space, as the cell
        samples a joint path)."""
        s = torch.minimum(torch.clamp(s, min=0.0), self.ref_L)
        i = torch.searchsorted(self.ref_arc, s[:, None].contiguous()).clamp(1, self.ref.shape[1] - 1)
        s0 = self.ref_arc.gather(1, i - 1)[:, 0]
        s1 = self.ref_arc.gather(1, i)[:, 0]
        u = ((s - s0) / torch.clamp(s1 - s0, min=1e-12)).clamp(0.0, 1.0)
        w0 = self.ref.gather(1, (i - 1)[:, :, None].expand(-1, 1, 6))[:, 0]
        w1 = self.ref.gather(1, i[:, :, None].expand(-1, 1, 6))[:, 0]
        return w0 + u[:, None] * (w1 - w0)

    def _fk_tcp(self, q_rad: torch.Tensor, tool: torch.Tensor | None = None,
                wafer: torch.Tensor | None = None) -> torch.Tensor:
        """TCP [m, deck frame] of joint vectors (kinematics only)."""
        n = q_rad.shape[0]
        t_ = self.ev.tables_np
        sc = Scene(torch.rad2deg(q_rad), self.tool if tool is None else tool,
                   self.wafer if wafer is None else wafer,
                   torch.zeros(n, len(t_.station_names), dtype=torch.bool, device=self.dev),
                   torch.zeros(n, max(1, len(t_.art_names)), dtype=torch.float64, device=self.dev),
                   torch.zeros(n, len(t_.unit_names), dtype=torch.bool, device=self.dev))
        return self.ev.frames(sc)["_tcp"].double()

    def gate_rad(self, s: torch.Tensor | None = None) -> torch.Tensor:
        """Margin gate with lookahead: min over the profile points ahead of B_j + k (s_j - s), k = offset rate /
        joint speed cap (the fastest the offset can shrink per radian of arc), so the offset can always decay to B_j
        by the time the reference point reaches s_j (horizon b / k = 15.7 deg of arc).

        Mode "provable" (coordinator option A; the name is an identifier only: a bound at the sampled profile points,
        not between them, MCORE-274): B_j = max(0, min(m_j - gap - DR, (m_self_j - gap_self) / 2)) / S. A
        Chebyshev offset d moves every point of the arm, tool, paddle and wafer by at most S |d| (chord inequality,
        S = sum of the joints' largest radii, ``twin-native/bench/gate_bound.py``), so a static pair keeps
        >= m_j - S |d| and a self pair (both bodies move) >= m_self_j - 2 S |d|, of the reference's margins (GPU lower
        bounds minus the measured GPU-over-native gaps, and the station DR for the static pairs).
        Heuristic mode: B_j = b clamp((m_j - DR) / gate_scale_mm, 0, 1) (not a bound)."""
        s = self.s if s is None else s
        b = math.radians(self.tcfg.residual_bound_deg)
        if self.tcfg.gate_mode == "off":
            return torch.full_like(s, b)
        k = self.tcfg.offset_rate_rad_s / self.act.joint_speed_cap_rad_s
        step = self.gate_s[:, 1:2] - self.gate_s[:, 0:1]
        d = self.gate_s - s[:, None]
        if self.tcfg.gate_mode == "provable":
            ms = self.gate_mself if self.tcfg.gate_self_bound == "pair" else \
                0.5 * (self.gate_mself - self.tcfg.gate_gap_self_mm)   # pair mode: already scaled (_margins)
            m_eff = torch.minimum(self.gate_m - self.tcfg.gate_gap_mm - self.tcfg.gate_dr_mm, ms)
            bj = torch.clamp(m_eff, min=0.0) / self.tcfg.gate_S_mm_per_rad
        else:
            m_h = torch.minimum(self.gate_m, self.gate_mself)
            bj = b * torch.clamp((m_h - self.tcfg.gate_dr_mm) / self.tcfg.gate_scale_mm, 0.0, 1.0)
        val = bj + k * torch.clamp(d, min=0.0)
        val = torch.where(d >= -step, val, torch.full_like(val, math.inf))   # behind: only the current segment
        return torch.minimum(val.amin(1), torch.full_like(s, b))

    def bound_rad(self, s: torch.Tensor | None = None) -> torch.Tensor:
        """Residual bound per env: ``residual_bound_deg``, tapering to 0 within that arc of both reference ends, and
        the margin gate (``gate_rad``)."""
        s = self.s if s is None else s
        b = math.radians(self.tcfg.residual_bound_deg)
        taper = torch.clamp(torch.minimum(s, self.ref_L - s), min=0.0).clamp(max=b)
        return torch.minimum(taper, self.gate_rad(s))

    @torch.no_grad()
    def command(self, action: torch.Tensor) -> torch.Tensor:
        """Planner-guided residual (coordinator decision C+A, 2026-12-20), exact path following.

        DR latency first: the action applied is the one ``lat`` policy steps old (0-2). Then:

        * ``action[:, 6]`` commands the speed along the reference (0 .. the joint speed cap, Chebyshev arc), filtered
          as the Phase 3 joint velocities were (``filter_alpha``); the reference point waits while the arm lags by
          more than ``carrot_wait`` x the bound;
        * ``action[:, :6]`` places the target within the residual bound of the reference point (filtered the same
          way, tapering to 0 at both ends);
        * the commanded position is reference(s) + offset: with a zero offset it lies **on** the proven polyline, as
          the cell executes a path. (Filtering the joint velocities instead rounded every corner of the reference
          and put 41 of 49 flagged nominal Gen 1 executions 1-5 mm under a twin rule, natively: the planner's
          references keep 0.15-2.2 mm to their rules.)
        * the step is scaled to the joint speed cap and to 0.95 x the TCP cap (FK of the target).

        After a detected vacuum loss the reference no longer applies: ``action[:, :6]`` commands joint velocities
        (the Phase 3 action, filtered, TCP and Cat 1 caps) to level the paddle."""
        a = torch.clamp(action.double(), -1.0, 1.0)
        if a.shape[1] == 1:   # speed only (Gen 3 / 4): zero offsets
            a = torch.cat([torch.zeros(a.shape[0], 6, dtype=a.dtype, device=a.device), a], 1)
        elif a.shape[1] < ACTION_DIM:
            a = torch.cat([a, torch.ones(a.shape[0], ACTION_DIM - a.shape[1], dtype=a.dtype, device=a.device)], 1)
        self.abuf = torch.roll(self.abuf, 1, 0)
        self.abuf[0] = a
        a = self.abuf.gather(0, self.lat[None, :, None].expand(1, -1, ACTION_DIM))[0]
        det = self._detected() & self.wafer
        self.s_prev, self.off_prev = self.s.clone(), self.off.clone()   # the drive ramps from here along the path
        alpha = self.act.filter_alpha
        dt = self.dt
        cap_j = self.act.joint_speed_cap_rad_s
        # --- simulator-only safety interrupt triggers (MCORE-268; cell hardware interlocks remain independent)
        new_door = (~self.door) & (self.t + 1e-9 >= self.t_door_event)
        if self.cfg.door_event_prob > 0.0:
            rand_door = torch.rand(self.q.shape[0], device=self.dev) < self.cfg.door_event_prob
            new_door = new_door | ((~self.door) & rand_door)
        if bool(new_door.any()):
            self.v0_door = torch.where(new_door, self.prev["v_tcp"], self.v0_door)
            self.t_door = torch.where(new_door, 0.0, self.t_door)
            self.door = self.door | new_door
        stopping = self.door & ~self.dev_mode
        a_stop = torch.where(self.wafer, float(self.safety.cat1_decel_wafer_m_s2.value),
                             float(self.safety.cat1_decel_m_s2.value))
        k5_open = float(self.safety.k5_open_s.value)
        # Lead the Cat 1 velocity clamp by 1.5*dt so PhysX servo inertia settles strictly inside the ICD-09 9.5 envelope
        v_allowed_cat1 = torch.clamp(self.v0_door - a_stop * (self.t_door + 1.5 * dt), min=0.0)
        v_allowed_cat1 = torch.where(self.t_door + 1.5 * dt >= k5_open, 0.0, v_allowed_cat1)
        shutter_active = (self.t + 1e-9) >= self.t_shutter_event
        if bool(shutter_active.any()):
            dur = torch.clamp(self.shutter_close_s, min=dt)
            elapsed = torch.clamp(self.t - self.t_shutter_event + dt, min=0.0)
            target_shutter = torch.clamp(self.shutter_init * (1.0 - elapsed / dur), min=0.0, max=0.999)
            self.lids[:, self._shutter_idx] = torch.where(
                shutter_active,
                torch.minimum(self.lids[:, self._shutter_idx], target_shutter),
                self.lids[:, self._shutter_idx],
            )
        # --- path mode
        speed = (a[:, 6] + 1.0) / 2.0
        lag = (self.q - self.ref_at(self.s)).abs().amax(1)
        go = (lag <= self.tcfg.carrot_wait * math.radians(self.tcfg.residual_bound_deg)).double()
        sd = alpha * speed * cap_j * go + (1.0 - alpha) * self.sd
        a_dt = self.tcfg.path_decel_rad_s2 * dt
        # slow down for the corners ahead: v <= sqrt(v_corner^2 + 2 a d) for every waypoint at arc distance d >= 0
        d = self.ref_arc - self.s[:, None]
        v_ok = torch.sqrt(self.corner_v ** 2 + 2.0 * self.tcfg.path_decel_rad_s2 * torch.clamp(d, min=0.0))
        v_ok = torch.where(d >= -1e-9, v_ok, torch.full_like(v_ok, math.inf)).amin(1)
        floor = self.tcfg.speed_floor * cap_j * (self.s < self.ref_L - 1e-9).double()   # until the end of the leg
        v_zone, zone_hold = self.zone_limit(dt, self.tcfg.path_decel_rad_s2)
        v_ok = torch.minimum(v_ok, v_zone)                   # slow zones: the cap inside, the stop at a due entry
        floor = torch.where(zone_hold | stopping, torch.zeros_like(floor), floor)
        if self.tcfg.dwell_s > 0.0:   # at rest for the dwell: no floor, no speed
            dwell = self.t < self.tcfg.dwell_s
            floor = torch.where(dwell, torch.zeros_like(floor), floor)
            sd = torch.where(dwell, torch.zeros_like(sd), sd)
        sd = self.limit_speed(sd, self.sd, floor, a_dt, v_ok)
        if bool(self.sched_on.any()):   # the baseline's s(t): the step to s(t + dt), the caps below still apply
            tq = torch.clamp(self.t + dt - self.tcfg.dwell_s, min=0.0)[:, None].contiguous()
            k = torch.searchsorted(self.sched_t, tq).clamp(1, self.SCHED_POINTS - 1)
            t0, t1 = self.sched_t.gather(1, k - 1)[:, 0], self.sched_t.gather(1, k)[:, 0]
            s0, s1 = self.sched_s.gather(1, k - 1)[:, 0], self.sched_s.gather(1, k)[:, 0]
            w = ((tq[:, 0] - t0) / torch.clamp(t1 - t0, min=1e-12)).clamp(0.0, 1.0)
            s_sched = torch.minimum(s0 + w * (s1 - s0), self.ref_L)
            sd = torch.where(self.sched_on, torch.clamp((s_sched - self.s) / dt, min=0.0), sd)
            # the slow zones hold for the schedule too (its TOPP solution has them, p4_baseline --zones)
            sd = torch.where(self.sched_on, torch.minimum(sd, v_zone), sd)
        if bool(stopping.any()):
            # Cat 1 door-open stop in path mode (ICD-09 9.5, MCORE-268 simulator fix):
            # decelerate within a_stop (1.0 m/s^2 wafer / 2.0 m/s^2 no-wafer) and halt at k5_open_s (0.5 s).
            tcp_per_rad = torch.clamp(self._tcp_per_rad, min=0.05)
            sd_cat1 = torch.where(v_allowed_cat1 > 0.0, (0.95 * v_allowed_cat1) / tcp_per_rad, torch.zeros_like(sd))
            sd = torch.where(stopping, torch.minimum(sd, sd_cat1), sd)
        if not self.tcfg.residual and bool(det.any()):
            # safe stop on the path (coordinator 2026-12-20): decelerate along the reference within the drive's path
            # acceleration and a TCP deceleration of mu_min g (the wafer may be held by friction only), then hold
            tcp_per_rad = torch.clamp(self._tcp_per_rad, min=0.05)   # TCP metres per radian of path (last step)
            a_stop_vac = torch.minimum(torch.full_like(sd, self.tcfg.path_decel_rad_s2),
                                       self.SAFE_STOP_TCP_DECEL / tcp_per_rad)
            sd = torch.where(det, torch.clamp(self.sd - a_stop_vac * dt, min=0.0), sd)
        if self.tcfg.strict_corners:   # every waypoint this step reaches keeps its corner speed (goal: <= corner_dv)
            sd = self.strict_speed(sd, dt)
        s_try = torch.minimum(self.s + sd * dt, self.ref_L)
        bnd = self.bound_rad(s_try)[:, None]
        off = alpha * a[:, :6] * bnd + (1.0 - alpha) * self.off
        r_dt = self.tcfg.offset_rate_rad_s * dt
        off = torch.minimum(torch.maximum(off, self.off - r_dt), self.off + r_dt)
        off = torch.maximum(torch.minimum(off, bnd), -bnd)
        q_try = self.ref_at(s_try) + off
        dq = q_try - self.q_cmd
        k1 = torch.clamp(cap_j * dt / torch.clamp(dq.abs().amax(1), min=1e-12), max=1.0)
        tcp_try = self._fk_tcp(q_try)
        base_lim = torch.full((self.q.shape[0],), 0.95 * float(self.safety.tcp_speed_cap_mm_s.value) * 1e-3 * dt,
                              dtype=torch.float64, device=self.dev)
        lim = torch.where(stopping, torch.minimum(base_lim, 0.95 * v_allowed_cat1 * dt), base_lim)
        k2 = torch.clamp(lim / torch.clamp((tcp_try - self.cmd_tcp).norm(dim=1), min=1e-12), max=1.0)
        k2 = torch.where(stopping & (v_allowed_cat1 <= 0.0), torch.zeros_like(k2), k2)
        k = torch.minimum(k1, k2)
        scaled = k < 1.0
        if bool(scaled.any()):
            # scale the step back along the path; across a corner the chord is not linear in the scale, so check the
            # endpoint again (FK) and shrink until it meets both caps (3 passes; the last pass scales the joint step)
            s0, off0, off1 = self.s, self.off, off
            kk = k.clone()
            for it in range(3):
                s_new = s0 + (s_try - s0) * kk
                bnd_n = self.bound_rad(s_new)[:, None]
                off_n = torch.maximum(torch.minimum(off0 + (off1 - off0) * kk[:, None], bnd_n), -bnd_n)
                q_new = self.ref_at(s_new) + off_n
                if it == 2:
                    break
                dq_n = q_new - self.q_cmd
                tcp_n = self._fk_tcp(q_new)
                r = torch.minimum(cap_j * dt / torch.clamp(dq_n.abs().amax(1), min=1e-12),
                                  lim / torch.clamp((tcp_n - self.cmd_tcp).norm(dim=1), min=1e-12))
                if not bool((r[scaled] < 1.0).any()):
                    break
                kk = torch.where(scaled, kk * torch.clamp(r, max=1.0) * 0.98, kk)
            # last resort: a joint-space step of the right size toward the path point (stays within the caps)
            dq_n = q_new - self.q_cmd
            tcp_n = self._fk_tcp(q_new)
            r = torch.minimum(cap_j * dt / torch.clamp(dq_n.abs().amax(1), min=1e-12),
                              lim / torch.clamp((tcp_n - self.cmd_tcp).norm(dim=1), min=1e-12)).clamp(max=1.0)
            r = torch.where(stopping & (v_allowed_cat1 <= 0.0), torch.zeros_like(r), r)
            q_new = torch.where((r < 1.0)[:, None], self.q_cmd + dq_n * r[:, None] * 0.98, q_new)
            k = torch.where(scaled, kk, k)
            off = torch.where(scaled[:, None], off_n, off)
            q_try = torch.where(scaled[:, None], q_new, q_try)
            s_try = torch.where(scaled, s_new, s_try)
            tcp_try = torch.where(scaled[:, None], self._fk_tcp(q_try), tcp_try)
        # --- shutter-closing keep-out guard (simulator-only, MCORE-268): if a closing shutter triggers and the
        #     next target or lookahead stopping window would enter the WET-EXH shutter band while shutter < 1.0,
        #     halt safely outside the band with enough lookahead margin for PhysX servo deceleration.
        self.shutter_holding = torch.zeros_like(self.shutter_holding)
        if self.tcfg.shutter_guard and bool(shutter_active.any()):
            check_mask = shutter_active & (self.lids[:, self._shutter_idx] < 1.0)
            if bool(check_mask.any()):
                sc_full = self.scene()
                idx_s = check_mask.nonzero(as_tuple=True)[0]
                enter = torch.zeros(len(idx_s), dtype=torch.bool, device=self.dev)
                q_probes = [
                    q_try[idx_s],
                    0.5 * (self.q_cmd[idx_s] + q_try[idx_s]),
                    self.ref_at(torch.minimum(s_try + 0.04, self.ref_L))[idx_s],
                    self.ref_at(torch.minimum(s_try + 0.10, self.ref_L))[idx_s],
                    self.ref_at(torch.minimum(s_try + 0.18, self.ref_L))[idx_s],
                ]
                for qp in q_probes:
                    sc_p = Scene(torch.rad2deg(qp), sc_full.tool[idx_s], sc_full.wafer[idx_s],
                                 sc_full.own_mask[idx_s], sc_full.art_val[idx_s], sc_full.absent_unit[idx_s])
                    enter = enter | self.ev.check_in_band(sc_p)
                if bool(enter.any()):
                    hold_ids = idx_s[enter]
                    self.shutter_holding[hold_ids] = True
                    s_try[hold_ids] = self.s[hold_ids]
                    off[hold_ids] = self.off[hold_ids]
                    q_try[hold_ids] = self.q_cmd[hold_ids]
                    tcp_try[hold_ids] = self.cmd_tcp[hold_ids]
                    sd[hold_ids] = 0.0
        lo, hi = torch.deg2rad(self.ev.q_lo).double(), torch.deg2rad(self.ev.q_hi).double()
        q_path = torch.maximum(torch.minimum(q_try, hi), lo)
        # --- vacuum-loss mode (Phase 3 action from the commanded position)
        if bool(det.any()) and self.tcfg.residual:   # Gen 0-2: the policy's recovery (Phase 3 action, off-path)
            q_meas = self.q
            self.q = self.q_cmd
            try:
                q_vac = super().command(a[:, :6]).double()
            finally:
                self.q = q_meas
            v_vac = self.v
        else:
            q_vac, v_vac = q_path, None
        tgt = torch.where(det[:, None], q_vac, q_path)
        v_path = (q_path - self.q_cmd) / dt
        self.v = v_path if v_vac is None else torch.where(det[:, None], v_vac, v_path)
        self.last_a = a[:, :6]
        self._stopping = stopping
        self._a_stop = a_stop
        self._cap = float(self.safety.tcp_speed_cap_mm_s.value) * 1e-3
        if self.tcfg.residual:
            self.s = torch.where(det, self.s, s_try)
            self.sd = torch.where(det, 0.0, sd * torch.where(scaled, k, torch.ones_like(k)))
        else:   # speed only: the safe stop stays on the path (the drive follows reference(s) throughout)
            ds_ = s_try - self.s
            per = (tcp_try - self.cmd_tcp).norm(dim=1) / torch.clamp(ds_, min=1e-6)
            self._tcp_per_rad = torch.where(ds_ > 1e-6, per,
                                            self._tcp_per_rad)
            self.s = s_try
            self.sd = sd * torch.where(scaled, k, torch.ones_like(k))
        self.off = torch.where(det[:, None], self.off, off)
        self.speed = speed
        self.cmd_tcp = torch.where(det[:, None], self._fk_tcp(tgt), tcp_try)
        self.q_cmd = tgt
        # the drive follows the reference polyline inside the step (through every corner it crosses) where the target
        # is reference(s) + offset; else (vacuum-loss mode, the cap fallback, a joint-limit clamp) the straight ramp
        self.path_ramp = ~det & ((self.ref_at(self.s) + self.off - tgt).abs().amax(1) < 1e-7)
        return tgt

    def _lost(self) -> torch.Tensor:
        return self.t >= self.t_loss

    def _detected(self) -> torch.Tensor:
        return self.t >= self.t_loss + VACUUM_DETECT_S

    @torch.no_grad()
    def update(self, q_actual: torch.Tensor) -> dict[str, Any]:
        dt = self.dt
        rs = self.cfg.reward
        p = self.prev
        stopping, a_stop, cap = self._stopping, self._a_stop, self._cap
        self.hist = torch.stack([self.q, self.hist[0], self.hist[1]])
        self.q = q_actual.double()
        self.t = self.t + dt
        self.t_door = torch.where(self.door, self.t_door + dt, self.t_door)
        self.step_i += 1
        m = self._measure(self.scene(), prev=p)
        # task distance: goal pose, or (vacuum lost and detected) paddle under the friction angle and stopped
        det = self._detected() & self.wafer
        crit = torch.atan(self.mu)
        r_pt = self.ref_at(self.s)
        if self.track_hist is not None:
            self._track_accumulate(m)
        track = (self.q - r_pt).norm(dim=1)
        d_task = self.tcfg.w_progress_q * (self.ref_L - self.s) + self.tcfg.w_track * track
        d_loss = torch.clamp(m["tilt"] - (crit - math.radians(2.0)), min=0.0) + 0.5 * m["v_tcp"]
        d = torch.where(det, d_loss, d_task)
        d_prev = torch.where(det, p.get("d_loss", d_loss), p.get("d_task", d_task))
        at_goal = (torch.rad2deg((self.q - self.goal_q).abs()).amax(1) <= self.tcfg.goal_tol_deg) & \
                  (m["d_goal"] <= self.tcfg.goal_tol_mm * 1e-3)
        settled = (m["tilt"] < crit - math.radians(1.0)) & (m["v_tcp"] < 0.005) & \
                  (self.v.abs().amax(1) < math.radians(1.0))
        if not self.tcfg.residual:   # speed only: the safe stop on the path, held SAFE_STOP_HOLD_S (no drop)
            rest = det & (self.sd <= 1e-6) & (m["v_tcp"] < 0.005)
            self.t_held = torch.where(rest, self.t_held + dt, torch.zeros_like(self.t_held))
            settled = (self.t_held >= self.SAFE_STOP_HOLD_S) & ~m["drop"] & \
                ((self.slip - self.slip0).norm(dim=1) <= self.WAFER_OFF_M)
        success = torch.where(det, settled, at_goal & ~self._lost())
        jerk2 = C.jerk_sq(torch, self.q, self.hist[0], self.hist[1], self.hist[2], dt)
        acc = (self.q - 2 * self.hist[0] + self.hist[1]) / dt ** 2
        acc_prev = (self.hist[0] - 2 * self.hist[1] + self.hist[2]) / dt ** 2
        inertia = self.link_mass.sum() * 0.1 ** 2
        tr2 = C.torque_rate_sq(torch, inertia * acc, inertia * acc_prev, dt)
        rew = C.reward(torch, rs, d_prev, d, p["barrier"], m["barrier"], jerk2, tr2, m["eta"], m["tilt_margin"],
                       success.double())
        qerr_now = torch.rad2deg((self.q - self.goal_q).abs()).amax(1)
        sc = self.tcfg.near_scale_deg
        near = self.tcfg.w_near * (torch.exp(-qerr_now / sc) - torch.exp(-p.get("qerr", qerr_now) / sc))
        rew["near"] = torch.where(det, 0.0, near)
        rew["total"] = rew["total"] + rew["near"]
        m["qerr"] = qerr_now
        band_breach = m["res"].in_band & (self.lids[:, LIDS.index("WET-EXH.shutter")] < 1.0)
        env_v = torch.where(stopping, torch.clamp(self.v0_door - a_stop * self.t_door, min=0.0), math.inf)
        k5_reached = stopping & (self.t_door >= float(self.safety.k5_open_s.value))
        env_v = torch.where(k5_reached, torch.full_like(env_v, 0.003), env_v + 0.015)
        breach = C.interlock_breach(torch, self.door, self.dev_mode, m["v_tcp"], env_v, band_breach)
        cost = C.costs(torch, m["res"].status, band_breach, m["v_tcp"], torch.full_like(m["v_tcp"], cap), m["eta"],
                       m["ke"], self.cfg.cost)
        slip_n = (self.slip - self.slip0).norm(dim=1)   # slip from the initial placement (the DR offset excluded)
        cost["slip"] = (self.wafer & (slip_n > SLIP_LIMIT_P4_MM * 1e-3)).double()
        cost_sum = sum(cost.values())
        term = C.terminations(torch, m["res"].status, slip_n, self.slip_limit_m, m["drop"], breach)
        wafer_off = self.wafer & (slip_n > self.WAFER_OFF_M)
        held = det & (self.t_held >= self.SAFE_STOP_HOLD_S)
        if not self.tcfg.residual:   # from the loss on, the safe stop plays out (decelerate, hold): slip and the wafer
            # leaving are measured, not ended on; the episode ends once the arm has held SAFE_STOP_HOLD_S
            term["slip"] = term["slip"] & ~(self._lost() & self.wafer)
        viol = m["res"].status > 0
        if self.tcfg.grade_native:
            term["any"] = term["slip"] | term["drop"] | term["interlock"]
            term["collision"] = torch.zeros_like(term["collision"])
        elif self.tcfg.terminate_on_violation:
            term["violation"] = viol
        if self.tcfg.post_goal_hold_s > 0.0:   # the study's settle hold: end only after holding at the goal
            arrived = (self.ep["arrived"] > 0) | success
            t_arr = torch.where((self.ep["arrived"] <= 0) & success, self.t, self.ep["t_arrive"])
            success = arrived & (self.t - t_arr >= self.tcfg.post_goal_hold_s)
            self.ep["t_arrive"] = t_arr
            self.ep["arrived"] = arrived.double()
        term["success"] = success
        # Clean completion of simulator-only safety-interlock interrupts (Cat 1 door stop / shutter hold)
        door_stopped = stopping & (self.t_door >= float(self.safety.k5_open_s.value)) & (m["v_tcp"] < 0.005) & ~breach
        shutter_ev = self.t >= self.t_shutter_event
        shutter_rest = self.shutter_holding & (m["v_tcp"] < 0.005) & ~band_breach
        self.t_shutter_held = torch.where(shutter_rest, self.t_shutter_held + dt, torch.zeros_like(self.t_shutter_held))
        shutter_stopped = self.t_shutter_held >= self.SAFE_STOP_HOLD_S
        term["door_stopped"] = door_stopped
        term["shutter_stopped"] = shutter_stopped
        if not self.tcfg.residual:
            success_or_held = success | held | door_stopped | shutter_stopped
        else:
            success_or_held = success | door_stopped | shutter_stopped
        term["any"] = term["any"] | success_or_held | (viol if (self.tcfg.terminate_on_violation and
                                                        not self.tcfg.grade_native) else False)
        trunc = self.step_i >= self.step_limit
        # episode statistics
        ep = self.ep
        ep["door_event"] = torch.maximum(ep["door_event"], self.door.double())
        ep["door_stopped"] = torch.maximum(ep["door_stopped"], door_stopped.double())
        ep["shutter_event"] = torch.maximum(ep["shutter_event"], shutter_ev.double())
        ep["shutter_stopped"] = torch.maximum(ep["shutter_stopped"], shutter_stopped.double())
        ep["interlock_breach"] = torch.maximum(ep["interlock_breach"], breach.double())
        ep["cost"] += cost_sum
        for k, v in cost.items():   # which cost terms an episode met (diagnostics: cost rate per term)
            if f"c_{k}" in ep:
                ep[f"c_{k}"] = torch.maximum(ep[f"c_{k}"], (v > 0).double())
        ep["steps"] += 1
        if bool(self.wafer.any()):   # the wafer on the paddle: slip (paddle frame, mm) and its world position (m)
            pad = m["pad"]
            wpos = pad[:, :3, 3] + torch.einsum("eij,ej->ei", pad[:, :3, :2], self.slip)
            w = self.wafer
            ep["slip_x"] = torch.where(w, (self.slip[:, 0] - self.slip0[:, 0]) * 1e3, ep["slip_x"])
            ep["slip_y"] = torch.where(w, (self.slip[:, 1] - self.slip0[:, 1]) * 1e3, ep["slip_y"])
            ep["wafer_x"] = torch.where(w, wpos[:, 0], ep["wafer_x"])
            ep["wafer_y"] = torch.where(w, wpos[:, 1], ep["wafer_y"])
            ep["wafer_z"] = torch.where(w, wpos[:, 2], ep["wafer_z"])
            ep["wafer_off"] = torch.maximum(ep["wafer_off"], wafer_off.double())
            ep["stopped_s"] = torch.maximum(ep["stopped_s"], self.t_held)
            ep["safe_stop"] = torch.maximum(ep["safe_stop"], held.double())
        ep["min_clear"] = torch.minimum(ep["min_clear"], m["class_margin"][:, list(DIST_CLASSES)].amin(1))
        if self.tcfg.post_goal_hold_s > 0.0:   # settle overshoot: the TCP distance from the goal after the arrival
            ep["overshoot_mm"] = torch.maximum(ep["overshoot_mm"], torch.where(ep["arrived"] > 0, m["d_goal"] * 1e3,
                                                                               torch.zeros_like(m["d_goal"])))
        if self.sat_ref is not None:
            ep["int_sat"] = torch.maximum(ep["int_sat"], self.sat_ref.double())
        ep["max_slip"] = torch.maximum(ep["max_slip"], slip_n * 1e3)
        ep["max_tilt"] = torch.maximum(ep["max_tilt"], torch.where(self.wafer | (self.tool == 0),
                                                                   torch.rad2deg(m["tilt"]), 0.0))
        ep["violation"] = torch.maximum(ep["violation"], viol.double())
        ep["red"] = torch.maximum(ep["red"], (m["res"].status >= 2).double())
        ep["drop"] = torch.maximum(ep["drop"], m["drop"].double())
        ep["slip_fail"] = torch.maximum(ep["slip_fail"], cost["slip"])
        # the reported success: at the goal (or the safe stop held) with no twin violation, red, drop or slip failure
        # at any step of the episode (coordinator 2026-12-21, MCORE-266: the flag was at-goal only, so 251 of the 252
        # Gen 3 policy
        # episodes with a violation counted as a success). The reward and termination keep term["success"].
        clean = self.clean_episode(ep["violation"], ep["red"], ep["drop"], ep["slip_fail"])
        ep["success"] = torch.maximum(ep["success"], (success & clean).double())
        # diagnostics: goal error and the termination cause (0 time-out / running, 1 success, 2 slip, 3 drop,
        # 4 interlock, 5 at the goal after a twin violation or red earlier in the episode, 10 + i: twin violation,
        # i = the rule class (BARRIER_CLASSES order) with the lowest margin)
        qerr = torch.rad2deg((self.q - self.goal_q).abs()).amax(1)
        ep["best_qerr"] = torch.minimum(ep["best_qerr"], qerr)
        ep["final_qerr"] = qerr
        ep["final_tcp_mm"] = m["d_goal"] * 1e3
        # paddle tilt and tilt rate at the moment of a vacuum loss (the physics envelope classifies the episode:
        # a response that meets the criterion exists, or a measured limit; coordinator decision 2026-12-20)
        first_loss = self._lost() & self.wafer & (ep["tilt_at_loss"] < 0)
        tilt_d = torch.rad2deg(m["tilt"])
        rate_d = (tilt_d - torch.rad2deg(p["tilt"])) / dt
        ep["tilt_at_loss"] = torch.where(first_loss, tilt_d, ep["tilt_at_loss"])
        ep["tilt_rate_at_loss"] = torch.where(first_loss, rate_d, ep["tilt_rate_at_loss"])
        ep["gate_steps"] += (self.gate_rad() < 0.5 * math.radians(self.tcfg.residual_bound_deg)).double()
        ep["track_max_deg"] = torch.maximum(ep["track_max_deg"], torch.rad2deg((self.q - r_pt).abs().amax(1)))
        ep["ref_progress"] = self.s / torch.clamp(self.ref_L, min=1e-9)
        cm_norm = torch.where(torch.as_tensor([c in (RuleClass.SIGMA_MIN, RuleClass.SHUTTER_BAND)
                                               for c in C.BARRIER_CLASSES], device=self.dev)[None],
                              math.inf, m["class_margin"])   # only the classes that make a twin violation
        vcls = 10.0 + cm_norm.argmin(1).double()
        cause = torch.where(success & clean, 1.0, torch.where(success, 5.0, torch.where(viol, vcls, torch.where(
            term["slip"], 2.0, torch.where(
            term["drop"], 3.0, torch.where(term["interlock"], 4.0, 0.0))))))
        ep["cause"] = cause
        m["d_task"], m["d_loss"] = d_task, d_loss
        self.prev = m
        return {"obs": self.observations(m), "reward": rew, "cost": cost, "cost_sum": cost_sum,
                "terminated": term, "truncated": trunc, "success": success, "metrics": m}

    @torch.no_grad()
    def update_eval_only(self, q_actual: torch.Tensor, active_mask: torch.Tensor | None = None) -> dict[str, Any]:
        """Reward-free evaluation update for Phase 6 (MCORE-268): active envs only, zero rewards/costs."""
        dt = self.dt
        p = self.prev
        stopping, a_stop = self._stopping, self._a_stop
        self.hist = torch.stack([self.q, self.hist[0], self.hist[1]])
        self.q = q_actual.double()
        E = self.q.shape[0]
        act = torch.ones(E, dtype=torch.bool, device=self.dev) if active_mask is None else active_mask.bool()
        self.t = torch.where(act, self.t + dt, self.t)
        self.t_door = torch.where(act & self.door, self.t_door + dt, self.t_door)
        self.step_i = torch.where(act, self.step_i + 1, self.step_i)

        # Evaluate GPU clearance ONLY on active envs (major speedup for large batches)
        if bool(act.all()):
            m = self._measure_no_barrier(self.scene(), prev=p)
        else:
            idx = act.nonzero(as_tuple=True)[0]
            if len(idx) == 0:
                z_b = torch.zeros(E, dtype=torch.bool, device=self.dev)
                return {
                    "obs": self.observations(p)["policy"],
                    "done": torch.ones(E, dtype=torch.bool, device=self.dev),
                    "terminated": {"any": z_b},
                    "truncated": z_b,
                    "metrics": p,
                }
            full = self.scene()
            sub = Scene(
                full.q_deg[idx], full.tool[idx], full.wafer[idx], full.own_mask[idx],
                full.art_val[idx], full.absent_unit[idx],
                None if full.static_xf is None else full.static_xf[idx],
            )
            p_sub = {
                k: (v[idx] if isinstance(v, torch.Tensor) and v.shape[:1] == (E,) else v)
                for k, v in p.items()
            }
            m_sub = self._measure_no_barrier(sub, prev=p_sub, env_ids=idx)
            m = {}
            for k, v in p.items():
                if k == "res":
                    continue
                if isinstance(v, torch.Tensor) and v.shape[:1] == (E,) and k in m_sub:
                    buf = v.clone()
                    buf[idx] = m_sub[k]
                    m[k] = buf
                else:
                    m[k] = v
            res_status = torch.zeros(E, dtype=torch.long, device=self.dev)
            res_status[idx] = m_sub["res"].status
            res_in_band = torch.zeros(E, dtype=torch.bool, device=self.dev)
            res_in_band[idx] = m_sub["res"].in_band
            m["res_status"] = res_status
            m["res_in_band"] = res_in_band
        if "res_status" not in m:
            m["res_status"] = m["res"].status
            m["res_in_band"] = m["res"].in_band

        det = self._detected() & self.wafer
        at_goal = (torch.rad2deg((self.q - self.goal_q).abs()).amax(1) <= self.tcfg.goal_tol_deg) & \
                  (m["d_goal"] <= self.tcfg.goal_tol_mm * 1e-3)
        rest = det & (self.sd <= 1e-6) & (m["v_tcp"] < 0.005)
        self.t_held = torch.where(
            act & rest, self.t_held + dt, torch.where(act, torch.zeros_like(self.t_held), self.t_held)
        )
        slip_n = (self.slip - self.slip0).norm(dim=1)
        wafer_off = self.wafer & (slip_n > self.WAFER_OFF_M)
        held = det & (self.t_held >= self.SAFE_STOP_HOLD_S)
        settled = held & ~m["drop"] & ~wafer_off
        success = torch.where(det, settled, at_goal & ~self._lost())

        band_breach = m["res_in_band"] & (self.lids[:, self._shutter_idx] < 1.0)
        env_v = torch.where(stopping, torch.clamp(self.v0_door - a_stop * self.t_door, min=0.0), math.inf)
        k5_reached = stopping & (self.t_door >= float(self.safety.k5_open_s.value))
        env_v = torch.where(k5_reached, torch.full_like(env_v, 0.003), env_v + 0.015)
        door_breach = stopping & (m["v_tcp"] > env_v)
        breach = door_breach | band_breach

        slip_over_p4 = self.wafer & (slip_n > SLIP_LIMIT_P4_MM * 1e-3)
        slip_term = self.wafer & (slip_n > self.slip_limit_m) & ~(self._lost() & self.wafer)
        viol = m["res_status"] > 0
        door_stopped = stopping & (self.t_door >= float(self.safety.k5_open_s.value)) & (m["v_tcp"] < 0.005) & ~breach
        shutter_ev = self.t >= self.t_shutter_event
        shutter_rest = self.shutter_holding & (m["v_tcp"] < 0.005) & ~band_breach
        self.t_shutter_held = torch.where(
            act & shutter_rest,
            self.t_shutter_held + dt,
            torch.where(act, torch.zeros_like(self.t_shutter_held), self.t_shutter_held),
        )
        shutter_stopped = self.t_shutter_held >= self.SAFE_STOP_HOLD_S

        term_any = (slip_term | m["drop"] | breach | success | held | door_stopped | shutter_stopped) & act
        trunc = (self.step_i >= self.step_limit) & act

        ep = self.ep
        ep["steps"] = torch.where(act, ep["steps"] + 1, ep["steps"])
        dist_min = m["class_margin"][:, list(DIST_CLASSES)].amin(1)
        ep["min_clear"] = torch.where(act, torch.minimum(ep["min_clear"], dist_min), ep["min_clear"])
        ep["max_slip"] = torch.where(act, torch.maximum(ep["max_slip"], slip_n * 1e3), ep["max_slip"])
        ep["max_tilt"] = torch.where(
            act,
            torch.maximum(ep["max_tilt"], torch.where(self.wafer | (self.tool == 0), torch.rad2deg(m["tilt"]), 0.0)),
            ep["max_tilt"],
        )
        ep["violation"] = torch.where(act, torch.maximum(ep["violation"], viol.double()), ep["violation"])
        ep["red"] = torch.where(act, torch.maximum(ep["red"], (m["res_status"] >= 2).double()), ep["red"])
        ep["drop"] = torch.where(act, torch.maximum(ep["drop"], m["drop"].double()), ep["drop"])
        ep["slip_fail"] = torch.where(act, torch.maximum(ep["slip_fail"], slip_over_p4.double()), ep["slip_fail"])
        ep["wafer_off"] = torch.where(act, torch.maximum(ep["wafer_off"], wafer_off.double()), ep["wafer_off"])
        ep["safe_stop"] = torch.where(act, torch.maximum(ep["safe_stop"], held.double()), ep["safe_stop"])
        ep["door_event"] = torch.where(act, torch.maximum(ep["door_event"], self.door.double()), ep["door_event"])
        ep["door_stopped"] = torch.where(
            act, torch.maximum(ep["door_stopped"], door_stopped.double()), ep["door_stopped"]
        )
        ep["shutter_event"] = torch.where(
            act, torch.maximum(ep["shutter_event"], shutter_ev.double()), ep["shutter_event"]
        )
        ep["shutter_stopped"] = torch.where(
            act, torch.maximum(ep["shutter_stopped"], shutter_stopped.double()), ep["shutter_stopped"]
        )
        ep["interlock_breach"] = torch.where(
            act, torch.maximum(ep["interlock_breach"], breach.double()), ep["interlock_breach"]
        )
        clean = self.clean_episode(ep["violation"], ep["red"], ep["drop"], ep["slip_fail"])
        ep["success"] = torch.where(act, torch.maximum(ep["success"], (success & clean).double()), ep["success"])
        first_loss = act & self._lost() & self.wafer & (ep["tilt_at_loss"] < 0)
        tilt_d = torch.rad2deg(m["tilt"])
        rate_d = (tilt_d - torch.rad2deg(p["tilt"])) / dt
        ep["tilt_at_loss"] = torch.where(first_loss, tilt_d, ep["tilt_at_loss"])
        ep["tilt_rate_at_loss"] = torch.where(first_loss, rate_d, ep["tilt_rate_at_loss"])
        ep["final_qerr"] = torch.where(act, torch.rad2deg((self.q - self.goal_q).abs()).amax(1), ep["final_qerr"])
        ep["final_tcp_mm"] = torch.where(act, m["d_goal"] * 1e3, ep["final_tcp_mm"])
        self.prev = m
        return {
            "obs": self.observations(m)["policy"],
            "done": term_any | trunc,
            "terminated": {
                "any": term_any,
                "door_stopped": door_stopped,
                "shutter_stopped": shutter_stopped,
                "interlock": breach,
            },
            "truncated": trunc,
            "metrics": m,
        }

    def _measure_no_barrier(self, scene: Scene, prev: dict, env_ids: torch.Tensor | None = None) -> dict[str, Any]:
        """Same physical & clearance measurement as ``_measure`` without computing training barrier potentials."""
        res: ClearanceResult = self.ev.evaluate(scene)
        kin = self._kin(scene)
        dt = self.dt
        tcp, com, pad = kin["tcp"], kin["com"], kin["paddle"]
        v_tcp = (tcp - prev["tcp"]).norm(dim=1) / dt
        vel_pad = (pad[:, :3, 3] - prev["pad"][:, :3, 3]) / dt
        acc_pad = (vel_pad - prev["vel_pad"]) / dt
        v_com = (com - prev["com"]) / dt
        ke = 0.5 * (self.link_mass[None] * (v_com * v_com).sum(-1)).sum(-1)
        n_hat = pad[:, :3, 2]
        g = torch.tensor([0.0, 0.0, -STANDARD_GRAVITY_M_S2], dtype=tcp.dtype, device=self.dev)
        a_eff = acc_pad - g
        a_perp = (a_eff * n_hat).sum(-1)
        a_par = a_eff - a_perp[:, None] * n_hat
        sl = slice(None) if env_ids is None else env_ids
        vac_s = self.vac[sl]
        t_s = self.t[sl]
        t_loss_s = self.t_loss[sl]
        lost_s = t_s >= t_loss_s
        vac_on = vac_s & ~lost_s
        frac = vac_on.double()
        if self.tcfg.vac_hold_s > 0.0:
            decay = torch.clamp(1.0 - (t_s - t_loss_s) / self.tcfg.vac_hold_s, 0.0, 1.0)
            frac = torch.where(vac_s & lost_s, decay, frac)
            vac_on = frac > 0.0
        eff_n = a_perp + frac * VACUUM_HOLD_FORCE_N / self.wmass[sl]
        mu = self.mu[sl]
        wafer_s = self.wafer[sl]
        eta = torch.where(eff_n > 0, a_par.norm(dim=1) / (mu * torch.clamp(eff_n, min=1e-9)), math.inf)
        eta = torch.where(wafer_s, eta, 0.0)
        R = pad[:, :3, :3]
        a_par_p = torch.einsum("eji,ej->ei", R, a_par)[:, :2]
        excess = torch.clamp(a_par.norm(dim=1) - mu * torch.clamp(eff_n, min=0.0), min=0.0)
        dirn = a_par_p / torch.clamp(a_par_p.norm(dim=1, keepdim=True), min=1e-12)
        slipping = wafer_s & (eta > 1.0)
        new_sv = torch.where(slipping[:, None], self.slip_v[sl] + dirn * excess[:, None] * dt, 0.0 * self.slip_v[sl])
        new_slip = self.slip[sl] + new_sv * dt
        self.slip_v[sl] = new_sv
        self.slip[sl] = new_slip
        drop = wafer_s & (eff_n <= 0.0)
        tilt = torch.acos(torch.clamp(n_hat[:, 2], -1.0, 1.0))
        crit = torch.where(vac_on, math.radians(90.0), torch.atan(mu))
        tilt_margin = torch.where(wafer_s, crit - tilt, math.pi)
        d_goal = (tcp - self.goal[sl]).norm(dim=1)
        cm = res.class_margin[:, [int(c) for c in C.BARRIER_CLASSES]]
        dq_norm = (self.q[sl] - self.hist[0][sl]).norm(dim=1)
        return {
            "res": res, "tcp": tcp, "com": com, "pad": pad, "vel_pad": vel_pad, "v_tcp": v_tcp, "ke": ke,
            "eta": torch.where(torch.isinf(eta), 1e3, eta), "drop": drop, "tilt_margin": tilt_margin,
            "tilt": tilt, "d_goal": d_goal, "barrier": torch.zeros_like(v_tcp), "class_margin": cm,
            "dq_norm": dq_norm, "R": kin["R"],
        }

    def _measure(self, scene: Scene, prev: dict | None = None, first: bool = False) -> dict[str, Any]:
        """Phase 3 measurement with per-env friction, vacuum state and wafer mass (vacuum lost at ``t_loss``)."""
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
        ke = 0.5 * (self.link_mass[None] * (v_com * v_com).sum(-1)).sum(-1)
        n_hat = pad[:, :3, 2]
        g = torch.tensor([0.0, 0.0, -STANDARD_GRAVITY_M_S2], dtype=tcp.dtype, device=self.dev)
        a_eff = acc_pad - g
        a_perp = (a_eff * n_hat).sum(-1)
        a_par = a_eff - a_perp[:, None] * n_hat
        vac_on = self.vac & ~self._lost()
        frac = vac_on.double()
        if self.tcfg.vac_hold_s > 0.0:   # the force decays over the hold time after the loss
            decay = torch.clamp(1.0 - (self.t - self.t_loss) / self.tcfg.vac_hold_s, 0.0, 1.0)
            frac = torch.where(self.vac & self._lost(), decay, frac)
            vac_on = frac > 0.0
        eff_n = a_perp + frac * VACUUM_HOLD_FORCE_N / self.wmass
        mu = self.mu
        eta = torch.where(eff_n > 0, a_par.norm(dim=1) / (mu * torch.clamp(eff_n, min=1e-9)), math.inf)
        eta = torch.where(self.wafer, eta, 0.0)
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
        crit = torch.where(vac_on, math.radians(90.0), torch.atan(mu))
        tilt_margin = torch.where(self.wafer, crit - tilt, math.pi)
        d_goal = (tcp - self.goal).norm(dim=1)
        cm = res.class_margin[:, [int(c) for c in C.BARRIER_CLASSES]]
        barrier = C.barrier_potential(torch, cm, self.cfg.reward, self.class_scale, self.class_weight)
        dq_norm = (self.q - self.hist[0]).norm(dim=1)
        return {"res": res, "tcp": tcp, "com": com, "pad": pad, "vel_pad": vel_pad, "v_tcp": v_tcp, "ke": ke,
                "eta": torch.where(torch.isinf(eta), 1e3, eta), "drop": drop, "tilt_margin": tilt_margin,
                "tilt": tilt, "d_goal": d_goal, "barrier": barrier, "class_margin": cm, "dq_norm": dq_norm,
                "R": kin["R"]}

    # ------------------------------------------------------------------ observations
    def observations(self, m: dict[str, Any]) -> dict[str, torch.Tensor]:
        lo, hi = torch.deg2rad(self.ev.q_lo), torch.deg2rad(self.ev.q_hi)
        q_obs = self.q + self.q_noise[:, None] * (2 * torch.rand_like(self.q) - 1)
        qn = 2 * (q_obs - lo) / (hi - lo) - 1
        tool1h = torch.nn.functional.one_hot(self.tool, 3).double()
        R = m.get("R", self.goal_R)
        Rerr = self.goal_R @ R.transpose(1, 2)
        ang = torch.acos(torch.clamp((Rerr.diagonal(dim1=1, dim2=2).sum(-1) - 1) / 2, -1.0, 1.0))
        axis = torch.stack([Rerr[:, 2, 1] - Rerr[:, 1, 2], Rerr[:, 0, 2] - Rerr[:, 2, 0],
                            Rerr[:, 1, 0] - Rerr[:, 0, 1]], 1)
        rot_err = axis / torch.clamp(axis.norm(dim=1, keepdim=True), min=1e-9) * ang[:, None]
        vac_seen = (self.vac & ~self._detected()).double()
        cm = torch.clamp(m["class_margin"] * 1e-3, -0.05, 0.1) * 10.0
        actor = torch.cat([qn, self.v / self.act.joint_speed_cap_rad_s, self.goal - m["tcp"], rot_err, tool1h,
                           self.wafer.double()[:, None], self.lids, torch.stack([self.door, self.dev_mode], 1).double(),
                           self.last_a, (self.goal_q - q_obs) / math.pi, vac_seen[:, None], cm], 1)
        bnd = math.radians(self.tcfg.residual_bound_deg)
        r_now = self.ref_at(self.s)
        r_a = self.ref_at(self.s + math.radians(self.tcfg.lookahead_deg[0]))
        r_b = self.ref_at(self.s + math.radians(self.tcfg.lookahead_deg[1]))
        ref_obs = torch.cat([torch.clamp((r_now - q_obs) / bnd, -5.0, 5.0), (r_a - q_obs) / math.pi,
                             (r_b - q_obs) / math.pi, (self.s / torch.clamp(self.ref_L, min=1e-9))[:, None],
                             ((self.ref_L - self.s) / math.pi)[:, None], self.speed[:, None]], 1)
        actor = torch.cat([actor, ref_obs], 1)
        t_left = 1.0 - self.step_i.double() / self.step_limit.double()
        critic = torch.cat([actor, self.slip * 1e3, m["eta"][:, None].clamp(max=10.0), m["tilt_margin"][:, None],
                            self.dr_vec, t_left[:, None]], 1)
        return {"policy": torch.nan_to_num(actor).float(), "critic": torch.nan_to_num(critic).float()}


__all__ = ["ACTION_DIM", "DIST_CLASSES", "TransitConfig", "TransitCore", "actor_dim", "critic_dim"]
