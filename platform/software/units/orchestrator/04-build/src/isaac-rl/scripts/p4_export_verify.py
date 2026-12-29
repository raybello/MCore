"""Verify exported Gen 4 policy behind SW-ORC timing selector + native whole-path twin check (MCORE-266).

Plane: [MCORE-266](https://plane.raybello.com/voltpak/browse/MCORE-266/) (SW-ORC)

Run in WSL with ``~/venvs/mcore-twin/bin/python`` (where ``mcore_twin_native`` is installed) to
verify:
1. ``mcore_orc.timing.DEFAULT == "classic"`` remains unchanged.
2. Registering ``models/arm_transit/gen4/v1/export`` under ``rl-policy`` succeeds at current twin hashes.
3. The speed-class clamp (``duration >= classic_duration``) holds on every stored path for both
   free transit (``250 mm/s``) and ``slow_zone=True`` (``100 mm/s``, ``0.12 rad/s`` cap).
4. ``mcore_orc.twin.validator.Twin.check_path`` passes on every stored policy path, and computes
   per-pair minimum arm self-clearance across the trained Gen 4 policy trajectories.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

PKG_ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = PKG_ROOT.parents[6]
if str(PKG_ROOT) not in sys.path:
    sys.path.insert(0, str(PKG_ROOT))
ORC_ROOT = REPO_ROOT / "platform/software/units/orchestrator/02-design/orc"
if str(ORC_ROOT) not in sys.path:
    sys.path.insert(0, str(ORC_ROOT))

from mcore_isaac_rl.framework.export import verify_exported_policy  # noqa: E402, I001


ARM_SELF_BODIES = frozenset({
    "base", "link1", "link2", "link3", "link4", "link5", "link6",
    "flange", "fork-neck", "fork-tines", "wafer", "tool-docking",
})


def _self_clearance_on_episodes(episodes_files: list[Path]) -> dict[str, Any]:
    """Measure minimum native arm self-clearance (physical mm and margin above 5.0 mm rule) on trained trajectories."""
    from mcore_orc.twin.validator import Twin

    tw = Twin(checker="native")
    native = getattr(tw, "_native", None)
    min_self_margin_mm = float("inf")
    min_self_dist_mm = float("inf")
    worst_pair: dict[str, Any] | None = None
    worst_under_1mm: dict[str, dict[str, Any]] = {}
    episodes_checked = 0
    samples_checked = 0

    for ep_path in episodes_files:
        if not ep_path.is_file():
            continue
        data = json.loads(ep_path.read_text(encoding="utf-8"))
        for ep in data.get("episodes", []):
            traj = ep.get("traj")
            if not traj:
                continue
            episodes_checked += 1
            tw.sync_tools(ep["loc"])
            for k in tw.articulation_values:
                tw.set_articulation(k, float((ep.get("arts") or {}).get(k, 0.0)))
            t_name = None if ep["tool"] in (None, "none") else ep["tool"]
            wafer = bool(ep["wafer"]) and t_name == "fork"
            own = tuple(ep["own"]) if ep.get("own") else None
            # Sample at 20 Hz policy control rate (every 12th 240 Hz physics substep) plus final pose
            pts = traj[::12]
            if traj[-1] != pts[-1]:
                pts.append(traj[-1])
            samples_checked += len(pts)
            if episodes_checked % 25 == 0:
                print(f"  scanned {episodes_checked} episodes ({samples_checked} poses)...", flush=True)
            for q in pts:
                res = tw.check_pose(q, t_name, wafer, own)
                for p in res.min_by_pair:
                    margin = float(p.distance_mm) - float(p.rule_mm)
                    is_self = p.b == "SELF" or p.b in ARM_SELF_BODIES
                    if margin < 1.0:
                        key = f"{'SELF' if is_self else 'ENV'}|{p.a}|{p.b}|{p.b_part}"
                        prev = worst_under_1mm.get(key)
                        if prev is None or margin < prev["min_margin_mm"]:
                            worst_under_1mm[key] = {
                                "kind": "SELF" if is_self else "ENV",
                                "a": p.a,
                                "b": p.b,
                                "b_part": p.b_part,
                                "min_margin_mm": round(margin, 3),
                                "min_dist_mm": round(float(p.distance_mm), 3),
                                "rule_mm": round(float(p.rule_mm), 3),
                                "status": p.status,
                                "example_pair": ep.get("pair") or ep.get("source"),
                                "gate_dir": ep_path.parent.parent.name,
                            }
                    if is_self and float(p.rule_mm) >= 5.0 - 1e-6:
                        if float(p.distance_mm) < min_self_dist_mm:
                            min_self_dist_mm = float(p.distance_mm)
                            min_self_margin_mm = margin
                            worst_pair = {
                                "a": p.a,
                                "b": p.b,
                                "distance_mm": round(float(p.distance_mm), 3),
                                "rule_mm": round(float(p.rule_mm), 3),
                                "margin_mm": round(margin, 3),
                                "example_pair": ep.get("pair") or ep.get("source"),
                                "gate_dir": ep_path.parent.parent.name,
                            }

    under_1mm_sorted = sorted(worst_under_1mm.values(), key=lambda r: r["min_margin_mm"])
    known_self_mm = 5.04
    return {
        "native_backend": native is not None,
        "episodes_checked": episodes_checked,
        "samples_checked": samples_checked,
        "known_self_clearance_mm": known_self_mm,
        "self_rule_mm": 5.0,
        "min_self_distance_mm": round(min_self_dist_mm, 3) if min_self_dist_mm < float("inf") else None,
        "min_self_margin_mm": round(min_self_margin_mm, 3) if min_self_margin_mm < float("inf") else None,
        "closer_than_known_5_04_mm": bool(min_self_dist_mm < known_self_mm - 1e-6),
        "worst_self_pair": worst_pair,
        "margins_under_1mm": under_1mm_sorted,
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument(
        "--export-dir",
        type=Path,
        default=PKG_ROOT / "models/arm_transit/gen4/v1/export",
    )
    ap.add_argument(
        "--episodes",
        type=Path,
        nargs="*",
        default=[],
        help="Optional policy episodes.json files to scan for < 1 mm margins and arm self-clearance.",
    )
    ap.add_argument(
        "--out",
        type=Path,
        default=PKG_ROOT / "benchmarks/p4_export_verify.json",
    )
    args = ap.parse_args(argv)

    res = verify_exported_policy(args.export_dir, verify_whole_path=True, repo_root=REPO_ROOT)
    if args.episodes:
        res["trained_path_margins"] = _self_clearance_on_episodes(list(args.episodes))
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(res, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "ok": res["ok"],
        "default_timing": res["default_timing"],
        "slot": res["slot"],
        "paths_checked": res["paths_checked"],
        "all_clamps_hold": all(c["clamp_holds"] and c["slow_zone_clamp_holds"] for c in res["checks"]),
        "whole_path_twin": res["whole_path_twin"],
        "trained_path_margins": res.get("trained_path_margins"),
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
