"""ICD-neutral alternatives for the two re-teaches still short (MCORE-266, coordinator msg_49881e686d3b).

Plane: [MCORE-266](https://plane.raybello.com/voltpak/browse/MCORE-266/) (SW-ORC)

- **CUR-HOT:** other arm configurations through the same Cartesian hand-off. These are IK seeds with flipped / offset
  joints, each with the approach / seat re-teach search on top. For the owner comparison only, insertion-heading
  offsets of +-0.5 .. +-3 deg (an ICD-03 change).
- **PRS-CHK:** keep ICD-03 A. The search runs over lateral first / approach / seat offsets with no z.

Writes ``bench/reteach_alt.json``.
"""
from __future__ import annotations

import asyncio
import itertools
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[3] / "02-design" / "orc"))
sys.path.insert(0, str(HERE))


def descent(cell, P, st, lids, base_teach, params, steps=(4.0, 2.0, 1.0, 0.5), max_evals=120):
    from reteach import score
    teach = {k: list(v) if isinstance(v, list) else v for k, v in base_teach.items()}
    P.TEACH[st] = teach
    best, rows = score(cell, P, st, lids)
    ev = 1
    for step in steps:
        improved = True
        while improved and best > 0 and ev < max_evals:
            improved = False
            for key, i in params:
                if key == "seat" and step > 1.0:
                    continue
                for sgn in (1.0, -1.0):
                    trial = {k: list(v) if isinstance(v, list) else v for k, v in teach.items()}
                    trial[key][i] = round(trial[key][i] + sgn * step, 3)
                    if key == "seat" and (trial["seat"][0] ** 2 + trial["seat"][1] ** 2) ** 0.5 > P.TEACH_SEAT_MAX_MM:
                        continue
                    if key != "seat" and abs(trial[key][i]) > 8.0:
                        continue
                    P.TEACH[st] = trial
                    sc, r = score(cell, P, st, lids)
                    ev += 1
                    if sc < best - 1e-6:
                        best, teach, rows, improved = sc, trial, r, True
                        break
                if improved or best <= 0:
                    break
    P.TEACH[st] = teach
    return best, teach, rows, ev


def main():
    from mcore_orc import poses as P
    from mcore_orc.cell import LIDS, Cell
    from mcore_orc.cli import SIM_EXCLUSIONS
    from mcore_orc.paths import import_iob_sim
    from mcore_orc.twin.validator import Twin
    import_iob_sim()
    cell = asyncio.run(Cell.simulated(twin=Twin(exclusions=SIM_EXCLUSIONS)))
    lids = {s_: 1.0 for s_ in LIDS}
    lids["WET-EXH.shutter"] = 1.0
    out = {}
    xy = [("first", 0), ("first", 1), ("approach", 0), ("approach", 1), ("seat", 0), ("seat", 1)]
    xyz = [("first", 0), ("first", 1), ("first", 2), ("approach", 0), ("approach", 1), ("approach", 2),
           ("seat", 0), ("seat", 1)]
    zero = {"first": [0.0, 0.0, 0.0], "approach": [0.0, 0.0, 0.0], "seat": [0.0, 0.0]}
    # PRS-CHK with A kept
    best, teach, rows, ev = descent(cell, P, "PRS-CHK", lids, zero, xy)
    out["PRS-CHK"] = {"teach": teach, "shortfall_mm": best, "after": rows, "evals": ev, "icd": "A kept (no z offset)"}
    print("PRS-CHK", best, teach, flush=True)
    # CUR-HOT: seeds
    s0 = list(P.SEEDS["CUR-HOT"])
    seeds = []
    for d1, d4, d6 in itertools.product((0.0, -20.0, 20.0), (0.0, 180.0, -180.0), (0.0, 180.0, -180.0)):
        q = list(s0)
        q[0] += d1
        q[3] += d4
        q[5] += d6
        seeds.append(q)
    for flip in ((2, -1.0), (4, -1.0)):   # elbow / wrist sign flips
        q = list(s0)
        q[flip[0]] *= flip[1]
        seeds.append(q)
    cand = []
    for sd in seeds:
        P.TEACH["CUR-HOT"] = dict(zero, seed=sd)
        P.wafer_path.cache_clear()
        from reteach import score
        sc, _ = score(cell, P, "CUR-HOT", lids)
        cand.append((sc, sd))
        print("seed", [round(v) for v in sd], sc, flush=True)
    cand.sort(key=lambda c: c[0])
    res_seed = []
    for sc, sd in cand[:3]:
        if sc >= 50:
            continue
        best, teach, rows, ev = descent(cell, P, "CUR-HOT", lids, dict(zero, seed=sd), xyz)
        res_seed.append({"seed": sd, "shortfall_mm": best, "teach": teach, "after": rows})
        print("CUR seed", [round(v) for v in sd], "->", best, flush=True)
    out["CUR-HOT_seeds"] = res_seed
    # CUR-HOT: heading offsets (owner comparison; ICD-03 change)
    res_h = []
    for hd in (0.5, -0.5, 1.0, -1.0, 2.0, -2.0, 3.0, -3.0):
        best, teach, rows, ev = descent(cell, P, "CUR-HOT", lids, dict(zero, heading=hd), xyz, max_evals=60)
        res_h.append({"heading_offset_deg": hd, "shortfall_mm": best, "teach": teach})
        print("CUR heading", hd, "->", best, flush=True)
        if best <= 0:
            break
    out["CUR-HOT_heading"] = res_h
    P.TEACH.pop("CUR-HOT", None)
    (HERE / "reteach_alt.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
