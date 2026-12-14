#!/usr/bin/env python3
"""Interference check for PRS-CXY at the travel extremes (hard-stop to hard-stop, +/- mech_stroke/2).

    python3 check_clearance.py                       # guide option from stage_params.yaml (integral)
    CXY_GUIDE=mgn_addon python3 check_clearance.py   # MGN rail add-on option
    # prints overlapping pairs; exit 1 if any

Every part plus the bought-stage envelopes is placed (cxy_parts.placed) for (x, y) in {-h, 0, +h}^2,
h = mech_stroke/2, and every pair is tested for a common volume > 0.01 mm^3. Bolted joints are face contacts
(zero common volume), so no pair is exempt. Stage envelopes come from stage_params.yaml (UNVERIFIED until receipt),
so this check must be re-run after the receipt measurement.
"""
from __future__ import annotations

import itertools
import sys

import cxy_parts as C


def main() -> int:
    h = C.HALF
    parts = C.made_parts()[0]
    bad = 0
    for tx, ty in itertools.product((-h, 0.0, h), repeat=2):
        pl = C.placed(tx, ty, parts)
        for (a, sa), (b, sb) in itertools.combinations(pl.items(), 2):
            v = sa.val().intersect(sb.val()).Volume()
            if v > 0.01:
                bad += 1
                print(f"INTERFERENCE at x={tx:+.1f} y={ty:+.1f}: {a} / {b}: {v:.1f} mm^3")
    print(f"check_clearance ({C.GUIDE}): {bad} interferences over 9 travel positions, {len(pl)} bodies")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
