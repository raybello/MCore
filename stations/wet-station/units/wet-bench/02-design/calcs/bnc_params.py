"""WET-BNC shared design parameters (mm, degrees, SI where noted). Imported by calcs/bnc_calcs.py,
calcs/bnc_arm_check.py and cad/bnc_cad.py, so the CAD and the calculations use the same numbers.

Local frame Fw (ADR-0018): origin on the spindle axis at the deck top surface, X/Y parallel to the bench frame, Z up.
Bench position of the origin: STATION_XY, Z = deck top 186.18 (00-program/layout/placements.yaml).

Reuse rule (ADR-0003, owner MV cost-down lever 4 in cost-allocations.md): the CTS-SPN drive, spindle, lid actuator
and lid outline are used unchanged; their numbers are imported from cts_params.py, never copied. The CTS stack is
raised by DZ (the WET seat is 25 mm higher than the coater seat) and turned about the spindle axis so the motor and
the lid cylinder fit inside the WET-EXH sub-enclosure. New here: bowl, chuck, lid nozzles and every wetted part
(DR-05), the sealed drive pod, the dispense, drain and rinse hardware.

Every value is a design choice of this unit unless a source is given in the comment. UNVERIFIED = confirm against
the named data sheet or by measurement in 04-build / 05-verification.
"""
import math
import sys
from pathlib import Path

_CTS = Path(__file__).resolve().parents[6] / "stations/coat-station/units/spin-coater/02-design/calcs"
_EXH = Path(__file__).resolve().parents[6] / "stations/wet-station/units/extraction-containment/02-design/calcs"
for _p in (_CTS, _EXH):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))
import cts_params as C  # noqa: E402  (CTS-SPN, merged PR #51)
import exh_params as X  # noqa: E402  (WET-EXH, merged PR #50)

# ---------------------------------------------------------------- placement (WET-EXH allocation, WET-BNC-R09)
STATION_XY = X.HANDOFF[:2]    # (195, 690): bowl and spindle centred on the arm hand-off (WET-EXH design 13, PM option (a))
DECK_TOP_Z = X.Z_DECK         # 186.18
Z_S = X.HANDOFF[2]            # 150.0 seat top above the deck (WET-EXH / ARM-INT scene; placements.yaml handoffs)
DZ = Z_S - C.Z_S              # +25: every reused CTS part sits 25 mm higher than in the coater
BOWL_OD_MAX = 157.0           # WET-BNC-R09 / WET-EXH calc A4
WALL_IN_X = X.X_ARM_OUT - X.T_WALL      # 278.65 arm-side wall inner face (bench)
PLENUM_FACE_X = X.PLENUM["x1"]          # 110.0 plenum inner face (bench), bowl port on it
TRAY = X.UP_TRAY              # WET-EXH floor tray x 112-277, y 560-800, 60 high, wall ~3 (exh_cad.py)
TRAY_WALL = 3.0
TRAY_FLOOR = 3.0              # ASSUMED moulded floor thickness (EXH-TRAY-F is a COTS tray, 04-build)
PASS_THROUGH = (110.0, 190.0, 555.0, 595.0)   # FRM-BAS-R09 WET pass-through 80 x 40 at (150, 575)

# ---------------------------------------------------------------- arm hand-off (ICD-03 3.4, ARM-WEE design 5, Q3)
HEADING = 166.0               # paddle insertion heading (ARM-WEE wee_arm_check W: passes; 163 fails on joint margin)
A_APPROACH = 25.0             # approach height above Z_s (ICD-03 proposal 40). The straight 143 mm entry through the
                              # shutter opening at A = 20 passes 19.2 mm from the closed CTS lid (rule 20); at A = 25 it
                              # passes 42.1 mm (bnc_arm_check, owner full-cycle check 2026-12-14). A = 25 needs the 65 mm
                              # lid stroke so the raised skirt stays >= 10 mm over the wafer (calcs A7)
A_ICD = 40.0                  # ICD-03 3.4 table value (proposal), also checked in the arm study
RETREAT_L = 60.0              # ARM-WEE Q3 (tines leave the wafer after 55.0 mm, wee_calcs L)
PADDLE_T = 3.0                # ICD-03 3.2 tine incl. pads
PROUD_MIN = 8.0               # ICD-03 3.3
DR03 = 1.5                    # DR-03 capture (mm)

# ---------------------------------------------------------------- reused CTS stack (+DZ), turned about the axis
MOTOR_R = math.hypot(*C.MOTOR_XY)                         # 107.7: belt centre distance fixed by the 280 mm belt
MOTOR_ANG = -118.0            # deg, motor axis direction in Fw: outside the paddle footprint (calcs A9); the round motor
                              # turret (R 25.7) then keeps 3.7 mm to the tray side wall and 6.2 mm to the tray front wall
DRIVE_ROT = MOTOR_ANG - math.degrees(math.atan2(C.MOTOR_XY[1], C.MOTOR_XY[0]))   # rotation applied to the CTS drive parts
CYL_R = math.hypot(*C.CYL_XY)                             # 109.7: lid arm geometry unchanged
CYL_ANG = -65.0               # deg, lid cylinder axis direction in Fw: inside the tray front wall and outside the paddle
                              # footprint (calcs A10)
LID_ROT = CYL_ANG - math.degrees(math.atan2(C.CYL_XY[1], C.CYL_XY[0]))           # rotation applied to the CTS lid group
LID_STROKE = 65.0             # CTS-SPN C02 is the 55 mm stroke; same twin-rod cylinder family in the 65 mm stroke
                              # (TN10x65 class) so the raised skirt clears the wafer at A = 25; body 10 mm longer, riser 10 mm lower
SKIRT_BOT_Z = C.SKIRT_BOT_Z + DZ          # 127.5 closed
SKIRT_OD = 138.0              # lid skirt Ø138/132 (CTS Ø142/136): 4.0 mm radial gap to the bowl wall instead of CTS 2.0, so the
                              # bowl exhaust reaches >= 24 m3/h with the lid closed (calcs H1, PM review round 1)
SKIRT_WALL = C.SKIRT_WALL
LID_LATERAL_TOL = 0.5         # mm, lid centring on the twin-rod guide: rod/bushing play + arm deflection (ASSUMED class value,
                              # measured at assembly: skirt-to-wall gap feeler check, 05)
LID_UNDERSIDE_Z = C.LID_UNDERSIDE_Z + DZ  # 162 closed

# ---------------------------------------------------------------- chuck (new: PP-H, CTS geometry)
CHUCK_MAT = "PP-H"            # WET-BNC-R03 "PP/PTFE chuck"; CTS M05 outline (Ø60 x 12, skirt Ø56/52, grooves inside r 26)
CHUCK_D = C.CHUCK_D
VAC_R_OUT = C.VAC_R_OUT
CHUCK_INSERTS = "3 x M3 PEEK threaded inserts from below (screws from the shaft flange, never on the wetted face)"

# ---------------------------------------------------------------- bowl (new: PP-H)
BOWL_ID, BOWL_WALL = C.BOWL_ID, C.BOWL_WALL   # Ø146 / Ø154 (<= 157)
BOWL_OD = BOWL_ID + 2 * BOWL_WALL
BOWL_RIM_Z = Z_S - 14.0       # 136: the root/tail of the paddle passes over the +X rim (ICD-03 3.3 >= 8 -> 14)
BOWL_FLOOR_Z = (C.BOWL_FLOOR_Z[0] + DZ, C.BOWL_FLOOR_Z[1] + DZ)   # 85-91
COLLAR_TOP = C.COLLAR_TOP + DZ    # 130 (labyrinth under the chuck skirt, as CTS)
EXH_PORT_D = X.BOWL_PORT_D        # Ø50 to the plenum port at (110, 690, deck + 120)
EXH_PORT_Z = X.BOWL_PORT_YZ[1]    # 120
HOOD_HALF_ANG = 35.0          # deg: -X wall sector raised for the Ø50 port (outside the paddle footprint, calcs A8)
HOOD_TOP_Z = 150.0            # port top 145 + 5 mm wall; < closed lid top-plate underside 162
STUB_ORIFICE_D = 40.0         # optional PP trim ring (commissioning only; not fitted in the design case, calcs H1)
STUB_THROAT_D = 44.0          # stub bore with a machined R6 bellmouth inlet flush with the bowl inner wall
CD_BELLMOUTH = 0.95           # discharge coefficient, rounded inlet r/d >= 0.14 (Idelchik)
CD_ANNULUS = 0.70             # lid-skirt annulus (sharp entry + short channel), ASSUMED; commissioning measures the bowl flow
BOWL_FLOW_TRIP = 24.0         # m3/h: bowl-flow proof switch S-BX (Dwyer 1910-00 class) falling set point; solvent steps blocked
                              # below it in hardware (calcs H)
RPM_SOLVENT_FW = 100.0        # firmware rpm limit whenever solvent can be in the bowl (SLV latch set or SOL drain/pilot on)
RPM_SOLVENT_HW = 120.0        # hardware overspeed trip on the spindle tach in the same condition (drops the driver enable)
DISPENSE_LIMIT_S = 4.5        # hardware monostable: longest solvent pilot + pot pulse (acetone 0.95 ml/s -> <= 4.3 ml)
ROOM_T_MAX_C = 30.0           # LEL calcs at a 30 C room (vapour pressure basis)
DRAIN_XY = (-28.0, 54.0)      # bowl floor low point (back-left quadrant, outside the drive pod R 40, boss inside the
                              # floor disc r <= 70 so it belongs to W06F, PM decision Q7 option B)
LEG_ANGS = (70.0, 180.0, 300.0)   # bowl standoffs on the base plate, clear of the pod belt bridge
LEG_R = 50.0                  # standoff radius: inside the W06 ring lip (r 62-73)
SUMP_XY = (-62.0, 25.0)       # conductivity sump on the AQ drain line
DRAIN_D = 10.0
BOWL_SPLIT = dict(disc_d=145.8, lip_r=(62.0, 73.0), lip_z=(81.0, 85.0), screws=6, oring="FFKM 2.0 cord, radial on the disc edge")
                              # Q7 option B (PM decision 2026-12-15): W06 wall ring (lip, wall, hood, stub) from PP-H pipe Ø160 x 14.6
                              # + W06F floor disc (floor, collar, drain boss, leg bosses) from 10 mm PP-H plate; OD stays 154
LEVEL_SENSOR_Z = BOWL_FLOOR_Z[1] + 2.5    # bowl high-level optical sensor tip (stops dispense, calcs J4)

# ---------------------------------------------------------------- lid nozzles and valve block (new, on the CTS lid outline)
NOZZLE_TIP_Z = Z_S + 8.0      # as CTS: 7.5 mm over the wafer top
NOZZLES = {                   # (x, y) in the lid frame before LID_ROT; the 4 chemistry nozzles are one per line
    "OX": (6.0, 0.0), "IOD": (0.0, 6.0), "ACE": (-6.0, 0.0), "IPA": (0.0, -6.0),
    "DI": (25.0, 0.0),        # fan spray, centre to edge
    "KNIFE": (12.0, -12.0),   # N2/air jet aimed along r for the spin-dry
}
VALVE_BLOCK = (90.0, 70.0, 18.0)   # PP manifold block on the lid top, 5 air-operated valves on it
VALVE_ENV = (30.0, 30.0, 55.0)     # air-operated PTFE diaphragm valve envelope, 1/8 in ports (UNVERIFIED class)
VALVE_MASS_G = 90.0                # per valve (UNVERIFIED class value)

# ---------------------------------------------------------------- dispense (WET-BNC-R02)
P_POT_BAR = 0.30              # regulated pot pressure bar(g) (<= 0.5, R02; relief 0.7, ICD-07 7.5)
P_RELIEF_BAR = 0.45           # per-stream relief (below the ICD-07 0.7 bar(g) ceiling: bottle stress, calcs D9)
LINE_ID = 1.59                # PFA 1/8 in OD x 1/16 in ID
LINE_L = 1.6                  # m, bottle dip tube -> pass-through -> lid valve (CAD route + loop for the 55 mm lid stroke)
RESTRICTOR_D = 0.50           # mm, PEEK orifice in each line at the valve inlet: makes flow turbulent-orifice dominated
CD_ORIFICE = 0.62
NOZZLE_ID = 1.0               # mm
BOTTLE_Z_BENCH = (7.0, 95.0)  # bottle floor / max liquid level on the bench (drawer floor 2.5 + bottle base; <= 95 tall)
VALVE_T_OPEN, VALVE_T_CLOSE = 0.040, 0.040   # s, air-operated PTFE valve response with 0.5 m pilot tube (UNVERIFIED)
VALVE_T_JITTER = 0.005        # s, 1 sigma shot-to-shot (UNVERIFIED; measured in 05)
REG_REPEAT = 0.003            # bar, precision regulator repeatability (SMC IR1000 class: 0.2 % FS of 1 bar, UNVERIFIED)
PUDDLE_ML = {"OX": 4.0, "IOD": 4.0, "ACE": 3.0, "IPA": 4.0}   # default recipe (PRC-RCP owns it)
CHEM = {   # density kg/m3, viscosity mPa s, at 20 C; sources in bnc_calcs.py C0
    "OX":  dict(name="ceric ammonium nitrate Cr etch (Transene 1020 class, CAN ~10-20 % + HNO3)", rho=1200, mu=1.6),
    "IOD": dict(name="KI/I2 Au etch (Transene TFA class)", rho=1350, mu=1.3),
    "ACE": dict(name="acetone", rho=790, mu=0.32),
    "IPA": dict(name="isopropanol", rho=785, mu=2.4),
    "DI":  dict(name="DI water", rho=998, mu=1.0),
}

# ---------------------------------------------------------------- drain (WET-BNC-R03) and rinse (R04)
STREAMS = ("OX", "IOD", "SOL", "AQ")   # 4 drain outlets; AQ leaves the cell (WET-EXH-R17)
DRAIN_LINE_ID = 4.3           # PFA 1/4 in OD (8 lines must pass a 20 x 32 mm pedestal strip next to the motor turret)
DRAIN_MANIFOLD = (70.0, 30.0, 30.0)    # PP block under the bowl drain, 4 outlets, each with a NC air-operated valve
DI_FLOW_MLS = 2.0             # rinse spray flow at 0.3 bar (calcs D)
DI_SUPPLY_USCM = 0.1          # µS/cm after the inline mixed-bed polishing cartridge (10 MΩ·cm, cartridge spec UNVERIFIED)
DI_AIR_EQ_USCM = 0.8          # µS/cm air-equilibrated pure water at 25 C (CO2): the reason for the cartridge
RINSE_MIX_ML = 3.0            # effective mixing volume of bowl film + sump (ASSUMPTION, 05 measures the decay)
SUMP_ML = 10.0                # conductivity-cell sump on the AQ line (flooded cell)
CELL_K = 0.1                  # cm^-1 conductivity cell constant (2 concentric 316 tubes, AQ stream only)
R_TARGET_MOHM = 1.0           # WET-BNC-R04
R_TRIP_MOHM = 1.2             # comparator threshold for the "bowl clean" latch reset (20 % guard band)

# ---------------------------------------------------------------- exhaust (R09) and vapour (R07/R08, hazard F-01)
EXH_Q_MAX = 30.0              # m3/h at the top of the plenum suction range (R09)
PLENUM_SUCTION = (20.0, 50.0)   # Pa, WET-EXH allocation (design 13)
EVAP_U_STATIC = 0.5           # m/s air speed over a static puddle under the closed lid (ASSUMPTION; inflow 4.5 m/s
                              # in the lid gap, CTS calcs G6, does not reach the wafer centre)
EVAP_U_SPIN = 2.0             # m/s during spin-off over the wetted bowl wall (ASSUMPTION)
SPIN_OFF_FRACTION = 0.5       # fraction of a puddle left to evaporate from the bowl after spin-off (ASSUMPTION,
                              # bounded by 1.0 in the calc)

# ---------------------------------------------------------------- drive pod (R08, WET-EXH-R10)
POD_WALL = 3.18               # HDPE 1/8 in (SendCutSend strips + milled HDPE end caps); pod is at cell pressure
                              # (+13...25 Pa over the sub-enclosure, calcs I), no structural load
POD_R_CENTRE = 40.0           # outer radius of the pod round the spindle (seal block, tach sensor at r 31.6, flange r 30)
POD_R_MOTOR = 25.7            # outer radius of the pod round the motor (Ø42 round motor + 1.5 gap + wall)
BASE_T = 6.35                 # W21 HDPE base plate on the tray floor carries the pod, standoffs, riser and sump (no holes in the
                              # tray: located by the tray walls + 2 wedges, held by 2 PP rim clamps; calcs N)
POD_Z = (TRAY_FLOOR + BASE_T, 80.0)   # pod floor on the base plate; pod cover top at z 80 under the bowl floor (85)
PEDESTAL = (-25.0, -5.0, -127.0, -95.0, TRAY_FLOOR, TRAY_FLOOR + 30.0)   # WET-EXH bulkhead pedestal (Q3) in Fw: the
                              # strip of the deck pass-through (bench x 110-190, y 555-595) left free by the motor turret
TURRET_TOP = 160.0            # motor turret top z (motor top 151)
POD_VENT_D = 7.0              # mm, calibrated orifice pod -> bowl exhaust stub (purge flow, calcs I)
CONDUIT_ID = 22.0             # mm, PP/PE conduit pod -> arm-side wall (cell air in, harness and pilot tubes out)
CONDUIT_L = 0.45              # m
CONDUIT_EXIT = (285.0, 795.0, 80.0)   # bench x, y and deck-relative z: arm-side wall, behind the shutter mechanism
STATION_BOX = (288.0, 345.0, 785.0, 808.0, 0.0, 60.0)   # bench: connector box on the deck, harness grommet at (340, 797)
POD_VOL_L = None              # from the CAD (cad_report.json)

# ---------------------------------------------------------------- safety
RPM_MAX = 3000.0              # R03
RPM_ETCH = 60.0               # puddle dwell rotation (agitation) (recipe default)
RPM_SPIN_OFF = 500.0
RPM_RINSE = 800.0
RPM_DRY = 3000.0
UNBAL_GRADE = 6.3             # ISO 21940-11 G6.3 for the chuck + shaft (mm/s)
MU_PP_SI = 0.25               # PP on Si backside (ASSUMPTION; CTS used 0.2 for PEEK)
VAC_SWITCH_KPA = 45.0         # SF-09 switch point (as CTS)
