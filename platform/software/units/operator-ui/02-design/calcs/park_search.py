"""Search for a park pose that clears arm self-collision and the cell (owner direction 2026-12-15).

Criteria at a candidate q (J5 = J6 = 0, J1 near 0 as ARM-INT-R06):
  1. self-collision ok with the SW-ORC check (`mcore_orc.twin.selfcol`, vendor collision meshes, ≥ 5 mm conservative)
     for every tool state on the flange: fork (with and without a wafer), bare changer, docking tool;
  2. the SW-ORC twin cell rules (ICD-03: arm 20 mm to stations, 30 mm to the walls, 10 mm to the deck, tools 20 mm,
     joint margin ≥ 10°) for the same tool states, no exclusions;
ranked by the smallest self / cell clearance (larger first), then by the distance to the ARM-INT park
[0, -75, -10, 70, 0, 0] deg. Coarse grid, then a 2.5° refinement around the best. Writes calcs/park_search.out.md.
Run: /Users/raybello/.venvs/mcore-cad/bin/python calcs/park_search.py
"""
from __future__ import annotations

import itertools
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2] / "orchestrator" / "02-design" / "orc"))

from mcore_orc import kinematics as K  # noqa: E402
from mcore_orc.twin.selfcol import SelfCheck  # noqa: E402
from mcore_orc.twin.validator import Twin  # noqa: E402

STATES = [("fork", False), ("fork", True), ("none", False), ("docking", False)]


def evaluate(twin, sc, q):
    if K.joint_margin_deg(K.rad(q)) < 10.0:
        return None
    worst_self, worst_cell = 1e9, 1e9
    for tool, wafer in STATES:
        if not sc.ok(q, tool, wafer):
            return None
    for tool, wafer in STATES:
        r = sc.check(q, tool, wafer)
        worst_self = min(worst_self, min(p.distance_mm for p in r if p.rule_mm > 0))  # the 5 mm pairs
        c = twin.check_pose(q, tool, wafer)
        if c.status != "ok":
            return None
        worst_cell = min(worst_cell, min((p.distance_mm - p.rule_mm for p in c.min_by_pair
                                          if p.rule_mm > -1e8 and p.b != "SELF"), default=1e9))
    return worst_self, worst_cell


def search(twin, sc, grid):
    out = []
    for q in grid:
        r = evaluate(twin, sc, q)
        if r:
            out.append((q, *r))
    return out


def main():
    twin, park = Twin(), list(K.PARK_DEG)
    sc = SelfCheck(twin)
    coarse = [[0.0, j2, j3, j4, 0.0, 0.0] for j2, j3, j4 in itertools.product(
        range(-120, -25, 10), range(-160, 0, 10), range(-80, 91, 10))]
    found = search(twin, sc, coarse)

    def key(r):
        q, s, c = r
        return (-min(s - 5.0, c, 15.0), float(np.linalg.norm(np.subtract(q, park))))
    found.sort(key=key)
    best = found[0][0] if found else park
    fine = [[0.0, best[1] + a, best[2] + b, best[3] + c, 0.0, 0.0]
            for a, b, c in itertools.product(np.arange(-7.5, 7.6, 2.5), repeat=3)]
    refined = sorted(search(twin, sc, fine), key=key)
    lines = ["# Park pose search (calcs/park_search.py)", "",
             f"Coarse grid {len(coarse)} poses, {len(found)} clear; refined {len(fine)} poses, {len(refined)} clear.",
             "Clear = SW-ORC self-collision ≥ 5 mm (vendor meshes, conservative) and the twin's ICD-03 cell rules, "
             "for fork (with / without wafer), bare changer and docking tool on the flange; joint margin ≥ 10°.", "",
             "| rank | q deg | min self distance mm (5 mm pairs) | min cell margin above rule mm | Δ to ARM-INT park deg |", "|---|---|---|---|---|"]
    for i, (q, s, c) in enumerate((refined or found)[:10]):
        lines.append(f"| {i + 1} | {[round(float(x), 1) for x in q]} | {s:.1f} | {c:.1f} | "
                     f"{np.linalg.norm(np.subtract(q, park)):.1f} |")
    r = sc.check(park, "fork", False)
    lines += ["", f"ARM-INT park {park}: self pairs failing: " +
              ", ".join(f"{p.a}-{p.b_part} {p.distance_mm} mm ({p.status})" for p in r if p.status != "ok")]
    text = "\n".join(lines) + "\n"
    (HERE / "park_search.out.md").write_text(text)
    print(text)


if __name__ == "__main__":
    main()
