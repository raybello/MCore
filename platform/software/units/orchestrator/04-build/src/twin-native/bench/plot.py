"""Draw the benchmark charts from results.json into 04-build/img/."""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = Path(__file__).resolve().parent
IMG = HERE.parents[2] / "img"
BLUE, ORANGE = "#2a78d6", "#eb6834"  # fixed: blue = C++ + Coal, orange = Python + FCL
INK, MUTED, GRID, SURFACE = "#0b0b0b", "#52514e", "#e4e3df", "#fcfcfb"

plt.rcParams.update({"font.size": 10, "text.color": INK, "axes.labelcolor": MUTED, "xtick.color": MUTED,
                     "ytick.color": MUTED, "axes.edgecolor": GRID, "figure.facecolor": SURFACE,
                     "axes.facecolor": SURFACE, "axes.spines.top": False, "axes.spines.right": False,
                     "savefig.dpi": 160, "axes.titlesize": 11, "axes.titleweight": "bold",
                     "axes.titlelocation": "left"})


def bars(ax, labels, values, colors, fmt):
    ax.barh(range(len(values)), values, color=colors, height=0.6)
    ax.set_yticks(range(len(values)), labels)
    ax.invert_yaxis()
    ax.set_xlim(0, max(values) * 1.18)
    ax.xaxis.grid(True, color=GRID)
    ax.set_axisbelow(True)
    for i, v in enumerate(values):
        ax.text(v + max(values) * 0.012, i, fmt(i, v), va="center", color=INK)


def save(fig, name):
    fig.tight_layout()
    fig.savefig(IMG / name)
    plt.close(fig)


def main():
    r = json.loads((HERE / "results.json").read_text())
    IMG.mkdir(exist_ok=True)
    cp = r["check_path"]
    names = list(cp["seconds"])
    totals = [sum(cp["seconds"][n]) for n in names]
    colors = [ORANGE if n.startswith("Python") else BLUE for n in names]
    fig, ax = plt.subplots(figsize=(8.4, 3.0))
    bars(ax, names, totals, colors, lambda i, v: f"{v:.0f} s" + ("" if i == 0 else f"  ({totals[0] / v:.1f}x)"))
    ax.set_title(f"check_path: all {cp['calls']} calls of one simulated wafer run")
    ax.set_xlabel("total seconds")
    save(fig, "twin_native_check_path.png")

    py, cc = cp["seconds"]["Python + FCL"], cp["seconds"]["C++ + Coal, early exit"]
    fig, ax = plt.subplots(figsize=(6.0, 5.4))
    lo, hi = min(py + cc) * 0.8, max(py + cc) * 1.2
    for k, style, label in ((1, "-", "same time"), (4, "--", "4x faster"), (10, ":", "10x faster")):
        ax.plot([lo, hi], [lo / k, hi / k], style, color=MUTED, lw=1, label=label)
    ax.scatter(py, cc, s=16, color=BLUE, alpha=0.6, linewidths=0, label="one check_path call")
    ax.set(xscale="log", yscale="log", xlim=(lo, hi), ylim=(lo / 3, hi), xlabel="Python + FCL, seconds",
           ylabel="C++ + Coal with early exit, seconds", title="Time per call")
    ax.grid(True, color=GRID)
    ax.legend(frameon=False, loc="upper left")
    save(fig, "twin_native_per_call.png")

    eng = r["engine"]
    fig, ax = plt.subplots(figsize=(8.4, 1.9))
    vals = [eng["seconds"]["python-fcl"], eng["seconds"]["Coal 3.0.3"]]
    bars(ax, ["python-fcl", "Coal 3.0.3"], vals, [ORANGE, BLUE], lambda i, v: f"{v:.1f} s")
    ax.set_title(f"Distance engine only: the same {eng['queries']:,} queries, no early exit")
    ax.set_xlabel("total seconds")
    save(fig, "twin_native_engine.png")

    rows = r["planner"]
    fig, ax = plt.subplots(figsize=(8.4, 3.8))
    xs = range(len(rows))
    for off, n, colour in ((-0.2, "Python + FCL", ORANGE), (0.2, "C++ + Coal, early exit", BLUE)):
        ax.bar([x + off for x in xs], [row["seconds"][n] for row in rows], width=0.36, color=colour, label=n)
    ax.set_xticks(list(xs), [f"query {i + 1}" + ("" if row["found"] else "\n(no path)") for i, row in
                             enumerate(rows)])
    ax.yaxis.grid(True, color=GRID)
    ax.set_axisbelow(True)
    ax.set(ylabel="seconds", title="rrt_connect: same seeds, same returned paths")
    ax.legend(frameon=False)
    save(fig, "twin_native_planner.png")


if __name__ == "__main__":
    main()
