#!/usr/bin/env python3
"""Cell mass roll-up against SYS-024 (PGM-REQ, gap G-18).

Sums the mass of every unit of one cell. A line is
  DESIGN    read from the unit's own 02-design files (CAD masses, design calcs, BOM), parsed at run time so a
            design change shows up here on the next run (the script stops if a source no longer parses);
  ESTIMATE  no design yet: a mass budget from plan.md / an ICD, or an allowance computed below (UNVERIFIED).
  CAP       a design-to-mass allocation set by ADR-0017 (scenario (c) of mass_reduction_study.md) that the owning
            unit must meet; replaced by the design value when that unit passes 02-design.
Each line has a low and a high value. The verdict uses the high value (conservative).

The lines are built first as the v1.1 baseline (BASELINE_V11, the input of mass_reduction_study.py), then the owner
decision of 2026-12-14 (ADR-0017: scenario (c), hybrid enclosure panels, compressor off the cell, design-to-mass
caps) is applied to give LINES, which this roll-up reports.

Checks: cell total vs SYS-024 (≤ 170 kg, plan.md v1.2 section 4, ADR-0017; was 130 kg); PRS-MFR vs PRS-MFR-R07 (≤ 30 kg);
FRM-BAS vs FRM-BAS-R12 (≤ 32 kg); loaded PRS station vs ICD-01 §1.3 (≤ 35 kg) and the 35.1 kg FRM-BAS R10 limit (C4b).

Run:  python3 00-program/requirements/calcs/mass_rollup.py   -> writes mass_rollup.md next to this file
Stdlib only. Do not edit mass_rollup.md by hand.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]

SYS_024_KG = 170.0     # SYS-024, plan.md v1.2 section 4 (owner decision 34, 2026-12-14, ADR-0017; was 130 kg)
PRS_MFR_R07_KG = 30.0  # PRS-MFR-R07, plan.md 6.1 (owner decision 23)
FRM_BAS_R12_KG = 32.0  # FRM-BAS-R12, FRM-BAS 01-requirements
FRM_BAS_PRS_LIMIT_KG = 35.1  # FRM-BAS 02-design/calcs/results.md C4b: PRS mass at the R10 0.30 mm limit
ICD01_PRS_KG = 35.0          # ICD-01 §1.3 loaded PRS station (PRS-MFR design rev. B, under C4b)

MFR = ROOT / "stations/precision-station/units/metrology-frame/02-design/calcs/budgets_results.md"
D7 = HERE / "plan_v1_1_calcs.out.txt"
CXY = ROOT / "stations/precision-station/units/coarse-xy-stage/02-design/cad/parts.json"
FST = ROOT / "stations/precision-station/units/fine-stage/02-design/calcs/fst_calcs_output.txt"
OPT = ROOT / "stations/precision-station/units/microscope/02-design/calcs/mass_heat.md"
BAS = ROOT / "platform/frame-enclosure/units/base-frame/02-design/calcs/results.md"
BAS_CAD = ROOT / "platform/frame-enclosure/units/base-frame/02-design/cad"
MCB = ROOT / "platform/electronics/units/motion-controllers/02-design/calcs/v4_board_facts.md"

LINES: list[dict] = []
NOTES: list[str] = []


def rel(p: Path) -> str:
    return str(p.relative_to(ROOT))


def grab(path: Path, pattern: str) -> float:
    m = re.search(pattern, path.read_text())
    if not m:
        sys.exit(f"mass_rollup: pattern {pattern!r} not found in {rel(path)}; update the parser")
    return float(m.group(1).replace(" ", ""))


def line(unit: str, item: str, low: float, high: float, kind: str, source: str, zone: str = "") -> None:
    LINES.append(dict(unit=unit, item=item, low=low, high=high, kind=kind, source=source, zone=zone))


# ===========================================================================================
# DESIGN lines (units with a passed 02-design gate)
# ===========================================================================================
sys.path.insert(0, str(ROOT / "platform/frame-enclosure/units/base-frame/04-build/calcs"))
from qualification import base as bas
line("FRM-BAS", "2020 grid, deck, pedestal, feet, hardware and bonds", bas, bas, "DESIGN",
     "platform/frame-enclosure/units/base-frame/04-build/calcs/qualification.py gross stock bound")

# PRS-MFR, v1.1 baseline as recorded by the study (PR #7 design 24.30 kg + D7 taller columns 2.37 kg; low drops the
# 1.70 kg stage base plate). Frozen here so the study stays as made; the rev. B design value replaces it below
# (after BASELINE_V11), read from the unit's budgets_results.md.
MFR_V11_LOW, MFR_V11_HIGH = 24.97, 26.67
line("PRS-MFR", "granite, bridge (taller columns), isolation tray, kinematic seats", MFR_V11_LOW, MFR_V11_HIGH, "DESIGN",
     f"PR #7 R07 (24.30) + `{rel(D7)}` D7 (+2.37); low drops the 1.70 kg stage base plate that ICD-08 replaced by the "
     "CXY base plate (v1.1 baseline)", "PRS")

cxy = json.loads(CXY.read_text())["parts"]
cxy_made = sum(p["mass_g"] * p["qty"] for n, p in cxy.items() if n != "cxy_magnet_jig") / 1000
line("PRS-CXY", "made parts (base, cross, top plates, holders, brackets, stops, chain brackets)", cxy_made, cxy_made,
     "DESIGN", f"`{rel(CXY)}` (CadQuery volume × density; magnet jig excluded, assembly tool)", "PRS")

fst = grab(FST, r"total (\d+) g\s+\(R11") / 1000
line("PRS-FST", "fine stage (3 × NEMA 17, base frame, arms, PCBs)", fst, fst, "DESIGN",
     f"`{rel(FST)}` H (R11)", "PRS")

opt = grab(OPT, r"Total on the bridge\*\* \| \*\*([\d ]+)\*\*") / 1000
line("PRS-OPT", "microscope body, objective, tube lens, camera, illuminator", opt, opt, "DESIGN",
     f"`{rel(OPT)}` (made parts from CAD, COTS UNVERIFIED)", "PRS")

# ===========================================================================================
# ESTIMATE lines. Budgets from plan.md / ICDs where they exist, else allowances (A-n below).
# ===========================================================================================
line("PRS-CXY", "2 × 50 mm ballscrew stages (rated ≥ 4.9 kg) + cables, drag chains, encoder boards, fasteners",
     2 * 0.35 + 0.06 + 0.05, 2 * 0.50 + 0.12 + 0.10, "ESTIMATE",
     "PRS-CXY `02-design/calcs/cxy_budgets_results.md` §1: stage 0.35–0.50 kg each (UNVERIFIED), cables 0.06–0.12; "
     "allowance A-1 for fasteners, dowels, magnets 0.05–0.10", "PRS")
line("PRS-CHK", "vacuum chuck incl. fitting", 0.09, 0.09, "ESTIMATE", "PRS-CHK-R02 ≤ 90 g (budget)", "PRS")
line("PRS-DCK", "tool dock (without tool)", 0.50, 0.50, "ESTIMATE",
     "PRS-MFR budgets: dock + tool 0.75 kg allocation, less one tool 0.25 kg (ICD-02 §2.3)", "PRS")
line("PRS-T1S/T2P/T3D/T4N", "4 process tools (in the dock, the rack or on the arm)", 0.12 + 3 * 0.25, 0.12 + 3 * 0.25,
     "ESTIMATE", "PRS-T1S-R09 ≤ 120 g; others ≤ 250 g each incl. tool plate (ICD-02 §2.3)")
line("ARM-INT", "reBot B601-DM arm", 4.7, 4.7, "ESTIMATE", "Seeed product page ≈ 4.7 kg (UNVERIFIED; weigh on receipt)")
line("ARM-INT", "arm riser above the FRM-BAS pedestal", 0.5, 1.5, "ESTIMATE", "allowance A-2 (riser TBD-ARM-INT, ICD-01 §1.3)")
line("ARM-ATC", "tool-changer master + adapter", 0.35, 0.35, "ESTIMATE", "ICD-04: ≤ 350 g (ARM-INT-R08)")
line("ARM-WEE", "wafer end effector (a tool)", 0.25, 0.25, "ESTIMATE", "≤ 250 g incl. tool plate (ICD-02 §2.3, ICD-04)")
line("ARM-RCK", "tool rack", 4.0, 4.0, "ESTIMATE", "ICD-01 §1.3 RCK zone ≤ 4 kg (proposed allocation)")
line("WIO-CAS/WIO-PAL", "cassette load port + prealigner", 5.0, 5.0, "ESTIMATE", "ICD-01 §1.3 WIO zone ≤ 5 kg")
line("CTS-SPN/CTS-HOT", "spin coater + bake hotplate", 8.0, 8.0, "ESTIMATE", "ICD-01 §1.3 CTS zone ≤ 8 kg")
line("WET-BNC", "wet bench: spin processor, bowl, valves, pressure pot, empty bottles", 12.0, 12.0, "ESTIMATE",
     "ICD-01 §1.3 WET zone ≤ 12 kg")
line("CUR-HOT", "cure hotplate", 5.0, 5.0, "ESTIMATE", "ICD-01 §1.3 CUR zone ≤ 5 kg")
line("FDR-TAP/TRY/UPC", "6 feeders, tray holder, up-camera", 6.0, 6.0, "ESTIMATE", "ICD-01 §1.3 FDR zone ≤ 6 kg")

# --- FRM-ENC (allowance A-3): polycarbonate panels from FRM-ENC-R01, cage from PGM-BOM A9 ----------------
sys.dont_write_bytecode = True
sys.path.insert(0, str(BAS_CAD))
import layout as LY  # noqa: E402  FRM-BAS deck height

H_ENC = 1100.0 - LY.Z_DECK_TOP                       # SYS-001 1100 mm above bench, minus deck top (FRM-BAS C2)
A_SIDES = 2 * (1000 + 850) * H_ENC / 1e6             # m², 4 walls incl. doors (FRM-BAS-R01 footprint)
A_TOP = (1000 * 850 - 300 * 300) / 1e6               # m², top less the ~300 × 300 FFU (FRM-ENC-R03)
RHO_PC = 1200.0                                      # kg/m³, polycarbonate (typical, UNVERIFIED for the sheet bought)
pc = [(A_SIDES + A_TOP) * t / 1000 * RHO_PC for t in (4.0, 6.0)]   # FRM-ENC-R01 v1.1: 4–6 mm (baseline)
TW6_KG_M2 = 1.3                                      # 6 mm two-wall PC, kg/m² (mass_reduction_study M-1, UNVERIFIED)
WET_WINDOW_M2 = 0.30                                 # clear window in the wet-side door (study M-3, assumption)
EDGE_KG = 0.3                                        # flute sealing profile/tape (study M-4, assumption)
A_FRONT = 1000 * H_ENC / 1e6                         # m², front wall (the two doors)
A_CLEAR = A_FRONT + WET_WINDOW_M2                    # 4 mm solid PC (FRM-ENC-R01 v1.2)
A_TWIN = A_SIDES + A_TOP - A_CLEAR                   # 6 mm two-wall PC (FRM-ENC-R01 v1.2)
pc_hybrid = A_CLEAR * 4.0 / 1000 * RHO_PC + A_TWIN * TW6_KG_M2 + EDGE_KG
CAGE_M = 14.0                                        # m of 2020, PGM-BOM allowances.md A9
KG_M_2020 = 0.50                                     # Misumi HFS5-2020 catalogue, 0.50 kg/m
cage = CAGE_M * KG_M_2020
line("FRM-ENC", f"polycarbonate panels and doors, {A_SIDES + A_TOP:.2f} m² at 4–6 mm", pc[0], pc[1], "ESTIMATE",
     f"allowance A-3: FRM-ENC-R01 thickness, wall height {H_ENC:.0f} mm, ρ {RHO_PC:.0f} kg/m³")
line("FRM-ENC", f"2020 cage, {CAGE_M:.0f} m", cage, cage * 1.2, "ESTIMATE",
     "PGM-BOM allowances.md A9 length × 0.50 kg/m (Misumi HFS5-2020); high +20 % for brackets and fasteners")
line("FRM-ENC", "HEPA H13 FFU ~300 × 300", 4.0, 8.0, "ESTIMATE", "allowance A-4 (no FFU chosen)")
line("FRM-ENC", "hinges, latches, safety switches, LED strip, sensors, film", 1.0, 2.0, "ESTIMATE", "allowance A-5")

# --- WET-EXH (allowance A-6) ----------------------------------------------------------------------------
line("WET-EXH", "wet sub-enclosure, inline fan Ø100, in-cell duct, PP containment tray, 3 empty waste bottles, sensors",
     5.0, 10.0, "ESTIMATE", "allowance A-6")

# --- electronics (allowance A-7) ------------------------------------------------------------------------
line("ELC-PWR", "PSUs (24 V 600 W + 24 V 500 W + 12 V + 5 V), inlet/filter, safety relay, e-stop, DIN rail, terminals",
     4.0, 7.0, "ESTIMATE", "allowance A-7")
line("ELC-PWR (PC)", "orchestrator PC (mini PC) + USB hubs", 1.0, 2.0, "ESTIMATE",
     "allowance A-7; plan.md 9 Electronics lists the PC, no unit owns its mass")
line("ELC-MCB", "2 motion boards (rev B) + tray + 5 encoder splitter boards", 0.3, 0.6, "ESTIMATE", "allowance A-7")
line("ELC-IOB", "station I/O board", 0.2, 0.4, "ESTIMATE", "allowance A-7")
line("ELC-TMB", "test and measurement board + relay matrix", 0.2, 0.4, "ESTIMATE", "allowance A-7")

# --- utilities and cabling (allowances A-8, A-9) --------------------------------------------------------
line("Utilities (ICD-07, under deck)", "vacuum pump, compressor, regulator/filter/dryer, 1 L buffer, manifolds, valves",
     6.0, 13.0, "ESTIMATE", "allowance A-8; ICD-07 places these under the deck (supply side FRM-BAS), not in R12")
line("Cell wiring", "cables, tubing, fittings, cable ducts across the cell", 2.0, 5.0, "ESTIMATE", "allowance A-9")

line("FW-*, SW-*, PRC-*, SAF-HAZ, PGM-*", "no hardware", 0.0, 0.0, "DESIGN", "units without physical parts")

# ===========================================================================================
# Owner decision 34 (2026-12-14), ADR-0017: scenario (c) of mass_reduction_study.md
# ===========================================================================================
BASELINE_V11 = [dict(l) for l in LINES]   # input of mass_reduction_study.py (the study is made against it)

# (unit, item prefix) -> (new item text or None, low, high, kind, source)
DECISION = {
    ("FRM-ENC", "polycarbonate"): (
        f"panels and doors: 4 mm solid PC on the doors and wet-door window ({A_CLEAR:.2f} m²), 6 mm two-wall PC "
        f"elsewhere ({A_TWIN:.2f} m²), flutes sealed", pc_hybrid, pc_hybrid, "ESTIMATE",
        f"FRM-ENC-R01 v1.2 (ADR-0017, study ENC-2): 4 mm × {RHO_PC:.0f} kg/m³, two-wall {TW6_KG_M2} kg/m² (M-1), "
        f"window {WET_WINDOW_M2} m² (M-3), sealing {EDGE_KG} kg (M-4); UNVERIFIED"),
    ("FRM-ENC", "HEPA"): (None, 2.0, 3.5, "CAP", "ADR-0017 cap 3.5 kg (study ENC-5); FRM-ENC-R03 still met by test"),
    ("ARM-INT", "arm riser"): (None, 0.5, 0.8, "CAP", "ADR-0017 cap 0.8 kg, hollow 6061 section (study ARM-1)"),
    ("WET-EXH", "wet sub-enclosure"): (None, 5.0, 7.0, "CAP", "ADR-0017 cap 7 kg (study WEX-1); low end of A-6 kept"),
    ("ELC-PWR", "PSUs"): (None, 3.5, 5.0, "CAP", "ADR-0017 cap 5 kg (study ELC-1)"),
    ("ELC-PWR (PC)", "orchestrator"): (None, 0.7, 1.0, "CAP", "ADR-0017 cap 1 kg, mini PC (study ELC-2)"),
    ("Utilities (ICD-07, under deck)", "vacuum pump"): (
        "vacuum pump, inlet shut-off, 5 µm filter, 1 L buffer, manifolds, valves (compressor off the cell)", 3.0, 6.0,
        "ESTIMATE", "allowance A-8 less the 3–7 kg compressor (ADR-0017, study UTL-1); ICD-07 §7.5 v1.2"),
}
for (u, pre), (item, lo_, hi_, kind_, src) in DECISION.items():
    hit = [l for l in LINES if l["unit"] == u and l["item"].startswith(pre)]
    if len(hit) != 1:
        sys.exit(f"mass_rollup: decision line {u!r} / {pre!r} matched {len(hit)} lines; update the key")
    hit[0].update(low=lo_, high=hi_, kind=kind_, source=src, **({"item": item} if item else {}))
# Owner decision 38 (2026-12-14), ADR-0021: one hotplate. CUR-HOT does soft bake and cure; CTS-HOT dropped, so the
# CTS zone holds the spin coater only (ICD-01 §1.3: 8 -> 5 kg; ADR-0021 H6, hotplate share 3 kg ASSUMPTION).
for (u, pre), (unit_, item, lo_, hi_, src) in {
    ("CTS-SPN/CTS-HOT", "spin coater"): ("CTS-SPN", "spin coater (no hotplate since ADR-0021)", 5.0, 5.0,
                                         "ICD-01 §1.3 CTS zone ≤ 5 kg (was 8 kg with the bake hotplate; ADR-0021 H6)"),
    ("CUR-HOT", "cure hotplate"): ("CUR-HOT", "hotplate, soft bake + cure (ADR-0021)", 5.0, 5.0,
                                   "ICD-01 §1.3 CUR zone ≤ 5 kg"),
}.items():
    hit = [l for l in LINES if l["unit"] == u and l["item"].startswith(pre)]
    if len(hit) != 1:
        sys.exit(f"mass_rollup: ADR-0021 line {u!r} / {pre!r} matched {len(hit)} lines; update the key")
    hit[0].update(unit=unit_, item=item, low=lo_, high=hi_, source=src)
# ELC-PWR design (MCORE-48, PR #54): read from its calc L. Owner decision Q1 (2026-12-14): ADR-0017 amendment note 1,
# ELC-PWR cap 5 -> 10 kg (the ELC-1 cap left out the mains enclosure, contactors and operator devices).
PWR = ROOT / "platform/electronics/units/power-safety/02-design/calcs/pwr_calcs_output.txt"
pwr_kg = grab(PWR, r"L1 R20 unit mass <= 10 kg[^\n]*?\(([\d.]+) kg")
pwr_line = [l for l in LINES if l["unit"] == "ELC-PWR" and l["item"].startswith("PSUs")]
if len(pwr_line) != 1:
    sys.exit("mass_rollup: ELC-PWR line not found; update the key")
pwr_line[0].update(low=pwr_kg, high=pwr_kg, kind="DESIGN",
                   item="power enclosure, 5 PSUs, inlet, safety controller + expansion, 6 contactors, operator panel, "
                        "wet-side e-stop, 2 SF-13 detectors",
                   source=f"`{rel(PWR)}` calc L; cap 10 kg (ADR-0017 amendment note 1, owner decision Q1 2026-12-14)")
NOTES.append(f"ELC-PWR: design {pwr_kg:.2f} kg against the amended 10 kg cap (ADR-0017 amendment note 1, owner "
             "decision Q1 on the ELC-PWR design review, [MCORE-48](https://plane.raybello.com/voltpak/browse/MCORE-48/)); "
             "was a 3.5–5.0 kg CAP line.")
# FRM-ENC design (MCORE-47, PR #56): Project Manager decision Q1 (2026-12-14): allocation 23.8 -> 26.0 kg (FRM-ENC-R11),
# design 25.84 kg (enc_calcs M3). The four FRM-ENC allowance/CAP lines become one line: low = design, high = allocation.
ENC = ROOT / "platform/frame-enclosure/units/enclosure/02-design/calcs/enc_calcs_output.txt"
enc_kg = grab(ENC, r"M3\s+enclosure total ([\d.]+) kg")
enc_lines = [l for l in LINES if l["unit"] == "FRM-ENC"]
if len(enc_lines) != 4:
    sys.exit(f"mass_rollup: expected 4 FRM-ENC lines, found {len(enc_lines)}; update the key")
enc_prev = sum(l["high"] for l in enc_lines)
enc_lines[0].update(low=enc_kg, high=39.4, kind="DESIGN",
                    item="cage, panels and doors, H13 FFU, guard locks, CUR canopy, skirt, sensors, lights, film",
                    source=f"`{rel(ENC)}` M3 (design {enc_kg:.2f} kg); high = FRM-ENC-R11 allocation 39.4 kg (owner "
                           "clear wall decision, 2026-12-25)")
for l in enc_lines[1:]:
    LINES.remove(l)
NOTES.append(f"FRM-ENC: design {enc_kg:.2f} kg; allocation {enc_prev:.1f} -> 39.4 kg (FRM-ENC-R11, owner decision "
             "2026-12-25: clear walls, heavier accepted, [MCORE-47](https://plane.raybello.com/voltpak/browse/MCORE-47/); folded by "
             "[MCORE-173](https://plane.raybello.com/voltpak/browse/MCORE-173/)). The high column books the allocation.")
# Station designs that passed their design review (2026-12-14): CTS-SPN (PR #51), CUR-HOT (PR #53), WET-EXH (PR #50).
# Each replaces its zone allocation in both columns (as ELC-PWR and PRS-MFR above); the zone caps stay in ICD-01 §1.3.
STN = {
    "CTS-SPN": (ROOT / "stations/coat-station/units/spin-coater/02-design/calcs/cts_calcs_output.txt",
                r"I3 station mass \(dry\)\s+([\d.]+) kg", "spin coater (design, dry; bought parts ASSUMPTION)", "spin coater"),
    "CUR-HOT": (ROOT / "stations/cure-station/units/cure-hotplate/02-design/calcs/cur_calcs_output.txt",
                r"CHECK I3 ICD-01: PASS\s+unit mass ([\d.]+) kg", "hotplate, soft bake + cure (design, ADR-0021)", "hotplate"),
    "WET-EXH": (ROOT / "stations/wet-station/units/extraction-containment/02-design/calcs/exh_calcs_output.txt",
                r"J1 total in the cell ([\d.]+) kg", "sub-enclosure, plenum, shutter, in-cell duct, cabinet, containment, "
                "empty waste bottles (design; the extraction fan is site-supplied, ADR-0022)", "wet sub-enclosure"),
}
for u, (path, pat, item, pre) in STN.items():
    kg = grab(path, pat)
    hit = [l for l in LINES if l["unit"] == u and l["item"].startswith(pre)]
    if len(hit) != 1:
        sys.exit(f"mass_rollup: {u} line not found; update the key")
    hit[0].update(low=kg, high=kg, kind="DESIGN", item=item, source=f"`{rel(path)}` (design review passed 2026-12-14)")
NOTES.append("CTS-SPN, CUR-HOT and WET-EXH: design masses replace their ICD-01 §1.3 zone allocations (design reviews "
             "passed 2026-12-14, PRs #51, #53, #50; PGM-REQ catch-up [MCORE-61](https://plane.raybello.com/voltpak/browse/MCORE-61/)). "
             "The zone caps (CTS ≤ 5, CUR ≤ 5, WET-EXH ≤ 7 kg) stay the budget each unit must keep.")
# PRS-MFR design rev. B (plan v1.2; MFR-1 applied: MFR-107 deleted, raised bridge, 12 x 12 x 2 in granite).
mfr_unit = grab(MFR, r"PRS-MFR unit total\*\* \| \*\*([\d.]+)\*\*")
mfr_line = next(l for l in LINES if l["unit"] == "PRS-MFR")
mfr_line.update(low=mfr_unit, high=mfr_unit, kind="DESIGN",
                item="granite, raised bridge (columns, bridge plate, foot angles), isolation tray, kinematic seats",
                source=f"`{rel(MFR)}` R07, design rev. B (stage base plate MFR-107 deleted, ADR-0017 MFR-1)")
NOTES.append(f"PRS-MFR: design rev. B gives {mfr_unit:.2f} kg (v1.1 baseline {MFR_V11_LOW}–{MFR_V11_HIGH} kg). "
             "ADR-0017 item MFR-1 (stage base plate removed) is in that figure; the rest of the change is the 12 × 12 × 2 in "
             "granite, the raised bridge and the 1.75 × 4 in columns the f1 requirement needs (PRS-MFR design.md 0).")
NOTES.append("ADR-0017 (scenario (c)) is applied in full. BAS-2 is applied by the FRM-BAS 03-review: corner brackets "
             "are the bent 5052 part FRM-BAS-P07 at 23.0 g (≤ 25 g), with their M6 fasteners now booked as a separate "
             "line; the FRM-BAS line above reads the result (C3), with the Elesa feet replacing the 0.15 kg foot "
             "estimate. Plane: [MCORE-46](https://plane.raybello.com/voltpak/browse/MCORE-46/) (FRM-BAS). MFR-1 is applied by "
             "PRS-MFR design rev. B (Plane: [MCORE-22](https://plane.raybello.com/voltpak/browse/MCORE-22/)).")

ALLOWANCES = [
    ("A-1", "PRS-CXY fasteners, dowels, magnets: 40 M3 + 4 M6 screws, 4 dowels, 52 Ø3 × 5 magnets (CXY bom.csv) "
            "≈ 0.05–0.10 kg."),
    ("A-2", "Arm riser: a 6061 block or tube under the 92 × 92 mm arm base; 0.5–1.5 kg covers 92 × 92 × 25 mm solid "
            "(0.57 kg) up to a taller welded/bolted riser. ARM-INT sets the height."),
    ("A-3", f"Enclosure panels: four walls {H_ENC:.0f} mm high (1100 mm SYS-001 limit minus the {LY.Z_DECK_TOP:.1f} mm "
            f"deck top of FRM-BAS) around the 1000 × 850 mm footprint, plus the top less the FFU opening = "
            f"{A_SIDES + A_TOP:.2f} m². At 4–6 mm (FRM-ENC-R01) and 1200 kg/m³: {pc[0]:.1f}–{pc[1]:.1f} kg. The panels "
            "were the widest single range in the v1.1 roll-up: 4 mm panels are 10 kg lighter than 6 mm. ADR-0017 "
            f"(FRM-ENC-R01 v1.2) uses 4 mm solid PC on {A_CLEAR:.2f} m² and 6 mm two-wall PC on {A_TWIN:.2f} m²: "
            f"{pc_hybrid:.2f} kg."),
    ("A-4", "FFU: no unit chosen (FRM-ENC at requirements). 4–8 kg assumed for a 300 × 300 mm fan + H13 filter "
            "in a sheet-metal housing. UNVERIFIED: FRM-ENC to replace with the chosen unit's datasheet mass. ADR-0017 caps "
            "the FFU at 3.5 kg (filter + 24 V EC blower + light plenum, study ENC-5/M-6)."),
    ("A-5", "Door hardware, 3 coded safety switches, LED strip, 4 sensors, amber film: 1–2 kg."),
    ("A-6", "WET-EXH: sub-enclosure (≈ 0.6 m² of 3–5 mm PP/PC ≈ 2–3.5 kg), inline fan 1.5–2.5 kg, duct 0.3–0.6 kg, "
            "PP tray 1–2.5 kg, 3 empty 1 L bottles 0.3 kg, sensors 0.1 kg → 5–10 kg."),
    ("A-7", "Electronics: four DIN/enclosed PSUs totalling 1250 W (ELC-PWR-R02) 2.5–4 kg, inlet/filter/relay/e-stop "
            "0.7–1.5 kg, DIN rail and terminals 0.8–1.5 kg; mini PC 1–2 kg; one v4 board 218.8 × 124.1 mm FR-4 "
            "(PGM-BOM A7) at 1.6 mm and 1.85 g/cm³ (FR-4, typical) is ≈ 0.08 kg bare."),
    ("A-8", "Utilities: small diaphragm vacuum pump 1.5–3 kg, oil-free compressor 3–7 kg (5 bar, ICD-07), "
            "regulator/filter/dryer, 1 L buffer and manifolds 1.5–3 kg. The compressor is the widest range; "
            "a shop-air connection instead of an on-cell compressor would remove 3–7 kg. ADR-0017 moved the "
            "compressor off the cell: the line is 3–6 kg."),
    ("A-9", "Cell-wide cabling, pneumatic tubing and fittings: 2–5 kg."),
]

# ===========================================================================================
def kg(v: float) -> str:
    return f"{v:.2f}"


def main() -> None:
    o: list[str] = []
    w = o.append
    lo = sum(l["low"] for l in LINES)
    hi = sum(l["high"] for l in LINES)
    d_lo = sum(l["low"] for l in LINES if l["kind"] == "DESIGN")
    d_hi = sum(l["high"] for l in LINES if l["kind"] == "DESIGN")
    prs = [l for l in LINES if l["zone"] == "PRS"]
    prs_lo, prs_hi = sum(l["low"] for l in prs), sum(l["high"] for l in prs)
    mfr = next(l for l in LINES if l["unit"] == "PRS-MFR")

    w("# Cell mass roll-up (SYS-024, gaps G-18, G-19)")
    w("")
    w("Generated by `mass_rollup.py` (PGM-REQ). Do not edit by hand; change the sources or the allowances and re-run.")
    w("DESIGN = read at run time from the unit's 02-design files. ESTIMATE = a plan.md / ICD budget or an allowance")
    w("(A-n below), UNVERIFIED. CAP = a design-to-mass allocation set by ADR-0017 that the owning unit must meet.")
    w("The verdicts use the high column. SYS-024 = 170 kg since owner decision 34 (2026-12-14, ADR-0017; was 130 kg).")
    b_lo = sum(l["low"] for l in BASELINE_V11)
    b_hi = sum(l["high"] for l in BASELINE_V11)
    w(f"v1.1 baseline before ADR-0017: {b_lo:.1f}–{b_hi:.1f} kg (`mass_reduction_study.md`).")
    w("")
    w("## Result")
    w("")
    w("| Check | Low (kg) | High (kg) | Limit (kg) | Verdict |")
    w("|---|---|---|---|---|")

    def verdict(v: float, lim: float) -> str:
        return "**PASS**" if v <= lim else "**FAIL**"
    w(f"| **Cell total vs SYS-024** | **{lo:.1f}** | **{hi:.1f}** | {SYS_024_KG:.0f} | {verdict(hi, SYS_024_KG)} "
      f"(low {'within' if lo <= SYS_024_KG else 'over'}; margin {SYS_024_KG - lo:+.1f} / {SYS_024_KG - hi:+.1f}) |")
    w(f"| PRS-MFR vs PRS-MFR-R07 | {mfr['low']:.2f} | {mfr['high']:.2f} | {PRS_MFR_R07_KG:.0f} | "
      f"{verdict(mfr['high'], PRS_MFR_R07_KG)} |")
    bas_l = next(l for l in LINES if l["unit"] == "FRM-BAS")
    w(f"| FRM-BAS vs FRM-BAS-R12 | {bas_l['low']:.1f} | {bas_l['high']:.1f} | {FRM_BAS_R12_KG:.0f} | "
      f"{verdict(bas_l['high'], FRM_BAS_R12_KG)} |")
    w(f"| Loaded PRS station on the deck (PRS-MFR + CXY + FST + CHK + OPT + DCK) vs ICD-01 §1.3 | "
      f"{prs_lo:.2f} | {prs_hi:.2f} | {ICD01_PRS_KG:.0f} | {verdict(prs_hi, ICD01_PRS_KG)} |")
    w(f"| Loaded PRS station on the deck vs FRM-BAS R10 limit (C4b) | "
      f"{prs_lo:.2f} | {prs_hi:.2f} | {FRM_BAS_PRS_LIMIT_KG} | {verdict(prs_hi, FRM_BAS_PRS_LIMIT_KG)} |")
    w(f"| of which DESIGN lines | {d_lo:.1f} | {d_hi:.1f} | | {100 * d_hi / hi:.0f} % of the high total |")
    w("")
    w("PRS-MFR-R07 (≤ 30 kg) is the PRS-MFR unit alone (owner decision 23); the loaded station is checked against "
      "ICD-01 §1.3 (≤ 35 kg) and the FRM-BAS C4b deck limit (35.1 kg).")
    w("")
    w("## Lines")
    w("")
    w("| Unit | Item | Low (kg) | High (kg) | Class | Source |")
    w("|---|---|---|---|---|---|")
    for l in LINES:
        w(f"| {l['unit']} | {l['item']} | {kg(l['low'])} | {kg(l['high'])} | {l['kind']} | {l['source']} |")
    w(f"| **Total** | | **{lo:.1f}** | **{hi:.1f}** | | |")
    w("")
    w("## Largest contributors (high)")
    w("")
    groups: dict[str, float] = {}
    for l in LINES:
        g = l["unit"].split(" ")[0].split("/")[0]
        g = "PRS station (loaded)" if l["zone"] == "PRS" else g
        groups[g] = groups.get(g, 0.0) + l["high"]
    for g, v in sorted(groups.items(), key=lambda kv: -kv[1])[:6]:
        w(f"* {g}: {v:.1f} kg ({100 * v / hi:.0f} %)")
    w("")
    w("## Allowances (UNVERIFIED; each is replaced when the owning unit passes 02-design)")
    w("")
    for a, t in ALLOWANCES:
        w(f"* **{a}** {t}")
    w("")
    w("## Notes")
    w("")
    for n in NOTES:
        w(f"* {n}")
    stn = sum(l['high'] for l in LINES if l['source'].startswith('ICD-01 §1.3'))
    w("* Zone budgets (WIO, CTS, WET, CUR, RCK, FDR) are the ICD-01 §1.3 proposals, used as the mass each station "
      "may reach. Reduction options and scenarios: `mass_reduction_study.md` (gap G-19).")
    w("* The six station-zone lines are ICD-01 budgets (the most each station may weigh), not designs; they total "
      f"{stn:.0f} kg, so {100 * stn / hi:.0f} % of the high total rests on stations that have no design yet; "
      f"the {SYS_024_KG - hi:.1f} kg margin equals {100 * (SYS_024_KG - hi) / stn:.0f} % of their budgets.")
    w("* Liquids are excluded (SYS-024: empty bottles). Tools are counted once, wherever they are stored.")
    w("* Sources (external): Misumi HFS5-2020 0.50 kg/m, https://uk.misumi-ec.com/vona2/detail/110302683920 ; "
      "reBot B601-DM ≈ 4.7 kg, https://www.seeedstudio.com/reBot-Arm-B601-DM-Bundle.html .")
    (HERE / "mass_rollup.md").write_text("\n".join(o) + "\n")
    print("\n".join(o))


if __name__ == "__main__":
    main()
