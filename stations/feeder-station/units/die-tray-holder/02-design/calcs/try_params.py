"""Shared design parameters for FDR-TRY (Die / waffle tray and Gel-Pak holder).

Plane: [MCORE-44](https://plane.raybello.com/voltpak/browse/MCORE-44/) (FDR-TRY).
Local export frame Fu (ADR-0018):
  Origin at base-plate centre on deck top = bench [712.5, 230.0, 186.18] mm,
  rotation [0, 0, 0], +X right, +Y back, +Z up.
"""
from __future__ import annotations

import math

# ---------------------------------------------------------------------------
# Bench & station context (ICD-01, placements.yaml)
# ---------------------------------------------------------------------------
DECK_TOP_Z_BENCH = 186.18       # mm, FRM-BAS deck top in bench frame
ORIGIN_D = (712.5, 230.0)       # mm, Fu origin in deck XY

# Neighbouring envelopes & enclosure inner faces (deck XY, mm)
ENC_Y_MIN = 30.0                # FRM-ENC front door inner face (ICD-10 10.1)
ENC_X_MAX = 970.0               # FRM-ENC right wall inner face (ICD-10 10.1)
CTS_SPN_MAX_X = 605.0           # CTS-SPN Layout E max X (ADR-0023)
FDR_TAP_MAX_Y = 150.0           # FDR-TAP max Y (MCORE-43)
FDR_UPC_MIN_X = 830.0           # FDR-UPC placeholder min X (MCORE-45)
ARM_WEE_MIN_Y = 310.0           # ARM-WEE parked fork min Y (MCORE-34/226)
FDR_ZONE_Z_MAX = 150.0          # ICD-01 1.3 FDR zone height cap above deck

# ---------------------------------------------------------------------------
# TRY-PLT: Carvera-milled 6061-T6 base plate (fits 300 x 200 x 130 mm bed)
# ---------------------------------------------------------------------------
PLT_L = 175.0                   # mm along X (deck x = 625.0 .. 800.0)
PLT_W = 130.0                   # mm along Y (deck y = 165.0 .. 295.0)
PLT_T = 12.0                    # mm total height above deck (z = 0..12.0)
PAD_H = 1.0                     # mm proud Type P Z contact pads (z = 0..1.0)
PAD_D = 18.0                    # mm pad diameter (>= 12 mm per ICD-01 1.4)

# ICD-01 1.4 Type P mounting on 25 mm grid: G(i, j) = (12.5 + 25*i, 12.5 + 25*j)
L1_D = (637.5, 187.5)           # G(25, 7) — Ø8 H7 locating hole
L2_D = (787.5, 262.5)           # G(31, 10) — Ø8 H7 locating slot pointing at L1
CLAMP_HOLES_D = [
    (637.5, 262.5),             # G(25, 10) — back-left M6 SHCS
    (712.5, 262.5),             # G(28, 10) — back-centre divider M6 SHCS
    (737.5, 187.5),             # G(29, 7)  — front-right-inner M6 SHCS
    (787.5, 187.5),             # G(31, 7)  — front-right-outer M6 SHCS
]
# 3 coplanar Z contact pads forming a wide tripod enclosing the tray centroid
PAD_CENTRES_FU = [
    (-75.0, +32.5),             # concentric with Clamp #1 G(25, 10)
    (+75.0, +32.5),             # concentric with L2 G(31, 10)
    (+25.0, -42.5),             # concentric with Clamp #3 G(29, 7)
]
L1_L2_ANGLE_DEG = math.degrees(math.atan2(L2_D[1] - L1_D[1], L2_D[0] - L1_D[0]))

# ---------------------------------------------------------------------------
# 3 Tray bays (2 x 2-inch waffle packs + 1 x 2-inch Gel-Pak GP-2/AD-2)
# ---------------------------------------------------------------------------
WAFFLE_NOM = 50.8               # mm (2.000 in standard waffle pack outer)
WAFFLE_H = 4.0                  # mm (base without lid)
WAFFLE_PKT = 51.6               # mm (+0.8 mm clip travel clearance)
WAFFLE_FLOOR_Z = 9.0            # mm above deck (3.0 mm pocket depth)
WAFFLE_PICK_Z = 11.0            # mm above deck (floor 9.0 + tray base 1.5 + die 0.5)

GELPAK_NOM = 54.0               # mm (2.125 in GP-2 / AD-2 carrier box outer)
GELPAK_H = 7.6                  # mm (open base without lid)
GELPAK_PKT = 54.8               # mm (+0.8 mm clip travel clearance)
GELPAK_FLOOR_Z = 7.5            # mm above deck (4.5 mm pocket depth)
GELPAK_PICK_Z = 11.5            # mm above deck (floor 7.5 + base 3.5 + die 0.5)
SHIM_T = 1.6                    # mm removable ESD-PETG-CF L-shim (54.8 -> 51.6 mm)

DOGBONE_R = 1.6                 # mm corner relief radius (>= 0.8 mm Carvera 1/8" endmill)

# Bay definitions in Fu: (name, x_min, x_max, y_min, y_max, floor_z, tray_w, tray_h, pick_z, datum_x, datum_y)
BAYS = [
    {
        "id": "BAY1",
        "label": "2-in Waffle Pack #1 (50.8 x 50.8 mm)",
        "x_min": -63.0, "x_max": -11.4,
        "y_min": +5.0,  "y_max": +56.6,
        "floor_z": WAFFLE_FLOOR_Z,
        "tray_w": WAFFLE_NOM, "tray_h": WAFFLE_H,
        "pick_z": WAFFLE_PICK_Z,
        "datum_x": -63.0, "datum_y": +56.6,   # -X and +Y kinematic datum walls
        "clip_anchor_fu": (-3.5, +12.0),
    },
    {
        "id": "BAY2",
        "label": "2-in Waffle Pack #2 (50.8 x 50.8 mm)",
        "x_min": +11.4, "x_max": +63.0,
        "y_min": +5.0,  "y_max": +56.6,
        "floor_z": WAFFLE_FLOOR_Z,
        "tray_w": WAFFLE_NOM, "tray_h": WAFFLE_H,
        "pick_z": WAFFLE_PICK_Z,
        "datum_x": +63.0, "datum_y": +56.6,   # +X and +Y kinematic datum walls
        "clip_anchor_fu": (+18.0, -3.5),
    },
    {
        "id": "BAY3",
        "label": "2-in Gel-Pak GP-2/AD-2 (54.0 x 54.0 mm, L-shim -> 50.8 mm)",
        "x_min": -63.0, "x_max": -8.2,
        "y_min": -58.8, "y_max": -4.0,
        "floor_z": GELPAK_FLOOR_Z,
        "tray_w": GELPAK_NOM, "tray_h": GELPAK_H,
        "pick_z": GELPAK_PICK_Z,
        "datum_x": -63.0, "datum_y": -58.8,   # -X and -Y kinematic datum walls
        "clip_anchor_fu": (+1.0, -28.0),
    },
]

# ---------------------------------------------------------------------------
# Precision vision fiducials (2x, flush Ø1.50 mm black-oxide dowel in Ø4.0 bright ring)
# ---------------------------------------------------------------------------
FIDUCIAL_D = 1.50               # mm dark target diameter
FIDUCIAL_RING_D = 4.00          # mm bright machined 6061 surround
FIDUCIALS_FU = [
    ("F1", (-75.0, +53.0)),     # back-left corner
    ("F2", (+68.0, -20.0)),     # front-right open zone
]

# ---------------------------------------------------------------------------
# Compliant ESD-PETG-CF spring clip parameters (TRY-CLP, 3x)
# ---------------------------------------------------------------------------
CLIP_E_MPA = 4500.0             # MPa, ESD-PETG-CF flexural modulus (datasheet typical 4.2-5.0 GPa)
CLIP_YIELD_MPA = 55.0           # MPa, PETG-CF flexural yield strength
CLIP_L_MM = 18.0                # mm cantilever leaf length
CLIP_B_MM = 6.0                 # mm leaf width (vertical)
CLIP_H_MM = 1.6                 # mm leaf thickness (flexing direction)
CLIP_DEFLECT_MM = 0.80          # mm nominal preload deflection against tray corner
CLIP_TOP_Z = 15.5               # mm above deck (<= 3.5 mm above waffle top 13.0 mm)

# Pick / peel disturbance forces (N)
F_NOZZLE_DRAG_N = 0.30          # PRS-T4N Juki nozzle touch-down / lateral drag
F_GELPAK_PEEL_N = 0.50          # Gel-Pak membrane vertical peel pull on 1-3 mm bare die

# ---------------------------------------------------------------------------
# ESD / PE grounding (IEC 61010-1 cl. 6.5.2)
# ---------------------------------------------------------------------------
RHO_6061_OHM_M = 3.99e-8        # Ohm*m, 6061-T6 electrical resistivity
R_CONTACT_PAD_OHM = 0.005       # Ohm, bare 6061-to-6061 bolted Type P pad contact (conservative)
R_DECK_PE_OHM = 0.020           # Ohm, FRM-BAS deck to PE stud (FRM-BAS/ELC-PWR)
