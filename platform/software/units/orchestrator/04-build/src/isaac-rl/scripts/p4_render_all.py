#!/usr/bin/env python3
"""Regenerate every Phase 4 visual and report from the committed run summaries (MCORE-266; CI entry point).

Plane: [MCORE-266](https://plane.raybello.com/voltpak/browse/MCORE-266/) (SW-ORC)

* ``--cpu`` (cell-render job, ubuntu): ``img/p4_vacuum_envelope.png`` (p4_vacuum_envelope.py),
  ``img/p4_gen0_stall.png`` (p4_stall.py: the stalled run, ``benchmarks/p4_straight_baseline.json`` and
  ``benchmarks/p4_refs_summary.json``), ``img/p4_gen<g>_tracking.png`` (p4_tracking.py --plot),
  ``img/p4_tracking_study.png`` (p4_tracking_study.py --plot, from ``runs/p4/studies/tracking_study.json``),
  ``img/p4_training_curves.png`` and ``img/p4_training_diagnostics.png`` (p4_plots.py over ``runs/p4/gen*``), the
  gate report, the MkDocs page and the Plane update files (p4_report.py).
* ``--gifs`` (isaac-rl-visuals job, RBPC GPU; also runs on CPU, slower): ``img/p4_gen<g>_rollouts.gif`` from each
  generation's committed ``rollouts.json`` and native verdicts (p4_rollout_gif.py).

Nothing retrains: training is summarised in ``runs/p4/`` by p4_publish_run.py, the reference store in
``benchmarks/p4_refs_summary.json`` by ``twin-native/bench/p4_refs.py summary`` (planning takes CPU-hours; CI
re-renders from the summary). ``benchmarks/p4_straight_baseline.json`` is re-measured on the RBPC GPU
(p4_straight_baseline.py, isaac-rl-visuals).

    python scripts/p4_render_all.py --cpu
"""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
PKG = HERE.parent
RUNS = PKG / "runs" / "p4"


def run(*args: str) -> None:
    print("+", " ".join(args), flush=True)
    subprocess.run([sys.executable, *args], cwd=PKG, check=True)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--cpu", action="store_true")
    ap.add_argument("--gifs", action="store_true")
    a = ap.parse_args()
    gens = sorted((p for p in RUNS.glob("gen*") if p.name[3:].isdigit() and (p / "metrics.jsonl").exists()),
                  key=lambda p: int(p.name[3:]))
    if a.cpu:
        run("-m", "mcore_isaac_rl.cli", "docs", "generate")
        run("scripts/p4_vacuum_envelope.py")
        if (RUNS / "gen0_stall" / "metrics.jsonl").exists():
            run("scripts/studies/p4_stall.py")
        if gens:
            run("scripts/p4_plots.py", "--runs", *[str(p) for p in gens], "--out", "img/p4_training_curves.png")
        if (RUNS / "gen1_v1_failed" / "eval_summary.json").exists():
            run("scripts/studies/p4_gate_compare.py")
        if (RUNS / "studies" / "margin_study.json").exists():
            run("scripts/studies/p4_margin_study.py", "--plot")
        if (PKG / "benchmarks" / "p4_tilt_exposure.json").exists():
            run("scripts/studies/p4_tilt_exposure.py")
        if (PKG / "benchmarks" / "p4_ff_study.json").exists():
            run("scripts/studies/p4_ff_study.py")
        if (PKG.parents[2] / "02-design" / "calcs" / "plan_clearance_margin.data.json").exists():
            run("scripts/studies/p4_tracking_envelope.py")   # the SW-ORC plan clearance margin's DR envelope (Q18)
        if (RUNS / "gen2_regate" / "summary.json").exists():
            run("scripts/studies/p4_gen2_regate.py")
        for f in sorted((PKG / "benchmarks").glob("p4_timing_*.json")):   # policy vs TOPP-RA baseline
            run("scripts/studies/p4_timing_plot.py", "--tag", f.stem[len("p4_timing_"):])
        if (PKG / "benchmarks" / "p4_margin_gap_points.json").exists():
            run("scripts/studies/p4_margin_gap_plot.py")
        if (RUNS / "studies" / "tracking_study.json").exists():
            run("scripts/studies/p4_tracking_study.py", "--plot")
        for p in gens:
            if (p / "tracking.json").exists():
                run("scripts/p4_tracking.py", "--plot", str(p / "tracking.json"))
        run("scripts/p4_report.py")
    if a.gifs:
        for p in gens:
            if (p / "rollouts.json").exists():
                g = p.name[3:]
                run("scripts/p4_rollout_gif.py", str(p / "rollouts.json"), "--native", str(p / "eval_summary.json"),
                    "--out", f"img/p4_gen{g}_rollouts.gif")


if __name__ == "__main__":
    main()
