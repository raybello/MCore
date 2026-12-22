"""Slow-zone intervals of every reference, in the policy's arc coordinates (MCORE-266, SW-ORC Q18).

Plane: [MCORE-266](https://plane.raybello.com/voltpak/browse/MCORE-266/) (SW-ORC)

The park-cradle approach and the rack docking approach at the flange tool's own slot are slow zones
(``Twin.slow_zone_at``). SW-ORC runs them at <= 100 mm/s after a lead-in rest (``Cell.move_transit``). The Isaac
Lab transit env and the TOPP-RA baseline must run them the same way, so each reference row gets
``zones: [[s0, s1], ...]``: the arc positions (cumulative Chebyshev joint arc [rad], as ``TransitCore.ref_arc``)
where the reference is inside a zone, found on dense samples (TCP <= 4 mm, <= 1 deg).

    PYTHONPATH=<native build>:<orc> python bench/ref_zones.py <store.jsonl> [...]    # rewrites the rows in place
"""
from __future__ import annotations

import argparse
import itertools
import json
import math
import sys
from pathlib import Path

ORCH = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ORCH / "02-design" / "orc"))
sys.path.insert(0, str(Path(__file__).resolve().parent))


def zones_of(tw, ref, tool) -> list[list[float]]:
    from mcore_orc.twin.validator import sample_path
    out, cur, s = [], None, 0.0
    prev = None
    for a, b in itertools.pairwise(ref):
        seg = sample_path([a, b], tool or "none", 4.0)
        for q in (seg if prev is None else seg[1:]):
            if prev is not None:
                s += max(abs(math.radians(x - y)) for x, y in zip(q, prev))
            z = tw.slow_zone_at(q, tool)
            if z and cur is None:
                cur = [s, s]
            elif z:
                cur[1] = s
            elif cur is not None:
                out.append(cur)
                cur = None
            prev = q
    if cur is not None:
        out.append(cur)
    return [[round(a, 6), round(b, 6)] for a, b in out]


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("stores", nargs="+", type=Path)
    a = ap.parse_args()
    from policy_eval import _twin, planner_tool, set_scene
    tw = _twin()
    for st in a.stores:
        rows = [json.loads(x) for x in st.read_text().splitlines() if x.strip()]
        n = 0
        for r in rows:
            if r.get("status") != "ok" or not r.get("ref"):
                continue
            set_scene(tw, r)
            pt = planner_tool(r["tool"])
            r["zones"] = zones_of(tw, r["ref"], pt)
            n += bool(r["zones"])
        st.write_text("".join(json.dumps(r) + "\n" for r in rows))
        print(f"{st}: {n} of {len(rows)} references have a slow zone")


if __name__ == "__main__":
    main()
