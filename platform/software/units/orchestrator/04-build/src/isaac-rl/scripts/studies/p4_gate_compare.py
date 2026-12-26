#!/usr/bin/env python3
"""Phase 4 Gen 1 gate: the failed policy, the nominal reference following and the margin-gated policy (MCORE-266).

Plane: [MCORE-266](https://plane.raybello.com/voltpak/browse/MCORE-266/) (SW-ORC)

From the committed evaluation summaries (``runs/p4/<variant>/eval_summary.json``, native grading with the interval
proof, the same 278 held-out legs): success, native collision (red) and amber per source (random, stored, recipe),
the mean cycle time, and for the failed variant the twin pairs that failed most. Variants that are not committed yet
are left out.

    python scripts/p4_gate_compare.py [--out img/p4_gen1_gate_compare.png]
"""
from __future__ import annotations

import argparse
import collections
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

PKG = Path(__file__).resolve().parents[2]
RUNS = PKG / "runs" / "p4"
VARIANTS = (("gen1_v1_failed", "policy, no gate (failed)", "#e53935"),
            ("gen1_nominal", "reference, zero offsets", "#9e9e9e"),
            ("gen1_heuristic_gate", "policy, 10 mm heuristic gate", "#90caf9"),
            ("gen1_gap16", "policy, margin-bound gate, first gaps 16.4 / 4.8 mm", "#64b5f6"),
            ("gen1", "policy, margin-bound gate, exact gaps 0.1 / 0 mm (final, MCORE-274)", "#1565c0"))
SOURCES = (("rnd", "random"), ("stored", "stored legs"), ("recipe", "recipe legs"))


def _src(r: dict) -> str:
    return r["source"].split("-")[1] if "-" in r["source"] else r["source"]


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", type=Path, default=PKG / "img" / "p4_gen1_gate_compare.png")
    a = ap.parse_args()
    data = []
    for d, label, col in VARIANTS:
        f = RUNS / d / "eval_summary.json"
        if f.exists():
            data.append((json.loads(f.read_text()), label, col))
    fig, ax = plt.subplots(1, 4, figsize=(19, 4.8), gridspec_kw={"width_ratios": [1.3, 1, 1, 1.4]})
    w = 0.8 / max(1, len(data))
    for i, (e, label, col) in enumerate(data):
        rows = e["episodes"]
        for k, (metric, axi, title) in enumerate((("success", 0, "success [%] (gate 97 %)"),
                                                  ("collision", 1, "native collision (red) [%]"),
                                                  ("amber", 2, "native amber [%]"))):
            vals = []
            for s, _ in SOURCES:
                rs = [r for r in rows if _src(r) == s]
                if metric == "amber":
                    v = sum(r["native_status"] == "amber" for r in rs)
                else:
                    v = sum(bool(r[metric]) for r in rs)
                vals.append(100.0 * v / max(1, len(rs)))
            x = [j + (i - (len(data) - 1) / 2) * w for j in range(len(SOURCES))]
            ax[axi].bar(x, vals, w, color=col, label=label if axi == 0 else None)
            for xx, v in zip(x, vals):
                ax[axi].text(xx, v, f"{v:.0f}" if metric != "success" else f"{v:.1f}", ha="center", va="bottom",
                             fontsize=6)
            ax[axi].set_xticks(range(len(SOURCES)), [n for _, n in SOURCES])
            ax[axi].set_title(title, fontsize=9)
    ax[0].axhline(97.0, color="#2e7d32", ls="--", lw=1)
    ax[0].set_ylim(50, 102)
    ax[0].legend(fontsize=7, loc="lower left")
    # cycle time and the failed variant's failing pairs
    lines = []
    for e, label, col in data:
        s = e["summary"]
        lines.append(f"{label}: success {100 * s['success']:.1f} %, red {100 * s['collision']:.1f} %, "
                     f"cycle {s['cycle_s_mean']:.2f} s")
    failed = next((e for e, lab, _ in data if "failed" in lab), None)
    if failed:
        c = collections.Counter(f"{r['native_worst'][0]} - {r['native_worst'][2] or r['native_worst'][1]}"[:48]
                                for r in failed["episodes"] if not r["success"] and r.get("native_worst"))
        top = c.most_common(8)
        ax[3].barh([t for t, _ in top][::-1], [n for _, n in top][::-1], color="#e53935")
        ax[3].tick_params(axis="y", labelsize=6)
        ax[3].set_title("failed policy: the twin pair that failed (episodes)", fontsize=9)
    fig.suptitle("MCORE-266 Gen 1 gate, 278 held-out legs, native grading + interval proof:  " + "  |  ".join(lines),
                 fontsize=8)
    fig.tight_layout()
    a.out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(a.out, dpi=100)
    print(a.out, f"{a.out.stat().st_size / 1e3:.0f} kB")


if __name__ == "__main__":
    main()
