#!/usr/bin/env python3
"""Paddle tilt exposure of the wafer transits: the share of transit time a vacuum loss means a guaranteed slide.

Plane: [MCORE-266](https://plane.raybello.com/voltpak/browse/MCORE-266/) (SW-ORC)

The coordinator asked for this after the Gen 2 vacuum-loss grading (2026-12-20), because it decides whether the paddle
needed protection against vacuum loss (the
unmitigated case; the owner prevents loss with a more robust vacuum supply, a separate change).
- **Above the friction angle:** over every wafer-on-fork leg of the fixed Gen 2 held-out set (the executed paths at
  240 Hz, vacuum on, ``model_297``), the share of transit time with the paddle tilt above atan(mu_s), for mu_s over
  the Gen 2 spec range (``p4_spec.dr_ranges``: 0.12-0.35). There, a vacuum loss means the wafer slides at once,
  whatever the arm does.
- **Within the slip limit:** the share above the tilt where the Coulomb best response after the 50 ms detection still
  keeps the slip within 0.25 mm (``benchmarks/p4_vacuum_envelope.json``, ``max_tilt_ok_at_rate0_deg``).

``--compact`` (RBPC) writes ``benchmarks/p4_tilt_exposure.json``; the plot (CI cell-render) reads only that file.

    python scripts/p4_tilt_exposure.py --compact <gen2 gate2 episodes.json>
    python scripts/p4_tilt_exposure.py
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

PKG = Path(__file__).resolve().parents[2]
DATA = PKG / "benchmarks" / "p4_tilt_exposure.json"
ENV = PKG / "benchmarks" / "p4_vacuum_envelope.json"
MU = np.round(np.linspace(0.12, 0.35, 24), 3)


def _tilt_series(traj_deg: list) -> np.ndarray:
    sys.path.insert(0, str(PKG.parents[2] / "02-design" / "orc"))
    from mcore_orc import kinematics as K
    out = []
    for q in traj_deg:
        R = K.flange_from_frames(K.fk_frames(K.rad(q)))[:3, :3] @ K.R_FLANGE_PADDLE
        out.append(math.degrees(math.acos(max(-1.0, min(1.0, float(R[2, 2]))))))
    return np.asarray(out)


def compact(episodes: Path) -> None:
    E = json.loads(episodes.read_text())["episodes"]
    env = json.loads(ENV.read_text())
    no_slip = {float(k): v["max_tilt_ok_at_rate0_deg"] for k, v in env["grid"].items()}
    legs = []
    for e in E:
        if not (e["wafer"] and e["tool"] == "fork") or not e.get("traj"):
            continue
        t = _tilt_series(e["traj"])
        legs.append({"src": e["source"], "s": round(len(t) * e["dt"], 3), "tilt": np.round(t[::4], 2).tolist()})
    total = sum(x["s"] for x in legs)
    rows = []
    for mu in MU:
        crit = math.degrees(math.atan(mu))
        above = sum(x["s"] * float(np.mean(np.asarray(x["tilt"]) > crit)) for x in legs)
        legs_any = sum(bool(np.any(np.asarray(x["tilt"]) > crit)) for x in legs)
        rows.append({"mu": float(mu), "friction_angle_deg": round(crit, 2), "time_share": round(above / total, 4),
                     "legs_with_any": legs_any})
    lim = []
    for mu, t_ok in sorted(no_slip.items()):
        above = sum(x["s"] * float(np.mean(np.asarray(x["tilt"]) > t_ok)) for x in legs)
        lim.append({"mu": mu, "no_slip_tilt_deg": t_ok, "time_share_above": round(above / total, 4)})
    allt = np.concatenate([np.asarray(x["tilt"]) for x in legs])
    DATA.write_text(json.dumps({"plane_item": "MCORE-266", "legs": len(legs), "transit_s": round(total, 1),
                                "tilt_p50_deg": round(float(np.median(allt)), 2),
                                "tilt_p90_deg": round(float(np.percentile(allt, 90)), 2),
                                "tilt_max_deg": round(float(allt.max()), 2), "friction": rows,
                                "envelope_no_slip": lim,
                                "hist": np.histogram(allt, bins=np.arange(0, 31, 1.0))[0].tolist()}, indent=1))
    print(DATA)


def plot(out: Path) -> None:
    d = json.loads(DATA.read_text())
    fig, ax = plt.subplots(1, 2, figsize=(13, 4.8))
    a = ax[0]
    a.plot([r["mu"] for r in d["friction"]], [100 * r["time_share"] for r in d["friction"]], "o-", color="#e53935",
           label="tilt above atan(mu): a loss slides at once")
    a.plot([r["mu"] for r in d["envelope_no_slip"]], [100 * r["time_share_above"] for r in d["envelope_no_slip"]],
           "s--", color="#8e24aa", label="tilt above the 50 ms no-slip limit (envelope)")
    a.set_xlabel("mu_s (Gen 2 spec range)")
    a.set_ylabel("share of wafer transit time [%]")
    a.set_title(f"{d['legs']} wafer legs, {d['transit_s']:.0f} s of transit", fontsize=10)
    a.legend(fontsize=8)
    a.grid(alpha=0.3)
    a = ax[1]
    a.bar(np.arange(0.5, 30, 1.0), d["hist"], width=0.9, color="#1565c0")
    for r in d["friction"][:: max(1, len(d["friction"]) // 4)]:
        a.axvline(r["friction_angle_deg"], color="#e53935", lw=0.6)
    a.set_xlabel("paddle tilt from level [deg] (red: friction angles of the mu range)")
    a.set_ylabel("samples (60 Hz)")
    a.set_title(f"tilt over transit: median {d['tilt_p50_deg']} deg, p90 {d['tilt_p90_deg']} deg, "
                f"max {d['tilt_max_deg']} deg", fontsize=10)
    a.grid(alpha=0.3)
    fig.suptitle("Wafer transits: time at a tilt where a vacuum loss means a slide (Gen 2 legs, MCORE-266)",
                 fontsize=11)
    fig.tight_layout()
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, dpi=100)
    print(out)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--compact", type=Path)
    ap.add_argument("--out", type=Path, default=PKG / "img" / "p4_tilt_exposure.png")
    a = ap.parse_args()
    if a.compact:
        compact(a.compact)
    plot(a.out)


if __name__ == "__main__":
    main()
