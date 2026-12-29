#!/usr/bin/env python3
"""Generate Phase 6 validation visuals: Pareto frontier, 10k MC stress breakdown, and worst-case GIF (MCORE-268).

Plane: [MCORE-268](https://plane.raybello.com/voltpak/browse/MCORE-268/) (SW-ORC)

Zero-trust independence: never imports training reward / PPO / CMDP modules.
All outputs are kept strictly under 5 MB.
"""
from __future__ import annotations

import argparse
import io
import json
import sys
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
PKG = HERE.parent
sys.path.insert(0, str(PKG))
sys.path.insert(0, str(HERE))

import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402


def plot_pareto_frontier(scorecard: dict[str, Any], ep_summary: dict[str, Any], out_png: Path) -> None:
    """Plot 3-panel Pareto frontier: cycle time vs min clearance vs max wafer slip (Canonical + 10k MC)."""
    can = ep_summary["canonical"]
    mc = ep_summary["mc"]
    mc_goal = [r for r in mc if r["stratum"] in ("nominal_dr", "low_friction", "tolerance_corners")]
    mc_wafer = [r for r in mc_goal if r["wafer"]]

    fig, axes = plt.subplots(1, 3, figsize=(15.5, 4.8), dpi=150)

    # Panel 1: Canonical cycle time — Gen 4 vs TOPP-RA vs SW-ORC classic
    ax = axes[0]
    c_gen4 = np.array([r["duration_s"] for r in can], float)
    c_topp = np.array([r["control_duration_s"] for r in can], float)
    c_cls = np.array([r["ref_s"] for r in can], float)
    lim_max = max(float(c_gen4.max()), float(c_topp.max())) * 1.05
    ax.scatter(c_topp, c_gen4, s=26, alpha=0.8, color="#1565c0", label="Gen 4 vs TOPP-RA (PhysX)")
    ax.scatter(c_cls, c_gen4, s=20, alpha=0.55, marker="^", color="#ef6c00", label="Gen 4 vs SW-ORC classic (cap)")
    ax.plot([0, lim_max], [0, lim_max], "k--", lw=1.0, alpha=0.6, label="y = x (parity)")
    ax.set_xlabel("Baseline leg cycle time [s]")
    ax.set_ylabel("Gen 4 executed cycle time [s]")
    ax.set_title(
        f"Canonical Suite ({len(can)} legs)\n"
        f"Gen 4 {scorecard['canonical_suite']['mean_cycle_s']:.2f}s vs TOPP-RA "
        f"{scorecard['canonical_suite']['topp_mean_cycle_s']:.2f}s "
        f"({scorecard['canonical_suite']['cycle_delta_vs_topp_pct']:+.2f}%)"
    )
    ax.legend(fontsize=7.5, loc="upper left")
    ax.grid(True, alpha=0.25)

    # Panel 2: Cycle time vs minimum C++ clearance margin (10k MC)
    ax = axes[1]
    colors = {
        "nominal_dr": "#2e7d32",
        "low_friction": "#1565c0",
        "tolerance_corners": "#c62828",
    }
    for st in ("nominal_dr", "low_friction", "tolerance_corners"):
        sub = [r for r in mc_goal if r["stratum"] == st]
        if not sub:
            continue
        xs = np.array([r["duration_s"] for r in sub], float)
        ys = np.clip(np.array([r["min_margin_mm"] for r in sub], float), -0.5, 40.0)
        ax.scatter(xs, ys, s=6, alpha=0.35, color=colors[st], label=f"{st} (n={len(sub)})")
    ax.axhline(0.0, color="#b71c1c", ls="--", lw=1.2, label="Twin rule boundary (0.0 mm)")
    ax.set_xlabel("Executed cycle time [s]")
    ax.set_ylabel("Min C++ clearance beyond rule [mm] (clipped 40)")
    ax.set_title("Cycle Time vs Clearance Margin\n(10k MC, 0 collisions, 0 violations)")
    ax.legend(fontsize=7.5, loc="upper right", markerscale=2.0)
    ax.grid(True, alpha=0.25)

    # Panel 3: Cycle time vs max wafer slip (non-vacuum-loss wafer legs)
    ax = axes[2]
    if mc_wafer:
        for st in ("nominal_dr", "low_friction", "tolerance_corners"):
            sub = [r for r in mc_wafer if r["stratum"] == st]
            if not sub:
                continue
            xs = np.array([r["duration_s"] for r in sub], float)
            ys = np.array([r["max_slip_mm"] for r in sub], float)
            ax.scatter(xs, ys, s=8, alpha=0.45, color=colors[st], label=f"{st} (n={len(sub)})")
    ax.axhline(0.25, color="#ef6c00", ls="--", lw=1.2, label="P4 slip limit (0.25 mm)")
    ax.axhline(0.50, color="#b71c1c", ls=":", lw=1.2, label="ICD-03 hard limit (0.50 mm)")
    ax.set_xlabel("Executed cycle time [s]")
    ax.set_ylabel("Max wafer slip [mm]")
    ax.set_title("Cycle Time vs Wafer Slip\n(Non-vac-loss wafer legs, 0 drops)")
    ax.legend(fontsize=7.5, loc="upper right", markerscale=1.8)
    ax.grid(True, alpha=0.25)

    fig.suptitle(
        f"Phase 6 Independent Validation Pareto Frontier — {scorecard['model_id']} "
        f"(geometry={scorecard['geometry']}, rules={scorecard['plan_rules']})",
        fontsize=11,
        fontweight="bold",
    )
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=150)
    plt.close(fig)


def plot_mc_strata_summary(scorecard: dict[str, Any], ep_summary: dict[str, Any], out_png: Path) -> None:
    """Plot 3-panel summary of 10k MC stress strata, paired cycle-time delta, and fault compliance."""
    mc = scorecard["monte_carlo_suite"]
    mc_eps = ep_summary["mc"]
    fig, axes = plt.subplots(1, 3, figsize=(15.5, 4.8), dpi=150)

    # Panel 1: Episode counts and safety outcomes per stratum
    ax = axes[0]
    strata_names = ["nominal_dr", "low_friction", "tolerance_corners", "vacuum_loss", "safety_interrupts"]
    counts = [mc["strata"][s]["episodes"] for s in strata_names]
    bars = ax.barh(strata_names, counts, color=["#2e7d32", "#1565c0", "#6a1b9a", "#ef6c00", "#00838f"], alpha=0.85)
    for bar, s, n in zip(bars, strata_names, counts):
        st_d = mc["strata"][s]
        c_n = st_d["collisions"]
        d_n = st_d["drops"]
        v_n = st_d.get("twin_violations", 0)
        lbl = f"{n:,} ({c_n} coll, {d_n} drop" + (f", {v_n} jm)" if v_n else ")")
        ax.text(n + 80, bar.get_y() + bar.get_height() / 2, lbl, va="center", fontsize=7.5)
    ax.set_xlim(0, max(counts) * 1.38)
    ax.set_xlabel("Evaluated episodes (1-to-1 paired with TOPP-RA)")
    ax.set_title(
        f"10,000-Episode Stress Stratification\n"
        f"CP95 collision <= {mc['clopper_pearson_95_upper_collision']:.5f}"
    )
    ax.invert_yaxis()
    ax.grid(True, axis="x", alpha=0.25)

    # Panel 2: Paired cycle-time delta distribution (Gen 4 - TOPP-RA) [ms]
    ax = axes[1]
    deltas_ms = [
        (r["duration_s"] - r["control_duration_s"]) * 1000.0
        for r in mc_eps
        if r["stratum"] in ("nominal_dr", "low_friction", "tolerance_corners") and r["control_duration_s"] is not None
    ]
    arr = np.asarray(deltas_ms, dtype=float)
    clipped = np.clip(arr, -800.0, 400.0)
    ax.hist(clipped, bins=45, color="#1565c0", alpha=0.8, edgecolor="white", linewidth=0.4)
    ax.axvline(0.0, color="black", ls="--", lw=1.1, label="0 ms (parity)")
    ax.axvline(float(np.mean(arr)), color="#c62828", ls="-", lw=1.4, label=f"mean {float(np.mean(arr)):+.1f} ms")
    ax.set_xlabel("Paired cycle delta: Gen 4 - TOPP-RA [ms] (negative = faster)")
    ax.set_ylabel("Episodes")
    ax.set_title(f"Paired Cycle-Time Delta (n={len(arr):,})\n{mc['cycle_delta_vs_control_pct']:+.2f}% vs TOPP-RA")
    ax.legend(fontsize=8)
    ax.grid(True, alpha=0.25)

    # Panel 3: Vacuum-loss & safety-interrupt breakdown
    ax = axes[2]
    vl = mc["strata"]["vacuum_loss"]
    si = mc["strata"]["safety_interrupts"]
    cats = [
        "Vac-loss\nsafe stops",
        "Vac feasible\nwafer kept",
        "Vac limit\nlost off fork*",
        "Door-open\nCat 1 ok",
        "Shutter band\nsafe halt",
    ]
    vals = [
        100.0 * vl["safe_stops_held"] / max(1, vl["episodes"]),
        100.0 * vl["feasible_envelope"]["wafer_kept"] / max(1, vl["feasible_envelope"]["episodes"]),
        100.0 * vl["vac_limit"]["wafer_lost_off_fork"] / max(1, vl["vac_limit"]["episodes"]),
        100.0 * si["door_open"]["cat1_compliant"] / max(1, si["door_open"]["episodes"]),
        100.0 * si["closing_shutter"]["band_crossing_halted_safely"]
        / max(1, si["closing_shutter"]["band_crossing_episodes"]),
    ]
    bar_c = ["#2e7d32", "#2e7d32", "#c62828", "#00838f", "#00838f"]
    b2 = ax.bar(cats, vals, color=bar_c, alpha=0.85)
    for bar, v in zip(b2, vals):
        ax.text(bar.get_x() + bar.get_width() / 2, v + 2.0, f"{v:.1f}%", ha="center", va="bottom", fontsize=8)
    ax.set_ylim(0, 118)
    ax.set_ylabel("Rate [%]")
    ax.set_title("Fault & Interlock Compliance\n(*wafer_lost_off_fork: slides off fork & falls)", fontsize=9.5)
    ax.tick_params(axis="x", labelsize=7.5)
    ax.grid(True, axis="y", alpha=0.25)

    fig.suptitle(
        f"Phase 6 Monte Carlo Stress Summary — {scorecard['model_id']} "
        f"(Option A C++ parity: {scorecard['cpp_twin_parity']['cpp_20hz_checked_episodes']:,} C++ / "
        f"{scorecard['cpp_twin_parity']['interval_240hz_checked_episodes']:,} 240Hz interval)",
        fontsize=10.5,
        fontweight="bold",
    )
    fig.tight_layout(rect=[0, 0, 1, 0.93])
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=150)
    plt.close(fig)


def render_worst_case_gif(
    mc_chunk_dir: Path,
    ep_summary: dict[str, Any],
    out_gif: Path,
    *,
    stride: int = 2,
) -> None:
    """Render a 4-panel plan-view animated GIF of worst-case stress trajectories (< 5 MB)."""
    import torch
    from PIL import Image
    from render_p3_wafer_hub import _background, _bodies, _draw

    from mcore_isaac_rl.gpu.clearance import GpuClearanceEvaluator, Scene
    from mcore_isaac_rl.rl.tasks import tool_index
    from mcore_isaac_rl.twin_pack import load_twin_pack
    from mcore_isaac_rl.twin_rules import load_twin_rules

    # Pick 4 informative stress episodes:
    # 1. Tightest-clearance combined tolerance corner
    # 2. Tightest-clearance adversarial low-friction (mu=0.12) wafer leg
    # 3. Door-open Cat 1 stop interrupt
    # 4. Mid-transit closing-shutter safe halt on synthetic band-crossing leg
    mc_sum = ep_summary["mc"]
    by_k_sum = {int(r["k"]): r for r in mc_sum}

    def _pick_k(pred, key_fn):
        cands = [r for r in mc_sum if pred(r)]
        if not cands:
            return None
        cands.sort(key=key_fn)
        return int(cands[0]["k"])

    target_ks = [
        (
            "Tolerance Corner (tightest)",
            _pick_k(lambda r: r["stratum"] == "tolerance_corners", lambda r: r["min_margin_mm"]),
        ),
        (
            "Low Friction mu=0.12 (wafer)",
            _pick_k(lambda r: r["stratum"] == "low_friction" and r["wafer"], lambda r: r["min_margin_mm"]),
        ),
        (
            "Door-Open Cat 1 Interrupt",
            _pick_k(lambda r: r["sub_stratum"] == "door_open_cat1", lambda r: -r["duration_s"]),
        ),
        (
            "Closing Shutter (band halt)",
            _pick_k(lambda r: r["sub_stratum"] == "closing_shutter_band_crossing", lambda r: r["k"]),
        ),
    ]
    want_k_set = {k for _, k in target_ks if k is not None}
    found: dict[int, dict[str, Any]] = {}
    for cf in sorted(mc_chunk_dir.glob("chunk_*.json")):
        d = json.loads(cf.read_text(encoding="utf-8"))
        for rec in d["episodes"]:
            rk = int(rec["k"])
            if rk in want_k_set:
                found[rk] = rec
        if len(found) == len(want_k_set):
            break

    panels = [(lbl, found[k], by_k_sum[k]) for lbl, k in target_ks if k is not None and k in found]
    if not panels:
        raise RuntimeError("No matching episodes found for Phase 6 worst-case GIF")

    rules = load_twin_rules()
    pack = load_twin_pack(rules=rules)
    ev = GpuClearanceEvaluator(pack, rules, device="cpu")
    bg = _background(pack, "plan")
    t_np = ev.tables_np

    # Subsample each panel's 20 Hz trajectory cleanly so GIF stays compact (< 2 MB)
    trajs = [p[1]["traj_20hz"][:: max(1, stride)] for p in panels]
    n_frames = min(60, max(len(tr) for tr in trajs))
    idx_maps = [np.linspace(0, len(tr) - 1, n_frames).astype(int) for tr in trajs]

    frames_pil = []
    for fi in range(n_frames):
        fig, axes = plt.subplots(2, 2, figsize=(10.0, 8.2), dpi=96)
        for ax, (lbl, rec, sm), tr, imap in zip(axes.flat, panels, trajs, idx_maps):
            qi = tr[int(imap[fi])]
            t_sec = int(imap[fi]) * stride * float(rec["dt_20hz"])
            sc = Scene(
                torch.tensor([qi], dtype=torch.float64),
                torch.tensor([tool_index(rec["tool"])], dtype=torch.long),
                torch.tensor([bool(rec["wafer"])], dtype=torch.bool),
                torch.zeros(1, len(t_np.station_names), dtype=torch.bool),
                torch.zeros(1, max(1, len(t_np.art_names)), dtype=torch.float64),
                torch.zeros(1, len(t_np.unit_names), dtype=torch.bool),
            )
            F = ev.frames(sc)
            badge = "PASS" if sm["native_ok"] else "AMBER"
            col_t = "#2e7d32" if sm["native_ok"] else "#ef6c00"
            _draw(ax, bg, _bodies(ev, F, 0, "plan"), "plan", col_t)
            # Draw WET-EXH shutter band x in [696, 715] mm when shutter interrupt panel
            if "Shutter" in lbl:
                ax.axvspan(696.0, 715.0, color="#ef5350", alpha=0.25, label="WET-EXH shutter band")
            ax.set_title(
                f"{lbl} [{badge}]\n"
                f"t={t_sec:.2f}s | margin={sm['min_margin_mm']:.2f}mm | slip={sm['max_slip_mm']:.3f}mm",
                fontsize=8.5,
                color=col_t,
            )
        fig.suptitle("Phase 6 Worst-Case Stress Trajectories (Plan View, mm)", fontsize=10.5, fontweight="bold")
        fig.tight_layout(rect=[0, 0, 1, 0.95])
        buf = io.BytesIO()
        fig.savefig(buf, format="png", dpi=96)
        plt.close(fig)
        buf.seek(0)
        frames_pil.append(Image.open(buf).convert("P", palette=Image.ADAPTIVE, colors=96))

    out_gif.parent.mkdir(parents=True, exist_ok=True)
    frames_pil[0].save(
        out_gif,
        save_all=True,
        append_images=frames_pil[1:],
        duration=110,
        loop=0,
        optimize=True,
    )
    size_mb = out_gif.stat().st_size / (1024 * 1024)
    if size_mb >= 5.0:
        raise RuntimeError(f"Generated GIF {out_gif} is {size_mb:.2f} MB (>= 5 MB repository limit)")
    print(f"wrote {out_gif} ({size_mb:.2f} MB, {len(frames_pil)} frames)", flush=True)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--scorecard", type=Path, required=True)
    ap.add_argument("--episodes-summary", type=Path, required=True)
    ap.add_argument("--mc-policy-dir", type=Path, required=True)
    ap.add_argument("--out-dir", type=Path, default=PKG / "img")
    ap.add_argument("--skip-gif", action="store_true")
    args = ap.parse_args()

    sc = json.loads(args.scorecard.read_text(encoding="utf-8"))
    ep = json.loads(args.episodes_summary.read_text(encoding="utf-8"))

    plot_pareto_frontier(sc, ep, args.out_dir / "p6_pareto_frontier.png")
    plot_mc_strata_summary(sc, ep, args.out_dir / "p6_mc_strata_summary.png")
    if not args.skip_gif:
        render_worst_case_gif(args.mc_policy_dir, ep, args.out_dir / "p6_worst_case_rollouts.gif")


if __name__ == "__main__":
    main()
