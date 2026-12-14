#!/usr/bin/env python3
"""Wafer hand-off through the arm opening: paddle + wafer move along the ARM-INT heading (163 deg) from the hand-off
point (s = 0) to 220 mm out, then up by the approach height, with the shutter open. Used two ways:

    python3 tools/render.py gif --script <this file>:build --param s --range 220 0 --pingpong -o ../img/handoff.gif
    python3 exh_handoff_sweep.py      -> clearance check written to handoff_clearance.txt (interference volume per step)

The paddle is a 200 x 30 x 5 mm allocation stand-in for ARM-WEE (ARM-INT design 4.3), not its CAD.
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import cadquery as cq

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "calcs"))
import exh_params as P  # noqa: E402

Z0 = P.Z_DECK
HD = math.radians(P.PADDLE_HEADING_DEG)


def _wall_with_open_shutter():
    t = P.T_WALL
    wall = cq.Workplane("XY").box(t, P.Y_BACK_OUT - P.Y_FRONT_OUT, P.H_SUB, centered=False).translate(
        (P.X_ARM_OUT - t, P.Y_FRONT_OUT, Z0))
    cut = cq.Workplane("XY").box(t + 2, P.OPEN_Y[1] - P.OPEN_Y[0], P.OPEN_Z[1] - P.OPEN_Z[0], centered=False).translate(
        (P.X_ARM_OUT - t - 1, P.OPEN_Y[0], Z0 + P.OPEN_Z[0]))
    sh = P.SHUTTER
    shutter = cq.Workplane("XY").box(sh["t"], sh["w"], sh["h"], centered=False).translate(
        (sh["x0"], sh["y0"], Z0 + sh["z_closed"] + sh["travel"]))
    return wall.cut(cut), shutter


def _moving(s: float):
    """s = distance back along the heading from the hand-off; the last 40 mm of s add the approach lift."""
    hx, hy, hz = P.HANDOFF
    dz = 0.0
    if s > 180:
        dz = P.APPROACH_DZ * (s - 180) / 40
    cx, cy = hx - min(s, 180) * math.cos(HD), hy - min(s, 180) * math.sin(HD)
    wafer = cq.Workplane("XY").circle(P.WAFER_D / 2).extrude(0.6).translate((cx, cy, Z0 + hz + dz))
    pad = (cq.Workplane("XY").box(200, 30, 5).translate((130, 0, -4))
           .rotate((0, 0, 0), (0, 0, 1), P.PADDLE_HEADING_DEG + 180).translate((cx, cy, Z0 + hz + dz)))
    return wafer, pad


def build(s: float = 0.0):
    wall, shutter = _wall_with_open_shutter()
    wafer, pad = _moving(s)
    return [("wall_arm_side", wall), ("shutter", shutter), ("ref_wafer", wafer), ("ref_ARM-WEE_paddle", pad)]


if __name__ == "__main__":
    wall, shutter = _wall_with_open_shutter()
    fixed = wall.union(shutter).val()
    lines = ["s mm (0 = hand-off), interference mm3 with the arm-side wall + open shutter"]
    worst = 0.0
    for s in range(0, 221, 10):
        wafer, pad = _moving(float(s))
        v = sum(fixed.intersect(m.val()).Volume() for m in (wafer, pad))
        worst = max(worst, v)
        lines.append(f"{s:4d} {v:8.2f}")
    # lateral clearance at the wall plane for the straight move (s <= 180)
    hx, hy, _ = P.HANDOFF
    t = (P.X_ARM_OUT - hx) / -math.cos(HD)
    y_c = hy - t * math.sin(HD)
    half = P.WAFER_D / 2 / math.cos(math.pi - HD)
    lines.append(f"wafer centre crosses x = {P.X_ARM_OUT:.0f} at y = {y_c:.1f}; projected half width {half:.1f}; "
                 f"clearance to the opening edges {y_c - half - P.OPEN_Y[0]:.1f} / {P.OPEN_Y[1] - y_c - half:.1f} mm")
    lines.append(f"worst interference {worst:.2f} mm3 -> {'CLEAR' if worst < 1.0 else 'COLLISION'}")
    (HERE / "handoff_clearance.txt").write_text("\n".join(lines) + "\n")
    print("\n".join(lines[-2:]))
