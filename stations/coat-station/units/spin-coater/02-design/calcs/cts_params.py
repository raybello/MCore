"""CTS-SPN shared design parameters (mm, degrees, SI where noted). Imported by calcs/cts_calcs.py,
calcs/cts_arm_check.py and cad/cts_cad.py, so the CAD and the calculations use the same numbers.

Local frame Fc (ADR-0018): origin on the spindle axis at the deck top surface, X/Y parallel to the bench frame,
Z up. Bench position of the origin: STATION_XY below, Z = deck top 186.18 (00-program/layout/placements.yaml).
Every value is a design choice of this unit unless a source is given in the comment.
"""

# ---------------------------------------------------------------- placement (design.md 3)
STATION_XY = (535.0, 728.0)   # spindle axis in the bench frame. x >= 510: ARM-INT hand-off allocation (PR #34, design 3);
                              # 535 (with Z_S 125, heading 68, 4 deg retreat) is the scan optimum for the arm-to-WET-wall
                              # clearance along the whole path (cts_arm_check.py P, PM review Q1); x <= 535 keeps the base
                              # inside x 620; y: bowl inside the CTS zone y 650-850, in front of the band (inner face y 810)
DECK_TOP_Z = 186.18           # placements.yaml bench.deck_top_z (FRM-BAS)
ZONE = (330.0, 650.0, 620.0, 810.0)  # CTS zone x0, y0, x1, y1 (plan 3.1, ICD-01 1.3) cut at the enclosure inner face
HEIGHT_CAP = 200.0            # ICD-01 1.3 CTS height allocation above the deck

# ---------------------------------------------------------------- wafer and hand-off (ICD-03)
WAFER_D = 100.0               # SYS-002
WAFER_T = 0.525               # SYS-002 500-550 um, mean
WAFER_MASS_G = 9.6            # ICD-03 3.1 (C5)
FLAT_DIST = 47.29             # ICD-03 3.1: flat 47.29 mm from the centre
FLAT_HALF_CHORD = 16.25       # ICD-03 3.1: 32.5 mm flat length
Z_S = 125.0                   # seat top = wafer underside, above the deck (ARM-INT allocation 120; +5 for the retreat margin, Q1)
A_APPROACH = 20.0             # ICD-03 3.4 approach height A for CTS (proposal; ICD-03 carries 40 as a proposal)
RELEASE_DEPTH = 3.0           # ICD-03 3.4: pad top at Z_s - 3 at release
TINE_T = 3.0                  # ICD-03 3.2: tine thickness incl. pads
PROUD_MIN = 8.0               # ICD-03 3.3: seat >= 8 mm proud of structure inside the paddle footprint
TINE_X = (43.0, 53.0)         # ICD-03 3.2 tine inner/outer edge |x| in Fp
ROOT_Y = -44.0                # ICD-03 3.2 root bar at y <= -44 in Fp
NECK_LEVEL_L = 60.0           # ARM-INT design 4.3: neck level for 60 mm behind the root bar
ROOT_PAD = (0.0, -48.5)       # ICD-03 3.2 root pad in Fp
TINE_PADS = ((45.5, 16.8), (-45.5, 16.8))
PAD_D = 8.0                   # PEEK pad diameter, ASSUMPTION (ARM-WEE not designed); used for the index window
HEADING = 68.0                # paddle insertion heading in the deck frame (cts_arm_check.py; J5 gives no IK at 75-115)
TINE_TIP_Y = 28.0             # ARM-WEE wee_params.TINE_TIP_Y (PR #61): tine tips at y = +28 in Fp (was assumed +30)
TINE_TIP_R = 5.0              # ARM-WEE wee_cad.paddle(): full-round tine tips, radius = half the 10 mm tine width
RETREAT_L = 60.0              # horizontal retreat at Z_s - 3 before lifting (calcs D7: the turned retreat leaves the
                              # round tine tips 2.3 mm outside the wafer edge before the lift)
RETREAT_TH = 4.0              # retreat direction turned 4 deg toward deck +X from -heading (away from the WET wall, Q1);
                              # the tines move 60 sin 4 = 4.2 mm sideways, inside the 13 mm tine-chuck gap (calcs D9b)
PLACE_ERR = 0.78              # ARM-INT calcs C worst-case sum of the hand-off position error (mm)
PLACE_ERR_DR03 = 1.5          # DR-03 capture envelope (mm), used as the conservative off-centre case

# ---------------------------------------------------------------- chuck and spindle
CHUCK_D = 60.0                # CTS-SPN-R02, DR-04, ICD-03 3.3 spin chuck Ø60
CHUCK_T = 12.0                # chuck plate thickness
CHUCK_SKIRT_OD, CHUCK_SKIRT_ID, CHUCK_SKIRT_BOT = 56.0, 52.0, Z_S - 24.0   # labyrinth over the bowl collar
VAC_R_OUT = 26.0              # outer vacuum groove radius (4 mm land to the chuck edge)
SHAFT_D, SHAFT_BORE = 10.0, 4.0
SHAFT_FLANGE_D, SHAFT_FLANGE_T = 24.0, 4.0
SHAFT_Z0 = 9.0                # lower shaft end (inside the vacuum seal block)
SHAFT_Z1 = Z_S - CHUCK_T      # flange top = chuck underside
BRG = dict(d=10.0, D=19.0, B=5.0, C_kN=1.72, C0_kN=0.84)   # 61800-2Z (6800ZZ) deep-groove ball bearing, SKF catalogue, UNVERIFIED
BRG_Z = (44.0, Z_S - 28.0)    # lower / upper bearing bottom faces
HOUSING_OD, HOUSING_Z = 40.0, (43.0, Z_S - 22.0)
DRIVE_PLATE_Z = (37.0, 43.0)  # 6061 drive plate under the housing
SEAL_BLOCK_Z = (7.0, 19.0)
SEAL_FLOOR_T = 1.0            # seal-block floor under the vacuum chamber (z 7 ... 8): the shaft end (z 9) runs 1 mm above
                              # it. Was 3 (floor top z 10): the rotating shaft end sat 1 mm inside the block (53 mm3,
                              # found by the PR #71 stack check). 60 kPa on Ø22, 1 mm 6061 floor: ~5 MPa (Roark)
TACH_DISC_D, TACH_DISC_Z, TACH_SLOTS = 50.0, 20.5, 36   # 36 slots, one left solid as the index (35 open)
PULLEY_Z = (24.0, 34.0)       # GT2 belt plane

# Bearing retention (build stage, owner decision 2026-12-15 on PR #71, ORD-018; WET-BNC reuses the drive): the two
# Ø19 H7 seats open to the housing ends, each bearing against an inner shoulder (lower bearing top face on the shoulder
# at z 49, upper bearing bottom face on the shoulder at z 97). The inner rings (Ø10 g6 shaft seats, a clearance fit)
# are clamped by two spacer sleeves: the shaft flange pushes the upper sleeve down onto the upper inner ring, and the
# spindle pulley (2 set screws on the shaft flat) pushes the lower sleeve up onto the lower inner ring, set at
# PRELOAD_N during assembly. Cross-located pair: down loads go to the upper bearing, up loads to the lower one.
SEAT_DEPTH = 6.0              # Ø19 H7 seat depth from each housing end (bearing B 5 + 1 mm recess)
SEAT_CHAMFER = 0.5            # 45 deg entry chamfer on each seat
HOUSING_SCREW_PCD, HOUSING_SCREW_ANG = 50.0, (45.0, 135.0, 225.0, 315.0)   # 4 x M3 x 10 SHCS, flange -> drive plate
HOUSING_SCREW_CLR, M3_TAP = 3.4, 2.5                                      # clearance in the flange, tap drill in M02
DRIVE_PLATE_BORE = 14.0       # was 12: the lower sleeve (Ø12) passes the drive plate with 1 mm radial clearance
SLEEVE_OD = 12.0              # spacer sleeves, 304 tube Ø12 x 1: bear on the inner ring only (61800: SKF abutment
                              # da min 12, Da max 17, inner-ring land ~12.5; SKF catalogue, UNVERIFIED)
SLEEVE_UPPER = (BRG_Z[1] + BRG["B"], SHAFT_Z1 - SHAFT_FLANGE_T)   # z 102 ... 109: upper inner ring -> shaft flange
SLEEVE_LOWER = (PULLEY_Z[1], BRG_Z[0])                           # z 34 ... 44: pulley hub -> lower inner ring
PRELOAD_N = 20.0              # axial preload set with the pulley at assembly (ASSUMPTION: light preload for a 61800 pair)

# ---------------------------------------------------------------- drive
MOTOR = dict(name="StepperOnline 42BLR83-24-01", d=42.0, L=83.0, V=24.0, n_rated=4000.0, T_rated=0.179,
             n_noload=6200.0, P=75.0, I=5.0, poles=4, mass_kg=0.50, J_kgm2=4.8e-6)
# n_rated, T_rated, n_noload, poles from the StepperOnline product page (search 2026-12-14); mass and rotor inertia
# are ASSUMPTIONS (not on the page): confirm from the data sheet at 04-build (open item OI-2).
MOTOR_XY = (-100.0, -40.0)    # motor axis in Fc (outside the bowl footprint, shaft down)
Z_SPINDLE, Z_MOTOR = 20, 40   # GT2 pulleys: spindle 20T, motor 40T -> spindle turns 2x the motor
GT2_PITCH = 2.0
BELT_W = 6.0

# ---------------------------------------------------------------- bowl and lid (PP)
BOWL_ID, BOWL_WALL = 146.0, 4.0
BOWL_OD = BOWL_ID + 2 * BOWL_WALL
BOWL_RIM_Z = Z_S - 14.0       # 14 mm below the seat: ICD-03 needs >= 8 (6 mm margin; 8 mm under the tine at release)
BOWL_FLOOR_Z = (60.0, 66.0)
COLLAR_OD, COLLAR_ID, COLLAR_TOP = 50.0, 42.0, Z_S - 20.0
EXHAUST_XY, EXHAUST_D = (-45.0, 45.0), 32.0
DRAIN_XY, DRAIN_D = (50.0, -20.0), 10.0
LID_TOP_D, LID_TOP_T = 152.0, 4.0
LID_UNDERSIDE_Z = Z_S + 12.0  # closed
SKIRT_OD, SKIRT_WALL = 142.0, 3.0
SKIRT_BOT_Z = Z_S - 22.5      # 8.5 mm overlap below the bowl rim (12.0 mm over the wafer at approach when raised, calcs D4)
LID_STROKE = 55.0             # guided cylinder stroke (Z_S 125: raised top stays <= 200)
TUBE_PROUD = 1.2              # nozzle tubes lie in 2 mm grooves on the lid top, 1.2 mm proud
NOZZLE_TIP_Z = Z_S + 8.0      # resist nozzle 8 mm above the wafer underside (7.5 above the wafer top)
EBR_R = 45.0                  # EBR nozzle radius on the wafer (bead zone r 47-50)

# ---------------------------------------------------------------- lid actuator and lock
CYL_XY = (-100.0, 45.0)       # guided twin-rod cylinder axis in Fc
CYL_BORE, CYL_ROD = 10.0, 4.0 # 2 x Ø10 bore, Ø4 rods (Airtac TN10 / SMC CXSM10 class), UNVERIFIED part data
P_LID_BAR = 1.5               # regulated lid air pressure, bar(g)
P_SUPPLY_BAR = 5.0            # ICD-07 7.1 at the cell inlet

# ---------------------------------------------------------------- chemistry tray (HDPE) and waste
TRAY_X = (-178.0, -124.0)     # chem tray on the base plate at the -X end (top <= 115 for the arm's WET path, arm check)
TRAY_Z0 = 7.0
TRAY_H = 30.0
RESIST_RES_ML, EBR_RES_ML = 30.0, 50.0
WASTE_ML = 60.0
WASTE_CUP_D, WASTE_CUP_H = 64.0, 32.0

# ---------------------------------------------------------------- base
BASE = dict(x0=-178.0, x1=82.0, y0=-77.0, y1=77.0, t=6.0, pad=1.0)   # bench x 357-617 at STATION_XY 535
L1, L2 = (-147.5, -15.5), (52.5, -15.5)            # locating pins on grid holes (bench 387.5 / 587.5, 712.5), 200 apart
CLAMPS = ((-72.5, -65.5), (77.5, -65.5), (77.5, 59.5))   # 3 x M6 on grid holes (bench x 462.5 / 612.5, y 662.5 / 787.5)
