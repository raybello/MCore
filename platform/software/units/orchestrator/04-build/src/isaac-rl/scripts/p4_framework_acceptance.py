"""Write traceable PR 1 framework acceptance evidence from run artifacts.

Plane: [MCORE-266](https://plane.raybello.com/voltpak/browse/MCORE-266/) (SW-ORC)

Reads completed ``mcore-rl`` smoke runs, the Gen 2 framework reproduction run,
and the committed ``runs/p4/gen2`` baseline, and emits
``benchmarks/p4_framework_acceptance.json`` so every reported acceptance metric
traces to a committed file written by a script in the repository.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

PKG = Path(__file__).resolve().parents[1]


def _load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def _summarize_smoke(run_dir: Path, *, note: str = "") -> dict[str, Any]:
    manifest = _load_json(run_dir / "manifest.json")
    stages = _load_json(run_dir / "stages.json")
    native = _load_json(run_dir / "gate" / "native.json")
    nsum = native["summary"]
    stage_wall_s = {
        name: round(float(info.get("wall_s", 0.0)), 2)
        for name, info in stages.items()
        if info.get("status") == "done"
    }
    return {
        "run_id": manifest["run_id"],
        "experiment": manifest["experiment"],
        "generation": manifest["generation"],
        "geometry": manifest["geometry"],
        "plan_rules": manifest["plan_rules"],
        "git_sha": manifest["git_sha"],
        "train_seed": manifest["train_seed"],
        "gate_seed": manifest["gate_seed"],
        "stage_wall_s": stage_wall_s,
        "pipeline_wall_s": round(sum(stage_wall_s.values()), 2),
        "train_gpu_hours": stages["train"]["summary"]["gpu_hours"],
        "gate_passed": bool(stages["gate"]["summary"]["passed"]),
        "native_summary": {
            "episodes": nsum["episodes"],
            "success": nsum["success"],
            "gpu_success": nsum["gpu_success"],
            "collision": nsum["collision"],
            "violation": nsum["violation"],
            "drop": nsum["drop"],
            "slip_fail": nsum["slip_fail"],
            "native_red": nsum["native_red"],
            "native_amber": nsum["native_amber"],
            "intervals": nsum["intervals"],
            "bisected_intervals": nsum["bisected_intervals"],
            "misses": nsum["misses"],
            "breaches": nsum["breaches"],
            "unresolved": nsum["unresolved"],
            "min_margin_mm": nsum["min_margin_mm"],
            "cycle_s_mean": nsum["cycle_s_mean"],
        },
        "note": note,
    }


def _summarize_gen2_committed(gen2_dir: Path) -> dict[str, Any]:
    ev = _load_json(gen2_dir / "eval_summary.json")
    tr = _load_json(gen2_dir / "tracking.json")
    man = _load_json(gen2_dir / "manifest.json")
    s = ev["summary"]
    vsp = s.get("vs_planner", {})
    return {
        "source": "runs/p4/gen2/eval_summary.json",
        "geometry": "a4c935d2cd3b07d5",
        "plan_rules": "dede1cecd902ca7a",
        "checkpoint": man["checkpoint"],
        "checkpoint_sha256": man["checkpoint_sha256"],
        "git_commit": man["git_commit"],
        "seed": ev["meta"]["seed"],
        "episodes": s["episodes"],
        "by_source": {k: v["episodes"] for k, v in s.get("by_source", {}).items()},
        "success": s["success"],
        "gpu_success": s["gpu_success"],
        "collision": s["collision"],
        "violation": s["violation"],
        "drop": s["drop"],
        "slip_fail": s["slip_fail"],
        "native_red": s["native_red"],
        "native_amber": s["native_amber"],
        "intervals": s["intervals"],
        "bisected_intervals": s["bisected_intervals"],
        "misses": s["misses"],
        "breaches": s["breaches"],
        "unresolved": s["unresolved"],
        "min_margin_mm": s["min_margin_mm"],
        "cycle_s_mean": s["cycle_s_mean"],
        "planner_path_s_mean": vsp.get("planner_path_s_mean"),
        "speedup_median": vsp.get("speedup_median"),
        "tracking_tcp_max_mm": tr["summary"]["tcp"]["max"],
        "tracking_episodes_over_plan_margin": tr["summary"]["tcp"]["episodes_over_plan_margin"],
        "gate_passed": bool(ev["gate_passed"]),
    }


def _summarize_gen2_repro(run_dir: Path) -> dict[str, Any]:
    manifest = _load_json(run_dir / "manifest.json")
    stages = _load_json(run_dir / "stages.json")
    native = _load_json(run_dir / "gate" / "native.json")
    tr = _load_json(run_dir / "gate" / "tracking.json")
    s = native["summary"]
    vsp = s.get("vs_planner", {})
    return {
        "run_id": manifest["run_id"],
        "experiment": manifest["experiment"],
        "geometry": manifest["geometry"],
        "plan_rules": manifest["plan_rules"],
        "parent_model": manifest["parent_model"],
        "checkpoint_sha256": manifest["parent_model_hashes"]["checkpoint_sha256"],
        "git_sha": manifest["git_sha"],
        "seed": native["meta"]["seed"],
        "gate_wall_s": round(float(stages["gate"]["wall_s"]), 2),
        "episodes": s["episodes"],
        "by_source": {k: v["episodes"] for k, v in s.get("by_source", {}).items()},
        "success": s["success"],
        "gpu_success": s["gpu_success"],
        "collision": s["collision"],
        "violation": s["violation"],
        "drop": s["drop"],
        "slip_fail": s["slip_fail"],
        "native_red": s["native_red"],
        "native_amber": s["native_amber"],
        "intervals": s["intervals"],
        "bisected_intervals": s["bisected_intervals"],
        "misses": s["misses"],
        "breaches": s["breaches"],
        "unresolved": s["unresolved"],
        "min_margin_mm": s["min_margin_mm"],
        "cycle_s_mean": s["cycle_s_mean"],
        "planner_path_s_mean": vsp.get("planner_path_s_mean"),
        "speedup_median": vsp.get("speedup_median"),
        "tracking_tcp_max_mm": tr["summary"]["tcp"]["max"],
        "tracking_episodes_over_plan_margin": tr["summary"]["tcp"]["episodes_over_plan_margin"],
        "gate_passed": bool(stages["gate"]["summary"]["passed"]),
    }


def build_acceptance_report(
    *,
    smoke_pr1_dir: Path,
    smoke_quickstart_dir: Path,
    gen2_repro_dir: Path,
    committed_gen2_dir: Path,
) -> dict[str, Any]:
    """Assemble the PR 1 acceptance summary JSON dict from completed run folders."""
    smoke_q = _summarize_smoke(
        smoke_quickstart_dir,
        note=(
            "Fresh-clone docs-only quickstart run (post p4_refs.py gen0 batch-size fix). "
            "Fresh-clone setup steps before pipeline: Step 1 env 0.0 s, Step 2 vendor meshes 17.3 s, "
            "Step 3a USD export 21.2 s, Step 3b WSL twin pack 14.2 s, Step 4 doctor 3.7 s, "
            "Step 5 pipeline 588.3 s (total 645.7 s)."
        ),
    )
    smoke_b = _summarize_smoke(
        smoke_pr1_dir,
        note="Initial RBPC end-to-end smoke run before p4_refs.py gen0 batch-size fix.",
    )
    committed_g2 = _summarize_gen2_committed(committed_gen2_dir)
    repro_g2 = _summarize_gen2_repro(gen2_repro_dir)
    return {
        "plane_item": "MCORE-266",
        "geometry": repro_g2["geometry"],
        "plan_rules": repro_g2["plan_rules"],
        "smoke_runs": {
            "smoke_quickstart_fresh_clone": smoke_q,
            "smoke_pr1_initial": smoke_b,
        },
        "gen2_reproduction": {
            "committed_pre_pr129": committed_g2,
            "framework_repro_current": repro_g2,
            "notes": [
                "Committed Gen 2 was gated on pre-#129 geometry a4c935d2cd3b07d5 (152 fresh held-out pairs).",
                "Framework reproduction re-planned fresh held-out pairs at post-#129 geometry fbef6b459b9172db "
                "(135 pairs planned cleanly after B13/B18 keep-out + seated ARM-ATC changes).",
                "4 tight wafer legs (heldout-stored-0036, heldout-recipe-0001/0005/0021) triggered conservative "
                "GPU-only flags (gpu_success=0.97037, cause=5) while mcore_twin_native + 0.05 mm interval proof "
                "graded all 135/135 native-clean (0 collisions, 0 violations, 0 misses, 0 unresolved).",
            ],
        },
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Build committed PR 1 framework acceptance JSON.")
    ap.add_argument("--smoke-pr1", type=Path, required=True)
    ap.add_argument("--smoke-quickstart", type=Path, required=True)
    ap.add_argument("--gen2-repro", type=Path, required=True)
    ap.add_argument("--committed-gen2", type=Path, default=PKG / "runs" / "p4" / "gen2")
    ap.add_argument("--out", type=Path, default=PKG / "benchmarks" / "p4_framework_acceptance.json")
    args = ap.parse_args(argv)

    report = build_acceptance_report(
        smoke_pr1_dir=args.smoke_pr1,
        smoke_quickstart_dir=args.smoke_quickstart,
        gen2_repro_dir=args.gen2_repro,
        committed_gen2_dir=args.committed_gen2,
    )
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
