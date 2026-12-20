#!/usr/bin/env python3
"""Vacuum-loss physics envelope (MCORE-266, coordinator decision 2026-12-20): wafer slip and drop after a vacuum loss
against the paddle tilt and tilt rate at the moment of loss, for mu_s from 0.12 to 0.35.

Plane: [MCORE-266](https://plane.raybello.com/voltpak/browse/MCORE-266/) (SW-ORC)

Model (the CMDP wafer model of ``gpu/transit_core.py`` / Phase 2: Coulomb friction with mu_d = mu_s, vacuum force
gone, the wafer slides on the pads when the tangential load exceeds mu x the normal load):

* At t = 0 the vacuum drops with the paddle at tilt theta_0 [deg] and tilting at omega_0 [deg/s] (positive = away
  from level). For the detection latency ``VACUUM_DETECT_S`` (50 ms, ARM-WEE-R03) the motion continues unchanged.
* Then the **best response** levels the paddle as fast as the arm allows: the tilt rate moves to -60 deg/s (the SW-ORC
  joint speed cap on the wrist) through the action filter (first order, the policy step 50 ms, alpha 0.5), and stops
  at level.
* The wafer slides along the paddle at a = g (sin theta - mu cos theta) while moving or while theta > atan(mu);
  sliding decelerates at g (mu cos theta - sin theta) once under the friction angle; slip ends when the speed is 0.
  Drop: the normal load g cos theta <= 0 (theta >= 90 deg) or slip beyond the pad land (``drop_slip_mm``).

The success criterion of a vacuum-loss episode (slip < 0.25 mm, no drop) is met where even the best response keeps the
slip under 0.25 mm; elsewhere it is a **measured limit**: no policy can meet it, and such episodes are not counted as
policy failures (they are reported apart). Writes ``benchmarks/p4_vacuum_envelope.json`` and
``img/p4_vacuum_envelope.png``.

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

OMEGA_CAP = 60.0          # deg/s, SW-ORC JOINT_SPEED_DEG_S (devices/arm.py), the wrist levelling the paddle
POLICY_DT = 0.05          # s, the 20 Hz policy step
FILTER_ALPHA = 0.5        # cmdp_spec.ActionSpec.filter_alpha
DT = 1e-4                 # s, integration step


def response(theta0: float, omega0: float, mu: float, drop_slip_mm: float = 2.0, t_max: float = 3.0) -> dict:
    """Slip [mm] and drop after a loss at tilt theta0 [deg], tilt rate omega0 [deg/s], friction mu_s."""
    th, om = math.radians(theta0), math.radians(omega0)
    cap = math.radians(OMEGA_CAP)
    tau = POLICY_DT * (1 - FILTER_ALPHA) / FILTER_ALPHA          # equivalent first-order lag of the filter
    s = v = 0.0
    t = 0.0
    crit = math.atan(mu)
    while t < t_max:
        if t >= VACUUM_DETECT_S:                                 # the response: level at the cap, filtered
            target = -cap if th > 0 else 0.0
            om += (target - om) * DT / max(tau, 1e-6)
            if th <= 0:
                th, om = 0.0, 0.0
        th = max(0.0, th + om * DT)
        if math.cos(th) <= 0:
            return {"slip_mm": s * 1e3, "drop": True, "t_level_s": None}
        a_drive = G * (math.sin(th) - mu * math.cos(th))           # down-slope net when sliding
        if v > 0 or th > crit:
            v = max(0.0, v + a_drive * DT)
            s += v * DT
        if s * 1e3 > drop_slip_mm:
            return {"slip_mm": s * 1e3, "drop": True, "t_level_s": None}
        t += DT
        if th <= 0 and v <= 0:
            break
    return {"slip_mm": s * 1e3, "drop": False, "t_level_s": t}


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
    out = {"plane_item": "MCORE-266", "model": "Coulomb mu_d = mu_s, best response after the detection latency",
           "detect_s": VACUUM_DETECT_S, "omega_cap_deg_s": OMEGA_CAP, "slip_limit_mm": SLIP_LIMIT_P4_MM,
           "tilt_deg": thetas.tolist(), "tilt_rate_deg_s": omegas.tolist(), "mu_s": mus, "grid": grid}
    a.json.write_text(json.dumps(out))
    fig, axs = plt.subplots(1, len(mus), figsize=(4.4 * len(mus), 4.2), sharey=True)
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
    cb.set_label("log10 slip [mm] (best response)", fontsize=8)
    fig.suptitle("MCORE-266 · vacuum loss: slip after the best response (level at 60 deg/s after the 50 ms detection, "
                 "ARM-WEE-R03); green line: 0.25 mm and no drop (left of it achievable, right: measured limit)",
                 fontsize=9)
    a.png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(a.png, dpi=90, bbox_inches="tight")
    print(json.dumps({m: {k: v for k, v in g.items() if k not in ("slip_mm", "drop", "ok")} for m, g in grid.items()},
                     indent=1))


if __name__ == "__main__":
    main()
