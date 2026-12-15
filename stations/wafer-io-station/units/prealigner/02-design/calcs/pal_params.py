"""WIO-PAL shared design parameters (mm, degrees, SI where noted). Imported by calcs/pal_calcs.py, cad/pal_cad.py and
the WIO arm check (stations/wafer-io-station/units/cassette-load-port/02-design/calcs/wio_arm_check.py).

Frames
  Fu  unit frame (ADR-0018): origin on the spindle axis at the deck top (Z = 0 at the deck top), X/Y parallel to the
      bench frame, Z up. Bench position of the origin: SEAT_XY, Z = deck top 186.18.
  Fp  paddle frame at the prealigner hand-off (ICD-03 3.2): origin on the spindle axis in the chuck top plane (seat),
      +Y = insertion heading HEADING. Fp is Fu turned by HEADING - 90 deg about Z and lifted by Z_S.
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
import wee_params as WP  # noqa: E402

# ---------------------------------------------------------------- placement and hand-off (design 3; ARM-WEE Q5)
DECK_TOP_Z = 186.18
SEAT_XY = (255.0, 120.0)      # spindle axis, bench frame. ARM-WEE Q5 proposed (240, 120); +15 mm in x keeps the wafer
                              # >= 20 mm from the WIO-CAS carrier and its wafers (pal_calcs E, wio_arm_check V)
HEADING = -70.0               # paddle insertion heading, bench frame (wio_arm_check V at (255, 120): -70 scores 0.20,
                              # -75 0.14 (22.8 mm to the CUR lid), -80 0.04; ARM-WEE V proposed -75 at (240, 120))
Z_S = 160.0                   # chuck top = wafer underside above the deck (ARM-INT allocation, ARM-WEE V)
A_APPROACH = 30.0             # ICD-03 3.4 WIO prealigner row
RETREAT_L = 70.0              # straight retreat at Z_s - 3 (ARM-WEE V: 70 passes, 90 comes 14 mm from the CUR lid;
                              # the tines leave the wafer after 55 mm, wee_calcs L)
DR03 = WP.DR03
DR03_DEG = 2.0

# ---------------------------------------------------------------- wafer (ICD-03 3.1)
WAFER_R = WP.WAFER_D / 2
WAFER_T = WP.WAFER_T_MAX
FLAT_DIST = WP.FLAT_DIST
FLAT_HALF_CHORD = WP.FLAT_HALF_CHORD
TINE_X, TINE_TIP_Y, ROOT_Y = WP.TINE_X, WP.TINE_TIP_Y, WP.ROOT_Y

# ---------------------------------------------------------------- chuck and spindle (WIO-PAL-R01)
CHUCK_D = 60.0                # R01; <= 80 (DR-04)
CHUCK_T = 10.0                # 6061, hard-anodised top lapped flat <= 0.01 (vacuum seal on the Si backside)
CHUCK_GROOVES = (12.0, 22.0)  # concentric vacuum grooves (radius), 1.0 wide x 0.5 deep, + 4 radial
CHUCK_LAND_R = 28.0           # outer land r 28-30: the seal
SHAFT_D = 10.0                # 303 stainless shaft, Ø3 axial bore -> cross hole into the gland (COTS turned part, JLCPCB CNC)
SHAFT_BORE = 3.0
BEARING = (10.0, 22.0, 6.0)   # 6900-2RS (d, D, B), 2 off, 30 mm apart
BEARING_SPAN = 30.0
GLAND_ORINGS = "2 x AS568-013 FKM (Ø10.82 x 1.78) in the housing bore, greased (vacuum rotary gland at <= 60 rpm)"
HOUSING_D = 40.0              # spindle housing Ø40 (r 20 < 41.5: inside the tine inner edge, below Z_s - 8)
HOUSING_TOP = Z_S - CHUCK_T - 4.0   # housing top 14 mm under the seat (>= 8 proud rule only inside the footprint)
MOTOR = dict(frame=42.3, length=40.0, shaft=5.0, holding_nm=0.40, rotor_gcm2=54.0, current_a=1.0)
                              # NEMA 17 40 mm, 1.0 A class (e.g. 17HS4023-class, UNVERIFIED part), double shaft
ENCODER = "MT6835 21-bit magnetic encoder on the motor rear shaft (ELC-MCB v4 encoder PCB; R01)"
COUPLING = "bellows coupling 5-10 mm, Ø20 x 26 (torsionally stiff, UNVERIFIED part)"
STAND_H = Z_S - CHUCK_T - 4.0 - 64.0   # column top under the housing (calcs)
RPM_SCAN = 30.0               # 1 rev per 2 s during the edge scan
RPM_MAX = 60.0                # firmware cap (R13)

# ---------------------------------------------------------------- edge sensor (WIO-PAL-R02)
SENSOR_ANG_FP = 120.0         # angular position of the CCD in Fp (tip side, between the tines, behind the tips)
CCD = dict(px=128, pitch_um=63.5, active_mm=8.13, line_rate_hz_max=8000.0)   # TSL1401CL (ams datasheet)
CCD_R = (42.5, 50.63)         # radial span of the active line on the CCD; with the oblique light the shadow of an edge
                              # at r_e falls at r_e - 1.89 (pal_calcs A), so edges r 44.4 ... 52.5 are seen
CCD_GAP = 2.0                 # CCD window top 2 mm under the wafer underside
CCD_BLOCK = dict(r0=38.0, r1=56.0, half_w=10.0, z_top=-CCD_GAP)     # milled block in Fp (radial, tangential, z)
LED = dict(wavelength_nm=850, pinhole_d=0.5, r=63.0, z=18.0)        # IR LED behind a Ø0.5 pinhole on a post
POST_D = 10.0                 # LED post (6061 Ø10) at r 63, Fp z up to LED z + 6
EDGE_SIGMA_UM = 10.0          # edge position 1 sigma per line, sub-pixel interpolation (ASSUMPTION: 1/6 px; test in 05)
INL_DEG = 0.10                # MT6835 residual INL over a +-15 deg window after its self-calibration (ASSUMPTION;
                              # datasheet INL not verified here: the flat is re-measured at the target, pal_calcs C)
SCAN_STEP_DEG = 0.5           # 720 lines per revolution

# ---------------------------------------------------------------- base (WIO-PAL-M05 sub-plate on the WIO-CAS base)
SUB = dict(x=(215.0, 315.0), y=(70.0, 160.0), t=8.0)   # bench frame
PAL_MASS_CAP_KG = 1.5         # share of the 5 kg WIO zone budget (ICD-01 1.3)

# ---------------------------------------------------------------- materials
RHO_AL, E_AL, SY_AL = 2700.0, 68.9e9, 276e6
RHO_SS = 8000.0
G = 9.81

ROT = HEADING - 90.0


def fp_to_fu(p):
    x, y, z = p
    c, s = math.cos(math.radians(ROT)), math.sin(math.radians(ROT))
    return np.array((c * x - s * y, s * x + c * y, z + Z_S))


def fp_to_deck(p):
    u = fp_to_fu(p)
    return np.array((u[0] + SEAT_XY[0], u[1] + SEAT_XY[1], u[2]))


def polar_fp(r, ang_deg, z=0.0):
    a = math.radians(ang_deg)
    return np.array((r * math.cos(a), r * math.sin(a), z))
