"""FRM-ENC design parameters: the single source of every dimension used by the CAD (cad/enc_cad.py), the calcs
(calcs/enc_calcs.py) and the arm check (calcs/enc_arm_check.py).

Bench frame (plan.md 3.1, ADR-0018): origin front-left on the bench top, X right, Y back, Z up, millimetres.
Every number is cited (document, datasheet, calc) or marked ASSUMPTION / ALLOCATION / UNVERIFIED.
"""

# ------------------------------------------------------------------ frame interface (ICD-10, FRM-BAS)
DECK_Z = 186.18            # deck top, placements.yaml bench.deck_top_z (FRM-BAS layout.py)
FEET_UP = 10.0             # FRM-BAS C2: deck top 196.2 with the feet fully up
FOOT_X, FOOT_Y = 1000.0, 850.0   # SYS-001 footprint
BAND = 40.0                # FRM-BAS-R13 perimeter band
BAND_HOLE_INSET = 20.0     # FRM-BAS-R13: 38 x Ø6.6 at 20 mm inset over the 4040 top slot
N_BAND_BOLTS = 38          # FRM-BAS design R13
SYS_HEIGHT = 1100.0        # SYS-001: <= 1100 above the bench
DECK_UNDERSIDE_GRID = 139.8 + 40.0   # FRM-BAS C2: grid underside 139.8, 4040 rail top = deck underside 179.8

# ------------------------------------------------------------------ cage (2020, B-type slot 6)
P = 20.0                   # 2020 profile
TUBE_KG_M = 0.30           # door frames: 6063 square tube 20 x 20 x 1.5 (area 111 mm2 x 2.70 g/cm3 = 0.30 kg/m)
PROFILE_KG_M = 0.50        # PGM-BOM allowances.md A9 (Misumi HFS5-2020 class); UNVERIFIED for the chosen slot-6 profile
RAIL_C = BAND_HOLE_INSET   # rail centre line on the band-hole line: rails occupy 10...30 from each deck edge
C0, C1 = RAIL_C - P / 2, RAIL_C + P / 2          # 10, 30
X_IN0, X_IN1 = C1, FOOT_X - C1                   # inner faces x 30 / 970
Y_IN0, Y_IN1 = C1, FOOT_Y - C1                   # inner faces y 30 / 820
GASKET = 3.0               # EPDM/closed-cell foam under the bottom rails, compressed (ICD-10 §10.2: <= 3 mm)
Z_BOT0 = DECK_Z + GASKET                         # bottom rail underside
Z_BOT1 = Z_BOT0 + P
Z_ROOF = 980.0             # top-rail top = roof panel underside (roof inner face over the field)
Z_TOP0 = Z_ROOF - P        # top-rail underside (960): roof inner face near the walls
# vertical posts (x0, y0) of each 20 x 20 post, bench frame
POSTS = {
    "post_FL": (C0, C0), "post_FR": (FOOT_X - C1, C0), "post_BL": (C0, FOOT_Y - C1), "post_BR": (FOOT_X - C1, FOOT_Y - C1),
    "post_F_mid": (490.0, C0),                 # front centre post (door split x 500)
    "post_B_mid": (630.0, FOOT_Y - C1),        # back: solid lower panel x 4-640 behind CTS/WET (R12)
    "post_L_wet_f": (C0, 532.0),               # wet door jambs (collar y 552-808, WET-EXH design 2)
    "post_L_wet_b": (C0, 808.0),
}
# horizontal intermediate rails (name: axis, fixed coords, span, z0)
WET_RAIL_LOW_Z = DECK_Z + 145.0                # between the fixed lower wet panel and the wet door
WET_RAIL_TOP_Z = DECK_Z + 400.0                # above the collar aperture (sub-enclosure roof deck + 400)
BACK_RAIL_Z = DECK_Z + 300.0                   # top of the solid lower back panel

# ------------------------------------------------------------------ panels
T_TWIN = 6.0               # two-wall PC, ADR-0017 / FRM-ENC-R01
TWIN_KG_M2 = 1.3           # Covestro Makrolon multi UV 2/6-6 data sheet: 1.3 kg/m2 (mass_reduction_study M-1)
T_SOLID = 4.5              # SendCutSend polycarbonate 0.177 in, nearest stock >= 4 mm (R01 note); UNVERIFIED stock list
PC_DENSITY = 1200.0        # kg/m3, polycarbonate (Covestro Makrolon data, 1.20 g/cm3)
HDPE_DENSITY = 950.0       # kg/m3
AL_DENSITY = 2680.0        # kg/m3, 5052-H32 (ASM MatWeb)
PANEL_OUT = 4.0            # side/back/roof panel outer faces at 4 mm inside the footprint (x 4, 996; y 846)
FRONT_OUT = 5.5            # door PC outer face at y 5.5 (hinge leaves y 0.5-5.5 stay inside the footprint)
ROOF_T = T_TWIN            # roof panel z 980-986

# doors (front), each a 2020 frame inside the opening + 4.5 mm PC on the outside overlapping the cage by 10 mm
DOOR_SPLIT_X = 500.0
DOOR_Z0, DOOR_Z1 = Z_BOT1, Z_TOP0              # opening between bottom rail and header
DOOR_GAP = 2.0
DOOR_OPEN_DEG = 105.0      # swing used for the GIF and the declared swept area (R07)
HINGE_AXIS = {"L": (C0, 4.0), "R": (FOOT_X - C0, 4.0)}   # pin axis on the post outer edge, knuckle Ø8 stays at y >= 0 (door GIF: 0 collisions)

# wet side (x = 0): fixed lower panel, door with the make-up grille, sealing frame at x = 40
WET_Y0, WET_Y1 = 552.0, 808.0                  # collar outer extent (WET-EXH design 2)
COLLAR_AP = dict(y0=572.0, y1=788.0, z0=20.0, z1=380.0)   # collar aperture, deck-relative (WET-EXH design 2)
SEAL_FACE_X = 40.0         # WET-EXH Q4 / R16
SEAL_T = 9.53              # HDPE 3/8 in (SendCutSend), x 30.47-40
GRILLE = dict(y0=580.0, y1=780.0, z0=200.0, z1=380.0)     # WET-EXH design 2 / exh_params GRILLE (deck-relative)
SPIGOT = dict(y=730.0, z=85.0, d=112.0)                   # Ø112 hole for the Ø110 spigot (deck-relative z)
BULKHEADS = [dict(y=600.0, z=40.0, d=22.0), dict(y=630.0, z=40.0, d=22.0)]   # WET-EXH-R17
WET_DOOR = dict(y0=WET_Y0 - 10.0, y1=WET_Y1 + 10.0, z0=145.0 + 10.0, z1=400.0 + 10.0)   # deck-relative, PC overlaps rails
BACK_SOLID_X1 = 640.0      # solid 4.5 mm lower back panel x 4-640, deck to deck + 310 (behind WET and CTS, R12)

# ------------------------------------------------------------------ FFU (R03), roof opening framed by cross rails
FFU_C = (790.0, 575.0)     # over the PRS (supply air reaches the PRS first; hotplate downstream, risk R16)
FILTER = dict(w=305.0, d=305.0, h=69.0)        # H13 mini-pleat panel 305 x 305 x 69 (Interfilter / Ulpatek catalogues)
FILTER_Z0 = Z_TOP0         # filter underside flush with the rail underside (z 960)
PLENUM = dict(w=325.0, d=325.0, h=50.0, t=1.0)   # 5052 1 mm bent box, SendCutSend
FAN_N, FAN_SIZE, FAN_DEPTH = 2, 120.0, 38.0      # 2 x 120 x 38 mm 24 V PWM axial fans (part TBD, ALLOWANCE)
GUARD_H = 3.0              # wire guard + G4 pre-filter pad on the plenum top
FFU_KG = dict(filter=1.20, plenum=0.70, fans=0.60, guard_prefilter=0.15, gasket_wiring=0.15)   # ASSUMPTION: filter
#   alu frame 305x305x69 ~1.2 kg (vendor typical); plenum from CAD (calc M1); fans 0.3 kg each (San Ace 120x38 class)

# ------------------------------------------------------------------ CUR plume hood + relief vent (R08, R18)
HOOD = dict(x0=60.0, x1=220.0, y0=420.0, y1=550.0, t=1.0)   # 5052 1 mm ceiling canopy over the CUR plate (x 65-215,
#   y 383-533); footprint and height from enc_arm_check.py H (a full-housing duct at <= 600 hits the WIO/RCK paths)
HOOD_Z_BOTTOM_DECK = 640.0   # canopy skirt bottom above the deck (bench 826.2): set by the arm check (enc_arm_check.py H)
VENT_C = (140.0, 485.0)    # roof relief vent centre, inside the canopy over the plate
VENT_D = 100.0             # roof relief vent Ø100 with a gravity backdraft flap (calc A sizes the free area)
VENT_FLAP_OPEN_PA = 0.5    # ASSUMPTION: light PP flap starts to open at ~0.5 Pa (to verify in 05)

# ------------------------------------------------------------------ door switches (R02, R15)
GUARD_LOCK = dict(l=119.5, w=40.0, d=20.0)   # envelope for the Pilz PSENmlock mini body on the header inner face
#   (ALLOCATION; PSENmlock mini dimensions UNVERIFIED, the AZM40 alternative is 119.5 x 40 x 20)
AZM40 = GUARD_LOCK
SW_X = {"L": (365.0, 365.0 + 119.5), "R": (FOOT_X - 365.0 - 119.5, FOOT_X - 365.0)}
SW_Z = (Z_TOP0 - 40.0, Z_TOP0)

# ------------------------------------------------------------------ ELC-PWR parts mounted by FRM-ENC (ELC-PWR design, PR #54)
# wet-side e-stop box S2: ELC-PWR pwr_params.ES2 x 0-40, y 490-550, deck + 300...370; proposed here y 470-530 so it
# clears the wet-door jamb post (y 532-552) (question Q9); the left panel gets a notch for it
ES2 = dict(x0=0.0, x1=40.0, y0=470.0, y1=530.0, z0=300.0, z1=370.0)    # deck-relative z
# SF-13 detectors under the roof (ELC-PWR pwr_params.DET / DET2): B13 smoke Ø110 x 55 at (150, 330); B18 heat Ø85 x 45
# at (125, 465) sits inside the CUR canopy over the relief vent -> proposed (275, 485), 12.5 mm right of the canopy (Q10)
DETS = {"B13 smoke": dict(cx=150.0, cy=330.0, d=110.0, h=55.0), "B18 heat": dict(cx=275.0, cy=485.0, d=85.0, h=45.0)}

# ------------------------------------------------------------------ sensors and lights (R04, R05)
SENSORS = {   # name: (x, y, z bench, size) small boxes; TMP117 / SHT45 boards in printed clips
    "T1_PRS_left": (628.0, 640.0, DECK_Z + 110.0),     # on the PRS-MFR tray left edge (ALLOCATION: clip on PRS-MFR)
    "T2_PRS_right": (952.0, 640.0, DECK_Z + 110.0),    # tray right edge
    "T3_room_ref": (FFU_C[0] + 150.0, FFU_C[1], Z_ROOF + 20.0),   # FFU intake (room reference), outside
    "RH_T_cell": (500.0, 800.0, Z_TOP0 - 20.0),        # SHT45 on the back top rail, cell air
}
LED_W_PER_M = 4.8          # 24 V amber 590 nm strip (ASSUMPTION: common 2835 60 LED/m class)
LEDS = {"led_front": (X_IN0, X_IN1, Y_IN0, Y_IN0 + 12.0), "led_back": (X_IN0, X_IN1, Y_IN1 - 12.0, Y_IN1)}
LED_Z = (Z_TOP0 - 5.0, Z_TOP0)

# ------------------------------------------------------------------ under-deck skirt (R09)
SKIRT_T = T_TWIN
SKIRT_Z = (3.0, 139.8)     # bench z: under the 4040 perimeter rails (FRM-BAS C2 grid underside 139.8)
CAB_OPEN = dict(y0=564.0, y1=801.0, z0=2.0, z1=121.0)   # WET-EXH cabinet door (R16)
CAB_BRANCH = dict(y=780.0, z=100.0, d=52.0)
AIR_OPEN = dict(y0=680.0, y1=760.0, z0=40.0, z1=100.0)  # right skirt: air inlet + mains/data entries (ICD-07)
PSU_VENT = dict(x0=70.0, x1=230.0, z0=20.0, z1=60.0)    # front skirt intake louvre in front of the ELC-PWR placeholder

# ------------------------------------------------------------------ physics and allocations
RHO, CP = 1.20, 1005.0     # air at 20 C
CD = 0.61                  # sharp-edged opening (Idelchik), as WET-EXH
P_SET = 3.5                # Pa, cell set point (middle of R03 +2...5)
MASS_CAP = 26.0            # kg, R11 as changed by the PM decision Q1 (2026-12-14); was the 23.8 kg roll-up value
COST_ALLOC = (900.0, 1600.0)   # plan.md section 9 "Frame + enclosure" (shared with FRM-BAS)
