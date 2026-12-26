#!/usr/bin/env python3
"""Drive-accuracy study: path deviation against the feedforward model error, settle integral on (MCORE-266, MCORE-273).

Plane: [MCORE-266](https://plane.raybello.com/voltpak/browse/MCORE-266/) (SW-ORC),
[MCORE-273](https://plane.raybello.com/voltpak/browse/MCORE-273/) (bench tracking)

The coordinator asked (2026-12-20) which feedforward accuracy or loop structure keeps the sag inside the 0.5 mm plan
margin, for the bench under MCORE-273.
- **Runs:** the TOPP-RA baseline is played back on the 278 Gen 1 held-out legs (no other DR) with every feedforward
  term (gravity, Coriolis, inertia; all joints) scaled by one factor X (``p4_eval.py --ff-scale X --settle on
  --strict-corners``). PhysX's own model is exact, so X - 1 is the model error.
- **Measure:** the executed path against the commanded path, mm per link and at the TCP (``p4_tracking.py
  --compute``).
- **Simulation only:** the real drive's loop is not modelled (SW-ORC Q13).

    python scripts/p4_ff_study.py --compact <ffstudy dir>   # RBPC, after the runs
    python scripts/p4_ff_study.py                           # plot (CI cell-render)
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

PKG = Path(__file__).resolve().parents[2]
DATA = PKG / "benchmarks" / "p4_ff_study.json"
PLAN_MARGIN_MM = 0.5


def compact(src: Path) -> None:
    rows = []
    for d in sorted(src.glob("scale_*")):
        t = d / "tracking.json"
        e = d / "episodes.json"
        if not t.exists() or not e.exists():
            continue
        s = json.loads(t.read_text())["summary"]
        E = json.loads(e.read_text())["episodes"]
        links = {k: v for k, v in s.items() if isinstance(v, dict) and "max" in v}
        worst = max(links.items(), key=lambda kv: kv[1]["max"])
        rows.append({"scale": float(d.name.split("_")[1]), "max_mm": worst[1]["max"], "worst_body": worst[0],
                     "p99_mm": max(v["p99"] for v in links.values()),
                     "median_mm": max(v["median"] for v in links.values()),
                     "gpu_violation_share": round(float(np.mean([x["outcome"]["violation"] > 0 for x in E])), 4),
                     "gpu_success": round(float(np.mean([x["outcome"]["success"] > 0 for x in E])), 4),
                     "episodes": len(E)})
    rows.sort(key=lambda r: r["scale"])
    DATA.write_text(json.dumps({"plane_item": "MCORE-266", "related": "MCORE-273", "plan_margin_mm": PLAN_MARGIN_MM,
                                "settle_integral": True, "rows": rows}, indent=1))
    print(DATA)


def accuracy_for(rows: list[dict], limit: float) -> float | None:
    """Largest |X - 1| with max deviation <= limit (linear interpolation over |X - 1|, X >= 1 side)."""
    up = sorted([r for r in rows if r["scale"] >= 1.0], key=lambda r: r["scale"])
    for a, b in zip(up[:-1], up[1:]):
        if a["max_mm"] <= limit < b["max_mm"]:
            return (a["scale"] - 1.0) + (limit - a["max_mm"]) / (b["max_mm"] - a["max_mm"]) * (b["scale"] - a["scale"])
    return None if not up or up[-1]["max_mm"] > limit else up[-1]["scale"] - 1.0


def plot(out: Path) -> None:
    d = json.loads(DATA.read_text())
    rows = d["rows"]
    fig, ax = plt.subplots(1, 2, figsize=(13, 4.8))
    a = ax[0]
    x = [100 * (r["scale"] - 1.0) for r in rows]
    a.plot(x, [r["max_mm"] for r in rows], "o-", color="#e53935", label="largest deviation (any link, TCP)")
    a.plot(x, [r["p99_mm"] for r in rows], "s--", color="#fb8c00", label="p99")
    a.plot(x, [r["median_mm"] for r in rows], "^:", color="#1565c0", label="median")
    a.axhline(PLAN_MARGIN_MM, color="k", lw=0.8, ls="--", label="plan margin 0.5 mm")
    acc = accuracy_for(rows, PLAN_MARGIN_MM)
    a.set_xlabel("feedforward model error [%] (every term scaled by 1 + error)")
    a.set_ylabel("executed vs commanded path [mm]")
    a.set_title("simulation: settle integral on" + ("" if acc is None else
                                                     f"; within 0.5 mm up to ~{100 * acc:.1f} % error"), fontsize=10)
    a.legend(fontsize=8)
    a.grid(alpha=0.3)
    a = ax[1]
    a.bar(x, [100 * r["gpu_violation_share"] for r in rows], width=1.2, color="#8e24aa")
    a.set_xlabel("feedforward model error [%]")
    a.set_ylabel("episodes with a twin violation (GPU) [%]")
    a.set_title("the baseline's twin violations from the drive alone", fontsize=10)
    a.grid(alpha=0.3)
    fig.suptitle("Drive accuracy needed for the 0.5 mm plan margin (TOPP-RA playback, 278 Gen 1 legs; MCORE-273)",
                 fontsize=11)
    fig.tight_layout()
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, dpi=100)
    print(out, acc)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--compact", type=Path)
    ap.add_argument("--out", type=Path, default=PKG / "img" / "p4_ff_study.png")
    a = ap.parse_args()
    if a.compact:
        compact(a.compact)
    plot(a.out)


if __name__ == "__main__":
    main()
