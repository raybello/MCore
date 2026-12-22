"""CUR-HOT shared design parameters (mm, degrees, SI where noted). Imported by calcs/cur_thermal.py,
calcs/cur_calcs.py, calcs/cur_arm_check.py and cad/cur_cad.py, so the CAD and the calculations use the same numbers.

Local frame Fh (ADR-0018): origin at the wafer centre on the deck top surface (Z = 0 at the deck top), X/Y parallel
to the bench frame, Z up. Bench position of the origin: STATION_XY below, Z = deck top 186.18
(00-program/layout/placements.yaml). The paddle enters at heading HEADING (bench frame), so the paddle frame Fp of ICD-03 3.2 is
Fh turned by HEADING - 90 deg about Z (fp_to_fh below): tip end toward the back-left, root toward the arm. The plate
and housing stay square to the bench; the tine channels and the root cut run diagonally along the paddle.
Every value is a design choice of this unit unless a source is given in the comment.
"""

# ---------------------------------------------------------------- placement (design.md 3; MCORE-257 right-side swap)
STATION_XY = (860.0, 458.0)   # wafer centre in the bench frame (MCORE-257 mirror of (140, 458)). Housing x 770-950,
                              # y 368-548: 20 mm to the right enclosure inner face (x 970), 4 mm to WET-EXH (y 552)
DECK_TOP_Z = 186.18           # placements.yaml bench.deck_top_z (FRM-BAS)
HEADING = 75.0                # paddle insertion heading in the bench frame (MCORE-257: 27.7 deg margin, clears park cradle)
Z_S = 160.0                   # seat top = wafer underside above the deck (ARM-INT allocation 160; cur_arm_check.py C:
                              # below 155 the arm links come within 20 mm of the rack, Q2: zone height 150 -> 180)
A_APPROACH = 30.0             # ICD-03 3.4 approach height for the CUR hotplate
RETREAT_L = 90.0              # straight retreat at Z_s - 3 along -heading before lifting (cur_calcs.py D3: the tine tips
                              # pass the wafer edge after 80 mm; +10 margin)

# ---------------------------------------------------------------- wafer and paddle (ICD-03)
WAFER_D = 100.0               # SYS-002
WAFER_T = 0.525               # SYS-002 500-550 um, mean
WAFER_MASS_G = 9.6            # ICD-03 3.1
FLAT_DIST = 47.29             # ICD-03 3.1
FLAT_HALF_CHORD = 16.25       # ICD-03 3.1
RELEASE_DEPTH = 3.0           # ICD-03 3.4 pad top at Z_s - 3 at release
TINE_T = 3.0                  # ICD-03 3.2 tine thickness incl. pads
PROUD_MIN = 8.0               # ICD-03 3.3 seat >= 8 mm proud of structure inside the paddle footprint
TINE_X = (43.0, 53.0)         # ICD-03 3.2 tine |x| in Fp
ROOT_Y = -44.0                # ICD-03 3.2 root at y <= -44 in Fp
TINE_TIP_Y = 30.0             # ASSUMPTION as CTS-SPN (ARM-WEE not designed): tine tips at y = +30 in Fp
NECK_LEVEL_L = 60.0           # ARM-INT design 4.3: neck level for 60 mm behind the root
DR03 = 1.5                    # DR-03 capture +-1.5 mm (paddle footprint grown by it, ICD-03 3.3)

# ---------------------------------------------------------------- plate (R01, R05)
PLATE = 150.0                 # CUR-HOT-R01 150 x 150 x 12, 6061-T6
PLATE_T = 12.0
GAP_PIN = 0.10                # CUR-HOT-R01 proximity gap
PLATE_TOP_Z = Z_S - GAP_PIN   # plate top under the wafer
CH_SIDE = 2.0                 # tine-to-channel-wall gap per side. Was DR03 (1.5). MCORE-266 (owner decision 2026-12-22): the
                              # executed-arm need 1.20 mm (SW-ORC design 8.3) + the taught tolerance stack 0.73 mm
                              # worst-case (SW-ORC calcs/cur_channel_stack.py) needs >= 13.9 mm, so 14.0 mm
GROOVE_X = (TINE_X[0] - CH_SIDE, TINE_X[1] + CH_SIDE)   # tine channels |x_p| 41.0-55.0 (14.0 wide; was 41.5-54.5)
GROOVE_D = 8.1                # channel depth below the plate top: tine bottom Z_s - 6 + 2 mm margin (ICD-03 3.3)
ROOT_CUT_Y = ROOT_Y + CH_SIDE # y_p < -42.0 inside |x_p| <= 55.0 milled down GROOVE_D: the root and neck footprint
                              # grown by CH_SIDE, as the channels (MCORE-266 R1, coordinator 2026-12-22; was ROOT_Y +
                              # DR03 = -42.5). Post-review correction (PM-approved 2026-12-16, MCORE-38): it was
                              # ROOT_Y - DR03 = -45.5, a sign error that left 1.5 mm of plate under the paddle root bar
PIN_D, PIN_R = 3.0, 35.0      # 3 ZrO2 proximity pins Ø3 on r 35 (inside Ø80, DR-04), at Fp angles below
PIN_ANG = (90.0, 210.0, 330.0)
GUIDE_D = 5.0                 # 3 PEEK edge guides, contact radius 50.3 (wafer + 0.3), 45 deg chamfer, outside the footprint
GUIDE_CONTACT_R = 50.3
GUIDE_FP = ((-35.07, -36.06), (35.07, -36.06), (0.0, FLAT_DIST + 0.3))   # Fp contact points (third on the flat). The two
# lower guides sit at -45.8 deg on the contact circle, mid-way between the grown tine footprint (|x_p| >= 41.5) and the
# grown root footprint (y_p <= -42.5): 2.2 mm to each (MCORE-38 correction; were (+-32.3, -38.5), 0.4 mm inside the
# corrected root footprint)
GUIDE_H = 2.5                 # guide top above the plate top
HEATER_X = 26.0               # cartridge heaters at |x_p| = 26 (inside the channels, cur_thermal.py U-scan)
HEATER_Y = (-40.5, 61.1)      # 101.6 mm (4 in) heated length along y_p, 1.5 mm from the root cut; leads exit at the tip
                              # (shifted +0.5 mm with the root cut, MCORE-266 R1; was -41.0 .. 60.6)
                              # (shifted +3 mm with the root cut correction, MCORE-38; was -44.0 .. 57.6)
                              # end (toward the wall, away from the arm). Span scan in cur_thermal.py T2
HEATER_D = 6.35               # 1/4 in cartridge, 24 V 125 W each (R06; OI-1 part)
PT100_FP = (0.0, 0.0)         # control PT100 under the wafer centre, in a Ø4 blind hole from below, 3 mm under the top
CUTOFF_FP = (-60.0, 10.0)     # bimetal cutoff on the outer strip next to heater -x (hotter side during a ramp)

# ---------------------------------------------------------------- cooling (R04)
JET_D = 4.0                   # impingement jet holes in a 1 mm 304 SS sheet (SendCutSend)
JET_H = 20.0                  # jet plate to plate underside (H/D = 5)
JET_F = 0.03                  # open area fraction (Martin correlation range 0.004-0.04)
BLOWER_N = 2                  # 2 x 75 mm 24 V radial blowers (7530 class), ASSUMPTION ~15 m3/h each at 100 Pa (OI-2)
BLOWER_Q_M3H = 12.0           # design point each, at the jet-plate pressure drop (calcs C)

# ---------------------------------------------------------------- housing, lid, base (R03, R08)
HOUSING = 180.0               # outer, square; 5052 sheet 1.5 mm, double wall (inner shield 8 mm inside the outer)
SHEET_T = 1.5
WALL_GAP = 8.0                # chimney gap between the inner shield and the outer wall (vented bottom and top)
RIM_Z = Z_S - 12.0            # housing rim 12 mm below the seat (ICD-03 needs >= 8 under the root/neck path)
BASE_T, PAD_T = 6.0, 1.0      # 6061 base plate + 3 pads (ICD-01 type P)
BLOWER_BAY_H = 32.0           # 7530 blower 30 mm + 2
PLENUM_H = 15.0
LID_HALF = 80.0               # lid pan footprint +-80 (plate +-75, skirt 3 mm outside the plate edge, 2 mm sheet)
LID_GAP = 5.0                 # lid underside above the plate top, closed (guides 2.5 tall, wafer top 0.63)
LID_T = 2.0                   # 5052 pan, 2 mm
LID_SKIRT_BOT = Z_S - 0.1 - 3.0   # skirt reaches 3 mm below the plate top (156.9); also the hinge axis height
LID_TOP_Z = PLATE_TOP_Z + LID_GAP + LID_T    # 166.9 above the deck: kept low for the WIO paths (cur_arm_check.py W)
LID_L = 160.0                 # lid length from the hinge
LID_OPEN_DEG = 85.0           # hinged on the +X edge (MCORE-257); opens away from the arm toward x=970
HINGE_X = LID_HALF + 4.0      # hinge axis in Fh (+x) at LID_SKIRT_BOT height, on brackets on the +X housing wall
ACT_BOX = (45.0, 95.0, -HOUSING / 2 - 30.0, -HOUSING / 2)   # rotary actuator x0, x1, y0, y1 in Fh (outside -Y wall, +X side)
PURGE_LPM = 3.0               # N2 / air purge under the lid, V19 (ICD-07), <= 1 bar(g)

# ---------------------------------------------------------------- thermal targets (requirements)
T_AMB = 25.0
T_SB, T_CURE, T_MAX, T_CUTOFF = 115.0, 150.0, 200.0, 215.0
T_PICK = 60.0
P_HEAT = 250.0                # R06 <= 250 W total (2 x 125 W)


def fp_to_fh(xp, yp):
    """Paddle frame Fp (ICD-03 3.2) -> unit frame Fh (bench axes), both centred on the wafer."""
    import math
    a = math.radians(HEADING - 90.0)
    return xp * math.cos(a) - yp * math.sin(a), xp * math.sin(a) + yp * math.cos(a)


def fh_to_fp(x, y):
    import math
    a = math.radians(HEADING - 90.0)
    return x * math.cos(a) + y * math.sin(a), -x * math.sin(a) + y * math.cos(a)
