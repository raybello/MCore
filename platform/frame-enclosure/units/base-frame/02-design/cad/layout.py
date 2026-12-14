"""FRM-BAS parametric layout: single source of every dimension used by the CAD builders and the calcs.

Pure Python (stdlib only) so calcs can import it without CAD libraries.
Coordinates: plan.md 3.1. Origin = front-left corner of the deck top (datum), X right, Y back, Z up
from the bench top. Units mm.

Change a parameter here, re-run `python3 build.py` (DXF/STEP/PNG) and `python3 ../calcs/calcs.py`.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

# --------------------------------------------------------------------------------------------
# Envelope and deck (FRM-BAS-R01, R02)
# --------------------------------------------------------------------------------------------
CELL_X = 1000.0            # plan.md 1.1 / SYS-001
CELL_Y = 850.0
PLATE_W = 500.0            # R02: 2 plates 500 x 850
T_DECK = 6.35              # R02: 0.250" 6061-T6 (SendCutSend stock thickness)
SEAM_X = PLATE_W           # plate 1 = X 0..500, plate 2 = X 500..1000
GRID = 25.0                # R02 / ICD-01
BAND = 40.0                # R13: perimeter band reserved for the FRM-ENC cage (= one 4040 width)

# SendCutSend hole sizes (https://sendcutsend.com/services/tapping/ : M6x1.0 hole 0.203" / 5.16 mm)
D_TAP_M6 = 5.16            # tapped M6 (SendCutSend taps holes of exactly this size)
D_DRILL_M6 = 5.0           # ISO M6x1 tap drill: grid and hold-down holes cut at this size and tapped by hand (03-review)
# Deck tapping (03-review decision, 2026-12-14): cut the grid and hold-down holes at the M6 tap-drill size and tap only
# the holes each station uses (R02 allows it), unless the SendCutSend quote shows that tapping all ~1 040 holes adds
# less than about $250; then set this True (holes become 5.16 mm, the size SendCutSend taps) and rebuild.
# build.py writes both variants (deck_plate_N.dxf = this setting, deck_plate_N_tapped.dxf = SendCutSend-tapped)
# so the owner can quote both in one pass.
TAP_AT_SENDCUTSEND = False
D_GRID = D_TAP_M6 if TAP_AT_SENDCUTSEND else D_DRILL_M6
D_CLR_M6 = 6.6             # ISO 273 medium clearance for M6
D_CLR_M4 = 4.5             # matches the B601-DM base link clearance hole (STEP: r = 2.25)
D_HEAD_M4 = 9.0            # relief for an M4 socket head (ISO 4762 head dia 7.0) sitting in the deck
D_MARK = 4.0               # datum / orientation mark (>= 50 % of 6.35 mm laser min hole rule)
MIN_WEB = 4.0              # min material between any two cut features (rule of thumb >= 0.6 t)

# --------------------------------------------------------------------------------------------
# Extrusion (4040, slot 8). Datasheet: item "Profile 8 40x40 light" 0.0.026.33 (1.74 kg/m,
# Ix = Iy = 9.00 cm^4, It = 1.36 cm^4, centre bore 6.8, groove extraction 2500 N) and RS 7613335
# (1.85 kg/m, 9.81 cm^4). Design uses the worse of each: mass 1.85, I 9.00.
# --------------------------------------------------------------------------------------------
P = 40.0                   # profile size
EXT_KG_PER_M = 1.85
EXT_I_MM4 = 9.00e4
EXT_IT_MM4 = 1.36e4
E_AL = 69_000.0            # MPa, 6061-T6 / 6063 (ASM: 68.9 GPa)
G_AL = 26_000.0            # MPa (ASM 6061-T6 shear modulus)
RHO_6061 = 2.70e-6         # kg/mm^3 (ASM 6061-T6 2.70 g/cc)
RHO_5052 = 2.68e-6         # kg/mm^3 (ASM 5052-H32 2.68 g/cc)
T_NUT_MAX_N = 2500.0       # permissible groove extraction force, item 0.0.026.33 datasheet

# Members of the deck-support grid (top plane, top face at the deck underside).
# Each: (name, axis, fixed coordinate of centreline, start, end)  start/end along the member axis.
H = P / 2
TOP_MEMBERS = [
    ("rail_front", "x", H,           0.0,        CELL_X),
    ("rail_back",  "x", CELL_Y - H,  0.0,        CELL_X),
    ("side_left",  "y", H,           P,          CELL_Y - P),
    ("side_right", "y", CELL_X - H,  P,          CELL_Y - P),
    ("ymem_250",   "y", 250.0,       P,          CELL_Y - P),
    ("ymem_500",   "y", 500.0,       P,          CELL_Y - P),   # under the plate seam
    ("ymem_750",   "y", 750.0,       P,          CELL_Y - P),
    ("ymem_865",   "y", 865.0,       P,          CELL_Y - P),   # extra support under the PRS (C4, R10)
    ("arm_left",   "x", 400.0,       250.0 + H,  500.0 - H),     # R06: '+' under the arm
    ("arm_right",  "x", 400.0,       500.0 + H,  750.0 - H),
]
DECK_SUPPORT_X = [H, 250.0, 500.0, 750.0, 865.0, CELL_X - H]  # R01: spacing check

# Legs and feet (R04, R05). Legs sit under the front/back rails where the Y members join,
# inset from the ends to cut the rail span (see calcs).
LEG_XY = [(250.0, H), (750.0, H), (250.0, CELL_Y - H), (750.0, CELL_Y - H)]
L_LEG = 110.0
T_FOOT_BRACKET = 4.83      # 5052-H32 0.190" (SendCutSend stock) — UNVERIFIED thickness availability
# Foot bracket orientation (03-review, MCORE-127): the up-flange bears on the leg's inner X face (towards X = 500),
# never on the outer Y face, so nothing passes the 850 mm footprint (it stuck out 4.83 mm at Y = 0 and Y = 850).
# Levelling foot (03-review, BOM FRM-BAS-C13): Elesa base LS.A-40-8.5-AS (code 340229): D 40, NBR 70 Sh A no-slip
# disk, height with disk h3 = 20 mm, max limit static load 7000 N (713 kg), 23 g (Elesa-Ganter "BASE LS.A - LV.A -
# LV.F - LV.FO", 4/2026, https://www.elesa-ganter.com/siteassets/PDF/EN/BASE%20LS.A%20-%20LV.A%20-%20LV.F%20-%20LV.FO.pdf)
# + Elesa M6 threaded stem with an 8.5 mm ball (stem code per Elesa's base/stem combination table, UNVERIFIED) + an
# M6 ISO 4035 jam nut under the bracket. Nominal pad-to-bracket height = h3 20 + 5 mm exposed stem incl. the jam nut.
FOOT_BASE_H = 20.0         # Elesa LS.A-40-8.5-AS h3 (base incl. no-slip disk)
FOOT_STEM_NOM = 5.0        # exposed M6 stem between base top and bracket underside, nominal (incl. jam nut 3.2 mm)
H_FOOT_NOM = FOOT_BASE_H + FOOT_STEM_NOM   # = 25.0, unchanged: keeps the 139.8 mm under-deck height (03-review)
H_FOOT_ADJ = 10.0          # +/- adjustment used for levelling (stem length >= 5 + 10 + bracket + 10 engagement)
FOOT_D = 40.0              # Elesa LS.A-40 base diameter

# Corner / hold-down brackets (03-review, ADR-0017 BAS-2 <= 25 g): one bent 5052-H32 0.125" angle from SendCutSend
# (FRM-BAS-P07) for both the 40 structural brackets and the 36 deck hold-downs. Outer legs 40 x 40, width 36, one
# 6.6 mm hole per leg 20 mm from the outer face of the other leg (= a slot-8 groove centre on a 40 profile; for a
# hold-down the deck hole lands 20 mm off the member face = HOLD_OFFSET 40 mm from the member centreline).
CB_T = 3.175               # 0.125" 5052-H32 (SendCutSend bending stock)
CB_W = 36.0
CB_LEG = 40.0
CB_HOLE_FROM_BEND = 20.0

Z_GRID_BOTTOM = H_FOOT_NOM + T_FOOT_BRACKET + L_LEG
Z_GRID_TOP = Z_GRID_BOTTOM + P
Z_DECK_TOP = Z_GRID_TOP + T_DECK

# --------------------------------------------------------------------------------------------
# Station zones (plan.md 3.1). WIO X 0-330 is in plan.md 3.1 since v1.1 (change log row 22; ICD-01 aligned 03-review).
# --------------------------------------------------------------------------------------------
# Each zone is a list of rectangles (x0, y0, x1, y1); zones do not overlap.
ZONES = {
    "WET": [(0, 550, 330, 850)],
    "CTS": [(330, 650, 620, 850)],
    "PRS": [(620, 300, 1000, 850)],
    "CUR": [(0, 300, 250, 550)],
    "RCK": [(0, 150, 250, 300)],
    "WIO": [(0, 0, 330, 150)],
    "FDR": [(620, 0, 1000, 300)],
    "ARM": [(330, 0, 620, 150), (250, 150, 620, 550), (330, 550, 620, 650)],  # remainder around the arm
}
ARM_C = (480.0, 400.0)         # plan.md 3.1

# Under-deck reservations on the bench (R05, R15, R16; 03-review 2026-12-14). (name, x0, y0, x1, y1, z_max, use).
# z_max <= 125 keeps 4.8 mm under the grid with the feet screwed fully down (129.8, C2). Clear of the 4 legs, the
# ELC placeholders in 00-program/layout/placements.yaml and of each other; the wet zone footprint stays free of
# electronics (SAF-HAZ FMEA E-04).
UNDER_DECK = [
    ("WASTE", 25.0, 560.0, 325.0, 805.0, 125.0, "waste bottles in segregated containment (WET-EXH); no electronics"),
    ("VAC PUMP", 345.0, 600.0, 485.0, 800.0, 125.0, "vacuum pump on isolation mounts, standing on the bench (R15)"),
    ("AIR", 800.0, 620.0, 975.0, 820.0, 125.0,
     "air inlet push-in fitting, lockout (shut-off) valve, 5 um filter, S2 sensor, precision regulator (ICD-07 7.5)"),
]

# Pass-throughs: obround slots, (zone, cx, cy, length X, width Y). R09: >= 80 x 40, clear of members.
PT_L, PT_W = 80.0, 40.0
PASS_THROUGHS = [
    ("WET", 150.0, 575.0),
    ("CTS", 400.0, 675.0),
    ("PRS", 680.0, 500.0),
    ("CUR", 125.0, 325.0),
    ("RCK", 125.0, 200.0),
    ("WIO", 150.0, 100.0),
    ("FDR", 680.0, 250.0),
    ("ARM", 350.0, 580.0),
]

# --------------------------------------------------------------------------------------------
# Arm pedestal (R06, R11). B601-DM base: 4 holes on a 64 x 64 square (Seeed STEP, see calcs).
# --------------------------------------------------------------------------------------------
ARM_SQ = 64.0
PED_X0, PED_Y0, PED_X1, PED_Y1 = 395.0, 325.0, 565.0, 475.0   # pedestal footprint (global)
T_PED = 6.35
PED_FRAME_BOLTS = [(425.0, 400.0), (550.0, 400.0), (500.0, 350.0), (500.0, 450.0)]  # M6 into T-nuts
ARM_SCREWS = [(ARM_C[0] + sx * ARM_SQ / 2, ARM_C[1] + sy * ARM_SQ / 2) for sx in (-1, 1) for sy in (-1, 1)]

# --------------------------------------------------------------------------------------------
# Hold-downs (deck to interior members): bracket on the member side face, M6 screw from below into
# a tapped deck hole at HOLD_OFFSET from the member centreline. Perimeter: M6 clearance holes in the
# band straight into the perimeter rail T-slots (shared with the FRM-ENC cage, R13).
# --------------------------------------------------------------------------------------------
HOLD_OFFSET = P / 2 + CB_HOLE_FROM_BEND   # 40 mm: set by the P07 bent bracket (hole 20 mm off the member face)
HOLD_Y = [112.5, 312.5, 537.5, 762.5]
PERIM_PITCH_X = [100, 200, 300, 400, 470, 530, 600, 700, 800, 900]
PERIM_PITCH_Y = [100, 200, 300, 400, 500, 600, 700]
DATUM_MARKS = [(10.0, 10.0, "plate1 datum (0,0) mark"), (510.0, 10.0, "plate2 front-left mark")]


@dataclass
class Hole:
    x: float
    y: float
    d: float
    kind: str              # grid | hold | perim | ped_bolt | head_relief | mark


@dataclass
class Slot:
    cx: float
    cy: float
    length: float
    width: float
    name: str


@dataclass
class Notch:                # half hole on the seam edge (each plate gets one half)
    x: float
    y: float
    d: float


@dataclass
class DeckLayout:
    holes: list[Hole] = field(default_factory=list)
    slots: list[Slot] = field(default_factory=list)
    notches: list[Notch] = field(default_factory=list)
    removed_grid: int = 0


def _slot_dist(px: float, py: float, s: Slot) -> float:
    """Distance from a point to an obround slot boundary (negative inside)."""
    r = s.width / 2
    half = s.length / 2 - r
    dx = max(abs(px - s.cx) - half, 0.0)
    dy = py - s.cy
    return math.hypot(dx, dy) - r


def _clear(h: Hole, others: list[Hole], slots: list[Slot], notches: list[Notch]) -> bool:
    for o in others:
        if math.hypot(h.x - o.x, h.y - o.y) - (h.d + o.d) / 2 < MIN_WEB:
            return False
    for s in slots:
        if _slot_dist(h.x, h.y, s) - h.d / 2 < MIN_WEB:
            return False
    for n in notches:
        if math.hypot(h.x - n.x, h.y - n.y) - (h.d + n.d) / 2 < MIN_WEB:
            return False
    return True


def _in_pedestal(x: float, y: float, margin: float = 0.0) -> bool:
    return PED_X0 - margin <= x <= PED_X1 + margin and PED_Y0 - margin <= y <= PED_Y1 + margin


def deck_layout(d_grid: float | None = None) -> DeckLayout:
    """d_grid: size of the grid and hold-down holes (default D_GRID; D_TAP_M6 gives the SendCutSend-tapped variant)."""
    global D_GRID
    saved = D_GRID
    if d_grid is not None:
        D_GRID = d_grid
    try:
        return _deck_layout()
    finally:
        D_GRID = saved


def _deck_layout() -> DeckLayout:
    L = DeckLayout()
    L.slots = [Slot(cx, cy, PT_L, PT_W, z) for z, cx, cy in PASS_THROUGHS]
    L.notches = [Notch(x, y, D_CLR_M6) for x, y in PED_FRAME_BOLTS if abs(x - SEAM_X) < 1e-6]

    fixed: list[Hole] = []
    # pedestal frame bolts not on the seam, arm screw-head reliefs
    fixed += [Hole(x, y, D_CLR_M6, "ped_bolt") for x, y in PED_FRAME_BOLTS if abs(x - SEAM_X) > 1e-6]
    fixed += [Hole(x, y, D_HEAD_M4, "head_relief") for x, y in ARM_SCREWS]
    # perimeter band holes (front/back on Y = 20 / 830, sides on X = 20 / 980, plus corners)
    for x in PERIM_PITCH_X:
        fixed += [Hole(x, H, D_CLR_M6, "perim"), Hole(x, CELL_Y - H, D_CLR_M6, "perim")]
    for y in PERIM_PITCH_Y:
        fixed += [Hole(H, y, D_CLR_M6, "perim"), Hole(CELL_X - H, y, D_CLR_M6, "perim")]
    for cx, cy in ((H, H), (CELL_X - H, H), (H, CELL_Y - H), (CELL_X - H, CELL_Y - H)):
        fixed.append(Hole(cx, cy, D_CLR_M6, "perim"))
    fixed += [Hole(x, y, D_MARK, "mark") for x, y, _ in DATUM_MARKS]

    # hold-downs on interior Y members and the arm cross members
    cand: list[Hole] = []
    for xm in (250.0, 500.0, 750.0, 865.0):
        for y in HOLD_Y:
            for s in (-1, 1):
                cand.append(Hole(xm + s * HOLD_OFFSET, y, D_GRID, "hold"))
    for x in (337.5, 637.5):
        for s in (-1, 1):
            cand.append(Hole(x, 400.0 + s * HOLD_OFFSET, D_GRID, "hold"))
    holds = [h for h in cand if not _in_pedestal(h.x, h.y, 5.0) and _clear(h, fixed, L.slots, L.notches)]
    fixed += holds

    # M6 grid: every 25 mm from the datum, outside the perimeter band, not on the seam line
    grid: list[Hole] = []
    removed = 0
    nx = int(CELL_X // GRID)
    ny = int(CELL_Y // GRID)
    for i in range(1, nx):
        x = i * GRID
        if x < BAND + 5 or x > CELL_X - BAND - 5 or abs(x - SEAM_X) < 1e-6:
            continue
        for j in range(1, ny):
            y = j * GRID
            if y < BAND + 5 or y > CELL_Y - BAND - 5:
                continue
            h = Hole(x, y, D_GRID, "grid")
            if _in_pedestal(x, y, 3.0) or not _clear(h, fixed, L.slots, L.notches):
                removed += 1
                continue
            grid.append(h)
    L.holes = fixed + grid
    L.removed_grid = removed
    return L


def plate_of(x: float) -> int:
    return 1 if x < SEAM_X else 2


def member_segments() -> list[tuple[str, tuple[float, float], tuple[float, float]]]:
    """Centreline segments of the top grid members as ((x0, y0), (x1, y1))."""
    out = []
    for name, axis, c, a, b in TOP_MEMBERS:
        out.append((name, (a, c), (b, c)) if axis == "x" else (name, (c, a), (c, b)))
    return out


def extrusion_cut_list() -> list[tuple[str, float, int]]:
    """(name, length mm, qty)."""
    cuts: dict[float, list[str]] = {}
    for name, _axis, _c, a, b in TOP_MEMBERS:
        cuts.setdefault(round(b - a, 1), []).append(name)
    out = [(", ".join(v), k, len(v)) for k, v in sorted(cuts.items(), reverse=True)]
    out.append(("legs", L_LEG, len(LEG_XY)))
    return out


if __name__ == "__main__":
    L = deck_layout()
    from collections import Counter
    print(Counter((h.kind, plate_of(h.x)) for h in L.holes))
    print("slots", len(L.slots), "notches", len(L.notches), "grid removed", L.removed_grid)
    print("deck top Z", Z_DECK_TOP, "grid bottom Z", Z_GRID_BOTTOM)
    print(extrusion_cut_list())
