"""ELC-TMB shared design parameters (single source of truth for tmb_calcs.py and tmb_cad.py).

Plane: https://plane.raybello.com/voltpak/browse/MCORE-51/ (ELC-TMB).
Units: mm, V, A, Ohm, W, degC, g unless stated.
"""
from __future__ import annotations

# ---------------------------------------------------------------------------
# 1. Placement in bench frame (ADR-0018, post-MCORE-257 / ADR-0024)
# Local export frame: front-left-bottom corner of TMB-BAS (base plate), +X right, +Y back, +Z up.
# ---------------------------------------------------------------------------
BENCH_POS = (555.0, 55.0, 0.0)        # mm in bench frame
BENCH_ROT = (0.0, 0.0, 0.0)           # deg

# Overall mechanical dimensions (local frame)
BASE_X = 184.0                        # mm (6061-T6 Carvera-milled base plate)
BASE_Y = 140.0                        # mm
BASE_Z = 6.35                         # mm (1/4 in 6061-T6 plate)

PCB_X = 170.0                         # mm (4-layer FR4 ENIG, JLCPCB)
PCB_Y = 124.0                         # mm (leaves 12 mm rear shelf on TMB-BAS for M4 PE stud & strain relief)
PCB_Z = 1.60                          # mm
STANDOFF_H = 8.0                      # mm (M3 hex brass/SS standoffs)
PCB_Z0 = BASE_Z + STANDOFF_H          # 14.35 mm bottom of PCB
PCB_Z1 = PCB_Z0 + PCB_Z               # 15.95 mm top of PCB

COV_T = 1.50                          # mm (5052-H32 bent U-cover, SendCutSend)
COV_H = 38.0                          # mm outer height of cover above base top
TOTAL_Z = BASE_Z + COV_H              # 44.35 mm total height above bench

# Mounting hole pattern (4 corners of PCB, inset 5 mm from PCB edges)
PCB_OX = (BASE_X - PCB_X) / 2.0       # 7.0 mm
PCB_OY = 4.0                          # mm (PCB y = 4..128; rear shelf y = 128..140)
PCB_HOLE_INSET = 5.0                  # mm

# Matrix relay layout: 16 rows (needles P1..P16) x 4 cols (FH, FL, SH, SL) + 6 aux (4 selftest + 2 guard)
RELAY_L = 19.05                       # mm (SIP-4 reed relay body, e.g. HE3621A0510 / SIL05-1A72-71L)
RELAY_W = 5.08                        # mm
RELAY_H = 7.62                        # mm
MATRIX_COLS = 4
MATRIX_ROWS = 16
MATRIX_PITCH_X = 21.5                 # mm
MATRIX_PITCH_Y = 6.5                  # mm
MATRIX_X0 = 84.0                      # mm in local base frame (right half of PCB)
MATRIX_Y0 = 11.0                      # mm

# ---------------------------------------------------------------------------
# 2. Electrical parameters (SMU-lite, 24-bit ADC, 16x4 reed matrix)
# ---------------------------------------------------------------------------
V_BUS_NOM = 24.0                      # V from ELC-PWR PS3 control rail
V_BUS_MIN = 20.4                      # V (-15%)
V_BUS_MAX = 28.8                      # V (+20%)
FUSE_IN_A = 1.0                       # A time-lag (IEC 61010-1 9.4 limited-energy <= 100/28.8 = 3.47 A)

V_SMU_MAX = 10.0                      # V (+/-10 V SELV)
I_SMU_RANGES_A = {
    "1uA":   1e-6,
    "100uA": 100e-6,
    "10mA":  10e-3,
    "100mA": 100e-3,
}
R_SHUNT_OHM = {
    "1uA":   1.0e6,                   # 1.00 MOhm 0.1% 25 ppm/C -> 1.00 V FS
    "100uA": 10.0e3,                  # 10.0 kOhm 0.1% 25 ppm/C -> 1.00 V FS
    "10mA":  100.0,                   # 100 Ohm  0.1% 25 ppm/C -> 1.00 V FS
    "100mA": 10.0,                    # 10.0 Ohm 0.1% 25 ppm/C (1 W 2512) -> 1.00 V FS
}
SHUNT_TOL = 0.001                     # 0.1% resistor tolerance
I_CLAMP_HW_A = 0.116                  # A hardware current-limit clamp (<= 120 mA, protects 0.25 mm W needles)

# 16-bit DAC (DAC80501 + x4 bipolar stage -> +/-10.000 V)
DAC_BITS = 16
DAC_VREF = 2.500                      # V internal 2 ppm/C
DAC_INL_LSB = 1.0
DAC_GAIN_ERR = 0.0005                 # 0.05% initial before 1-point trim

# 24-bit Sigma-Delta ADC (AD7124-8, 20 SPS simultaneous 50/60 Hz rejection)
ADC_BITS = 24
ADC_VREF = 2.500                      # V internal 10 ppm/C
ADC_NOISE_UV_G1 = 0.45                # uV RMS at PGA=1, 20 SPS (AD7124-8 datasheet)
ADC_NOISE_UV_G16 = 0.10               # uV RMS at PGA=16, 20 SPS (AD7124-8 datasheet)
ADC_INL_PPM = 15.0                    # ppm of FS
ADC_GAIN_ERR = 0.0002                 # 0.02% after internal calibration

# Op-amps (OPA140 JFET-input for sense & active guard; OPA192 for SMU driver)
OPA140_IBIAS_TYP_PA = 0.5             # pA at 25 C
OPA140_IBIAS_MAX_PA = 10.0            # pA at 25 C
OPA140_VOS_MAX_UV = 120.0             # uV max
GUARD_DV_MAX_MV = 0.50                # mV worst-case guard tracking error (<= 2.0 mV PRS-T2P spec)

# Reed relays (Littelfuse HE3621A0510 / Standex SIL05-1A72-71L / Coto 9007-05-00)
RELAY_QTY_MATRIX = 64
RELAY_QTY_SELFTEST = 4
RELAY_QTY_GUARD = 2
RELAY_QTY_TOTAL = 70
RELAY_VCOIL = 5.0                     # V
RELAY_RCOIL = 500.0                   # Ohm -> 10 mA / 50 mW per energized coil
RELAY_RCONTACT_MAX = 0.15             # Ohm
RELAY_RINS_MIN_OHM = 1.0e12           # 1 TOhm min (datasheet)
RELAY_RINS_TYP_OHM = 1.0e13           # 10 TOhm typ
RELAY_ACTIVE_NOM = 6                  # 4 Kelvin + 2 guard simultaneously
RELAY_ACTIVE_MAX = 10                 # 4 Kelvin + 2 guard + 2 range + 2 selftest worst-case

# Leakage budget at 10 V (SYS-009 / G-06)
LEAK_SYS_BUDGET_NA = 0.50             # nA total system
LEAK_T2P_ALLOC_NA = 0.20              # nA allocated to PRS-T2P (actual 0.0032 nA contaminated)
LEAK_T2P_ACTUAL_NA = 0.0032           # nA (PRS-T2P design calc E, 10x contamination margin)
LEAK_TMB_BUDGET_NA = 0.30             # nA allocated to ELC-TMB

# Self-test reference resistors (on-board, 0.1% / 0.5% low-TC)
SELFTEST_REFS_OHM = [10.0, 10.0e3, 10.0e6, 100.0e6]

# Thermal & PE ground
T_AMB_UNDERDECK_C = 35.0              # degC (30 C room + 5 K under-deck, matching ELC-IOB)
T_LIMIT_C = 45.0                      # degC target (DR-06 is 60 C)
PE_WIRE_LEN_M = 0.60                  # m (16 AWG / 1.31 mm2 Cu bond to cell PE star)
PE_WIRE_R_PER_M = 0.01317             # Ohm/m (16 AWG Cu at 20 C)
PE_CONTACT_R_OHM = 0.010              # Ohm (2x M4 ring lugs + serrated washers, conservative)

# Under-deck obstacle envelopes in bench frame [min_xyz, max_xyz] (post-MCORE-257)
UNDERDECK_OBSTACLES = {
    "ELC-IOB":          ((255.0,  15.0,   0.0), (537.0, 205.0,  71.1)),
    "ELC-MCB":          ((772.0,  79.5,   0.0), (928.0, 220.5,  40.0)),
    "ELC-PWR_enc":      (( 40.0, 215.0,   0.0), (495.0, 545.0, 118.0)),
    "FRM-BAS_leg1":     ((725.2,   0.0,   0.0), (785.2,  40.0, 139.8)),
    "FRM-BAS_grid":     ((  0.0,   0.0, 139.8), (1000., 850.0, 186.18)),
    "FRM-ENC_front":    ((  4.0,   4.0,   3.0), (996.0,  10.0, 139.8)),
    "WET-EXH_waste":    ((675.0, 560.0,   0.0), (975.0, 805.0, 125.0)),
    "AIR_zone":         (( 25.0, 620.0,   0.0), (200.0, 820.0, 139.8)),
}
PRS_PASSTHROUGH_XY = (320.0, 500.0)   # ICD-01 §1.8 Top-Left PRS deck pass-through
