"""PRS-OPT single source of dimensions. Used by build_cad.py and ../calcs/optics_calcs.py.

Coordinates: origin = optical axis at the focal plane (wafer top surface when in focus).
+Z up along the optical axis, +Y toward the bridge front face, +X toward the illumination port.
All lengths in mm. Each COTS value carries its source; UNVERIFIED values must be checked on receipt
(procedure in 02-design/design.md, "Receiving inspection") before any part is milled.
"""

# ---------------- COTS optics ----------------
# Mitutoyo M Plan Apo 10x, 378-803-3. NA, WD, f from Edmund Optics #46-144 page
# https://www.edmundoptics.com/p/10x-mitutoyo-plan-apo-infinity-corrected-long-wd-objective/6623/
OBJ_MAG = 10.0
OBJ_NA = 0.28
OBJ_WD = 34.0                 # working distance (Edmund, Microscope World: 34.0 mm)
OBJ_F = 20.0                  # focal length = 200 / 10
OBJ_PARFOCAL = 95.0           # Mitutoyo standard parfocal length (Edmund datasheet table) — UNVERIFIED for this lot
OBJ_BARREL_D = 34.0           # barrel diameter clamped by the body — UNVERIFIED (measure, see design.md)
OBJ_STUB_D = 26.0             # M26 x 0.706 thread stub above the shoulder
OBJ_STUB_L = 5.0              # stub length — UNVERIFIED
OBJ_MASS_G = 220.0            # UNVERIFIED (weigh on receipt)
OBJ_EXIT_PUPIL_BELOW_SHOULDER = 20.0  # assumed pupil depth inside the barrel for vignetting calc — UNVERIFIED

# Tube lens: Thorlabs AC254-200-A achromat, f = 200 mm, Ø25.4 mm, ARC 400-700 nm
# https://www.thorlabs.com/thorproduct.cfm?partnumber=AC254-200-A
TL_F = 200.0
TL_D = 25.4
TL_BFL = 193.7                # back focal length — UNVERIFIED (Thorlabs drawing); focus is set by sliding the tube
TL_CLEAR_FRAC = 0.9           # usable clear aperture fraction (assumption)

# Camera: Basler ace 2 a2A2448-75umBAS, Sony IMX250 mono, 2448 x 2048, 3.45 um, 75 fps, USB3, C-mount
# https://www.baslerweb.com/en/shop/a2a2448-75umbas/
CAM_PX = 3.45e-3
CAM_NX = 2448
CAM_NY = 2048
CAM_FPS = 75
CAM_FULL_WELL_E = 10_000      # IMX250 class — UNVERIFIED (Basler EMVA 1288 report)
CAM_QE_590 = 0.60             # UNVERIFIED (EMVA report)
CAM_READ_NOISE_E = 2.5        # UNVERIFIED (EMVA report)
CAM_BODY = 29.0               # body cross-section 29 x 29 — UNVERIFIED (Basler drawing)
CAM_LEN = 30.0                # body length behind flange incl. USB — UNVERIFIED
CAM_FLANGE_BACK = 17.526      # C-mount flange focal distance (C-mount standard)
CAM_MASS_G = 80.0             # UNVERIFIED

# Illumination: Thorlabs M590L4 mounted LED, 590 nm, >= 230 mW at 1000 mA, Vf ~2.5 V
# https://www.thorlabs.com/item/M590L4
LED_LAMBDA_NM = 590.0
LED_P_MIN_MW = 230.0
LED_I_MAX_A = 1.0
LED_VF_V = 2.5
LED_FWHM_NM = 15.0            # UNVERIFIED (Thorlabs spectrum data)
LED_DIE = 1.0                 # emitter size, mm — UNVERIFIED
LED_I_OP_A = 0.3              # chosen operating current (photon budget shows large margin)
COLLECTOR_F = 20.0            # Thorlabs ACL2520U-A aspheric condenser, f = 20.1 mm, Ø25 — UNVERIFIED part choice
COLLECTOR_D = 25.0
DIFFUSER_T = 0.3              # ground-glass transmission into the useful cone — UNVERIFIED (assumption)

# Beamsplitter: Thorlabs EBS1 economy plate, Ø25.4, 50:50, 450-600 nm, 45° AOI
BS_D = 25.4
BS_T = 1.0                    # thickness — UNVERIFIED
BS_R = 0.5

# ---------------- Made parts ----------------
# OPT-BODY (6061, Carvera). Axial stations above the focal plane:
BODY_Z0 = OBJ_PARFOCAL - 12.0   # body bottom = shoulder - barrel seat depth -> 83.0
SEAT_DEPTH = 12.0               # barrel engagement in the clamp bore
BODY_H = 70.0
BODY_W = 50.0                   # core X width
BODY_D = 44.0                   # core Y depth (centred on the axis)
FLANGE_T = 8.0                  # back flange (Y)
FLANGE_W = 90.0                 # back flange X width (ears with slots)
TONGUE_W = 16.0
TONGUE_H = 3.0
CAVITY_D = 24.0                 # beam cavity
STUB_CLEAR_D = 28.0
SM1_TUBE_OD = 30.48             # Thorlabs SM1 lens tube OD 1.20 in
SM1_BORE = 30.55                # clearance bore for SM1 tubes
PORT_Z = OBJ_PARFOCAL + 20.0    # BS centre / illumination axis -> 115.0
TOP_BORE_DEPTH = 20.0
SLOT_W = 5.5                    # M5 clamp screws
SLOT_L = 36.0                   # 30 mm centre-to-centre travel (R05 >= 25 mm)
SLIT_W = 1.0                    # split-clamp slits

# OPT-BP back plate (6061, Carvera)
BP_W = 90.0
BP_H = 120.0
BP_T = 10.0
BP_Z0 = 55.0                    # bottom edge above the focal plane (nominal focus)
LIP_H = 10.0
LIP_D = 10.0                    # lip projects forward under the flange ears
M6_PITCH_X = 50.0
M6_Z = (80.0, 160.0)
DOWEL_Z = (70.0, 167.0)
BP_POCKET = (36.0, 64.0, 4.0)    # rear lightening pocket W x H x depth, centred at z = 120
CORE_CHAMFER = 8.0              # front vertical edges of the body core

# OPT-BSI beamsplitter insert (PETG, AD5M) — outside the sensitivity path, see calcs §5
BSI_L = 24.0                    # length inside the X bore from the -X face

# Tube train above the body (COTS Thorlabs SM1 tubes)
TL_Z = BODY_Z0 + BODY_H - 13.0  # tube lens principal plane ~140 mm (lens sits inside the top bore)


def derived() -> dict:
    """Numbers derived from the parameters (heights above the focal plane, mm)."""
    sensor_z = TL_Z + TL_BFL
    return {
        "objective_front": OBJ_WD,
        "objective_shoulder": OBJ_PARFOCAL,
        "body_bottom": BODY_Z0,
        "bs_centre": PORT_Z,
        "body_top": BODY_Z0 + BODY_H,
        "tube_lens": TL_Z,
        "sensor": sensor_z,
        "camera_flange": sensor_z - CAM_FLANGE_BACK,
        "camera_top": sensor_z - CAM_FLANGE_BACK + CAM_LEN,
        "axis_to_bridge_face": BODY_D / 2 + FLANGE_T + BP_T,
        "backplate_bottom": BP_Z0,
        "backplate_top": BP_Z0 + BP_H,
    }
