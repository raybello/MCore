#!/usr/bin/env python3
"""Gap plot of the margin-bound gate's margin: GPU margin against the native twin's, per pose (MCORE-274).

Plane: [MCORE-274](https://plane.raybello.com/voltpak/browse/MCORE-274/) (SW-ORC),
[MCORE-266](https://plane.raybello.com/voltpak/browse/MCORE-266/) (SW-ORC)

The gate (``TransitCore.gate_rad``) needs the GPU margin to be a lower bound on the native twin's, less a measured gap.
``twin-native/bench/margin_gap.py --poses-out`` writes, per pose (the 278 Gen 1 held-out references at 1.5 deg and the
random poses across the cell), the GPU margin, the margin the twin reports (screen lower bounds where a pair clears its
rule) and the margin on the twin's model distances (exact). ``--compact`` reduces that file to the committed
``benchmarks/p4_margin_gap_points.json`` (every pose with a positive gap or a margin under 30 mm, a fixed-seed sample
of the rest); the plot reads only the committed file, so CI (cell-render) regenerates it on CPU. ``--r100`` adds the
GPU margins of the same poses with the evaluator's refine margin at 100 mm (``TransitConfig.gate_refine_mm``; at the
default 5 mm, pairs are exact only up to rule + 5 mm and the margin is capped near there).

    python scripts/p4_margin_gap_plot.py --compact <poses_full.json> [--r100 <poses_r100_full.json>]   # RBPC
    python scripts/p4_margin_gap_plot.py [--out img/p4_margin_gap.png]          # plot (CI)

It also writes the MCORE-274 Plane comment, ``docs/plane-updates/MCORE-274/comment.html`` (the coordinator posts it:
Plane is not reachable from RBPC), from the committed benchmark files and the Gen 1 re-gate summaries.
"""
from __future__ import annotations

import argparse
import json
import random
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

SCRIPTS_DIR = Path(__file__).resolve().parents[1]
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))
PKG = Path(__file__).resolve().parents[2]
POINTS = PKG / "benchmarks" / "p4_margin_gap_points.json"
SUMMARY = PKG / "benchmarks" / "p4_margin_gap.json"
KEEP_BELOW_MM = 5.0
SAMPLE = 4000


def compact(src: Path, r100: Path | None = None) -> None:
    d = json.loads(src.read_text())
    c = d["cols"]
    ix = {k: c.index(k) for k in c}
    h = json.loads(r100.read_text()) if r100 else None
    keep, rest = [], []
    for n, r in enumerate(d["rows"]):
        if r[ix["gpu"]] is None or r[ix["exact"]] is None:
            continue
        g = [r[ix["gpu"]] - r[ix["exact"]], r[ix["gpu"]] - r[ix["reported"]]]
        gs = (r[ix["gpu_self"]] - r[ix["exact_self"]]) if None not in (r[ix["gpu_self"]], r[ix["exact_self"]]) \
            else None
        row = [r[ix["random"]]] + [None if r[ix[k]] is None else round(r[ix[k]], 3) for k in
                                   ("gpu", "reported", "exact", "gpu_self", "reported_self", "exact_self")]
        pos = g[0] > 0 or (gs is not None and gs > 0)   # the deciding pairs are kept where the exact gap is positive
        row += [r[ix["gpu_cls"]], r[ix["pair"]] if pos else "", r[ix["pair_self"]] if pos else ""]
        hr = h["rows"][n] if h else None
        row += [None if hr is None or hr[ix["gpu"]] is None else round(hr[ix["gpu"]], 3),
                None if hr is None or hr[ix["gpu_self"]] is None else round(hr[ix["gpu_self"]], 3)]
        if max(g) > 0 or (gs is not None and gs > 0) or \
                min(r[ix["exact"]], r[ix["exact_self"]] or 1e9) < KEEP_BELOW_MM:
            keep.append(row)
        else:
            rest.append(row)
    random.Random(274).shuffle(rest)
    out = {"plane_item": "MCORE-274", "source": "twin-native/bench/margin_gap.py --poses-out", "poses": len(d["rows"]),
           "kept": f"every pose with a positive gap or a margin under {KEEP_BELOW_MM:g} mm, {SAMPLE} of the rest",
           "cols": ["random", "gpu", "reported", "exact", "gpu_self", "reported_self", "exact_self", "gpu_cls", "pair",
                    "pair_self", "gpu_r100", "gpu_self_r100"], "rows": keep + rest[:SAMPLE]}
    POINTS.write_text(json.dumps(out, separators=(",", ":")))
    print(POINTS, len(out["rows"]), "of", out["poses"], "poses")


def plot(out: Path) -> None:
    d = json.loads(POINTS.read_text())
    s = json.loads(SUMMARY.read_text())
    c = {k: i for i, k in enumerate(d["cols"])}
    rows = d["rows"]
    fig, ax = plt.subplots(1, 3, figsize=(17, 5.6))
    for k, (gk, nk, title, sub) in enumerate((("gpu", "exact", "static pairs (gate: margin - gap)", "static"),
                                              ("gpu_self", "exact_self", "self pairs (gate: (margin - gap) / 2)",
                                               "self"))):
        a = ax[k]
        for rnd, col, lab in ((0, "#1565c0", "held-out references"), (1, "#fb8c00", "random cell poses")):
            pts = [(r[c[nk]], r[c[gk]]) for r in rows if r[c["random"]] == rnd and None not in (r[c[nk]], r[c[gk]])]
            if pts:
                a.scatter([p[0] for p in pts], [p[1] for p in pts], s=4, alpha=0.4, color=col, label=lab, lw=0)
        hk = "gpu_r100" if gk == "gpu" else "gpu_self_r100"
        if hk in c:
            pts = [(r[c[nk]], r[c[hk]]) for r in rows if None not in (r[c[nk]], r[c[hk]])]
            if pts:
                a.scatter([p[0] for p in pts], [p[1] for p in pts], s=3, alpha=0.25, color="#43a047", lw=0,
                          label="refine 100 mm (all poses)")
        lim = (-12, 80)
        a.plot(lim, lim, color="k", lw=0.8, label="GPU = native (exact)")
        sm = s[sub]["subtract_mm"]
        a.plot(lim, [x + sm for x in lim], color="#e53935", lw=0.8, ls="--", label=f"+ subtracted gap {sm:.2f} mm")
        a.set_xlim(*lim)
        a.set_ylim(*lim)
        a.set_xlabel("native twin margin, model distances (mm)")
        a.text(0.98, 0.02, "below the line: GPU under-states (safe)\nblue/orange: refine 5 mm (default)",
               transform=a.transAxes, ha="right", va="bottom", fontsize=8, color="#555")
        a.set_ylabel("GPU evaluator margin (mm)")
        a.set_title(f"{title}\nmax gap {s[sub]['max_gap_mm']:+.2f} mm, p99 {s[sub]['p99_gap_mm']:+.2f} mm, "
                    f"{100 * s[sub]['share_positive']:.2f} % positive", fontsize=10)
        a.grid(alpha=0.3)
        a.legend(fontsize=8, loc="upper left")
    a = ax[2]
    bins = [x * 0.5 for x in range(-80, 41)]
    for key, col, lab in (("reported", "#9e9e9e", "GPU - reported (old bench, two lower bounds)"),
                          ("exact", "#1565c0", "GPU - exact (MCORE-274)")):
        g = [r[c["gpu"]] - r[c[key]] for r in rows if None not in (r[c["gpu"]], r[c[key]])]
        a.hist([min(max(x, bins[0]), bins[-1]) for x in g], bins=bins, color=col, alpha=0.55, label=lab, log=True)
    a.axvline(0, color="k", lw=0.8)
    a.set_xlabel("gap, static pairs (mm); right of 0 = GPU over-states")
    a.set_ylabel("poses (committed sample, log)")
    old = s["reported"]["static"]["max_gap_mm"]
    a.set_title(f"static gap: reported {old:+.1f} mm max (artifact) vs exact {s['static']['max_gap_mm']:+.2f} mm",
                fontsize=10)
    a.legend(fontsize=8)
    a.grid(alpha=0.3)
    fig.suptitle(f"Provable gate margin, GPU vs native twin: {s['references']} references at {s['step_deg']} deg + "
                 f"{s['random_poses']} random poses ({d['poses']} poses; MCORE-274)", fontsize=11)
    fig.tight_layout()
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, dpi=100)
    print(out)


RUNS = PKG / "runs" / "p4"
BRANCH_RAW = "https://raw.githubusercontent.com/raybello/MCore/main/"   # the coordinator posts after the merge


def _run(name: str) -> dict | None:
    f = RUNS / name / "eval_summary.json"
    if not f.exists():
        return None
    d = json.loads(f.read_text())
    s, m = d["summary"], d["meta"]
    return {"refine": m.get("gate_refine_mm", 5.0), "gap": m.get("gate_gap_mm"), "ok": s["success"],
            "red": s["native_red"], "amber": s["native_amber"], "cycle": s["cycle_s_mean"],
            "active": s.get("gate_active_share"), "bound": s.get("gate_bound_deg"), "n": s["episodes"],
            "iv": s["intervals"], "bis": s["bisected_intervals"], "speed": (s.get("vs_planner") or {}).get(
                "speedup_median")}


def plane_comment() -> Path:
    from p4_report import PLANE, REL, ROOT, to_html
    s = json.loads(SUMMARY.read_text())
    h = json.loads((PKG / "benchmarks" / "p4_margin_gap_refine100.json").read_text()) \
        if (PKG / "benchmarks" / "p4_margin_gap_refine100.json").exists() else None
    rep = s["reported"]
    L = [f"[MCORE-274]({PLANE.format('MCORE-274')}) (SW-ORC, from [MCORE-266]({PLANE.format('MCORE-266')})): the "
         "GPU margin of the margin-bound gate against the native twin.", "",
         "## Root cause", "",
         "Not a GPU status false negative. Where a pair clears its rule on a conservative screen, the twin reports the "
         "screen's value: a link's check hull (`Twin._link_pair`), a tool's broadphase envelope, a self pair's hull or "
         "coarse mesh. Those are lower bounds, so the twin's status is right (amber or red only when the model "
         "distance is under the rule), but the first gap bench compared the GPU margin with them: two lower bounds. "
         f"Worst pose ({rep['static']['worst']['ref']} #{rep['static']['worst']['pose_index']}): the twin reports "
         "link2 to the ARM-INT P08 park cradle head at 12.11 mm against the 10 mm rule (margin +2.11 mm, ok); the "
         "vendor mesh is 32.04 mm away; the GPU's 18.4 mm margin (28.4 mm) is a valid lower bound.", "",
         "## Fix", "",
         "`twin-native/bench/margin_gap.py` now compares the GPU margin with the twin's model distances (every pair "
         "that can hold the pose minimum refined: point model and vendor mesh for links, the vendor mesh alone at the "
         "park cradle, a tool's point model, the self pair's link meshes). Poses: the 278 Gen 1 held-out "
         f"references at {s['step_deg']} deg plus {s['random_poses']:,} random poses across the cell (a reference "
         "pose, every joint moved up to 25 deg, in its scene).", "",
         "| | poses | static max gap | static p99 | static positive | self max gap | subtracted (static / self) |",
         "|---|---|---|---|---|---|---|",
         f"| first bench (reported values) | {rep['static']['poses']:,} | {rep['static']['max_gap_mm']:+.2f} mm | "
         f"{rep['static']['p99_gap_mm']:+.2f} mm | {100 * rep['static']['share_positive']:.1f} % | "
         f"{rep['self']['max_gap_mm']:+.2f} mm | 16.4 / 4.8 mm |",
         f"| exact, refine 5 mm (default) | {s['static']['poses']:,} | {s['static']['max_gap_mm']:+.3f} mm | "
         f"{s['static']['p99_gap_mm']:+.3f} mm | {100 * s['static']['share_positive']:.1f} % | "
         f"{s['self']['max_gap_mm']:+.2f} mm | 0.1 / 0 mm |"]
    if h:
        L.append(f"| exact, refine 100 mm | {h['static']['poses']:,} | {h['static']['max_gap_mm']:+.3f} mm | "
                 f"{h['static']['p99_gap_mm']:+.3f} mm | {100 * h['static']['share_positive']:.1f} % | "
                 f"{h['self']['max_gap_mm']:+.2f} mm | 0.1 / 0 mm |")
    L += ["", "Positive static gaps are float rounding (<= 0.03 mm); the gate subtracts 0.1 mm (rounded up). Self "
          "pairs: the GPU is below native everywhere.", "",
          f"![GPU vs native margin]({BRANCH_RAW}{REL}/img/p4_margin_gap.png)", "",
          "## Gen 1 re-gated (same 278 legs, model_148)", "",
          "| run | refine | gap | success | red / amber | cycle | gate active | intervals / bisected |",
          "|---|---|---|---|---|---|---|---|"]
    for name, lab in (("gen1_gap16", "accepted (first gaps)"), ("gen1", "re-gate, exact gaps"),
                      ("gen1_refine100", "re-gate, refine 100 mm (study)")):
        r = _run(name)
        if r:
            L.append(f"| {lab} | {r['refine']:g} mm | {r['gap']} mm | {100 * r['ok']:.2f} % | {r['red']} / "
                     f"{r['amber']} | {r['cycle']:.2f} s | {100 * (r['active'] or 0):.1f} % | {r['iv']:,} / "
                     f"{r['bis']:,} |")
    gc = RUNS / "gen1" / "gate_check.json"
    if gc.exists():
        g = json.loads(gc.read_text())
        L += ["", "Gate inequality at every interval-proof sub-sample of the re-gate "
              f"(`twin-native/bench/gate_check.py`, "
              f"S |d| <= min(m_static, m_self / 2) on the twin's model distances): {g['subsamples']:,} sub-samples, "
              f"**{g['violations']} violations**, smallest slack {g['min_slack_mm']:+.3f} mm. On the reported "
              f"(lower-bound) margins {g.get('violations_on_reported_margins', 0)} sub-samples fail; all "
              "clear on the model distances."]
    L += ["", "**The gate is a bound at the sampled profile points only (every 1.5 deg), not between them.** "
          "Counterexample, refine 100 mm with the per-pair self bound: on recipe-0018 the exact static margin drops "
          "from 3.4 to 2.2 mm within 0.2 deg of path under a 0.05 deg offset. The check on model distances fails on "
          "7 episodes (140 sub-samples, worst -0.91 mm). The Gen 1 and Gen 2 safety results rest on the native "
          "grading with the interval proof, not on the gate. No Lipschitz correction: the residual is gone from Gen "
          "3 (owner decision, speed only)."]
    L += ["", "Refine 100 mm (GPU rollouts, same 278 legs, not natively graded): cycle 4.82 s, gate active 100 %, "
          "median largest offset 0.016 deg against 0.012 deg at 5 mm."]
    L += ["", "The gate is active (bound under half the 3 deg residual) on every step in all runs. Two limits, neither "
          "the gap: (1) the evaluator refines pairs only up to rule + 5 mm, above that its margin is a lower bound "
          "near "
          "the threshold, so the profile is capped (most poses 5-40 mm against native up to 70 mm); refine 100 mm "
          "removes that (`TransitConfig.gate_refine_mm`, default 5); (2) the self margin includes SELF_NEAR, the "
          "i / i+2 link pairs at a 0 mm rule that sit 0.6-7 mm apart by construction, bounded with the global "
          "2 S = 126 mm/deg: the effective margin is 0.2-3.6 mm, an offset under ~0.03 deg. A per-pair relative "
          "bound (only the joints between the two links move them apart) is the lever.", "",
          "## Per-pair self bound (before Gen 3)", "",
          "S_pair = sum over the joints between the two bodies of (rigid link offsets from O_j to the far body's link) "
          "+ (the far body's vertex radius + deviation); 0 on the same link; 2 S where not tabled "
          "(`twin-native/bench/gate_bound.py`). Random-pose check: 2,000 samples, 54 pairs, worst ratio 0.981, "
          "rigid pairs 0 mm. Gen 1 re-gate, GPU rollouts on the same 278 legs:", "",
          "| refine | self bound | gate active | max offset p50 / p90 / max | cycle |", "|---|---|---|---|---|",
          "| 5 mm | global 2 S | 100 % | 0.012 / 0.017 / 0.023 deg | 4.82 s |",
          "| 100 mm | global 2 S | 100 % | 0.016 / 0.023 / 0.030 deg | 4.82 s |",
          "| 5 mm | per pair | 100 % | 0.056 / 0.113 / 0.214 deg | 4.82 s |",
          "| 100 mm | per pair | 100 % | 0.216 / 0.342 / 0.383 deg | 4.815 s |", "",
          "Still active on every step: an inactive gate (>= 1.5 deg) needs about 94 mm of margin, and the cell's "
          "static clearance along the references has a median of about 36 mm; the cycle (4.82 s against 4.75 s at "
          "zero offset) comes from the speed output. Question for the owner before Gen 3: keep only the speed "
          "output.", "",
          f"Source: `{REL}/benchmarks/p4_margin_gap.json`, `p4_margin_gap_refine100.json`, `runs/p4/gen1*/`; "
          "image `scripts/p4_margin_gap_plot.py` (CI cell-render)."]
    up = ROOT / "docs" / "plane-updates" / "MCORE-274"
    up.mkdir(parents=True, exist_ok=True)
    (up / "comment.html").write_text(to_html(L), encoding="utf-8")
    return up / "comment.html"


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--compact", type=Path, help="full per-pose file of margin_gap.py --poses-out")
    ap.add_argument("--r100", type=Path, help="full per-pose file of the refine-100 GPU margins (same poses)")
    ap.add_argument("--out", type=Path, default=PKG / "img" / "p4_margin_gap.png")
    a = ap.parse_args()
    if a.compact:
        compact(a.compact, a.r100)
    plot(a.out)
    print(plane_comment())


if __name__ == "__main__":
    main()
