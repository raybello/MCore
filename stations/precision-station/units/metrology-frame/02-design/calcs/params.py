"""PRS-MFR design parameters (design rev. B, plan v1.2): single source of numbers for calcs/ and cad/.

Units: mm, kg, N, Pa, s, K unless the name says otherwise.
Station frame (ICD-08 8.1): origin on the optical axis at the granite top surface; X right, Y back, Z up.
Every constant carries its source.  "UNVERIFIED" = estimate to be confirmed (see design.md section 9).
"ASSUMPTION" = a value this unit chose because the owning unit has not published it yet.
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
GR_CTE = 5.7e-6
GR_CTE_LOW = 3.9e-6    # lower bound -> largest Al/granite mismatch
GR_E = 72e9            # Pa (lower bound)

ST_E = 200e9           # alloy steel, Machinery's Handbook
SI_CTE = 2.6e-6        # Okada & Tokumaru, J. Appl. Phys. 56, 314 (1984)
G = 9.81

# ---------------------------------------------------------------- stack (ICD-08 8.2)
H_W = 240.0            # wafer surface above the granite (ICD-08 8.2, PRS-CHK PR #15)
H_W_TOL = 6.0          # ICD-08 8.2 / plan_v1_1_calcs D6 allocation

# ---------------------------------------------------------------- granite (R01)
IN = 25.4
GRANITE = dict(x=12 * IN, y=12 * IN, z=2 * IN)     # 304.8 x 304.8 x 50.8 (plan v1.1 change 8, R01)
# Grade A 12 x 12 in: 0.000100 in = 2.5 um (ASME B89.3.7-2013), Starrett granite catalog,
# https://www.cdiweb.com/datasheets/starrett/Starrett_GraniteSurfacePlates_CatalogPrecision.pdf
GRANITE_FLATNESS_UM = 2.5
GRANITE_COST_USD = 400.0   # master-bom.csv LL-07 allowance (owner decision 2026-12-13, McMaster 2245A999 custom)

# ---------------------------------------------------------------- columns (R03)
# Rev. B: columns stand on the granite (milled end face), Y-centred on Y = 0 (ICD-08 8.6 rule), made by JLCPCB CNC
# (owner decision 22).  1.75 x 4 in 6061 section chosen by bridge_fea.py section 1 (the 1 x 4 in v1.0 bar gives
# f1 ~ 100-115 Hz at the raised height: X sway of the portal); 1.75 in is the widest that keeps the outer face
# (149.45) on the 152.4 granite half-width.
CLEAR_SPAN = 210.0                     # inner face to inner face (>= 160, R03; kept from v1.0, task brief)
COL_X, COL_Y = 1.75 * IN, 4 * IN       # 44.45 x 101.6
COL_Z = 440.0                          # top bolt row 425 + 15 (3 plate bolt rows at the 310 setting; D7 had ~394 for 2 rows)
# Lightening pockets, centred in X, milled into the front and back faces between the foot angles and the
# dock / plate bolts (JLCPCB CNC).  Front: z 85-240 (dock bolts start at 258); back: z 85-255 (plate bolts from 275).
COL_POCKET = dict(w=24.0, d=38.0, front=(85.0, 240.0), back=(85.0, 260.0))
COL_CX = CLEAR_SPAN / 2 + COL_X / 2    # 127.225, column centre x (+/-)
COL_FRONT_Y = -COL_Y / 2               # -50.8: dock bar face (PRS-DCK PR #28)
COL_BACK_Y = COL_Y / 2                 # +50.8: bridge plate face

# ---------------------------------------------------------------- bridge plate (beam, R03, ICD-08 8.6)
# One 6061 plate across the column back faces.  Its centre pad (|x| < 105) is the PRS-OPT mounting face, front at
# y = +40.0 (ICD-08 8.6); its two end flanges are milled back 10.8 mm to sit on the column back faces (y = 50.8).
OPT_FACE_Y = 40.0                      # ICD-08 8.6
BP_T = 1.0 * IN                        # 25.4 stock: pad y 40.0 ... 65.4
BP_H = 150.0                           # Z height: face z H_w+55 ... H_w+175 needs >= 142.5 at the nominal setting
BP_L = 290.0                           # X length, fits the Carvera 300 (R03)
BP_STEP = COL_BACK_Y - OPT_FACE_Y      # 10.8, end-flange relief
BP_FLANGE_T = BP_T - BP_STEP           # 14.6
BP_POCKET = dict(w=60.0, h=120.0, d=12.7, xs=(-70.0, 70.0))   # 2 back lightening pockets (Carvera, <= 12.7 deep, DR-08)
# Bolt rows: 3 rows at 15, 65 and 115 mm above the plate bottom, 2 bolts per row at column centre +/- 10 mm
# (bridge_fea.py: the moment stiffness of this joint sets the X-sway mode).
BP_ROWS = (15.0, 65.0, 115.0)
BP_BOLT_DX = 10.0
HOLE_PITCH = 12.5
CLEAR_HEIGHTS = [260.0, 272.5, 285.0, 297.5, 310.0]   # R03 260-310, plate underside above granite
CLEAR_NOM = 272.5                      # >= H_w + 30 = 270 (ICD-08 8.2) at the nominal H_w
COL_PLATE_HOLES_Z = [CLEAR_HEIGHTS[0] + BP_ROWS[0] + i * HOLE_PITCH for i in range(13)]  # 275 ... 425

# PRS-OPT pattern on the pad (ICD-08 8.6, confirmed at PRS-OPT review 2026-12-14, PR #33):
# 4 x M6 at (±25, H_w+80) and (±25, H_w+160), centre H_w+120; 2 x Ø4 H7 dowels at (0, H_w+70) and (0, H_w+167).
# Offsets in OPT_PAT / OPT_DOWELS are (x, z) from OPT_PAT_ZC in the station frame.
OPT_FACE_Z = (H_W + 55.0, H_W + 175.0)
OPT_PAT_ZC = H_W + 120.0
OPT_PAT = [(sx * 25.0, sz * 40.0) for sx in (-1, 1) for sz in (-1, 1)]
OPT_DOWELS = [(0.0, -50.0), (0.0, 47.0)]

# ---------------------------------------------------------------- dock (PRS-DCK PR #28, approved 2026-12-14)
DOCK_BOLT_X = 117.7                    # PR #28: 2 x M6 per column at x = +/-117.7 into the column front face
DOCK_BOLT_Z = (H_W + 18.0, H_W + 30.0)  # 258, 270
DOCK_C = (0.0, -60.0, H_W + 40.0)      # ball-circle centre C (PR #28)
DOCK_CORRIDOR_D = 64.0                 # PR #28 Q1: free corridor above C up to H_w + 250
DOCK_CORRIDOR_ZTOP = H_W + 250.0
M_DOCK = 0.417                         # PR #28 CAD (R14 <= 0.5 kg)
M_TOOL = 0.25                          # heaviest tool, ICD-02 2.3 (<= 250 g)

# ---------------------------------------------------------------- foot (R05, R09)
# 3 x 2 x 1/2 in 6061 angle, 50 mm long, on the front and back face of each column (vertical leg 3 in against the
# column, 2 in leg on the granite).  The column end face itself bears on the granite; the angles clamp it.
ANG_V_LEG, ANG_LEG, ANG_T, ANG_L = 3 * IN, 2 * IN, 0.5 * IN, COL_X   # angle as long as the column is wide
FOOT_BOLT_DX = 10.0                    # granite bolts at column centre +/- 10 (outer insert edge distance 15.2 mm)
FOOT_BOLT_Y = COL_Y / 2 + ANG_T + (ANG_LEG - ANG_T) / 2   # 82.55
FOOT_COL_BOLT_Z = (20.0, 55.0)         # angle to column, 2 x M6
# Dowels: Ø6 h6 pins bonded in the granite under each column end on Y = 0 (ICD-08 8.6 rule); round left,
# diamond right (floats in X).  Reamed Ø6 H7 x 12 blind holes in the column end faces (JLCPCB CNC).
BRIDGE_DOWELS = [(-COL_CX, 0.0, "round"), (COL_CX, 0.0, "diamond-x")]

# ---------------------------------------------------------------- PRS-CXY base plate on the granite (ICD-08 8.3)
# MFR-107 stage base is deleted (ADR-0017 MFR-1); the CXY base plate sits on the granite.
CXY_DOWELS = [(0.0, 0.0, "round"), (0.0, 100.0, "diamond-y")]
CXY_INSERTS = [(sx * 45.0, y) for sx in (-1, 1) for y in (-105.0, 95.0)]

# ---------------------------------------------------------------- payloads (sibling units)
# PRS-OPT 1.25 kg incl. back plate, CG (0, -5, H_w + 160): microscope/02-design/calcs/mass_heat.md (PR #5).
M_MICROSCOPE = 1.25
MICRO_CG = (0.0, -5.0, H_W + 160.0)
M_FST = 1.43           # fine-stage/02-design/calcs/fst_calcs_output.txt H (R11)
M_CHK = 0.09           # PRS-CHK-R02 <= 90 g
M_WAFER = 0.01
M_CXY_MADE = 1.24      # coarse-xy-stage/02-design/cad/parts.json via mass_rollup.md
# PBC Linear BE111S stage mass: not published (ORD-002, cxy_budgets_results.md 0.35-0.50 kg each, UNVERIFIED).
# ASSUMPTION (flagged, PBC geometry pending the owner call): high end 0.50 kg each + cables 0.12 + fasteners 0.10.
M_CXY_STAGES = 2 * 0.50 + 0.12 + 0.10

# ---------------------------------------------------------------- joints (estimates, UNVERIFIED)
# M6 into an epoxied granite insert, axial: bolt alone E*As/L = 200e9 * 20.1e-6 / 0.0175 = 2.3e8 N/m (ISO 898-1 As);
# design value < half of it.
K_BOLT = 1.0e8          # N/m
# Normal contact stiffness of a milled 6061 end face on lapped granite.  Rivin, "Stiffness and Damping in Mechanical
# Design" (Marcel Dekker, 1999), ch. 4: contact deformation delta = c*sqrt(p), c ~ 0.5-2 um/MPa^0.5 for machined
# flat joints -> k'' = dp/dd = 2*sqrt(p)/c ~ 2e12 N/m^3 at p ~ 4 MPa (clamp 16 kN on 3870 mm^2).
# The soft end of that range (c = 2) gives 2e12; the design value is half of it (UNVERIFIED; bridge_fea.py also runs
# 0.1x, and the R09 tap test measures the joint).
K_CONTACT = 1.0e12      # N/m^3
# Plate-to-column friction joint, per bolt row (2 x M6, preloaded): tangential stiffness of the clamped face taken
# as half its normal contact stiffness, K_CONTACT x (column width x 50 mm row pitch) / 2 (UNVERIFIED; 0.1x case run).
K_PLATE_ROW = 0.5 * K_CONTACT * (COL_X * 50.0 * 1e-6)

# Bolt preload, M6 A2-70: assembly preload ~ 6.6 kN at 90 % proof (VDI 2230 tables, mu = 0.12-0.14); design 4 kN.
F_PRELOAD_M6 = 4000.0
MU_FRICTION = 0.2

# ---------------------------------------------------------------- isolation + kinematic mount (R02, R07, R11)
ISO_XY = [(sx * 110.0, sy * 110.0) for sx in (-1, 1) for sy in (-1, 1)]
# Sorbothane hemisphere 0510120-70-10: Ø1.25 x 0.625 in, 70 duro, rated 15-22 lb (SPG rev. 06/2025 p. 8); budgets.py
ISO_D = 1.25 * IN
ISO_T = 0.625 * IN         # 15.9 free height
KIN_BALL_D = 12.7
KIN_XY = [(-130.0, -120.0, "cone"), (130.0, -120.0, "vee"), (0.0, 140.0, "flat")]
SNUB_GAP = 1.0
TRAY_T = 6.35
M_TRAY = 1.52             # kg, from cad/step/parts_report.md (granite-size spider tray)
M_KIN = 0.35               # 3 deck seats + 3 ball cups + balls (v1.0 parts_report.md)
M_FASTENERS = 0.40         # ~40 M5/M6 screws, washers, dowels, inserts

# ---------------------------------------------------------------- cell height (SYS-001)
DECK_TOP_ABOVE_BENCH = 196.0   # FRM-BAS PR #9: deck top 186-196 mm (upper value)
CAMERA_TOP = H_W + 346.2 + 30  # PRS-OPT PR #5: camera top + 30 mm cable bend (ICD-08 8.2)
SYS001_H = 1100.0
