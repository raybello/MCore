#!/usr/bin/env python3
"""Finding (MCORE-265): the twin's link point model does not enclose the B601-DM vendor collision meshes.

Plane: [MCORE-265](https://plane.raybello.com/voltpak/browse/MCORE-265/) (SW-ORC)

1. Per link: vendor-mesh vertices outside every ARM-INT point sphere (radius ``max(r, 1)/0.93``, the twin's
   icosphere) and how far outside.
2. On the parity states: pairs the native twin passes (status ok) while the vendor mesh of the same link, evaluated by
   the GPU evaluator against **every** static body (the twin uses it only against the park cradle, and only once
   the sphere distance is already under the rule), is below the rule; and how many of those are <= 0 mm.

The authoritative twin is not changed here (ADR-0025: the shield changes only with its own owner review). Writes
``benchmarks/p3_twin_vendor_gap.json``.
"""
from __future__ import annotations

import json
import os
import sys
from collections import Counter
from pathlib import Path

os.environ.setdefault("CUDA_VISIBLE_DEVICES", "0")
HERE = Path(__file__).resolve().parent
PKG = HERE.parent
sys.path.insert(0, str(PKG))

import numpy as np  # noqa: E402
from scipy.spatial import cKDTree  # noqa: E402

from mcore_isaac_rl.twin_pack import load_twin_pack  # noqa: E402
from mcore_isaac_rl.twin_rules import RuleClass, load_twin_rules  # noqa: E402


def coverage(pack) -> dict:
    z = np.load(PKG / "outputs" / "twin_pack" / "twin_pack.npz")
    out = {}
    for ln in ("link1", "link2", "link3", "link4", "link5", "link6"):
        S, V = z[f"m:{ln}::spheres"], z[f"v:{ln}::v"]
        c, r = S[:, :3], np.maximum(S[:, 3], 1.0) / 0.93
        dd, ii = cKDTree(c).query(V, k=min(32, len(c)))
        gap = (dd - r[ii]).min(1)
        out[ln] = {"vendor_vertices": int(len(V)), "outside": int((gap > 0).sum()),
                   "outside_pct": round(float((gap > 0).mean() * 100), 2), "worst_mm": round(float(gap.max()), 2),
                   "vendor_decimation_dev_mm": round(float(pack.vendor[ln][2]), 2)}
    return out


def main() -> None:
    from mcore_isaac_rl.gpu.clearance import GpuClearanceEvaluator

    rules = load_twin_rules()
    pack = load_twin_pack(rules=rules)
    ev = GpuClearanceEvaluator(pack, rules)
    for i, m in enumerate(ev.models):          # vendor link meshes against every static body
        if m.model == "vendor" and m.report != "base_link":
            ev.tables.model_mask[i] = True
    states = json.loads((PKG / "outputs" / "p3" / "parity_states.json").read_text())["states"]
    r = ev.evaluate(ev.scene(states))
    miss = []
    for e, st in enumerate(states):
        nat = {(p["a"], p["b"]): p for p in st["native"]["pairs"]}
        for mi, m in enumerate(ev.models):
            if m.model != "vendor" or m.report == "base_link":
                continue
            for s in range(ev.S):
                rule = float(r.static_rule[e, mi, s])
                if rule <= -1e8:
                    continue
                d = float(r.static_d[e, mi, s])
                key = (m.report, ev.tables_np.static_keys[s])
                p = nat.get(key)
                if p and p["status"] == "ok" and d < rule:
                    miss.append({"state": e, "pair": list(key), "twin_mm": p["d"], "vendor_lb_mm": round(d, 2),
                                 "rule_mm": rule, "class": RuleClass(int(r.static_cls[e, mi, s])).name})
    miss.sort(key=lambda x: x["vendor_lb_mm"])
    out = {"plane_item": "MCORE-265", "point_model_coverage": coverage(pack), "n_states": len(states),
           "pairs_twin_ok_vendor_below_rule": len(miss),
           "of_which_vendor_at_or_below_0mm": sum(1 for x in miss if x["vendor_lb_mm"] <= 0),
           "states_affected": len({x["state"] for x in miss}), "by_class": dict(Counter(x["class"] for x in miss)),
           "cases": miss,
           "note": "vendor_lb_mm is the GPU lower bound (vertex + edge samples, both directions only at the cradle; "
                   "one direction elsewhere) minus the vendor decimation and static tessellation deviations, as the "
                   "twin's own _vendor_distance subtracts them"}
    (PKG / "benchmarks" / "p3_twin_vendor_gap.json").write_text(json.dumps(out, indent=1))
    print(json.dumps({k: out[k] for k in ("pairs_twin_ok_vendor_below_rule", "of_which_vendor_at_or_below_0mm",
                                          "states_affected", "by_class")}))
    print(json.dumps(out["point_model_coverage"]))


if __name__ == "__main__":
    main()
