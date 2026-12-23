#!/usr/bin/env python3
"""Phase 4 Gen 0 stall figure (coordinator decision C+A, 2026-12-20), from committed run outputs only.

Plane: [MCORE-266](https://plane.raybello.com/voltpak/browse/MCORE-266/) (SW-ORC)

Inputs (all committed): ``runs/p4/gen0_stall/metrics.jsonl`` (the stopped Gen 0 run, scalar-margin actor on random
pairs), ``benchmarks/p4_straight_baseline.json`` (``p4_straight_baseline.py``: the straight joint line on the GPU
evaluator), ``benchmarks/p4_refs_summary.json`` (``twin-native/bench/p4_refs.py summary``: the share of Gen 0
candidate pairs whose straight line passes the native twin with the interval proof, per distance bin).

Panels: how episodes ended per iteration; success against the straight-line baseline at the curriculum distance;
the multiplier and cost (the first rule could only grow); the straight-line clean share against goal distance.

    python scripts/p4_stall.py [--out img/p4_gen0_stall.png]
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

PKG = Path(__file__).resolve().parents[1]
COLORS = {"success": "#2a78b5", "viol:WALLS": "#f28e2b", "viol:STRUCT_ENC": "#e15759", "interlock": "#9c6fbd",
          "time_out": "#59a14f", "viol:STRUCT_ARM": "#8c564b", "viol:SELF": "#e377c2"}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--run", type=Path, default=PKG / "runs" / "p4" / "gen0_stall" / "metrics.jsonl")
    ap.add_argument("--baseline", type=Path, default=PKG / "benchmarks" / "p4_straight_baseline.json")
    ap.add_argument("--refs", type=Path, default=PKG / "benchmarks" / "p4_refs_summary.json")
    ap.add_argument("--out", type=Path, default=PKG / "img" / "p4_gen0_stall.png")
    a = ap.parse_args()
    rows = [json.loads(line) for line in a.run.read_text().splitlines() if line.strip()]
    man = json.loads((a.run.parent / "manifest.json").read_text()) if (a.run.parent / "manifest.json").exists() else {}
    then = (man.get("straight_line_at_stall") or {}).get("by_distance", {})
    base = json.loads(a.baseline.read_text()) if a.baseline.exists() else None
    refs = json.loads(a.refs.read_text()) if a.refs.exists() else None
    it = [r["it"] for r in rows]
    fig, ax = plt.subplots(2, 2, figsize=(14, 9))

    # 1 how episodes ended
    keys = [k for k in COLORS if any(k in r.get("causes", {}) for r in rows)]
    stack, bottom = [], [0.0] * len(rows)
    for k in keys:
        v = [r.get("causes", {}).get(k, 0.0) for r in rows]
        ax[0, 0].fill_between(it, bottom, [b + x for b, x in zip(bottom, v)], color=COLORS[k], label=k, lw=0)
        bottom = [b + x for b, x in zip(bottom, v)]
        stack.append(v)
    ax[0, 0].set(title="how training episodes ended (share per iteration)", xlabel="PPO iteration", ylim=(0, 1))
    ax[0, 0].legend(fontsize=7, loc="lower right", ncol=2)

    # 2 success vs the straight line at the curriculum distance
    ax[0, 1].plot(it, [r["success"] for r in rows], color="#2a78b5", label="policy success (training)")
    ax[0, 1].plot(it, [r["violation"] for r in rows], color="#e15759", ls="--", label="policy twin violation")
    ax2 = ax[0, 1].twinx()
    ax2.plot(it, [r["goal_dist_deg"] for r in rows], color="#888", lw=1, label="curriculum D [deg]")
    ax2.set_ylabel("curriculum goal distance D [deg]")
    dmax = rows[-1]["goal_dist_deg"]
    key = min(then, key=lambda d: abs(float(d) - dmax)) if then else None
    if key:
        ax[0, 1].axhline(then[key], color="#59a14f", lw=1.2, ls=":",
                         label=f"straight line at D {key} deg, at the stall: {then[key]:.0%}")
    if base:
        kb = min(base["by_distance"], key=lambda d: abs(float(d) - dmax))
        v = base["by_distance"][kb]["success"]
        ax[0, 1].axhline(v, color="#3b7d3b", lw=1.2, ls="-.",
                         label=f"straight line at D {kb} deg, re-measured: {v:.0%}")
    ax[0, 1].set(title="policy vs the straight joint line (no learning needed)", xlabel="PPO iteration",
                 ylim=(0, 1))
    ax[0, 1].legend(fontsize=7, loc="upper left")

    # 3 lambda and cost
    ax[1, 0].plot(it, [r["mean_cost"] for r in rows], color="#f28e2b", label="mean summed episode cost")
    ax3 = ax[1, 0].twinx()
    ax3.plot(it, [r["lambda"] for r in rows], color="#333", ls="--", label="lambda (first rule)")
    ax3.set_ylabel("lambda")
    ax[1, 0].set(title="the first multiplier rule could only grow (cost limit 0, cost >= 0)",
                 xlabel="PPO iteration", ylabel="cost")
    ax[1, 0].legend(fontsize=7, loc="upper left")
    ax3.legend(fontsize=7, loc="lower right")

    # 4 straight-line clean share vs distance
    if base:
        ds = [float(d) for d in base["by_distance"]]
        ax[1, 1].plot(ds, [v["success"] for v in base["by_distance"].values()], "o-", color="#59a14f",
                      label="GPU evaluator, kinematic (p4_straight_baseline)")
    if refs:
        g = next((v for k, v in refs["groups"].items() if k.endswith(":gen0") and k.startswith("train")), None)
        if g:
            mids = [int(b.split("-")[0]) + 15 for b in g["kept_by_distance"]]
            ax[1, 1].plot(mids, [v["kept_share"] for v in g["kept_by_distance"].values()], "s-", color="#2a78b5",
                          label=f"native twin + interval proof (p4_refs, {g['pairs']} pairs)")
    if then:
        ax[1, 1].plot([float(d) for d in then], list(then.values()), "^--", color="#999",
                      label="straight line at the stall (then controller)")
    last = rows[-1]
    ax[1, 1].plot([last["goal_dist_deg"]], [last["success"]], "x", color="#e15759", ms=10,
                  label=f"policy at the stall ({last['success']:.0%} at D {last['goal_dist_deg']:.0f} deg)")
    ax[1, 1].set(title="share of random pairs whose straight joint line is twin-clean", xlabel="goal distance [deg]",
                 ylabel="share", ylim=(0, 1))
    ax[1, 1].legend(fontsize=7)
    gh = last.get("gpu_hours", 0.0)
    fig.suptitle(f"MCORE-266 Gen 0 stall: scalar-margin actor on random pairs, stopped at iteration {last['it'] + 1} "
                 f"({gh:.2f} GPU-h) -> planner-guided residual (decision C+A)", fontsize=11)
    fig.tight_layout()
    a.out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(a.out, dpi=110)
    print(a.out, f"{a.out.stat().st_size / 1e3:.0f} kB")


if __name__ == "__main__":
    main()
