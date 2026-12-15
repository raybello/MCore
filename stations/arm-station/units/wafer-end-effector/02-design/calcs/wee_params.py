"""ARM-WEE shared design parameters (mm, degrees, SI where noted). Imported by calcs/wee_calcs.py,
calcs/wee_arm_check.py, cad/wee_cad.py and img/render_wee.py, so the CAD and the calculations use the same numbers.

Frames
  Fp  paddle frame (ICD-03 3.2): origin under the wafer centre in the pad-top plane, +Y from the paddle root toward
      the tine tips (insertion direction), +Z up when the paddle is level. The wafer underside lies in z = 0.
  Fm  ARM-ATC tool frame (atc_params.py): origin on the changer axis in interface T (master face = tool-plate pad tops),
      +Z toward the arm flange, +X = tool x of the 5 deg wedge frame. Our export (ADR-0018 "own frame") is in Fm, so
      the fork mates with ARM-ATC.STEP and sits on a rack cradle with +Z up.
  The fork pose is ARM-INT's allocation (arm_model.py FORK_*: paddle level, flange pitched 30 deg down, paddle yawed
  -30 deg from the flange heading, wafer centre 170 mm ahead of and 60 mm below the flange centre) combined with the
  ARM-ATC 5 deg wedge (atc_params.WEDGE_DEG): the master axis is tilted 5 deg from the flange normal toward the flange
  +x. fp_from_fm() builds the rigid transform from these numbers; nothing is hand-copied.

Every value is a design choice of this unit unless a source is given in the comment.
"""
import math

import numpy as np

# ---------------------------------------------------------------- inputs from other units (do not change here)
FORK_PITCH = 30.0             # deg, ARM-INT design 4.3 / arm_model.FORK_PITCH
FORK_CRANK = -30.0            # deg, ARM-INT design 4.3 / arm_model.FORK_CRANK (flange heading = paddle heading - 30)
FORK_LH, FORK_V = 170.0, 60.0  # wafer centre ahead of / below the flange centre (arm_model.FORK_LH, FORK_V)
L_ATC = 35.0                  # flange-face centre -> interface T along the master axis (atc_params.L_ATC)
WEDGE = 5.0                   # deg, ATC-M01 wedge (atc_params.WEDGE_DEG, ARM-ATC review Q7)
FORK_MASS_CAP_G = 180.0       # ARM-INT design 4.3 / D1: fork incl. its tool plate <= 0.18 kg
TOOL_MASS_CAP_G = 250.0       # ICD-02 2.3 / ICD-04 4.1: any tool incl. its plate
TP_MASS_G = 20.3              # ATC-TP tool plate (ARM-ATC cad_report.json)
TP_BOT = -4.30                # ATC-TP underside in Fm (atc_params.TP_BOT)
TP_KEEPOUT_R, TP_KEEPOUT_Z = 24.5, -7.0   # tool parts inside Ø49 down to z -7.0 in Fm (ARM-ATC-R14, ICD-04 change)
TP_SCREW = 15.0               # 4 x M3 on a 30 mm square in the plate (atc_params.TP_SCREW), tapped in the plate
PLATE_SCREWS = ((1, 1), (1, -1), (-1, 1))   # 3 used; the -x-y one is under the strut (no key access)
U1_FM = (-6.0, 6.0)           # U1 vacuum port position in Fm (atc_params.PORTS["U1"])
U1_SUPPLY_KPA = -70.0         # kPa(g) vacuum header (ICD-04 4.5, ICD-07 7.5)
ID_FORK_OHM = 22_000          # tool ID resistor for the fork (atc_params.ID_CODES["fork"])

# ---------------------------------------------------------------- wafer (ICD-03 3.1, SYS-002)
WAFER_D = 100.0
WAFER_T = 0.525               # 500-550 um mean
WAFER_T_MAX = 0.550
WAFER_MASS_G = 9.6            # ICD-03 3.1 (C5)
FLAT_DIST = 47.29             # flat 47.29 mm from the centre, toward +Y in Fp at every hand-off (ICD-03 3.2)
FLAT_HALF_CHORD = 16.25
EDGE_EXCL = 3.0               # contact only at r >= 47 (ICD-03 3.1, ARM-WEE-R02)
BOW_MAX = 0.040               # mm, wafer bow, typical 100 mm prime-grade spec (SEMI M1 class; UNVERIFIED for the order)
E_SI, NU_SI, RHO_SI = 130e9, 0.28, 2330.0   # Si(100) in-plane modulus [Pa] (lowest direction), Poisson, density

# ---------------------------------------------------------------- paddle WEE-M02 (Fp), R01 / ICD-03 3.2
STOCK_T = 4.0                 # 6061-T6 plate, faced both sides (R01: milled from 4 mm on the Carvera)
PADDLE_T = 2.5                # metal thickness everywhere (tines, root, tail): + 0.5 pad = 3.0 (R01, ICD-03 3.3)
PAD_PROUD = 0.5               # pad top above the paddle top (ICD-03 3.2 proposal, kept)
PADDLE_TOP = -PAD_PROUD       # z of the paddle top in Fp
PADDLE_BOT = PADDLE_TOP - PADDLE_T   # -3.0: the tine bottom is at Z_s - 6 at release (ICD-03 3.4)
TINE_X = (43.0, 53.0)         # inner / outer edge |x| (ICD-03 3.2: inner span 86 +0.2/-0, tine 10 wide)
TINE_TIP_Y = 28.0             # tine tips; CTS-SPN and CUR-HOT assumed <= 30 (cts_params, cur_params TINE_TIP_Y)
TINE_TIP_R = 5.0              # outer tip corner radius
ROOT_Y = -44.0                # front edge of the root bar: every root part at y <= -44 (ICD-03 3.2, binding)
ROOT_BACK_Y = -62.0           # back edge of the full-width root bar
TAIL = ((53.0, -62.0), (53.0, -132.0), (19.0, -132.0), (19.0, -92.0), (-53.0, -62.0))  # root/tail outline (y <= -62)
INNER_R = 0.8                 # inner tine/root corner: R0.8 relief cut into the root bar, nothing inside the footprint (DR-08)

# pads WEE-P01..P03: static-dissipative PEEK, stadium land (long axis tangent to the wafer edge), vacuum slot on top
PADS = ((45.5, 16.8), (-45.5, 16.8), (0.0, -48.5))   # ICD-03 3.2 positions (C5), r = 48.5
PAD_L, PAD_W = 8.0, 2.2       # land: 8 long (tangential) x 2.2 wide (radial) -> r 47.4..49.6 at the pad centre
PAD_H = 1.1                   # pad thickness; sits in a 0.6 deep pocket, 0.5 proud
PAD_POCKET_D = PAD_H - PAD_PROUD
SLOT_L, SLOT_W, SLOT_D = 6.0, 0.8, 0.15   # vacuum slot in the land top (0.8 end mill)
PAD_HOLE_D = 0.8              # feed hole through the pad and the pocket floor into the channel
PAD_FIT = 0.02                # press fit, total interference on the stadium width

# vacuum channel on the paddle underside, closed by a polyimide film (Kapton, silicone adhesive, 260 C rated)
CH_W, CH_D = 1.2, 0.8         # groove
FILM_RECESS_W, FILM_RECESS_D = 3.0, 0.10
FILM_T = 0.065                # 1 mil polyimide + 1.5 mil silicone adhesive (3M 5413 class; UNVERIFIED part)
CH_TINE_X = 48.0              # groove along the tine centre line
CH_ROOT_Y = -48.5             # groove across the root bar under the root pad

# ---------------------------------------------------------------- neck WEE-M01 (Fm / Fp)
FLANGE_R = 24.0               # inside the Ø49 keep-out (TP_KEEPOUT_R 24.5) from the plate down to z -7.5
FLANGE_Z = (TP_BOT, -7.5)
COLLAR_R = 46.0               # 3 rack tabs (at VEE_ANG) below the keep-out depth reach r 46, inside the 80 x 80 tool
                              # square of the rack pitch (tabs near the diagonals)
TAB_W = 12.0                  # tab width
TAB_CHAMFER = 1.5             # 45 deg chamfer on the lower side edges of the tabs: the rack lead-in (ARM-RCK Q4 / MCORE-203)
# VEE_DEPTH 1.2 -> 2.0 and TAB_CHAMFER: ARM-RCK design review Q4 (PM, 2026-12-15, PR #68, MCORE-203): rack capture
# 2.00 mm / 2.86 deg (DR-03), Ø4 PEEK rack balls on the flanks; 1.3 mm of the 3.3 mm tab stays above the apex.
COLLAR_Z = (-7.5, -10.8)       # M3 x 10 SHCS: 3.5 mm in the tapped plate, tip 0.5 below the plate top
VEE_R, VEE_ANG, VEE_DEPTH = 40.0, (40.0, 140.0, 230.0), 2.0   # 3 radial 90 deg vees under the tabs (rack); angles set
                              # by the free-column scan in wee_cad.py (rack posts reach them from below) and so that the
                              # fork CG lies inside the vee triangle in the rack (wee_calcs.py N)
SCREW_CB_R = 3.0              # M3 x 8 SHCS heads under the collar (ISO 4762 head Ø5.5)
STRUT_ROOT = (-22.0, -2.0, -22.0, -1.5)  # (x0, x1, y0, y1) in Fm on the collar underside: over the -x-y screw position
                                        # (left empty: 3 of the 4 plate screws, wee_calcs E), clear of the U1 fitting
BASE_FP = (37.0, -116.0)      # base-pad centre in Fp (x, y): behind y -100 (PRS dock bar), right of the axis so the
                              # strut runs from the collar side away from the U1 fitting
BASE_SIZE = (32.0, 26.0, 7.0)  # x, y, height above the paddle top
STRUT_LAND = (-4.0, 15.0, -12.0, 1.0)    # strut footprint on the base top, relative to the base centre (x0, x1, y0, y1)
BASE_FIT = (-12.0, 2.0)        # M5 push-in fitting on the base top, relative to the base centre
FIT_D, FIT_L = 9.0, 14.0       # M5 x Ø3 push-in fitting envelope (SMC KQ2H03-M5 class; UNVERIFIED part)
BASE_SCREWS = ((-12.0, -8.0), (5.0, 9.0), (11.0, -9.0))    # M3 flat-head from below, relative to the base centre
BASE_DOWELS = ((2.0, -10.0), (-4.0, 9.0))               # Ø3 m6 dowels, relative to the base centre
ORING_U1 = "AS568-001"        # face seal at U1 (plate underside) and at the base/paddle joint (same as ICD-02 2.5)
HOLE_D = 1.6                  # drilled vacuum passages in the neck

# ---------------------------------------------------------------- materials and loads
RHO_AL = 2700.0
E_AL = 68.9e9
SY_AL = 276e6                 # 6061-T6 yield (ASM)
SU_AL = 310e6
FATIGUE_AL = 96e6             # 6061-T6, 5e8 cycles, R = -1 (ASM)
RHO_PEEK = 1420.0             # ESD PEEK (Semitron ESd 480 class; UNVERIFIED)
MU_PEEK_SI = (0.20, 0.25, 0.35)   # min / nominal / max friction PEEK on Si backside (UNVERIFIED: coupon test in 05)
PEEK_TMAX = 200.0             # C, short-term service of ESD PEEK grades (UNVERIFIED per grade)
T_WAFER_MAX = 115.0           # C: soft bake place/pick (ICD-03 3.4 CUR row); cure pick <= 60 C (CUR-HOT-R04)
DWELL_HOT_S = 10.0            # paddle over the 115 C plate <= 10 s (ICD-03 3.4)
G = 9.81
A_TRANSFER = 1.0              # m/s2 with a wafer (ARM-INT-R03 design 5)
ESD_R = (1e5, 1e9)            # ohm, wafer-contact surface to ground (static-dissipative range, ANSI/ESD S20.20 class)

# ---------------------------------------------------------------- hand-off motion (ICD-03 3.4)
RELEASE_DEPTH = 3.0
HOVER = 2.0
DR03 = 1.5
CASSETTE_PITCH = 4.76         # ICD-03 3.5 (UNVERIFIED), alternate slots used -> 9.52


# ---------------------------------------------------------------- frames
def _rot_fork():
    """Flange axes (columns x_f, y_f, z_f) in Fp for a level paddle (arm_model.R_flange_fork with heading +Y)."""
    p, h = math.radians(FORK_PITCH), math.radians(90.0 + FORK_CRANK)
    z = np.array([math.cos(p) * math.cos(h), math.cos(p) * math.sin(h), -math.sin(p)])
    x = np.array([math.sin(p) * math.cos(h), math.sin(p) * math.sin(h), math.cos(p)])
    return np.column_stack([x, np.cross(z, x), z])


def fp_from_fm():
    """(R, t): p_Fp = R @ p_Fm + t. Fm z = -master axis a, Fm x = tool x0 of the wedge frame (atc_arm_check.wedge_frame)."""
    Rf = _rot_fork()
    xf, zf = Rf[:, 0], Rf[:, 2]
    w = math.radians(WEDGE)
    a = math.sin(w) * xf + math.cos(w) * zf          # master axis, flange -> tool
    x0 = math.cos(w) * xf - math.sin(w) * zf
    zm = -a
    ym = np.cross(zm, x0)
    flange = np.array([0.0, -FORK_LH, FORK_V])       # flange-face centre in Fp
    T = flange + L_ATC * a
    return np.column_stack([x0, ym, zm]), T


def flange_in_fp():
    Rf = _rot_fork()
    return Rf, np.array([0.0, -FORK_LH, FORK_V])


R_PM, T_PM = fp_from_fm()


def fm_to_fp(p):
    return R_PM @ np.asarray(p, float) + T_PM


def fp_to_fm(p):
    return R_PM.T @ (np.asarray(p, float) - T_PM)


def base_top_z():
    return PADDLE_TOP + BASE_SIZE[2]
