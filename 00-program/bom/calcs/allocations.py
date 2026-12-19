#!/usr/bin/env python3
"""PGM-BOM per-unit cost allocations against SYS-022 ($12,000 per cell, excl. labour and program consumables).

Run: python3 00-program/bom/calcs/allocations.py   (its output is pasted into ../cost-allocations.md)
Reads 00-program/units.yaml, every unit's 02-design/bom.csv (with the build-stage route/price changes of
<unit>/04-build/bom-changes.csv, whose rows replace the design row of the same part_id) and
00-program/bom/master-bom.csv.
Prints the tables used in ../cost-allocations.md (owner decision 2026-12-14, Plane MCORE-62).

Rules (stated again in cost-allocations.md):
* SYS-022 counts one shipped cell, excl. labour and program consumables. Each unit BOM line is classified:
  - cell: part of a shipped cell (default);
  - PROGRAM_EQUIP: program or lab equipment that does not ship with a cell (calibration references, test
    standards, PPE, test/bench fixtures, tools, prototype-only boards and parts). Still costed, in the program total,
    with a note whether a buyer needs it;
  - PER_CELL_QTY: a priced line bought with spares; qty above one cell goes to program equipment as spares;
  - EXCLUDE: not costed here (options not bought, consumables counted in master-bom, lines another unit carries).
  Every unpriced cell line must be covered by an ALLOC entry, or the script stops. Printed parts (print-ad5m) count $0 (filament < $2 a part: PRS-OPT OPT-BSI $0.50, ELC-PWR-P05 $1).
  Milled parts count through a stock line (the unit's own, or an ALLOC entry).
* A unit without a BOM gets a NOT_DESIGNED allocation, each with its basis.
* Cell-level items that belong to no unit (CELL) come from rollup.py / allowances.md A11, low ends.
* Committed = unit BOM lines that are long-lead items with master-bom status approved/ordered (COMMITTED_LL).
  The MV recovery share spreads the gap to $12,000 pro rata over everything that is not committed.
Price-basis words: LISTING/PAGE = a dated web price; ESTIMATE = the unit's own estimate; ASSUMPTION = no source,
a planning number to replace with a quote.
"""
from __future__ import annotations

import csv
import re
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
MASTER = REPO / "00-program/bom/master-bom.csv"
UNITS = REPO / "00-program/units.yaml"
TARGET = 12000.0
GBP = 1.27  # USD per GBP, same UNVERIFIED assumption as rollup.py

# --------------------------------------------------------------------------- designed units: exclusions
EXCLUDE = {
    "PRS-CXY": {
        "CXY-M09": "OPTION mgn_addon (only if the PBC stage has no guide; +$134 risk, MCORE-83)",
        "CXY-M10": "OPTION mgn_addon",
        "CXY-C14": "OPTION mgn_addon",
    },
    "PRS-FST": {
        "FST-BAS-P": "MVP printed build, replaced by the v1.0 milled part (printed, ~$0)",
        "FST-EEA-P": "MVP printed build", "UP-BB-P": "MVP printed build", "UP-EE-P": "MVP printed build",
        "UP-MH-P": "MVP printed build", "UP-MM-P": "MVP printed build",
    },
    "PRS-T1S": {"C-STYLUS": "diamond styli = LL-11, program consumable (SYS-022 excludes consumables)"},
    "ARM-INT": {"ARM-INT-C09": "key selector: ELC-PWR hardware per ELC-PWR-R07 (ELC-PWR-C13)",
                "ARM-INT-C10": "enabling switch: ELC-PWR hardware per ELC-PWR-R07 (ELC-PWR-C14)"},
    "SAF-HAZ": {"SAF-15": "SF-13 detector carried by ELC-PWR (ELC-PWR-C24)"},
}

# Program / lab equipment: unit -> {part_id: (what, buyer note, USD if the line is unpriced)}
BUYER_SITE = "buyer supplies (site equipment)"
BUYER_CAL = "needed to commission and re-calibrate a cell: buyer buys it or MCore brings a shared one"
NOT_BUYER = "MCore program only"
PROGRAM_EQUIP = {
    "PRS-OPT": {"OPT-GRID": ("calibration reference (10 um grid with certificate)", BUYER_CAL, None),
                "OPT-NKA": ("inspection-objective adapter (owner request MCORE-79)", NOT_BUYER, None)},
    "PRS-CXY": {"CXY-C04": ("calibration reference (stage micrometer with certificate, LL-13)", BUYER_CAL, None),
                "CXY-P01": ("magnet insertion jig (assembly tool)", NOT_BUYER, None),
                "CXY-C12": ("feeler gauge set (test equipment)", BUYER_CAL, None)},
    "PRS-FST": {"UP-TOOLS": ("rod sharpener + length press jigs (printed tooling)", NOT_BUYER, 0.0),
                "PCB-BAD": ("ball alignment disc PCB (tooling)", NOT_BUYER, 2.0)},
    "PRS-CHK": {"C-LAP": ("lapping film + float glass (build tooling), ASSUMPTION", NOT_BUYER, 30.0)},
    "PRS-DCK": {"C-REAM4": ("hand reamer Ø4 H7, ASSUMPTION", NOT_BUYER, 15.0),
                "C-FGAUGE": ("50 N digital force gauge (test equipment), ASSUMPTION", BUYER_CAL, 40.0)},
    "PRS-T1S": {"C-BAL": ("0.001 g balance (force calibration, test equipment), ASSUMPTION", BUYER_CAL, 150.0)},
    "ARM-INT": {"ARM-INT-A02": ("24 V power adapter kit, bench bring-up before ELC-PWR (BOM note)", NOT_BUYER, None),
                "ARM-INT-P05": ("teach pin tool (re-teaching tool), stock ASSUMPTION", BUYER_CAL, 5.0)},
    "WET-EXH": {"EXH-FAN": ("PROTOTYPE ONLY extraction fan (ADR-0022: the site supplies extraction)", BUYER_SITE,
                            None)},
    "ELC-MCB": {pid: ("Rev A (v4) board set for M1; the shipped cell uses Rev B", NOT_BUYER, None) for pid in
                ("A-PCB", "A-PCBA", "A-D2", "A-J4", "A-J5", "A-J7", "A-C1", "A-J1", "A-MCU", "A-DRV", "A-BUCK5",
                 "A-C4", "A-R1", "A-MATE", "A-PSU12", "A-PSU5")},
    "FRM-STD": {f"FRM-STD-S{i:02d}": ("cell stand: the bench the cell stands on (site equipment, owner-built wood, "
                                      "MCORE-236)", BUYER_SITE, None) for i in range(1, 38)},
    "SAF-HAZ": {pid: ("PPE / spill / first-aid / fire equipment (SAF-HAZ ppe.md, sops.md)", BUYER_SITE, None)
                for pid in ("SAF-01", "SAF-02", "SAF-03", "SAF-04", "SAF-05", "SAF-06", "SAF-07", "SAF-08",
                            "SAF-09", "SAF-10", "SAF-13", "SAF-14")},
}
# Priced lines bought with spares: per-cell qty (the rest = program spares). Source: the line's own note.
PER_CELL_QTY = {"ENC-PCB": 2, "B-PCB": 2, "CXY-C02": 52, "CTS-C06": 1, "CTS-C09": 1, "CTS-C16": 1, "MFR-303": 2,
                "WET-C06": 2, "WET-C09": 1, "WET-C40": 1}
# Master-BOM lines for program equipment that no unit BOM lists (ordered qty)
PROGRAM_LL = [("LL-22", 5, "EA rev A enable adapter for the Rev A boards (M1 prototype)", NOT_BUYER),
              ("LL-02", 2, "2 spare PBC stages beyond one cell", NOT_BUYER)]
# PRS bench test rig (carvera-rev1.md, MCORE-62): program test fixture, not in a cell. Only its own parts are
# costed here; the station parts it carries (bridge plate, dock, microscope, fine stage, chuck, tool) are in their units.
RIG_BOM = REPO / "00-program/bom/test-rig/bom.csv"
PROTOTYPE_ONLY = "PROTOTYPE ONLY"  # rollup.py rule: program cost, not cell cost (WET-EXH fan, ADR-0022)

# --------------------------------------------------------------------------- designed units: unpriced lines
# unit -> [(part_ids covered, USD, basis)]
ALLOC = {
    "PRS-FST": [
        (["UP-BB-M", "UP-EE-M", "UP-MH-M", "UP-MM-M", "UP-RBC", "PCB-BJP", "PCB-ENC", "C-MOT", "C-BALL1", "C-PU",
          "C-MAG3", "C-ROD", "C-DWL2", "C-SCR", "C-CRB", "C-INS"], 250.0,
         "upstream v4 BOM (ball joints, bearings, magnets, motors, PCBs, LL-10): plan.md sec. 9 'Fine stage' low end"),
        (["C-ENC"], 3 * 21.0, "3 x MT6835 at the LL-09 allowance $21 (allowances.md A6)"),
        (["FST-EEA-M", "FST-TOP", "FST-SPA", "FST-SPC", "C-BALL6", "C-MAG10", "C-SCR2", "C-DWL4",
          "C-TUBE", "C-PI4"], 48.0,
         "MCore additions: 2 milled stock pieces at PRS-CXY stock prices (CXY-M03 $12), balls/magnets/fittings "
         "at MFR-305 $1 / CXY-C09 $0.40 class (ESTIMATE); FST-BAS-M is priced in 04-build/bom-changes.csv "
         "(JLCPCB, ORD-018), its $12 stock share is taken out"),
        (["C-BRG"], 60.0, "6 hybrid ceramic bearings, ASSUMPTION $10 each (size UNVERIFIED in the BOM)"),
    ],
    "PRS-CHK": [
        (["CHK-BOD", "CHK-LOC"], 32.0, "6061 12.7 mm stock as CXY-M03 ($12) + 6 mm PEEK offcut, ASSUMPTION $20"),
        (["C-PIN3", "C-DISC", "C-SHIM", "C-FHCS3", "C-SHCS3", "C-BARB"], 30.0,
         "pins at CXY-C09 $0.40, discs at MFR-307 $6, shims at CXY-C11 $6, barbs + screws (ESTIMATE)"),
    ],
    "PRS-DCK": [
        (["DCK-CUP"], 3.0, "cup offcut $3; DCK-BAR is priced in 04-build/bom-changes.csv (JLCPCB, ORD-018), its "
         "$25 bar stock (CXY-M01 class) is taken out"),
        (["DCK-PCB-12", "DCK-PCB-20", "DCK-PCB-HAL", "C-TMAG2"], 20.0,
         "3 small JLC boards (A-PCB $2 per 5) + share of PCBA, TMAG5273 x2, ESTIMATE"),
        (["C-SPR12", "C-SPR20"], 20.0, "2 spring-pin strips per cell (BOM qty 1 + 1 spare each), ASSUMPTION $10 each"),
        (["C-PIN4", "C-MAG13", "C-ORING", "C-PUSH", "C-SCR", "C-SHIM", "C-DWL4"], 25.0,
         "pins at CXY-C09 $0.40, magnets, O-rings, push-ins, screws, shim (ESTIMATE)"),
        (["C-CABLE"], 35.0, "fixed harness, as CTS-H01 $35"),
    ],
    "PRS-T1S": [
        (["T1S-BPL", "T1S-FRM", "T1S-MOV", "T1S-CLF", "T1S-CLM", "T1S-CRT", "T1S-SBK", "T1S-ADB"], 30.0,
         "small 6061 stock pieces, ASSUMPTION by CXY-M0x stock prices ($2-12)"),
        (["T1S-SNS", "T1S-PAD"], 15.0, "2 small JLC boards + PCBA share (A-PCB / A-PCBA class)"),
        (["C-BLADE", "C-BALL6", "C-BALL2", "C-MAG2", "C-MAG3", "C-STL3", "C-STL12", "C-TMAG", "C-SCR", "C-WIRE"],
         35.0, "shim strip, balls (MFR-305 $1 class), magnets, TMAG5273 x2, screws, wire (ESTIMATE)"),
    ],
    "ARM-INT": [
        (["ARM-INT-C04"], 59.90, "LL-23 Seeed discharge module, PAGE $59.90"),
        (["ARM-INT-C01", "ARM-INT-C02", "ARM-INT-C03"], 50.0,
         "90 x 90 x 3 tube cut to length + M4 rod, nuts, ASSUMPTION"),
        (["ARM-INT-P07", "ARM-INT-P10", "ARM-INT-P11", "ARM-INT-C12", "ARM-INT-C13", "ARM-INT-C14", "ARM-INT-C15",
          "ARM-INT-C16"], 69.0,
         "park cradle, outboard column at (618, 346) (MCORE-240 Step 0 A-prime): P10 92 x 120 + P11 41 x 192 from 1 in "
         "6061 (189 cm2 at 2 x the CXY-M01 1/2 in rate, $0.170/cm2; one 6 x 8 in plate) $32, P07 70 x 92 3/8 in offcut $4, "
         "2 ft 1 x 1/8 in square tube $15, 3/4 in square bar $4, M6 rod + nuts $4, locating pin + 2 M6 bolts $8, M5 + M3 "
         "screws $2, ASSUMPTION (CXY-M0x stock class); TPU heads print ($0)"),
        (["ARM-INT-P01", "ARM-INT-P02"], 20.0, "2 SendCutSend 3.175 plates at ELC-PWR-P03 $10"),
        (["ARM-INT-C05", "ARM-INT-C06", "ARM-INT-C07"], 45.0,
         "2 m torsion-rated 12-core robot cable ASSUMPTION $30, PU tube 4 m, straps"),
    ],
    "WET-EXH": [
        (["EXH-WAL-A", "EXH-WAL-F", "EXH-COL", "EXH-SHT", "EXH-WAL-B", "EXH-ROOF", "EXH-PLN", "EXH-CAB", "EXH-CDR",
          "EXH-GDE", "EXH-ORF"], 300.0,
         "11 SendCutSend HDPE/PP panel sets, $10-55 each by the ELC-PWR-P01 $55 / CUR-S01 $45 / ELC-PWR-P03 $10 "
         "sheet estimates, ASSUMPTION"),
        (["EXH-BLK"], 10.0, "16 corner blocks from offcut stock"),
    ],
    "FRM-BAS": [
        (["FRM-BAS-C01", "FRM-BAS-C02", "FRM-BAS-C03", "FRM-BAS-C04"], 7.48 * 58.74,
         "LL-14 4040: 2x1.0 + 6x0.77 + 2x0.21 + 4x0.11 = 7.48 m at $58.74/m (DigiKey Rose+Krieger 4815000.1000, "
         "LISTING 2026-12-14)"),
        (["FRM-BAS-P01", "FRM-BAS-P02"], 2 * 300.0,
         "LL-15 deck plates: 0.425 m2 each; 6061 1/4 in plate $793.99 per 36x60 in (Zoro LISTING) = $56.9/ft2 -> "
         "$260 stock + cutting, ASSUMPTION $300 each until the ORD-017 quote"),
        (["FRM-BAS-P07"], 76 * 4.0, "76 bent 0.125 5052 brackets, ASSUMPTION $4 each (SendCutSend, no quote)"),
        (["FRM-BAS-P03", "FRM-BAS-P04", "FRM-BAS-P05"], 50.0,
         "pedestal + 4 foot brackets + cover plate, by ELC-PWR-P01..P03 sheet estimates"),
        (["FRM-BAS-C06", "FRM-BAS-C07", "FRM-BAS-C08", "FRM-BAS-C09", "FRM-BAS-C10", "FRM-BAS-C11", "FRM-BAS-C16",
          "FRM-BAS-C12"], 90.0,
         "166 T-nuts + 206 screws + washers: ~372 pcs at ~$0.15-0.30 (ELC-MCB SCR-M6 $0.15), ESTIMATE"),
        (["FRM-BAS-C13", "FRM-BAS-C14", "FRM-BAS-C15"], 80.0,
         "4 Elesa levelling feet ASSUMPTION $15, shim kit as CXY-C11 $6, 4 isolation mounts"),
    ],
}

# --------------------------------------------------------------------------- not-designed units (lean allocations)
NOT_DESIGNED = {
    "PRS-T2P": (250.0, "16 tungsten needles Ø0.25: 2 x FST 10130-10 $97.50/10 (finescience.com LISTING) = $195; "
                       "probe-card PCB + tool body + 20-pin harness $55 (A-PCB / CXY stock class, ASSUMPTION)"),
    "PRS-T3D": (90.0, "2 x 3/2 valves at CTS-V09 $20, tool body + balls/magnet $30 (T1S class), harness $20; "
                      "precision regulator already in utilities A11 (IR1000); syringes/needles = consumables"),
    "PRS-T4N": (175.0, "hollow-shaft NEMA 8 $45.99 (oyostepper.com LISTING), MT6835 $21 (A6), 3 Juki 50x nozzles "
                       "~$12.69 each (eBay LISTING) $38, vacuum sensor + Hall $20, body stock + balls $50"),
    "ARM-ATC": (150.0, "bayonet servo, 12 spring pins + pads (C-SPR12 class), 3 pins, 2 pneumatic ports, master + "
                       "6 tool-plate blanks from 6061 offcuts, ID resistors: built-up ASSUMPTION"),
    "ARM-WEE": (45.0, "4 mm 6061 paddle stock $15, 3 PEEK pads $10, vacuum switch/sensor $15, fittings $5 "
                      "(CTS-S07 / CXY stock class)"),
    "ARM-RCK": (90.0, "SendCutSend base ~ELC-PWR-P01 $55 class, 6 slotted optical sensors at CTS-C14 $4, steel vee "
                      "inserts, purge cup, brush; cradles printed"),
    "WIO-CAS": (60.0, "4-inch 25-slot PP cassette ASSUMPTION $40, reflective mapping sensor + seat switch $20; "
                      "nest printed"),
    "WIO-PAL": (140.0, "NEMA 17 + MT6835 ($21, A6), Ø60 chuck stock (CTS-M05 class), 2 x 61800 bearings + lip "
                       "seal (CTS-C05/C06 $9/$15), chuck valve (CTS-V08 $35), TSL1401-class edge sensor"),
    "WET-BNC": (900.0, "reference design CTS-SPN $885 (ADR-0003: the spin coater in chemical-resistant "
                       "materials) - $136 resist-only lines (CTS-C16/C17/R01/V09) + $150 for 4 chemical valves, "
                       "pressure pot, conductivity cell, drain diverter (ASSUMPTION)"),
    "FDR-TAP": (130.0, "6 feeders x ~$20 (N20 gear motor, small JLC PCB, optical sprocket sensor at CTS-C14 $4; "
                       "printed body) + rail stock, ASSUMPTION"),
    "FDR-TRY": (15.0, "milled/printed plate with 2 fiducials, offcut stock"),
    "FDR-UPC": (285.0, "Arducam 1.58 MP IMX296 mono global-shutter USB3 $199.99 (arducam.com PAGE; 1456 px x "
                       "3.45 um = 5.0 mm FOV at 1x), 1x fixed-focus lens ASSUMPTION $60, amber ring light $20, "
                       "cover glass $5"),
    "FRM-ENC": (2066.0, "2 x PSENmlock mini guard locking GBP 267.89 = $340 each (pilz.com LISTING) $680; wet door "
                        "PSENcode ~EUR 165 = $173; 2x2 ft H13 FFU $630 (Terra 6601-22-H, eBay LISTING); 2 sheets "
                        "6 mm twin-wall PC 4x8 ft $59.08 (eplastics.com LISTING) $118; 4 mm solid PC doors $80; "
                        "14 m 2020 (A9) at ASSUMPTION $20/m $280; sensors, amber LED, film, hinges $105"),
    "ELC-IOB": (138.0, "RP2350 + 3 x MAX31865 + 16 valve drivers + 16 isolated inputs, JLC PCBA; ELC-MCB B-PCB "
                       "$2 + B-PCBA $40 per board as the base, ASSUMPTION; rollup.py had $200-500 for IOB + TMB "
                       "x 2 builds; + $18 paddle vacuum sensor S5 and its 0.3 mm restrictor moved from ARM-WEE "
                       "(PM decision on ARM-WEE Q8, PR #61, MCORE-34)"),
    "ELC-TMB": (200.0, "16 x 4 reed matrix (64 relays, ASSUMPTION ~$2 each), 24-bit ADC, SMU stage, JLC PCBA "
                       "(ASSUMPTION)"),
}

# Cell-level items that no unit owns (rollup.py ELECTRONICS_REST and UTILITIES, low ends)
CELL = [
    ("Utilities (vacuum pump, lockout valve, filter, S2, IR1000, tube, fittings)", 362.75,
     "allowances.md A11 low end (rollup.py)"),
    ("Cell PC, N100-class mini PC", 150.0, "rollup.py ALLOWANCE low end, UNVERIFIED"),
    ("Powered USB3 hubs", 40.0, "rollup.py ALLOWANCE low end, UNVERIFIED"),
    ("Cell cabling, connectors, ducts outside the power enclosure", 100.0, "rollup.py ALLOWANCE low end"),
]

# Unit BOM lines that are master-BOM long-lead items (committed when the LL status is approved/ordered)
COMMITTED_LL = {
    "ARM-INT-A01": "LL-01", "ARM-INT-C04": "LL-23", "CXY-C01": "LL-02", "MFR-001": "LL-07",
    "OPT-OBJ": "LL-03", "OPT-TL": "LL-04", "OPT-CAM": "LL-05",
    # LL lines that are unit BOM lines but not committed (status quote) or priced differently in the unit BOM:
    "MFR-101": "LL-21", "CXY-C03": "LL-09", "CXY-C04": "LL-13",
}
# Master-BOM lines that belong to a unit but are missing from its bom.csv (per-cell qty)
EXTRA_LL: dict = {}

# Unit overruns against the allocation accepted at design review and carried into the MV cost-down study
OVERRUNS = [
    ("ARM-WEE", 45.0, 79.0,
     "PM decision on Q8 under owner delegation (PR #61, MCORE-183): S5 + restrictor ($18) moved to ELC-IOB; ESD PEEK "
     "pads kept (R12); levers for the study: 6061 from PRS/ATC offcuts (-$28), stock quotes instead of allowances"),
    ("WIO-CAS", 60.0, 94.0,
     "owner decision Q11 on PR #66 (2026-12-14, MCORE-206): accepted for rev 1; levers for the MV study: carrier and base "
     "plate 6061 from PRS/ATC/WEE offcuts (-$25 to -$40), ESD PEEK from the ARM-WEE WEE-PK offcut (-$12)"),
    ("WIO-PAL", 140.0, 192.0,
     "owner decision Q11 on PR #66 (2026-12-14, MCORE-206): accepted for rev 1; levers for the MV study: S6 into the ELC-IOB "
     "sensor budget as ARM-WEE S5 (-$18), 6061 from offcuts (-$25), MCB-C carried by ELC-MCB as its third board (moves $32)"),
    ("WET-BNC", 900.0, 2102.0,
     "owner decision Q1 on PR #67 (2026-12-15, MCORE-210): about $2,000 accepted for rev 1 (design $2,102 per cell after "
     "the PM-review LEL fix and the two-part bowl); levers for the MV study: time-pressure dispense without the 5 liquid valves (-$295, after a "
     "+-10 % demo), share the CTS pot regulator (-$70), reed lid switch (-$50), offcut stock (-$60): about $1,610"),
    ("ARM-RCK", 90.0, 227.8,
     "owner decision Q7 on PR #68 (2026-12-15, MCORE-214): accepted for rev 1 after the PM's two levers (collars and "
     "targets to the tool budgets, 3-2-1 base fixing: $274 -> $228); levers for the MV study: yoke blanks and base plates "
     "from the ORD-017 deck-sheet remnant (-$40, owner action), one combined base plate where slots allow (-$15), "
     "sensor PCBA on a shared rack panel (-$10)"),
    ("ARM-INT", 1233.0, 1302.0,
     "PM decision on Q9 under the owner's cost delegation (2026-12-17; MCORE-240 Step 0 A-prime, park cradle stock "
     "$35 -> $69; an earlier $58 figure had an arithmetic error); levers for the MV study: P10 / P11 cantilevers from "
     "PRS/ATC 1 in 6061 offcuts (-$32)"),
    ("ELC-IOB", 156.0, 299.7,
     "owner decision Q11 on PR #70 (2026-12-15, MCORE-220): about $300 accepted for rev 1 (allocation $138 + $18 for S5; "
     "140 census channels on two 4-layer PCBAs); levers for the MV study: build 5 sets instead of 2 (-$86 per cell on "
     "the fixed PCBA costs), JLC basic-part substitutions (-$25 to -$30), one board at the MV respin (-$40); overlapping, "
     "about $180"),
]

# Top cost-down candidates (MV study). Savings are estimates for the study to confirm, not decisions.
CANDIDATES = [
    ("ELC-PWR", 1000.0,
     "owner decision 39, first item: safety logic (PNOZmulti base + expansion ~$1,060) vs a smaller controller or "
     "relay modules; 6 contactors x $75; PSU consolidation (MV.md study scope). Estimate: one third of $2,927"),
    ("FRM-ENC", 150.0,
     "design $1,958 already has the own-build 305 x 305 H13 FFU ($280 vs $630) and 2 x PSENmlock mini ($340); "
     "left: quotes for the 2020 cut list, two-wall PC and amber film instead of listing estimates; estimate $150 "
     "(FRM-ENC design.md calc K, MCORE-47)"),
    ("FRM-BAS", 400.0,
     "76 bent brackets ($304 ASSUMPTION) -> standard 4040 corner brackets or printed; extrusion and deck plates on "
     "real quotes (ORD-013, ORD-017) instead of the single-piece DigiKey and retail-plate prices used here"),
    ("WET-BNC", 475.0,
     "owner decision Q1 on PR #67 (2026-12-15, MCORE-210): about $2,000 per cell accepted for rev 1 (design $2,102 after the "
     "LEL fix: bowl-flow switch, base plate); levers to this study: time-pressure dispense on the per-stream pot valves "
     "without the 5 liquid valves (-$295, accuracy demo first), share the CTS pot regulator (-$70), reed lid switch for "
     "the coded switch (-$50), offcut stock (-$60); estimate $475"),
    ("WIO-CAS", 40.0,
     "owner decision Q11 on PR #66 (MCORE-206): +$34 accepted for rev 1, levers to this study: carrier/base 6061 from "
     "offcuts (-$25 to -$40), ESD PEEK from the WEE-PK offcut (-$12); estimate $40"),
    ("WIO-PAL", 35.0,
     "owner decision Q11 on PR #66 (MCORE-206): +$52 accepted for rev 1, levers to this study: S6 into the ELC-IOB sensor "
     "budget (-$18), 6061 from offcuts (-$25); MCB-C to ELC-MCB moves $32 (not a cell saving); estimate $35"),
    ("ELC-IOB", 120.0,
     "owner decision Q11 on PR #70 (MCORE-220): $300 accepted for rev 1; levers to this study: 5-set PCBA build (-$86), "
     "JLC basic parts (-$25 to -$30), one board at the MV respin (-$40), overlapping; estimate $120"),
    ("PRS-OPT", 250.0,
     "illumination: OPT-LED Thorlabs M590L4 ($254) + SM1 tubes ($110) -> a 590 nm LED on a heat-sink board and bores "
     "in the milled body; estimate $250 (ASSUMPTION, must keep PRS-OPT-R04/R13)"),
]


# --------------------------------------------------------------------------- helpers
def load_units() -> list[dict]:
    units = []
    pat = re.compile(r"\{id:\s*([\w-]+),\s*plane:\s*(MCORE-\d+),\s*kind:\s*(\w+),\s*gate:\s*(\w+),\s*path:\s*([^,]+),"
                     r"\s*name:\s*\"([^\"]+)\"")
    for line in UNITS.read_text().splitlines():
        m = pat.search(line)
        if m and not line.lstrip().startswith("#"):
            uid, plane, kind, gate, path, name = m.groups()
            units.append(dict(id=uid, plane=plane, kind=kind, path=path.strip(), name=name))
    return units


def stage(path: str) -> str:
    f = REPO / path / "unit.yaml"
    if not f.exists():
        return "-"
    m = re.search(r"^stage:\s*(\S+)", f.read_text(), re.M)
    return m.group(1) if m else "-"


def read_bom(path: str) -> list[dict]:
    """A unit's 02-design/bom.csv with its build-stage changes (04-build/bom-changes.csv) applied by part_id."""
    bom = REPO / path / "02-design/bom.csv"
    if not bom.exists():
        return []
    ch = REPO / path / "04-build/bom-changes.csv"
    over = {r["part_id"]: r for r in csv.DictReader(ch.open())} if ch.exists() else {}
    design = list(csv.DictReader(bom.open()))
    ids_all = [r["part_id"] for r in design]
    # a part_id listed twice in the design (WET-BNC WET-R03): the change replaces only the row with the same name
    rows = [over[r["part_id"]] if r["part_id"] in over and (ids_all.count(r["part_id"]) == 1
                                                             or over[r["part_id"]]["name"] == r["name"]) else r
            for r in design]
    ids = {r["part_id"] for r in rows}
    return rows + [r for pid, r in over.items() if pid not in ids]    # parts added at build stage


def fnum(s: str) -> float | None:
    try:
        return float(s)
    except (TypeError, ValueError):
        return None


def money(x: float) -> str:
    return f"{x:,.0f}"


# plan.md section 9 categories (the old top-down estimate) and the units in each
CATEGORY = {
    "Arm": ["ARM-INT", "ARM-ATC", "ARM-WEE", "ARM-RCK"],
    "Precision station": ["PRS-MFR", "PRS-CXY", "PRS-CHK", "PRS-OPT", "PRS-DCK", "PRS-T1S", "PRS-T2P", "PRS-T3D",
                          "PRS-T4N"],
    "Fine stage": ["PRS-FST"],
    "Wafer I/O": ["WIO-CAS", "WIO-PAL"],
    "Coat + wet + cure": ["CTS-SPN", "WET-BNC", "WET-EXH", "CUR-HOT"],
    "Feeders + up-camera": ["FDR-TAP", "FDR-TRY", "FDR-UPC"],
    "Frame + enclosure": ["FRM-BAS", "FRM-ENC"],
    "Electronics": ["ELC-PWR", "ELC-MCB", "ELC-IOB", "ELC-TMB", "cell:PC", "cell:hubs", "cell:cabling"],
    "Utilities": ["cell:utilities"],
    "Safety labels": ["SAF-HAZ"],
}
CELL_KEYS = ["cell:utilities", "cell:PC", "cell:hubs", "cell:cabling"]


def model() -> dict:
    """Bottom-up one-cell model. Returns rows per unit, program equipment, cell items and totals."""
    master = {r["part_id"]: r for r in csv.DictReader(MASTER.open())}
    units = load_units()
    rows, prog, issues = [], [], []
    for u in units:
        if u["kind"] == "program":
            continue
        bom = REPO / u["path"] / "02-design/bom.csv"
        r = dict(id=u["id"], plane=u["plane"], kind=u["kind"], stage=stage(u["path"]), priced=0.0, alloc=0.0,
                 committed=0.0, status="", basis="")
        lines = read_bom(u["path"])
        if lines:
            excl, peq = EXCLUDE.get(u["id"], {}), PROGRAM_EQUIP.get(u["id"], {})
            covered = {i for ids, _, _ in ALLOC.get(u["id"], []) for i in ids}
            unpriced = []
            for ln in lines:
                pid, q, p = ln["part_id"], fnum(ln["qty"]) or 0.0, fnum(ln["unit_cost_usd"])
                if pid in excl:
                    continue
                if pid in peq:
                    what, buyer, usd = peq[pid]
                    cost = p * q if p is not None else usd
                    if cost is None:
                        issues.append(f"{u['id']} {pid}: program equipment without a price")
                        continue
                    prog.append((u["id"], pid, what, cost, buyer))
                    continue
                if p is None:
                    if ln["fab_route"] == "print-ad5m" or pid in covered or (
                            ln["fab_route"] == "mill-carvera" and u["id"] in ("CTS-SPN", "CUR-HOT", "ARM-ATC", "ARM-WEE", "WIO-CAS", "WIO-PAL", "ARM-RCK", "WET-BNC")):
                        unpriced.append(pid)
                        continue
                    issues.append(f"{u['id']} {pid}: unpriced and no allocation")
                    continue
                qc = PER_CELL_QTY.get(pid, q)
                if qc < q:
                    prog.append((u["id"], pid, f"spares beyond one cell: {q - qc:g} x {ln['name'][:50]}",
                                 p * (q - qc), NOT_BUYER))
                r["priced"] += p * qc
                ll = COMMITTED_LL.get(pid)
                if ll and master[ll]["status"].split()[0] in ("approved", "ordered"):
                    r["committed"] += p * qc
            for ids, usd, basis in ALLOC.get(u["id"], []):
                r["alloc"] += usd
                if "ARM-INT-C04" in ids and master["LL-23"]["status"].startswith("approved"):
                    r["committed"] += usd
            r["status"] = "designed, BOM priced" if not unpriced else f"designed, {len(unpriced)} unpriced lines"
            r["basis"] = f"`{bom.relative_to(REPO)}`"
        elif u["id"] in NOT_DESIGNED:
            r["alloc"], r["basis"] = NOT_DESIGNED[u["id"]]
            r["status"] = "not designed"
        else:
            r["status"] = "designed, no hardware (empty BOM)" if bom.exists() else "no hardware"
        r["total"] = r["priced"] + r["alloc"]
        rows.append(r)
    for ln in csv.DictReader(RIG_BOM.open()) if RIG_BOM.exists() else []:
        p, q = fnum(ln["unit_cost_usd"]), fnum(ln["qty"]) or 0.0
        if p is None:
            issues.append(f"rig {ln['part_id']}: program equipment without a price")
            continue
        prog.append(("PGM-BOM", ln["part_id"], f"PRS bench test rig: {ln['name'].split(':')[0][:60]}", p * q, NOT_BUYER))
    for ll, q, what, buyer in PROGRAM_LL:
        p = fnum(master[ll]["unit_cost_usd"])
        prog.append(("master BOM", ll, what, (p or 0.0) * q, buyer))
    if issues:
        raise SystemExit("allocations: lines without a price or allocation:\n  " + "\n  ".join(issues))
    cell = dict(zip(CELL_KEYS, CELL))
    cell_total = sum(c[1] for c in CELL)
    total = sum(r["total"] for r in rows) + cell_total
    committed = sum(r["committed"] for r in rows)
    byid = {r["id"]: r for r in rows}
    cats = {}
    for c, keys in CATEGORY.items():
        cats[c] = sum(cell[k][1] if k in cell else byid[k]["total"] for k in keys)
    return dict(rows=rows, prog=prog, cell=CELL, cell_total=cell_total, total=total, committed=committed,
                prog_total=sum(x[3] for x in prog), categories=cats, byid=byid, units=units, master=master)


def main() -> None:
    m = model()
    rows, total, committed = m["rows"], m["total"], m["committed"]
    gap = total - TARGET
    reducible = total - committed
    share = gap / reducible if reducible > 0 else 0.0
    designed = [r for r in rows if r["status"].startswith("designed") and r["total"] > 0]
    notdes = [r for r in rows if r["status"] == "not designed"]

    print("## Per-unit table (one shipped cell, USD)\n")
    print("| Unit | Plane | Stage | Status | Priced lines | Allocation (unpriced lines or not designed) | "
          "Unit total | Committed | MV recovery share | Basis |")
    print("|---|---|---|---|---|---|---|---|---|---|")
    for r in rows:
        rec = (r["total"] - r["committed"]) * share
        url = f"[{r['plane']}](https://plane.raybello.com/voltpak/browse/{r['plane']}/)"
        print(f"| {r['id']} | {url} | {r['stage']} | {r['status']} | {money(r['priced'])} | {money(r['alloc'])} | "
              f"**{money(r['total'])}** | {money(r['committed'])} | {money(rec)} | {r['basis']} |")
    for name, usd, basis in m["cell"]:
        print(f"| cell-level | | | allowance | 0 | {money(usd)} | **{money(usd)}** | 0 | {money(usd * share)} | "
              f"{name}: {basis} |")

    print("\n## Program equipment (costed, in the program total, not in the per-cell number)\n")
    print("| Unit | Line | What | USD | Buyer |")
    print("|---|---|---|---|---|")
    for uid, pid, what, usd, buyer in m["prog"]:
        print(f"| {uid} | {pid} | {what} | {usd:,.2f} | {buyer} |")
    print(f"| | | **Total program equipment** | **{m['prog_total']:,.2f}** | |")

    print("\n## Allocations for unpriced lines of designed units\n")
    print("| Unit | Lines | Allocation $ | Basis |")
    print("|---|---|---|---|")
    for uid, items in ALLOC.items():
        for ids, usd, basis in items:
            print(f"| {uid} | {', '.join(ids)} | {usd:,.2f} | {basis} |")
    print("\nPrinted parts (print-ad5m) without a price count $0; CTS-SPN and CUR-HOT milled parts are covered by "
          "their own stock lines (CTS-STK, CUR-STK, ATC-STK, WEE-STK, CAS-STK/CAS-PK, PAL-STK, WET-STK). Spares inside unpriced lines are inside the allocations (small).")

    print("\n## Lines not costed here\n")
    print("| Unit | Line | Reason |")
    print("|---|---|---|")
    for uid, d in EXCLUDE.items():
        for pid, why in d.items():
            print(f"| {uid} | {pid} | {why} |")

    print("\n## Master BOM vs unit BOM price differences\n")
    print("| Unit line | LL | Unit BOM $ | Master BOM $ | LL status |")
    print("|---|---|---|---|---|")
    master = m["master"]
    for u in m["units"]:
        for ln in read_bom(u["path"]):
            ll = COMMITTED_LL.get(ln["part_id"])
            if not ll:
                continue
            a, b = fnum(ln["unit_cost_usd"]), fnum(master[ll]["unit_cost_usd"])
            if a != b:
                print(f"| {ln['part_id']} | {ll} | {a if a is not None else 'TBD'} | "
                      f"{b if b is not None else 'TBD'} | {master[ll]['status']} |")

    print("\n## Totals\n")
    sd = sum(r["total"] for r in designed)
    sn = sum(r["total"] for r in notdes)
    print("| Block | USD |")
    print("|---|---|")
    print(f"| Designed units ({len(designed)}): priced lines + allocations for their unpriced lines | {money(sd)} |")
    print(f"| Not-designed units ({len(notdes)}): allocations | {money(sn)} |")
    print(f"| Cell-level allowances | {money(m['cell_total'])} |")
    print(f"| **Projected one shipped cell (SYS-022 basis)** | **{money(total)}** |")
    print(f"| Target SYS-022 | {money(TARGET)} |")
    print(f"| **Gap to recover** | **{money(gap)}** ({gap / TARGET:.0%} over) |")
    print(f"| Committed (approved/ordered long-lead lines in unit BOMs) | {money(committed)} |")
    print(f"| Not committed | {money(reducible)} |")
    print(f"| Pro-rata cut needed on the uncommitted cost | {share:.0%} |")
    print(f"| Program equipment (not per cell) | {money(m['prog_total'])} |")
    print(f"\nDesigned units alone: ${money(sd)} = ${money(sd - TARGET)} over the target before any not-designed unit.")

    print(f"\n## Top {len(CANDIDATES)} cost-down candidates for the MV study (design savings, not reclassification)\n")
    print("| # | Unit | Current or allocation $ | Estimated saving $ | Lever |")
    print("|---|---|---|---|---|")
    byid = m["byid"]
    tot_sav = 0.0
    for i, (uid, sav, lever) in enumerate(CANDIDATES, 1):
        tot_sav += sav
        print(f"| {i} | {uid} | {money(byid[uid]['total'])} | {money(sav)} | {lever} |")
    print(f"| | **Total** | | **{money(tot_sav)}** | leaves **${money(gap - tot_sav)}** of the gap open |")

    print("\n## Unit overruns carried into the MV study (accepted at design review)\n")
    print("| Unit | Allocation $ | Design BOM $ | Over $ | Decision and levers |")
    print("|---|---|---|---|---|")
    for uid, alloc, bom, note in OVERRUNS:
        print(f"| {uid} | {money(alloc)} | {money(byid[uid]['total'])} | {money(byid[uid]['total'] - alloc)} | {note} |")


if __name__ == "__main__":
    main()
