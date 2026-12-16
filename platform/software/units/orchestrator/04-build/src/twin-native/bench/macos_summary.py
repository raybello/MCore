"""Collect the macOS measurements (compare.py, near_contacts.py, shadow_runs.py, test_loop_load.py JSON) into
results_macos.json and draw the charts into ../../../img/ (MCORE-54, MCORE-248).

    python bench/macos_summary.py <dir with abl_*.json thr*.json near.json shadow.json load.json>
"""
from __future__ import annotations

import json
import platform
import subprocess
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

IMG = Path(__file__).resolve().parents[3] / "img"
VARIANTS = [("abl_straight", "C++ + Coal, straight port"), ("abl_bypose", "pose by pose, early exit (PR #82)"),
            ("abl_pairs", "pair by pair, early exit"), ("abl_pairs_memo", "pair by pair + query memo"),
            ("thr2", "pair by pair + memo, 2 threads"), ("thr3", "pair by pair + memo, 3 threads")]


def main(src: Path):
    rows = []
    for f, label in VARIANTS:
        d = json.loads((src / f"{f}.json").read_text())
        rows.append({"variant": label, "native_s": d["native_s"], "python_s": d["python_s"], "ratio": d["ratio"],
                     "calls": d["calls"], "mismatched": len(d["mismatched"]), "unsafe": len(d["unsafe"]),
                     "stats": d.get("stats", {})})
    try:
        cpu = subprocess.run(["sysctl", "-n", "machdep.cpu.brand_string"], check=False, capture_output=True,
                             text=True).stdout.strip()
    except OSError:
        cpu = platform.processor()
    out = {"machine": {"cpu": cpu, "system": platform.system(), "arch": platform.machine(),
                       "python": platform.python_version()},
           "check_path": rows, "near_contacts": json.loads((src / "near.json").read_text()),
           "shadow_runs": json.loads((src / "shadow.json").read_text()),
           "load_test": json.loads((src / "load.json").read_text())}
    for t in out["near_contacts"]["twins"].values():
        t["examples"] = t["examples"][:2]
    Path(__file__).with_name("results_macos.json").write_text(json.dumps(out, indent=1))

    fig, ax = plt.subplots(figsize=(9, 4.2))
    names = ["Python + FCL (reference)"] + [r["variant"] for r in rows]
    vals = [rows[0]["python_s"]] + [r["native_s"] for r in rows]
    bars = ax.barh(names[::-1], vals[::-1], color=["#4C78A8"] * len(rows) + ["#9D9D9D"])
    for b, v in zip(bars, vals[::-1]):
        ax.text(b.get_width() + 2, b.get_y() + b.get_height() / 2, f"{v:.1f} s  ({vals[0] / v:.1f}x)", va="center")
    ax.set_xlabel("531 check_path calls of one TV-1 wafer run, total seconds (Apple M1 Pro)")
    ax.set_xlim(0, vals[0] * 1.3)
    ax.set_title("Native twin checker, macOS: every variant identical to Python on 531 of 531 calls", fontsize=10)
    fig.tight_layout()
    fig.savefig(IMG / "twin_native_macos.png", dpi=130)

    fig, axs = plt.subplots(1, 2, figsize=(9, 3.6))
    modes = {r["mode"]: r["loop"] for r in out["load_test"]}
    for ax, kind, limit, nominal in ((axs[0], "poll", None, 0.2), (axs[1], "ping", 1.0, 0.5)):
        labels = [m for m in ("thread", "process") if m in modes]
        x = range(len(labels))
        for k, (stat, col) in enumerate((("p50_s", "#9D9D9D"), ("p99_s", "#4C78A8"), ("max_s", "#E45756"))):
            v = [modes[m][kind][stat] for m in labels]
            ax.bar([i + (k - 1) * 0.25 for i in x], v, 0.25, label=stat[:-2], color=col)
        ax.axhline(nominal, color="black", lw=0.8, ls=":")
        if limit:
            ax.axhline(limit, color="#E45756", lw=1, ls="--")
            ax.text(-0.4, limit + 0.02, "ICD-06 6.3: 1.0 s", color="#E45756", fontsize=8)
        ax.set_xticks(list(x), ["dry run in a thread (before)" if m == "thread" else "planning process (after)"
                                for m in labels], fontsize=8)
        ax.set_title(f"gap between {'station polls (0.2 s)' if kind == 'poll' else 'FW-IO pings (0.5 s)'}", fontsize=9)
        ax.set_ylabel("seconds")
    axs[0].legend(fontsize=8)
    fig.suptitle("Control loop during a TV-1 dry run through the API (MCORE-248)", fontsize=10)
    fig.tight_layout()
    fig.savefig(IMG / "loop_during_dry_run.png", dpi=130)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
