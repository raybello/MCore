"""ELC-PWR design parameters: the single source of every number used by pwr_calcs.py, pwr_arm_check.py and
../cad/pwr_cad.py. Units: mm, W, V, A, s, °C unless stated.

Every value carries its source:
  DS        manufacturer datasheet (link in bom.csv); UNVERIFIED where the sheet was not read in this session
  ICD-09    00-program/interfaces/ICD-09-power-safety-signals.md (draft)
  <UNIT>    a merged unit design (path given)
  ASSUMPTION / ALLOCATION   this design's choice, to be confirmed by a measurement in 05-verification
"""

# --------------------------------------------------------------------------------------------- mains
V_MAINS = (100.0, 120.0, 230.0, 240.0)   # SYS-018 100-240 VAC
F_MAINS = {100.0: 50.0, 120.0: 60.0, 230.0: 50.0, 240.0: 50.0}
INLET_A = 16.0                            # IEC 60320 C20 rating (R01)
INLET_CB_A = 16.0                         # Schurter EF12 C20 module, TA45-class thermal breaker 16 A (DS, UNVERIFIED)
BRANCH_US_A, BRANCH_US_V = 15.0, 120.0    # NEC 210.19 / R06 (80 % continuous)

# --------------------------------------------------------------------------------------------- PSUs
# name: (rated W, Vout, efficiency at 115 V full load, leakage mA at 240 VAC, PF, size LxWxH mm, mass kg, part)
PSU = {
    "PS1 motion+arm": (648.0, 24.0, 0.90, 0.75, 0.99, (218, 105, 63.5), 1.10, "Mean Well HRP-600-24"),
    "PS2 heater":     (648.0, 24.0, 0.90, 0.75, 0.99, (218, 105, 63.5), 1.10, "Mean Well HRP-600-24"),
    "PS3 control 24": (150.0, 24.0, 0.88, 0.25, 0.97, (105, 90, 54.5), 0.40, "Mean Well HDR-150-24"),
    "PS4 12 V":       (150.0, 12.0, 0.88, 0.25, 0.97, (105, 90, 54.5), 0.40, "Mean Well HDR-150-12"),
    "PS5 5 V":        (50.0, 5.0, 0.84, 0.25, 0.50, (40, 90, 100), 0.30, "Mean Well MDR-60-5"),
}
# HRP-600-24: 24 V 27 A 648 W, 85-264 VAC, PF > 0.99 at 115 V / > 0.93 at 230 V, efficiency ~88-90 % (search
# summaries of the Mean Well series sheet; UNVERIFIED until the PDF is read). Case 218 x 105 x 63.5 (UNVERIFIED).
# Current limit (constant current then hiccup): 105-135 % of rated (typical Mean Well HRP figure, UNVERIFIED).
PS1_ILIM = (27.0 * 1.05, 27.0 * 1.35)
PS1_COUT_UF = 2000.0                       # ASSUMPTION output capacitance (ARM-INT R13 needs >= 2000 uF on the rail)
C_BULK_ARM_UF = 4700.0                     # added: 4700 uF / 35 V on the PS1 bus ahead of K5 (this design)

# --------------------------------------------------------------------------------------------- DC loads
# (plausible-peak W, worst-case W, source)
LOADS_MOTION = {
    "arm (B601-DM)": (150.0, 240.0, "ARM-INT design R13: 150 W moving, 240 W peak (vendor 24 V / 10 A)"),
    "MCB-B": (15.8, 15.8, "ICD-09 9.2"),
    "MCB-A": (6.4, 6.4, "ICD-09 9.2"),
    "CTS spin driver": (60.0, 60.0, "CTS-SPN-R15 peak <= 60 W (merged)"),
    "WET spin driver": (100.0, 100.0, "ALLOCATION (WET-BNC at requirements): BLDC class as CTS, 100 W"),
    "tool port": (24.0, 24.0, "ICD-02 2.4: <= 1.0 A at 24 V"),
}
# FFU: 24 V DC (FRM-ENC design, PM decision Q11 on PR #56, 2026-12-14): 2 x 120 mm fans, 14 W at 0.2 m/s, 56 W at
# 0.3 m/s with an end-of-life filter (FRM-ENC calcs A2). Fed from an UNSWITCHED tap of PS1 before K1/K2 (the FFU keeps
# running when the motion rail drops), own fuse F16.
LOADS_PS1_UNSW = {"FFU 24 V (FRM-ENC)": (14.0, 56.0, "FRM-ENC calcs A2: 14 W nominal / 56 W high + end-of-life filter")}
ONE_SPIN_AT_A_TIME = True                 # single-wafer flow (plan 3.2): coater and etcher never spin together
LOADS_HEATER = {
    "CUR-HOT": (250.0, 250.0, "CUR-HOT-R06 <= 250 W"),
    "reserve": (0.0, 250.0, "ELC-PWR-R02 250 W reserve (no load assigned)"),
}
LOADS_CTRL24 = {   # unswitched control 24 V (PS3)
    "safety controller PNOZ m B0 + EF 8DI expansion": (6.5, 6.5, "DS UNVERIFIED (~3-5 W + ~1.5 W)"),
    "contactor coils K1 K2 K5A K5B K6 K7": (6 * 4.0, 6 * 4.0, "3RT2016 S00 DC coil ~4 W each, DS UNVERIFIED"),
    "force-guided relays K3 K4": (2 * 0.7, 2 * 0.7, "DS UNVERIFIED"),
    "guard-lock solenoids (during unlock)": (2 * 4.0, 2 * 4.0, "FRM-ENC part, ALLOCATION 4 W each"),
    "coded door switches x3": (3.0, 3.0, "ALLOCATION 1 W each"),
    "ELC-IOB logic": (5.0, 5.0, "ALLOCATION"),
    "24 V valves (IOB-R04, 16 outputs)": (15.0, 24.0, "ALLOCATION 1.5 W/valve, 10 on (plausible) / 16 on"),
    "PRS-OPT LED driver": (12.0, 12.0, "PRS-OPT: 24 V <= 0.5 A"),
    "sensors, leak, level, airflow": (5.0, 5.0, "WET-EXH K2 < 4 W + others, ALLOCATION"),
    "SF-13 detectors (smoke 4-wire + heat, mechanical)": (2.0, 2.0, "4-wire smoke detector, ALLOCATION; heat detector passive"),
    "enclosure fans 2 x 60 mm": (3.0, 3.0, "DS UNVERIFIED (~1.5 W each)"),
    "SAFETY-OK bus": (0.8, 0.8, "4 x 8 mA x 24 V (ICD-09 9.3)"),
}
LOADS_12 = {
    "cell PC (N100 mini PC, 12 V input)": (36.0, 36.0, "ALLOCATION: 12 V / 3 A brick rating replaced by the rail"),
    "fans (CUR-HOT cool-down, cell)": (20.0, 20.0, "D3 fans/valves 40 W less the valves (now 24 V)"),
}
LOADS_5 = {
    "logic, Pico boards, USB hubs + 3 USB3 cameras": (30.0, 40.0, "D3 logic 20 W + cameras 3 x 4.5 W"),
}
LOADS_AC = {   # AC appliances with their own listed cords, fed from fused C13 outlets on the enclosure
    "vacuum pump": (150.0, 150.0, "D3 ASSUMPTION"),
    "XS2 outlet (spare; the FFU is 24 V DC on PS1, FRM-ENC Q11)": (0.0, 0.0, "spare C13 outlet, no load assigned"),
    "extraction fan": (0.0, 0.0, "ADR-0022: site supplied, not on the cell inlet"),
}
EFF_PART_LOAD = 0.88                       # ASSUMPTION for PS1/PS2 at < 50 % load (typical curve shape)

# --------------------------------------------------------------------------------------------- fuses (ATO/ 5x20)
# name: (rating A, type, conductor, ampacity A (UL 508A Table 28.1 / NFPA 79 Table 12.5 at 60 C, ASSUMPTION), load A)
AWG_AMP = {18: 7.0, 16: 10.0, 14: 15.0, 12: 20.0, 10: 30.0}   # NFPA 79 12.5 / UL 508A, Cu, 60 °C insulation
FUSES = [
    # AC side (5 x 20 mm time-lag, 250 V, in DIN holders)
    ("F1 PS1 input", 10.0, "T 5x20", 16, "PS1"),
    ("F2 PS2 input", 10.0, "T 5x20", 16, "PS2"),
    ("F3 PS3+PS4+PS5 input", 6.3, "T 5x20", 18, "PS345"),
    ("F4 outlet vacuum pump", 4.0, "T 5x20", 18, "pump"),
    ("F5 outlet XS2 (spare)", 2.0, "T 5x20", 18, "ffu"),
    # motion rail after K1/K2 (ATO)
    ("F11 MCB-A", 2.0, "ATO", 18, 6.4 / 24),
    ("F12 MCB-B", 2.0, "ATO", 18, 15.8 / 24),
    ("F13 CTS spin", 7.5, "ATO", 16, 60 / 24),
    ("F14 WET spin", 7.5, "ATO", 16, 100 / 24),
    ("F15 tool port", 2.0, "ATO", 18, 1.0),
    # FFU on the unswitched PS1 tap (FRM-ENC Q11)
    ("F16 FFU 24 V", 3.0, "ATO", 18, 56 / 24),
    # arm after K5A/K5B
    ("F20 arm", 15.0, "ATO", 14, 240 / 24),
    # heater after K6/K7 and SSR
    ("F30 CUR-HOT", 15.0, "ATO", 14, 250 / 24),
    ("F31 heater reserve", 15.0, "ATO", 14, 250 / 24),
    # control 24 V (PS3)
    ("F40 safety controller", 2.0, "ATO", 18, 0.2),
    ("F41 SAFETY-OK bus", 0.5, "ATO", 18, 0.032),
    ("F42 IOB + valves", 5.0, "ATO", 16, 1.2),
    ("F43 guard locks", 2.0, "ATO", 18, 0.33),
    ("F44 field safety sensors", 1.0, "ATO", 18, 0.3),
    ("F45 PRS-OPT LED", 1.0, "ATO", 18, 0.5),
    ("F46 enclosure fans", 1.0, "ATO", 18, 0.13),
    ("F47 WET valve rail (K3/K4)", 2.0, "ATO", 18, 0.4),
    ("F48 contactor coils", 3.0, "ATO", 18, 1.0),
    # 12 V and 5 V
    ("F50 PC 12 V", 5.0, "ATO", 16, 3.0),
    ("F51 fans 12 V", 3.0, "ATO", 18, 1.7),
    ("F60 logic 5 V", 7.5, "ATO", 16, 6.0),
]

# --------------------------------------------------------------------------------------------- timing (R04, R11)
T_PNOZ_MS = 20.0             # PNOZmulti 2 m B0 input -> semiconductor output off, max (DS UNVERIFIED, Pilz typ. <= 20)
T_CONTACTOR_OPEN_MS = (7.0, 13.0)   # 3RT2016-1BB4. opening delay at DC (Siemens DE data sheet via search, UNVERIFIED)
VARISTOR_FACTOR = 1.5        # ASSUMPTION: varistor coil suppression lengthens the opening time by <= 1.5 x (Siemens
                             # rule of thumb for varistor vs. none; diode suppression would be 3-6 x and is not used)
T_ARC_MS = 5.0               # ASSUMPTION DC-1 at 24 V, poles in series
C_MOTION_RAIL_UF = 1500.0    # ASSUMPTION load-side capacitance: 2 MCB x 2 x 100 uF + 2 spin drivers x 470 uF + 47
R_BLEED = 10.0               # Ω, motion-rail bleeder switched in by the K1 aux NC (this design)
V_SAFE = 2.4                 # SAF-HAZ IT-01 pass level (10 % of 24 V)
T_OFF_DELAY_ARM_MS = 400.0   # PNOZ timer on the K5 output (this design)
TIMER_TOL = 0.01             # ASSUMPTION ±1 % (PNOZmulti timer accuracy UNVERIFIED)
ARM_V_FREE = 0.250           # m/s, ARM-INT-R03 free speed
ARM_A_NOWAFER, ARM_A_WAFER = 2.0, 1.0   # m/s², ARM-INT design R03
ARM_DETECT_MS = 50.0         # ARM-INT design 6.1: driver commands the stop <= 50 ms after the trigger
ARM_STOP_J = 0.54            # ARM-INT R13 energy returned on a stop
T_ARM_STOP_LIMIT_MS = 500.0  # ADR-0019 / ICD-09 9.5

# --------------------------------------------------------------------------------------------- SAFETY-OK (R09)
SAFETY_OK_CONSUMERS = 4                 # MCB-A, MCB-B, spare x 2 (ICD-09 9.3)
SAFETY_OK_MA_EACH = 8.0                 # ICD-09 9.3 per consumer, 20-28 V
PTC_HOLD_MA, PTC_TRIP_MA, PTC_R_MAX = 50.0, 100.0, 14.0   # Bourns MF-R005 class (DS UNVERIFIED): per-branch PTC
AUX_MIN_V, AUX_MIN_MA = 17.0, 1.0      # 3RH2911 aux contact reliability (Siemens: 17 V / 1 mA, UNVERIFIED)
IOB_IN_MAX_MA = 10.0                    # ICD-09 9.4/9.6

# --------------------------------------------------------------------------------------------- thermal (R19)
T_ROOM = 30.0
T_INSIDE_MAX = 50.0
FAN_FREE_M3H = 25.0          # 60 mm 24 V fan, free air (DS UNVERIFIED, Sunon/Delta class 60x60x25)
FAN_DERATE = 0.5             # ASSUMPTION: louvres + filter + system curve halve the free-air flow
N_FANS = 2
H_NAT = 5.5                  # W/m²K, natural convection + radiation on a painted Al box (ASSUMPTION, textbook 5-7)
COIL_W = 4.0                 # per contactor coil
SSR_V_DROP = 0.0             # MOSFET DC SSR modelled by R_on below
SSR_RON = 0.02               # Ω, Crydom D1D40 class (DS UNVERIFIED)

# --------------------------------------------------------------------------------------------- insulation (R17)
# IEC 61010-1:2010+A1:2016, mains circuits OVC II, PD 2, material group IIIb, altitude <= 2000 m, working <= 300 V.
# Values quoted from Annex K Table K.2 (clearance) and Table K.4/K.5 (creepage) as read in secondary summaries:
# UNVERIFIED until the standard text is read (owner has no copy in the repo); the design keeps >= 2 x margin so a
# misread of one table row does not change the layout.
CLR_BASIC, CLR_REINF = 1.5, 3.0          # mm, 300 V OVC II
CRP_BASIC, CRP_REINF = 3.0, 6.0          # mm, 300 V PD2 group IIIb (60664-1 Table F.4 row 320 V: 3.2 -> design 3.2)
CRP_BASIC_6066 = 3.2
DESIGN_MAINS_TO_PE = 6.0                 # this design: bare mains part to earthed metal
DESIGN_MAINS_TO_SELV = 10.0              # this design: bare mains part to any SELV part, plus an earthed barrier
PE_R_LIMIT = 0.1                         # Ω, 61010-1 6.5.2 (detachable cord equipment, without the cord)
PE_CURRENT_LIMIT_MA = 3.5                # 61010-1 6.3 for cord-connected equipment (UNVERIFIED clause wording)
LEAK_FILTER_MA_240 = 0.5                 # EF12 filter Y-capacitor leakage at 250 V/50 Hz (DS UNVERIFIED)
LEAK_APPLIANCE_MA_240 = 0.75             # vacuum pump, FFU each, ASSUMPTION (Class I appliance)

# --------------------------------------------------------------------------------------------- reliability (R08)
# ISO 13849-1:2023 Table C.1 B10d typical values (secondary summary, UNVERIFIED) and manufacturer PFHd.
B10D = {"e-stop": 100_000, "enabling device": 100_000, "contactor (nominal load)": 1_300_000,
        "force-guided relay (small load)": 20_000_000, "key switch": 100_000, "bimetal thermostat": 100_000,
        "airflow switch": 1_000_000}
PFHD_PNOZ = 2.3e-9          # PNOZmulti 2 base unit, semiconductor outputs (Pilz DS, UNVERIFIED)
PFHD_CODED_SWITCH = 1.5e-9  # coded/RFID door switch with OSSD (FRM-ENC part, Schmersal/Pilz class, UNVERIFIED)
DAYS, HOURS_DAY = 250, 16    # operating profile ASSUMPTION (M5 lab use)
CYCLES_DAY = {"e-stop": 1, "door": 20, "contactor": 25, "enabling device": 50, "key switch": 2,
              "bimetal thermostat": 0.01, "airflow switch": 4, "force-guided relay": 10}
BETA_CCF = 0.02             # CCF score >= 65 (separation, diversity of K-pairs from one batch: no; overvoltage, temp) -> 2 %

# SF-13 dual channel (PM decision Q3): detector failure rates. Fire detectors carry no ISO 13849 B10d/MTTFd; values
# below are ASSUMPTIONS (conservative) until the manufacturers' MTBF data are read.
MTTFD_SMOKE_Y = 50.0         # electronic photoelectric detector, ASSUMPTION
MTTFD_HEAT_Y = 100.0         # mechanical bimetal heat detector, operated ~12 times a year (monthly test): B10d-based cap
T_PROOF_H = 730.0            # monthly test-button check of both detectors (SOP), proof-test interval
DC_SF13 = 0.60               # discrepancy monitoring + monthly test of each channel separately -> DC low (60 %)
BETA_SF13 = 0.02             # diverse principles (optical smoke vs thermal), separate cables; CCF score >= 65

# --------------------------------------------------------------------------------------------- heater cutoff (R15)
# The cutoff hardware is CUR-HOT's (merged CUR-HOT design, PR #53: 2 manual-reset bimetals 210 ± 5 °C in series with
# the heaters + the DC SSR on the unit). ELC-PWR supplies the heater rail through K6/K7 (SO4); calc J checks the numbers.
CUTOFF_NOM, CUTOFF_TOL = 210.0, 5.0       # this design: 210 ± 5 °C so the upper bound is the 215 °C requirement
T_PLATE_MAX = 200.0                       # CUR-HOT-R01 rated
AIT_MIN = 315.0                           # PGMEA auto-ignition (SAF-HAZ calc 4)

# --------------------------------------------------------------------------------------------- geometry (bench frame)
DECK_TOP = 186.18                         # placements.yaml
UNDER_DECK_CLEAR_MIN = 129.8              # FRM-BAS C2, feet fully down
ENC = dict(x0=40.0, x1=495.0, y0=215.0, y1=545.0, z0=3.0, h=115.0, t=1.0)   # 1.0 mm (0.040 in) 5052, SendCutSend stock   # main power enclosure
OPP = dict(x0=60.0, x1=225.0, y0=45.0, y1=115.0, z0=25.0, z1=125.0)          # operator panel box (SELV)
ES2 = dict(x0=0.0, x1=40.0, y0=470.0, y1=530.0, z0=DECK_TOP + 300.0, z1=DECK_TOP + 370.0)  # wet-side e-stop box
# (y 490-550 -> 470-530: clears the FRM-ENC wet-door jamb post y 532-552; PM decision Q9 on PR #56, 2026-12-14)
# SF-13 detector: under the cell roof. Ceiling under the FFU allocation = 1100 - 186.2 - 120 above the deck
# (ARM-INT scene.WALLS). ALLOCATION to FRM-ENC for the mounting; position chosen over the CUR hotplate/WIO side,
# off the PRS and the FFU centre.
CEIL_ABOVE_DECK = 1100.0 - 186.2 - 120.0
DET = dict(cx=150.0, cy=330.0, d=110.0, h=55.0)          # B13: photoelectric smoke detector, 4-wire 24 V, Form C relay
# B18 (PM decision on Q3, 2026-12-14: SF-13 must reach PLr d): a second, DIVERSE detector, fixed 57 °C + rate-of-rise
# heat detector with a mechanical NC contact, over the CUR hotplate (the cell's largest heat source), under the roof.
DET2 = dict(cx=275.0, cy=485.0, d=85.0, h=45.0)
# (125, 465) -> (275, 485): (125, 465) sat inside the FRM-ENC CUR plume canopy (x 60-220, y 420-550) on its roof relief
# vent; now 12.5 mm right of the canopy, still over the hotplate/rack area (PM decision Q10 on PR #56, 2026-12-14)
DETS = {"B13 smoke": DET, "B18 heat": DET2}
RESERVED = {   # FRM-BAS-R16 (layout.py UNDER_DECK) + legs (layout.py LEG_XY, 40 x 40, bracket toward x = 500)
    "WASTE": (25.0, 560.0, 325.0, 805.0), "VAC PUMP": (345.0, 600.0, 485.0, 800.0), "AIR": (800.0, 620.0, 975.0, 820.0),
    "leg FL": (230.0, 0.0, 310.0, 40.0), "leg FR": (730.0, 0.0, 810.0, 40.0),
    "leg BL": (230.0, 810.0, 310.0, 850.0), "leg BR": (730.0, 810.0, 810.0, 850.0),
    "ELC-IOB placeholder": (300.0, 60.0, 460.0, 200.0),
}

# --------------------------------------------------------------------------------------------- masses (R20), kg
MASS = {"PSUs": sum(v[6] for v in PSU.values()), "PNOZ m B0 + EF 8DI": 0.37, "contactors 6 x 3RT2016": 6 * 0.24,
        "relays K3 K4": 0.2, "inlet module EF12": 0.25, "fuse holders, blocks, terminals": 0.6,
        "enclosure 1.0 mm Al 5052 + lid + barrier": None, "operator panel box (printed PETG, SELV only) + devices": 0.55,
        "wet-side e-stop box (printed) + device": 0.15, "SF-13 detectors (2)": 0.25, "wiring and glands": 0.8, "fans": 0.1, "bulk capacitor": 0.1}
RHO_AL = 2.68e-6

# --------------------------------------------------------------------------------------------- cost (R20), USD
# (unit USD, qty, source). Search snapshots 2026-12-14 (PR body lists the links); others ESTIMATE, UNVERIFIED.
COST = {
    "Mean Well HRP-600-24": (130.0, 2, "ESTIMATE"),
    "Mean Well HDR-150-24": (35.0, 1, "ESTIMATE"),
    "Mean Well HDR-150-12": (35.0, 1, "ESTIMATE"),
    "Mean Well MDR-60-5": (25.0, 1, "ESTIMATE"),
    "Pilz PNOZmulti 2 m B0 (772100) incl. configurator": (760.0, 1, "Pilz e-shop bundle 772714 EUR 712.19 (search)"),
    "Siemens 3RT2016-1BB42 + varistor + 3RH2911 aux": (75.0, 6, "ESTIMATE"),
    "Finder 7S force-guided relay 24 V DC": (40.0, 2, "ESTIMATE"),
    "Schurter EF12 C20 inlet/filter/switch/breaker": (60.0, 1, "ESTIMATE"),
    "e-stop 2-ch + enclosure": (60.0, 2, "ESTIMATE"),
    "key selector 2NO+1NC+1NO, key out in AUTO": (70.0, 1, "ESTIMATE"),
    "3-position enabling device, 2 ch + monitor, 3 m cable, M12": (150.0, 1, "ESTIMATE (IDEC HE2B class)"),
    "pushbuttons/lamps (2 reset, 2 lamps, door request)": (18.0, 5, "ESTIMATE"),
    "fuse holders, ATO blocks, fuses": (120.0, 1, "ESTIMATE"),
    "terminals, DIN rail, ducts, glands, labels": (80.0, 1, "ESTIMATE"),
    "enclosure sheet parts (SendCutSend, 3 parts) + printed panel boxes": (95.0, 1, "ESTIMATE"),
    "fans 60 mm 24 V + guards/filters": (15.0, 2, "ESTIMATE"),
    "4700 uF bulk cap, 10 Ω 25 W bleeder, PTCs": (25.0, 1, "ESTIMATE"),
    "SF-13 B13 photoelectric smoke detector (4-wire, Form C relay)": (60.0, 1, "ESTIMATE"),
    "SF-13 B18 heat detector 57 °C fixed + rate-of-rise, NC contact": (30.0, 1, "ESTIMATE"),
    "Pilz PNOZmulti 2 input expansion PNOZ m EF 8DI (8 inputs)": (300.0, 1, "ESTIMATE, UNVERIFIED (PM Q3: second SF-13 channel)"),
    "wire, ferrules, connectors": (80.0, 1, "ESTIMATE"),
}
PLAN_ELECTRONICS = (1000.0, 1800.0)       # plan.md 9 "Electronics" line (PSUs, safety relay, e-stop, 4 PCBs x 2, PC, hubs, cabling)
