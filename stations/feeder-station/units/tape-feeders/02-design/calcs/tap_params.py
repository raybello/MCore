"""FDR-TAP 6-lane modular SMD tape feeder bank: shared design parameters (mm, deg, N, g unless noted).

Imported by calcs/tap_calcs.py and cad/tap_cad.py so calculations and CAD share one source of truth.

Frames:
  Fu  Local export frame (ADR-0018):
      origin at rail centre on the deck top surface: bench [785.0, 105.0, 186.18], rotation [0, 0, 0].
      +X right (along the 6-lane rail), +Y back (tape feed direction, front door -> pick pocket), +Z up.
  D   Deck frame (ICD-01 1.1): origin front-left corner of deck top (bench z = 186.18).
      Transform Fu -> D: x_D = x_Fu + 785.0, y_D = y_Fu + 105.0, z_D = z_Fu.
"""
import math

# ---------------------------------------------------------------- placement & rail envelope
DECK_TOP_Z_BENCH = 186.18          # bench z of deck top (FRM-BAS, placements.yaml)
ORIGIN_D = (785.0, 105.0)          # Fu origin (x, y) in deck frame D (mm)

RAIL_L = 280.0                     # X length (mm): deck x = 645.0 .. 925.0 (<= 300 mm Carvera Air X!)
RAIL_W = 90.0                      # Y depth  (mm): deck y =  60.0 .. 150.0 (<= 200 mm Carvera Air Y!)
RAIL_T = 10.0                      # Z thickness (mm) incl. 1.0 mm proud Type P contact pads (z = 0..10)
RAIL_PAD_H = 1.0                   # ICD-01 1.4 3x coplanar Z contact pads 1.0 mm proud
RAIL_PAD_D = 16.0                  # >= Ø12 mm contact pads

# ICD-01 Type P deck grid holes: G(i, j) = (12.5 + 25*i, 12.5 + 25*j)
L1_D = (662.5, 112.5)              # G(26, 4) Ø8 H7 locating hole
L2_D = (912.5, 112.5)              # G(36, 4) Ø8 H7 locating slot (long axis along X)
CLAMP_HOLES_D = [
    (662.5, 87.5),                 # G(26, 3) M6 SHCS
    (912.5, 87.5),                 # G(36, 3) M6 SHCS
    (662.5, 137.5),                # G(26, 5) M6 SHCS
    (912.5, 137.5),                # G(36, 5) M6 SHCS
]
PAD_CENTRES_FU = [(-110.0, -25.0), (110.0, -25.0), (0.0, 30.0)]  # 3-point coplanar Z pads in Fu

# ---------------------------------------------------------------- 6 modular feeder lanes
N_LANES = 6
LANE_PITCH_X = 42.0                # mm uniform bay pitch (16 mm finger gap for 8 mm, 12 mm for 12 mm)
LANE_X_FU = [(-2.5 + i) * LANE_PITCH_X for i in range(N_LANES)]  # -105, -63, -21, +21, +63, +105 mm
LANE_X_D = [ORIGIN_D[0] + x for x in LANE_X_FU]                  # 680, 722, 764, 806, 848, 890 mm

# Rev-1 baseline configuration (FDR-TAP-R01): lanes 1-4 = 8 mm tape, lanes 5-6 = 12 mm (SOIC-8) tape
# Any bay accepts either an 8 mm or 12 mm cartridge (identical rail dowel + latch + pogo interface).
LANE_TAPE_W = [8.0, 8.0, 8.0, 8.0, 12.0, 12.0]     # mm EIA-481 carrier tape width
LANE_BODY_W = [26.0, 26.0, 26.0, 26.0, 30.0, 30.0] # mm outer modular housing width
LANE_PITCH_MM = [2.0, 2.0, 4.0, 4.0, 8.0, 8.0]     # mm nominal component pocket pitch
LANE_LABELS = [
    "L1: 8mm 0402 (2mm)",
    "L2: 8mm 0402 (2mm)",
    "L3: 8mm 0603 (4mm)",
    "L4: 8mm SOT-23 (4mm)",
    "L5: 12mm SOIC-8 (8mm)",
    "L6: 12mm SOIC-8 (8mm)",
]

# Feeder cartridge geometry (in Fu, relative to lane x_c)
CARTRIDGE_Y0_FU = -44.0            # deck y = 61.0 (front tape entry lip)
CARTRIDGE_Y1_FU = 44.0             # deck y = 149.0 (rear waste chute / cam latch)
CARTRIDGE_Z0_FU = RAIL_T           # 10.0 mm (seats on rail top datum)
CARTRIDGE_Z_PICK = 82.0            # mm above deck top (pick pocket datum plane; bench z = 268.18)
CARTRIDGE_Z_TOP = 98.0             # mm above deck top (peel guide / take-up top; bench z = 284.18 <= 150 mm)
PICK_Y_FU = 17.0                   # deck y = 122.0 mm (open pick pocket centre, near rear of cartridge)
PICK_Y_D = ORIGIN_D[1] + PICK_Y_FU # 122.0 mm

# Kinematic cartridge-to-rail interface (2 x Ø4 H7/g6 dowels + rear cam latch + 6-pin pogo)
BAY_DOWEL_D = 4.0                  # mm hardened steel dowel pins pressed in TAP-RAIL
BAY_DOWEL_Y_FU = (-28.0, 28.0)     # 56 mm dowel span per bay

# ---------------------------------------------------------------- EIA-481 sprocket drive & motor
SPROCKET_TEETH = 16                # 16 teeth x 4.00 mm EIA-481 sprocket hole pitch = 64.00 mm/rev
SPROCKET_HOLE_PITCH = 4.00         # mm EIA-481 standard
SPROCKET_CIRC = SPROCKET_TEETH * SPROCKET_HOLE_PITCH  # 64.00 mm
SPROCKET_PITCH_D = SPROCKET_CIRC / math.pi            # 20.3718 mm
SPROCKET_PITCH_R = SPROCKET_PITCH_D / 2.0             # 10.1859 mm
SPROCKET_PIN_D = 1.40              # mm tapered pin engaging Ø1.50 (+0.10/-0.00) EIA-481 hole
SPROCKET_SLOTS = 32                # 32-slot optical index ring on sprocket -> 2.00 mm per slot (0402!)

# N20 12 V DC micro metal gear motor (1:298 ratio, Pololu / generic metal-gear N20 class)
MOTOR_V = 12.0                     # V DC SELV (DR-10)
MOTOR_GEAR_RATIO = 298.0
MOTOR_NOLOAD_RPM = 60.0            # rpm at 12 V (64.0 mm/s linear tape speed)
MOTOR_RATED_TORQUE_NM = 0.150      # N*m continuous rated torque (150 mN*m)
MOTOR_STALL_TORQUE_NM = 0.450      # N*m stall torque (450 mN*m)
MOTOR_I_NOLOAD_A = 0.040           # A
MOTOR_I_RUN_A = 0.120              # A under worst-case peel load
MOTOR_I_STALL_A = 0.450            # A
MOTOR_MASS_G = 10.5                # g per N20 gear motor

# Cover-tape peel & tape drag forces (EIA-481: 0.10-0.70 N spec, 1.0 N worst-case aged tape)
F_PEEL_SPEC_MAX_N = 0.70           # N EIA-481 upper spec
F_PEEL_WORST_N = 1.00              # N aged/sticky tape worst case
F_GUIDE_DRAG_N = 0.35              # N carrier-tape channel friction
F_CLUTCH_N = 0.45                  # N felt slip-clutch take-up tension reflected to sprocket
PEEL_TENSION_FACTOR = 1.5          # 180-deg peel geometry + peel-blade friction multiplier

# ---------------------------------------------------------------- Neighbouring station / enclosure envelopes (deck frame D)
ENC_X_MAX = 970.0                  # FRM-ENC right inner face (ICD-10 10.1)
ENC_Y_MIN = 30.0                   # FRM-ENC front door inner face (ICD-10 10.1)
CTS_SPN_MAX_X = 605.0              # Layout-E CTS-SPN max X (placements.yaml, ADR-0023)
FDR_TRY_MIN_Y = 165.0              # FDR-TRY min Y (placements.yaml)
FDR_UPC_MIN_Y = 180.0              # FDR-UPC min Y (placements.yaml)
FDR_ZONE_X = (620.0, 1000.0)       # ICD-01 1.3
FDR_ZONE_Y = (0.0, 300.0)          # ICD-01 1.3
FDR_ZONE_Z_MAX = 150.0             # ICD-01 1.3 max height above deck
WALL_CLR_MIN = 30.0                # ICD-01 1.5 station-to-enclosure-wall rule

# ---------------------------------------------------------------- Electrical & RS-485 bus (ICD-06 6.6 / ELC-IOB M-J14)
RS485_BAUD = 115200
RS485_BITS_PER_BYTE = 10           # 8N1
RS485_REQ_BYTES = 8                # Modbus RTU read/write single register
RS485_RESP_BYTES = 8               # Modbus RTU reply
RS485_TURNAROUND_MS = 1.5          # STM32G030 slave turnaround time
IOB_TIMEOUT_MS = 20.0              # FW-IO device.h feeder_timeout_ms
PCB_IDLE_MA = 15.0                 # mA per lane @ 12 V (STM32G030 + THVD1450 + TCST2103 IR LED)
BUS_PTC_A = 2.0                    # A resettable PTC fuse on TAP-BUS 12 V input
