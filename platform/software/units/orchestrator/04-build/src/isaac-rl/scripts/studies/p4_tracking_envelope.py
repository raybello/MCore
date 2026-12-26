#!/usr/bin/env python3
"""The DR tracking envelope behind the SW-ORC plan clearance margin (MCORE-266, SW-ORC design Q18).

Plane: [MCORE-266](https://plane.raybello.com/voltpak/browse/MCORE-266/) (SW-ORC)

Simulation (PhysX drive model under the Phase 4 DR). Reads only the committed calc output
``platform/software/units/orchestrator/02-design/calcs/plan_clearance_margin.data.json``, so it runs in CI
(cell-render, ``p4_render_all.py --cpu``). Four panels:
1. **D per body:** the measured maximum executed-vs-reference displacement per TCP speed class, with p99.9 as ticks,
   against the joint-max bound (A1) and the native clearance loss.
2. **Convergence:** the running maximum of the per-episode largest displacement against the episode count, for the
   two DR seeds.
3. **Slow zone:** the largest displacement at <= 100 mm/s, with the settle integral off and on.
4. **Self pairs:** the measured relative displacement against the D(a) + D(b) bound.

    python scripts/p4_tracking_envelope.py
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

PKG = Path(__file__).resolve().parents[2]
DATA = PKG.parents[2] / "02-design" / "calcs" / "plan_clearance_margin.data.json"
OUT = PKG / "img" / "p4_tracking_envelope.png"
C_SPEED = {"<=20": "#4c78a8", "20-100": "#72b7b2", "100-250": "#f58518", "250-500": "#e45756", ">500": "#b279a2"}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--data", type=Path, default=DATA)
    ap.add_argument("--out", type=Path, default=OUT)
    a = ap.parse_args()
    d = json.loads(a.data.read_text())
    fig, ax = plt.subplots(2, 2, figsize=(15, 9.5))
    # 1. D per body and speed class
    bodies = sorted({b for r in d["body_mm"].values() for b in r if b != "base_link"})
    speeds = [s for s in d["speed_names"] if s in d["body_mm"]]
    w = 0.8 / max(1, len(speeds))
    for i, sp in enumerate(speeds):
        xs = [k + (i - (len(speeds) - 1) / 2) * w for k in range(len(bodies))]
        ax[0, 0].bar(xs, [d["body_mm"][sp].get(b, 0.0) for b in bodies], w, color=C_SPEED.get(sp),
                     label=f"max, {sp} mm/s")
        ax[0, 0].plot(xs, [d["p999_mm"][sp].get(b, 0.0) for b in bodies], "k_", ms=8)
    jb = d["joint_bound"]["example_margin_mm"]
    ax[0, 0].axhline(jb, color="#e45756", ls="--", lw=1.2, label=f"joint-max bound at a fork point ({jb:.1f} mm, A1)")
    ax[0, 0].axhline(d["native_loss_max_mm"], color="0.3", ls=":", lw=1.2,
                     label=f"native clearance loss, Gen 3 subset max ({d['native_loss_max_mm']} mm)")
    ax[0, 0].set_xticks(range(len(bodies)), bodies, rotation=40, ha="right", fontsize=8)
    ax[0, 0].set_ylabel("displacement [mm]")
    ax[0, 0].set_title("D per body (max; ticks p99.9): margin = 0.5 mm + D", fontsize=10)
    ax[0, 0].legend(fontsize=7, loc="upper left")
    # 2. convergence
    for run, c in (d.get("convergence") or {}).items():
        if not c:
            continue
        import itertools
        cm = list(itertools.accumulate(c["per_episode_max_mm"], max))
        ax[0, 1].plot(range(1, len(cm) + 1), cm, label=run.split("/")[-1])
    ax[0, 1].set_xscale("log")
    ax[0, 1].set_xlabel("episodes")
    ax[0, 1].set_ylabel("running max of the per-episode largest displacement [mm]")
    ax[0, 1].set_title("Convergence of the maximum (two DR seeds)", fontsize=10)
    ax[0, 1].legend(fontsize=8)
    # 3. slow zone
    sz = d.get("slow_zone") or {}
    for k, (run, v) in enumerate(sz.items()):
        bb = [b for b in bodies if b in v["without_mm"]]
        xs = range(len(bb))
        off = 0.2 * (k * 2 - 1) if len(sz) > 1 else 0.0
        tag = run.split("/")[-1].replace("_s1", "")
        ax[1, 0].bar([x + off - 0.1 for x in xs], [v["without_mm"][b] for b in bb], 0.2, color=("0.45", "0.7")[k % 2],
                     label=f"{tag} (cap x joint speed): integral off")
        ax[1, 0].bar([x + off + 0.1 for x in xs], [v["with_integral_mm"].get(b, 0.0) for b in bb], 0.2,
                     color=("#2e7d32", "#8bc34a")[k % 2], label=f"{tag}: integral on below the slow joint speed")
    if sz:
        ax[1, 0].set_xticks(range(len(bodies)), bodies, rotation=40, ha="right", fontsize=8)
    ax[1, 0].set_ylabel("max displacement at <= 100 mm/s [mm]")
    ax[1, 0].set_title("Slow zone: constant slow motion under DR (first 1 s skipped)", fontsize=10)
    ax[1, 0].legend(fontsize=8)
    # 4. self pairs: measured relative displacement vs D(a) + D(b)
    pm = d.get("pair_mm") or {}
    allb = {b: max(r.get(b, 0.0) for r in d["body_mm"].values()) for b in bodies}
    pts = []
    for sp, rows in pm.items():
        for k, v in rows.items():
            x, y = k.split("|")
            if x in allb and y in allb:
                pts.append((allb[x] + allb[y], v))
    if pts:
        ax[1, 1].scatter([p[0] for p in pts], [p[1] for p in pts], s=10, alpha=0.6)
        m = max(p[0] for p in pts)
        ax[1, 1].plot([0, m], [0, m], "k--", lw=0.8, label="relative = D(a) + D(b)")
    ax[1, 1].set_xlabel("D(a) + D(b) [mm] (upper bound)")
    ax[1, 1].set_ylabel("measured relative displacement [mm]")
    ax[1, 1].set_title("Self pairs: the joints between the bodies only", fontsize=10)
    ax[1, 1].legend(fontsize=8)
    fig.suptitle("Simulation (PhysX, Phase 4 DR): executed-vs-reference tracking envelope behind the SW-ORC plan "
                 "clearance margin (MCORE-266, SW-ORC Q18). To be matched to the measured B601-DM drive (MCORE-273).",
                 fontsize=10)
    fig.tight_layout()
    a.out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(a.out, dpi=110)
    print(a.out)


if __name__ == "__main__":
    main()
