"""PRS-T4N placement nozzle tool (vacuum + theta): shared design parameters (mm, deg, N, g unless noted).

Imported by calcs/t4n_calcs.py and cad/t4n_cad.py so calculations and CAD share one source of truth.

Frames:
  Fm  Local export frame (= ARM-ATC tool-plate frame, atc_params.py):
      origin at interface T on the ATC-TP plate axis, +Z up (toward master),
      +Y toward the dock ball-circle centre C (0, +60) and optical axis OA (0, +120).
      Parked in ARM-RCK slot 4: position [310.0, 440.0, 306.18], rotation [0, 0, -45].
  Fz  PRS station frame (docked, ICD-02 / ICD-08):
      origin at optical axis OA on the wafer focal plane H_w, +X right, +Y back, +Z up.
      Transform Fm -> Fz: x_Fz = x_Fm, y_Fz = y_Fm - 120.0, z_Fz = z_Fm + 49.5.
"""
import math

# ---------------------------------------------------------------- frames & transforms
ATC_TP_FZ = (0.0, -120.0, 49.5)    # interface T in Fz when docked (ICD-02 2.10)
DOCK_C_FZ = (0.0, -60.0)           # ball-circle centre C in Fz (ICD-02 2.1)
BALL_Z_FZ = 40.0                   # ball-centre plane in Fz (ICD-02 2.1)
NOZZLE_OFFSET_Y = -22.0            # nozzle axis Fz (0, -22.0) = 22.0 mm toward -Y from OA (PRS-T4N-R07)

# ---------------------------------------------------------------- PRS-DCK rev B & PRS-OPT inputs
OBJ_FRONT_Z = 34.0                 # objective front above focal plane (PRS-OPT, WD 34.0)
OBJ_BARREL_R = 17.0                # Ø34 barrel above z = 34.0 (ICD-08 8.2)
OPT_BODY_Z = 83.0                  # OPT-BODY underside in Fz
OPT_BODY_YMIN = -22.0              # OPT-BODY front face in Fz
OBJ_NA = 0.28                      # Plan Apo 10x NA (PRS-OPT-R01)
SLIDE_LIFT_Z = 4.5                 # PRS-DCK rev B side slide-in lift (ICD-02 2.1)
MIN_GAP_OBJ = 2.0                  # ICD-02 2.3 objective clearance
MIN_Z_FIXED = 1.0                  # ICD-02 2.3 wafer clearance outside vertical nozzle tip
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
U1_REL = (21.0, -3.0)              # vacuum port centre rel to C (Ø1.5 through + M5 top port)
U2_REL = (21.0, -11.0)             # blow-off air port centre rel to C (Ø1.5 through + M5 top port)
PORT_BORE_D = 1.5                  # mm face-seal bore
PORT_SEAL_DEFF = 2.78              # mm effective AS568-001 O-ring seal diameter (PRS-DCK calcs D)

ID_R_OHM = 10000.0                 # ICD-02 2.7 code 4 (nozzle): 10.0 kOhm 1% -> V_ID = 1.650 V
ID_PULLUP_OHM = 10000.0
ID_VCC = 3.3

# Dock preload budget (ICD-02 2.2 / PRS-DCK calcs D; no 20-pin connector on T4N)
MAG_PULL_NOM = 25.6                # N nominal magnet pull
MAG_PULL_TOL = 1.5                 # ±1.5 N
F_CONN12 = 3.6                     # 12 x 0.30 N
F_SEALS = 1.6                      # 2 x 0.80 N
F_CONST_TOTAL = F_CONN12 + F_SEALS  # 5.2 N
P_BLOW_MAX_BAR = 1.0               # 0.5-1.0 bar(g) max blow-off pressure on U2
F_PLACE_MAX = 1.0                  # N max placement contact force (PRS-T4N-R03)

# ---------------------------------------------------------------- Theta Actuator & 1:1 GT2 Offset Drive
# Hollow-shaft NEMA 8 stepper mounted above T4N-BPL at Fz (0, -35.0, 46.5..74.5):
#   - Clears PRS-OPT objective (y=-17) by 8.0 mm in Y at all Z heights
#   - Clears OPT-BODY (y=-22, z>=83) by 3.0 mm in Y and >= 4.5 mm in Z (with MT6835 PCB at z=78.5)
#   - Clears DCK-BAR (y=-41.5, z<=41.5) completely since motor sits above BPL (z>=46.5)
MOTOR_Y_FZ = -35.0                 # motor axis in Fz (13.0 mm behind nozzle axis y=-22.0)
MOTOR_W = 20.0                     # NEMA 8 square width (20 x 20 mm)
MOTOR_LEN = 28.0                   # compact hollow-shaft NEMA 8 body length (8HS15-0604S-H5 class)
MOTOR_Z0_FZ = BPL_Z1_FZ + 1.0      # 46.464 mm (sits on 1 mm boss of T4N-MNT above BPL)
MOTOR_Z1_FZ = MOTOR_Z0_FZ + MOTOR_LEN  # 74.464 mm
MOTOR_MASS_G = 60.0                # g (20 x 20 x 28 mm hollow-shaft NEMA 8)
MOTOR_HOLD_TORQUE_MNM = 16.0       # mN*m holding torque @ 0.6 A/phase
MOTOR_DYN_TORQUE_MNM = 12.0        # mN*m conservative dynamic torque @ 300 rpm
MOTOR_STEP_DEG = 1.8               # deg full step (200 steps/rev, 50 pole pairs)
MOTOR_CURRENT_A = 0.60             # A/phase (<= 0.6 A ELC-MCB-R03)

# MT6835 21-bit magnetic angle encoder directly on top end of Ø5 mm through-shaft
ENC_BITS = 21                      # 2^21 = 2,097,152 counts/rev
ENC_INL_DEG = 0.02                 # ±0.02 deg after 1-point/table calibration (MagnTek MT6835 datasheet)
ENC_PCB_Z0_FZ = MOTOR_Z1_FZ + 3.0  # 77.464 mm (3 mm standoff for Ø6x2.5 magnet + 1.0 mm air gap)
ENC_PCB_T = 1.6                    # mm FR4 (top at 79.064 mm, 3.94 mm below OPT-BODY z=83.0)

# 1:1 GT2 timing belt drive (motor shaft y=-35.0 -> hollow Juki spindle y=-22.0, centre dist 13.0 mm)
BELT_CD_MM = abs(MOTOR_Y_FZ - NOZZLE_OFFSET_Y)  # 13.0 mm
PULLEY_TEETH = 16                  # 16T GT2 (pitch dia 10.19 mm, flange OD 10.6 mm -> -Y edge at -40.3, 1.2 mm clear of DCK-BAR)
PULLEY_PITCH_D = PULLEY_TEETH * 2.0 / math.pi   # 10.186 mm
PULLEY_FLANGE_D = 10.6             # mm compact turned flange
BELT_Z_CENTER_FZ = 18.0            # mm belt mid-plane Z (well below objective z=34.0)
BELT_WIDTH_MM = 6.0                # 6 mm wide fiberglass-core GT2 belt (60 mm closed loop + Ø6 eccentric idler)

# ---------------------------------------------------------------- Juki 50x Nozzle Spindle & Z-Compliance
# Entire nozzle spindle + rotary vacuum union at y=-22.0 stays below z = 27.5 mm:
#   - 6.5 mm below PRS-OPT objective (z=34.0) docked
#   - 2.0 mm below PRS-OPT objective (z=34.0) during +4.5 mm slide-in lift!
SPINDLE_TOP_Z_FZ = 27.5            # mm top of compact rotary vacuum union at y=-22.0
SPINDLE_HOUSING_Z0_FZ = 12.0       # mm bottom of T4N-ARM spindle housing (>= 10.5 mm above 1.5 mm components)
SPINDLE_HOUSING_Z1_FZ = 24.5       # mm top of T4N-ARM spindle housing
SPINDLE_OD = 15.0                  # mm housing OD around MR105ZZ bearings (Ø5 x Ø10 x 4)
NOZZLE_TIP_Z_FZ = 0.0              # mm focal plane H_w when docked

# Juki 503 / 504 / 505 quick-change nozzles (ID_mm, OD_mm, target_component, comp_mass_mg)
JUKI_NOZZLES = {
    "503": (0.40, 0.70, "0402 passive (1.0x0.5x0.35 mm)", 0.60),
    "504": (0.60, 1.00, "SOIC-8 IC (4.9x3.9x1.75 mm)", 80.0),
    "505": (0.80, 1.40, "Bare Si die (5.0x5.0x0.50 mm)", 29.1),
}
Z_COMPLIANCE_STROKE_MM = 4.0       # mm integrated Juki 50x Z spring compliance (3-5 mm, PRS-T4N-R03)
Z_SPRING_F0_N = 0.25               # N initial spring preload
Z_SPRING_K_N_MM = 0.18             # N/mm spring rate -> 0.25..0.97 N over 0..4.0 mm (0.1-1.0 N R03)

# Hall Z-contact sensor (DRV5032FB, B_op = 6.9 mT, B_rp = 4.5 mT, Ø3 x 1.5 mm N52 axial magnet on nozzle collar)
HALL_BOP_MT = 6.9                  # mT operate point (TI DRV5032FB datasheet; high stray-field immunity)
HALL_BRP_MT = 4.5                  # mT release point
HALL_MAG_D = 3.0                   # mm
HALL_MAG_T = 1.5                   # mm
HALL_MAG_BR_T = 1.44               # T (N52 remanence)
HALL_NOM_GAP_MM = 6.50             # mm initial air gap at z_stroke = 0 -> trips at 0.30 mm compression

# ---------------------------------------------------------------- Pneumatics (V4 vacuum, V5 blow-off, S4 sensor)
P_VAC_SUPPLY_KPA = -70.0           # kPa(g) header vacuum (ICD-07 7.1)
CV_CRACK_KPA = 10.0                # kPa cracking pressure of CV1/CV2 (self-caps blow-off to ~14 kPa)
P_VAC_TIP_KPA = P_VAC_SUPPLY_KPA + CV_CRACK_KPA  # -60.0 kPa(g) effective nozzle tip vacuum
P_BLOW_SUPPLY_KPA = 50.0           # kPa(g) (0.5 bar(g)) blow-off supply at V5
ORIFICE_UPSTREAM_D_MM = 0.40       # mm restrictor upstream of V4/S4 (balances <=50 ms pick sense & >=35 kPa margin)
DEAD_VOL_ML = 0.55                 # mL low-dead-volume branch (180 mm 3 mm OD / 1.5 mm ID PU + rotary union + spindle)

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
    "rubber": 1.25e-3,
}
E_AL = 68.9e3                      # MPa, 6061-T6 (ASM)
G_ACC = 9.81
