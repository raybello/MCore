#!/usr/bin/env python3
"""Phase 4 tracking study: drive models against SW-ORC's 0.5 mm plan margin, and the reference margins (MCORE-266).

Plane: [MCORE-266](https://plane.raybello.com/voltpak/browse/MCORE-266/) (SW-ORC)

**Simulation** (PhysX). Every number here is a simulation result until the 04-build bench measures the real B601-DM
(ARM-INT design Q10, SW-ORC design Q13).

``--collect`` (on RBPC, after the studies ran) gathers the per-body summaries of each study's ``tracking.json``
(``p4_tracking.py``: cross-track deviation of the executed path from the commanded polyline) and the distribution of
the references' smallest margin above their twin rules (the reference store, native interval proof) into
``runs/p4/studies/tracking_study.json``. ``--plot`` (CPU, CI) draws ``img/p4_tracking_study.png`` from that file:
left, the worst and p99 deviation per drive model; right, the share of training references that already keep a
margin M, with the tracking budgets of the exact and the mismatched model marked. A wider planner margin would
re-plan the rest; the native planner's margin is a C++ constant today (``core.cpp`` ``PLAN_MARGIN``).

    C:\\venvs\\mcore-isaac\\Scripts\\python.exe scripts\\p4_tracking_study.py --collect --work .work\\p4
    python scripts/p4_tracking_study.py --plot
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

PKG = Path(__file__).resolve().parents[2]
OUT = PKG / "runs" / "p4" / "studies" / "tracking_study.json"
# (label, run directory under .work/p4, drive, model, what ran)
STUDIES = (
    ("50 ms step target", "trk_test", "position step every policy step, gravity FF", "exact", "Gen 1 policy, 16 ep."),
    ("ramp + velocity target", "nom_1.0", "position ramp over the substeps + velocity target, gravity FF", "exact",
     "nominal, full speed, 22 ep."),
    ("+ inverse-dynamics FF", "ffclip", "+ inverse-dynamics feedforward, clipped to the effort limits", "exact",
     "nominal, full speed, 22 ep."),
    ("+ acceleration limits (final)", "acc2_g1", "+ path 2 rad/s^2, corner 0.10 rad/s, offset rate limits", "exact",
     "nominal, full speed, 22 ep."),
    ("final, Gen 3 DR", "mis_g3", "final", "FF +-15 % / payload +-10 %, plant friction / damping +-25 %",
     "nominal, full speed, 66 ep."),
    ("final, Gen 3 DR, 25 % speed", "mis_slow", "final", "FF +-15 % / payload +-10 %, plant DR",
     "nominal, 25 % speed, 66 ep. (cycle 8.0 s)"),
    ("final, plant DR only", "iso_ffoff_plon", "final", "exact FF, plant friction / damping +-25 %",
     "nominal, full speed, 66 ep."),
    ("final, FF error only", "iso_ffon_ploff", "final", "FF +-15 % / payload +-10 %", "nominal, full speed, 66 ep."),
    ("+ integral 5/s, FF error", "int_g3_ffon", "final + integral action Ki = 5 Kp (rejected)",
     "FF +-15 % / payload +-10 %, plant DR", "nominal, full speed, 66 ep."),
    ("+ integral 5/s, exact", "int_g1_ffoff", "final + integral action Ki = 5 Kp (rejected)", "exact",
     "nominal, full speed, 66 ep."),
)
MARGINS = (0.0, 0.5, 1.0, 2.0, 3.0, 4.0, 6.0, 8.0)


def collect(work: Path, store: Path) -> None:
    rows = []
    for label, d, drive, model, what in STUDIES:
        t = work / d / "tracking.json"
        if not t.exists():
            continue
        s = json.loads(t.read_text())["summary"]
        rows.append({"label": label, "run": d, "drive": drive, "model": model, "episodes": what,
                     "max_mm": max(v["max"] or 0.0 for v in s.values()),
                     "p99_mm": max(v["p99"] or 0.0 for v in s.values()),
                     "corner_max_mm": max((v["corner_max"] or 0.0) for v in s.values()),
                     "by_body": {b: {k: v[k] for k in ("max", "p99", "median", "corner_max")} for b, v in s.items()}})
    refs = [json.loads(x) for x in store.read_text().splitlines() if x.strip()]
    ok = [r for r in refs if r["status"] == "ok" and r["proof"]["min_margin_mm"] is not None]
    share = {f"{m:g}": round(sum(r["proof"]["min_margin_mm"] >= m for r in ok) / len(ok), 4) for m in MARGINS}
    out = {"plane_item": "MCORE-266", "simulation": "PhysX; the real B601-DM is not measured (ARM-INT Q10)",
           "plan_margin_mm": 0.5, "studies": rows,
           "references": {"store": store.name, "count": len(ok), "share_keeping_margin_mm": share,
                          "note": "share of the training references (native interval proof) whose smallest margin "
                                  "above every twin rule is at least M; the rest would need re-planning"}}
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, indent=1))
    print(OUT, json.dumps(share))


def plot(out_png: Path) -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    d = json.loads(OUT.read_text())
    rows = d["studies"]
    fig, ax = plt.subplots(1, 2, figsize=(16, 5.2), gridspec_kw={"width_ratios": [1.5, 1]})
    y = range(len(rows))
    ax[0].barh([i + 0.2 for i in y], [r["max_mm"] for r in rows], 0.4, color="#0d47a1", label="worst episode")
    ax[0].barh([i - 0.2 for i in y], [r["p99_mm"] for r in rows], 0.4, color="#64b5f6", label="p99 episode")
    for i, r in enumerate(rows):
        ax[0].text(r["max_mm"] * 1.15, i + 0.2, f"{r['max_mm']:.3g} mm", va="center", fontsize=7)
    ax[0].axvline(d["plan_margin_mm"], color="#e53935", ls="--", label="SW-ORC plan margin 0.5 mm")
    ax[0].set_xscale("log")
    ax[0].set_yticks(list(y), [f"{r['label']}\n({r['model']})" for r in rows], fontsize=7)
    ax[0].invert_yaxis()
    ax[0].set(xlabel="largest cross-track deviation, link or TCP [mm] (log)",
              title="drive model: executed vs commanded path (simulation, PhysX)")
    ax[0].legend(fontsize=7, loc="lower right")
    sh = d["references"]["share_keeping_margin_mm"]
    ms = [float(m) for m in sh]
    ax[1].plot(ms, list(sh.values()), "o-", color="#2e7d32")
    budgets = {r["label"]: r["p99_mm"] for r in rows if r["label"] in ("+ acceleration limits (final)",
                                                                        "final, Gen 3 DR")}
    for (lab, b), col in zip(budgets.items(), ("#1565c0", "#e53935")):
        ax[1].axvline(b, color=col, ls=":", label=f"tracking p99: {lab} {b:.2f} mm")
    ax[1].set(xlabel="reference margin M above every twin rule [mm]", ylabel="share of training references",
              title=f"{d['references']['count']} planned references keeping margin M", ylim=(0, 1.02))
    ax[1].legend(fontsize=7)
    fig.suptitle("MCORE-266 · tracking study (SIMULATION: PhysX; the real B601-DM is unmeasured, ARM-INT Q10)",
                 fontsize=10)
    fig.tight_layout()
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=100)
    print(out_png, f"{out_png.stat().st_size / 1e3:.0f} kB")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--collect", action="store_true")
    ap.add_argument("--work", type=Path, default=PKG.parents[6] / ".work" / "p4")
    ap.add_argument("--store", type=Path, default=None)
    ap.add_argument("--plot", action="store_true")
    ap.add_argument("--out", type=Path, default=PKG / "img" / "p4_tracking_study.png")
    a = ap.parse_args()
    if a.collect:
        collect(a.work, a.store or a.work / "refs" / "store_train.jsonl")
    if a.plot:
        plot(a.out)


if __name__ == "__main__":
    main()
