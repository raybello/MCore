#!/usr/bin/env python3
"""MCORE-271 done check: no pair the twin passes has its exact vendor link mesh under the rule.

Plane: [MCORE-271](https://plane.raybello.com/voltpak/browse/MCORE-271/) (SW-ORC)

For every parity state (``outputs/p3/parity_states.json``, answers of the native twin) and every link-to-static pair
the twin reports as ok (not a box-gap bound), the exact vendor-mesh distance is measured with python-fcl
(``Twin._vendor_distance``: decimation and tessellation deviations subtracted) and compared with the pair's rule.
Box-gap bounds are safe by construction (the check hull's box contains the vendor vertices and the gap exceeds
rule + 25 mm). Runs where ``mcore_orc`` runs (WSL on RBPC). Writes ``benchmarks/p3_vendor_exact.json``.
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
PKG = HERE.parent
REPO = PKG.parents[6]
sys.path.insert(0, str(REPO / "platform/software/units/orchestrator/02-design/orc"))

from mcore_orc.twin.validator import Twin  # noqa: E402

LIDS = ("CTS-SPN.lid", "WET-BNC.lid", "CUR-HOT.lid", "WET-EXH.shutter")


def main() -> None:
    src = Path(sys.argv[1]) if len(sys.argv) > 1 else PKG / "outputs" / "p3" / "parity_states.json"
    data = json.loads(src.read_text())
    tw = Twin()
    static = {sb.key: sb for sb in tw.static}
    t0 = time.time()
    checked, below, worst = 0, [], None
    for e, st in enumerate(data["states"]):
        tw.sync_tools(st["locations"])
        for k in LIDS:
            tw.set_articulation(k, float(st["articulations"].get(k, 0.0)))
        tool = None if st["tool"] == "none" else st["tool"]
        placed = dict((b.name, m) for b, m in tw.placed_moving(st["q_deg"], tool, bool(st["wafer"])))
        for p in st["native"]["pairs"]:
            if not p["a"].startswith("link") or p["b"] in ("walls", "deck") or p["b"].startswith("SELF") \
                    or p["status"] != "ok" or p["bound"] or p["rule"] <= -1e8:
                continue
            sb = static[p["b"]]
            if sb.unit in tw.absent:
                continue
            dv = tw._vendor_distance(p["a"], placed[p["a"]], sb)[0]
            checked += 1
            margin = dv - p["rule"]
            if worst is None or margin < worst[0]:
                worst = (round(margin, 3), e, p["a"], p["b"], round(dv, 3), p["rule"], p["d"])
            if dv < p["rule"]:
                below.append({"state": e, "pair": [p["a"], p["b"]], "twin_mm": p["d"], "vendor_mm": round(dv, 3),
                              "rule_mm": p["rule"]})
    out = {"plane_item": "MCORE-271", "states": len(data["states"]), "twin_ok_link_pairs_checked": checked,
           "vendor_below_rule": len(below), "cases": below[:50],
           "tightest": {"margin_mm": worst[0], "state": worst[1], "pair": [worst[2], worst[3]], "vendor_mm": worst[4],
                        "rule_mm": worst[5], "twin_mm": worst[6]} if worst else None,
           "seconds": round(time.time() - t0, 1)}
    dest = Path(sys.argv[2]) if len(sys.argv) > 2 else PKG / "benchmarks" / "p3_vendor_exact.json"
    dest.write_text(json.dumps(out, indent=1))
    print(json.dumps({k: v for k, v in out.items() if k != "cases"}))


if __name__ == "__main__":
    main()
