"""PRS-T3D dispense tool (time-pressure, conductive epoxy): shared design parameters (mm, deg, N, g unless noted).

Imported by calcs/t3d_calcs.py and cad/t3d_cad.py so calculations and CAD share one source of truth.

Frames:
  Fm  Local export frame (= ARM-ATC tool-plate frame, atc_params.py):
      origin at interface T on the ATC-TP plate axis, +Z up (toward master),
      +Y toward the dock ball-circle centre C (0, +60) and optical axis OA (0, +120).
      Parked in ARM-RCK slot 3: position [485.0, 675.0, 306.18], rotation [0, 0, -120] (Layout E, ADR-0023).
  Fz  PRS station frame (docked, ICD-02 / ICD-08):
      origin at optical axis OA on the wafer focal plane H_w, +X right, +Y back, +Z up.
      Transform Fm -> Fz: x_Fz = x_Fm, y_Fz = y_Fm - 120.0, z_Fz = z_Fm + 49.5.
"""
import math

# ---------------------------------------------------------------- frames & transforms
ATC_TP_FZ = (0.0, -120.0, 49.5)    # interface T in Fz when docked (ICD-02 2.10)
DOCK_C_FZ = (0.0, -60.0)           # ball-circle centre C in Fz (ICD-02 2.1)
BALL_Z_FZ = 40.0                   # ball-centre plane in Fz (ICD-02 2.1)

# ---------------------------------------------------------------- PRS-DCK rev B & PRS-OPT inputs
OBJ_FRONT_Z = 34.0                 # objective front above focal plane (PRS-OPT, WD 34.0)
OBJ_BARREL_R = 17.0                # Ø34 barrel above z = 34.0 (ICD-08 8.2)
OPT_BODY_Z = 83.0                  # OPT-BODY underside in Fz
OPT_BODY_YMIN = -22.0              # OPT-BODY front face in Fz
OBJ_NA = 0.28                      # Plan Apo 10x NA (PRS-OPT-R01)
FOV_X, FOV_Y = 0.85, 0.70          # microscope FOV (PRS-OPT-R02)
SLIDE_LIFT_Z = 4.5                 # PRS-DCK rev B side slide-in lift (ICD-02 2.1)
MIN_GAP_OBJ = 2.0                  # ICD-02 2.3 objective clearance
MIN_Z_FIXED = 1.0                  # ICD-02 2.3 wafer clearance outside vertical needle tip
DCK_BACK_Y_FZ = -41.5              # PRS-DCK rev B DCK-BAR back edge in Fz
DCK_FRONT_Y_FZ = -100.0            # PRS-DCK rev B DCK-BAR front edge in Fz
DCK_POST_Z_FZ = 41.5               # PRS-DCK rev B lead-in post top in Fz

# ---------------------------------------------------------------- ICD-02 ball plate, connectors & utility ports
BALL_D = 6.000                     # Ø6.000 mm 52100 G10 balls (ICD-02 2.1)
BALL_CIRCLE_D = 40.0
BALL_AZ_FZ = (270.0, 30.0, 150.0)  # balls 1, 2, 3 in Fz
BPL_Z0_FZ = 39.464                 # ball plate underside (1.0 mm above dock pin tops)
BPL_T = 6.0                        # standard 56 x 56 x 6 mm ball plate
BPL_Z1_FZ = BPL_Z0_FZ + BPL_T      # 45.464
BPL_HALF = 28.0                    # 56 x 56 mm

MAG_D, MAG_T = 12.0, 2.0           # N52 Ø12 x 2 mm preload target, S face down (ICD-02 2.2)
PAD12_REL = (-18.0, -3.0)          # 12-pin pad PCB centre relative to C (ICD-02 2.4)
PAD12_SIZE = (18.0, 8.0, 1.6)      # X, Y, Z
U1_REL = (21.0, -3.0)              # vacuum port centre rel to C (flat boss on T3D, ICD-02 2.5)
U2_REL = (21.0, -11.0)             # air port centre rel to C (Ø1.5 through + M5 top port)
U2_BORE_D = 1.5                    # mm face-seal bore
U2_SEAL_DEFF = 2.78                # mm effective AS568-001 O-ring seal diameter (PRS-DCK calcs D: 2.43 N @ 4 bar)

ID_R_OHM = 4700.0                  # ICD-02 2.7 code 3 (dispense): 4.7 kOhm 1% -> V_ID = 1.055 V
ID_PULLUP_OHM = 10000.0
ID_VCC = 3.3

# Dock preload budget (ICD-02 2.2 / PRS-DCK calcs D; no 20-pin connector on T3D)
MAG_PULL_NOM = 25.6                # N nominal magnet pull
MAG_PULL_TOL = 1.5                 # ±1.5 N
F_CONN12 = 3.6                     # 12 x 0.30 N
F_SEALS = 1.6                      # 2 x 0.80 N
F_CONST_TOTAL = F_CONN12 + F_SEALS  # 5.2 N
P_AIR_MAX_BAR = 4.0                # 0-4 bar(g) max dispense air pressure (PRS-T3D-R01)
F_PROC_TOUCH = 0.10                # N conservative needle/meniscus contact force

# ---------------------------------------------------------------- 3 cc Syringe & Bent Dispensing Needle
# Standard Nordson EFD / Optimum 3 cc PP Luer-lock syringe barrel
SYR_OD = 11.1                      # mm barrel OD
SYR_ID = 9.5                       # mm barrel ID
SYR_LEN = 73.0                     # mm barrel length (Luer shoulder to flange top)
SYR_FLANGE_D = 22.0                # mm finger flange outer span
SYR_FLANGE_T = 1.6                 # mm flange thickness
CAP_OD = 14.5                      # mm twist-lock air adapter cap OD
CAP_LEN = 12.0                     # mm air adapter cap length above flange
LUER_HUB_OD = 7.5                  # mm PP Luer-lock needle hub OD
LUER_HUB_LEN = 14.0                # mm Luer shoulder to cannula emergence

# Syringe pose in Fz (100% symmetric in X -> CG x = 0):
# Tilted SYR_TILT_DEG = 30 deg from vertical toward -Y so:
#  - Luer nose sits below BPL and in front of DCK-BAR, clearing PRS-OPT objective by > 5 mm even at +4.5 mm lift
#  - Barrel passes through rear U-cradle at y_Fz = -34.4, clearing DCK-BAR (-41.5) and OPT-BODY (-22.0)
SYR_TILT_DEG = 30.0                # deg from +Z toward -Y
SYR_NOSE_FZ = (0.0, -22.0, 21.0)   # Luer shoulder (s = 0) in Fz

# Bent stainless blunt needle (nominal 32 G x 1.0 in = 25.4 mm cannula)
NEEDLE_VERT_LEN = 6.0              # mm vertical tip leg at OA (0, 0, 0) (>= 5.0 mm per ICD-02 2.3)
NEEDLE_GAUGES = {
    # gauge: (ID_mm, OD_mm) — ISO 9626 / Nordson EFD standard stainless blunt tips
    "30G": (0.159, 0.311),
    "32G": (0.108, 0.235),
    "34G": (0.082, 0.184),
}
NEEDLE_NOM_GAUGE = "32G"

# ---------------------------------------------------------------- EPO-TEK H20E Conductive Epoxy Properties
# Source: EPO-TEK H20E Technical Data Sheet (Rev. 2022, epoxytechnology.com)
H20E_RHO = 2.60e3                  # kg/m3 (specific gravity 2.60 cured/mixed)
H20E_K = 8.5                       # Pa*s^n power-law consistency index at 23 C (matches 2.2-3.2 Pa*s @ 100 rpm)
H20E_N = 0.72                      # shear-thinning power-law index (typical Ag-filled epoxy paste 0.65-0.78)
H20E_TAU_Y = 15.0                  # Pa Bingham yield stress (anti-slump)
H20E_POT_LIFE_H = 4.0              # h working pot life at 23 C
DOT_DIAMETERS_UM = (100.0, 200.0, 300.0)  # PRS-T3D-R02 target range

# ---------------------------------------------------------------- Pneumatic circuit (V2 + V3 series on PRS block)
TUBE_ID_MM = 2.5                   # 4 mm OD / 2.5 mm ID PU tube
TUBE_LEN_MM = 300.0                # PRS utility block to PRS-DCK U2 + 70 mm tool jumper = 370 mm total
SYR_HEADSPACE_ML = 1.5             # average air headspace in half-full 3 cc syringe
VALVE_CV = 0.04                    # SMC V114 / Airtac 3V1-06 class miniature 3/2 solenoid valve Cv
SUCKBACK_NOM_KPA = -8.0            # kPa(g) nominal anti-drool vacuum (throttled from -70 kPa header)

# ---------------------------------------------------------------- Materials (g/mm3)
RHO = {
    "6061": 2.70e-3,
    "steel": 7.85e-3,
    "NdFeB": 7.50e-3,
    "FR4": 1.85e-3,
    "PP": 0.91e-3,
    "PU": 1.20e-3,
    "brass": 8.50e-3,
    "PETG": 1.27e-3,
    "H20E": 2.60e-3,
}
E_AL = 68.9e3                      # MPa, 6061-T6 (ASM)
E_SS = 193.0e3                     # MPa, 304 stainless steel cannula
G_ACC = 9.81
