"""PRS-T1S scribe tool: shared design parameters (mm, N, s unless stated).

Used by calcs/t1s_calcs.py and cad/t1s_cad.py. Change a number here, re-run both, commit the outputs.

Tool frame Tt: origin = stylus tip (working point WP, ICD-02 2.6) at the focal plane H_w; +Z up; +Y from the
dock toward the optical axis; X completes a right-handed frame. In the station frame (ICD-08 8.1) the tool
sits on the -Y side of the axis, so Tt = station frame shifted by (0, 0, H_w) when the tip is on the axis.
"""

# ---------------------------------------------------------------- envelope (ICD-02 2.3, ICD-08 8.2, PRS-OPT)
OBJ_FRONT_Z = 34.0          # objective front above the wafer, Mitutoyo 378-803-3 WD 34.0 (PRS-OPT design, ICD-08)
OBJ_BARREL_R = 17.0         # Ø34 barrel up to H_w + 83 (ICD-08 8.2)
OBJ_NA = 0.28               # PRS-OPT-R01
FOV_HALF_DIAG = 0.55        # 0.84 x 0.71 mm FOV (PRS-OPT calcs) -> half diagonal 0.55 mm
MIN_Z_FIXED = 1.0           # ICD-02 2.3: tool parts >= wafer + 1.0 mm (except the last 5 mm of stylus)
MIN_GAP_OBJ = 2.0           # ICD-02 2.3: tool parts <= objective front - 2.0 mm under the objective

# ---------------------------------------------------------------- dock interface (ICD-02 2.1, proposal to PRS-DCK)
BALL_D = 6.0                # ICD-02 2.1
BALL_CIRCLE_D = 40.0        # ICD-02 2.1
DOCK_CENTRE_Y = -60.0       # proposal: ball-circle centre 60 mm from the optical axis on -Y (TBD-PRS-DCK)
DOCK_BALL_Z = 40.0          # proposal: ball-centre plane 40 mm above the wafer, above the objective front (TBD-PRS-DCK)
# ball azimuths in Tt (deg from +X, CCW). ICD-02 puts ball 1 at 90 deg in the dock frame with the tool arm
# toward -Yd; the dock frame is rotated 180 deg so the arm points to the axis (+Y): 270, 30, 150 deg.
BALL_AZ = (270.0, 30.0, 150.0)
TOOLPLATE_D = 60.0          # ICD-04 4.3 tool plate Ø60 x 4, 6061 (proposal, ARM-ATC)
TOOLPLATE_T = 4.0

# ---------------------------------------------------------------- flexure (PRS-T1S-R03)
E_SS301 = 193e3             # N/mm², 301 stainless (ASM / AK Steel 301 data sheet: 193 GPa)
SY_SS301_FH = 965.0         # N/mm², 301 full hard minimum yield (ASTM A666 full hard: 965 MPa min YS)
BLADE_T = 0.10              # PRS-T1S-R03: COTS 0.1 mm 301 SS shim
BLADE_B = 6.0               # blade width (X); 6 mm for roll stiffness (calcs G)
BLADE_L = 28.0              # free length between clamp edges (Y)
BLADE_Z = (9.0, 21.0)       # blade mid-planes; separation s = 12 mm
BLADE_Y0 = -43.0            # fixed clamp edge
# moving block (follows the blades): y from BLADE_Y0 + BLADE_L = -15 to -8
MOV_Y = (-15.0, -8.0)
MOV_X = (-4.0, 4.0)
MOV_Z = (4.0, 23.0)
LEDGE_Z = 7.0               # top of the moving block's front ledge = cartridge seat plane
STOP_UP = 1.5               # gap to the upper hard stop (flexure deflection, mm)
STOP_DOWN = 0.5             # gap to the lower hard stop

# ---------------------------------------------------------------- stylus cartridge (swap unit, R07, R08)
STYLUS_SHANK_D = 1.0        # stylus interface spec (RFQ): Ø1.0 mm shank, 90 deg cone, R 2 or 5 µm
STYLUS_LEN_FREE = 7.0       # tip to cartridge underside (>= 5 mm vertical, R04)
STYLUS_CONE_HALF = 45.0     # 90 deg included (plan 6.1.7)
CART_ARM_W = 1.6            # cartridge arm width (X) where it crosses the light cone
CART_ARM_H = 2.0            # cartridge arm height (Z), z = LEDGE_Z .. LEDGE_Z + 2
CART_BOSS_D = 2.4           # boss around the stylus at the arm end
CART_SEAT_BALL_D = 2.0      # 3 x Ø2 mm balls in the cartridge on 3 vees in the ledge
CART_PIVOT_Y = -13.0        # rear ball line (tipping pivot for breakaway)
CART_MAG_Y = -9.0           # cartridge preload magnet centre line
F_BREAK_TARGET = 0.250      # N, tip force at which the cartridge tips off its seat (R08: < 0.300 N)

# ---------------------------------------------------------------- force sensing (plan 6.1.7, TMAG5273A1)
BR_N52 = 1.43               # T, N52 remanence lower bound (K&J Magnetics N52 grade sheet: Br 1.42-1.48 T)
MAG_D, MAG_L = 2.0, 2.0     # Ø2 x 2 mm N52 (chosen in calcs D), magnetised along its axis, axis along +X (toward the sensor)
MAG_CENTRE = (MOV_X[1] - MAG_L / 2, -11.5, 15.0)   # flush in a pocket on the +X face of the moving block
SENSOR_GAP_D = 3.0          # magnet centre -> Hall element centre along +X (chosen in calcs D)
