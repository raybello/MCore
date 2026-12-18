"""FDR-UPC Up-looking camera: single source of truth for dimensions, optics & layout.

Coordinate frame Fu (ADR-0018 local export frame):
  - Origin = optical axis on the FRM-BAS deck top surface:
             bench (887.5, 237.5, 186.18) mm = exact deck grid hole G(35, 9).
  - +X = bench +X (right toward FRM-ENC right wall at x = 970)
  - +Y = bench +Y (back toward ARM-WEE parked at y = 310)
  - +Z = bench +Z (up toward PRS-T4N inspection plane at z_deck = 140.0 mm)
"""
from __future__ import annotations

import math

# ------------------------------------------------------------------ Bench / deck layout
DECK_TOP_Z_BENCH = 186.18
ORIGIN_D = (887.5, 237.5)       # Optical axis in deck XY (exact G(35, 9))
FDR_ZONE_Z_MAX = 150.0          # ICD-01 §1.3 FDR zone height cap above deck

# Neighbouring unit & enclosure envelopes in deck coordinates (placements.yaml, post-MCORE-257 / ADR-0024)
FDR_TRY_MAX_X = 800.0           # FDR-TRY max x
FDR_TAP_MAX_Y = 150.0           # FDR-TAP max y
CUR_HOT_MIN_Y = 338.0           # CUR-HOT actuator min y (body y = 368..548, relocated Right-Middle)
ARM_WEE_MIN_Y = 320.0           # ARM-WEE parked in ARM-RCK slot 5 (650, 450) min y
ARM_WEE_MAX_X = 705.0           # ARM-WEE parked in ARM-RCK slot 5 (650, 450) max x
ENC_X_MAX = 970.0               # FRM-ENC right inner wall
ENC_Y_MIN = 30.0                # FRM-ENC front door inner face

# ------------------------------------------------------------------ Base plate UPC-BAS (Carvera 6061-T6)
BAS_L = 100.0                   # X width (deck x = 837.5 .. 937.5)
BAS_W = 85.0                    # Y depth (deck y = 195.0 .. 280.0)
BAS_T = 12.0                    # Total thickness including 1.0 mm Type P pads
PAD_H = 1.0                     # Type P Z contact pad proud height
PAD_D = 14.0                    # Type P Z pad diameter (>= 12 mm, ICD-01 §1.4)
BAS_FILLET = 5.0                # Corner radius (mm)

# Compact Type P deck grid holes: G(i, j) = (12.5 + 25*i, 12.5 + 25*j)
L1_D = (862.5, 212.5)           # G(34, 8): Ø8 H7 locating hole  (Fu -25, -25)
L2_D = (912.5, 262.5)           # G(36, 10): Ø8 H7 slot along 45 deg (Fu +25, +25)
CLAMP_HOLES_D = [
    (912.5, 212.5),             # G(36, 8): M6 SHCS clamp (Fu +25, -25)
    (862.5, 262.5),             # G(34, 10): M6 SHCS clamp (Fu -25, +25)
]
L1_L2_ANGLE_DEG = math.degrees(math.atan2(L2_D[1] - L1_D[1], L2_D[0] - L1_D[0]))

# 3 coplanar Z pads in Fu (avoiding L1/L2/clamp holes)
Z_PADS_FU = [
    (-36.0, 0.0),
    (36.0, 0.0),
    (0.0, -30.0),
]

# ------------------------------------------------------------------ Camera housing UPC-HSG (Carvera 6061-T6)
HSG_W = 54.0                    # X & Y outer width (clears 50x50 M6/pin diagonals)
HSG_H = 44.0                    # Z height (z_deck = 12.0 .. 56.0)
HSG_WALL = 5.0                  # Side wall thickness
CAM_BODY_W = 38.0               # Arducam IMX296 USB3 enclosed metal body X/Y
CAM_BODY_H = 32.0               # Camera body height (bottom z_deck=12 -> C-mount z=44.0)
CAM_SEAT_Z = 12.0               # Camera rests on UPC-BAS top (thermal coupling)
C_MOUNT_Z = CAM_SEAT_Z + CAM_BODY_H  # 44.0 mm above deck

# ------------------------------------------------------------------ Lens, extension & hood stack
EXT_TUBE_L = 17.5               # C-mount extension tube (10 + 5 + 2.5 mm)
EXT_TUBE_OD = 32.0              # C-mount barrel OD
LENS_L = 32.0                   # 25 mm 5 MP C-mount lens barrel length
LENS_OD = 34.0                  # Lens barrel OD
LENS_TOP_Z = C_MOUNT_Z + EXT_TUBE_L + LENS_L  # 93.5 mm above deck

# Stray-light baffle & dual-zone amber LED hood (AD5M ESD-PETG-CF)
HOD_Z0 = 56.0                   # Sits on top of UPC-HSG
HOD_Z1 = 98.0                   # Total module top height (<= 100 mm placeholder)
HOD_OD = 78.0                   # Outer diameter (x_max = 887.5+39=926.5 <= 937.5)
HOD_ID = 36.0                   # Inner clear optical aperture around lens

# Dual-zone 590 nm amber LED ring PCB (JLCPCB 2-layer FR4 — ZERO FR4 on Carvera)
LED_PCB_OD = 68.0
LED_PCB_ID = 38.0
LED_PCB_T = 1.6
LED_PCB_Z = 78.0                # Seated on internal shoulder of UPC-HOD

# Replaceable AR-coated optical cover glass + quick-swap bezel (FDR-UPC-R04)
GLS_OD = 50.0                   # COTS Ø50 x 2.0 mm B270 AR window
GLS_T = 2.0
GLS_TOP_Z = 97.5                # Recessed 0.5 mm below bezel top (98.0 mm) for scratch protection
BEZ_OD = 78.0
BEZ_ID = 44.0                   # Clear viewing aperture Ø44 mm (>> lens Ø24 front element)
BEZ_H = 8.0                     # z = 90.0 .. 98.0 mm

# ------------------------------------------------------------------ Optical parameters
SENSOR_PX_W = 1456
SENSOR_PX_H = 1088
PIXEL_PITCH_UM = 3.45           # Sony IMX296LLR monochrome global shutter
LENS_FOCAL_MM = 25.0            # Fixed-focus 5 MP 2/3" low-distortion C-mount lens
MAGNIFICATION = EXT_TUBE_L / LENS_FOCAL_MM  # 0.700x
F_NUMBER = 8.0                  # Working aperture f/8 (sharp + >= +-0.19 mm DOF)
WAVELENGTH_NM = 590.0           # DR-11 photoresist-safe amber LED peak
SENSOR_QE_590 = 0.60            # IMX296 quantum efficiency at 590 nm
SENSOR_FW_E = 10500.0           # Full well capacity (e-)

# Working distance & inspection focal plane
# Front principal plane sits ~18.7 mm behind lens front face -> WD above cover glass = 42.0 mm
OBJ_DIST_PRINCIPAL_MM = LENS_FOCAL_MM * (1.0 + 1.0 / MAGNIFICATION)  # 60.71 mm
WD_COVER_GLASS_MM = 42.0        # Clear distance from cover glass top (98 mm) to focal plane
INSPECT_Z_DECK = HOD_Z1 + WD_COVER_GLASS_MM  # 140.0 mm above deck (bench z = 326.18 mm)

# ------------------------------------------------------------------ Electrical, thermal & ESD
V_SUPPLY = 24.0                 # ELC-IOB 24 V SELV DOLS rail
LED_VF = 2.05                   # 590 nm SMD 2835 amber LED forward voltage
LED_SERIES = 10                 # 10 LEDs per string (20.5 V -> 85% electrical efficiency on 24 V)
LED_STRINGS_PER_ZONE = 2        # 2 parallel strings = 20 LEDs per zone (40 total)
LED_R_BALLAST_OHM = 68.0        # Current-limit resistor per string (0.5 W, 51.5 mA/string)
CAM_POWER_W = 1.80              # Arducam IMX296 USB3 typical power
LED_DUTY_AVG = 0.15             # Average inspection duty cycle (active only during part capture)
T_AMBIENT_C = 30.0              # Cell max ambient (ELC-IOB / FRM-ENC)
RTH_HSG_TO_DECK_KW = 2.2        # Thermal resistance UPC-HSG -> UPC-BAS -> 6061 deck

RHO_6061_OHM_M = 3.99e-8        # 6061-T6 resistivity
R_CONTACT_PAD_OHM = 0.020       # Conservative bolted bare-Al contact per pad
R_HSG_JOINT_OHM = 0.005         # 4x M4 bolted UPC-HSG -> UPC-BAS joint
R_DECK_PE_OHM = 0.015           # FRM-BAS deck to PE stud (per FRM-BAS)

# ------------------------------------------------------------------ Material densities (g/cm^3)
RHO_AL = 2.70
RHO_PETG = 1.30
RHO_FR4 = 1.85
RHO_GLASS = 2.55
