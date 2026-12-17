"""ARM-RCK shared design parameters (mm, degrees, N, g unless noted). Imported by calcs/rck_calcs.py,
calcs/rck_arm_check.py, calcs/rck_layout.py and cad/rck_cad.py, so the CAD and the calculations use the same numbers.

Frames
  Fm   ARM-ATC tool-plate frame (atc_params.py): origin at interface T on the plate axis, +Z up (toward the master),
       +Y = pin-1 side = toward C on docking tools (ICD-04 4.7) and toward the hanging paddle on the fork.
  Fs   slot frame = Fm of the parked tool: origin at the slot's interface T (deck z 200), rotated by the slot yaw
       about deck Z. Fm +X points along deck yaw, Fm +Y along yaw + 90 (atc_arm_check.R_T, checked numerically).
  D    deck frame of the ARM-INT model: bench x, y; z above the deck top (bench z 186.18).
The CAD export ARM-RCK.step is in D (origin at the deck-frame origin), so its placement is (0, 0, 186.18).

Every value is a design choice of this unit unless a source is given.
"""
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[5]
sys.path.insert(0, str(REPO / "stations/arm-station/units/tool-changer/02-design/calcs"))
sys.path.insert(0, str(REPO / "stations/arm-station/units/wafer-end-effector/02-design/calcs"))
import atc_params as ATC  # noqa: E402
import wee_params as WEE  # noqa: E402

DECK_Z = 186.18             # bench z of the deck top (placements.yaml bench.deck_top_z)
Z_T = 200.0                 # interface T of a parked tool above the deck (ICD-01 1.3, ARM-RCK-R04)
# Plate-top height per collar class (design Q1). At z 200 a docking tool (body z 150-195) sits inside the swept volume
# of the arm's paths to WIO, CUR and the feeders wherever the arm can reach it (rck_layout.py S: best +7 mm, median
# -10 mm). With the plate at z 120 the docking tool and its cradle stay under the 120 mm that ARM-INT allocated to the
# rack (ICD-01 1.3/1.5) and clear the swept paths. The fork keeps z 200: its paddle hangs 169 mm under the plate.
Z_T_CLS = {"D": 120.0, "F": 200.0}

# ---------------------------------------------------------------- tool side: rack collar standard (R05)
# Class F = the fork as built by ARM-WEE (PR #61): 3 radial vees r 40 at 40/140/230 deg under 12 mm tabs.
# Class D = the docking tools (scribe, probe, dispense, nozzle, spare): same tab, vee and height, but the vees at
#           15/165/270 deg so every vee, tab, ball post and the yoke stay at Fm y <= 16.5, outside the ICD-02 80 x 80
#           body envelope (Fm y >= 20). The 270 deg tab runs on to r 56 and carries the magnet target.
VEE_R = WEE.VEE_R                       # 40.0
# 90 deg radial vees, 2.0 deep (4.0 wide) for both classes: the ball lands in the vee mouth for a 2.0 mm offset across
# the vee, which gives DR-03's +-1.5 mm toward the hanging side (Fm +Y), where no lead-in post may stand (calcs G).
# The tab keeps 1.3 mm above the apex (calcs E). ARM-WEE built its vees 1.2 deep (wee_params VEE_DEPTH): capture 1.20 mm,
# below DR-03; this design asks ARM-WEE to cut them 2.0 deep with the 1.5 mm tab-side chamfers (design Q4).
VEE_DEPTH_AS_BUILT_F = WEE.VEE_DEPTH    # 2.0 since MCORE-203 (was 1.2)
VEE_DEPTH = {"F": 2.0, "D": 2.0}
COLLAR_Z = WEE.COLLAR_Z                 # (-7.5, -10.8): tab top / underside in Fm
TAB_W = WEE.TAB_W                       # 12
TAB_R = (34.0, 46.0)                    # radial extent of a tab (ARM-WEE COLLAR_R 46)
VEE_ANG = {"F": WEE.VEE_ANG, "D": (15.0, 165.0, 270.0)}
MAG_TAB = {"F": None, "D": 270.0}       # tab that carries the steel target (docking tools only)
TARGET_R, TARGET_D, TARGET_T = 51.0, 10.0, 2.0   # zinc-plated low-carbon steel disc, flush in the tab underside
TAB_R_MAG = 56.5                        # the target tab runs on to r 56.5 (target edge + 0.5)

# ---------------------------------------------------------------- docking tool reference envelope (R12; parameters)
# ICD-02 2.3 / 2.10 / ICD-04 4.7 and the coordinator note of 2026-12-14 (PRS-DCK side slide-in keeps the plate 60 mm
# from C and the 80 x 80 envelope; the scribe arm still reaches the optical axis, 120 mm from the plate axis).
PLATE_TO_C = 60.0                       # Fm +Y
BODY_HALF = 40.0                        # 80 x 80 around C
BODY_Z = (-5.0, -50.0)                  # plate underside region down to the wafer + 1 (H_w + 49.5 - 48.5)
ARM_HALF, ARM_Y1, ARM_Z = 9.0, 126.0, (-20.0, -50.0)   # working arm to the optical axis (120) + 6
M_DOCK_TOOL = 250.0                     # g, ICD-02 2.3 cap (incl. ATC-TP and the 60 mm bracket)
CG_DOCK_Y = (45.0, 65.0)                # Fm y range of a docking tool's centre of mass (R08: up to 65)
CG_DOCK_Z = -30.0                       # Fm z (body middle); only the bump case uses it
M_FORK = 159.0                          # g with its plate (ARM-WEE design 1)
CG_FORK = (-10.1, 10.5, -36.7)          # Fm: x, y ARM-WEE calcs N; z volume-weighted centroid of export/ARM-WEE.step (Fm = rack pose)

# ---------------------------------------------------------------- cradle (rack side)
BALL_D = {"F": 4.0, "D": 4.0}           # PEEK balls (COTS; UNVERIFIED part, OI-1): Ø4 in the 2.0 mm vee, contact 1.41 from
                                        # the axis (a 1.2 mm vee would take at most Ø3.4)
BALL_R = {c: d / 2 for c, d in BALL_D.items()}
# 90 deg vee: the ball touches both flanks at 45 deg; ball centre below the vee apex by r / sin 45
VEE_APEX_Z = {c: COLLAR_Z[1] + d for c, d in VEE_DEPTH.items()}               # F -9.6, D -8.8
BALL_Z = {c: z - BALL_R[c] / math.sin(math.radians(45)) for c, z in VEE_APEX_Z.items()}   # F -11.72, D -11.63
BALL_CONTACT_HALF = {c: r * math.cos(math.radians(45)) for c, r in BALL_R.items()}      # F 1.06, D 1.41
BALL_HOLE_D = {c: d - 0.10 for c, d in BALL_D.items()}   # ball pressed in a reamed hole, 0.10 interference
PED_TOP = {c: z - math.sqrt(BALL_R[c] ** 2 - (BALL_HOLE_D[c] / 2) ** 2) for c, z in BALL_Z.items()}  # F -12.10, D -12.07
# yoke: SendCutSend 6061 1/4 in laser blank (profile, column hole) finished on the Carvera (one setup each side:
# ball holes reamed, post holes reamed 4 H7, magnet and sensor pockets, 1.5 mm reliefs under the tabs, column socket).
# Its top face IS the ball seat plane: the ball is pressed into a reamed Ø2.90 hole in the top face.
YOKE_T = 6.35
YOKE_TOP = PED_TOP                      # per class: F -12.10, D -11.30 (no separate pedestal)
RELIEF = 1.5                            # relief pocket under each tab (except at the ball and the magnet)
# yoke bore / outer radius per class. F: the fork strut root corner (-22, -22) reaches r 31.1 under the collar, so the
# class F base bore is r 33 (exact BRep check on the seated fork, PM review 2026-12-15: 1.1 mm3 overlap at r 31).
YOKE_R = {"D": (31.0, 54.0), "F": (33.0, 54.0)}
# class F bore contour: the fork is lifted straight up out of the rack, so RCK-M02 stays outside the fork's plan-view
# shadow below the yoke top (blade root behind the neck: r 33.2 ... 41.7 at 140 ... 222 deg) + YOKE_F_GAP radial.
# rck_fork_shadow.py (from the ARM-WEE export STEP) -> rck_fork_shadow.json: bore r per 1 deg, Fm angle 0 ... 359.
# class D: the lobes at 15 / 165 deg reached Fm y 22.5, inside the ICD-02 body envelope (80 x 80 around C, from y 20):
# the yoke is trimmed to y <= YOKE_D_YMAX (exact BRep lift check, rck_lift_check.py)
YOKE_D_YMAX = PLATE_TO_C - BODY_HALF - 1.5   # 18.5
YOKE_F_GAP = 1.5                        # plan-view gap; 2.0 would leave 1.0 mm of wall at the 230 deg ball hole
_SHADOW = Path(__file__).resolve().parent / "rck_fork_shadow.json"
YOKE_F_BORE = json.loads(_SHADOW.read_text())["bore_r_mm"] if _SHADOW.exists() else [YOKE_R["F"][0]] * 360


def yoke_bore(cls, ang):
    """yoke bore radius (mm) at Fm angle ang (deg)."""
    if cls == "D":
        return YOKE_R["D"][0]
    a = ang % 360
    i = int(math.floor(a))
    f = a - i
    return YOKE_F_BORE[i] * (1 - f) + YOKE_F_BORE[(i + 1) % 360] * f
PED_D = 7.0                             # land left around each ball inside the relief
POST_D, POST_TOP = 4.0, -6.0            # ISO 8734 Ø4 m6 x 12 hardened dowel pressed in a reamed 4 H7 hole
POST_GAP = 0.5                          # post surface to tab side when the tool is seated (no contact)
TAB_CHAMFER = 1.5                       # 45 deg chamfer on the tab side edges (tool side): the lead-in funnel
POST_CHAMFER = TAB_CHAMFER              # used by the capture calc (funnel width = gap + chamfer)
POST_R = 42.0                           # radial position of the posts
POST_OFF = TAB_W / 2 + POST_GAP + POST_D / 2        # 8.5 tangential offset from the tab axis
# posts: both sides of the "back" vee (230 F / 270 D) and the outer side of the two others (never the body side)
# class F 230 deg tab: only the +1 post; the -1 post (218.6 deg, r 42.9) is inside the fork shadow (rck_fork_shadow)
# class D 270 deg tab: only the -1 post; the +1 side carries the sensor pocket (SENSOR_TAN)
POST_SIDES = {"F": {40.0: (-1,), 140.0: (1,), 230.0: (1,)}, "D": {15.0: (-1,), 165.0: (1,), 270.0: (-1,)}}
# magnet (class D): N52 disc under the target, pull face POLE_GAP below the tab underside
MAG_D, MAG_T, MAG_BR = 10.0, 4.0, 1.45  # N52 Ø10 x 4 axially magnetised (Br 1.42-1.48 T, K&J / first4magnets class)
POLE_GAP = 0.5                          # = D tab underside to the yoke top; set by shims under the magnet
# presence sensor: reflective opto under a flat land beside the vee of the back tab
SENSOR = "ITR8307 (Everlight) reflective, 3.4 x 2.7 x 1.5; comparator on RCK-J01"
SENSOR_GAP = 1.5                        # sensor face to the tab underside when seated
SENSOR_ANG = {"D": 270.0, "F": 40.0}    # sensor tab: D the magnet tab; F the 40 deg tab (the 230 deg tab land is in the
#                                         fork lift shadow, rck_fork_shadow.py)
# sensor PCBA (RCK-J01) 7.6 (tangential) x 10.0 (radial), pocket 8.0 x 10.4: centre r 39.8, tangential +6.5, so the
# pocket clears the Ø2.90 ball hole by 1.05 mm (tangential 2.5 vs 1.45; it used to cut 54 % of the 1 mm wall ring) and
# the class D magnet pocket by 1.45 mm; the ITR8307 sits 2.5 mm off the PCB centre, at tangential +4.0: the tab land
# between the vee edge (2.0) and the tab side (6.0).
SENSOR_R, SENSOR_TAN, SENSOR_EMIT = 39.8, 6.5, -2.5
SENSOR_PCB = (10.0, 7.6)                # radial, tangential
SENSOR_POCKET = (10.4, 8.0)
# column (one per slot) to the base plate: bought 3/4 in x 1/16 in 6061 square tube, saw-cut and faced, on an M6 A2
# tie-rod screwed into the hand-tapped base plate, nut + washer on the yoke top. The tube end sits in a 3 mm square
# socket milled in the yoke underside (anti-rotation); at the base the rod preload holds it by friction. No machining across the tube ends,
# which the Carvera cannot reach on a 171 mm part (130 mm Z).
COL_ANG = {"F": 300.0, "D": 220.0}      # behind the tool (away from Fm +Y), clear of the magnet, sensor and lead-in posts
COL_R = 44.0
COL_W = COL_D = 19.05                   # 3/4 in square tube
COL_WALL = 1.65                         # 0.065 in wall
COL_SOCKET = 3.0                        # socket depth in the yoke underside
ROD = "M6 A2-70 threaded rod into the tapped base plate, nut + washer on the yoke (DR-09)"
BASE_T = 6.35                           # SendCutSend 6061 1/4 in
PAD_H = 1.0                             # ICD-01 1.4 type P pads 1.0 proud
BASE_TOP = PAD_H + BASE_T               # 7.35 above the deck

# ---------------------------------------------------------------- slots (R04 as proposed by this design, Q2)
# name, tool, class, (x, y) plate centre in the deck, yaw (deg). Filled by calcs/rck_layout.py (search) and frozen here
# once the arm check passes. The ICD-01 1.3 list is kept in SLOTS_ICD for the comparison.
SLOTS_ICD = {1: (195, 305), 2: (275, 305), 3: (355, 305), 4: (355, 225), 5: (275, 225), 6: (325, 395)}
SLOTS = {                               # rck_layout.py + ADR-0023 (slot 3) + MCORE-257 (slots 3, 4, 5)
    1: ("scribe", "D", (170.0, 280.0), -135.0),
    2: ("probe", "D", (290.0, 310.0), -90.0),
    3: ("dispense", "D", (435.0, 675.0), -120.0),    # MCORE-257: shifted -50 x from (485, 675) to clear Right WET-BNC entry
    4: ("nozzle", "D", (170.0, 385.0), -45.0),       # MCORE-257: z=120 in vacated Left-Middle CUR zone (clears Top-Left PRS & WIO)
    5: ("fork", "F", (650.0, 450.0), 180.0),         # MCORE-257: z=200 in Right-Middle corridor (16.9 deg margin, 24.0 mm to CTS)
}
# Owner decision 2026-12-14: 5 tools, no spare (ARM-RCK-R01). The fork moves from the ARM-WEE slot 5 pose (275, 225),
# whose bay takes the space of two docking cradles, to the open corridor behind the arm (design Q2b).
SLOT_FORK_ARM_WEE = ("fork", "F", (275.0, 225.0), 90.0)
# accessory block (R02, R18): searched like the slots (>= 10 mm to the rack, >= 20 to stations and swept paths)
ACC = {"xy": (575.0, 735.0), "yaw": 0.0, "top": 140.0}   # on plate C with slot 3; layout E (ADR-0023): was (450, 260)
# Layout E (ADR-0023, owner item 25, 2026-12-16; study 00-program/layout/cts-spn-study.md, MCORE-247; placement PR MCORE-38):
# base plate C (slot 3 + the accessory block) is re-fixed on the deck grid +125 x, +475 y in the vacated CTS-SPN zone.
# Same parts: the plate, its foot plates and its 3-2-1 holes are built at the position they were designed and checked at
# (PRE_E, where the slot search and the 20 mm station clearance ran, rck_layout.py) and translated by the grid multiple,
# so every hole stays on a deck grid hole. Slot 3 must be re-taught (grid_holes: the pin sets X/Y only).
PLATE_C_MOVE = (0.0, 0.0)
PLATE_MOVES = {}
PRE_E = {}

# ---------------------------------------------------------------- rules (R11, R12, R13)
CLR_TOOL_TOOL = 5.0       # carried tool + master to another slot's parked tool envelope or cradle on the vertical pick path
                          # (R11; design Q2c: ARM-INT leaves the tool-to-own-station clearance to the ICDs; arm links keep 10)
CLR_PARKED = 5.0          # parked tool envelope to parked tool envelope / cradle (R12): static, ICD-02 80 x 80 allowances,
                          # the real tools are smaller (scribe rev B: 56 x 56 plate + 20 mm lower body)
CLR_OTHER = 20.0          # to other stations (ARM-INT)
ARM_BASE = (480.0, 400.0, 100.0)   # keep-out circle (ICD-01 1.5)
WALL_IN = 30.0            # station hardware >= 30 mm inside the inner faces (x 30 / 970, y 30 / 820)
HOT_MIN = 43.0            # R13

# ---------------------------------------------------------------- materials and loads
G = 9.81
RHO_AL = 2.70e-3          # g/mm3 6061
E_AL, NU_AL, SY_AL = 68.9e3, 0.33, 276.0      # MPa (6061-T6, ASM)
E_PEEK, NU_PEEK, SY_PEEK = 3.6e3, 0.40, 118.0  # MPa (Victrex 450G: tensile modulus 3.6-4.0 GPa, compr. yield 118)
B601_PAYLOAD_N = 1.5 * G  # 14.7 N (ARM-INT, vendor README)
ATC_CLAMP_MIN = 110.0     # N (ARM-ATC calcs B)
BUMP_G = 0.5              # R08
