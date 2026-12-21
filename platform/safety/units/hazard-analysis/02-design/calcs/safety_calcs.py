#!/usr/bin/env python3
"""SAF-HAZ safety calculations (design stage).

Run:  python3 safety_calcs.py   (stdlib only). Output is copied into calcs/README.md.

Every input constant carries its source. Inputs marked ASSUMED are design assumptions that
the named owning unit must confirm; inputs marked UNVERIFIED need the named check.
"""
from __future__ import annotations

import math

# ---------------------------------------------------------------- physical data
# NIOSH Pocket Guide acetone https://www.cdc.gov/niosh/npg/npgd0004.html
ACETONE = dict(name="acetone", mw=58.08, vp_mmhg_20c=180.0, lel_pct=2.5, sg=0.79, ait_c=465.0)
# NIOSH Pocket Guide IPA https://www.cdc.gov/niosh/npg/npgd0359.html (LEL 2.0 %, VP 33 mmHg, sp.gr. 0.79)
IPA = dict(name="IPA", mw=60.1, vp_mmhg_20c=33.0, lel_pct=2.0, sg=0.79, ait_c=399.0)
# Auto-ignition temperatures: CAMEO Chemicals acetone 869 F = 465 C https://cameochemicals.noaa.gov/chemical/8
# and IPA 750 F = 399 C https://cameochemicals.noaa.gov/chemical/946
# S1813 solvent: PGMEA (CAS 108-65-6). Lowest published ignition temperature 315 C (Sigma-Aldrich SDS 484431,
# summarised at https://cameochemicals.noaa.gov/chemical/24058 = 354 C; Spectrum P1439 SDS gives 315-354 C
# https://www.spectrumchemical.com/MSDS/P1439_AGHS.pdf). The lowest value is used.
# UNVERIFIED: that S1813's carrier solvent is PGMEA -> read section 3 of the Dow SDS
# https://www.uni-muenster.de/imperia/md/content/mnf/s1813_photoresist_sds.pdf
S1813_AIT_C_UNVERIFIED = 315.0

R_L_ATM = 0.082057  # L·atm/(mol·K)
T_ROOM_K = 293.15   # 20 C, matches the NIOSH vapour-pressure temperature

# ---------------------------------------------------------------- cell geometry / plan.md inputs
CELL_MM = (1000, 850, 1100)          # plan.md SYS-001 footprint 850 x 1000, height 1100
WET_ZONE_MM = (330, 300)             # plan.md 3.1 WET x 0-330, y 550-850
EXTRACT_M3H = 120.0                  # plan.md WET-EXH-R02 >= 120 m3/h
FACE_VEL_MS = 0.4                    # plan.md WET-EXH-R01 >= 0.4 m/s, used as air speed over a spill pool
HEATER_CUTOFFS_C = {"CUR-HOT": 215.0}   # CUR-HOT-R01 v1.2 row 15 (was 220 C); one hotplate since ADR-0021 (CTS-HOT 180 C dropped)
CUR_HOT_OLD_CUTOFF_C = 220.0         # plan.md v1.1 CUR-HOT-R01, changed at the SAF-HAZ review (2026-12-14)

# ---------------------------------------------------------------- pressure and handling inputs (SAF-HAZ review)
AIR_SUPPLY_BAR_G = 5.0               # ICD-07 §7.1: 5.0 bar(g) customer supply at the cell inlet (ADR-0017)
POT_SET_BAR_G = 0.5                  # WET-BNC-R02 pressure pot <= 0.5 bar
POT_RELIEF_BAR_G = 0.7               # ICD-07 §7.5 relief valve <= 0.7 bar(g) (Project Manager decision 2026-12-14)
CELL_MASS_KG = 170.0                 # SYS-024 (ADR-0017)
PRS_STATION_KG = 30.0                # PRS-MFR-R07 unit (granite + bridge); loaded station 34.74 kg (ICD-01)
FRAME_ENC_KG = 32.2 + 23.8           # FRM-BAS C3 (03-review) + FRM-ENC high line of the PGM-REQ mass roll-up
# NIOSH lifting equation load constant 23 kg (51 lb): the recommended weight limit under ideal conditions
# (Applications Manual for the Revised NIOSH Lifting Equation, DHHS (NIOSH) 94-110, https://www.cdc.gov/niosh/docs/94-110/)
NIOSH_LC_KG = 23.0

# ---------------------------------------------------------------- inventory (ASSUMED; owners WET-BNC/WET-EXH/CTS-SPN/PRC-RCP)
# stream: oxidiser (CAN + HNO3), iodide (KI/I2), solvent (acetone, IPA, EBR), aqueous (DI + rinse), resist
INVENTORY_ML = [
    # (item, stream, volume_ml, counts_toward_1L_solvent_limit)
    ("Au etch KI/I2 supply bottle", "iodide", 250, False),
    ("Cr etch CAN/HNO3 supply bottle", "oxidiser", 250, False),
    ("acetone supply bottle (strip)", "solvent", 250, True),
    ("IPA supply bottle (rinse)", "solvent", 250, True),
    ("EBR solvent, coat station (PGMEA-based, CTS-SPN-R04 v1.2)", "solvent", 50, True),
    ("DI water supply", "aqueous", 1000, False),
    ("S1813 resist syringe", "resist", 30, False),
    ("waste: iodide", "iodide", 500, False),
    ("waste: Cr etch", "oxidiser", 500, False),
    # Solvent waste: one 237 ml (8 oz) HDPE wide-mouth jar, Berlin Packaging PLD-06536 (WET-EXH bom EXH-BOT-SW; owner
    # decision 2026-12-21 on PR #114, MCORE-61). Counted at its brim volume; the SF-07 float stops dispense at 200 ml.
    ("waste: solvent (237 ml jar, counted brimful)", "solvent", 237, True),
    # PRC-RCP Q16/Q11 (MCORE-276, PGM-REQ catch-up 2026-12-21): the CTS-SPN 60 ml waste bottle (EBR + resist spin-off,
    # CTS-SPN-R12) is solvent too; it sits in its own PP cup on the coat station (CTS-SPN M11, 103 ml), not in WET.
    ("waste: CTS spin-off (EBR + resist, CTS-SPN-R12)", "cts-waste", 60, True),
    ("waste: aqueous rinse", "aqueous", 1000, False),
]
# per-wafer use from the PRC-RCP recipe (prc_calcs.py: WET-BNC 4.3 acetone 2 x 3 ml + IPA chase 4 ml; CTS-SPN 4.2
# resist 2 ml static dispense + EBR 0.5 ml). Etch volumes stay the WET-BNC-R02 upper value (not used in calc 1).
# Until 2026-12-21 this was ASSUMED at acetone 15 + IPA 10 + EBR 2 = 27 ml (PRC-RCP has confirmed 10 + 2.5 ml).
PER_WAFER_ML = {"acetone": 2 * 3.0, "IPA": 4.0, "resist": 2.0, "EBR": 0.5, "Au etch": 2 * 5, "Cr etch": 2 * 5}
SOL_WASTE_JAR_ML = 237      # brim volume of the WET solvent waste jar
SOL_WASTE_FLOAT_ML = 200    # SF-07 float level in the jar (WET-EXH design 6): dispense stops here
CTS_WASTE_ML = 60           # CTS-SPN-R12 waste bottle
RUN_WAFERS = 10             # one run = the SYS-012 10-wafer campaign; the jars are emptied after every run (SOP S2)

# ---------------------------------------------------------------- response-time budget (ms)
# SYS-016 / ELC-PWR-R04: <= 100 ms from door open / e-stop to power removed.
BUDGET_MS = [
    ("coded door switch OSSD off (allocation; vendor datasheet to confirm, UNVERIFIED)", 30),
    ("safety relay release (allocation; Pilz PZE X4 class lists 30 ms typ / 50 ms max, model TBD by ELC-PWR)", 50),
    ("motor driver enable -> outputs off (FW-MOT-R05 <= 1 ms)", 1),
    ("DC rail contactor / SSR drop-out (allocation, UNVERIFIED)", 15),
]

# ---------------------------------------------------------------- film stack (plan.md 1.3, owner decision 2)
AU_NM, CR_NM = 200, 10
FIELD_DIAM_MM = 100   # whole wafer, worst case (patterning field is 50 x 50 mm)
RHO_AU, RHO_CR = 19.3, 7.19  # g/cm3, CRC Handbook of Chemistry and Physics


def epa_pool_evap_g_s(mw: float, vp_mmhg: float, area_m2: float, u_ms: float, t_k: float) -> float:
    """EPA RMP Offsite Consequence Analysis Guidance (EPA 550-B-99-009, 2009 ed.), pool evaporation:
    QR[lb/min] = 0.284 * u^0.78 * MW^(2/3) * A[ft2] * VP[mmHg] / (82.05 * T[K]).
    https://www.epa.gov/sites/production/files/2013-11/documents/oca-chps.pdf
    UNVERIFIED transcription: check the coefficient against section 7.2.3 / appendix D of the PDF.
    """
    area_ft2 = area_m2 * 10.7639
    qr_lb_min = 0.284 * u_ms ** 0.78 * mw ** (2 / 3) * area_ft2 * vp_mmhg / (82.05 * t_k)
    return qr_lb_min * 453.592 / 60.0


def main() -> None:
    out = []
    p = out.append

    # 1. Solvent inventory vs SAF-HAZ-R05
    solvent = sum(v for _, _, v, c in INVENTORY_ML if c)
    p("## 1. Solvent inventory (SAF-HAZ-R05, limit 1000 ml incl. waste)")
    for item, stream, v, c in INVENTORY_ML:
        if c:
            p(f"  {item:45s} {v:5d} ml")
    p(f"  every solvent bottle and both solvent wastes full to the brim at once: {solvent} ml -> "
      f"{'PASS' if solvent <= 1000 else 'FAIL'} without any SOP rule (margin {1000 - solvent} ml)")
    at_float = solvent - SOL_WASTE_JAR_ML + SOL_WASTE_FLOAT_ML
    p(f"  same with the WET solvent waste at its SF-07 float level ({SOL_WASTE_FLOAT_ML} ml): {at_float} ml")
    # Refill rule (SOP S1 step 0, PRC-RCP Q11): both solvent wastes are emptied at every solvent supply refill. Waste
    # only fills from what was dispensed since, so supply + waste never exceeds the supplies as loaded plus the
    # resist barrel (S1813 is PGMEA-carried, counted whole).
    supplies = sum(v for i, st, v, c in INVENTORY_ML if c and not i.startswith("waste"))
    resist = sum(v for _, st, v, _ in INVENTORY_ML if st == "resist")
    managed = supplies + resist
    p(f"  with the refill rule (supplies full, wastes emptied, + {resist} ml resist barrel): {managed} ml -> "
      f"{'PASS' if managed <= 1000 else 'FAIL'} (margin {1000 - managed} ml)")
    wet_per_wafer = PER_WAFER_ML["acetone"] + PER_WAFER_ML["IPA"]
    cts_per_wafer = PER_WAFER_ML["resist"] + PER_WAFER_ML["EBR"]
    wet_run, cts_run = wet_per_wafer * RUN_WAFERS, cts_per_wafer * RUN_WAFERS
    p(f"  fill per {RUN_WAFERS}-wafer run (PRC-RCP recipe): WET solvent waste {wet_per_wafer:.0f} ml/wafer -> {wet_run:.0f} ml "
      f"vs float {SOL_WASTE_FLOAT_ML} ml / brim {SOL_WASTE_JAR_ML} ml -> {'PASS' if wet_run <= SOL_WASTE_FLOAT_ML else 'FAIL'} "
      f"(margin {SOL_WASTE_FLOAT_ML - wet_run:.0f} ml to the float = {(SOL_WASTE_FLOAT_ML - wet_run) / wet_per_wafer:.0f} wafers; "
      f"{wet_run / SOL_WASTE_JAR_ML:.0%} of the jar)")
    p(f"  fill per {RUN_WAFERS}-wafer run: CTS waste {cts_per_wafer:.1f} ml/wafer -> {cts_run:.0f} ml vs {CTS_WASTE_ML} ml -> "
      f"{'PASS' if cts_run <= CTS_WASTE_ML else 'FAIL'}")
    old_wet = 15 + 10
    p(f"  check at the old ASSUMED {old_wet} ml/wafer: {old_wet * RUN_WAFERS} ml per run > {SOL_WASTE_FLOAT_ML} ml: the SF-07 float "
      f"would stop dispense after {SOL_WASTE_FLOAT_ML // old_wet} wafers (hardware), never an overflow")
    p(f"  rule: empty both solvent wastes at the end of every {RUN_WAFERS}-wafer run (SOP S2) and at every solvent refill "
      f"(SOP S1 step 0); acetone supply lasts {250 / PER_WAFER_ML['acetone']:.0f} wafers, IPA {250 / PER_WAFER_ML['IPA']:.0f}")

    # 2. Secondary containment vs SYS-017 / WET-EXH-R03 and segregation (R08)
    p("\n## 2. Secondary containment (SYS-017 >= 110 % of all liquid; R08 one compartment per stream)")
    streams: dict[str, int] = {}
    for _, s, v, _ in INVENTORY_ML:
        streams[s] = streams.get(s, 0) + v
    total = sum(streams.values())
    for s, v in streams.items():
        p(f"  compartment {s:9s}: liquid {v:5d} ml -> needs >= {math.ceil(v * 1.1):5d} ml")
    p(f"  TOTAL liquid {total} ml -> containment >= {math.ceil(total * 1.1)} ml")
    area = WET_ZONE_MM[0] * WET_ZONE_MM[1] / 1e6
    p(f"  if all trays share the WET footprint {WET_ZONE_MM[0]} x {WET_ZONE_MM[1]} mm ({area:.3f} m2): "
      f"min wall height {total * 1.1 / 1e6 / area * 1000:.1f} mm (before compartment walls)")

    # 3. Solvent vapour: spill evaporation diluted by extraction (R09)
    p("\n## 3. Solvent vapour dilution (SAF-HAZ-R09, <= 25 % LEL in the exhaust)")
    q_l_s = EXTRACT_M3H * 1000 / 3600
    pool_area = area  # spill spreads over the whole wet tray: worst case for evaporation
    vm = R_L_ATM * T_ROOM_K  # L/mol at 1 atm
    for chem in (ACETONE, IPA):
        for factor in (1.0, 3.0):
            g_s = epa_pool_evap_g_s(chem["mw"], chem["vp_mmhg_20c"], pool_area, FACE_VEL_MS, T_ROOM_K) * factor
            vap_l_s = g_s / chem["mw"] * vm
            pct = vap_l_s / (q_l_s + vap_l_s) * 100
            lel_frac = pct / chem["lel_pct"] * 100
            p(f"  {chem['name']:7s} x{factor:.0f} evap: {g_s:.3f} g/s -> {pct:.3f} % vol = {lel_frac:5.1f} % LEL "
              f"-> {'PASS' if lel_frac <= 25 else 'FAIL'}")
        mass = 250 * chem["sg"]
        g_s = epa_pool_evap_g_s(chem["mw"], chem["vp_mmhg_20c"], pool_area, FACE_VEL_MS, T_ROOM_K)
        p(f"  {chem['name']:7s} 250 ml bottle ({mass:.0f} g) evaporates in ~{mass / g_s / 60:.0f} min at x1")
    # No-extraction case: why ignition-source exclusion (R05) is still required
    cell_l = CELL_MM[0] * CELL_MM[1] * CELL_MM[2] / 1e6
    vap_l = 250 * ACETONE["sg"] / ACETONE["mw"] * vm
    p(f"  extraction FAILED: 250 ml acetone -> {vap_l:.0f} L vapour; mixed into the whole cell ({cell_l:.0f} L) "
      f"= {vap_l / cell_l * 100:.1f} % vol vs LEL {ACETONE['lel_pct']} % -> flammable; mitigation is SF-05/SF-06 "
      f"(heaters off, alarm) + no ignition sources in WET zone (R05), not dilution")
    # normal process
    puddle_g_s = 5 * ACETONE["sg"] / 60
    p(f"  normal process: 5 ml acetone puddle evaporated in 60 s = {puddle_g_s:.3f} g/s "
      f"-> {puddle_g_s / ACETONE['mw'] * vm / q_l_s * 100 / ACETONE['lel_pct'] * 100:.1f} % LEL")

    # 4. Heater cutoff vs AIT (R10)
    p("\n## 4. Heater cutoff vs auto-ignition (SAF-HAZ-R10, margin >= 100 C)")
    lowest = min(ACETONE["ait_c"], IPA["ait_c"], S1813_AIT_C_UNVERIFIED)
    for h, c in HEATER_CUTOFFS_C.items():
        m = lowest - c
        p(f"  {h}: cutoff {c:.0f} C, lowest AIT {lowest:.0f} C (PGMEA in S1813) -> margin {m:.0f} C "
          f"-> {'PASS' if m >= 100 else 'FAIL'}")
    m = lowest - CUR_HOT_OLD_CUTOFF_C
    p(f"  (CUR-HOT at the v1.1 cutoff {CUR_HOT_OLD_CUTOFF_C:.0f} C would give {m:.0f} C -> FAIL; changed to 215 C)")
    p("  EBR solvent is PGMEA-based (CTS-SPN-R04): its AIT is the 315 C already used as the lowest value")
    p(f"  acetone AIT {ACETONE['ait_c']:.0f} C, IPA AIT {IPA['ait_c']:.0f} C (CAMEO)")

    # 5. Interlock response budget (R07, SYS-016)
    p("\n## 5. Stop response-time budget (SYS-016 / ELC-PWR-R04 <= 100 ms)")
    tot = 0
    for name, ms in BUDGET_MS:
        tot += ms
        p(f"  {ms:4d} ms  {name}")
    p(f"  TOTAL {tot} ms -> {'PASS' if tot <= 100 else 'FAIL'} (margin {100 - tot} ms); measured at M3/M5 by IT-01..IT-03")

    # 6. Metal removed per wafer (waste characterisation)
    p("\n## 6. Metal dissolved into waste per wafer (worst case: full 100 mm wafer etched)")
    a_cm2 = math.pi * (FIELD_DIAM_MM / 20) ** 2
    au_mg = a_cm2 * AU_NM * 1e-7 * RHO_AU * 1000
    cr_mg = a_cm2 * CR_NM * 1e-7 * RHO_CR * 1000
    p(f"  area {a_cm2:.1f} cm2 -> Au {au_mg:.1f} mg into iodide waste, Cr {cr_mg:.2f} mg into Cr-etch waste")
    p(f"  per 10-run campaign: Au <= {au_mg * 10:.0f} mg, Cr <= {cr_mg * 10:.1f} mg")

    # 7. Stored pressure (P-01, P-03; SOP S6)
    p("\n## 7. Stored pressure: customer air and the wet pressure pot")
    p(f"  air supply {AIR_SUPPLY_BAR_G} bar(g) from the customer (ICD-07); the lockable inlet shut-off isolates and vents "
      "the cell side (lockout/tagout point, SOP S6)")
    p(f"  pressure pot set {POT_SET_BAR_G} bar(g), relief <= {POT_RELIEF_BAR_G} bar(g): relief / set = "
      f"{POT_RELIEF_BAR_G / POT_SET_BAR_G:.2f} (opens only on regulator failure); "
      f"the 5 bar header can reach the pot only through the regulator -> relief must pass the regulator's full flow "
      "(WET-BNC to size, UNVERIFIED)")

    # 8. Moving and lifting (S-03, S-04; SOP S7)
    p("\n## 8. Moving and lifting (NIOSH load constant 23 kg per person, ideal conditions)")
    for name, kg in (("complete cell (SYS-024 cap)", CELL_MASS_KG), ("frame + enclosure, stations removed", FRAME_ENC_KG),
                     ("PRS station (PRS-MFR unit)", PRS_STATION_KG)):
        n = math.ceil(kg / NIOSH_LC_KG)
        p(f"  {name}: {kg:.1f} kg -> >= {n} people at <= {NIOSH_LC_KG:.0f} kg each")
    p("  -> the complete cell is never lifted by hand: stations out first, then a 3-person frame lift, or a "
      "lift table / pallet jack (SOP S7)")

    print("\n".join(out))


if __name__ == "__main__":
    main()
