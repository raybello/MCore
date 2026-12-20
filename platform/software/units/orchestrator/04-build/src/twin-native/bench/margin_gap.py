"""Native half of the margin-gap check of the Phase 4 provable gate: GPU margin minus native margin (MCORE-266).

Plane: [MCORE-266](https://plane.raybello.com/voltpak/browse/MCORE-266/) (SW-ORC)

Input: the poses of ``isaac-rl/scripts/p4_margin_gap.py`` (held-out references at the gate's spacing, with the GPU
evaluator's margin). For each pose, the native twin's margin in the reference's scene: the smallest distance - rule
over the pairs ``check_pose`` reports, designed contacts (rule < -1e8) and zero-rule self pairs left out, as in the
interval proof, for the static pairs and the self pairs apart (the gate treats self pairs with a factor 2: both bodies
move). The gate needs GPU <= native everywhere; each category's largest positive gap is subtracted in the gate.

    PYTHONPATH=<native build> python bench/margin_gap.py <poses.json> --json <isaac-rl>/benchmarks/p4_margin_gap.json
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from multiprocessing import Pool
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))


def native_margins(ref: dict) -> list[tuple[float, float]]:
    """(static, self) native margin per pose: smallest distance - rule over the static pairs and over the self pairs
    (designed contacts and zero-rule self pairs left out)."""
    from policy_eval import _twin, planner_tool, set_scene
    tw = _twin()
    set_scene(tw, ref)
    nt = tw.native()
    pt = planner_tool(ref["tool"])
    wafer = bool(ref["wafer"]) and pt == "fork"
    own = tuple(ref["own"])
    out = []
    for q in ref["q"]:
        r = nt.check_pose(q, pt, wafer, own, False)
        m, ms = math.inf, math.inf
        for p in r.min_by_pair:
            if p.rule_mm <= -1e8 or (p.b == "SELF" and p.rule_mm == 0.0):
                continue
            if p.b == "SELF":
                ms = min(ms, p.distance_mm - p.rule_mm)
            else:
                m = min(m, p.distance_mm - p.rule_mm)
        out.append((m, ms))
    return out


def _gap(refs, nat, gkey: str, idx: int) -> dict:
    gaps, worst = [], None
    for ref, nm in zip(refs, nat):
        for i, (g, n) in enumerate(zip(ref[gkey], [x[idx] for x in nm])):
            if math.isfinite(n) and math.isfinite(g):
                gaps.append(g - n)
                if worst is None or g - n > worst[0]:
                    worst = (g - n, ref["id"], i, g, n)
    gaps.sort()
    return {"poses": len(gaps), "max_gap_mm": round(gaps[-1], 4), "p99_gap_mm": round(gaps[int(0.99 * (len(gaps) - 1))], 4),
            "share_positive": round(sum(x > 0 for x in gaps) / len(gaps), 5),
            "worst": {"gap_mm": round(worst[0], 4), "ref": worst[1], "pose_index": worst[2], "gpu_mm": worst[3],
                      "native_mm": round(worst[4], 4)},
            "subtract_mm": round(max(0.0, gaps[-1]), 4)}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("poses", type=Path)
    ap.add_argument("--json", type=Path, required=True)
    ap.add_argument("--workers", type=int, default=2)
    a = ap.parse_args()
    d = json.loads(a.poses.read_text())
    refs = d["refs"]
    with Pool(a.workers) as pool:
        nat = pool.map(native_margins, refs, chunksize=4)
    res = {"plane_item": "MCORE-266", "references": len(refs), "step_deg": d["step_deg"],
           "static": dict(_gap(refs, nat, "gpu_mm", 0), gpu_classes=d["classes"]),
           "self": dict(_gap(refs, nat, "gpu_self_mm", 1), gpu_classes=d["self_classes"]),
           "note": "gap = GPU margin - native margin at the same pose, static pairs and self pairs apart; positive "
                   "means the GPU over-states the margin; the gate subtracts each category's largest positive gap "
                   "(rounded up to 0.1 mm)"}
    a.json.write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
