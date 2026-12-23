#!/usr/bin/env python3
"""Phase 4 training curves from the run logs (MCORE-266): reward, cost and lambda, success / collision / drop,
smallest clearance, max wafer slip and cycle time per iteration, every generation on one time axis.

Plane: [MCORE-266](https://plane.raybello.com/voltpak/browse/MCORE-266/) (SW-ORC)

    python scripts/p4_plots.py --runs .work/p4/gen0 .work/p4/gen1 ... --out img/p4_training_curves.png
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

HERE = Path(__file__).resolve().parent
PKG = HERE.parent
COLORS = ["#1565c0", "#2e7d32", "#ef6c00", "#6a1b9a", "#c62828"]


def load(run: Path) -> list[dict]:
    p = run / "metrics.jsonl"
    return [json.loads(x) for x in p.read_text().splitlines() if x.strip()] if p.exists() else []


def smooth(y, k=5):
    y = np.asarray([np.nan if v is None else v for v in y], float)
    if len(y) < k:
        return y
    out = np.full_like(y, np.nan)
    for i in range(len(y)):
        w = y[max(0, i - k + 1): i + 1]
        w = w[np.isfinite(w)]
        out[i] = w.mean() if len(w) else np.nan
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--runs", type=Path, nargs="+", required=True)
    ap.add_argument("--out", type=Path, default=PKG / "img" / "p4_training_curves.png")
    a = ap.parse_args()
    if a.out.suffix != ".png":
        a.out = a.out.with_suffix(".png")
    panels = [("reward_mean", "mean episode reward"), ("mean_cost", "mean episode cost (sum of CMDP costs)"),
              ("lambda", "Lagrange multiplier lambda"), ("success", "success rate (training, stochastic policy)"),
              ("collision", "collision (twin red) / violation (any) rate"),
              ("drop", "wafer drop / slip > 0.25 mm rate"),
              ("min_clear_mm", "smallest clearance margin over the rules [mm] (episode min)"),
              ("max_slip_mm", "max wafer slip [mm]"), ("cycle_s", "cycle time of successful episodes [s]")]
    fig, axs = plt.subplots(3, 3, figsize=(16, 11))
    off = 0
    for gi, run in enumerate(a.runs):
        rows = load(run)
        if not rows:
            continue
        it = np.array([r["it"] for r in rows]) + off
        c = COLORS[rows[0]["gen"] % len(COLORS)]
        for ax, (k, title) in zip(axs.flat, panels):
            ax.plot(it, smooth([r.get(k) for r in rows]), color=c, lw=1.4, label=f"Gen {rows[0]['gen']}")
            if k == "collision":
                ax.plot(it, smooth([r.get("violation") for r in rows]), color=c, lw=0.9, ls="--")
            if k == "drop":
                ax.plot(it, smooth([r.get("slip_fail") for r in rows]), color=c, lw=0.9, ls="--")
            ax.set_title(title, fontsize=9)
        for ax in axs.flat:
            ax.axvline(off, color="#9e9e9e", lw=0.6, ls=":")
        gh = rows[-1]["gpu_hours"]
        axs[0, 0].text(off, axs[0, 0].get_ylim()[1], f" Gen {rows[0]['gen']}: {gh:.2f} GPU-h", fontsize=7, va="top")
        off = it[-1] + 1
    for ax in axs.flat:
        ax.grid(alpha=0.3)
        ax.tick_params(labelsize=7)
        ax.set_xlabel("PPO iteration (cumulative)", fontsize=8)
    axs[0, 0].legend(fontsize=8)
    fig.suptitle("MCORE-266 Phase 4 · MCoreArmTransit-v0 training (RSL-RL PPO + Lagrangian, 2048 envs, RTX 5070 Ti); "
                 "smoothed over 5 iterations", fontsize=11)
    fig.tight_layout()
    a.out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(a.out, dpi=90)
    plt.close(fig)
    print(a.out, f"{a.out.stat().st_size / 1e3:.0f} kB")
    stem = a.out.stem.replace("curves", "diagnostics") if "curves" in a.out.stem else a.out.stem + "_diagnostics"
    diagnostics(a.runs, a.out.with_name(stem + a.out.suffix))


def diagnostics(runs: list[Path], out: Path) -> None:
    """What ends the episodes, how close the arm gets to the goal, and the Lagrangian against the cost: the panels
    that show a run going wrong before the success rate moves."""
    rows, off, bounds = [], 0, []
    for run in runs:
        r = load(run)
        for x in r:
            x["x"] = x["it"] + off
        if r:
            bounds.append((off, r[0]["gen"]))
            off = r[-1]["x"] + 1
        rows += r
    if not rows:
        return
    x = np.array([r["x"] for r in rows])
    fig, axs = plt.subplots(2, 3, figsize=(17, 9.5))
    # 1. termination causes
    ax = axs[0, 0]
    keys = {}
    for r in rows:
        for k, v in (r.get("causes") or {}).items():
            keys[k] = keys.get(k, 0) + v
    top = [k for k, _ in sorted(keys.items(), key=lambda t: -t[1])][:9]
    if top:
        ys = np.array([[(r.get("causes") or {}).get(k, 0.0) for r in rows] for k in top])
        other = np.clip(1 - ys.sum(0), 0, 1)
        cmap = plt.get_cmap("tab10")
        ax.stackplot(x, *ys, other, labels=top + ["other"],
                     colors=[cmap(i) for i in range(len(top))] + ["#bdbdbd"], alpha=0.85)
        ax.legend(fontsize=6, loc="upper left", ncol=2)
    ax.set_ylim(0, 1)
    ax.set_title("how episodes end (fraction; viol:<class> = twin rule with the lowest margin)", fontsize=9)
    # 2. goal error percentiles
    ax = axs[0, 1]
    for k, c, lab in (("best_qerr", "#2e7d32", "best"), ("final_qerr", "#1565c0", "final"),
                      ("start_qerr", "#9e9e9e", "start")):
        v = [r.get(k) for r in rows]
        if any(vv for vv in v):
            p = np.array([vv if vv else [np.nan] * 3 for vv in v], float)
            ax.plot(x, p[:, 1], color=c, lw=1.4, label=f"{lab} p50")
            if k != "start_qerr":
                ax.fill_between(x, p[:, 0], p[:, 2], color=c, alpha=0.15, label=f"{lab} p10-p90")
    gd = [r.get("goal_dist_deg") for r in rows]
    if any(v is not None for v in gd):
        ax.plot(x, [np.nan if v is None else v for v in gd], color="#ef6c00", lw=1.0, ls="-.",
                label="Gen 0 curriculum: goal within (deg)")
    ax.axhline(0.5, color="#c62828", ls="--", lw=0.8, label="goal tolerance 0.5 deg")
    ax.set_yscale("log")
    ax.set_title("largest joint error to the goal [deg] per episode", fontsize=9)
    ax.legend(fontsize=6)
    # 3. TCP distance at the end
    ax = axs[0, 2]
    v = [r.get("final_tcp_mm") for r in rows]
    if any(vv for vv in v):
        p = np.array([vv if vv else [np.nan] * 3 for vv in v], float)
        ax.plot(x, p[:, 1], color="#6a1b9a", lw=1.4, label="p50")
        ax.fill_between(x, p[:, 0], p[:, 2], color="#6a1b9a", alpha=0.15, label="p10-p90")
        ax.axhline(2.0, color="#c62828", ls="--", lw=0.8, label="goal tolerance 2 mm")
        ax.set_yscale("log")
        ax.legend(fontsize=6)
    ax.set_title("TCP distance to the goal at the episode end [mm]", fontsize=9)
    # 4. cost vs lambda
    ax = axs[1, 0]
    rate = [r.get("cost_rate") for r in rows]
    ax.plot(x, smooth(rate), color="#ef6c00", lw=1.4, label="cost rate (episodes with a cost)")
    terms = sorted({k for r in rows for k in (r.get("cost_rate_by_term") or {})})
    for k, col in zip([t for t in terms if any((r.get("cost_rate_by_term") or {}).get(t) for r in rows)],
                      ("#c62828", "#6a1b9a", "#00838f", "#5d4037", "#9e9d24")):
        ax.plot(x, smooth([(r.get("cost_rate_by_term") or {}).get(k) for r in rows]), color=col, lw=0.8, ls=":",
                label=f"  {k}")
    ax.set_ylabel("share of episodes", fontsize=8)
    ax.legend(fontsize=6, loc="upper right")
    ax2 = ax.twinx()
    ax2.plot(x, [r["lambda"] for r in rows], color="#424242", lw=1.0, ls="--", label="lambda")
    ax2.set_ylabel("lambda", fontsize=8)
    ax.set_title("Lagrangian: cost rate per term (limit 0) and the multiplier", fontsize=9)
    # 5. episode length and exploration
    ax = axs[1, 1]
    ax.plot(x, smooth([r.get("len_mean") for r in rows]), color="#1565c0", lw=1.4, label="mean episode length [steps]")
    ax.set_ylabel("steps", fontsize=8)
    ax2 = ax.twinx()
    ax2.plot(x, [r.get("noise_std") for r in rows], color="#2e7d32", lw=1.0, ls="--", label="policy noise std")
    ax.set_title("episode length (20 Hz steps) and exploration noise", fontsize=9)
    # 6. throughput and GPU-hours
    ax = axs[1, 2]
    ax.plot(x, smooth([r.get("env_steps_per_s") for r in rows]), color="#00838f", lw=1.2)
    ax.set_ylabel("env-steps/s", fontsize=8)
    ax2 = ax.twinx()
    ax2.plot(x, [r.get("gpu_hours") for r in rows], color="#424242", lw=1.0, ls="--")
    ax2.set_ylabel("GPU-hours (per generation)", fontsize=8)
    ax.set_title("throughput and compute", fontsize=9)
    for ax in axs.flat:
        ax.grid(alpha=0.3)
        ax.tick_params(labelsize=7)
        ax.set_xlabel("PPO iteration (cumulative)", fontsize=8)
        for b, g in bounds:
            ax.axvline(b, color="#9e9e9e", lw=0.6, ls=":")
            ax.text(b, ax.get_ylim()[1], f" Gen {g}", fontsize=7, va="top")
    fig.suptitle("MCORE-266 Phase 4 · training diagnostics (MCoreArmTransit-v0)", fontsize=11)
    fig.tight_layout()
    fig.savefig(out, dpi=85)
    plt.close(fig)
    print(out, f"{out.stat().st_size / 1e3:.0f} kB")


if __name__ == "__main__":
    main()
