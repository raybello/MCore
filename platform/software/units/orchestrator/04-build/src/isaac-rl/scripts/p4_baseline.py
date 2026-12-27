#!/usr/bin/env python3
"""Classic time-optimal timing baseline (TOPP-RA) on held-out references, the same limits as the policy (MCORE-266).

Plane: [MCORE-266](https://plane.raybello.com/voltpak/browse/MCORE-266/) (SW-ORC)

Owner decision 2026-12-20: from Gen 3 the policy outputs only the timing along the planned, twin-checked reference;
Gen 4 must be at least as fast as this baseline on the same held-out legs. For every reference of a held-out store
(each leg forward from its start, as the gate evaluates it), on a grid of at most ``--grid-deg`` of Chebyshev arc with
every waypoint on it, the limits are rows linear in s'' and s'^2 (``mcore_isaac_rl.topp``):

* **joint speed:** the drive's joint speed cap (SW-ORC ``JOINT_SPEED_DEG_S``, 60 deg/s; |q'|_inf = 1 on the
  Chebyshev arc);
* **joint acceleration:** the drive's path acceleration limit (``TransitConfig.path_decel_rad_s2``, 2 rad/s^2); the
  path is a joint-space polyline, q'' = 0 inside a segment;
* **corners:** the joint velocity jump at a waypoint, speed x |u_out - u_in|_inf <= ``corner_dv_rad_s`` (0.10 rad/s);
* **TCP speed:** 0.95 x the twin's TCP speed cap (as the policy's step scaling);
* **joint torques:** |M(q) q' s'' + c(q, q') s'^2 + g(q)| <= tau_max / ``--tau-margin`` (B601-DM URDF effort limits
  [27, 27, 27, 7, 7, 7] N m; M, c and g from PhysX at every grid point, the model the drive's feedforward uses; the
  margin 1.15 covers the Gen 3 / 4 feedforward model error and payload DR);
* **wafer (legs with a wafer):** no slip on the paddle, the specific force at the wafer centre within the friction cone
  of the smallest DR friction coefficient (mu_s 0.12) with the vacuum pull-down force at the largest wafer mass (an
  inscribed 8-gon of the cone); the paddle tilt bound (30 deg) is geometric and holds on the reference already.

Writes ``{source: {"t": [...], "s": [...], "duration_s": ...}}`` with the TOPP-RA time per leg; ``p4_eval.py
--baseline`` plays it back in PhysX (the same drive, offsets zero) and the native twin with the interval proof grades
the executed path, as for the policy.

    C:\\venvs\\mcore-isaac\\Scripts\\python.exe scripts\\p4_baseline.py --gen 3 --store <heldout.jsonl> --out <json>
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sys
import time
from pathlib import Path

import numpy as np

# slow zones (= TransitCore.ZONE_*, tests/test_slow_zones.py): TCP and joint speed caps inside, lead-in rest at entry
ZONE_TCP = 0.1
ZONE_JOINT_CAP = 0.12
ZONE_LEAD_IN = 1.0

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))

H_FD = 1.0e-3          # rad: finite-difference step of the FK derivatives along a segment


def grid_of(ref_rad: np.ndarray, max_ds: float, extra_s=()) -> tuple[list[tuple[float, np.ndarray, int, int]],
                                                                        np.ndarray]:
    """Grid points (s, q, segment in, segment out) along a joint polyline, every waypoint included, plus a point at
    every arc position in ``extra_s`` (the slow-zone boundaries)."""
    seg = np.diff(ref_rad, axis=0)
    ln = np.abs(seg).max(1)
    keep = ln > 1e-9
    seg, ln = seg[keep], ln[keep]
    wps = [ref_rad[0]]
    for k in range(len(seg)):
        wps.append(wps[-1] + seg[k])
    out, s = [], 0.0
    for k in range(len(seg)):
        n = max(1, int(math.ceil(ln[k] / max_ds)))
        for j in range(n):
            a = j / n
            out.append((s + a * ln[k], wps[k] + a * seg[k], k - 1 if j == 0 else k, k))
        s += ln[k]
    out.append((s, wps[-1], len(seg) - 1, -1))
    starts = np.concatenate([[0.0], np.cumsum(ln)])
    for z in extra_s:
        if not 0.0 < z < s or any(abs(z - g[0]) < 1e-9 for g in out):
            continue
        k = int(min(np.searchsorted(starts, z, side="right") - 1, len(seg) - 1))
        out.append((float(z), wps[k] + (z - starts[k]) * seg[k] / ln[k], k, k))
    out.sort(key=lambda g: g[0])
    return out, seg / ln[:, None]


def insert_zone_lead_in(
    t_arr: list[float],
    s_arr: list[float],
    sd_arr: list[float],
    zones: list[list[float]],
    lead_in_s: float = ZONE_LEAD_IN,
) -> tuple[list[float], list[float], list[float]]:
    """Insert ``lead_in_s`` rest at every slow-zone entry, including ``z0 <= 1e-9`` (departure from rest at ``s = 0``).

    Matches ``TransitCore.set_zones`` and ``mcore_orc.cell.Cell.move_transit`` so the TOPP-RA control includes the
    exact same conditional 1.0 s settle dwell on slow-zone departures (and 0 s on non-zoned legs).
    """
    t_out, s_out, sd_out = list(t_arr), list(s_arr), list(sd_arr)
    for z0, _z1 in sorted(zones, reverse=True):
        i = int(np.argmin(np.abs(np.asarray(s_out) - float(z0))))
        t_out = t_out[: i + 1] + [t_out[i] + lead_in_s] + [x + lead_in_s for x in t_out[i + 1:]]
        s_out = s_out[: i + 1] + [s_out[i]] + s_out[i + 1:]
        sd_out = sd_out[: i + 1] + [0.0] + sd_out[i + 1:]
    return t_out, s_out, sd_out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--gen", type=int, required=True)
    ap.add_argument("--store", type=Path, nargs="+", required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--grid-deg", type=float, default=0.5)
    ap.add_argument("--tau-margin", type=float, default=1.15)
    ap.add_argument("--probe-envs", type=int, default=512)
    a = ap.parse_args()
    from isaaclab.app import AppLauncher

    AppLauncher({"headless": True})   # the Kit app; closed by os._exit below
    try:
        import torch

        from mcore_isaac_rl import p4_spec as S
        from mcore_isaac_rl import topp
        from mcore_isaac_rl.actuator_spec import EFFORT_LIMITS_NM
        from mcore_isaac_rl.gpu.clearance import Scene
        from mcore_isaac_rl.gpu.transit_core import TransitConfig
        from mcore_isaac_rl.rl.tasks import tool_index
        from mcore_isaac_rl.rl.transit_env import MCoreArmTransitEnv, make_cfg
        from mcore_isaac_rl.wafer_physics import VacuumSpec

        rows = [json.loads(x) for p in a.store for x in p.read_text().splitlines() if x.strip()]
        rows = [r for r in rows if r["status"] == "ok"]
        cfg = make_cfg(a.gen, a.probe_envs, seed=9266, record=False, store=a.store, split="heldout")
        env = MCoreArmTransitEnv(cfg)
        dev = env.device
        robot, ids = env.robot, env._ids
        core, ev = env.core, env.ev
        tc = TransitConfig()
        v_cap = float(core.act.joint_speed_cap_rad_s)
        a_cap = float(tc.path_decel_rad_s2)
        dv_corner = float(tc.corner_dv_rad_s)
        v_tcp = 0.95 * float(core.safety.tcp_speed_cap_mm_s.value) * 1e-3
        tau_max = np.asarray(EFFORT_LIMITS_NM, float) / a.tau_margin
        dr = S.dr_ranges()
        mu = float(dr["mu_s"].lo)
        f_vac_m = VacuumSpec().max_hold_force_n / (dr["wafer_mass_g"].hi * 1e-3)
        gvec = np.array([0.0, 0.0, -9.81])
        E = env.num_envs
        env_ids = torch.arange(E, device=dev)

        def probe(Q: np.ndarray, V: np.ndarray):
            """M [n,6,6], c(q, v) [n,6], g [n,6] from PhysX at joint states (Q, V) [rad, rad/s]."""
            Ms, cs, gs = [], [], []
            for i in range(0, len(Q), E):
                q = torch.as_tensor(Q[i:i + E], dtype=torch.float32, device=dev)
                v = torch.as_tensor(V[i:i + E], dtype=torch.float32, device=dev)
                n = q.shape[0]
                if n < E:
                    q = torch.cat([q, q[-1:].expand(E - n, -1)])
                    v = torch.cat([v, v[-1:].expand(E - n, -1)])
                robot.write_joint_state_to_sim(q, v, joint_ids=ids, env_ids=env_ids)
                env.sim.forward()
                view = robot.root_physx_view
                gs.append(view.get_gravity_compensation_forces()[:n][:, ids].double().cpu().numpy())
                cs.append(view.get_coriolis_and_centrifugal_compensation_forces()[:n][:, ids].double().cpu().numpy())
                Ms.append(view.get_generalized_mass_matrices()[:n][:, ids][:, :, ids].double().cpu().numpy())
            return np.concatenate(Ms), np.concatenate(cs), np.concatenate(gs)

        def fk(Q: np.ndarray, tool: str, wafer: bool):
            """Paddle origin [m] and rotation, TCP [m] (deck frame offsets cancel in derivatives)."""
            n = len(Q)
            t_ = ev.tables_np
            sc = Scene(torch.as_tensor(np.degrees(Q), dtype=torch.float64, device=dev),
                       torch.full((n,), tool_index(tool), dtype=torch.long, device=dev),
                       torch.full((n,), bool(wafer), dtype=torch.bool, device=dev),
                       torch.zeros(n, len(t_.station_names), dtype=torch.bool, device=dev),
                       torch.zeros(n, max(1, len(t_.art_names)), dtype=torch.float64, device=dev),
                       torch.zeros(n, len(t_.unit_names), dtype=torch.bool, device=dev))
            F = ev.frames(sc)
            P = F["paddle"].double().cpu().numpy()
            return P[:, :3, 3] * 1e-3, P[:, :3, :3], F["_tcp"].double().cpu().numpy()

        # probe check: Coriolis is quadratic in the velocity
        q_t = np.radians(np.array([[10.0, -60.0, 70.0, 20.0, 40.0, 10.0]]))
        v_t = np.array([[0.3, -0.2, 0.5, 0.1, -0.4, 0.2]])
        _, c1, g1 = probe(q_t, v_t)
        _, c2, _ = probe(q_t, 2.0 * v_t)
        quad_err = float(np.abs(c2 - 4.0 * c1).max() / max(1e-9, np.abs(4.0 * c1).max()))
        out, t0 = {}, time.time()
        for n_done, r in enumerate(rows):
            if n_done % 25 == 0:
                print(f"leg {n_done}/{len(rows)} {time.time() - t0:.0f} s", flush=True)
            ref = np.radians(np.asarray(r["ref"], float))
            zones = r.get("zones") or []   # slow zones (bench/ref_zones.py; SW-ORC Q18), as TransitCore runs them
            grid, U = grid_of(ref, math.radians(a.grid_deg), [z for ab in zones for z in ab])
            wafer = bool(r["wafer"]) and r["tool"] == "fork"
            tool = r["tool"] if r["tool"] not in (None, "none") else "none"
            # probe at every grid point with each adjacent segment's direction as the unit path velocity
            Q, V, owner = [], [], []
            for gi, (_s, q, kin, kout) in enumerate(grid):
                for k in {kin, kout} - {-1}:
                    Q.append(q)
                    V.append(U[k])
                    owner.append((gi, k))
            Q, V = np.asarray(Q), np.asarray(V)
            M, c, g = probe(Q, V)
            p0, R0, tcp0 = fk(Q, tool, wafer)
            pp, _, tcpp = fk(Q + H_FD * V, tool, wafer)
            pm, _, tcpm = fk(Q - H_FD * V, tool, wafer)
            p_d = (pp - pm) / (2 * H_FD)
            p_dd = (pp - 2 * p0 + pm) / (H_FD * H_FD)
            tcp_d = np.linalg.norm((tcpp - tcpm) / (2 * H_FD), axis=1)
            rws = [[] for _ in grid]
            for j, (gi, k) in enumerate(owner):
                parts = [topp.rows_box_speed(v_cap, V[j]), topp.rows_accel(a_cap, V[j], np.zeros(6)),
                         topp.rows_torque(M[j] @ V[j], c[j], g[j], tau_max)]
                if tcp_d[j] > 1e-9:
                    parts.append(topp.rows_speed_cap((v_tcp / tcp_d[j]) ** 2))
                if wafer:
                    parts.append(topp.rows_friction(R0[j], p_d[j], p_dd[j], gvec, mu, f_vac_m))
                rws[gi].append(topp.stack(*parts))
            for gi, (sg_i, _q, _kin, _kout) in enumerate(grid):   # slow zones: the cap inside, a stop at a due entry
                for z0, z1 in zones:
                    if z0 - 1e-9 <= sg_i <= z1 + 1e-9:
                        js = [j for j, (g_, _k) in enumerate(owner) if g_ == gi]
                        td = max((tcp_d[j] for j in js), default=0.0)
                        cap = ZONE_JOINT_CAP ** 2 if td <= 1e-9 else min(ZONE_JOINT_CAP ** 2, (ZONE_TCP / td) ** 2)
                        rws[gi].append(topp.rows_speed_cap(cap))
                    if z0 > 1e-9 and abs(sg_i - z0) < 1e-9:
                        rws[gi].append(topp.rows_speed_cap(0.0))
            for gi, (_s, _q, kin, kout) in enumerate(grid):
                if kin >= 0 and kout >= 0 and kin != kout:
                    kink = float(np.abs(U[kout] - U[kin]).max())
                    if kink > 1e-9:
                        rws[gi].append(topp.rows_speed_cap((dv_corner / kink) ** 2))
            rows_i = [topp.stack(*x) for x in rws]
            sg = np.array([x[0] for x in grid])
            res = topp.solve(sg, rows_i)
            t_arr, s_arr, sd_arr = insert_zone_lead_in(
                list(res.t), list(res.s), list(np.sqrt(np.maximum(res.x, 0.0))), zones, ZONE_LEAD_IN,
            )
            res_t, res_s = np.asarray(t_arr), np.asarray(s_arr)
            # binding limit per grid point (which row is active at the solution), for the plots
            out[f"{r['id']}:fwd"] = {"t": np.round(res_t, 5).tolist(), "s": np.round(res_s, 6).tolist(),
                                     "sd": np.round(np.asarray(sd_arr), 5).tolist(),
                                     "duration_s": round(float(res_t[-1]), 4), "feasible": res.feasible,
                                     "zones": zones,
                                     "wafer": wafer, "tool": tool, "arc_rad": round(float(sg[-1]), 5),
                                     "ref_s": r.get("ref_s")}
        meta = {"plane_item": "MCORE-266", "gen": a.gen, "legs": len(out), "grid_deg": a.grid_deg,
                "limits": {"joint_speed_rad_s": v_cap, "path_accel_rad_s2": a_cap, "corner_dv_rad_s": dv_corner,
                           "tcp_speed_m_s": v_tcp, "tau_max_nm": tau_max.round(3).tolist(),
                           "tau_margin": a.tau_margin, "mu_s": mu, "f_vac_per_kg": round(f_vac_m, 2),
                           "friction_polygon": 8},
                "probe_coriolis_quadratic_rel_err": round(quad_err, 6), "wall_s": round(time.time() - t0, 1),
                "method": "TOPP-RA (Pham & Pham 2018), mcore_isaac_rl.topp; M, c, g from PhysX"}
        a.out.parent.mkdir(parents=True, exist_ok=True)
        a.out.write_text(json.dumps({"meta": meta, "legs": out}))
        d = np.array([v["duration_s"] for v in out.values() if v["feasible"]])
        print(json.dumps(meta | {"feasible": int(sum(v["feasible"] for v in out.values())),
                                 "duration_mean_s": round(float(d.mean()), 3) if len(d) else None}, indent=1),
              flush=True)
        env.close()
    finally:
        sys.stdout.flush()
        os._exit(0)   # Kit's app.close() hung after the output was written (2 of 2 runs); nothing is left to save


if __name__ == "__main__":
    main()
