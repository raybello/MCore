"""PRS-T2P probe tool (16-needle probe card): shared design parameters (mm, deg, N, g unless noted).

Imported by calcs/t2p_calcs.py and cad/t2p_cad.py so calculations and CAD share one source of truth.

Frames:
  Fm  Local export frame (= ARM-ATC tool-plate frame, atc_params.py):
      origin at interface T on the ATC-TP plate axis, +Z up (toward master),
      +Y toward the dock ball-circle centre C (0, +60) and optical axis OA (0, +120).
      Parked in ARM-RCK slot 2: position [290.0, 310.0, 306.18], rotation [0, 0, -90].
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
OBJ_NA = 0.28                      # Plan Apo 10x NA (PRS-OPT-R01)
FOV_X, FOV_Y = 0.85, 0.70          # microscope FOV (PRS-OPT-R02)
SLIDE_LIFT_Z = 4.5                 # PRS-DCK rev B side slide-in lift (ICD-02 2.1)
MIN_GAP_OBJ = 2.0                  # ICD-02 2.3 objective clearance
MIN_Z_FIXED = 1.0                  # ICD-02 2.3 wafer clearance outside needle tips
DCK_BACK_Y_FZ = -41.5              # PRS-DCK rev B DCK-BAR back edge in Fz
DCK_FRONT_Y_FZ = -100.0            # PRS-DCK rev B DCK-BAR front edge in Fz
DCK_TOP_Z_FZ = 36.700              # PRS-DCK rev B top surface in Fz

# ---------------------------------------------------------------- ICD-02 ball plate & connectors
BALL_D = 6.000                     # Ø6.000 mm 52100 G10 balls (ICD-02 2.1)
BALL_CIRCLE_D = 40.0
BALL_AZ_FZ = (270.0, 30.0, 150.0)  # balls 1, 2, 3 in Fz
PIN_TOP_FZ = BALL_Z_FZ - 3.5355 + 2.0   # 38.464
BPL_Z0_FZ = 39.464                 # ball plate underside (1.0 mm above dock pin tops)
BPL_T = 6.0                        # standard 56 x 56 x 6 mm ball plate
BPL_Z1_FZ = BPL_Z0_FZ + BPL_T      # 45.464
BPL_HALF = 28.0                    # 56 x 56 mm

MAG_D, MAG_T = 12.0, 2.0           # N52 Ø12 x 2 mm preload target, S face down (ICD-02 2.2)
PAD12_REL = (-18.0, -3.0)          # 12-pin pad PCB centre relative to C (ICD-02 2.4)
PAD12_SIZE = (18.0, 8.0, 1.6)      # X, Y, Z
PAD20_REL = (12.0, -12.0)          # 20-pin probe pad PCB centre relative to C (ICD-02 2.4)
PAD20_SIZE = (7.6, 28.0, 1.6)      # X, Y, Z (long axis Y)
PAD20_PROTRUDE = 1.20              # pads protrude 1.20 mm below BPL_Z0 (ICD-02 2.4) -> z = 38.264
CONN20_FREE_Z_FZ = 38.96           # dock 20-pin free tips -> 0.70 mm working compression
ID_R_OHM = 2200.0                  # ICD-02 2.7 code 2 (probe): 2.2 kOhm 1% -> V_ID = 0.595 V
ID_PULLUP_OHM = 10000.0
ID_VCC = 3.3

# Dock preload budget (ICD-02 2.2 / PRS-DCK calcs D)
MAG_PULL_NOM = 25.6                # N nominal magnet pull
MAG_PULL_TOL = 1.5                 # ±1.5 N
F_CONN12 = 3.6                     # 12 x 0.30 N
F_CONN20 = 6.0                     # 20 x 0.30 N
F_SEALS = 1.6                      # 2 x 0.80 N
F_CONST_TOTAL = F_CONN12 + F_CONN20 + F_SEALS   # 11.2 N

# ---------------------------------------------------------------- DFT pad array (ICD-05)
N_NEEDLES = 16
N_COLS = 8
N_ROWS = 2
PITCH_X = 0.300                    # mm (300 um, ICD-05 5.1)
PITCH_Y = 0.300                    # mm (300 um, closing ICD-05 05-1)
PAD_SIZE = 0.150                   # 150 x 150 um Au pad (ICD-05 5.1)
OVERTRAVEL = 0.050                 # 50 um nominal vertical over-travel (PRS-T2P-R03)
PLANARITY_TOL = 0.010              # ±10 um Z and XY (PRS-T2P-R02)
REG_ERR_XY = 0.005                 # ±5 um stage registration (SYS-006)
TIP_RADIUS = 0.010                 # ≤ 10 um tip radius (PRS-T2P-R01)
SCRUB_LIMIT = 0.040                # ≤ 40 um scrub at 50 um over-travel (ICD-05 5.6)

# ---------------------------------------------------------------- Tungsten cantilever needles
CARD_TILT_DEG = 13.0               # 10-15 deg requirement (PRS-T2P-R05)
NEEDLE_D_SHANK = 0.250             # Ø0.25 mm tungsten wire (plan.md 6.1.8, FST 10130-10)
NEEDLE_D_TIP_END = 0.080           # diameter at the bend (tip tapers to <= 10 um radius along h_tip)
NEEDLE_L_FREE = 7.5                # mm free cantilever length from epoxy ring to tip bend
NEEDLE_L_TAPER = 3.0               # mm tapered portion along cantilever (4.5 mm uniform Ø0.25 + 3.0 mm taper)
NEEDLE_H_TIP = 0.90                # mm vertical bent tip drop below cantilever bend
E_W = 411.0e3                      # MPa, tungsten Young's modulus (ASM)
SY_W = 1500.0                      # MPa, drawn tungsten wire yield strength (ASM)
RHO_W_ELEC = 5.6e-8                # Ohm·m, tungsten bulk resistivity at 20 C
RHO_AU_ELEC = 2.4e-8               # Ohm·m, gold resistivity
H_AU = 0.70e9                      # Pa, thin-film Au Vickers/nanoindentation hardness (0.5-1.0 GPa)

# ---------------------------------------------------------------- Probe-card PCB & Carrier Arm (T2P-ARM)
# Needle tips centred on OA = Fz (0, 0, 0).
# Cantilevers run toward -Y at CARD_TILT_DEG = 12 deg.
# Epoxy support ring sits at y_Fz = -NEEDLE_L_FREE * cos(12) = -7.34 mm, z_Fz = NEEDLE_H_TIP + NEEDLE_L_FREE * sin(12) = 2.66 mm.
PCB_W_X = 28.0                     # X width of probe-card PCB (T2P-PCB)
PCB_L_Y = 26.0                     # length along the 12-deg tilted plane
PCB_T = 1.6                        # 4-layer FR4 ENIG (jlcpcb)
PCB_FRONT_Y_FZ = -6.5              # front edge of PCB (just behind epoxy ring; clear of OA optical cone)
PCB_FRONT_Z_FZ = 2.8               # bottom surface Z of PCB front edge in Fz
EPX_RING_Y_FZ = -7.3               # epoxy support ridge centre in Fz
EPX_RING_Z_FZ = 2.4                # epoxy ridge underside Z in Fz (≥ 1.0 mm above wafer, clears 1.5 mm components)

# Carrier arm T2P-ARM (milled 6061-T6, Carvera Air)
# Column behind DCK-BAR (y_Fz = -38..-32, 3.5 mm behind DCK-BAR back edge -41.5).
ARM_COL_X = (-11.0, 11.0)          # 22 mm wide at column (behind dock pad, not inside dock opening)
ARM_COL_Y_FZ = (-38.0, -32.0)      # bolted to BPL underside (z = 39.464)
ARM_RAIL_W = 5.0                   # twin side rails flanking the optical cone (x = ±14..±19? Wait: check envelope!)
# Wait: ARM-RCK docking envelope is x in [-40, +40] around C, and under objective barrel Ø34 (r=17) at z < 27.5.
# Even cleaner: a single central stiff spine from y = -38 to -24 (z = 7.5..17.5, width 16 mm) flaring to a 28 mm wide
# tilted PCB cradle at y = -28..-14 (z = 5.5..10.5), staying well below z = 27.5 (objective front 34 - 4.5 lift - 2.0 gap)!
ARM_SPINE_W = 16.0
ARM_SPINE_H = 10.0                 # 16 x 10 mm solid 6061 spine -> ultra-stiff!

# ---------------------------------------------------------------- Materials (g/mm3)
RHO = {
    "6061": 2.70e-3,
    "steel": 7.85e-3,
    "NdFeB": 7.50e-3,
    "FR4": 1.85e-3,
    "tungsten": 19.25e-3,
    "epoxy": 1.20e-3,
    "PETG": 1.27e-3,
}
E_AL = 68.9e3                      # MPa, 6061-T6 (ASM)
E_FR4 = 18.0e3                     # MPa, FR4 flexural modulus
G_ACC = 9.81
