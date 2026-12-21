"""WET-EXH design parameters: the single source for exh_calcs.py and cad/exh_cad.py.

Units: mm, m3/h, Pa, unless the name says otherwise. Bench frame of plan.md 3.1 (ADR-0018): origin front-left on the
bench top, X right, Y back, Z up. Deck top Z_DECK. "deck-relative" heights are above the deck top.
Every number carries its source. ALLOCATION = a value this design sets and another unit must accept (listed in
design.md section 11). UNVERIFIED = needs the named datasheet or measurement.
"""

# ------------------------------------------------------------------ frame and zone (plan.md 3.1, ICD-01 1.3; MCORE-257 top-right swap)
Z_DECK = 186.18                    # placements.yaml bench.deck_top_z (FRM-BAS layout.py)
WET_ZONE = (670.0, 1000.0, 550.0, 850.0)   # x0, x1, y0, y1 (MCORE-257: mirrored from 0..330 to 670..1000)
BAND = 40.0                        # FRM-BAS-R13 perimeter band reserved for the FRM-ENC cage

# ------------------------------------------------------------------ sub-enclosure (WET-EXH-R01, R07; MCORE-257)
T_WALL = 6.35                      # HDPE 1/4 in sheet (SendCutSend HDPE; FRM-BAS-P05 uses HDPE from the same route):
                                   # arm-side wall, front wall, collar, shutter (guides, gasket faces, handling)
T_THIN = 3.18                      # HDPE 1/8 in sheet: back wall, roof, plenum, cabinet (calc I: low pressure, mass cap)
X_COLLAR = 958.0                   # outer face of the right collar frame; seals on the FRM-ENC right sealing face at x = 960
                                   # (2 mm compressed EPDM gasket), placements.yaml envelope max x 958 (MCORE-257: was 42)
X_ARM_OUT = 715.0                  # arm-side wall outer face: x >= 715 (MCORE-257 mirror of <= 285, facing -X toward arm)
X_MECH_MIN = 696.0                 # shutter mechanism (guides, shutter, cylinder) within x 696-715 (MCORE-257 mirror of 285-304)
X_MECH_MAX = 715.0                 # kept for compatibility; mechanism spans X_MECH_MIN..X_ARM_OUT
Y_FRONT_OUT = 552.0                # front wall outer face (zone edge 550 + 2 mm)
Y_BACK_OUT = 808.0                 # back wall outer face (850 - band 40 - 2 mm; placements.yaml envelope max y 808)
H_SUB = 400.0                      # roof top, deck-relative: <= 400 (WET-EXH-R07)

# arm access opening in the arm-side wall (MCORE-257: WET hand-off wafer centre (805, 690, z 150), paddle
# heading 15 deg (mirrored from 169 deg; 30.2 deg joint margin))
HANDOFF = (805.0, 690.0, 150.0)    # MCORE-257 mirror of (195, 690, 150)
PADDLE_HEADING_DEG = 11.0          # MCORE-257: mirrored heading into top-right WET-BNC (3.8 mm shutter, 30.0 deg margin)
APPROACH_DZ = 25.0                 # WET-BNC design 3 / ICD-03 3.4: approach height 25 mm above hand-off
WAFER_D = 100.0                    # plan.md 1.3
OPEN_Y = (587.0, 737.0)            # 150 mm wide, centred on the paddle crossing y = 662 (calc B1)
OPEN_Z = (135.0, 235.0)            # 100 mm high, deck-relative (calc B1)

# shutter (pneumatic, outside the vapour space, on the -X cell side of the arm-side wall)
SHUTTER = dict(w=190.0, h=130.0, t=6.35, x0=712.0 - 6.35, y0=567.0, z_closed=120.0, travel=-120.0)
CYL_BORE = 10.0                    # mm, double-acting ISO 6432 class cylinder, stroke >= 120 (UNVERIFIED part, SMC CJ2 class)
CYL_STROKE = 125.0
P_SHUTTER_BAR = 2.0                # bar(g), own regulator (calc I3: pinch force)

# exhaust plenum on the right (+X) side, inside (low pickup: acetone vapour is 2.0x heavier than air)
PLENUM = dict(x0=890.0, x1=X_COLLAR - T_WALL, y0=565.0, y1=800.0, z0=10.0, z1=160.0)
SLOT = dict(y0=580.0, y1=780.0, z0=62.0, z1=87.0)          # slot in the plenum inner face (x = 890)
BOWL_PORT_D = 50.0                 # bowl exhaust port on the plenum inner face (ALLOCATION to WET-BNC)
BOWL_PORT_YZ = (690.0, 120.0)
SPIGOT_OD = 110.0                  # PP-HT drain pipe DN100, OD 110 (EN 1451 series; COTS), ID ~ 103.6
DUCT_ID = 0.1036                   # m, DN100 PP-HT pipe 110 x 3.2 (EN 1451-1 series S 16, UNVERIFIED wall)
SPIGOT_YZ = (730.0, 85.0)          # centre, deck-relative z

# floor tray in the sub-enclosure (COTS one-piece PP)
UP_TRAY = dict(x0=723.0, x1=888.0, y0=560.0, y1=800.0, h=60.0)   # outer; wall ~3 mm (MCORE-257 mirror of 112..277)
BOWL_D_MAX = 2 * (HANDOFF[0] - (X_ARM_OUT + T_WALL))             # bowl outer diameter allowed by the wall (167.3 -> <=157)

# make-up grille (FRM-ENC part in the wet-side door/panel, sized here, WET-EXH-R05)
GRILLE = dict(y0=580.0, y1=780.0, z0=200.0, z1=380.0)   # deck-relative z; 200 x 180 = 0.036 m2 gross
GRILLE_FREE = 0.50                 # perforated/louvre free-area ratio (ASSUMED, typical 50 %)
FILTER_DP_PER_MS = 10.0            # Pa per (m/s) face velocity, coarse ISO 16890 ISO coarse 50 % pad (MERV 4-6 class)
                                   # ASSUMED from ~25 Pa initial at 2.5 m/s (typical catalogue value), linear at low v
FILTER_DIRTY = 2.0                 # end-of-life multiplier (replace at 2x initial)

# under-deck chemical cabinet (FRM-BAS-R16 WASTE zone x 675-975, y 560-805, <= 125 high on the bench; MCORE-257)
CAB = dict(x0=675.0, x1=975.0, y0=560.0, y1=805.0, z0=0.0, z1=125.0)   # bench z
DRAWER_W = {"OX": 66.0, "IOD": 66.0, "SOL": 79.0}  # inner widths along y (calc G)
DRAWER_L = 280.0                   # inner length along x
DRAWER_WALL_H = 92.0               # inner wall height
DRAWER_T = 2.5                     # moulded PP tray wall (ASSUMED, typical 2-3 mm)
# Solvent waste container (owner decision 2026-12-21 on PR #114, MCORE-61): a round 8 oz (237 ml) natural HDPE wide-mouth
# jar, 70-400 neck, Berlin Packaging PLD-06536 (https://www.berlinpackaging.com/8-oz-natural-hdpe-plastic-wide-mouth-jars-cap-not-included-pld-06536);
# envelope from the same 8 oz 70-400 HDPE jar class: 2.89 in dia x 3.05 in high (Container and Packaging J102,
# https://www.containerandpackaging.com/products/hdpe-single-wall-jar/J102); Berlin EU lists 237 ml 70/400 at 73 x 66.3 mm.
SOL_WASTE_JAR = dict(ml=237, d=73.4, h=77.5)
BOTTLE_H_MAX = 95.0                # low-form bottles so bottle + cap fitting (20) fits in 118 inner (calc G)
CAB_BRANCH_D = 50.0                # mm, cabinet exhaust branch
CAB_PORT = (CAB["x1"], 780.0, 100.0)

# ------------------------------------------------------------------ air (FRM-ENC-R03, ICD-07 7.4)
RHO = 1.20                         # kg/m3, air at 20 C
CD_SHARP = 0.61                    # discharge coefficient, sharp-edged opening (Idelchik)
FFU_M3H = {"low 0.1 m/s": 32.4, "nom 0.2 m/s": 64.8, "high 0.3 m/s": 97.2}   # ICD-07 7.4 (300 x 300 filter)
P_CELL_NOM = 3.5                   # Pa: middle of FRM-ENC-R03 +2...5 Pa at the nominal FFU setting (model anchor)

# ------------------------------------------------------------------ extraction (WET-EXH-R02 as changed by ADR-0022)
# Product: SITE-SUPPLIED extraction to the interface spec of calc N. Prototype fan (owner decision 2026-12-14, ADR-0022):
# AC Infinity Cloudline PRO S4, EC motor (PWM, 10 speeds), IP44, 205 cfm free air, 223 Pa max static, 28 dBA, $89.99
# (acinfinity.com product page 2026-12-14). Curve between the end points ASSUMED parabolic (UNVERIFIED); SPEED is the
# fan-law speed fraction set at commissioning so the operating point is ~148 m3/h (P ~ s^2, Q ~ s).
FAN = dict(name="AC Infinity Cloudline PRO S4 (prototype only; EC motor in the air stream, IP44, ADR-0022)",
           q_max_cfm=205.0, p_max_inwg=223.0 / 249.089, speed=0.91, watts=21.0, mass_lb=4.0, price=89.99)
PLASTEC_REF = dict(name="Plastec P15SS4P033 (reference, ADR-0022 rejected on cost)", q_max_cfm=310.0, p_max_inwg=0.63)
DUCT_EXT_LEN_M = 4.0               # site duct, cell panel -> outlet terminal (ASSUMED, site-specific; install guide limit)
N_ELBOWS = 3                       # ASSUMED site run
K = dict(elbow=0.30, wye_branch=0.8, wye_run=0.2, exit=1.0, terminal_damper=1.5, entry_slot=1.5,
         spigot_entry=0.5, blast_gate_open=0.2)   # ASHRAE Fundamentals duct-fitting loss coefficients, typical values
ROUGH_M = 7e-6                     # m, PP pipe absolute roughness (smooth plastic)
ORIFICE_D = 0.080                  # m, flow-measuring orifice plate in the duct (beta = 0.77)
ORIFICE_CD = 0.61

# ------------------------------------------------------------------ chemistry (SAF-HAZ calcs, NIOSH, CAMEO)
ACETONE = dict(mw=58.08, vp_mmhg=180.0, lel=2.5, sg=0.79)   # NIOSH NPG 0004
IPA = dict(mw=60.10, vp_mmhg=33.0, lel=2.0, sg=0.79)        # NIOSH NPG 0359
T_K = 293.15
VM = 0.082057 * T_K                # L/mol at 1 atm, 20 C
EVAP_WORST = 3.0                   # SAF-HAZ calc 3: x3 pool rate covers 30 C room + local air speed
LEL_LIMIT = 25.0                   # % LEL (WET-EXH-R06, SAF-HAZ-R09)

# inventory per SAF-HAZ calcs 1-2 (ASSUMED there; WET-BNC/PRC-RCP confirm)
INV = {
    "OX":  {"supply": [250], "waste": [500]},          # CAN/HNO3 Cr etch
    "IOD": {"supply": [250], "waste": [500]},          # KI/I2 Au etch
    "SOL": {"supply": [250, 250], "waste": [237]},     # acetone + IPA; waste solvent: 237 ml jar (owner decision 2026-12-21)
    "AQ":  {"supply": [1000], "waste": [1000]},        # DI water, aqueous rinse waste
}
CTS_LIQUID_ML = 80                 # S1813 syringe 30 + EBR 50 at CTS (SAF-HAZ calc 1)

# ------------------------------------------------------------------ materials (strength, mass)
HDPE = dict(rho=0.95e-3, E=800.0, sigma_allow=6.0)    # g/mm3, MPa (long-term creep modulus ~ 800, ~1/3 of 23 C short
                                                      # term ~1100; allowable 6 MPa = ~25 % of 23 MPa yield; Matweb HDPE)
PP_RHO = 0.905e-3
