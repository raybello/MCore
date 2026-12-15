"""WIO-CAS shared design parameters (mm, degrees, SI where noted). Imported by calcs/cas_calcs.py,
calcs/wio_arm_check.py, cad/cas_cad.py and img/render_wio.py, so the CAD and the calculations use the same numbers.

Frames
  Fu  unit frame (ADR-0018 "own local frame"): origin at the slot-1 wafer centre projected on the deck top (Z = 0 at
      the deck top), X/Y parallel to the bench frame, Z up. Bench position of the origin: SEAT_XY, Z = deck top 186.18
      (00-program/layout/placements.yaml).
  Fc  carrier frame = the ICD-03 paddle frame Fp of slot 1: origin at the slot-1 wafer centre in the seat plane
      (wafer underside), +Y = paddle insertion direction (toward the wafer stops and the flat), +Z up. Fc is Fu turned by
      HEADING - 90 deg about Z and lifted by Z_S[0]. Slot k (1..5) has its seat at Fc z = PITCH * (k - 1).
Every value is a design choice of this unit unless a source is given in the comment.
"""
import math
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[5]
WEE = REPO / "stations/arm-station/units/wafer-end-effector/02-design/calcs"
if str(WEE) not in sys.path:
    sys.path.insert(0, str(WEE))
import wee_params as WP  # noqa: E402  ARM-WEE (PR #61): the designed fork, the only paddle that enters the carrier

# ---------------------------------------------------------------- placement and hand-off (design 3; ARM-WEE Q5, MCORE-188)
DECK_TOP_Z = 186.18           # placements.yaml bench.deck_top_z (FRM-BAS)
SEAT_XY = (130.0, 120.0)      # wafer centre of every slot in the bench frame (ARM-WEE design 5 scan V, Q5)
HEADING = -110.0              # paddle insertion heading, bench frame (ARM-WEE Q5: -110 passes, -100/-90 hit the CUR lid)
N_SLOTS = 5                   # WIO-CAS-R01 "use 5 in MVP"
PITCH = 10.0                  # slot pitch (cas_calcs.py B: >= 7.55 for the 3.0 mm paddle between wafers; 10 gives margin)
Z_S = tuple(180.0 + PITCH * k for k in range(N_SLOTS))   # seats above the deck: 180 ... 220 (ARM-WEE Q5: z 180-220)
RETREAT_L = 90.0              # straight retreat at Z_s - 3 along -heading, then lift (cas_calcs.py C: tips clear the stack
                              # after 79.5 mm incl. DR-03; ARM-WEE V: 90 passes, 110 hits the CUR lid)
LIFT_L = 50.0                 # vertical lift after the retreat (as ARM-WEE V slot paths)
HOVER = WP.HOVER              # ICD-03 3.4
RELEASE = WP.RELEASE_DEPTH    # ICD-03 3.4
DR03 = WP.DR03                # +-1.5 mm capture (DR-03)
DR03_DEG = 2.0                # +-2 deg capture (DR-03)
PLACE_BACKOFF = 3.0           # a returned wafer is set down 3.0 mm short of the stops: with the DR-03 +1.5 mm errors in x
                              # and y it still clears the stop pins by 0.4 mm (cas_cad.py H; 0.75 and 2.0 mm touched a pin)

# ---------------------------------------------------------------- wafer (ICD-03 3.1)
WAFER_R = WP.WAFER_D / 2
WAFER_T = WP.WAFER_T_MAX
WAFER_D_TOL = 0.30            # +-0.3 mm diameter tolerance assumed for the order (SEMI M1 class; UNVERIFIED, PGM-BOM spec)
FLAT_DIST = WP.FLAT_DIST
FLAT_HALF_CHORD = WP.FLAT_HALF_CHORD
FLAT_SOP_DEG = 10.0           # SOP: flats loaded toward the stops (+Y) within +-10 deg by eye (design 4.3)

# ---------------------------------------------------------------- paddle envelope (ARM-WEE wee_params, Fp)
TINE_X = WP.TINE_X            # (43, 53)
TINE_TIP_Y = WP.TINE_TIP_Y    # 28
ROOT_Y = WP.ROOT_Y            # -44
PADDLE_T = WP.PADDLE_T + WP.PAD_PROUD   # 3.0 incl. pads
PAD_TOP = 0.0                 # pad top = Fp z 0 (wafer underside when carried)

# ---------------------------------------------------------------- carrier (WIO-CAS-M01...M06), all in Fc
SHELF_T = 2.0                 # 6061-T6 sheet 2.0 mm (shelf)
BUTTON_H = 0.5                # PEEK contact buttons stand 0.5 mm proud of the shelf (wafer underside 0.5 above the shelf)
SHELF_TOP = -BUTTON_H         # shelf top under its slot seat
SHELF_BOT = SHELF_TOP - SHELF_T
SHELF_HALF_W = 38.5           # |x| <= 38.5 between the tines (inner edge 43: 4.5 mm, DR-03 +-1.5 mm and +-2 deg use up to
                              # 2.9 mm at the front corners, cas_cad.py H), narrower than a Ø80 seat (DR-04)
SHELF_FRONT_Y = -39.0         # front edge (root bar at y <= -44 + 1.5 DR-03 -> 3.5 mm margin)
EAR_Y = (34.5, 46.5)          # ears to the posts behind the tine tips (tips 28 + 1.5 + 1.85 for 2 deg -> 31.35)
EAR_BOSS_R = 6.5              # ear ends round around the posts (front-wall distance)
SHELF_CORNER_R = 3.0
BUTTON_D = 4.0
BUTTON_R = 48.5               # contact radius (ARM-WEE pads at r 48.5: same band r 47-50, ICD-03 3.1)
BUTTON_ANG = (-45.0, -135.0, 65.0, 115.0)   # front corners between tines and root; two at the back, under the wafer
                              # even with the flat 10 deg off (cas_calcs F)
STOP_D = 3.0                  # PEEK stop pins
STOP_R = WAFER_R + STOP_D / 2  # pin centre at r 51.5: face at r 50.0 = wafer edge
STOP_ANG = (55.0, 125.0)      # clear of the flat: flat half-angle 19.0 deg + SOP 10 deg -> flat within 61...119 deg
STOP_TOP = 1.0                # pin top above the seat (wafer underside), 45 deg x 0.3 chamfer
POST_XY = ((44.0, 40.0), (-44.0, 40.0))   # 2 posts (Ø5 h6 ground rods in Ø10 round spacers) behind the tine tips; the -x post
                              # sets the distance to the front wall (cas_cad.py C)
POST_D = 10.0
ROD_D = 5.0                   # Ø5 h6 303 ground shaft, both ends tapped M3 (Misumi PSFJ class); shelves Ø5 H7
ROD_HOLE = 5.0
SPACER_L = PITCH - SHELF_T    # 8.0 mm spacer tubes between shelf ears
BOT_T, TOP_T = 6.0, 6.0       # bottom and top plates, 6061
BOT_TOP = -12.0               # bottom plate top: 12 mm under slot 1 (ICD-03 3.3: >= 8 mm proud under the footprint)
TOP_BOT = PITCH * N_SLOTS + SHELF_BOT    # top plate underside where a 6th shelf would be: 47.5
PLATE_R = 56.0                # bottom/top plate: disc r 56 + post bosses
BAR_XY = (0.0, -55.0)         # removable retaining bar (Ø6 rod) across the open front, removed before the arm enters
BAR_D = 6.0
HANDLE_H = 20.0               # printed handle on the top plate
BALL_D = 7.938                # 5/16 in chrome-steel balls (COTS, grade 25), 3 under the bottom plate
BALL_R_CIRC = 40.0            # on a circle r 40 at Fc angles below (CG inside the triangle, cas_calcs.py D)
BALL_ANG = (90.0, 210.0, 330.0)
VEE_PIN_D = 4.0               # 2 x Ø4 m6 dowel pins per vee (radial grooves, Maxwell coupling)
VEE_PIN_A = 3.5               # half-spacing of the pin pair
VEE_PIN_L = 14.0

# ---------------------------------------------------------------- nest and base (WIO-CAS-P01, M07)
NEST_TOP = BOT_TOP - BOT_T - (math.sqrt((BALL_D / 2 + VEE_PIN_D / 2) ** 2 - VEE_PIN_A ** 2))  # vee-pin axis plane, Fc z
NEST_HALF = 45.0              # printed pedestal 90 x 90 (Fc), hollow, PETG
GUIDE_ANG = (30.0, 150.0)     # 2 lead-in posts behind/beside the carrier (none toward the rack slot 5 fork or the
                              # prealigner path: wio_arm_check N, pal_cad H); the operator sets the carrier against them
GUIDE_CLEAR = 1.0             # lead-in fins: 1 mm radial clearance at the plate, 45 deg chamfer 4 mm (capture +-5)
# WIO station base plate (carries WIO-PAL too): 6061 8 mm, ICD-01 type P, bench frame
BASE_X = (62.0, 322.0)
BASE_Y = (62.0, 162.0)
BASE_T = 8.0
BASE_PAD_H = 1.0              # 3 contact pads 1.0 proud (ICD-01 1.4)
L1 = (87.5, 87.5)             # Ø8 H7 hole on G(3, 3) (ICD-01 grid x = 12.5 + 25 i)
L2 = (287.5, 87.5)            # Ø8 H7 slot on G(11, 3), long axis toward L1; 200 apart (>= 150, ICD-01 1.4)
CLAMPS = ((87.5, 137.5), (287.5, 137.5), (187.5, 87.5))   # 3 x M6 on grid holes
PADS = ((80.0, 70.0), (310.0, 70.0), (187.5, 152.0))
PASS_THROUGH = (187.5, 137.5, 50.0, 20.0)   # harness/tube pass-through (centre x, y, size) for WIO-PAL (V7 line, cables)

# ---------------------------------------------------------------- sensors (ELC-IOB inputs, ICD-06 din/)
SEATED_SW = "Omron D2F-01L class subminiature switch, roller lever (UNVERIFIED part), 24 V input"
BAR_REED = "reed switch + Ø4 x 4 NdFeB magnet in the bar head, 24 V input"

# ---------------------------------------------------------------- materials (cas_calcs.py)
RHO_AL, E_AL, SY_AL = 2700.0, 68.9e9, 276e6   # 6061-T6 (ASM)
RHO_PEEK, RHO_PETG, RHO_STEEL = 1320.0, 1270.0, 7800.0
G = 9.81


# ---------------------------------------------------------------- frames
ROT = HEADING - 90.0          # Fu -> Fc rotation about Z


def fc_to_fu(p):
    """Fc (x, y, z) -> Fu (x, y, z)."""
    x, y, z = p
    c, s = math.cos(math.radians(ROT)), math.sin(math.radians(ROT))
    return np.array((c * x - s * y, s * x + c * y, z + Z_S[0]))


def fc_to_bench(p):
    u = fc_to_fu(p)
    return np.array((u[0] + SEAT_XY[0], u[1] + SEAT_XY[1], u[2] + DECK_TOP_Z))


def fc_to_deck(p):
    """deck frame (bench x, y; z above the deck top), used by the ARM-INT model (metres there)."""
    u = fc_to_fu(p)
    return np.array((u[0] + SEAT_XY[0], u[1] + SEAT_XY[1], u[2]))


def bench_to_fu(x, y):
    return (x - SEAT_XY[0], y - SEAT_XY[1])


def seat_deck(k):
    """slot k (1..5) seat point in the deck frame (mm)."""
    return np.array((SEAT_XY[0], SEAT_XY[1], Z_S[k - 1]))
