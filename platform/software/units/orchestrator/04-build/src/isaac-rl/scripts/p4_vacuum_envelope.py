#!/usr/bin/env python3
"""Vacuum-loss physics envelope (MCORE-266 / MCORE-268, owner decision Q17 2026-12-21): wafer slip and
wafer loss off the fork after a vacuum loss against paddle tilt and tilt rate at loss, for mu_s from 0.12 to 0.35.

Plane: [MCORE-268](https://plane.raybello.com/voltpak/browse/MCORE-268/) (SW-ORC)

Model (the CMDP wafer model of ``gpu/transit_core.py`` / Phase 2: Coulomb friction with mu_d = mu_s, vacuum force
gone, the wafer slides on the pads when the tangential load exceeds mu x the normal load):

* At t = 0 the vacuum drops with the paddle at tilt theta_0 [deg] and tilting along the fixed reference path at
  omega_0 [deg/s] (positive = away from level). For the detection latency ``VACUUM_DETECT_S`` (50 ms, ARM-WEE-R03)
  the motion continues unchanged.
* Then the **on-path speed-only safe stop** (owner decision Q17, 2026-12-21; Gen 3/4 controller contract) decelerates
  to rest along the fixed reference path without off-path levelling: path deceleration ``PATH_DECEL_RAD_S2``
  (2.0 rad/s^2 = 114.59 deg/s^2) drives omega -> 0, and the arm holds stationary at the stopping tilt theta_stop for
  ``SAFE_STOP_HOLD_S`` (1.0 s).
* The wafer slides along the paddle at a = g (sin theta - mu cos theta) while moving or while theta > atan(mu);
  sliding decelerates at g (mu cos theta - sin theta) once under the friction angle; slip ends when the speed is 0.
  Because an on-path safe stop does not level off-path, any stop at theta_stop > atan(mu) accelerates the wafer
  continuously down the tilted paddle during the 1.0 s hold until it leaves the fork.

The success criterion of a vacuum-loss episode (slip < 0.25 mm, no drop / no wafer lost off fork) is met only where
an on-path speed-only stop keeps slip under 0.25 mm; elsewhere it is a **measured limit** (``vac_limit``): no
speed-only policy on the fixed polyline can hold the wafer without vacuum hardware mitigation (Q17). Writes
``benchmarks/p4_vacuum_envelope.json`` and ``img/p4_vacuum_envelope.png``.

    python scripts/p4_vacuum_envelope.py
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

HERE = Path(__file__).resolve().parent
PKG = HERE.parent
sys.path.insert(0, str(PKG))

from mcore_isaac_rl.p4_spec import SLIP_LIMIT_P4_MM, VACUUM_DETECT_S  # noqa: E402
from mcore_isaac_rl.physics_spec import STANDARD_GRAVITY_M_S2 as G  # noqa: E402

OMEGA_CAP = 60.0          # deg/s, SW-ORC JOINT_SPEED_DEG_S (devices/arm.py)
PATH_DECEL_RAD_S2 = 2.0   # rad/s^2, TransitConfig.path_decel_rad_s2 (on-path speed-only safe stop)
SAFE_STOP_HOLD_S = 1.0    # s, TransitCore.SAFE_STOP_HOLD_S stationary hold after stopping on the path
POLICY_DT = 0.05          # s, the 20 Hz policy step
FILTER_ALPHA = 0.5        # cmdp_spec.ActionSpec.filter_alpha
DT = 1e-4                 # s, integration step


def response(theta0: float, omega0: float, mu: float, drop_slip_mm: float = 60.0, t_max: float = 3.0) -> dict:
    """Slip [mm] and wafer-loss status after a vacuum loss at tilt theta0 [deg], tilt rate omega0 [deg/s],
    friction mu_s, under the Gen 3/4 on-path speed-only safe stop (no off-path levelling; Q17)."""
    th, om = math.radians(theta0), math.radians(omega0)
    a_dec = PATH_DECEL_RAD_S2
    s = v = 0.0
    t = 0.0
    t_rest = 0.0
    crit = math.atan(mu)
    while t < t_max:
        if t >= VACUUM_DETECT_S:
            # On-path speed-only safe stop: decelerate tilt rate to 0 at <= PATH_DECEL_RAD_S2, then hold stationary
            if om > 0.0:
                om = max(0.0, om - a_dec * DT)
            elif om < 0.0:
                om = min(0.0, om + a_dec * DT)
            if abs(om) <= 1e-12:
                om = 0.0
                t_rest += DT
        th = max(0.0, th + om * DT)
        if math.cos(th) <= 0.0:
            return {"slip_mm": s * 1e3, "drop": True, "t_stop_s": None, "theta_stop_deg": math.degrees(th)}
        a_drive = G * (math.sin(th) - mu * math.cos(th))           # down-slope net when sliding
        if v > 0.0 or th > crit:
            v = max(0.0, v + a_drive * DT)
            s += v * DT
        if s * 1e3 > drop_slip_mm:
            return {"slip_mm": s * 1e3, "drop": True, "t_stop_s": None, "theta_stop_deg": math.degrees(th)}
        t += DT
        if t_rest >= SAFE_STOP_HOLD_S and v <= 0.0:
            break
    return {"slip_mm": s * 1e3, "drop": False, "t_stop_s": t, "theta_stop_deg": math.degrees(th)}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--json", type=Path, default=PKG / "benchmarks" / "p4_vacuum_envelope.json")
    ap.add_argument("--png", type=Path, default=PKG / "img" / "p4_vacuum_envelope.png")
    a = ap.parse_args()
    mus = [0.12, 0.175, 0.25, 0.35]
    thetas = np.linspace(0.0, 30.0, 31)
    omegas = np.linspace(-60.0, 60.0, 25)
    grid = {}
    for mu in mus:
        sl = np.zeros((len(omegas), len(thetas)))
        dr = np.zeros_like(sl, dtype=bool)
        for i, om in enumerate(omegas):
            for j, th in enumerate(thetas):
                r = response(float(th), float(om), mu)
                sl[i, j], dr[i, j] = r["slip_mm"], r["drop"]
        ok = (sl < SLIP_LIMIT_P4_MM) & ~dr
        # the largest tilt at loss that the best response still meets, at zero and at +60 deg/s tilt rate
        def lim(row):
            good = thetas[ok[row]]
            return float(good.max()) if len(good) else None
        grid[str(mu)] = {"slip_mm": np.round(sl, 4).tolist(), "drop": dr.tolist(), "ok": ok.tolist(),
                         "friction_angle_deg": round(math.degrees(math.atan(mu)), 2),
                         "max_tilt_ok_at_rate0_deg": lim(int(np.argmin(np.abs(omegas)))),
                         "max_tilt_ok_at_rate+60_deg": lim(len(omegas) - 1),
                         "share_ok": round(float(ok.mean()), 4)}
    out = {
        "plane_item": "MCORE-268",
        "model": "Coulomb mu_d = mu_s, on-path speed-only safe stop after 50 ms detection (no off-path levelling; Q17)",
        "detect_s": VACUUM_DETECT_S,
        "omega_cap_deg_s": OMEGA_CAP,
        "path_decel_rad_s2": PATH_DECEL_RAD_S2,
        "safe_stop_hold_s": SAFE_STOP_HOLD_S,
        "slip_limit_mm": SLIP_LIMIT_P4_MM,
        "tilt_deg": thetas.tolist(),
        "tilt_rate_deg_s": omegas.tolist(),
        "mu_s": mus,
        "grid": grid,
    }
    a.json.write_text(json.dumps(out))
    fig, axs = plt.subplots(1, len(mus), figsize=(4.4 * len(mus), 4.5), sharey=True, layout="constrained")
    for ax, mu in zip(axs, mus):
        g = grid[str(mu)]
        sl = np.array(g["slip_mm"])
        im = ax.imshow(np.log10(np.clip(sl, 1e-3, 10)), origin="lower", aspect="auto", cmap="magma_r",
                       extent=[thetas[0], thetas[-1], omegas[0], omegas[-1]], vmin=-3, vmax=1)
        ax.contour(thetas, omegas, np.array(g["ok"]).astype(float), levels=[0.5], colors="#00e676", linewidths=1.6)
        ax.axvline(g["friction_angle_deg"], color="#29b6f6", ls="--", lw=1)
        ax.set_title(f"mu_s {mu}: friction angle {g['friction_angle_deg']} deg\n"
                     f"meets 0.25 mm in {100 * g['share_ok']:.0f} % of the map", fontsize=9)
        ax.set_xlabel("paddle tilt at the vacuum loss [deg]", fontsize=8)
    axs[0].set_ylabel("tilt rate at the loss [deg/s] (+ = away from level)", fontsize=8)
    cb = fig.colorbar(im, ax=axs, shrink=0.85)
    cb.set_label("log10 slip [mm] (on-path safe stop)", fontsize=8)
    fig.suptitle(
        "MCORE-268 · vacuum loss: slip under on-path speed-only safe stop (2.0 rad/s^2 decel after 50 ms detection, "
        "1.0 s hold, no off-path levelling; Q17); green line: 0.25 mm limit",
        fontsize=9,
    )
    a.png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(a.png, dpi=90, bbox_inches="tight")
    print(json.dumps({m: {k: v for k, v in g.items() if k not in ("slip_mm", "drop", "ok")} for m, g in grid.items()},
                     indent=1))


if __name__ == "__main__":
    main()
