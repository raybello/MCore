#!/usr/bin/env python3
"""Phase 3 visuals, generated from the twin pack, the GPU evaluator and the run logs (MCORE-265).

Plane: [MCORE-265](https://plane.raybello.com/voltpak/browse/MCORE-265/) (SW-ORC)

* ``img/p3_parity.png``: evaluator lower bound vs the native twin distance per rule class (pairs within 5 mm of
  the rule where both are exact), and the per-class confusion counts (0 false negatives);
* ``img/p3_clearance_heatmap.png``: violation heat map over a J1 x J2 slice (other joints at the transit hub, fork
  with a wafer): min margin to every twin rule, and the same states' TCP positions over the cell plan;
* ``img/p3_episode_barrier.gif``: the sample episode (``p3_cmdp_episode.py``) in plan and elevation with the arm
  coloured by its smallest rule margin, and the barrier potentials, margins and costs over time.

    C:\\venvs\\mcore-isaac\\Scripts\\python.exe scripts\\render_p3_visuals.py
"""
from __future__ import annotations

import io
import json
import os
import sys
from pathlib import Path

os.environ.setdefault("CUDA_VISIBLE_DEVICES", "0")
HERE = Path(__file__).resolve().parent
PKG = HERE.parent
sys.path.insert(0, str(PKG))

import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.collections import PolyCollection  # noqa: E402

from mcore_isaac_rl.twin_rules import RuleClass  # noqa: E402

IMG = PKG / "img"
OUT = PKG / "outputs" / "p3"
OK, WARN, BAD = "#2b8a3e", "#e8a317", "#c92a2a"


def parity_plot() -> None:
    b = json.loads((PKG / "benchmarks" / "p3_clearance_parity.json").read_text())
    raw = json.loads((OUT / "parity_raw.json").read_text())
    fig, (ax, ax2) = plt.subplots(1, 2, figsize=(14, 6.2), gridspec_kw={"width_ratios": [1.1, 1]})
    cmap = plt.get_cmap("tab20")
    for i, (cls, v) in enumerate(sorted(raw["diffs"].items())):
        if cls in ("JOINT_MARGIN", "SIGMA_MIN"):
            continue
        a = np.array(v, float)          # gpu - twin, twin d, gpu d, rule
        sel = np.abs(a[:, 1] - a[:, 3]) <= 5.0
        if sel.any():
            ax.scatter(a[sel, 1] - a[sel, 3], a[sel, 2] - a[sel, 3], s=9, color=cmap(i % 20), label=cls, alpha=0.8)
    lim = [-5.5, 5.5]
    ax.plot(lim, lim, "k-", lw=0.8)
    ax.axvline(0, color="k", lw=0.6, ls=":")
    ax.axhline(0, color="k", lw=0.6, ls=":")
    ax.fill_between([0, 5.5], [-5.5, -5.5], [0, 0], color=BAD, alpha=0.06)
    ax.fill_between([-5.5, 0], [0, 0], [5.5, 5.5], color=BAD, alpha=0.18)
    ax.text(-5.2, 4.6, "false-negative region\n(twin violates, GPU clear): empty", color=BAD, fontsize=9)
    ax.text(0.4, -5.0, "false positives (GPU stricter)", color="#7a1f1f", fontsize=9)
    ax.set_xlim(lim)
    ax.set_ylim(lim)
    ax.set_xlabel("mcore_twin_native: distance - rule [mm]")
    ax.set_ylabel("GPU evaluator (lower bound): distance - rule [mm]")
    ax.set_title(f"Pairs within 5 mm of their rule, {b['n_states']} states (boundary-weighted)")
    ax.legend(fontsize=6.5, ncol=2, loc="lower right")
    classes = [c for c in b["per_class"]]
    tp = [b["per_class"][c]["TP"] for c in classes]
    fp = [b["per_class"][c]["FP"] for c in classes]
    fn = [b["per_class"][c]["FN"] for c in classes]
    y = np.arange(len(classes))
    ax2.barh(y - 0.27, tp, 0.27, color=OK, label="true positive")
    ax2.barh(y, fp, 0.27, color=WARN, label="false positive")
    ax2.barh(y + 0.27, fn, 0.27, color=BAD, label="false negative")
    for yi, (a_, f_, n_) in enumerate(zip(tp, fp, fn)):
        ax2.text(max(a_, 1) * 1.1, yi - 0.27, str(a_), va="center", fontsize=7)
        ax2.text(max(f_, 1) * 1.1, yi, str(f_), va="center", fontsize=7)
        ax2.text(1.1, yi + 0.27, str(n_), va="center", fontsize=7, color=BAD)
    ax2.set_xscale("symlog", linthresh=1)
    ax2.set_yticks(y, classes, fontsize=7)
    ax2.invert_yaxis()
    ax2.set_xlabel("pairs (log)")
    st = b["state_level"]
    ax2.set_title(f"Violation calls per rule class: FN = {b['false_negatives']}\n"
                  f"states: TP {st['TP']}  FP {st['FP']}  FN {st['FN']}  TN {st['TN']}")
    ax2.legend(fontsize=8, loc="lower right")
    fig.suptitle("MCORE-265 · GPU clearance evaluator vs mcore_twin_native", fontsize=12)
    fig.tight_layout()
    fig.savefig(IMG / "p3_parity.png", dpi=110)
    plt.close(fig)


def _background(pack, view: str):
    """Static bodies projected to plan (x, y) or elevation (x, z), as a filled-triangle collection."""
    polys, cols = [], []
    ax_i = (0, 1) if view == "plan" else (0, 2)
    for meta, v, f in zip(pack.static_meta, pack.static_verts, pack.static_faces):
        st = meta["station"]
        if st in ("ENC",) or meta["unit"] == "FRM-ENC":
            continue
        if view == "elev" and st == "DECK":
            continue
        tri = v[f][:, :, ax_i]
        area = np.abs(np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]))
        tri = tri[area > 0.5]
        if len(tri) > 6000:
            tri = tri[np.random.default_rng(0).choice(len(tri), 6000, replace=False)]
        polys.extend(tri)
        cols.extend([(0.55, 0.6, 0.68, 0.10 if st == "DECK" else 0.16)] * len(tri))
    return PolyCollection(polys, facecolors=cols, edgecolors="none")


def _arm_polys(ev, q_deg: np.ndarray, view: str):
    import torch
    from scipy.spatial import ConvexHull

    sc = ev.scene([{"q_deg": list(q), "tool": "fork", "wafer": True} for q in q_deg])
    F = ev.frames(sc)
    ax_i = (0, 1) if view == "plan" else (0, 2)
    out = []
    for e in range(len(q_deg)):
        polys = []
        for i, ln in enumerate(ev.vendor_links):
            v = ev.pack.vendor[ln][0][::7]
            T = F[f"fr{i}"][e].cpu().numpy()
            w = (v @ T[:3, :3].T + T[:3, 3])[:, ax_i]
            polys.append(w[ConvexHull(w).vertices])
        for name in ("fork-neck", "wafer"):
            m = ev.models[ev.model_index[name]]
            T = F[m.frame][e].cpu().numpy()
            pts = m.groups.centre
            w = (pts @ T[:3, :3].T + T[:3, 3])[:, ax_i]
            polys.append(w[ConvexHull(w).vertices])
        out.append(polys)
    del torch
    return out


def heatmap(ev) -> None:
    import torch

    hub = np.array([0.0, -70.0, -35.0, 60.0, 0.0, 0.0])
    j1 = np.linspace(-150, 150, 61)
    j2 = np.linspace(-170, -10, 41)
    Q = np.array([[a, b, *hub[2:]] for b in j2 for a in j1])
    states = [{"q_deg": list(q), "tool": "fork", "wafer": True, "absent": ["ARM-WEE"]} for q in Q]
    margins, tcp = [], []
    for k in range(0, len(states), 512):
        sc = ev.scene(states[k:k + 512])
        r = ev.evaluate(sc)
        cm = r.class_margin.clone()
        cm[:, int(RuleClass.SIGMA_MIN)] = float("inf")      # pose-acceptance, not a clearance
        cm[:, int(RuleClass.JOINT_MARGIN)] = float("inf")
        near = cm[:, int(RuleClass.SELF_NEAR)].clone()       # contact-only rule (0 mm): plotted only if violated
        cm[:, int(RuleClass.SELF_NEAR)] = torch.where(near < 0, near, float("inf"))
        margins.append(cm.amin(1).cpu().numpy())
        tcp.append(ev.frames(sc)["_tcp"].cpu().numpy() * 1000 + np.array([0, 0, ev.dz]))
    M = np.concatenate(margins).reshape(len(j2), len(j1))
    T = np.concatenate(tcp)
    fig, (ax, ax2) = plt.subplots(1, 2, figsize=(14, 6))
    Mc = np.clip(M, -30, 30)
    im = ax.imshow(Mc, origin="lower", extent=[j1[0], j1[-1], j2[0], j2[-1]], aspect="auto", cmap="RdYlGn",
                   vmin=-30, vmax=30)
    ax.contour(j1, j2, M, levels=[0.0], colors="k", linewidths=1.2)
    ax.set_xlabel("J1 [deg]")
    ax.set_ylabel("J2 [deg]")
    ax.set_title("Min margin to any twin rule [mm], J3..J6 at the hub, fork + wafer\n"
                 "black: rule boundary (contact-only self pairs only on contact)", fontsize=10)
    fig.colorbar(im, ax=ax, label="min(distance - rule) [mm], clipped to +-30")
    ax2.add_collection(_background(ev.pack, "plan"))
    sc2 = ax2.scatter(T[:, 0], T[:, 1], c=np.clip(M.reshape(-1), -30, 30), cmap="RdYlGn", vmin=-30, vmax=30, s=10)
    ax2.set_xlim(0, 1000)
    ax2.set_ylim(0, 850)
    ax2.set_aspect("equal")
    ax2.set_xlabel("bench x [mm]")
    ax2.set_ylabel("bench y [mm]")
    ax2.set_title("The same states: TCP over the cell plan, coloured by margin")
    fig.colorbar(sc2, ax=ax2, label="min margin [mm]")
    fig.suptitle("MCORE-265 · clearance / violation field from the GPU evaluator (twin rules from twin.yaml)")
    fig.tight_layout()
    fig.savefig(IMG / "p3_clearance_heatmap.png", dpi=105)
    plt.close(fig)
    del torch


def episode_gif(ev) -> None:
    from PIL import Image

    d = json.loads((OUT / "episode.json").read_text())
    log, classes = d["log"], d["classes"]
    t = np.array([r["t"] for r in log])
    bar = np.array([r["barrier"] for r in log])
    cm = np.array([r["class_margin"] for r in log])          # [T, 2, C]
    minm = np.where(np.isinf(cm), 1e3, cm)
    sel = [i for i, c in enumerate(classes) if c not in ("SIGMA_MIN", "JOINT_MARGIN", "SHUTTER_BAND", "SELF_NEAR")]
    mins = minm[:, :, sel].min(2)
    cost = np.array([r["cost"]["violation"] for r in log])
    q = np.array([r["q_deg"] for r in log])
    frames_idx = list(range(0, len(log), 3)) + [len(log) - 1]
    arms = {v: _arm_polys(ev, q[frames_idx].reshape(-1, 6), v) for v in ("plan", "elev")}
    bg = {v: _background(ev.pack, v) for v in ("plan", "elev")}
    imgs = []
    for fi, k in enumerate(frames_idx):
        fig = plt.figure(figsize=(13, 6.4))
        gs = fig.add_gridspec(2, 3, width_ratios=[1.15, 1.15, 1.1])
        for col, view in enumerate(("plan", "elev")):
            ax = fig.add_subplot(gs[:, col])
            ax.add_collection(PolyCollection(bg[view].get_paths() and [p.vertices for p in bg[view].get_paths()],
                                             facecolors=bg[view].get_facecolors(), edgecolors="none"))
            for e, name in enumerate(("transit", f"J2 offset {d['offset_deg']:.0f} deg")):
                mm = mins[k, e]
                c = OK if mm >= 10 else (WARN if mm >= 0 else BAD)
                for poly in arms[view][fi * 2 + e]:
                    ax.fill(poly[:, 0], poly[:, 1], color=c, alpha=0.55 if e == 0 else 0.35,
                            ec="k" if e == 0 else c, lw=0.4)
            if view == "plan":
                ax.set_xlim(250, 1000)
                ax.set_ylim(100, 850)
                ax.set_ylabel("y [mm]")
            else:
                ax.set_xlim(250, 1000)
                ax.set_ylim(150, 900)
                ax.set_ylabel("z [mm]")
            ax.set_aspect("equal")
            ax.set_xlabel("x [mm]")
            ax.set_title(f"{'plan' if view == 'plan' else 'elevation (from the front)'}  t = {t[k]:.2f} s", fontsize=9)
        ax = fig.add_subplot(gs[0, 2])
        for e, (c, name) in enumerate(((OK, "env 0: stored transit"), (BAD, "env 1: offset policy"))):
            ax.plot(t[: k + 1], bar[: k + 1, e], color=c, label=name)
        ax.set_xlim(0, t[-1])
        ax.set_ylim(0, max(1.0, bar.max() * 1.05))
        ax.set_ylabel("barrier potential  sum -log(m/w)")
        ax.legend(fontsize=7)
        ax.set_title("log-barrier clearance potential (w = 10 mm)", fontsize=9)
        ax = fig.add_subplot(gs[1, 2])
        for e, c in enumerate((OK, BAD)):
            ax.plot(t[: k + 1], np.clip(mins[: k + 1, e], -30, 60), color=c)
            vi = np.nonzero(np.array(cost[: k + 1, e]) > 0)[0]
            ax.scatter(t[vi], np.full(len(vi), -28), color=c, marker="|", s=40)
        ax.axhline(0, color="k", lw=0.8)
        ax.axhline(10, color="k", lw=0.5, ls=":")
        ax.set_xlim(0, t[-1])
        ax.set_ylim(-30, 60)
        ax.set_xlabel("t [s]")
        ax.set_ylabel("min margin to a rule [mm]")
        ax.set_title("smallest clearance margin; ticks: CMDP violation cost", fontsize=9)
        fig.suptitle("MCORE-265 · CMDP sample episode: fork + wafer, twin rules on GPU every step "
                     "(green >= 10 mm, amber < 10 mm, red below a rule)", fontsize=10)
        fig.tight_layout()
        buf = io.BytesIO()
        fig.savefig(buf, dpi=72)
        plt.close(fig)
        buf.seek(0)
        imgs.append(Image.open(buf).convert("P", palette=Image.ADAPTIVE, colors=96))
    imgs[0].save(IMG / "p3_episode_barrier.gif", save_all=True, append_images=imgs[1:], duration=90, loop=0,
                 optimize=True)


def main() -> None:
    from mcore_isaac_rl.gpu.clearance import GpuClearanceEvaluator
    from mcore_isaac_rl.twin_pack import load_twin_pack
    from mcore_isaac_rl.twin_rules import load_twin_rules

    IMG.mkdir(exist_ok=True)
    parity_plot()
    rules = load_twin_rules()
    ev = GpuClearanceEvaluator(load_twin_pack(rules=rules), rules)
    heatmap(ev)
    episode_gif(ev)
    for n in ("p3_parity.png", "p3_clearance_heatmap.png", "p3_episode_barrier.gif"):
        print(n, f"{(IMG / n).stat().st_size / 1e3:.0f} kB")


if __name__ == "__main__":
    main()
