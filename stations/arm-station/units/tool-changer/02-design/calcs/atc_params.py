"""ARM-ATC shared design parameters (mm, degrees, N unless noted). Imported by calcs/atc_calcs.py,
calcs/atc_arm_check.py and cad/atc_cad.py, so the CAD and the calculations use the same numbers.

Local frame Fm (ADR-0018 "own frame" of this unit): origin on the changer axis in **interface T** (the plane where
the master's lapped bottom face meets the tool plate's three pads), +Z along the changer axis toward the arm flange,
+X = the flange x axis of the B601-DM (link6 x), +Y = Z x X. Pin 1 sits at +Y (90 deg). The flange face is at
z = L_ATC. A tool hangs below z = 0.

Every value is a design choice of this unit unless a source is given in the comment.
"""
import math

# ---------------------------------------------------------------- stack and envelope (R07, R10)
L_ATC = 35.0          # flange face -> interface T. ARM-INT allocation (arm_model.ATC = 0.035). atc_arm_check.py L:
                      # the PRS dock pose fails at 42 mm (approach jm), so 35 is the ceiling, not a target
R_MAX = 30.0          # master <= Ø60 over its bottom 40 mm (ARM-ATC-R07, ICD-02 2.9 rule 7, ICD-04 4.3)
DOCK_CORRIDOR_R = 32.0  # Ø64 column above Fz (0, -120) kept free of PRS parts up to H_w + 250 (ICD-02 2.10, ICD-08 8.7)

# ---------------------------------------------------------------- interface F: B601-DM flange (ARM-INT design 4.2)
FLANGE_D = 34.8       # vendor 02_FLANGE.step, UNVERIFIED until measured on the delivered arm
FLANGE_BOLT_PCD = 27.0
FLANGE_BOLT_N = 6     # 6 x M3 at 60 deg; the master uses all 6 (ARM-INT design 4.2)
FLANGE_SPIGOT_D = 14.0  # Ø14 through bore of the flange: the master's Ø14 g6 spigot locates in it
SPIGOT_H = 3.0

# ---------------------------------------------------------------- housing M01 (adapter + body in one part)
HOUS_Z = (11.0, L_ATC)      # z range in Fm (flange-face centre at L_ATC)
HOUS_SPLIT = 22.0           # Carvera rule (PM review 2026-12-14): the housing is two cups, M06 lower z 11..22 and M01
                            # upper z 22..33.3 + wedge boss, each pocket 9 mm deep <= 4 x 1/8 in (12.7 mm, plan 5.1)
HOUS_TOP_Z = 33.3           # flat top of M01 around the wedge boss (fittings, gland, joint screws sit here)
HOUS_TOP_T = 2.3            # top wall z 31..33.3 under the boss
HOUS_BOT_T = 2.0            # bottom wall (ring up-stop, base screws)
HOUS_WALL = 2.0
JOINT_ANG = (90.0, 250.0, 330.0)   # 3 x M2.5 from the top, M01 bosses into tapped M06 bosses at r 25.5
JOINT_R = 25.5
# Wedge (PM review Q7, 2026-12-14): the flange-mating face of M01 is tilted WEDGE_DEG from the master axis, so the
# master axis is vertical while the flange is tilted 5 deg. At the PRS dock this moves J4 off its limit: joint margin
# 14.5 deg on the whole couple / rock / 30 mm lift path (was 9.1 deg), atc_arm_check.py W. Boss Ø36, face centre at
# z = L_ATC, so the face runs z 33.5..36.5 across the Ø34.8 flange.
WEDGE_DEG = 5.0
WEDGE_BOSS_R = 18.0
CRANK_WIN_R = 9.0           # window around the crank in the bottom wall

# ---------------------------------------------------------------- base M02 (pins, pad face, ports, spring pins)
BASE_R = 24.0
BASE_Z = (0.0, 8.0)
FLANGE_SEAT_R = 28.0        # spring-seat flange r 24 -> 28 at z 0.5..2.0
FLANGE_SEAT_Z = (0.5, 2.0)
POST_R, POST_D = 21.0, 6.0  # 3 posts from the base top to the housing bottom wall, M3 from below
POST_ANG = (100.0, 220.0, 300.0)

# ---------------------------------------------------------------- locating pins and slots (R01, R02; ICD-04 4.3)
PIN_D = 4.0                 # ISO 8734 Ø4 m6 hardened dowel, ground; fit in the tool-plate slot is 4 H7 / pin h6
PIN_PCD = 40.0              # pins on Ø40 at 90 / 210 / 330 deg (ICD-04 4.3)
PIN_ANG = (90.0, 210.0, 330.0)
PIN_LEN = 10.0              # ISO 8734 4 x 10: 4.5 mm pressed in the base, 5.5 out
PIN_OUT = 5.5               # protrusion below interface T: plate 4.0 + cone 1.5
PIN_CONE = 1.5              # conical lead-in length (30 deg half angle): tip Ø 4 - 2*1.5*tan30 = 2.27
SLOT_W = 4.0                # 4 H7 radial slots in the tool plate, r 16 .. rim
SLOT_R0 = 16.0
H7 = (0.0, 0.012)           # ISO 286-2 4 mm H7: 0 / +12 um
H6 = (-0.008, 0.0)          # ISO 286-2 4 mm h6: -8 / 0 um

# ---------------------------------------------------------------- tool plate ATC-TP (one per tool, ICD-04 interface T)
TP_R = 25.0                 # plate disc Ø50
TP_T = 4.0                  # 6061-T6, 4 mm
PAD_D, PAD_H = 6.0, 0.30    # 3 lapped pads raised 0.30 mm (pad tops = interface T, z = 0)
PAD_R = 21.0
PAD_ANG = (30.0, 150.0, 270.0)  # between the slots; 270 = opposite slot 1, i.e. the side away from C on docking tools
TP_TOP = -PAD_H             # plate top surface z = -0.30
TP_BOT = TP_TOP - TP_T      # z = -4.30
LUG_R = (25.0, 28.0)        # 3 bayonet lugs on the plate rim
LUG_T = 2.5                 # lug z = TP_TOP - LUG_T .. TP_TOP
LUG_W = 24.0                # deg
LUG_ANG = (30.0, 150.0, 270.0)
TP_SCREW = (15.0, 15.0)     # 4 x M3 on a 30 mm square: tool bracket fixing (PRS-T1S pattern, t1s design 2)
TP_KEEPOUT_R = 24.5         # tool parts below the plate stay inside Ø49 down to z = -7.0 (latch inserts), ICD-04 change
TP_KEEPOUT_Z = -7.0

# ---------------------------------------------------------------- latch ring M03 + lug inserts M04 (R01, R05)
RING_R_OUT = 30.0
RING_R_IN_LOW = 28.4        # inner radius around the plate lugs and the spring
RING_R_SHOULDER = 25.0      # inner shoulder, the spring bears on its underside at z = SPRING_Z[1]
RING_Z = (-2.5, 11.0)       # ring body; up-stop on the housing bottom face (PTFE washer 0.25)
SPRING_Z = (2.0, 4.0)       # wave spring working height 2.0 between the base flange and the ring shoulder
INS_R = (25.5, 30.0)        # lug insert, 6061-T6 hard-anodised (Carvera rev 1; was 7075), 2 x M2 into the ring bottom face
INS_W = 28.0                # deg
INS_Z = (-5.8, -2.5)        # insert dwell top at z = -2.5 with the ring at its up-stop
RAMP_W = 12.0               # deg: leading 12 deg of each insert is the entry ramp
RAMP_RISE = 0.50            # ramp drops 0.50 below the dwell at the leading edge
DELTA = 0.30                # dwell top 0.30 above the plate-lug underside: ring pushed down 0.30 when locked
DELTA_TOL = 0.08            # height stack (insert, ring, base flange, plate lug), +-
CHAMFER_IN = 2.0            # 45 deg chamfer on the insert inner bottom edge: centres the plate rim (capture)
PHI_OPEN, PHI_LOCK = -15.0, 15.0   # ring angle (deg) OPEN / LOCKED; insert centre at 30 + (phi - PHI_LOCK)

# wave spring (Smalley crest-to-crest class, Ø56 OD / Ø50.5 ID, 17-7PH): UNVERIFIED part, spec below
SPRING_F0 = 105.0           # N at the up-stop (no tool): set by the spring choice and a 0.1 mm shim
SPRING_F0_TOL = 8.0         # N, +-
SPRING_K = 60.0             # N/mm around the working height

# ---------------------------------------------------------------- drive: worm gearmotor + crank (scotch yoke)
MOTOR_AXIS_R = 20.0         # gearmotor output shaft (vertical) at r 20, angle 0 deg in Fm
CRANK_E = 5.2               # crank radius: phi_max = asin(e / R) = 15.07 deg = dead centre at LOCKED
SLOT_TAB_R = (17.5, 27.2)   # radial slot in the ring tab (z 9..11); pin r 19.3 (dead centre) .. 25.2 (psi 0) + Ø3 pin
MOTOR_V = 5.0               # driven at 5 V from the ATC PCB H-bridge (6 V motor)
MOTOR_STALL_NM = 0.60       # N m at the gearbox output, 6 V (spec; UNVERIFIED for the chosen part, OI-1)
MOTOR_RPM = 30.0            # no-load output speed at 6 V (spec; UNVERIFIED)
MOTOR_I_STALL = 0.5         # A (spec; UNVERIFIED)

# ---------------------------------------------------------------- friction (UNVERIFIED, coupon test in 05)
MU_RAMP = 0.10              # hard-anodised 6061 insert on hard-anodised 6061 lug with PTFE dry film
MU_SPRING_END = 0.005       # needle thrust bearing (AXK 5070 class) between the spring and the ring shoulder
MU_PADS = 0.15              # dry 6061 hard-anodised pads on the master face (lateral load path)

# ---------------------------------------------------------------- electrical pass-through (R03, R04; ICD-02 2.4)
SPRING_PIN_N = 12
SPRING_PIN_F = 0.30         # N per pin at 0.7 mm working compression (ICD-02 2.4 spec)
SPRING_PIN_STRIP_XY = (0.0, -9.0)   # strip centre in Fm, long axis X, 2 x 6 at 2.54
SPRING_PIN_CYCLES = 100_000          # ICD-02 2.4 spec
ID_PULLUP = 10_000.0        # ohm, on the reader (ICD-02 2.7)
ID_CODES = {"scribe": 1_000, "probe": 2_200, "dispense": 4_700, "nozzle": 10_000, "fork": 22_000,
            "teach": 47_000}  # teach = ARM-INT-P05 teach pin tool (owner decision 2026-12-15, PR #71, ICD-02 2.7 code 6):
                              # the code freed when the spare tool was removed (MCORE-201); its pad PCB is the 6th ATC-J02
ID_RESERVED = {}              # no reserved code left (47 k was "unused, reserved" 2026-12-14 ... 2026-12-15)

# ---------------------------------------------------------------- pneumatic pass-through (ICD-04 4.5)
PORTS = {"U1": (-6.0, 6.0), "U2": (6.0, 6.0)}   # bottom-face positions in Fm
SEAL_F = 1.6                # N for both face seals (ICD-02 2.2 constant forces, same O-ring AS568-001)
PORT_BORE = 1.5

# ---------------------------------------------------------------- loads
G = 9.81
M_TOOL_MAX = 0.250          # kg, ICD-02 2.3 (incl. tool plate and 60 mm bracket)
M_PAYLOAD_R01 = 0.60        # kg, ARM-ATC-R01 / ARM-INT-R08 (tool + changer)
ACC_R01_G = 2.0
SF_R01 = 3.0
F_DOCK_STRAIGHT = 24.4      # N, ICD-02 2.2: straight lift at the dock (worst case)
F_DOCK_ROCKED = 22.9        # N, ICD-02 2.2: after the 3 deg rock (default release, 2.9 rule 6)
DOCK_OFFSET = 60.0          # mm, C is 60 mm from the plate centre (ICD-02 2.10)
ROCK_PIVOT_FROM_C = 10.0    # ball 2-3 line at rel y +10 (ICD-02 2.1), i.e. 70 mm from the plate centre
MASS_CAP_MASTER = 350.0     # g, ICD-04 4.3 (master + adapter)
CYCLES_REQ = 20_000         # ARM-ATC-R06


def insert_centre(phi):
    """Angle (deg, Fm) of the centre of lug insert 1 at ring angle phi."""
    return LUG_ANG[0] + (phi - PHI_LOCK)


def phi_of_psi(psi_deg):
    """Ring angle (deg) for crank angle psi (deg; psi = 0 points radially outward at the motor axis)."""
    p = math.radians(psi_deg)
    return math.degrees(math.atan2(CRANK_E * math.sin(p), MOTOR_AXIS_R + CRANK_E * math.cos(p)))
