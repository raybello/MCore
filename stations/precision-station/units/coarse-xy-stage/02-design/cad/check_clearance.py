#!/usr/bin/env python3
"""Interference check for PRS-CXY at the travel extremes (hard-stop to hard-stop, +/- mech_stroke/2).

    python3 check_clearance.py     # prints overlapping pairs; exit 1 if any

Every part plus the bought-stage envelopes is placed for (x, y) in {-h, 0, +h}^2, h = mech_stroke/2,
and every pair that is not meant to touch is tested for a common volume > 0.01 mm^3.
Stage envelopes are boxes from stage_params.yaml (UNVERIFIED until receipt), so this check must be
re-run after the receipt measurement.
"""
from __future__ import annotations

import itertools
import sys

import cxy_parts as C


def placed(tx: float, ty: float) -> dict:
    so, lo = C.L["strip_offset"], C.E["lateral_offset"]
    br, _ = C.sensor_bracket()
    h = C.E["holder_height"]
    y_stop = C.stop_block(C.Z_CP_BOT + C.CP["t"] / 2 - C.Z_BP_TOP)
    x_stop = C.stop_block(C.Z_TP_BOT + C.TP["t"] / 2 - C.Z_CP_TOP)
    half = C.S50["mech_stroke"] / 2
    ycp, xtp = C.CP["y_center"], C.TP["x_center"]
    ys = [ycp + C.CP["y"] / 2 + half + C.STOP_OFFSET_Y, ycp - C.CP["y"] / 2 - half - C.STOP_OFFSET_Y]
    xs = [xtp + C.TP["x"] / 2 + half + C.STOP_OFFSET_X, xtp - C.TP["x"] / 2 - half - C.STOP_OFFSET_X]
    fixed = {
        "base_plate": C.base_plate(),
        "y_stage": C.stage_dummy(C.S50).rotate((0, 0, 0), (0, 0, 1), 90).translate((0, 0, C.Z_BP_TOP)),
        "y_sensor_bracket": br.rotate((0, 0, 0), (0, 0, 1), -90).translate((so + lo + 6, 0, C.Z_BP_TOP)),
        "y_stop_a": y_stop.translate((-40, ys[0], C.Z_BP_TOP)),
        "y_stop_b": y_stop.translate((-40, ys[1], C.Z_BP_TOP)),
    }
    on_y = {   # moves with Y (ty)
        "cross_plate": C.cross_plate().translate((0, 0, C.Z_CP_BOT)),
        "x_stage": C.stage_dummy(C.S50).translate((0, 0, C.Z_CP_TOP)),
        "y_holder": C.encoder_holder().rotate((0, 0, 0), (0, 0, 1), 90).translate((so, 0, C.Z_CP_BOT - h)),
        "x_sensor_bracket": br.translate((0, so + lo + 6, C.Z_CP_TOP)),
        "x_stop_a": x_stop.translate((xs[0], -30, C.Z_CP_TOP)),
        "x_stop_b": x_stop.translate((xs[1], -30, C.Z_CP_TOP)),
    }
    on_xy = {  # moves with X and Y
        "top_plate": C.top_plate().translate((0, 0, C.Z_TP_BOT)),
        "x_holder": C.encoder_holder().translate((0, so, C.Z_TP_BOT - h)),
    }
    out = dict(fixed)
    out.update({k: v.translate((0, ty, 0)) for k, v in on_y.items()})
    out.update({k: v.translate((tx, ty, 0)) for k, v in on_xy.items()})
    return out


# Bolted joints are face contacts (zero common volume), so no pair is exempt.
ALLOWED: set = set()


def main() -> int:
    h = C.S50["mech_stroke"] / 2
    bad = 0
    for tx, ty in itertools.product((-h, 0.0, h), repeat=2):
        parts = placed(tx, ty)
        for (a, sa), (b, sb) in itertools.combinations(parts.items(), 2):
            if frozenset((a, b)) in ALLOWED:
                continue
            v = sa.val().intersect(sb.val()).Volume()
            if v > 0.01:
                bad += 1
                print(f"INTERFERENCE at x={tx:+.1f} y={ty:+.1f}: {a} / {b}: {v:.1f} mm^3")
    print(f"check_clearance: {bad} interferences over 9 travel positions")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
