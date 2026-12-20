#!/usr/bin/env python3
"""GPU half of the margin-gap check of the provable gate (MCORE-266): the gate's margin along held-out references.

Plane: [MCORE-266](https://plane.raybello.com/voltpak/browse/MCORE-266/) (SW-ORC)

The provable gate (``TransitCore.gate_rad``) feeds the GPU evaluator's margin (smallest over the distance rule
classes) along the reference into offset <= margin / S. That margin must be a lower bound on the native twin's
(coordinator, 2026-12-20). For every reference of a held-out store, poses at the gate's 1.5 deg spacing along the
arc, each with the GPU margin in the reference's scene, go to a JSON; ``twin-native/bench/margin_gap.py`` adds the
native margin at the same poses and reports the largest GPU - native gap.

    C:\\venvs\\mcore-isaac\\Scripts\\python.exe scripts\\p4_margin_gap.py <heldout.jsonl> --out <poses.json>
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))

STEP_DEG = 1.5


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("store", type=Path)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    import numpy as np

    from mcore_isaac_rl import cmdp_spec as C
    from mcore_isaac_rl.gpu.clearance import GpuClearanceEvaluator
    from mcore_isaac_rl.gpu.transit_core import GATE_SELF_CLASSES, GATE_STATIC_CLASSES
    from mcore_isaac_rl.twin_pack import load_twin_pack
    from mcore_isaac_rl.twin_rules import load_twin_rules
    rules = load_twin_rules()
    ev = GpuClearanceEvaluator(load_twin_pack(rules=rules), rules)
    t = ev.tables_np
    rows = [json.loads(x) for x in a.store.read_text().splitlines() if x.strip()]
    rows = [r for r in rows if r["status"] == "ok"]
    out = []
    for r in rows:
        ref = np.asarray(r["ref"], float)
        arc = np.concatenate([[0.0], np.cumsum(np.abs(np.diff(ref, axis=0)).max(1))])
        pts = np.linspace(0.0, arc[-1], max(2, int(math.ceil(arc[-1] / STEP_DEG)) + 1))
        qs = np.stack([np.interp(pts, arc, ref[:, j]) for j in range(6)], 1)
        tool = "fork" if r["tool"] == "fork" else ("none" if r["tool"] in (None, "none") else "docking")
        absent = [tu["unit"] for name, tu in ev.rules.config.get("tool_units", {}).items()
                  if r["loc"].get(name) != tu["at"] and tu["unit"] in t.unit_names] + list(r.get("absent") or [])
        st = [{"q_deg": list(map(float, q)), "tool": tool, "wafer": bool(r["wafer"]) and tool == "fork",
               "own_station": list(r["own"]), "articulations": dict(r.get("arts") or {}), "absent": absent}
              for q in qs]
        cm = ev.evaluate(ev.scene(st)).class_margin
        m = cm[:, list(GATE_STATIC_CLASSES)].amin(1).cpu().numpy()
        ms = cm[:, list(GATE_SELF_CLASSES)].amin(1).cpu().numpy()
        out.append({"id": r["id"], "tool": r["tool"], "wafer": r["wafer"], "loc": r["loc"], "own": r["own"],
                    "arts": r.get("arts") or {}, "absent": r.get("absent") or [], "q": np.round(qs, 4).tolist(),
                    "gpu_mm": np.round(m, 3).tolist(), "gpu_self_mm": np.round(ms, 3).tolist()})
    a.out.write_text(json.dumps({"plane_item": "MCORE-266", "step_deg": STEP_DEG,
                                 "classes": [C.BARRIER_CLASSES[i].name for i in GATE_STATIC_CLASSES],
                                 "self_classes": [C.BARRIER_CLASSES[i].name for i in GATE_SELF_CLASSES],
                                 "refs": out}))
    print(a.out, len(out), "references", sum(len(o["q"]) for o in out), "poses")


if __name__ == "__main__":
    main()
