"""FRM-STD cell stand: every dimension in one place (mm). Used by stand_cad.py, the calcs, the drawings and the guide.

Stand frame (ADR-0018 style, local): origin on the floor below the front-left corner of the top, X right, Y back, Z up.
The cell's bench frame (plan.md 3.1) sits at (OX, OY, H_TOP) in this frame: its feet land on the front and back
beams (FRM-BAS legs at X 250 / 750, Y 20 / 830, FRM-BAS 02-design/cad/layout.py LEG_XY).

Lumber is Canadian SPF, actual sizes (NLGA / CSA O141 dressed sizes): 2x4 = 38 x 89, 2x6 = 38 x 140.
Plywood is 3/4 in Canadian spruce plywood, actual 18.5 mm (CSA O151 CSP, the Home Depot 1000401027 sheet).
"""
from __future__ import annotations

IN = 25.4

# ---------------------------------------------------------------- stock
T = 38.0          # 2x thickness
W4 = 89.0         # 2x4 width
W6 = 140.0        # 2x6 width
TP = 18.5         # 3/4 in spruce plywood
SHEET = (2438.0, 1219.0)   # 4 x 8 ft sheet (8 ft along X of the sheet)
BOARD = 2438.0             # 8 ft board
KERF = 3.2                 # 1/8 in circular-saw kerf
TRIM = 10.0                # squaring cut at each board end (factory ends are often split or out of square)

# ---------------------------------------------------------------- cell interface (FRM-BAS, FRM-ENC)
CELL = (1000.0, 850.0)                  # SYS-001 footprint, FRM-BAS-R01
CELL_FEET = [(250.0, 20.0), (750.0, 20.0), (250.0, 830.0), (750.0, 830.0)]   # FRM-BAS layout.py LEG_XY
FOOT_D = 25.0                           # Ganter GN 343.2-25-M6 base Ø25, the foot being bought (FRM-BAS-C13 in
                                        # 00-program/bom/frame-enclosure-canada.md, owner action MCORE-194); the
                                        # FRM-BAS design text still names Elesa LS.A-40 (Ø40, M8+ only, outside DR-09)
POCKET_D = 1.125 * IN                   # 1-1/8 in Forstner: 28.6 mm, 1.8 mm radial clearance on the Ø25 foot
                                        # (with Ø40 Elesa feet use 1-3/4 in = 44.45 mm: same rule, foot + 3-5 mm)
POCKET_DEPTH = 3.0                      # the cell feet are raised 3 mm at levelling to keep the FRM-ENC skirt gap

# ---------------------------------------------------------------- overall
# Owner direction 2026-12-15 (FRM-STD-R01): the stand fits the owner's floor space 1400 (X) x 840 (Y); the 840 mm
# back is a hard wall. Everything of the stand stays inside it in plan (top, feet, blocks, caster swivel, ballast).
W = 1400.0                  # top width (X), 55-1/8 in
D = 840.0                   # top depth (Y), 33-1/16 in
CELL_ENV = (0.5, 996.0, 0.5, 846.0)      # cell plan bounding box in its bench frame (FRM-ENC-R07, ICD-10 §10.1)
CASTER_H = 102.0            # Footmaster GD-80F overall height on the wheel (Tente catalogue 2024, GD F table)
SILL_T = 2 * T              # two 2x6 laid flat, glued
Z_SILL0 = CASTER_H
Z_SILL1 = Z_SILL0 + SILL_T  # 178
TOP_T = 2 * TP              # two layers of plywood
H_TOP = 762.0               # top surface on the wheels (owner: about 30 in); +3..+15 mm when standing on the pads
Z_TOP0 = H_TOP - TOP_T      # 725: underside of the top = top of the aprons and legs
Z_APRON0 = Z_TOP0 - W6      # 585
L_LEG = Z_TOP0 - Z_SILL1    # 547
Z_RAIL0, Z_RAIL1 = Z_SILL1, Z_SILL1 + W6          # 178..318 lower rails stand on the sills
Z_SHELF0, Z_SHELF1 = Z_RAIL1, Z_RAIL1 + TP        # shelf on the rails
Z_PANEL0, Z_PANEL1 = Z_SILL0, Z_TOP0              # shear panels cover sill .. apron

# ---------------------------------------------------------------- cell position on the stand
OY = D - CELL_ENV[3]        # -6: the cell's back face (bench y 846) flush with the stand back (owner, 2026-12-15)
FRONT_OVERHANG = -(OY + CELL_ENV[2])     # 5.5 mm: the cell front sticks out past the stand front (owner accepted)
OX = 294.0                  # left allowance 294.5 (WET side), right allowance 110 (mains / air / data): see design.md
LEFT_ALLOW = OX + CELL_ENV[0]
RIGHT_ALLOW = W - (OX + CELL_ENV[1])
FEET = [(OX + x, OY + y) for x, y in CELL_FEET]   # (544, 14) (1044, 14) (544, 824) (1044, 824)

# ---------------------------------------------------------------- Y layout (front to back)
# The frame fills the 840 mm: front beam flush with the front edge, back panel D flush with the back edge. The cell's
# front feet (y 14) stand over the front outer ply G (0..38); the back feet (y 824) over the back beam, which is the
# glued laminate D + G + H (745.5..840): the foot centre is 2.5 mm into D, the 37 mm top spreads it over D and G.
Y_FEET_F = OY + CELL_FEET[0][1]          # 14
Y_FEET_B = OY + CELL_FEET[2][1]          # 824
Y_PANEL_B = (D - TP, D)                  # back panel D             821.5 .. 840
Y_GF = (0.0, T)                          # front apron outer ply G   0 .. 38
Y_HF = (T, 2 * T)                        # front apron inner ply H   38 .. 76
Y_GB = (Y_PANEL_B[0] - T, Y_PANEL_B[0])  # back apron outer ply G    783.5 .. 821.5
Y_HB = (Y_GB[0] - T, Y_GB[0])            # back apron inner ply H    745.5 .. 783.5
Y0, Y1 = Y_GF[0], Y_GB[1]                # frame outer faces 0 .. 821.5
Y_LEG_F = (Y_GF[1], Y_GF[1] + W4)        # front legs 38 .. 127
Y_LEG_B = (Y_GB[0] - W4, Y_GB[0])        # back legs 694.5 .. 783.5
assert Y_GF[0] <= Y_FEET_F <= Y_GF[1] and Y_GB[0] <= Y_FEET_B <= D

# ---------------------------------------------------------------- X layout (left to right, mirrored)
X_PANEL_L = (0.0, TP)
X_J_L = (TP, TP + T)                     # side apron J      18.5 .. 56.5
X_LEG_L = (TP + T, TP + T + 2 * T)       # leg (2 plies)     56.5 .. 132.5
X_SILL_L = (TP, TP + W6)                 # sill              18.5 .. 158.5


def mirror_x(a: tuple[float, float]) -> tuple[float, float]:
    return (W - a[1], W - a[0])


X_PANEL_R, X_J_R, X_LEG_R, X_SILL_R = (mirror_x(a) for a in (X_PANEL_L, X_J_L, X_LEG_L, X_SILL_L))
X_IN0, X_IN1 = TP, W - TP                # between the side panels: 18.5 .. 1381.5
X_H = (X_LEG_L[1], X_LEG_R[0])           # inner apron plies between the legs
LEG_XC = [(X_LEG_L[0] + X_LEG_L[1]) / 2, (X_LEG_R[0] + X_LEG_R[1]) / 2]
LEG_YC = [(Y_LEG_F[0] + Y_LEG_F[1]) / 2, (Y_LEG_B[0] + Y_LEG_B[1]) / 2]
# ---------------------------------------------------------------- support: steel levelling feet (parked) + casters (rolling)
# PM review round 1 (PR #76): the parked stand stands on 4 hard steel feet at the sill ends (no rubber in the load
# path), the casters only roll. Feet: Ganter GN 343.2-60-M16-80-OS (steel base Ø60, no cap, M16 stud, property
# class 5.8, static load 7 kN; ganternorm.com GN 343.2 table, row d1 60 / M16, l3 = 37.5 base height, A/F 24).
FOOT_HARD = dict(d1=60.0, thread=16.0, d3=13.546, l1=80.0, l3=37.5, af=24.0, static_kN=7.0)  # d3: ISO 724 minor dia
BLOCK_PLIES = 2                          # foot block N: 2 plies of 3/4 in plywood glued under each sill end
BLOCK_T = BLOCK_PLIES * TP               # 37
BLOCK_L = 75.0                           # along the sill (Y)
Z_BLOCK0 = Z_SILL0 - BLOCK_T             # 65: block underside (jam nut 52-65, stud exposed 14.5 below it)
FEET_HARD = [(x, y) for y in (Y0 + BLOCK_L / 2, Y1 - BLOCK_L / 2)
             for x in (X_SILL_L[0] + 41.5, X_SILL_R[1] - 41.5)]      # (60, 73) (1312, 73) (60, 884) (1312, 884)
SWIVEL_R = 77.5                          # GD-80 swivel radius (Tente catalogue, GD S table)
CASTER_Y = (Y0 + BLOCK_L + SWIVEL_R, Y1 - BLOCK_L - SWIVEL_R)      # 188, 769: the wheel never swings under a block
CASTERS = [(x, y) for y in CASTER_Y for x in LEG_XC]
FOOT_LIFT = 3.0                          # parked: feet screwed down until the wheels are 3 mm off the floor
# Ballast (PM round 1, change 1): 2 x 30 kg bags of concrete mix in a closed tote on the shelf, front-left, so every
# foot keeps >= 20 kg under every design-load corner case (calc S2).
BALLAST = dict(kg=60.0, x=380.0, y=345.0, size=(400.0, 600.0, 240.0))   # 2 bags flat, one on the other
BALLAST_BOX = (BALLAST["x"] - 200.0, BALLAST["x"] + 200.0, BALLAST["y"] - 300.0, BALLAST["y"] + 300.0)  # 180..580, 45..645
# Ballast cleats P (owner round 2: ballast fixed so it cannot slide): 2x4 on edge (38 wide, 89 tall) screwed to the
# shelf from below around the bags.
CLEATS = [("front", (BALLAST_BOX[0] - T, BALLAST_BOX[1] + T, BALLAST_BOX[2] - T, BALLAST_BOX[2])),
          ("back", (BALLAST_BOX[0] - T, BALLAST_BOX[1] + T, BALLAST_BOX[3], BALLAST_BOX[3] + T)),
          ("left", (BALLAST_BOX[0] - T, BALLAST_BOX[0], BALLAST_BOX[2], BALLAST_BOX[3])),
          ("right", (BALLAST_BOX[1], BALLAST_BOX[1] + T, BALLAST_BOX[2], BALLAST_BOX[3]))]

# ---------------------------------------------------------------- fasteners (positions in part-local terms)
BOLT_D = 3 / 8 * IN                      # 3/8-16 carriage bolts and lag screws
BOLT_FROM_OUTER = 60.0                   # Y-bolts pass the leg 60 mm from its outer side face (16 from the inner face)
Z_BOLT_APRON = (Z_TOP0 - 40.0, Z_TOP0 - 80.0, Z_TOP0 - 120.0)   # 685, 645, 605: >= 4D from the loaded (top) edge
Z_BOLT_RAIL = (Z_RAIL1 - 38.0, Z_RAIL1 - 98.0)   # 280, 220
Z_LAG_SIDE = (Z_TOP0 - 60.0, Z_TOP0 - 100.0)     # 665, 625: side-apron lag screws, between the Y-bolt levels
LAG_SIDE_LEN = 3.0 * IN                  # 3/8 x 3 in lag in an 8 mm counterbore: 30 in J + 46 in the leg (>= 4D),
                                         # tip 9 mm short of the Y-bolt holes
CASTER_PLATE = 90.0                      # GD-80F plate 90 x 90, holes 70 x 70, Ø9 (Tente catalogue)
CASTER_HOLES = 70.0
CASTER_LAG = (5 / 16 * IN, 2.5 * IN)     # 5/16 x 2-1/2 in lag screws into the 76 mm sill

# ---------------------------------------------------------------- parts (letter, name, stock, qty, length, width, thickness)
# Plywood parts: length along X of the part as drawn, width along Y.
PARTS = [
    # id  name                                    stock   qty  L        W        T
    ("A", "Top, lower layer",                     "ply",  1,   W,       D,       TP),
    ("B", "Top, upper layer (foot pockets)",       "ply",  1,   W,       D,       TP),
    ("C", "Side shear panel",                     "ply",  2,   Y1 - Y0, Z_PANEL1 - Z_PANEL0, TP),
    ("D", "Back shear panel",                     "ply",  1,   W,       Z_PANEL1 - Z_PANEL0, TP),
    ("E", "Bottom shelf (4 corner notches)",       "ply",  1,   X_IN1 - X_IN0, Y1 - Y0, TP),
    ("G", "Apron outer ply, front and back",       "2x6",  2,   X_IN1 - X_IN0, W6, T),
    ("H", "Apron inner ply, front and back",       "2x6",  2,   X_H[1] - X_H[0], W6, T),
    ("J", "Side apron",                           "2x6",  2,   Y_GB[0] - Y_GF[1], W6, T),
    ("K", "Leg ply (2 per leg)",                  "2x4",  8,   L_LEG,   W4,      T),
    ("L", "Lower rail, front and back",            "2x6",  2,   X_IN1 - X_IN0, W6, T),
    ("M", "Sill ply (2 per sill, laid flat)",      "2x6",  4,   Y1 - Y0, W6,      T),
    ("N", "Foot block ply (2 per foot, 4 feet)",   "ply",  8,   W6,      BLOCK_L, TP),
    ("P", "Ballast cleat, long (2x4 on edge)",     "2x4",  2,   400.0 + 2 * T, W4, T),
    ("Q", "Ballast cleat, short (2x4 on edge)",    "2x4",  2,   600.0,   W4,      T),
]
SHELF_NOTCH = (X_LEG_L[1] - X_IN0, Y_LEG_F[1] - Y0)   # 114 x 127 notch at each shelf corner around the legs

# Densities for the mass estimate: SPF 12 % MC ~ 420 kg/m3 (CSA O86 Table A.13.1 SPF G = 0.42, oven-dry basis,
# x 1.0 for 12 % MC water content is ~ +12 %: 0.42 x 1000 x 1.12 = 470 is the upper bound used); spruce plywood
# ~ 26 kg per 18.5 mm 4x8 sheet (Home Depot 1000401027 "packaged weight 55 lbs" = 24.9 kg / 2.97 m2 / 0.0185 m
# = 453 kg/m3).
RHO_SPF = 470.0
RHO_PLY = 453.0


def part(pid: str):
    for p in PARTS:
        if p[0] == pid:
            return p
    raise KeyError(pid)


if __name__ == "__main__":
    print(f"top {W} x {D}, H {H_TOP}, legs {L_LEG}, feet {FEET}")
    print(f"casters {CASTERS}")
    for p in PARTS:
        print(p)
