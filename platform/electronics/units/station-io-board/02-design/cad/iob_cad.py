#!/usr/bin/env python3
"""ELC-IOB placement study, parts list and 3D model (MCORE-50).

    /Users/raybello/.venvs/mcore-cad/bin/python iob_cad.py

Reads ../calcs/io_census.yaml (connectors and their pin counts from ../calcs/io_census.csv) and writes:
  export/ELC-IOB.step                 ADR-0018 export in the unit's local frame (every part named iob_*)
  step/IOB-M.step, step/IOB-X.step, step/ELC-IOB_open.step   render inputs (git-ignored, regenerated here)
  jlc/IOB-M_bom_jlc.csv, jlc/IOB-M_cpl_placement.csv, jlc/IOB-X_*   JLC PCBA files from the placement study
  jlc/IOB-M_bom_full.csv, jlc/IOB-X_bom_full.csv                     with MPN, quantity and price basis
  iob_cad_output.txt                  placement report: edge budget, block regions, cost per board

Local frame: origin = front-left-bottom corner of the base plate IOB-M01, X right, Y back, Z up (mm).
The placement study fixes board size, connector edges and block regions; the routed KiCad PCB (04-build) replaces
the part coordinates. Part bodies are envelope boxes at datasheet package sizes (UNVERIFIED where marked).
"""
from __future__ import annotations

import csv
import re
from collections import OrderedDict, defaultdict
from pathlib import Path

import cadquery as cq
import yaml

HERE = Path(__file__).resolve().parent
CALCS = HERE.parent / "calcs"
CENSUS = yaml.safe_load((CALCS / "io_census.yaml").read_text())
PINS_USED = defaultdict(int)
for r in csv.DictReader((CALCS / "io_census.csv").open()):
    for p in r["pins"].split(","):
        m = re.match(r"(.+)\.(\d+)$", p)
        if m:
            PINS_USED[m.group(1)] = max(PINS_USED[m.group(1)], int(m.group(2)))

# ------------------------------------------------------------------ geometry (mm)
BASE = dict(x=282.0, y=190.0, t=6.35)          # Carvera-milled 6061 1/4 in base plate, fits 300 x 200 (mill-carvera)
BRD = dict(x=260.0, y=170.0, t=1.6)            # both PCBs, 4-layer FR4
BRD_XY = (11.0, 10.0)                          # board origin on the base plate
Z_M = BASE["t"] + 8.0                          # main board bottom: 8 mm standoffs
Z_X = Z_M + BRD["t"] + 30.0                    # expansion board bottom: 30 mm standoffs (MC 1.5 plug + wires below it)
Z_TOP = Z_X + BRD["t"] + 22.0                  # cover plate underside
COVER_T = 1.5
PITCH = 3.81
GAP = 3.0                                      # between connectors on an edge
EDGE_MARGIN = 12.0                             # board corners (standoffs, M3)

# connector -> board edge (S = front -Y, N = back +Y, W = left -X, E = right +X); back edge faces ELC-PWR at y 215
EDGE = {
    "M-J1": "E", "M-J2": "W", "M-J3": "W", "M-J4": "S", "M-J5": "S", "M-J6": "S", "M-J7": "E", "M-J8": "E",
    "M-J9": "N", "M-J10": "N", "M-J11": "N", "M-J12": "S", "M-J13": "W", "M-J14": "N", "M-J15": "N",
    "M-J16": "N", "M-J17": "E", "M-J18": "INNER",
    "X-J1": "E", "X-J2": "INNER", "X-J3": "S", "X-J4": "S", "X-J5": "S", "X-J6": "W", "X-J7": "W", "X-J8": "N",
    "X-J9": "N", "X-J10": "N", "X-J11": "N", "X-J12": "E", "X-J13": "E",
}


def conn_len(cid: str, part: str) -> tuple[float, float, float]:
    """(length along the edge, depth into the board, height) of a connector."""
    if part.startswith("Phoenix MC"):
        n = int(re.search(r"/(\d+)-", part).group(1))
        return n * PITCH + 2.0, 8.6, 8.0          # MC 1.5/xx-G-3.81 header (depth with plug 15, UNVERIFIED)
    if part.startswith("Phoenix MSTB"):
        n = int(re.search(r"/(\d+)-", part).group(1))
        return n * 5.08 + 2.0, 12.0, 9.0
    if part.startswith("USB-B"):
        return 12.0, 16.5, 11.0
    if "IDC" in part:
        return 33.0, 9.0, 9.0
    if "SM03B" in part:
        return 6 * 7.0, 4.3, 4.0                  # 6 x JST SH 3-pin side entry, 7 mm pitch
    if "SM04B" in part:
        return 8 * 8.0, 5.0, 4.3                  # 8 x JST GH 4-pin side entry
    raise ValueError(part)


# ------------------------------------------------------------------ parts (per board)
# (ref, value, mpn, footprint, body (x, y, z), qty, usd each, lcsc, block, smt)
# Prices: LCSC / JLC parts-library class prices for 10-off, 2026-12 (ESTIMATE, UNVERIFIED until the JLC BOM upload);
# LCSC codes are given only where an earlier MCore JLC order used them (EA rev A, MCORE-101); the rest are matched at
# the JLC BOM upload in 04-build ("TBC").
M_PARTS = [
    ("U1", "RP2350B", "RP2350B (QFN-80)", "QFN-80_10x10mm_P0.4mm", (10, 10, 0.9), 1, 1.10, "TBC", "MCU", 1),
    ("U2", "W25Q128JVS", "W25Q128JVSIQ", "SOIC-8_5.23x5.23mm", (5.3, 5.3, 1.8), 1, 0.60, "TBC", "MCU", 1),
    ("Y1", "12MHz", "X322512MSB4SI", "Crystal_SMD_3225", (3.2, 2.5, 0.8), 1, 0.15, "TBC", "MCU", 1),
    ("U3", "TPS54202", "TPS54202DDCR 24->5 V 2 A", "SOT-23-6", (3.0, 3.0, 1.1), 1, 0.45, "TBC", "POWER", 1),
    ("L1", "10uH", "SWPA5040S100MT", "L_5x5", (5, 5, 4), 1, 0.15, "TBC", "POWER", 1),
    ("U4", "TLV75733", "TLV75733PDBVR 3.3 V", "SOT-23-5", (3, 3, 1.1), 1, 0.10, "TBC", "POWER", 1),
    ("U5", "78L12", "78L12 SOT-89 (LM2907 supply)", "SOT-89", (4.5, 4, 1.5), 1, 0.08, "TBC", "SPIN", 1),
    ("F1", "3.15A T", "Littelfuse 0154003.DRT OMNI-BLOK", "Fuse_OMNIBLOK", (10.1, 5.5, 5.0), 1, 1.50, "TBC", "POWER", 1),
    ("D1", "SMBJ33A", "SMBJ33A", "D_SMB", (4.6, 3.6, 2.3), 1, 0.08, "TBC", "POWER", 1),
    ("Q1", "AO4407A", "AO4407A reverse-polarity P-FET", "SOIC-8", (5, 4, 1.6), 1, 0.12, "TBC", "POWER", 1),
    ("U6", "ADuM3160", "ADuM3160BRWZ / CA-IS3105W USB isolator", "SOIC-16W", (10.3, 10.3, 2.6), 1, 3.00, "TBC", "MCU", 1),
    ("U7", "TPS3431", "TPS3431SDRBR window watchdog", "SON-8_3x3", (3, 3, 1), 1, 0.60, "TBC", "MCU", 1),
    ("U10", "TLP291-4", "TLP291-4(GB) quad opto (DI24 x 36)", "SOP-16", (10.4, 7.0, 2.3), 9, 0.35, "TBC", "DI24", 1),
    ("D10", "BZT52C8V2", "BZT52C8V2 input zener", "SOD-123", (2.7, 1.6, 1.1), 34, 0.01, "TBC", "DI24", 1),
    ("U20", "74HC165", "74HC165PW", "TSSOP-16", (5, 6.4, 1.1), 5, 0.10, "TBC", "DI24", 1),
    ("U30", "74HC595", "74HC595PW", "TSSOP-16", (5, 6.4, 1.1), 3, 0.10, "TBC", "DOLS", 1),
    ("U35", "TPL7407L", "TPL7407LPWR 7 x 40 V 0.6 A low-side, clamp", "TSSOP-16", (5, 6.4, 1.1), 3, 0.25, "TBC", "DOLS", 1),
    ("Q2", "AO3422", "AO3422 60 V N-FET (locks, 2 in series each)", "SOT-23", (3, 2.5, 1.1), 4, 0.05, "TBC", "SPIN", 1),
    ("D2", "SS16", "SS16 lock clamp", "D_SMA", (5, 2.6, 2.2), 2, 0.03, "TBC", "SPIN", 1),
    ("U40", "TLP291-4", "TLP291-4(GB) quad opto (DOOC x 12)", "SOP-16", (10.4, 7.0, 2.3), 3, 0.35, "TBC", "SPIN", 1),
    ("U43", "74HC14", "74HC14PW tach Schmitt", "TSSOP-14", (5, 6.4, 1.1), 2, 0.08, "TBC", "SPIN", 1),
    ("U45", "74HC123", "74HC123PW zero-speed monostables", "TSSOP-16", (5, 6.4, 1.1), 3, 0.15, "TBC", "SPIN", 1),
    ("U48", "74HC08", "74HC08PW AND (HB1, HB2)", "TSSOP-14", (5, 6.4, 1.1), 2, 0.05, "TBC", "SPIN", 1),
    ("U49", "LM2907M-8", "LM2907M-8 F-V + comparator (overspeed)", "SOIC-8", (5, 4, 1.6), 1, 0.80, "TBC", "SPIN", 1),
    ("U50", "74HC74", "74HC74PW latches (overspeed, SF-08 x 3)", "TSSOP-14", (5, 6.4, 1.1), 2, 0.08, "TBC", "HEAT", 1),
    ("U52", "MAX31865", "MAX31865ATP+ RTD-to-digital", "TQFN-20_5x5", (5, 5, 0.8), 3, 4.00, "TBC", "HEAT", 1),
    ("U55", "OPA2333", "OPA2333 class zero-drift dual (TP5552 alt.)", "SOIC-8", (5, 4, 1.6), 3, 0.80, "TBC", "HEAT", 1),
    ("U58", "LMV393", "LMV393 window comparator", "SOIC-8", (5, 4, 1.6), 3, 0.10, "TBC", "HEAT", 1),
    ("U61", "REF3025", "REF3025AIDBZR 2.5 V", "SOT-23", (3, 2.5, 1.1), 1, 0.60, "TBC", "HEAT", 1),
    ("R61", "179.5R 0.1%", "thin film 0.1 % 25 ppm (SF-08 trip reference)", "R_0805", (2, 1.25, 0.5), 3, 0.10, "TBC", "HEAT", 1),
    ("R64", "430R 0.1%", "thin film 0.1 % (MAX31865 Rref PT100)", "R_0805", (2, 1.25, 0.5), 3, 0.10, "TBC", "HEAT", 1),
    ("SW1", "OT RESET", "tactile 6 x 6 (SF-08 / overspeed latch reset)", "SW_6x6", (6, 6, 5), 1, 0.05, "TBC", "HEAT", 1),
    ("Q10", "DMP3099L", "DMP3099L P-FET 24 V signal out", "SOT-23", (3, 2.5, 1.1), 6, 0.06, "TBC", "DOSIG", 1),
    ("Q16", "MMBT3904", "MMBT3904", "SOT-23", (3, 2.5, 1.1), 12, 0.02, "TBC", "DOSIG", 1),
    ("K1", "HF46F-24", "HF46F/24-HS1 relay 5 A", "Relay_HF46F", (20.5, 7.2, 15.3), 3, 0.50, "TBC", "RLY", 0),
    ("U62", "MCP4728", "MCP4728-E/UN 4-ch 12-bit DAC", "MSOP-10", (3, 4.9, 1.1), 1, 1.20, "TBC", "AO", 1),
    ("U63", "LM358", "LM358DR difference amp on 24 V", "SOIC-8", (5, 4, 1.6), 1, 0.06, "TBC", "AO", 1),
    ("U64", "ADS7828", "ADS7828EB 8-ch 12-bit I2C ADC", "TSSOP-16", (5, 6.4, 1.1), 1, 2.50, "TBC", "AI", 1),
    ("R70", "0.1% divider", "39 k / 13 k 0.1 % (AI 0-10 V) + 10 k 0.1 % (AO diff amp)", "R_0805", (2, 1.25, 0.5), 20, 0.05, "TBC", "AI", 1),
    ("U65", "THVD1450", "THVD1450DR RS-485", "SOIC-8", (5, 4, 1.6), 2, 0.40, "TBC", "BUS", 1),
    ("D20", "SM712", "SM712 RS-485 TVS", "SOT-23", (3, 2.5, 1.1), 2, 0.10, "TBC", "BUS", 1),
    ("D22", "TPD4E05U06", "TPD4E05U06 ESD (tach, I2C, header)", "USON-10", (2.5, 1, 0.6), 4, 0.15, "TBC", "SPIN", 1),
    ("F2", "PTC", "1812L050 / 1812L110 PTC group protection", "R_1812", (4.5, 3.2, 1.0), 10, 0.08, "TBC", "POWER", 1),
    ("R", "0805", "thick film 1 % (inputs 8.2 k, pull-ups, bias)", "R_0805", (2, 1.25, 0.5), 190, 0.002, "TBC", "PASSIVE", 1),
    ("C", "100nF", "CC0805KRX7R9BB104 (and bulk 10 uF / 22 nF)", "C_0805", (2, 1.25, 0.8), 95, 0.004, "C49678", "PASSIVE", 1),
    ("D30", "1N4148WS", "1N4148WS (timer discharge, OR)", "D_SOD-323", (1.7, 1.3, 0.9), 12, 0.01, "C2128", "PASSIVE", 1),
    ("D40", "GREEN", "status LEDs (power, run, WD, safe)", "LED_0805", (2, 1.25, 0.8), 6, 0.01, "C2297", "PASSIVE", 1),
]
X_PARTS = [
    ("U3", "TPS54202", "TPS54202DDCR 24->5 V 2 A", "SOT-23-6", (3, 3, 1.1), 1, 0.45, "TBC", "POWER", 1),
    ("L1", "10uH", "SWPA5040S100MT", "L_5x5", (5, 5, 4), 1, 0.15, "TBC", "POWER", 1),
    ("U4", "TLV75733", "TLV75733PDBVR 3.3 V", "SOT-23-5", (3, 3, 1.1), 1, 0.10, "TBC", "POWER", 1),
    ("F1", "3.15A T", "Littelfuse 0154003.DRT (control feed)", "Fuse_OMNIBLOK", (10.1, 5.5, 5.0), 1, 1.50, "TBC", "POWER", 1),
    ("F2", "2A T", "Littelfuse 0154002.DRT (WET rail feed)", "Fuse_OMNIBLOK", (10.1, 5.5, 5.0), 1, 1.50, "TBC", "POWER", 1),
    ("D1", "SMBJ33A", "SMBJ33A", "D_SMB", (4.6, 3.6, 2.3), 2, 0.08, "TBC", "POWER", 1),
    ("Q1", "AO4407A", "AO4407A reverse-polarity P-FET", "SOIC-8", (5, 4, 1.6), 2, 0.12, "TBC", "POWER", 1),
    ("U10", "TLP291-4", "TLP291-4(GB) quad opto (DI24 x 32)", "SOP-16", (10.4, 7.0, 2.3), 8, 0.35, "TBC", "DI24", 1),
    ("D10", "BZT52C8V2", "BZT52C8V2 input zener", "SOD-123", (2.7, 1.6, 1.1), 32, 0.01, "TBC", "DI24", 1),
    ("U20", "74HC165", "74HC165PW", "TSSOP-16", (5, 6.4, 1.1), 6, 0.10, "TBC", "DI24", 1),
    ("U30", "74HC595", "74HC595PW", "TSSOP-16", (5, 6.4, 1.1), 5, 0.10, "TBC", "DOLS", 1),
    ("U35", "TPL7407L", "TPL7407LPWR 7 x 40 V 0.6 A", "TSSOP-16", (5, 6.4, 1.1), 4, 0.25, "TBC", "DOLS", 1),
    ("U40", "74HC139", "74HC139PW 2-to-4 drain decoder (HB4)", "TSSOP-16", (5, 6.4, 1.1), 1, 0.08, "TBC", "WETLOGIC", 1),
    ("U41", "74HC08", "74HC08PW AND (enables, HB4/HB7)", "TSSOP-14", (5, 6.4, 1.1), 3, 0.05, "TBC", "WETLOGIC", 1),
    ("U44", "74HC32", "74HC32PW OR (latch set, SOLV_ARMED)", "TSSOP-14", (5, 6.4, 1.1), 2, 0.05, "TBC", "WETLOGIC", 1),
    ("U46", "74HC74", "74HC74PW AQX / SLV latches, preset at power-up", "TSSOP-14", (5, 6.4, 1.1), 1, 0.08, "TBC", "WETLOGIC", 1),
    ("U47", "74HC14", "74HC14PW Schmitt / inverters", "TSSOP-14", (5, 6.4, 1.1), 1, 0.08, "TBC", "WETLOGIC", 1),
    ("U48", "LMV393", "LMV393 continuous-on timers (DI 24 s, solvent 4.0 s)", "SOIC-8", (5, 4, 1.6), 1, 0.10, "TBC", "WETLOGIC", 1),
    ("C48", "10uF film", "WIMA MKS2 10 uF 63 V 5 % (timer C, THT)", "C_Rect_L18_W8", (18, 8, 15), 2, 0.60, "TBC", "WETLOGIC", 0),
    ("U52", "TPS1H100", "TPS1H100AQPWPRQ1 40 V high-side, adj. limit", "HTSSOP-14", (5, 6.4, 1.2), 4, 1.50, "TBC", "DOHS", 1),
    ("U56", "TPS2553", "TPS2553DBVR 5 V limited switch", "SOT-23-6", (3, 3, 1.1), 2, 0.50, "TBC", "DOHS", 1),
    ("F3", "0.75A", "0466.750 fuse ATC 5 V branch", "Fuse_1206", (3.2, 1.6, 1.0), 1, 0.20, "TBC", "DOHS", 1),
    ("U58", "ADS7828", "ADS7828EB 8-ch 12-bit I2C ADC", "TSSOP-16", (5, 6.4, 1.1), 1, 2.50, "TBC", "AI", 1),
    ("U59", "MAX31865", "MAX31865ATP+ (PT1000, Rref 4.3 k)", "TQFN-20_5x5", (5, 5, 0.8), 1, 4.00, "TBC", "AI", 1),
    ("R59", "4.3k 0.1%", "thin film 0.1 % (PT1000 Rref)", "R_0805", (2, 1.25, 0.5), 1, 0.10, "TBC", "AI", 1),
    ("U60", "TCA9548A", "TCA9548APWR I2C mux", "TSSOP-24", (7.8, 6.4, 1.1), 1, 0.80, "TBC", "I2C", 1),
    ("D22", "TPD4E05U06", "TPD4E05U06 ESD", "USON-10", (2.5, 1, 0.6), 8, 0.15, "TBC", "I2C", 1),
    ("F4", "PTC", "1812L050 PTC group protection", "R_1812", (4.5, 3.2, 1.0), 8, 0.08, "TBC", "POWER", 1),
    ("R", "0805", "thick film 1 %", "R_0805", (2, 1.25, 0.5), 170, 0.002, "TBC", "PASSIVE", 1),
    ("C", "100nF", "CC0805KRX7R9BB104 (and bulk)", "C_0805", (2, 1.25, 0.8), 70, 0.004, "C49678", "PASSIVE", 1),
    ("D30", "1N4148WS", "1N4148WS", "D_SOD-323", (1.7, 1.3, 0.9), 10, 0.01, "C2128", "PASSIVE", 1),
    ("D40", "GREEN", "status LEDs (AQX, SLV, WET rail, power)", "LED_0805", (2, 1.25, 0.8), 6, 0.01, "C2297", "PASSIVE", 1),
]
# connector parts and price (header, plug), ESTIMATE: 3.81 mm pluggable headers in the KF2EDG / 15EDG class (pin-compatible
# with Phoenix MC 1.5, UNVERIFIED: confirm the mating fit of a Phoenix MC 1.5/10-ST-3.81 plug at 04-build, R08)
# JLC basic-library parts (no extended-part fee; ASSUMPTION from the JLC basic list, confirm at the BOM upload)
BASIC = {"74HC165", "74HC595", "74HC08", "74HC14", "74HC74", "74HC32", "74HC139", "74HC123", "LM358", "LMV393",
         "SS16", "MMBT3904", "SMBJ33A", "BZT52C8V2", "1N4148WS", "GREEN", "100nF", "0805", "78L12", "AO3422", "PTC",
         "SM712", "10uH", "12MHz"}
CONN_USD = {"Phoenix MC": (0.04, 0.06), "Phoenix MSTB": (0.10, 0.15), "USB-B": (0.30, 0.0), "IDC": (0.25, 0.60),
            "SM03B": (0.10, 0.10), "SM04B": (0.12, 0.12)}

parts: list[tuple[str, cq.Shape, str]] = []   # (name, shape, colour key)
COL = {"pcb": (0.12, 0.36, 0.23), "ic": (0.12, 0.12, 0.13), "conn": (0.15, 0.16, 0.18), "conn_g": (0.12, 0.55, 0.25),
       "relay": (0.95, 0.95, 0.95), "al": (0.73, 0.75, 0.78), "pass": (0.55, 0.45, 0.3), "steel": (0.66, 0.68, 0.7),
       "ribbon": (0.6, 0.6, 0.62), "film": (0.85, 0.2, 0.2)}


def box(name, x0, y0, z0, dx, dy, dz, col):
    s = cq.Workplane("XY").box(dx, dy, dz, centered=False).translate((x0, y0, z0)).val()
    parts.append((name, s, col))
    return s


report: list[str] = ["ELC-IOB placement study (iob_cad.py); unit local frame, mm", ""]


def build_board(tag: str, z0: float, plist, conn_ids):
    bx0, by0 = BRD_XY
    box(f"iob_{tag}_pcb", bx0, by0, z0, BRD["x"], BRD["y"], BRD["t"], "pcb")
    top = z0 + BRD["t"]
    # ---- connectors packed along their edges
    edges = {"S": [], "N": [], "W": [], "E": []}
    inner = []
    for cid in conn_ids:
        e = EDGE[cid]
        (inner if e == "INNER" else edges[e]).append(cid)
    lens = {"S": BRD["x"], "N": BRD["x"], "W": BRD["y"], "E": BRD["y"]}
    report.append(f"== {tag}: board {BRD['x']:.0f} x {BRD['y']:.0f} mm, 4 layers ==")
    cpl = []
    for e, ids in edges.items():
        pos = EDGE_MARGIN
        for cid in ids:
            part = CENSUS["connectors"][cid]["part"]
            L, D, H = conn_len(cid, part)
            col = "conn_g" if "Phoenix" in part else "conn"
            if e == "S":
                box(f"iob_{tag}_{cid}", bx0 + pos, by0, top, L, D, H, col)
                c = (bx0 + pos + L / 2, by0 + D / 2)
            elif e == "N":
                box(f"iob_{tag}_{cid}", bx0 + pos, by0 + BRD["y"] - D, top, L, D, H, col)
                c = (bx0 + pos + L / 2, by0 + BRD["y"] - D / 2)
            elif e == "W":
                box(f"iob_{tag}_{cid}", bx0, by0 + pos, top, D, L, H, col)
                c = (bx0 + D / 2, by0 + pos + L / 2)
            else:
                box(f"iob_{tag}_{cid}", bx0 + BRD["x"] - D, by0 + pos, top, D, L, H, col)
                c = (bx0 + BRD["x"] - D / 2, by0 + pos + L / 2)
            cpl.append((cid, c, 0 if e in "SN" else 90, "T"))
            pos += L + GAP
        used = pos - GAP + EDGE_MARGIN
        flag = "ok" if used <= lens[e] else "OVER"
        report.append(f"  edge {e}: {', '.join(ids) or '-'}: {used:.1f} / {lens[e]:.0f} mm  {flag}")
        if used > lens[e]:
            raise SystemExit(f"{tag} edge {e} over-full: {used:.1f} > {lens[e]}")
    for cid in inner:
        L, D, H = conn_len(cid, CENSUS["connectors"][cid]["part"])
        x = bx0 + BRD["x"] / 2 - L / 2
        y = by0 + BRD["y"] / 2 + 25
        box(f"iob_{tag}_{cid}", x, y, top, L, D, H, "conn")
        cpl.append((cid, (x + L / 2, y + D / 2), 0, "T"))
    # ---- parts: shelf packing, each functional block starts a new band inside the connector ring; the band gap
    # grows until the inner area is filled (placement study only)
    ix0, iy0 = bx0 + 22.0, by0 + 22.0
    ix1, iy1 = bx0 + BRD["x"] - 22.0, by0 + BRD["y"] - 22.0

    def pack(gap_y, xgap):
        pl, x, y, row_h, cur = [], ix0, iy0, 0.0, None
        for ref, val, mpn, fp, (dx, dy, dz), qty, usd, lcsc, blk, smt in plist:
            if blk != cur and cur is not None:
                x, y, row_h = ix0, y + row_h + gap_y, 0.0
            cur = blk
            for k in range(qty if qty <= 12 else 12):      # passives: 12 bodies stand for the group in 3D
                if x + dx > ix1:
                    x, y, row_h = ix0, y + row_h + 1.5, 0.0
                pl.append((ref, k, qty, blk, x, y, dx, dy, dz))
                x += dx + xgap
                row_h = max(row_h, dy)
        return pl, y + row_h

    gap = 1.5
    pl, ymax = pack(gap, 3.0)
    if ymax > iy1:
        raise SystemExit(f"{tag}: parts do not fit the inner area")
    while True:
        trial, ym = pack(gap + 0.5, 3.0)
        if ym > iy1:
            break
        gap, pl, ymax = gap + 0.5, trial, ym
    blocks = OrderedDict()
    for ref, k, qty, blk, x, y, dx, dy, dz in pl:
        name = f"iob_{tag}_{ref}{'' if qty == 1 else '_' + str(k + 1)}"
        box(name, x, y, top, dx, dy, dz, "relay" if ref.startswith("K") else
            "film" if ref.startswith("C48") else "pass" if blk == "PASSIVE" else "ic")
        b = blocks.setdefault(blk, [x, y, x + dx, y + dy])
        b[0], b[1], b[2], b[3] = min(b[0], x), min(b[1], y), max(b[2], x + dx), max(b[3], y + dy)
    report.append(f"  parts: shelf packing, band gap {gap:.1f} mm, area used to y = {ymax:.1f} of {iy1:.1f}")
    for blk, (a, b_, c, d) in blocks.items():
        report.append(f"  block {blk:9s} x {a:6.1f}-{c:6.1f}  y {b_:6.1f}-{d:6.1f}")
    return cpl


m_conns = [c for c, d in CENSUS["connectors"].items() if d["board"] == "M"]
x_conns = [c for c, d in CENSUS["connectors"].items() if d["board"] == "X"]
cpl_m = build_board("M", Z_M, M_PARTS, m_conns)
cpl_x = build_board("X", Z_X, X_PARTS, x_conns)

# ------------------------------------------------------------------ enclosure: Carvera base plate, posts, cover
box("iob_base_M01", 0, 0, 0, BASE["x"], BASE["y"], BASE["t"], "al")
for i, (sx, sy) in enumerate([(BRD_XY[0] + 4, BRD_XY[1] + 4), (BRD_XY[0] + BRD["x"] - 4, BRD_XY[1] + 4),
                              (BRD_XY[0] + 4, BRD_XY[1] + BRD["y"] - 4),
                              (BRD_XY[0] + BRD["x"] - 4, BRD_XY[1] + BRD["y"] - 4)]):
    for lvl, (za, zb) in enumerate([(BASE["t"], Z_M), (Z_M + BRD["t"], Z_X), (Z_X + BRD["t"], Z_TOP)]):
        s = cq.Solid.makeCylinder(2.75, zb - za, cq.Vector(sx, sy, za))
        parts.append((f"iob_standoff_{i + 1}_{lvl + 1}", s, "steel"))
box("iob_cover_S01", 0, 0, Z_TOP, BASE["x"], BASE["y"], COVER_T, "al")
# ribbon between M-J18 and X-J2
box("iob_ribbon", BRD_XY[0] + BRD["x"] / 2 - 13, BRD_XY[1] + BRD["y"] / 2 + 27, Z_M + BRD["t"] + 9, 26, 1.0,
    Z_X - (Z_M + BRD["t"] + 9), "ribbon")

# ------------------------------------------------------------------ export
out = HERE / "export"
out.mkdir(exist_ok=True)
(HERE / "step").mkdir(exist_ok=True)


def assy(prefixes=None, name="ELC-IOB"):
    a = cq.Assembly(name=name)
    for n, s, c in parts:
        if prefixes and not n.startswith(prefixes):
            continue
        a.add(s, name=n, color=cq.Color(*COL[c]))
    return a


assy().save(str(out / "ELC-IOB.step"))
a_open = cq.Assembly(name="ELC-IOB-open")
for n, s_, c in parts:
    if not n.startswith("iob_cover"):
        a_open.add(s_, name=n, color=cq.Color(*COL[c]))
a_open.save(str(HERE / "step" / "ELC-IOB_open.step"))
assy(("iob_M_",), "IOB-M").save(str(HERE / "step" / "IOB-M.step"))
assy(("iob_X_",), "IOB-X").save(str(HERE / "step" / "IOB-X.step"))

# ------------------------------------------------------------------ JLC files + cost
jlc = HERE / "jlc"
jlc.mkdir(exist_ok=True)
summary = []
for tag, plist, conns, cpl in (("IOB-M", M_PARTS, m_conns, cpl_m), ("IOB-X", X_PARTS, x_conns, cpl_x)):
    full = [["Reference", "Value", "MPN / description", "Footprint", "LCSC", "Qty/board", "Unit $", "Ext $", "Assembly"]]
    bomj = [["Comment", "Designator", "Footprint", "LCSC"]]
    cplr = [["Designator", "Mid X", "Mid Y", "Layer", "Rotation"]]
    smt_usd = tht_usd = 0.0
    n_ext = 0
    seen_ext = set()
    x, y = 30.0, 30.0
    for ref, val, mpn, fp, body, qty, usd, lcsc, blk, smt in plist:
        m = re.match(r"([A-Z]+)(\d*)", ref)
        pre, start = m.group(1), int(m.group(2) or 1)
        des = [f"{pre}{start + k}" for k in range(qty)]
        full.append([" ".join(des) if qty <= 6 else f"{des[0]}-{des[-1]}", val, mpn, fp, lcsc, qty, f"{usd:.3f}",
                     f"{qty * usd:.2f}", "JLC SMT" if smt else "owner/THT"])
        if smt:
            bomj.append([val, ",".join(des), fp, lcsc])
            smt_usd += qty * usd
            if val not in BASIC and val not in seen_ext:
                seen_ext.add(val)
                n_ext += 1
            for d in des:
                cplr.append([d, f"{x:.2f}mm", f"{y:.2f}mm", "T", 0])
                x += 4.0
                if x > 230:
                    x, y = 30.0, y + 4.0
        else:
            tht_usd += qty * usd
    hdr_usd = plug_usd = 0.0
    for cid in conns:
        part = CENSUS["connectors"][cid]["part"]
        key = next(k for k in CONN_USD if part.startswith(k) or k in part)
        if key in ("Phoenix MC", "Phoenix MSTB"):
            npos = int(re.search(r"/(\d+)-", part).group(1))
        elif key in ("SM03B", "SM04B"):
            npos = int(re.search(r" x (\d+)", part).group(1))
        else:
            npos = 1
        h, p = CONN_USD[key]
        hdr_usd += npos * h
        plug_usd += npos * p
        full.append([cid.split("-")[1], part, CENSUS["connectors"][cid]["desc"], "THT", "TBC", 1, f"{npos*h:.2f}",
                     f"{npos*h:.2f}", "owner/THT"])
    for cid, (cx, cy), rot, layer in cpl:
        pass   # THT connectors are hand-soldered by the owner (not in the JLC CPL), positions in the STEP
    with open(jlc / f"{tag}_bom_full.csv", "w", newline="") as f:
        csv.writer(f).writerows(full)
    with open(jlc / f"{tag}_bom_jlc.csv", "w", newline="") as f:
        csv.writer(f).writerows(bomj)
    with open(jlc / f"{tag}_cpl_placement.csv", "w", newline="") as f:
        csv.writer(f).writerows(cplr)
    summary.append((tag, smt_usd, tht_usd, hdr_usd, plug_usd, n_ext, len(cplr) - 1))

report.append("")
report.append("== Parts cost per board (ESTIMATE, LCSC class prices; see bom_full.csv) ==")
N_BUILD = 2                      # ASSUMPTION: 2 sets built (cell 1 + bring-up spare); fixed costs split over the cells
PCB_5 = 52.0                     # 5 x 4-layer 260 x 170 mm, JLC calculator class price (ESTIMATE, UNVERIFIED)
PCBA_FIX = 8.0 + 1.5 + 25.0      # economic setup + stencil + engineering/feeder (ESTIMATE, as EA rev A README)
EXT_FEE = 3.0                    # per unique extended part
JOINT = 0.0017
tot_cell = 0.0
for tag, smt, tht, hdr, plug, n_ext, n_joint_parts in summary:
    fixed = PCB_5 + PCBA_FIX + EXT_FEE * n_ext
    per_cell = smt + tht + hdr + plug + n_joint_parts * 3 * JOINT + fixed / N_BUILD
    tot_cell += per_cell
    report.append(f"  {tag}: SMT parts ${smt:.2f}, THT parts ${tht:.2f}, headers ${hdr:.2f}, mating plugs ${plug:.2f}, "
                  f"{n_ext} extended part types; fixed PCB ${PCB_5:.0f} + PCBA ${PCBA_FIX:.1f} + ext fees ${EXT_FEE*n_ext:.0f} "
                  f"= ${fixed:.0f} over {N_BUILD} builds -> ${per_cell:.2f} per cell")
report.append(f"  both boards per cell: ${tot_cell:.2f}")

report.append("")
report.append("== Envelope and stack ==")
bb = cq.Compound.makeCompound([s for _, s, _ in parts]).BoundingBox()
report.append(f"  assembly {bb.xlen:.1f} x {bb.ylen:.1f} x {bb.zlen:.1f} mm (local frame {bb.xmin:.1f}..{bb.xmax:.1f}, "
              f"{bb.ymin:.1f}..{bb.ymax:.1f}, {bb.zmin:.1f}..{bb.zmax:.1f})")
report.append(f"  main board z {Z_M:.2f}-{Z_M + BRD['t']:.2f}, expansion z {Z_X:.2f}-{Z_X + BRD['t']:.2f}, cover {Z_TOP:.2f}-{Z_TOP + COVER_T:.2f}")
report.append(f"  base plate IOB-M01 {BASE['x']:.0f} x {BASE['y']:.0f} x {BASE['t']} mm fits the Carvera 300 x 200 x 130: "
              f"{'yes' if BASE['x'] <= 300 and BASE['y'] <= 200 else 'NO'}")
# interference check between all parts
import itertools
hits = 0
solids = [(n, s) for n, s, _ in parts]
for (n1, s1), (n2, s2) in itertools.combinations(solids, 2):
    b1, b2 = s1.BoundingBox(), s2.BoundingBox()
    if b1.xmax <= b2.xmin or b2.xmax <= b1.xmin or b1.ymax <= b2.ymin or b2.ymax <= b1.ymin or \
            b1.zmax <= b2.zmin or b2.zmax <= b1.zmin:
        continue
    v = s1.intersect(s2).Volume()
    if v > 0.01:
        hits += 1
        report.append(f"  INTERFERENCE {n1} / {n2}: {v:.2f} mm3")
report.append(f"  interferences: {hits} (over {len(solids)} bodies)")
txt = "\n".join(report) + "\n"
(HERE / "iob_cad_output.txt").write_text(txt)
print(txt)
