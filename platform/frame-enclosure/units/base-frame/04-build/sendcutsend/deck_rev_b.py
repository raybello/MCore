"""FRM-BAS 04-build: deck cut files rev B (the files to send to SendCutSend), with the build freeze checks.

The 02-design deck (`02-design/cad/layout.py`, `build.py`) put the M6 grid on multiples of 25 mm from the datum. ICD-01
§1.2 (the signed-off interface every station designs to) puts it at x = 12.5 + 25 i, y = 12.5 + 25 j, and the merged
station base plates use those positions (CTS-SPN `cts_params.py` L1/L2/CLAMPS, CUR-HOT `cur_cad.py` L1/L2/CLAMPS). Rev A
would have missed every station hole by 12.5 mm. Rev B (this file) changes only what the build freeze needs:

  B1  grid origin 12.5 mm (ICD-01 §1.2): station holes land on deck holes.
  B2  hold-down rows y 112.5/312.5/537.5/762.5 -> 100/300/525/750 and the arm-member hold-downs x 337.5/637.5 ->
      350/625, y 360/440: every hold-down sits between grid rows/columns, so no grid hole is lost under a hold-down
      screw (rev A: the CUR clamp hole (212.5, 537.5) was 2.5 mm from the hold-down at (210, 537.5)). Same P07 bracket;
      it only slides along the member slot.
  B3  PRS pass-through (680, 500) -> PRS_PT below: rev A sat under the PRS cone seat at (660, 520) (MCORE-137).
  B4  CUR pass-through (125, 325) -> (160, 525): under the CUR-HOT base-plate harness opening (bench x 130-190,
      y 513-538, `cur_cad.py`); (125, 325) was outside the CUR base plate.
  B5  zones redrawn per ICD-01 §1.3 (RCK x 155-395, y 185-435; CUR loses the corner) - drawing only.

The RCK pass-through stays at (125, 200) (the old RCK corner is free deck now; the new RCK zone is full of cradles
and the ymem_250 flange). The CTS Ø40 exhaust hole of ICD-01 §1.6 at (515, 778) is NOT cut: it lies over the seam
member ymem_500 (x 480-520) and across the plate seam, so it cannot pass a hose (intake raised); it is hole-sawn at
CTS install at the position CTS-SPN confirms (build-plan.md, freeze item F07).

Run:  python3 deck_rev_b.py      (needs ezdxf + matplotlib; writes the DXFs, deck_layout_rev_b.png, deck_rev_b_report.md)
"""
from __future__ import annotations

import math
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
CAD = HERE.parents[1] / "02-design" / "cad"
sys.path.insert(0, str(CAD))

import layout as LY  # noqa: E402
import build as BD   # noqa: E402

GRID_X0 = 12.5                       # ICD-01 §1.2 first hole (12.5, 12.5)
HOLD_Y_B = [100.0, 300.0, 525.0, 750.0]
ARM_HOLD_X_B = (350.0, 625.0)        # 625 (not 650) keeps 13.5 mm web to the moved PRS pass-through
PRS_PT = (675.0, 340.0)              # chosen by check_pass_throughs() below (front-left of the PRS zone, off the tray)
CUR_PT = (160.0, 525.0)

LY.PASS_THROUGHS = [
    ("WET", 150.0, 575.0),
    ("CTS", 400.0, 675.0),
    ("PRS", *PRS_PT),
    ("CUR", *CUR_PT),
    ("RCK", 125.0, 200.0),
    ("WIO", 150.0, 100.0),
    ("FDR", 675.0, 250.0),             # rev A 680: 10 mm to the ymem_750 face (R09 wants >= 15)
    ("ARM", 350.0, 580.0),
]
LY.ZONES = {
    "WET": [(0, 550, 330, 850)],
    "CTS": [(330, 650, 620, 850)],
    "PRS": [(620, 300, 1000, 850)],
    "CUR": [(0, 338, 260, 550), (0, 300, 155, 338)],
    "RCK": [(155, 185, 395, 338), (260, 338, 395, 435)],
    "WIO": [(0, 0, 330, 150)],
    "FDR": [(620, 0, 1000, 300)],
    "ARM": [(330, 0, 620, 150), (395, 150, 620, 550), (330, 550, 620, 650)],
}

# Station deck holes from the merged designs (bench frame); every one must exist in rev B.
STATION_HOLES = {
    "CTS-SPN L1/L2/clamps (cts_params.py, Fc (535, 728))":
        [(387.5, 712.5), (587.5, 712.5), (462.5, 662.5), (612.5, 662.5), (612.5, 787.5)],
    "CUR-HOT L1/L2/clamps (cur_cad.py, Fh (140, 458))":
        [(62.5, 387.5), (212.5, 387.5), (62.5, 537.5), (212.5, 537.5), (137.5, 387.5)],
}
# PRS deck seats (PRS-MFR MFR-203/204/205, 50 x 30, 2 x M6 to the grid, not yet made): balls at the ICD-01 §1.4 pucks.
PRS_PUCKS = [(660.0, 520.0), (920.0, 520.0), (790.0, 780.0)]
SEAT_KEEPOUT_R = 35.0                # covers a 50 x 30 seat in any orientation (half-diagonal 29.2) + 5.8 mm
CUR_BASE_OPENING = (130.0, 513.0, 190.0, 538.0)


def deck_layout_b(d_grid: float | None = None, *, extra_rail: float = 865.0) -> LY.DeckLayout:
    """Same rules as layout._deck_layout (min web, pedestal, band, seam), with B1/B2 applied."""
    dg = LY.D_GRID if d_grid is None else d_grid
    L = LY.DeckLayout()
    L.slots = [LY.Slot(cx, cy, LY.PT_L, LY.PT_W, z) for z, cx, cy in LY.PASS_THROUGHS]
    L.notches = [LY.Notch(x, y, LY.D_CLR_M6) for x, y in LY.PED_FRAME_BOLTS if abs(x - LY.SEAM_X) < 1e-6]
    fixed: list[LY.Hole] = []
    fixed += [LY.Hole(x, y, LY.D_CLR_M6, "ped_bolt") for x, y in LY.PED_FRAME_BOLTS if abs(x - LY.SEAM_X) > 1e-6]
    fixed += [LY.Hole(x, y, LY.D_HEAD_M4, "head_relief") for x, y in LY.ARM_SCREWS]
    for x in LY.PERIM_PITCH_X:
        fixed += [LY.Hole(x, LY.H, LY.D_CLR_M6, "perim"), LY.Hole(x, LY.CELL_Y - LY.H, LY.D_CLR_M6, "perim")]
    for y in LY.PERIM_PITCH_Y:
        fixed += [LY.Hole(LY.H, y, LY.D_CLR_M6, "perim"), LY.Hole(LY.CELL_X - LY.H, y, LY.D_CLR_M6, "perim")]
    for cx, cy in ((LY.H, LY.H), (LY.CELL_X - LY.H, LY.H), (LY.H, LY.CELL_Y - LY.H), (LY.CELL_X - LY.H, LY.CELL_Y - LY.H)):
        fixed.append(LY.Hole(cx, cy, LY.D_CLR_M6, "perim"))
    fixed += [LY.Hole(x, y, LY.D_MARK, "mark") for x, y, _ in LY.DATUM_MARKS]
    cand: list[LY.Hole] = []
    for xm in (250.0, 500.0, 750.0, extra_rail):
        for y in HOLD_Y_B:
            for s in (-1, 1):
                cand.append(LY.Hole(xm + s * LY.HOLD_OFFSET, y, dg, "hold"))
    for x in ARM_HOLD_X_B:
        for s in (-1, 1):
            cand.append(LY.Hole(x, 400.0 + s * LY.HOLD_OFFSET, dg, "hold"))
    holds = [h for h in cand if not LY._in_pedestal(h.x, h.y, 5.0) and LY._clear(h, fixed, L.slots, L.notches)]
    L.dropped_holds = [(h.x, h.y) for h in cand if h not in holds]
    fixed += holds
    grid: list[LY.Hole] = []
    removed = 0
    i = 0
    while GRID_X0 + i * LY.GRID < LY.CELL_X:
        x = GRID_X0 + i * LY.GRID
        i += 1
        if x < LY.BAND + 5 or x > LY.CELL_X - LY.BAND - 5:
            continue
        j = 0
        while GRID_X0 + j * LY.GRID < LY.CELL_Y:
            y = GRID_X0 + j * LY.GRID
            j += 1
            if y < LY.BAND + 5 or y > LY.CELL_Y - LY.BAND - 5:
                continue
            h = LY.Hole(x, y, dg, "grid")
            if LY._in_pedestal(x, y, 3.0) or not LY._clear(h, fixed, L.slots, L.notches):
                removed += 1
                continue
            grid.append(h)
    L.holes = fixed + grid
    L.removed_grid = removed
    return L


def member_flange_gap(cx: float, cy: float) -> tuple[float, str]:
    """Smallest gap from an 80 x 40 pass-through to a 4040 member's top face (R09 wants >= 15 mm)."""
    sx0, sx1, sy0, sy1 = cx - LY.PT_L / 2, cx + LY.PT_L / 2, cy - LY.PT_W / 2, cy + LY.PT_W / 2
    best = (1e9, "")
    for name, (xa, ya), (xb, yb) in LY.member_segments():
        if xa == xb:
            mx0, mx1, my0, my1 = xa - LY.H, xa + LY.H, min(ya, yb) - LY.H, max(ya, yb) + LY.H
        else:
            mx0, mx1, my0, my1 = min(xa, xb) - LY.H, max(xa, xb) + LY.H, ya - LY.H, ya + LY.H
        dx = max(mx0 - sx1, sx0 - mx1, 0.0)
        dy = max(my0 - sy1, sy0 - my1, 0.0)
        g = math.hypot(dx, dy) if dx and dy else max(dx, dy)
        if g < best[0]:
            best = (g, name)
    return best


def checks(L: LY.DeckLayout) -> list[str]:
    out = []
    have = {(round(h.x, 2), round(h.y, 2)) for h in L.holes if h.kind == "grid"}
    for name, pts in STATION_HOLES.items():
        miss = [p for p in pts if (round(p[0], 2), round(p[1], 2)) not in have]
        out.append(f"* {name}: {len(pts) - len(miss)}/{len(pts)} on rev B grid holes"
                   + (f" **MISSING {miss}**" if miss else " **PASS**"))
    revA = {(h.x, h.y) for h in REV_A().holes if h.kind == "grid"}
    for name, pts in STATION_HOLES.items():
        hit = sum(1 for p in pts if p in revA)
        out.append(f"  * same holes in the rev A (02-design) deck: {hit}/{len(pts)}")
    for (px, py) in PRS_PUCKS:
        near = sorted(math.hypot(h.x - px, h.y - py) for h in L.holes if h.kind == "grid")[:4]
        bad = [s.name for s in L.slots if BD_slot_dist(px, py, s) < SEAT_KEEPOUT_R]
        out.append(f"* PRS seat at ({px:.0f}, {py:.0f}): {len([d for d in near if d <= 30])} grid holes within 30 mm "
                   f"(nearest {near[0]:.1f} mm); pass-throughs inside the r {SEAT_KEEPOUT_R:.0f} keep-out: "
                   + (f"**{bad}**" if bad else "none **PASS**"))
    for s in L.slots:
        g, m = member_flange_gap(s.cx, s.cy)
        out.append(f"* {s.name} pass-through ({s.cx:.0f}, {s.cy:.0f}): {g:.1f} mm to the nearest member face ({m}) "
                   f"{'**PASS**' if g >= 15 else '**FAIL** (R09 >= 15)'}")
    x0, y0, x1, y1 = CUR_BASE_OPENING
    s = next(s for s in L.slots if s.name == "CUR")
    inside = all(BD_slot_dist(x, y, s) <= 0 for x in (x0, x1) for y in (y0, y1))
    out.append(f"* CUR-HOT base-plate harness opening {CUR_BASE_OPENING} inside the CUR pass-through: "
               f"{'**PASS**' if inside else '**FAIL**'}")
    return out


def BD_slot_dist(px: float, py: float, s: LY.Slot) -> float:
    return LY._slot_dist(px, py, s)


REV_A = LY._deck_layout                  # 02-design layout (rev A), kept for the comparison


def main() -> None:
    LY._deck_layout = deck_layout_b          # build.py and layout.deck_layout() now produce rev B
    orig = LY.deck_layout
    BD.HERE = HERE
    lines = ["# FRM-BAS deck rev B feature report (generated by 04-build/sendcutsend/deck_rev_b.py; do not edit)", ""]
    lines.append(f"Grid: M6 at 25 mm from (12.5, 12.5) (ICD-01 §1.2), x {LY.BAND + 5:.0f}…{LY.CELL_X - LY.BAND - 5:.0f}, "
                 f"y {LY.BAND + 5:.0f}…{LY.CELL_Y - LY.BAND - 5:.0f}; grid and hold-down holes Ø{LY.D_GRID} (cut only, "
                 f"tapped by hand per station); `_tapped` variant Ø{LY.D_TAP_M6} for the SendCutSend tapping quote.")
    lines.append("")
    for p in (1, 2):
        c = BD.write_plate_dxf(p)
        BD.write_plate_dxf(p, LY.D_TAP_M6, "_tapped")
        lines.append(f"## deck_plate_{p}.dxf (rev B)")
        lines += [f"* {k}: {v}" for k, v in sorted(c.items())]
        lines.append("")
    BD.write_layout_dxf()
    BD.write_png()
    (HERE / "deck_layout.png").rename(HERE / "deck_layout_rev_b.png")
    (HERE / "deck_layout.dxf").rename(HERE / "deck_layout_rev_b.dxf")
    L = orig()
    k = Counter(h.kind for h in L.holes)
    lines += ["## Counts", f"* grid {k['grid']}, hold-down {k['hold']}, perimeter {k['perim']}, pedestal {k['ped_bolt']}, "
              f"M4 head reliefs {k['head_relief']}, marks {k['mark']}; pass-throughs {len(L.slots)}; seam notches "
              f"{len(L.notches)}", f"* M6 positions to tap (grid + hold-down): {k['grid'] + k['hold']}"]
    lines.append(f"* hold-down candidates dropped (pedestal or too close to another feature): {L.dropped_holds}")
    lines += BD.min_web_report()
    lines += ["", "## Freeze checks (station holes, PRS seats, pass-throughs)"] + checks(L)
    (HERE / "deck_rev_b_report.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
