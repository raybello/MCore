"""Phase 4 training specification: generations, domain randomisation, start / goal sets, Lagrangian (MCORE-266).

Plane: [MCORE-266](https://plane.raybello.com/voltpak/browse/MCORE-266/) (SW-ORC), epic
[MCORE-261](https://plane.raybello.com/voltpak/browse/MCORE-261/)

Pure numpy (CI-tested); the GPU environment (``rl/transit_env.py``) and the training / evaluation scripts read every
number from here. Safety numbers come from ``twin_rules`` / ``safety_spec`` (sources at run time); the ranges below
carry their source, or are marked a design choice of the training when MCORE-266 leaves them open.

Where MCORE-266 and a source differ the source wins (``DR_CONFLICTS``):

* mu_s: Plane [0.12, 0.30]; ``wee_params.MU_PEEK_SI`` = (0.20, 0.25, 0.35) -> **[0.12, 0.35]** covers both.
* wafer mass: ``wee_params.WAFER_MASS_G`` 9.6 g (ICD-03 3.1), Plane +-10 %.
* station pose: Plane +-1.0 mm / +-0.5 deg; ICD-01: grid hole +-0.2 mm to D0 (line 28) and the H7/g6 locating pins
  5-29 um (line 126), pins >= 150 mm apart (line 125) -> **+-0.229 mm, +-0.153 deg** (yaw from two holes +-0.2 mm
  over 150 mm).
* vacuum loss detection: ARM-WEE-R03 <= 50 ms (requirement; the Phase 2 model's S5 sensor detects in 8 ms): the
  policy learns of a loss 50 ms late (the conservative bound).
"""

from __future__ import annotations

import json
import math
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import numpy as np

from .sources import SourcedValue, find_repo_root, repo_constant

WEE_PARAMS_REL = "stations/arm-station/units/wafer-end-effector/02-design/calcs/wee_params.py"
WEE_REQ_REL = "stations/arm-station/units/wafer-end-effector/01-requirements/requirements.md"
ICD01_REL = "00-program/interfaces/ICD-01-station-deck.md"
TRANSITS_REL = "platform/software/units/orchestrator/02-design/orc/mcore_orc/twin/data/transits.json"
KIN_REL = "platform/software/units/orchestrator/02-design/orc/mcore_orc/kinematics.py"

CONTROL_HZ = 20.0            # design choice (decision table): 12 PhysX substeps of 1/240 s per policy step
SLIP_LIMIT_P4_MM = 0.25      # MCORE-266 Gen 2: radial slip < 0.25 mm (stricter than ICD-03's 0.5 mm, both enforced)
VACUUM_DETECT_S = 0.050      # ARM-WEE-R03 (wafer-end-effector requirements.md:20): vacuum loss detected <= 50 ms


# ------------------------------------------------------------------ domain randomisation
@dataclass(frozen=True)
class DrRange:
    name: str
    lo: float
    hi: float
    unit: str
    source: str


def dr_ranges(repo_root: Path | None = None) -> dict[str, DrRange]:
    """Every randomised quantity with its range and source (Gen 3 and Gen 4; earlier generations use the nominal)."""
    root = repo_root or find_repo_root()
    mu = repo_constant(WEE_PARAMS_REL, "MU_PEEK_SI", root)
    m = repo_constant(WEE_PARAMS_REL, "WAFER_MASS_G", root)
    m_g = float(m.value)
    return {
        "mu_s": DrRange("mu_s", 0.12, max(0.30, float(max(mu.value))), "-",
                        f"MCORE-266 [0.12, 0.30] and {mu.ref} MU_PEEK_SI {tuple(mu.value)}: union"),
        "wafer_mass_g": DrRange("wafer_mass_g", 0.9 * m_g, 1.1 * m_g, "g", f"{m.ref} WAFER_MASS_G +-10 % (MCORE-266)"),
        "wafer_offset_mm": DrRange("wafer_offset_mm", -0.40, 0.40, "mm", "MCORE-266 (initial wafer offset on the pads, "
                                                                          "x and y; also the wafer CoM offset)"),
        "station_xy_mm": DrRange("station_xy_mm", -0.229, 0.229, "mm",
                                 f"{ICD01_REL}:28 grid +-0.2 mm + :126 pin clearance 0.029 mm (MCORE-266 +-1.0 mm)"),
        "station_yaw_deg": DrRange("station_yaw_deg", -0.153, 0.153, "deg",
                                   f"{ICD01_REL}:125 two holes +-0.2 mm over >= 150 mm (MCORE-266 +-0.5 deg)"),
        "joint_friction_scale": DrRange("joint_friction_scale", 0.75, 1.25, "-", "MCORE-266 +-25 %"),
        "joint_damping_scale": DrRange("joint_damping_scale", 0.75, 1.25, "-", "MCORE-266 +-25 %"),
        "latency_steps": DrRange("latency_steps", 0, 2, "steps", "MCORE-266 0-2 steps (of the 20 Hz policy step)"),
        "q_noise_deg": DrRange("q_noise_deg", -0.05, 0.05, "deg",
                               "design choice: encoder noise / backlash stand-in (PhysX has no backlash; decisions)"),
        "vacuum_fault_prob": DrRange("vacuum_fault_prob", 0.0, 0.10, "per episode",
                                     "MCORE-266 mid-transit vacuum drop faults; design choice: 10 % of wafer episodes"),
        # the drive's inverse-dynamics feedforward uses a model with errors, independent of the simulated plant
        # (coordinator 2026-12-20): link masses / inertias +-15 %, payload +-10 %. Torque-space proxy per joint (the
        # PhysX tensor API gives the joint-space terms, not per-link Jacobians): inertial + Coriolis and gravity
        # terms each scaled by U(0.85, 1.15) per joint, the gravity term also by a payload factor U(0.90, 1.10)
        "ff_model_scale": DrRange("ff_model_scale", 0.85, 1.15, "-",
                                  "coordinator 2026-12-20: feedforward model link masses / inertias +-15 %"),
        "ff_payload_scale": DrRange("ff_payload_scale", 0.90, 1.10, "-",
                                    "coordinator 2026-12-20: feedforward model payload +-10 %"),
    }


DR_CONFLICTS: tuple[dict[str, str], ...] = (
    {"quantity": "mu_s", "plane": "[0.12, 0.30]", "source": "wee_params MU_PEEK_SI (0.20, 0.25, 0.35)",
     "used": "[0.12, 0.35]", "why": "covers both (owner-coordinator brief)"},
    {"quantity": "wafer mass", "plane": "+-10 %", "source": "wee_params WAFER_MASS_G 9.6 g (ICD-03 3.1)",
     "used": "9.6 g +-10 %", "why": "nominal from the source, spread from the Plane"},
    {"quantity": "station pose", "plane": "+-1.0 mm / +-0.5 deg",
     "source": "ICD-01: grid +-0.2 mm (:28), pins 5-29 um (:126), >= 150 mm apart (:125)",
     "used": "+-0.229 mm / +-0.153 deg", "why": "the source wins where they differ"},
    {"quantity": "vacuum loss detection", "plane": "-", "source": "ARM-WEE-R03 <= 50 ms; Phase 2 model S5 8 ms",
     "used": "50 ms", "why": "the requirement bound (conservative)"},
    {"quantity": "slip limit", "plane": "Gen 2: < 0.25 mm", "source": "ICD-03:148 0.5 mm",
     "used": "0.25 mm (success and cost), 0.5 mm (termination)", "why": "both enforced, the stricter decides"},
)

NOT_RANDOMISED: tuple[dict[str, str], ...] = (
    {"quantity": "lighting, camera intrinsics", "why": "the transit policy sees no camera (actor: joint state, goal, "
                                                         "cell states, twin margins); SW-VIS is checked in Phase 2b"},
    {"quantity": "joint backlash", "why": "PhysX models no backlash; joint-angle noise +-0.05 deg stands in"},
    {"quantity": "station geometry in the native check",
     "why": "mcore_twin_native checks the nominal cell (the cell model SW-ORC runs); station DR is in GPU training"},
)


def sample_dr(rng: np.random.Generator, n: int, ranges: dict[str, DrRange]) -> dict[str, np.ndarray]:
    """Per-episode DR draws (uniform), ``n`` episodes."""
    out = {}
    for k, r in ranges.items():
        if k == "latency_steps":
            out[k] = rng.integers(int(r.lo), int(r.hi) + 1, n)
        elif k in ("wafer_offset_mm", "station_xy_mm"):
            out[k] = rng.uniform(r.lo, r.hi, (n, 2))
        elif k == "q_noise_deg":
            out[k] = np.full(n, r.hi)     # amplitude; the env draws per step
        elif k == "vacuum_fault_prob":
            out[k] = np.full(n, r.hi)
        else:
            out[k] = rng.uniform(r.lo, r.hi, n)
    return out


# ------------------------------------------------------------------ generations
@dataclass(frozen=True)
class Generation:
    """One curriculum generation (MCORE-266). ``cell``: 'minimal' (stations absent: structure, walls, deck, self) or
    'full'; ``wafer``: 'none', 'vacuum', 'mixed' (vacuum and gravity-only episodes); ``starts``: share of random
    collision-free starts (the rest from the stored SW-ORC transit legs)."""

    gen: int
    name: str
    cell: str
    wafer: str
    articulated: bool
    tools: tuple[str, ...]
    dr: bool
    random_start_share: float
    episode_s: float
    w_time: float
    w_jerk: float
    goal_tol_deg: float = 0.5
    goal_tol_mm: float = 2.0
    iterations: int = 1500
    notes: str = ""
    residual: bool = True   # position residual about the reference (Gen 0-2); False: the policy outputs only the
    #                         timing along the reference (owner decision 2026-12-20, Gen 3 and 4)


GENERATIONS: tuple[Generation, ...] = (
    Generation(0, "kinematic reach", "minimal", "none", False, ("fork", "none", "docking"), False, 1.0, 8.0,
               0.01, 1e-6, iterations=600,
               notes="random collision-free q0 -> random q_goal, stations absent, minimum-jerk shaping"),
    Generation(1, "full static cell", "full", "none", False, ("fork", "none", "docking"), False, 0.3, 40.0,
               0.01, 1e-6, iterations=1500,
               notes="every unit active, full twin rules; stored SW-ORC legs between all station poses and the hubs "
                     "(70 %) and random collision-free starts to the hubs (30 %)"),
    Generation(2, "wafer-on-fork physics", "full", "mixed", False, ("fork",), False, 0.2, 40.0, 0.01, 2e-6,
               iterations=1500,
               notes="wafer legs through HUB_WAFER_DEG, 30 deg paddle tilt bound; vacuum and gravity-only episodes "
                     "(gravity-only only on legs feasible at the sampled friction angle)"),
    Generation(3, "articulated cell, tool payloads, full DR", "full", "mixed", True,
               ("fork", "none", "docking"), True, 0.2, 40.0, 0.01, 2e-6, iterations=2000,
               notes="lids and shutter states, all tools, every DR range, vacuum-loss faults (response after 50 ms); "
                     "speed only: the timing along the reference (owner 2026-12-20)", residual=False),
    Generation(4, "Pareto cycle time", "full", "mixed", True, ("fork", "none", "docking"), True, 0.2, 40.0,
               0.05, 4e-6, iterations=1500,
               notes="cost-constrained fine-tune from Gen 3: 5x time weight, 2x jerk weight; costs and limits "
                     "unchanged; speed only; gate: mean cycle at least as fast as the TOPP-RA baseline",
               residual=False),
)


# Generation gates on the native-checked evaluation batch (mcore_twin_native + interval proof). Gen 4 is the MCORE-266
# exit criterion; the earlier gates are design choices (decision table) that keep the curriculum moving only on a
# policy that is already collision-free.
GATES: dict[int, dict[str, float]] = {
    0: {"success": 0.95, "collision": 0.0, "drop": 0.0},
    1: {"success": 0.97, "collision": 0.0, "drop": 0.0},
    2: {"success": 0.98, "collision": 0.0, "drop": 0.0},
    3: {"success": 0.99, "collision": 0.0, "drop": 0.0},
    4: {"success": 0.995, "collision": 0.0, "drop": 0.0},
}
EVAL_EPISODES = {0: 1024, 1: 1024, 2: 1024, 3: 2048, 4: 2048}


def gate_passed(gen: int, summary: dict) -> bool:
    g = GATES[gen]
    return (summary.get("success", 0.0) >= g["success"] and summary.get("collision", 1.0) <= g["collision"]
            and summary.get("drop", 1.0) <= g["drop"])


def generation(g: int) -> Generation:
    return next(x for x in GENERATIONS if x.gen == g)


# ------------------------------------------------------------------ PPO and the Lagrangian (design choices)
PPO: dict[str, Any] = {
    "num_envs": 2048, "num_steps_per_env": 24, "learning_rate": 3.0e-4, "schedule": "adaptive", "desired_kl": 0.01,
    "gamma": 0.99, "lam": 0.95, "clip_param": 0.2, "entropy_coef": 0.003, "num_learning_epochs": 5,
    "num_mini_batches": 4, "value_loss_coef": 1.0, "max_grad_norm": 1.0, "init_noise_std": 0.25,
    "actor_hidden": [256, 256, 128], "critic_hidden": [512, 256, 128], "activation": "elu", "seed": 266,
}


@dataclass
class Lagrangian:
    """One multiplier on the summed CMDP cost, a leaky PI controller on the *cost rate* c (share of the iteration's
    episodes with any cost; limit 0):

        I <- (1 - leak) * I + c,   lambda = clip(floor + kp * c + ki * I, 0, lam_max)

    Why (Gen 0 stall, 2026-12-20): the first rule, lambda <- lambda + lr * (mean summed episode cost - 0), could only
    grow, since the cost is never negative. It rose linearly by about 0.1 per iteration at a flat cost of 5.5 and
    would have run to the cap (Gen 0 v1 first froze the policy that way). The summed cost also scales with the
    episode length, not with how often the twin is violated. With the rate and a leaky integral lambda follows the
    violation rate: 15 x c + floor in steady state (0.5 + 4.5 at 30 %, 0.65 at 1 %) and falls back toward the floor
    as the cost goes to 0. A violation still terminates the episode and evaluation still demands 0 %."""

    lam: float = 0.5
    floor: float = 0.5
    kp: float = 5.0
    ki: float = 0.5
    leak: float = 0.05
    lam_max: float = 10.0
    integral: float = 0.0
    limit: float = 0.0
    history: list[float] = field(default_factory=list)

    def update(self, cost_rate: float) -> float:
        c = max(0.0, float(cost_rate) - self.limit)
        self.integral = (1.0 - self.leak) * self.integral + c
        self.lam = min(self.lam_max, max(0.0, self.floor + self.kp * c + self.ki * self.integral))
        self.history.append(self.lam)
        return self.lam


def gate_constants(repo_root: Path | None = None) -> dict[str, Any]:
    """The provable margin gate's constants from their committed sources: S (``twin-native/bench/gate_bound.py`` ->
    ``benchmarks/p4_gate_bound.json``) and the largest GPU-over-native margin gap on the held-out references
    (``scripts/p4_margin_gap.py`` + ``twin-native/bench/margin_gap.py`` -> ``benchmarks/p4_margin_gap.json``),
    rounded up to 0.1 mm. ``pair_S``: the per-pair self bounds S_pair [mm/rad] ("a|b", ``gate_bound.compute_pairs``;
    empty if the file predates them)."""
    pkg = Path(__file__).resolve().parents[1]
    b = json.loads((pkg / "benchmarks" / "p4_gate_bound.json").read_text())
    g = json.loads((pkg / "benchmarks" / "p4_margin_gap.json").read_text())
    up = lambda x: math.ceil(float(x) * 10.0) / 10.0   # noqa: E731
    return {"S_mm_per_rad": float(b["S_mm_per_rad"]), "gap_mm": up(g["static"]["subtract_mm"]),
            "gap_self_mm": up(g["self"]["subtract_mm"]),
            "pair_S": {k: float(v) for k, v in (b.get("pairs_S_mm_per_rad") or {}).items()}}


# ------------------------------------------------------------------ start / goal sets
def stored_legs(repo_root: Path | None = None) -> list[dict[str, Any]]:
    """The SW-ORC stored transit legs (start, goal, tool, wafer, tool locations, stations served, lids): the canonical
    station pairs (every leg runs between a station pose and a hub)."""
    root = repo_root or find_repo_root()
    d = json.loads((root / TRANSITS_REL).read_text(encoding="utf-8"))
    out = []
    for key, legs in d["legs"].items():
        tool, wafer, locs, _excl, own, lids = json.loads(key)
        for qa, qb, path in legs:
            out.append({"q0": list(qa), "q1": list(qb), "path": [list(q) for q in path], "tool": tool or "none",
                        "wafer": bool(wafer), "loc": dict(locs), "own": list(own),
                        "arts": {(a if "." in a else f"{a}.lid"): float(v) for a, v in lids}})
    return out


def hub_poses(repo_root: Path | None = None) -> dict[str, SourcedValue]:
    root = repo_root or find_repo_root()
    return {k: repo_constant(KIN_REL, k, root) for k in ("HUB_DEG", "HUB_WAFER_DEG")}


def is_wafer_leg(leg: dict[str, Any]) -> bool:
    return leg["tool"] == "fork" and leg["wafer"]


def random_q(rng: np.random.Generator, n: int, q_lo_deg: np.ndarray, q_hi_deg: np.ndarray,
             margin_deg: float = 15.0) -> np.ndarray:
    """Uniform joint vectors at least ``margin_deg`` inside the URDF limits (twin rule 10 deg + 5 deg)."""
    lo, hi = np.asarray(q_lo_deg) + margin_deg, np.asarray(q_hi_deg) - margin_deg
    return rng.uniform(lo, hi, (n, 6))


def joint_goal_reached(q_deg: np.ndarray, goal_deg: np.ndarray, tol_deg: float) -> np.ndarray:
    return np.max(np.abs(np.asarray(q_deg) - np.asarray(goal_deg)), axis=-1) <= tol_deg


def friction_angle_deg(mu_s: float | np.ndarray) -> float | np.ndarray:
    return np.degrees(np.arctan(mu_s))


def leg_tilt_max_deg(path_deg: list[list[float]], tilt_fn) -> float:
    return float(max(tilt_fn(q) for q in path_deg))


def gravity_only_feasible(leg_tilt_deg: float, mu_s: float) -> bool:
    """A gravity-only (vacuum off) episode is drawn on a leg only when its stored path never tilts the paddle past
    the sampled friction angle (coordinator decision 2026-12-20)."""
    return leg_tilt_deg < math.degrees(math.atan(mu_s))


__all__ = ["CONTROL_HZ", "DR_CONFLICTS", "EVAL_EPISODES", "GATES", "GENERATIONS", "Generation", "Lagrangian",
           "NOT_RANDOMISED", "PPO", "gate_passed",
           "SLIP_LIMIT_P4_MM", "VACUUM_DETECT_S", "dr_ranges", "friction_angle_deg", "generation",
           "gravity_only_feasible", "hub_poses", "is_wafer_leg", "joint_goal_reached", "random_q", "sample_dr",
           "stored_legs"]
