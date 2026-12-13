#!/usr/bin/env python3
"""ELC-MCB board tray: holds MCB-A and MCB-B (v4 or Rev B, same 64 x 85 mm outline and hole pattern).

Route: fab:print-ad5m, PETG, 0.4 mm nozzle, 0.2 mm layers, 4 walls, 30 % gyroid.
M2.5 heat-set inserts in the standoffs (DR-07), 4 x M6 slots on the 25 mm deck grid (ICD-01, DR-09).

    python3 mcb_tray.py            # writes mcb_tray.step and mcb_tray.stl next to this file
Requires CadQuery (pip install cadquery). All dimensions are parameters below.
"""
from pathlib import Path

import cadquery as cq

# --- parameters (mm) ---
BOARD_W, BOARD_L = 64.0, 85.0                     # v4 Edge.Cuts, calcs/v4_board_facts.md
HOLES = [(3.5, 3.5), (33.5, 3.5), (59.5, 3.5),     # v4 H4/H5/H2 from lower-left corner
         (3.5, 81.5), (33.5, 81.5), (59.5, 81.5)]  # v4 H1/H6/H3
BOARD_GAP = 12.0          # between the two boards (finger/connector access)
GRID = 25.0               # deck grid pitch, ICD-01
GRID_SPAN_X, GRID_SPAN_Y = 5, 5                    # M6 hole spacing = 5 x 25 = 125 mm both ways
M6_CLEAR = 6.6            # ISO 273 medium clearance for M6
EDGE = 8.0                # material around the M6 holes
BASE_T = 3.0              # plate thickness
RIB_W, RIB_H = 3.0, 6.0   # perimeter rib
STANDOFF_D, STANDOFF_H = 7.0, 8.0                  # board underside 11 mm above deck: clears THT leads (<= 3 mm)
INSERT_D, INSERT_DEPTH = 3.6, 5.0                  # M2.5 x 4 heat-set insert pilot (UNVERIFIED vs insert datasheet)
TIE_SLOT = (3.0, 8.0)     # cable-tie slots at the connector edges

W = max(2 * BOARD_W + BOARD_GAP + 2 * EDGE, GRID_SPAN_X * GRID + 2 * EDGE)
L = max(BOARD_L + 2 * EDGE, GRID_SPAN_Y * GRID + 2 * EDGE)


def build() -> cq.Workplane:
    plate = cq.Workplane("XY").rect(W, L).extrude(BASE_T).edges("|Z").fillet(4.0)
    rib = (cq.Workplane("XY").rect(W, L).rect(W - 2 * RIB_W, L - 2 * RIB_W)
           .extrude(BASE_T + RIB_H).edges("|Z").fillet(1.0))
    tray = plate.union(rib)
    # M6 holes on the deck grid
    pts = [(sx * GRID_SPAN_X * GRID / 2, sy * GRID_SPAN_Y * GRID / 2) for sx in (-1, 1) for sy in (-1, 1)]
    tray = tray.faces(">Z").workplane(origin=(0, 0, 0)).pushPoints(pts).hole(M6_CLEAR)
    # two boards, side by side
    for cx in (-(BOARD_W + BOARD_GAP) / 2, (BOARD_W + BOARD_GAP) / 2):
        x0, y0 = cx - BOARD_W / 2, -BOARD_L / 2
        spots = [(x0 + hx, y0 + hy) for hx, hy in HOLES]
        posts = (cq.Workplane("XY").workplane(offset=BASE_T).pushPoints(spots)
                 .circle(STANDOFF_D / 2).extrude(STANDOFF_H))
        tray = tray.union(posts)
        tray = (tray.faces(">Z").workplane(origin=(0, 0, BASE_T + STANDOFF_H)).pushPoints(spots)
                .hole(INSERT_D, INSERT_DEPTH))
        # cable-tie slots beside the motor/encoder edge (x max of each board) and power edge (y max)
        slots = [(x0 + BOARD_W + 3.0, y) for y in (-25.0, 0.0, 25.0)]
        for sx, sy in slots:
            if abs(sx) < W / 2 - RIB_W - 3:
                tray = tray.cut(cq.Workplane("XY").center(sx, sy).rect(*TIE_SLOT).extrude(BASE_T))
    return tray


if __name__ == "__main__":
    out = Path(__file__).resolve().parent
    t = build()
    cq.exporters.export(t, str(out / "mcb_tray.step"))
    cq.exporters.export(t, str(out / "mcb_tray.stl"))
    bb = t.val().BoundingBox()
    print(f"mcb_tray bbox {bb.xlen:.1f} x {bb.ylen:.1f} x {bb.zlen:.1f} mm, volume {t.val().Volume() / 1000:.1f} cm3")
