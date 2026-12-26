#!/usr/bin/env python3
"""Plan-margin study (study only, MCORE-266 / MCORE-273): the SW-ORC planner at plan margins of 0.5, 1, 2 and 6 mm.

Plane: [MCORE-266](https://plane.raybello.com/voltpak/browse/MCORE-266/) (SW-ORC),
[MCORE-273](https://plane.raybello.com/voltpak/browse/MCORE-273/)

The planner's margin is ``twin.yaml`` ``rules.plan_margin_mm`` (0.5 mm), read by the Python and the native planner. It
changes only from bench data (MCORE-273). This study shows what a wider margin would cost. The same 120 training pairs
(seed 266: random collision-free start -> hub, every tool and wafer state, some lids open) are planned with
``Cell.plan_transit`` at each margin. That is the cell's code with an empty transit store (``twin-native/bench/
p4_refs.py --plan-margin``, scratch stores in ``.work``). For each margin:
* the share of usable references (planned and proven by the native interval proof);
* the planner failure rate;
* the planning time;
* the path time with the cell's timing law, relative to 0.5 mm on the pairs usable at both margins;
* the smallest margin the proven references keep.

``--collect`` (local, after the study ran) writes ``runs/p4/studies/margin_study.json``; ``--plot`` (CPU, CI) draws
``img/p4_margin_study.png``.

    python scripts/p4_margin_study.py --collect --work .work/p4/refs ; python scripts/p4_margin_study.py --plot
"""
from __future__ import annotations

import argparse
import json
import statistics as st
from pathlib import Path

PKG = Path(__file__).resolve().parents[2]
OUT = PKG / "runs" / "p4" / "studies" / "margin_study.json"
MARGINS = (0.5, 1.0, 2.0, 6.0)


def _rows(p: Path, n: int | None = None) -> dict[str, dict]:
    rows = [json.loads(x) for x in p.read_text().splitlines() if x.strip()]
    rows = [r for r in rows if r["id"].startswith("train-rnd-266-")]
    rows.sort(key=lambda r: r["id"])
    return {r["id"]: r for r in (rows[:n] if n else rows)}


def collect(work: Path) -> None:
    files = {0.5: work / "store_train.jsonl", 1.0: work / "margin_1.jsonl", 2.0: work / "margin_2.jsonl",
             6.0: work / "margin_6.jsonl"}
    data = {m: _rows(f) for m, f in files.items() if f.exists()}
    ids = sorted(set.intersection(*[set(d) for m, d in data.items() if m != 0.5])) if len(data) > 1 else []
    base = {i: data[0.5][i] for i in ids if i in data[0.5]}
    out = {"plane_item": "MCORE-266", "pairs": len(base), "study_only": True,
           "note": "plan_margin_mm stays 0.5 mm; it changes only from bench tracking data (MCORE-273)", "by_margin": {}}
    for m in MARGINS:
        if m not in data:
            continue
        rs = [data[m][i] for i in base if i in data[m]]
        planned = [r for r in rs if r["status"] != "no_start"]
        ok = [r for r in planned if r["status"] == "ok"]
        both = [i for i in base if i in data[m] and data[m][i]["status"] == "ok" and base[i]["status"] == "ok"]
        ratio = [data[m][i]["ref_s"] / base[i]["ref_s"] for i in both if base[i].get("ref_s")]
        out["by_margin"][f"{m:g}"] = {
            "pairs": len(rs), "usable_share": round(len(ok) / max(1, len(planned)), 4),
            "planner_failure_rate": round(sum(r["status"] == "plan_failed" for r in planned) / max(1, len(planned)), 4),
            "proof_failed": sum(r["status"] == "proof_failed" for r in planned),
            "plan_s_mean": round(st.mean(r["plan_s"] for r in planned), 2) if planned else None,
            "path_time_ratio_median": round(st.median(ratio), 4) if ratio else None,
            "path_time_ratio_p90": round(sorted(ratio)[int(0.9 * (len(ratio) - 1))], 4) if ratio else None,
            "min_margin_mm": min((r["proof"]["min_margin_mm"] for r in ok if r.get("proof") and
                                  r["proof"].get("min_margin_mm") is not None), default=None)}
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, indent=1))
    print(OUT, json.dumps(out["by_margin"]))


def plot(out_png: Path) -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    d = json.loads(OUT.read_text())
    bm = d["by_margin"]
    ms = [float(m) for m in bm]
    fig, ax = plt.subplots(1, 3, figsize=(15, 4.4))
    ax[0].plot(ms, [100 * v["usable_share"] for v in bm.values()], "o-", color="#2e7d32",
               label="usable (planned + proven)")
    ax[0].plot(ms, [100 * v["planner_failure_rate"] for v in bm.values()], "s-", color="#c62828",
               label="planner failure")
    ax[0].set(xlabel="plan margin [mm]", ylabel="% of pairs", title=f"{d['pairs']} training pairs", ylim=(0, 102))
    ax[0].legend(fontsize=7)
    ax[1].plot(ms, [v["path_time_ratio_median"] or float("nan") for v in bm.values()], "o-", color="#1565c0",
               label="median")
    ax[1].plot(ms, [v["path_time_ratio_p90"] or float("nan") for v in bm.values()], "^--", color="#64b5f6",
               label="p90")
    ax[1].set(xlabel="plan margin [mm]", ylabel="path time / path time at 0.5 mm",
              title="path time (cell timing law), pairs usable at both")
    ax[1].legend(fontsize=7)
    ax[2].bar([f"{m:g}" for m in ms], [v["plan_s_mean"] or 0 for v in bm.values()], color="#8e24aa")
    ax[2].set(xlabel="plan margin [mm]", ylabel="s", title="planning time per pair (mean)")
    fig.suptitle("MCORE-266 · plan-margin study (study only: twin.yaml rules.plan_margin_mm stays 0.5 mm until the "
                 "bench measures tracking, MCORE-273)", fontsize=10)
    fig.tight_layout()
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=100)
    print(out_png, f"{out_png.stat().st_size / 1e3:.0f} kB")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--collect", action="store_true")
    ap.add_argument("--work", type=Path, default=PKG.parents[6] / ".work" / "p4" / "refs")
    ap.add_argument("--plot", action="store_true")
    ap.add_argument("--out", type=Path, default=PKG / "img" / "p4_margin_study.png")
    a = ap.parse_args()
    if a.collect:
        collect(a.work)
    if a.plot:
        plot(a.out)


if __name__ == "__main__":
    main()
