"""Re-report every earlier GPU success under the corrected flag (MCORE-266, coordinator 2026-12-21).

The GPU success flag was "at the goal" only (``TransitCore`` before the fix), so an episode with a twin violation or
a red at some step still counted as a success: 251 of the 252 Gen 3 policy episodes with a violation, k3823 among
them. The fixed flag (``TransitCore.clean_episode``) requires no violation and no red anywhere in the episode. The
stored episode files predate the fix, so the new value is recomputed from their own per-episode ``violation`` and
``red`` statistics; nothing is re-run.

Native-checked numbers (the Gen 0-2 gates, ``policy_eval.py``) never used the GPU flag: their success already
requires no violation. They are listed beside the GPU numbers as the check.

    python scripts/p4_success_rereport.py            # reads .work/p4, writes runs/p4/success_rereport.json + .md
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

PKG = Path(__file__).resolve().parents[2]
REPO = PKG.parents[6]
WORK = REPO / ".work" / "p4"

# (label, episodes file under .work/p4, where the old number is reported)
RUNS = [
    ("Gen 0 gate (model_99, 194 legs, runs/p4/gen0)", "gen0/eval_v4",
     "isaac-rl README Gen 0; isaac-sim-rl-training.md"),
    ("Gen 1 first policy, failed gate (model_348, runs/p4/gen1_v1_failed)", "gen1_v1_failed/eval",
     "README Gen 1; training page"),
    ("Gen 1 zero offsets (runs/p4/gen1_nominal)", "gen1_v1_failed/eval_nominal", "README Gen 1; training page"),
    ("Gen 1 gate, heuristic 10 mm gate (runs/p4/gen1_heuristic_gate)", "gen1/eval", "README Gen 1 (99.64 %)"),
    ("Gen 1 gate, gap 16 mm (runs/p4/gen1_gap16)", "gen1/eval_provable2", "README MCORE-274"),
    ("Gen 1 gate, MCORE-274 exact gap 5 mm, per pair", "gen1/eval_m274_r5pair", "README MCORE-274 table"),
    ("Gen 1 gate, MCORE-274 exact gap 100 mm, per pair", "gen1/eval_m274_r100pair", "README MCORE-274 table"),
    ("Gen 1 gate, MCORE-274 exact gap 5 mm, global S (runs/p4/gen1, accepted)", "gen1/eval_m274_r5",
     "README Gen 1 and MCORE-274 table; training page"),
    ("Gen 1 gate, MCORE-274 exact gap 100 mm, global S", "gen1/eval_m274_r100", "README MCORE-274 table"),
    ("TOPP-RA baseline, Gen 1 legs (278/278)", "baseline/gen1_play", "README baseline; ADR-0025 amendment"),
    ("TOPP-RA baseline, Gen 1 legs, strict corners", "baseline/gen1_play_strict", "README baseline"),
    ("TOPP-RA baseline, Gen 2 legs", "baseline/gen2_play", "README baseline"),
    ("Gen 2 gate, first 116 legs (runs/p4/gen2_first116)", "gen2/gate", "README Gen 2 (first116)"),
    ("Gen 2 re-gate, vacuum on (152 legs, runs/p4/gen2)", "gen2/gate2", "README Gen 2 regime; training page"),
    ("Gen 2 re-gate, vacuum loss", "gen2/gate2_loss", "README Gen 2 regime"),
    ("Gen 2 re-gate, gravity only", "gen2/gate2_grav", "README Gen 2 regime"),
    ("Gen 2 legs, safe stop (vacuum loss)", "safestop_gen2legs", "README safe stop table"),
    ("Gen 3 split gate, policy (model_449, floor off)", "gen3/gate/policy", "coordinator report 2026-12-21"),
    ("Gen 3 split gate, TOPP control (floor off)", "gen3/gate/control", "coordinator report 2026-12-21"),
    ("Gen 3 split gate, policy (floor on)", "gen3/gate_floor/policy", "coordinator report 2026-12-21"),
    ("Gen 3 split gate, TOPP control (floor on)", "gen3/gate_floor/control", "coordinator report 2026-12-21"),
    ("Gen 4 split gate, policy (model_749, seed 9466)", "gen4/gate/policy", "coordinator report 2026-12-21"),
    ("Gen 4 split gate, TOPP control (seed 9466)", "gen4/gate/control", "coordinator report 2026-12-21"),
    ("Drive study: integral Gen 3 legs, feedforward on", "int_g3_ffon", "README drive study"),
    ("Drive study: feedforward on, plant model error", "iso_ffon_ploff", "README drive study"),
]


sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from p4_gate_split import gpu_ok, gpu_pass, lost  # noqa: E402  (the one definition of the corrected flag)


def row(label: str, rel: str, where: str) -> dict | None:
    d = WORK / rel
    f = d / "episodes.json"
    if not f.exists():
        return None
    E = json.loads(f.read_text())["episodes"]
    o = [e["outcome"] for e in E]
    n = len(o)
    old = sum(x["success"] > 0 for x in o)
    new = sum(gpu_ok(e) for e in E)
    G = [e for e in E if not lost(e)]
    r = {"label": label, "run": rel, "reported_in": where, "episodes": n,
         "gpu_success_old": old, "gpu_success_new": new,
         "gpu_rate_old": round(old / max(1, n), 5), "gpu_rate_new": round(new / max(1, n), 5),
         "gpu_violation": sum(x["violation"] > 0 for x in o), "gpu_red": sum(x["red"] > 0 for x in o),
         "gated_episodes": len(G),
         "gated_old": sum(e["outcome"]["success"] > 0 for e in G),
         "gated_new": sum(gpu_ok(e) for e in G),
         "gpu_unresolved_new": sum(gpu_ok(e) and not gpu_pass(e) for e in E)}
    nf = d / "native.json"
    if nf.exists():
        rows = json.loads(nf.read_text())["episodes"]
        r["native_graded"] = len(rows)
        r["native_success"] = sum(bool(x["success"]) for x in rows)
        r["native_red"] = sum(x.get("native_status") == "red" for x in rows)
    return r


def md(rows: list[dict]) -> str:
    out = ["| Run | Episodes | GPU success old flag | GPU success new flag | of which unresolved (< 1 mm) | "
           "GPU violation / red | Native success (graded subset) |", "|---|---|---|---|---|---|---|"]
    for r in rows:
        nat = (f"{r['native_success']}/{r['native_graded']}" if "native_graded" in r else "n/a")
        out.append(f"| {r['label']} | {r['episodes']} | {r['gpu_success_old']} ({100 * r['gpu_rate_old']:.2f} %) | "
                   f"{r['gpu_success_new']} ({100 * r['gpu_rate_new']:.2f} %) | {r['gpu_unresolved_new']} | "
                   f"{r['gpu_violation']} / {r['gpu_red']} | "
                   f"{nat} |")
    return "\n".join(out) + "\n"


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", type=Path, default=PKG / "runs" / "p4" / "success_rereport.json")
    a = ap.parse_args()
    rows = [r for r in (row(*x) for x in RUNS) if r is not None]
    a.out.write_text(json.dumps({"plane_item": "MCORE-266", "rule": "success = at the goal (or the safe stop held) "
                                 "and no twin violation and no red at any step", "runs": rows}, indent=1))
    a.out.with_suffix(".md").write_text(md(rows))
    print(md(rows))


if __name__ == "__main__":
    main()
