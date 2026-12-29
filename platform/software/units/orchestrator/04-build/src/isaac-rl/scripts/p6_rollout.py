#!/usr/bin/env python3
"""Standalone, reward-free Phase 6 GPU PhysX rollout harness (MCORE-268).

Plane: [MCORE-268](https://plane.raybello.com/voltpak/browse/MCORE-268/) (SW-ORC)

Zero-trust independence guarantees:
* Never imports ``rsl_rl``, ``p4_train``, ``cmdp_spec``, ``Lagrangian``, ``RewardsCfg``,
  ``ManagerBasedRLEnv``, or ``mcore_isaac_rl.rl.transit_env``.
* Loads policy weights strictly from the committed pure-NumPy export bundle
  (``models/<task>/gen<N>/<ver>/export/weights.npz`` + ``policy_export.json``).
* Evaluates ``GpuClearanceEvaluator`` ONLY on active (unfinished) envs and NEVER computes
  training reward or CMDP cost terms.
* Supports Canonical Recipe/Stored suite, 10,000-episode stratified Monte Carlo stress suite
  (nominal DR on fresh unseen store, adversarial mu_s=0.12, combined extreme tolerance corners,
  mid-transit vacuum-loss faults, door-open Cat 1 interrupts, and closing-shutter interrupts
  including a real WET-EXH band-crossing leg), and 1-to-1 paired TOPP-RA control playback.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sys
import time
from pathlib import Path
from typing import Any

import numpy as np

os.environ.setdefault("CUDA_VISIBLE_DEVICES", "0")
os.environ.setdefault("OMNI_KIT_ACCEPT_EULA", "YES")

HERE = Path(__file__).resolve().parent
PKG = HERE.parent
sys.path.insert(0, str(PKG))

from mcore_isaac_rl import p4_spec as S  # noqa: E402
from mcore_isaac_rl.actuator_spec import DEFAULT_KD_NM_S_RAD, DEFAULT_KP_NM_RAD, EFFORT_LIMITS_NM  # noqa: E402
from mcore_isaac_rl.framework.hashes import check_jsonl_hashes, current_twin_hashes  # noqa: E402
from mcore_isaac_rl.framework.phase6_validator import (  # noqa: E402
    DEFAULT_MC_STRATA,
    ExportedActorNumpy,
    generate_tolerance_corners,
)
from mcore_isaac_rl.framework.registries import model_dir  # noqa: E402
from mcore_isaac_rl.physics_spec import TRAINING_SOLVER_SPEC  # noqa: E402
from mcore_isaac_rl.rl.tasks import K_REF, episode_zones, load_store, tool_index  # noqa: E402
from mcore_isaac_rl.sources import find_repo_root  # noqa: E402
from mcore_isaac_rl.twin_pack import load_twin_pack  # noqa: E402
from mcore_isaac_rl.twin_rules import load_twin_rules  # noqa: E402

PHYSICS_DT = TRAINING_SOLVER_SPEC.physics_dt_s  # 1/240 s
DECIMATION = int(round(1.0 / (S.CONTROL_HZ * PHYSICS_DT)))  # 12 -> 20 Hz
LIDS = ("CTS-SPN.lid", "WET-BNC.lid", "CUR-HOT.lid", "WET-EXH.shutter")
JOINTS = ("joint1", "joint2", "joint3", "joint4", "joint5", "joint6")
ARM_USD = PKG / "outputs" / "usd" / "arm_b601dm.usd"

# Drive mode (c) constants matching the B601-DM servo model (MCORE-266 / MCORE-273)
KI_SETTLE_PER_S = 5.0
SETTLE_V_RAD_S = 1.0e-4
DRIVE_C_LEAK_PER_S = 0.5
DRIVE_C_GCORR_TAU_S = 0.5
SPEED_FLOOR = 0.05
GPU_RESOLVED_MM = 1.0


class PerEpisodeRNG:
    """One NumPy generator per episode index so policy and TOPP-RA control draw identical DR & faults."""

    def __init__(self, seed: int, ks: np.ndarray | list[int]):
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


def _load_band_crossing_row(canonical_store: Path) -> dict[str, Any] | None:
    """Load the synthetic WET-EXH shutter band-crossing leg (``heldout-stored-0014``) for shutter-closing tests."""
    for line in canonical_store.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        r = json.loads(line)
        if r.get("status") == "band" or r.get("id") == "heldout-stored-0014":
            ref = r.get("ref") or r.get("ref_raw")
            if ref and len(ref) <= K_REF:
                out = dict(r)
                out["ref"] = ref
                # Start with the shutter fully open (1.0) so the leg begins legally and closes mid-transit!
                arts = dict(out.get("arts") or {})
                arts["WET-EXH.shutter"] = 1.0
                out["arts"] = arts
                out["_synthetic_band_leg"] = True
                return out
    return None


def _build_episode_specs(
    *,
    suite: str,
    fresh_rows: list[dict[str, Any]],
    canonical_rows: list[dict[str, Any]],
    band_row: dict[str, Any] | None,
    seed: int,
    strata_counts: dict[str, int],
) -> list[dict[str, Any]]:
    """Build deterministic episode list for either ``canonical`` or ``mc`` (10,000 episodes)."""
    specs: list[dict[str, Any]] = []
    if suite == "canonical":
        # All unique recipe (e2e-smoke + tv1) and stored ok legs, in deterministic order
        for idx, r in enumerate(canonical_rows):
            specs.append({
                "k": idx,
                "stratum": "canonical",
                "sub_stratum": f"recipe:{r.get('recipe')}" if r.get("kind") == "recipe" else "stored_matrix",
                "row": r,
            })
        return specs

    # Monte Carlo 10,000-episode stratified suite
    wafer_fresh = [r for r in fresh_rows if bool(r.get("wafer")) and r.get("tool") == "fork"]
    if not wafer_fresh:
        wafer_fresh = [r for r in canonical_rows if bool(r.get("wafer")) and r.get("tool") == "fork"]

    k = 0
    # 1. nominal_dr (6,000 on fresh unseen random-q0 store)
    n_nom = int(strata_counts["nominal_dr"])
    for i in range(n_nom):
        specs.append({
            "k": k,
            "stratum": "nominal_dr",
            "sub_stratum": "nominal_dr",
            "row": fresh_rows[i % len(fresh_rows)],
        })
        k += 1

    # 2. low_friction (1,500 at fixed mu_s = 0.12 on fresh unseen random-q0 store, wafer-weighted 60%)
    n_lf = int(strata_counts["low_friction"])
    for i in range(n_lf):
        row = wafer_fresh[i % len(wafer_fresh)] if (i % 5 < 3) else fresh_rows[i % len(fresh_rows)]
        specs.append({
            "k": k,
            "stratum": "low_friction",
            "sub_stratum": "low_friction_0.12",
            "row": row,
        })
        k += 1

    # 3. tolerance_corners (1,000 at combined extreme corner vertices, mixing fresh random + canonical tight legs)
    n_tc = int(strata_counts["tolerance_corners"])
    corner_pool = fresh_rows + canonical_rows
    for i in range(n_tc):
        specs.append({
            "k": k,
            "stratum": "tolerance_corners",
            "sub_stratum": "combined_extreme_vertex",
            "row": corner_pool[i % len(corner_pool)],
        })
        k += 1

    # 4. vacuum_loss (750 mid-transit vacuum-loss fault episodes, all wafer legs)
    n_vl = int(strata_counts["vacuum_loss"])
    for i in range(n_vl):
        specs.append({
            "k": k,
            "stratum": "vacuum_loss",
            "sub_stratum": "mid_transit_vac_loss",
            "row": wafer_fresh[i % len(wafer_fresh)],
        })
        k += 1

    # 5. safety_interrupts (750: 375 door-open Cat 1 + 375 closing-shutter incl. 100 synthetic band-crossing leg)
    n_si = int(strata_counts["safety_interrupts"])
    n_door = n_si // 2
    n_shut = n_si - n_door
    n_band = min(100, n_shut // 3) if band_row is not None else 0
    for i in range(n_door):
        specs.append({
            "k": k,
            "stratum": "safety_interrupts",
            "sub_stratum": "door_open_cat1",
            "row": fresh_rows[i % len(fresh_rows)],
        })
        k += 1
    for i in range(n_shut):
        if i < n_band and band_row is not None:
            specs.append({
                "k": k,
                "stratum": "safety_interrupts",
                "sub_stratum": "closing_shutter_band_crossing",
                "row": band_row,
            })
        else:
            specs.append({
                "k": k,
                "stratum": "safety_interrupts",
                "sub_stratum": "closing_shutter_nominal",
                "row": fresh_rows[(n_door + i) % len(fresh_rows)],
            })
        k += 1

    return specs


def _static_offsets(ev, station_units: list[str], xy_mm: np.ndarray, yaw_deg: np.ndarray, dev):
    import torch

    t = ev.tables_np
    n = len(yaw_deg)
    Sn = len(t.static_keys)
    T = torch.eye(4, dtype=torch.float64, device=dev).repeat(n, Sn, 1, 1)
    lo, hi = ev.static_lo.cpu().numpy(), ev.static_hi.cpu().numpy()
    yaw_rad = np.radians(yaw_deg)
    cy, sy = np.cos(yaw_rad), np.sin(yaw_rad)
    for u in station_units:
        ui = t.unit_names.index(u)
        idx = np.nonzero(t.static_unit_id == ui)[0]
        if not len(idx):
            continue
        c = (lo[idx].min(0) + hi[idx].max(0)) / 2.0
        M = np.tile(np.eye(4), (n, 1, 1))
        M[:, 0, 0], M[:, 0, 1], M[:, 1, 0], M[:, 1, 1] = cy, -sy, sy, cy
        M[:, :2, 3] = c[:2] - np.einsum("nij,j->ni", M[:, :2, :2], c[:2]) + xy_mm
        Mt = torch.as_tensor(M, dtype=torch.float64, device=dev)
        T[:, idx] = Mt[:, None]
    return T


def _build_torch_actor(np_actor: ExportedActorNumpy, device):
    """Build a standalone pure-Torch inference function directly from NumPy weights.npz (zero rsl_rl)."""
    import torch

    ws = [
        torch.as_tensor(np_actor.weights[f"w{i}"], dtype=torch.float32, device=device)
        for i in range(np_actor.num_layers)
    ]
    bs = [
        torch.as_tensor(np_actor.weights[f"b{i}"], dtype=torch.float32, device=device)
        for i in range(np_actor.num_layers)
    ]
    has_norm = np_actor.has_obs_norm and "obs_mean" in np_actor.weights
    mean = torch.as_tensor(np_actor.weights["obs_mean"], dtype=torch.float32, device=device) if has_norm else None
    inv_std = (
        torch.rsqrt(
            torch.clamp(torch.as_tensor(np_actor.weights["obs_var"], dtype=torch.float32, device=device), min=1e-8)
        )
        if has_norm
        else None
    )
    act_name = np_actor.activation

    @torch.no_grad()
    def _forward(obs: torch.Tensor) -> torch.Tensor:
        x = obs.float()
        if has_norm:
            x = (x - mean) * inv_std
        for idx in range(len(ws)):
            x = torch.nn.functional.linear(x, ws[idx], bs[idx])
            if idx < len(ws) - 1:
                if act_name == "elu":
                    x = torch.nn.functional.elu(x)
                elif act_name == "relu":
                    x = torch.nn.functional.relu(x)
                elif act_name == "tanh":
                    x = torch.tanh(x)
                elif act_name == "silu":
                    x = torch.nn.functional.silu(x)
                else:
                    raise ValueError(f"Unsupported activation {act_name!r}")
        return x

    return _forward


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument(
        "--model", default="arm_transit/gen4/v1", help="Registered model ID whose pure-NumPy export is tested."
    )
    ap.add_argument("--suite", choices=["canonical", "mc"], required=True)
    ap.add_argument("--fresh-store", type=Path, required=True, help="Fresh unseen held-out JSONL store (new seed).")
    ap.add_argument(
        "--canonical-store", type=Path, required=True, help="Stamped store with canonical recipe+stored legs."
    )
    ap.add_argument("--baseline", type=Path, default=None, help="TOPP-RA baseline JSON for paired control mode.")
    ap.add_argument("--out", type=Path, required=True, help="Output directory for chunk JSON files.")
    ap.add_argument("--seed", type=int, default=39266, help="Base PerEpisodeRNG seed.")
    ap.add_argument("--chunk-size", type=int, default=2000, help="Envs per GPU chunk (default 2000).")
    ap.add_argument(
        "--chunk", type=int, default=None, help="Optional single chunk index to run (default: all missing)."
    )
    ap.add_argument("--max-episodes", type=int, default=None, help="Optional cap for smoke testing.")
    args = ap.parse_args()

    repo_root = find_repo_root()
    want_hashes = current_twin_hashes(repo_root)
    check_jsonl_hashes([args.fresh_store, args.canonical_store], want_hashes)

    # Load pure-NumPy export bundle strictly from models/<id>/export (NO .pt, NO rsl_rl!)
    export_dir = model_dir(args.model, PKG) / "export"
    np_actor = ExportedActorNumpy(export_dir, want_hashes=want_hashes, repo_root=repo_root)

    fresh_all = load_store([args.fresh_store])
    fresh_rows = [r for r in fresh_all if r.get("kind") == "random"] or fresh_all
    can_all = load_store([args.canonical_store])
    canonical_rows = [r for r in can_all if r.get("kind") in ("recipe", "stored")]
    band_row = _load_band_crossing_row(args.canonical_store)

    specs = _build_episode_specs(
        suite=args.suite,
        fresh_rows=fresh_rows,
        canonical_rows=canonical_rows,
        band_row=band_row,
        seed=args.seed,
        strata_counts=DEFAULT_MC_STRATA,
    )
    if args.max_episodes is not None:
        specs = specs[: args.max_episodes]

    topp_legs: dict[str, tuple[list[float], list[float]]] | None = None
    if args.baseline is not None:
        raw_topp = json.loads(args.baseline.read_text(encoding="utf-8"))["legs"]
        topp_legs = {k: (v["t"], v["s"]) for k, v in raw_topp.items() if v.get("feasible")}

    args.out.mkdir(parents=True, exist_ok=True)
    n_total = len(specs)
    chunk_size = min(args.chunk_size, n_total)
    n_chunks = int(math.ceil(n_total / max(1, chunk_size)))
    chunk_indices = [args.chunk] if args.chunk is not None else list(range(n_chunks))
    todo_chunks = [ci for ci in chunk_indices if not (args.out / f"chunk_{ci:02d}.json").exists()]
    if not todo_chunks:
        print(json.dumps({"ok": True, "suite": args.suite, "skipped_all": True, "chunks": n_chunks}), flush=True)
        return

    from isaaclab.app import AppLauncher

    app = AppLauncher({"headless": True}).app
    try:
        import isaaclab.sim as sim_utils
        import torch
        from isaaclab.actuators import ImplicitActuatorCfg
        from isaaclab.assets import ArticulationCfg, AssetBaseCfg
        from isaaclab.scene import InteractiveScene, InteractiveSceneCfg
        from isaaclab.sim import SimulationCfg, SimulationContext
        from isaaclab.utils import configclass

        from mcore_isaac_rl.gpu.clearance import GpuClearanceEvaluator
        from mcore_isaac_rl.gpu.cmdp_core import CoreConfig
        from mcore_isaac_rl.gpu.transit_core import TransitConfig, TransitCore

        @configclass
        class _P6SceneCfg(InteractiveSceneCfg):
            robot: ArticulationCfg = ArticulationCfg(
                prim_path="{ENV_REGEX_NS}/Robot",
                spawn=sim_utils.UsdFileCfg(
                    usd_path=str(ARM_USD),
                    articulation_props=sim_utils.ArticulationRootPropertiesCfg(enabled_self_collisions=False),
                ),
                init_state=ArticulationCfg.InitialStateCfg(
                    joint_pos={j: v for j, v in zip(JOINTS, np.radians([0.0, -70.0, -35.0, 60.0, 0.0, 0.0]).tolist())}
                ),
                actuators={
                    "arm": ImplicitActuatorCfg(
                        joint_names_expr=["joint[1-6]"],
                        stiffness={j: k for j, k in zip(JOINTS, DEFAULT_KP_NM_RAD)},
                        damping={j: d for j, d in zip(JOINTS, DEFAULT_KD_NM_S_RAD)},
                    )
                },
            )
            light = AssetBaseCfg(prim_path="/World/light", spawn=sim_utils.DomeLightCfg(intensity=1500.0))

        sim_cfg = SimulationCfg(dt=PHYSICS_DT, render_interval=DECIMATION, device="cuda:0")
        sim = SimulationContext(sim_cfg)
        scene_cfg = _P6SceneCfg(num_envs=chunk_size, env_spacing=1.2, replicate_physics=True)
        scene = InteractiveScene(scene_cfg)
        sim.reset()
        dev = sim.device
        robot = scene["robot"]
        joint_ids, _ = robot.find_joints(list(JOINTS), preserve_order=True)
        fric0 = (
            robot.data.joint_friction_coeff[:, joint_ids].clone()
            if hasattr(robot.data, "joint_friction_coeff")
            else None
        )
        damp0 = robot.data.joint_damping[:, joint_ids].clone()

        rules = load_twin_rules()
        ev = GpuClearanceEvaluator(load_twin_pack(rules=rules), rules, device=str(dev))
        t_np = ev.tables_np
        stations_cfg = ev.rules.config.get("stations", {})
        station_units = [u for u in t_np.unit_names if stations_cfg.get(u, "ARM") not in ("ARM", "DECK", "ENC", "ELC")]

        def _absent_for(loc: dict) -> np.ndarray:
            a = np.zeros(len(t_np.unit_names), bool)
            for name, tu in ev.rules.config.get("tool_units", {}).items():
                if loc.get(name) != tu["at"] and tu["unit"] in t_np.unit_names:
                    a[t_np.unit_names.index(tu["unit"])] = True
            return a

        max_zone_extra = max(
            (TransitCore.slow_zone_extra_s(s["row"].get("zones")) for s in specs),
            default=0.0,
        )
        ep_s = 40.0 + float(math.ceil(max_zone_extra))
        steps_cap = int(round(ep_s * S.CONTROL_HZ))
        tcfg = TransitConfig(
            goal_tol_deg=0.5,
            goal_tol_mm=2.0,
            episode_steps=steps_cap,
            grade_native=True,
            residual=False,
            strict_corners=True,
            speed_floor=SPEED_FLOOR,
            gate_mode="off",
            shutter_guard=True,
        )
        core = TransitCore(ev, CoreConfig(num_envs=chunk_size, episode_steps=steps_cap), tcfg)
        core.dt = 1.0 / S.CONTROL_HZ
        core.act = type(core.act)(core.act.joint_speed_cap_rad_s, core.dt, core.act.filter_alpha)

        actor_fn = _build_torch_actor(np_actor, dev)
        dr = S.dr_ranges(repo_root)
        lim_tau = torch.as_tensor(EFFORT_LIMITS_NM, dtype=torch.float32, device=dev)
        ki_vec = torch.as_tensor(DEFAULT_KP_NM_RAD, dtype=torch.float32, device=dev) * KI_SETTLE_PER_S
        cap_int = 0.25 * lim_tau / ki_vec

        # Precompute combined extreme corner pool for tolerance_corners stratum
        corner_specs_n = max(1, sum(1 for s in specs if s["stratum"] == "tolerance_corners"))
        corners_all = generate_tolerance_corners(corner_specs_n, seed=args.seed + 777, ranges=dr)
        corner_idx_map = {
            s["k"]: ci for ci, s in enumerate(s for s in specs if s["stratum"] == "tolerance_corners")
        }

        f64 = dict(dtype=torch.float64, device=dev)
        env_ids_all = torch.arange(chunk_size, dtype=torch.long, device=dev)

        for ci in todo_chunks:
            lo_i = ci * chunk_size
            hi_i = min(n_total, lo_i + chunk_size)
            batch = specs[lo_i:hi_i]
            n_real = len(batch)
            # Pad partial final chunk by repeating last spec (discarded when saving)
            padded = batch + [batch[-1]] * (chunk_size - n_real)
            ks = [s["k"] for s in padded]
            rng = PerEpisodeRNG(args.seed, ks)

            # Sample per-episode DR & faults deterministically by episode index k
            mu = np.empty(chunk_size, dtype=np.float64)
            mass = np.empty(chunk_size, dtype=np.float64)
            off = np.empty((chunk_size, 2), dtype=np.float64)
            lat = np.empty(chunk_size, dtype=np.int64)
            noise = np.empty(chunk_size, dtype=np.float64)
            fr = np.empty(chunk_size, dtype=np.float64)
            dp = np.empty(chunk_size, dtype=np.float64)
            st_xy = np.empty((chunk_size, 2), dtype=np.float64)
            st_yaw = np.empty(chunk_size, dtype=np.float64)
            sg = np.empty((chunk_size, 6), dtype=np.float64)
            sm = np.empty((chunk_size, 6), dtype=np.float64)
            t_loss = np.full(chunk_size, math.inf, dtype=np.float64)
            t_door = np.full(chunk_size, math.inf, dtype=np.float64)
            t_shutter = np.full(chunk_size, math.inf, dtype=np.float64)

            # Base uniform DR draws via PerEpisodeRNG so every episode stays paired with control
            u_mu = rng.uniform(dr["mu_s"].lo, dr["mu_s"].hi, chunk_size)
            u_mass = rng.uniform(dr["wafer_mass_g"].lo, dr["wafer_mass_g"].hi, chunk_size) * 1e-3
            u_off = rng.uniform(dr["wafer_offset_mm"].lo, dr["wafer_offset_mm"].hi, (chunk_size, 2)) * 1e-3
            u_lat = rng.integers(int(dr["latency_steps"].lo), int(dr["latency_steps"].hi) + 1, chunk_size)
            u_fr = rng.uniform(dr["joint_friction_scale"].lo, dr["joint_friction_scale"].hi, chunk_size)
            u_dp = rng.uniform(dr["joint_damping_scale"].lo, dr["joint_damping_scale"].hi, chunk_size)
            u_xy = rng.uniform(dr["station_xy_mm"].lo, dr["station_xy_mm"].hi, (chunk_size, 2))
            u_yaw = rng.uniform(dr["station_yaw_deg"].lo, dr["station_yaw_deg"].hi, chunk_size)
            u_ffm = rng.uniform(dr["ff_model_scale"].lo, dr["ff_model_scale"].hi, (chunk_size, 6))
            u_ffp = rng.uniform(dr["ff_payload_scale"].lo, dr["ff_payload_scale"].hi, (chunk_size, 1))
            u_ffg = u_ffm * u_ffp
            u_fault_u = rng.uniform(0.05, 0.95, chunk_size)
            u_int_u = rng.uniform(0.15, 0.65, chunk_size)

            for i, sp in enumerate(padded):
                st = sp["stratum"]
                sub = sp["sub_stratum"]
                r = sp["row"]
                ref_s = max(0.5, float(r.get("ref_s") or 2.0))
                if st == "canonical":
                    # Nominal canonical physics (exact comparison against classic SW-ORC & TOPP-RA)
                    mu[i] = 0.25
                    mass[i] = 9.6e-3
                    off[i] = 0.0
                    lat[i] = 0
                    noise[i] = 0.0
                    fr[i] = 1.0
                    dp[i] = 1.0
                    st_xy[i] = 0.0
                    st_yaw[i] = 0.0
                    sg[i] = 1.0
                    sm[i] = 1.0
                elif st == "tolerance_corners":
                    cidx = corner_idx_map[sp["k"]]
                    mu[i] = float(corners_all["mu_s"][cidx])
                    mass[i] = float(corners_all["wafer_mass_g"][cidx]) * 1e-3
                    off[i] = corners_all["wafer_offset_mm"][cidx] * 1e-3
                    lat[i] = int(corners_all["latency_steps"][cidx])
                    noise[i] = math.radians(float(corners_all["q_noise_deg"][cidx]))
                    fr[i] = float(corners_all["joint_friction_scale"][cidx])
                    dp[i] = float(corners_all["joint_damping_scale"][cidx])
                    st_xy[i] = corners_all["station_xy_mm"][cidx]
                    st_yaw[i] = float(corners_all["station_yaw_deg"][cidx])
                    sm[i] = corners_all["ff_model_scale"][cidx]
                    sg[i] = sm[i] * float(corners_all["ff_payload_scale"][cidx])
                else:
                    mu[i] = 0.12 if st == "low_friction" else float(u_mu[i])
                    mass[i] = float(u_mass[i])
                    off[i] = u_off[i]
                    lat[i] = int(u_lat[i])
                    noise[i] = math.radians(dr["q_noise_deg"].hi)
                    fr[i] = float(u_fr[i])
                    dp[i] = float(u_dp[i])
                    st_xy[i] = u_xy[i]
                    st_yaw[i] = float(u_yaw[i])
                    sg[i] = u_ffg[i]
                    sm[i] = u_ffm[i]
                    if st == "vacuum_loss":
                        t_loss[i] = float(u_fault_u[i]) * ref_s
                    elif sub == "door_open_cat1":
                        t_door[i] = round(max(0.30, float(u_int_u[i]) * ref_s) * S.CONTROL_HZ) / S.CONTROL_HZ
                    elif sub == "closing_shutter_band_crossing":
                        # Trigger closing early (0.15..0.35 s) BEFORE arm enters WET-EXH band
                        t_shutter[i] = round((0.15 + 0.20 * float(u_int_u[i])) * S.CONTROL_HZ) / S.CONTROL_HZ
                    elif sub == "closing_shutter_nominal":
                        t_shutter[i] = round(max(0.20, float(u_int_u[i]) * ref_s) * S.CONTROL_HZ) / S.CONTROL_HZ

            # Build tensors for reset_transit
            q0_l, q1_l, ref_np = [], [], np.empty((chunk_size, K_REF, 6), dtype=np.float64)
            tool_l, wafer_l, lids_l, own_np, absent_l, ref_s_l, zones_l = (
                [], [], [], np.zeros((chunk_size, len(t_np.station_names)), dtype=bool), [], [], [],
            )
            scheds_l = []
            for i, sp in enumerate(padded):
                r = sp["row"]
                arr = np.radians(np.asarray(r["ref"], dtype=np.float64))
                q0_l.append(arr[0])
                q1_l.append(arr[-1])
                ref_np[i, : len(arr)] = arr
                ref_np[i, len(arr) :] = arr[-1]
                ti = tool_index(r["tool"])
                tool_l.append(ti)
                wafer_l.append(bool(r["wafer"]) and ti == 0)
                arts = dict(r.get("arts") or {})
                if sp["sub_stratum"].startswith("closing_shutter"):
                    arts["WET-EXH.shutter"] = 1.0  # start open so mid-transit closing event is active
                lids_l.append([float(arts.get(k_lid, 0.0)) for k_lid in LIDS])
                for s_name in r.get("own") or ():
                    if s_name in t_np.station_names:
                        own_np[i, t_np.station_names.index(s_name)] = True
                absent_l.append(_absent_for(r["loc"]))
                ref_s_l.append(float(r.get("ref_s") or 2.0))
                zones_l.append(episode_zones(r, True, 0.0, 0.0))
                if topp_legs is not None:
                    scheds_l.append(topp_legs.get(f"{r['id']}:fwd"))
                else:
                    scheds_l.append(None)

            q0 = torch.as_tensor(np.asarray(q0_l), **f64)
            q1 = torch.as_tensor(np.asarray(q1_l), **f64)
            ref_t = torch.as_tensor(ref_np, **f64)
            tool_t = torch.as_tensor(tool_l, dtype=torch.long, device=dev)
            wafer_t = torch.as_tensor(wafer_l, dtype=torch.bool, device=dev)
            lids_t = torch.as_tensor(lids_l, **f64)
            own_t = torch.as_tensor(own_np, dtype=torch.bool, device=dev)
            absent_t = torch.as_tensor(np.stack(absent_l), dtype=torch.bool, device=dev)
            vac_t = torch.ones(chunk_size, dtype=torch.bool, device=dev)
            dr_vec = torch.as_tensor(
                np.stack([mu, mass / 9.6e-3, lat / 2.0, fr, dp, np.ones(chunk_size)], 1), **f64
            )

            core.static_xf = _static_offsets(ev, station_units, st_xy, st_yaw, dev)
            ff_scale_g = torch.as_tensor(sg, dtype=torch.float32, device=dev)
            ff_scale_m = torch.as_tensor(sm, dtype=torch.float32, device=dev)

            robot.write_joint_state_to_sim(
                q0.float(), torch.zeros_like(q0).float(), joint_ids=joint_ids, env_ids=env_ids_all
            )
            robot.set_joint_position_target(q0.float(), joint_ids=joint_ids, env_ids=env_ids_all)
            robot.write_joint_damping_to_sim(
                damp0 * torch.as_tensor(dp, dtype=torch.float32, device=dev)[:, None],
                joint_ids=joint_ids,
                env_ids=env_ids_all,
            )
            if fric0 is not None:
                robot.write_joint_friction_coefficient_to_sim(
                    fric0 * torch.as_tensor(fr, dtype=torch.float32, device=dev)[:, None],
                    joint_ids=joint_ids,
                    env_ids=env_ids_all,
                )

            core.reset_transit(
                env_ids_all,
                q0,
                q1,
                tool_t,
                wafer_t,
                lids_t,
                own_t,
                absent_t,
                torch.as_tensor(mu, **f64),
                vac_t,
                torch.as_tensor(mass, **f64),
                torch.as_tensor(lat, dtype=torch.long, device=dev),
                torch.as_tensor(t_loss, **f64),
                torch.as_tensor(off, **f64),
                torch.as_tensor(noise, **f64),
                dr_vec,
                ref_t,
                torch.as_tensor(ref_s_l, **f64),
                None,
            )
            core.set_zones(env_ids_all, zones_l)
            core.set_interrupts(
                env_ids_all,
                t_door=torch.as_tensor(t_door, **f64),
                t_shutter=torch.as_tensor(t_shutter, **f64),
                shutter_close_s=0.5,
            )
            core.set_schedule(env_ids_all, scheds_l)

            # Drive mode (c) state
            q_prev = q0.float().clone()
            t_prev = q0.float().clone()
            v_prev = torch.zeros_like(q_prev)
            int_err = torch.zeros_like(q_prev)
            gcorr = torch.zeros_like(q_prev)

            # Per-episode trajectory buffers (20 Hz for 100%, 240 Hz kept conditionally at close)
            q0_deg = np.degrees(np.asarray(q0_l))
            traj_20hz: list[list[list[float]]] = [[q0_deg[i].round(4).tolist()] for i in range(n_real)]
            traj_240hz: list[list[list[float]]] = [[q0_deg[i].round(4).tolist()] for i in range(n_real)]
            shutter_20hz: list[list[float]] = [[float(lids_l[i][3])] for i in range(n_real)]

            done = torch.zeros(chunk_size, dtype=torch.bool, device=dev)
            if n_real < chunk_size:
                done[n_real:] = True  # padded slots never need work

            obs = core.observations(core.prev)["policy"]
            sub_q_buf = torch.empty((DECIMATION, n_real, 6), dtype=torch.float32, device=dev)
            t0_chunk = time.time()
            step_n = 0

            with torch.no_grad():
                while not bool(done.all()) and step_n < steps_cap + 20:
                    active = ~done
                    if topp_legs is not None:
                        act = torch.ones(chunk_size, 1, dtype=torch.float32, device=dev)
                    else:
                        act = actor_fn(obs)

                    q_prev.copy_(core.q_cmd.float())
                    tgt = core.command(act).float()

                    # 12 PhysX substeps (240 Hz) with Drive Mode (c)
                    for sub_k in range(1, DECIMATION + 1):
                        frac = sub_k / DECIMATION
                        chord = q_prev + (tgt - q_prev) * frac
                        s_k = core.s_prev + (core.s - core.s_prev) * frac
                        off_k = core.off_prev + (core.off - core.off_prev) * frac
                        on_path = (core.ref_at(s_k) + off_k).float()
                        sub_tgt = torch.where(core.path_ramp[:, None], on_path, chord)
                        vel = (sub_tgt - t_prev) / PHYSICS_DT

                        robot.set_joint_position_target(sub_tgt, joint_ids=joint_ids)
                        robot.set_joint_velocity_target(vel, joint_ids=joint_ids)
                        view = robot.root_physx_view
                        g_ff = view.get_gravity_compensation_forces()[:, joint_ids] * ff_scale_g
                        cor_ff = view.get_coriolis_and_centrifugal_compensation_forces()[:, joint_ids] * ff_scale_m
                        tau = g_ff * (1.0 + gcorr) + cor_ff
                        acc = (vel - v_prev) / PHYSICS_DT
                        M = view.get_generalized_mass_matrices()[:, joint_ids][:, :, joint_ids]
                        tau = tau + torch.einsum("eij,ej->ei", M, acc) * ff_scale_m
                        t_prev.copy_(sub_tgt)
                        v_prev.copy_(vel)

                        err = sub_tgt - robot.data.joint_pos[:, joint_ids]
                        raw_i = int_err + err * PHYSICS_DT
                        int_err = torch.maximum(torch.minimum(raw_i, cap_int), -cap_int)
                        int_err = int_err * (1.0 - DRIVE_C_LEAK_PER_S * PHYSICS_DT)
                        rest = vel.abs().amax(1, keepdim=True) < SETTLE_V_RAD_S
                        big = g_ff.abs() > 0.5
                        g_den = torch.where(big, g_ff, torch.ones_like(g_ff))
                        obs_g = torch.where(big & rest, ki_vec * int_err / g_den, torch.zeros_like(g_ff))
                        gcorr = torch.clamp(gcorr + obs_g * (PHYSICS_DT / DRIVE_C_GCORR_TAU_S), -0.5, 0.5)
                        tau = torch.maximum(torch.minimum(tau + ki_vec * int_err, lim_tau), -lim_tau)
                        robot.set_joint_effort_target(tau, joint_ids=joint_ids)

                        scene.write_data_to_sim()
                        sim.step(render=False)
                        scene.update(dt=PHYSICS_DT)
                        sub_q_buf[sub_k - 1].copy_(robot.data.joint_pos[:n_real, joint_ids])

                    q_now = robot.data.joint_pos[:, joint_ids]
                    out = core.update_eval_only(q_now, active_mask=active)
                    obs = out["obs"]

                    act_ids = active[:n_real].nonzero(as_tuple=True)[0].tolist()
                    if act_ids:
                        q_block = np.degrees(sub_q_buf.cpu().numpy()).round(4)  # [12, n_real, 6]
                        sh_step = core.lids[:n_real, 3].cpu().numpy().round(4)
                        for ei in act_ids:
                            traj_20hz[ei].append(q_block[-1, ei].tolist())
                            traj_240hz[ei].extend(q_block[:, ei].tolist())
                            shutter_20hz[ei].append(float(sh_step[ei]))

                    done = done | out["done"]
                    step_n += 1
                    if step_n == 1 or step_n % 50 == 0:
                        n_act = int((~done[:n_real]).sum().item())
                        print(
                            f"  chunk {ci}/{n_chunks - 1} step {step_n}/{steps_cap} "
                            f"active={n_act}/{n_real} wall={time.time() - t0_chunk:.1f}s",
                            flush=True,
                        )

            wall_s = round(time.time() - t0_chunk, 2)
            ep_out = {k_e: v[:n_real].detach().cpu().numpy() for k_e, v in core.ep.items()}

            # Save records: 20 Hz for 100%; 240 Hz for Canonical, <1.0 mm GPU margin, any GPU flag/fault anomaly,
            # plus 4 sample stress episodes per chunk (for worst-case GIF selection)
            records = []
            for i in range(n_real):
                sp = batch[i]
                r = sp["row"]
                mc_clear = float(ep_out["min_clear"][i])
                gpu_viol = float(ep_out["violation"][i]) > 0.0
                gpu_red = float(ep_out["red"][i]) > 0.0
                gpu_drop = float(ep_out["drop"][i]) > 0.0
                gpu_breach = float(ep_out["interlock_breach"][i]) > 0.0
                gpu_ok = float(ep_out["success"][i]) > 0.0
                is_interrupt = sp["stratum"] == "safety_interrupts"
                is_vac = sp["stratum"] == "vacuum_loss"
                keep_240 = (
                    args.suite == "canonical"
                    or mc_clear < GPU_RESOLVED_MM
                    or gpu_viol
                    or gpu_red
                    or gpu_drop
                    or gpu_breach
                    or (not gpu_ok and not is_interrupt and not is_vac)
                    or (sp["sub_stratum"] == "closing_shutter_band_crossing" and i < 10)
                    or (sp["sub_stratum"] == "door_open_cat1" and i < 10)
                )
                arts = dict(r.get("arts") or {})
                if sp["sub_stratum"].startswith("closing_shutter"):
                    arts["WET-EXH.shutter"] = 1.0
                rec = {
                    "k": int(sp["k"]),
                    "stratum": sp["stratum"],
                    "sub_stratum": sp["sub_stratum"],
                    "pair": r["id"],
                    "source": f"{r['id']}:fwd",
                    "recipe": r.get("recipe"),
                    "kind": r.get("kind"),
                    "tool": r["tool"],
                    "wafer": bool(r["wafer"]) and r["tool"] == "fork",
                    "loc": r["loc"],
                    "own": list(r.get("own") or ()),
                    "arts": arts,
                    "q0": [float(v) for v in r["ref"][0]],
                    "q1": [float(v) for v in r["ref"][-1]],
                    "ref_s": float(r.get("ref_s") or 0.0),
                    "mu_s": float(mu[i]),
                    "wafer_mass_kg": float(mass[i]),
                    "vacuum": True,
                    "t_loss": None if not math.isfinite(t_loss[i]) else round(float(t_loss[i]), 4),
                    "t_door": None if not math.isfinite(t_door[i]) else round(float(t_door[i]), 4),
                    "t_shutter": None if not math.isfinite(t_shutter[i]) else round(float(t_shutter[i]), 4),
                    "dt_20hz": float(core.dt),
                    "dt_240hz": float(PHYSICS_DT),
                    "traj_20hz": traj_20hz[i],
                    "shutter_20hz": shutter_20hz[i] if sp["sub_stratum"].startswith("closing_shutter") else None,
                    "traj_240hz": traj_240hz[i] if keep_240 else None,
                    "gpu": {
                        "steps": int(ep_out["steps"][i]),
                        "min_clear_mm": round(mc_clear, 4) if math.isfinite(mc_clear) else 999.0,
                        "violation": gpu_viol,
                        "red": gpu_red,
                        "drop": gpu_drop,
                        "slip_fail": float(ep_out["slip_fail"][i]) > 0.0,
                        "wafer_lost_off_fork": float(ep_out["wafer_off"][i]) > 0.0,
                        "max_slip_mm": round(float(ep_out["max_slip"][i]), 4),
                        "max_tilt_deg": round(float(ep_out["max_tilt"][i]), 3),
                        "safe_stop": float(ep_out["safe_stop"][i]) > 0.0,
                        "door_event": float(ep_out["door_event"][i]) > 0.0,
                        "door_stopped": float(ep_out["door_stopped"][i]) > 0.0,
                        "shutter_event": float(ep_out["shutter_event"][i]) > 0.0,
                        "shutter_stopped": float(ep_out["shutter_stopped"][i]) > 0.0,
                        "interlock_breach": gpu_breach,
                        "success": gpu_ok,
                        "tilt_at_loss": round(float(ep_out["tilt_at_loss"][i]), 3),
                        "tilt_rate_at_loss": round(float(ep_out["tilt_rate_at_loss"][i]), 3),
                    },
                }
                records.append(rec)

            chunk_meta = {
                "plane_item": "MCORE-268",
                "suite": args.suite,
                "mode": "control_topp_ra" if topp_legs is not None else "policy_numpy_export",
                "model_id": args.model,
                "export_weights_sha256": np_actor.manifest["weights_sha256"],
                "geometry": want_hashes["geometry"],
                "plan_rules": want_hashes["plan_rules"],
                "seed": args.seed,
                "chunk": ci,
                "episodes": n_real,
                "kept_240hz": sum(1 for rec in records if rec["traj_240hz"] is not None),
                "wall_s": wall_s,
            }
            out_path = args.out / f"chunk_{ci:02d}.json"
            out_path.write_text(json.dumps({"meta": chunk_meta, "episodes": records}), encoding="utf-8")
            print(json.dumps(chunk_meta), flush=True)
    except Exception:  # noqa: BLE001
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
