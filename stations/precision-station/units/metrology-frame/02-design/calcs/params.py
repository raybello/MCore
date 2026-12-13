"""PRS-MFR design parameters: single source of numbers for calcs/ and cad/.

Units: mm, kg, N, Pa, s, K unless the name says otherwise.
Station frame: origin on the optical axis at the granite top surface; X right, Y back, Z up.
Every constant carries its source.  "UNVERIFIED" = estimate to be confirmed (see design.md section 9).
"""

# ---------------------------------------------------------------- materials
# 6061-T6: ASM Aerospace Specification Metals datasheet,
# https://asm.matweb.com/search/SpecificMaterial.asp?bassnum=ma6061t6
AL_E = 68.9e9          # Pa
AL_G = 26.0e9          # Pa
AL_RHO = 2.70e-6       # kg/mm^3
AL_CTE = 23.6e-6       # 1/K (20-100 C)
AL_YIELD = 276e6       # Pa

# Black granite: Rock of Ages Precision Products Technical Guide (2018),
# https://rockofages.com/wp-content/uploads/2018/05/Rock-of-Ages-Precision-Products-Technical-Guide.pdf
# density 3050-3090 kg/m^3, CTE 3.9-5.7e-6/K, E 72-79 GPa.  Design uses the conservative end of each.
GR_RHO = 3.09e-6       # kg/mm^3 (upper bound -> conservative for mass)
GR_CTE = 5.7e-6        # 1/K (upper bound -> conservative for drift? see thermal_drift.py: both ends run)
GR_CTE_LOW = 3.9e-6
GR_E = 72e9            # Pa (lower bound -> conservative for stiffness)

# Steel (fasteners, dowels, balls): generic E for alloy steel, Machinery's Handbook.
ST_E = 200e9
ST_CTE = 11.5e-6

# Silicon (wafer): CTE 2.6e-6/K, Okada & Tokumaru, J. Appl. Phys. 56, 314 (1984).
SI_CTE = 2.6e-6

G = 9.81

# ---------------------------------------------------------------- granite (R01)
GRANITE = dict(x=300.0, y=300.0, z=50.0)
# Grade A 12 x 12 in: 0.000100 in = 2.5 um unilateral (ASME B89.3.7-2013 / GGG-P-463c),
# Starrett granite surface plate catalog,
# https://www.cdiweb.com/datasheets/starrett/Starrett_GraniteSurfacePlates_CatalogPrecision.pdf
GRANITE_FLATNESS_UM = 2.5

# ---------------------------------------------------------------- bridge geometry (R03)
CLEAR_SPAN = 210.0                     # inner face to inner face of columns (>= 160, R03; see Q4)
COL_X, COL_Y, COL_Z = 25.4, 101.6, 220.0  # 1 x 4 in 6061 bar, cut to 220
COL_GAP = 1.0                          # column end stands 1 mm off the granite (feet carry it)
COL_CX = CLEAR_SPAN / 2 + COL_X / 2    # column centre x (+/-)
# Clear-height settings: underside of tie plate above granite (R03: 90-140 mm)
HOLE_PITCH = 12.5
CLEAR_HEIGHTS = [90.0, 102.5, 115.0, 127.5, 140.0]

BEAM_T, BEAM_H = 12.7, 63.5            # 1/2 x 2-1/2 in 6061 flat bar, twin plates front + back
BEAM_L = CLEAR_SPAN + 2 * COL_X        # spans outer face to outer face
BEAM_YC = COL_Y / 2 + BEAM_T / 2       # plate centre |y|
BEAM_BOLT_Z = (12.0, 49.5)             # bolt rows from plate bottom (spacing 37.5 = 3 x pitch)

# Deck (top) and tie (bottom) flange plates, full beam length: with the twin webs they form a closed box
# (bridge_fea.py: open twin plates gave f1 = 134 Hz, the closed box 199-211 Hz+).  3/8 in plate for mass.
PLATE_X, PLATE_Y, PLATE_T = CLEAR_SPAN - 1.0, COL_Y + 2 * BEAM_T, 9.525   # fits between the columns
WINDOW_D = 50.0                        # objective window: Mitutoyo M Plan Apo body ~34 mm (UNVERIFIED vs PRS-OPT)

# Foot angles: 3 x 2 x 1/2 in 6061 unequal angle (3 in leg vertical against the column, 2 in leg on the
# granite), 50 mm long, front + back of each column.  The short 2 in leg keeps the bolt close to the heel
# (stiffer rocking, bridge_fea.py) and inside the granite (bolt row |y| = 82 mm).
ANG_V_LEG, ANG_LEG, ANG_T, ANG_L = 76.2, 50.8, 12.7, 50.0
FOOT_BOLT_DX = 12.0                    # bolts at column centre +/- 12 mm in x (dowel between them)
FOOT_BOLT_Y = COL_Y / 2 + ANG_T + (ANG_LEG - ANG_T) / 2   # mid of horizontal leg outside the vertical leg

# Stage base plate (R08)
SB_X, SB_Y, SB_T = 180.0, 280.0, 12.7

# ---------------------------------------------------------------- payloads (sibling units) UNVERIFIED
M_MICROSCOPE = 2.5      # kg, R09 allocation for PRS-OPT (objective + illuminator + tube lens + camera + rail)
MICRO_CG_ABOVE_DECK = 100.0
M_DOCK_TOOL = 0.75      # kg, dock (~0.5) + tool <= 0.25 kg (PRS-DCK-R07)
DOCK_OFFSET_Y = -40.0   # dock body centre in front of the optical axis (PRS-DCK to confirm)
TIP_BELOW_TIE = 20.0    # tool working point below the tie-plate underside
M_STAGES = 3.0          # 2 x 50 mm stages ~1.5 kg each, UNVERIFIED until PRS-CXY selects
M_FINE_CHUCK = 0.8      # fine stage + chuck + wafer, PRS-FST-R04 / PRS-CHK-R02 order of magnitude
M_STAGE_ADAPTER = 0.3

# ---------------------------------------------------------------- joints (estimates, UNVERIFIED)
# Bolted joint axial stiffness per M6 into an epoxied granite insert.  Bolt alone:
# E*As/L = 200e9 * 20.1e-6 / 0.0175 = 2.3e8 N/m (As = 20.1 mm^2, ISO 898-1).  The insert/epoxy/granite
# compliance is unknown, so the design value is taken at less than half the bolt value.
K_BOLT = 1.0e8          # N/m

# ---------------------------------------------------------------- granite attachment map (R05, R08)
# Bridge: 2 M6 inserts per foot angle at x = column centre +/- FOOT_BOLT_DX, |y| = FOOT_BOLT_Y.
# Dowels (h6 pins epoxied in granite): round pin front-left, diamond pin front-right; both in reamed H7 holes.
BRIDGE_DOWELS = [(-COL_CX, -FOOT_BOLT_Y, "round"), (COL_CX, -FOOT_BOLT_Y, "diamond-x")]   # diamond pin floats along X
# Stage base plate: 6 M6 inserts, round dowel ON the optical axis, Y-slot dowel at the back.
SB_INSERTS = [(sx * 75.0, sy, ) for sx in (-1, 1) for sy in (-125.0, 0.0, 125.0)]
SB_DOWELS = [(0.0, 0.0, "round"), (0.0, 125.0, "diamond-y")]   # diamond pin floats along Y

# ---------------------------------------------------------------- isolation + kinematic mount (R02, R07, R11)
ISO_XY = [(sx * 110.0, sy * 110.0) for sx in (-1, 1) for sy in (-1, 1)]   # 4 isolators under granite
ISO_T = 25.0               # isolator free height (mm), static deflection 10-20 % of it (Sorbothane SPG)
KIN_BALL_D = 12.7
KIN_XY = [(-130.0, -120.0, "cone"), (130.0, -120.0, "vee"), (0.0, 140.0, "flat")]  # under the tray
SNUB_GAP = 1.0             # lateral snubber gap to the granite sides (R11)
TRAY_T = 6.35              # 5052 sheet, SendCutSend, spider outline
M_TRAY = 1.46              # kg, spider outline with snubber tabs (cad/step/parts_report.md)
M_ISO_EACH = 0.06          # kg, Sorbothane 25 mm cylinder ~ dia 45 (density 1.3 g/cc), UNVERIFIED
M_KIN = 0.35               # kg, 3 deck seats + 3 ball cups + balls
M_FASTENERS = 0.4          # kg, ~40 M5/M6 screws, washers, dowels, inserts
M_SB = 1.70                # kg, stage base plate with M5 grid (cad/frame.py reports the modelled value)

# Bolt preload, M6 A2-70: assembly preload ~ 6.6 kN at 90 % proof (VDI 2230 tables, mu = 0.12-0.14),
# design value taken at 4 kN to cover lower torque and A2 galling margin (UNVERIFIED until torque spec).
F_PRELOAD_M6 = 4000.0
MU_FRICTION = 0.2          # Al on granite / Al on Al, dry, conservative
