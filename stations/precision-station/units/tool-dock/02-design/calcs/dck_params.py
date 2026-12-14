"""PRS-DCK kinematic tool dock: shared design parameters (mm, N, s unless stated).

Used by calcs/dck_calcs.py and cad/dck_cad.py. Change a number here, re-run both, commit the outputs.

Frame Fz (used everywhere in this unit): X, Y = station frame of ICD-08 8.1 (origin on the optical axis OA,
X right, Y back, away from the operator); z = height above the focal plane / wafer surface H_w (H_w = 240.0 mm
above the granite, ICD-08 8.2). This is the PRS-T1S tool frame Tt with the tool docked.

Dock frame Fd (ICD-02 2.1): origin = ball-circle centre C in the ball-centre plane; axes rotated 180 deg about Z
from Fz (Xd = -X, Yd = -Y), so ICD-02's ball angles 90/210/330 deg hold and the tool arm points along -Yd, i.e.
toward the optical axis (PRS-T1S design 1, accepted 2026-12-14).
"""
import math

# ---------------------------------------------------------------- station inputs (ICD-08, PRS-OPT, PRS-T1S)
H_W = 240.0                 # wafer surface above the granite (ICD-08 8.2, PR #15)
OBJ_FRONT_Z = 34.0          # objective front above the focal plane (PRS-OPT, WD 34.0)
OBJ_BARREL_R = 17.0         # Ø34 barrel up to z = 83 (ICD-08 8.2)
OPT_ENV_YMIN = -23.0        # PRS-OPT assembly envelope toward -Y above z = 83 (PRS-OPT cad_report.md)
COL_FRONT_Y = -50.8         # bridge column front face (PRS-MFR PR #7: 1 x 4 in bar centred on Y = 0) - TBD-PRS-MFR
COL_X_INNER = 105.0         # column inner faces at |x| = 105 (PRS-MFR PR #7, clear span 210)
COL_X_CENTRE = 117.7        # column centre line (PRS-MFR PR #7)

# ---------------------------------------------------------------- coupling (R01, ICD-02 2.1, PRS-T1S proposal)
DOCK_C = (0.0, -60.0)       # ball-circle centre C in Fz (PRS-T1S proposal, accepted 2026-12-14)
BALL_Z = 40.0               # ball-centre plane above the focal plane (PRS-T1S proposal)
BALL_D = 6.0                # ICD-02 2.1
BALL_CIRCLE_D = 40.0        # ICD-02 2.1
BALL_AZ_FZ = (270.0, 30.0, 150.0)   # balls 1, 2, 3 in Fz (= 90, 210, 330 deg in Fd)
PIN_D = 4.0                 # PRS-DCK-R01: hardened Ø4 dowel pins (ISO 8734 type A, m6)
PIN_L = 10.0                # pin length (ISO 8734 4 x 10); pins span r = 16 ... 26 mm from C
PIN_R0 = 16.0
CONTACT_ANGLE = 45.0        # deg from vertical, ICD-02 C2
_c = BALL_D / 2 + PIN_D / 2
PIN_SPACING = 2 * _c * math.sin(math.radians(CONTACT_ANGLE))          # 7.071 (ICD-02 2.1)
PIN_CENTRE_Z = BALL_Z - _c * math.cos(math.radians(CONTACT_ANGLE))    # 36.464
RIB_CLEAR = 0.30            # seated ball bottom to dock top surface
DOCK_TOP_Z = round(BALL_Z - BALL_D / 2 - RIB_CLEAR, 3)                # 36.700: dock top surface (between pins)
TOOL_PLATE_UNDERSIDE_Z = 39.464   # PRS-T1S ball plate underside (1.0 mm above the pin tops)

# ---------------------------------------------------------------- standard tool ball plate (new ICD-02 items)
BPL_HALF = 28.0             # tool ball plate 56 x 56 mm square centred on C (PRS-T1S T1S-BPL), side faces >= 6 mm
BPL_T = 6.0
LEADIN_CLEAR = 0.5          # post face to plate face, seated
LEADIN_STRAIGHT_TOP = 41.5  # straight post face up to here
LEADIN_CHAMFER = 3.0        # 45 deg chamfer above
POST_TOP_Z = LEADIN_STRAIGHT_TOP + LEADIN_CHAMFER                      # 44.5 (< ICD-04 tool plate underside 45.46)
OPENING_HALF_X = 9.0        # tool lower-body opening |x| <= 9 (18 mm) for y_rel >= +5 (T1S needs >= 16)
OPENING_Y_REL = 5.0

# ---------------------------------------------------------------- dock bar (DCK-BAR, one Carvera part)
BAR_X_HALF = 130.0          # bar spans the two columns, ends bolted to the column front faces
CENTRE_X_HALF = 40.0        # central dock pad |x| <= 40
BAR_Y = (-100.0, -25.0)     # central dock pad, y range
ARM_Y = (-85.0, -51.0)      # arms between the pad and the end blocks (34 deep)
BAR_Z = (DOCK_TOP_Z - 14.0, DOCK_TOP_Z)                                # 22.7 ... 36.7
END_BLOCK_X = (106.0, 130.0)
END_BLOCK_Y = (-85.0, COL_FRONT_Y)
END_BLOCK_Z = (12.0, DOCK_TOP_Z)
BOLT_Z = (18.0, 30.0)       # 2 x M6 per column into the column front face, at x = +-COL_X_CENTRE
SENS_Z = DOCK_TOP_Z - 0.7   # Hall element height (TMAG5273 on a pocketed PCB, chip top 0.2 below the dock top)
PADDLE_CORRIDOR_ZMAX = BAR_Z[0] - 2.0                                  # 20.7: paddle parts under the bar stay below

# ---------------------------------------------------------------- preload (R03, ICD-02 2.2)
BR_N52 = 1.43               # T, N52 lower bound (K&J N52 grade sheet: 1.42-1.48 T)
TOOL_MAG = (12.0, 2.0)      # tool target: N52 disc Ø12 x 2 (same pocket as T1S's Ø12 x 2 steel disc)
DOCK_MAG = (12.7, 6.35)     # dock magnet: N52 disc Ø1/2 x 1/4 in, captured in a 6061 cup with a 0.3 mm lip
CUP_LIP = 0.30
TOOL_MASS_MAX = 0.250       # kg, PRS-DCK-R07
G = 9.81

# electrical (R04): spring-pin forces are a constant upward load on the tool
PIN_PITCH = 2.54
CONN12 = dict(n=12, rows=2, centre=(-18.0, -3.0), f_pin=0.30)    # centre relative to C in Fz axes; f_pin N, spec limit
CONN20 = dict(n=20, rows=2, centre=(12.0, -12.0), f_pin=0.30)    # probe tool only; long axis along Y
PIN_STROKE_WORK = 0.7       # working compression of the spring pins

# utility ports (ICD-02 2.5)
PORTS = {"U1": (21.0, -3.0), "U2": (21.0, -11.0)}             # relative to C, Fz axes
SEAL_F_EACH = 0.8           # N, O-ring compression force per port (calc J, UNVERIFIED until measured)
SEAL_EFF_D = 2.78           # mm, AS568-001 OD 2.78 (ID 0.74 x CS 1.02): pressure acts up to the OD (worst case)

# ---------------------------------------------------------------- tools (per ICD-02 C3 and tool requirements)
# name: (mass kg, upward process force N at the WP, WP relative to C in Fz axes, connectors used, ports pressurised)
TOOLS = {
    "scribe T1S": (0.1001, 0.300, (0.0, 60.0), ("12",), 0.0),          # T1S-R08 overload 300 mN; mass from T1S CAD
    "probe T2P": (0.250, 1.60, (0.0, 60.0), ("12", "20"), 0.0),        # 16 x 0.10 N UNVERIFIED (ICD-02 02-4)
    "dispense T3D": (0.250, 0.10, (0.0, 60.0), ("12",), 0.4),          # 4 bar on the U2 seal; dot force negligible
    "nozzle T4N": (0.250, 1.00, (0.0, 38.0), ("12",), 0.4),            # 1.0 N place (T4N-R03) at the nozzle; blow-off
}
NOZZLE_OFFSET_DIR = (0.0, -1.0)   # proposal: nozzle axis 22 mm from OA toward -Y (deck), i.e. toward the dock
