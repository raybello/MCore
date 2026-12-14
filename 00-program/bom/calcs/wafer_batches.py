#!/usr/bin/env python3
"""PGM-BOM wafer batches after the owner decision of 2026-12-13 (40 wafers -> 19: batch 1 = 10 bare,
batch 2 = 9 coated, one Cr/Au deposition lot; owner, 2026-12-13).

Run: python3 00-program/bom/calcs/wafer_batches.py > 00-program/bom/calcs/wafer_batches.out.txt
Sources: owner decision 2026-12-13 (plan.md 14 #24); calcs/allowances.md A5 (lot prices);
00-program/decisions/calcs/pgm_rsk_calcs.py C13 (program wafer need); master-bom.csv lead time.
"""
from __future__ import annotations

import math
from datetime import date, timedelta


def h(title: str) -> None:
    print(f"\n## {title}")


def row(label: str, value: str, unit: str = "", note: str = "") -> None:
    print(f"  {label:<62}{value:>12} {unit:<8} {note}".rstrip())


# ------------------------------------------------------------------------------------------
h("W1 Batch 1: bare Si, scribe-tool trials only (owner purchase, Amazon.ca, stonylab listing)")
b1_qty, b1_unit = 10, 45.99  # owner-reported price; Amazon.ca, currency UNVERIFIED (likely CAD)
b1 = b1_qty * b1_unit
row("batch 1 qty", f"{b1_qty}", "wafers", "4 in prime, N-type (phosphorus), <100>, SSP, low resistivity; no oxide, no metal")
row("batch 1 cost", f"{b1:.2f}", "USD*", "*recorded at face value; if CAD the USD figure is lower")

# ------------------------------------------------------------------------------------------
h("W2 Batch 2: 9 wafers (one deposition lot), >= 0.5-1 um thermal oxide then Cr 10 nm / Au 200 nm (allowance, A5 basis)")
b2_qty = 9  # owner decision 2026-12-13: one 9-wafer deposition lot, not 10
oxide_lot, oxide_lot_usd = 25, 1800.0   # A5: Rogue Valley wet-oxide lot of 25, top of the $1,400-1,800 range
dep_lot, dep_lot_usd = 9, 980.0         # A5: University Wafer example, 9 x 100 mm wafers per metallisation lot
ox_lots = math.ceil(b2_qty / oxide_lot)
dep_lots = math.ceil(b2_qty / dep_lot)
ox_cost = ox_lots * oxide_lot_usd
dep_cost = dep_lots * dep_lot_usd
b2 = ox_cost + dep_cost
row("oxidised wafers: lots of 25", f"{ox_lots} x {oxide_lot_usd:.0f}", "USD", f"= {ox_cost:.0f}; {ox_lots * oxide_lot - b2_qty} oxidised wafers left uncoated")
row("Cr/Au deposition: lots of 9", f"{dep_lots} x {dep_lot_usd:.0f}", "USD", f"= {dep_cost:.0f}")
row("batch 2 allowance", f"{b2:.2f}", "USD", f"= {b2 / b2_qty:.2f} per wafer (ALLOWANCE, UNVERIFIED)")
row("batch 2 at 10 wafers (superseded: two deposition lots)", f"{ox_cost + 2 * dep_lot_usd:.2f}", "USD", f"9 wafers saves {dep_lot_usd:.0f}")
row("isolation check: low-resistivity Si without oxide", "short", "", "traces over bare low-rho Si fail SYS-009 isolation -> oxide is required")

# ------------------------------------------------------------------------------------------
h("W3 Wafer spend now vs the 40-wafer plan")
old = 40 * 212.50
new = b1 + b2
row("40 coated wafers at 212.50 (A5, superseded)", f"{old:.2f}", "USD")
row("batch 1 + batch 2", f"{new:.2f}", "USD", f"change {new - old:+.2f}")
other_cons = 1200.0  # plan.md 9 / plan_v1_1_calcs D11: non-wafer program consumables (9700 - 8500)
row("program consumables (wafers + 1200 other, plan 9)", f"~{new + other_cons:.0f}", "USD", "was ~9700")

# ------------------------------------------------------------------------------------------
h("W4 Coated-wafer need (C13) and the later purchase")
c13 = {  # copied from pgm_rsk_calcs.py C13 (planning numbers)
    "CTS spin curve + bake (re-coatable)": ("M2", 2),
    "M2 scribe/etch DOE on TV-0 (4 coupons/wafer)": ("M2", 8),
    "M4 TV-1 bring-up": ("M4", 5),
    "M5 10 consecutive TV-1 + 3 aborted": ("M5", 13),
    "M5 TV-2": ("M5", 2),
    "M6 beta acceptance 2 cells x 2": ("M6", 4),
    "launch demo / video / samples": ("M6", 3),
}
need = sum(v for _, v in c13.values())
to_m2 = sum(v for g, v in c13.values() if g == "M2")
later = need - b2_qty
row("C13 program need (coated wafers)", f"{need}", "wafers", "batch 1 bare wafers are extra: scribe trials, not in C13")
row("C13 need up to and including M2", f"{to_m2}", "wafers", f"batch 2 = {b2_qty}: short {to_m2 - b2_qty}, no spare")
row("  closing the M2 gap", "1", "wafer", "CTS spin curve on 1 wafer, stripped and re-coated, instead of 2 (C13 line is re-coatable)")
row("later purchase (C13 need - batch 2)", f"{later}", "wafers", "M4-M6; buy once TV-0 yield is known")
row("later purchase if beta sites supply their own wafers", f"{later - c13['M6 beta acceptance 2 cells x 2'][1]}", "wafers", "kit-level beta, owner decision 7")
row("later purchase at the 40-qty A5 rate (212.50), not budgeted", f"{later * 212.50:.2f}", "USD", "reference only; small lots cost more (W2)")
lead = 35  # master-bom.csv LL-08 lead time, UNVERIFIED
m4_start = date(2027, 3, 22)  # S08 start, TV-1 bring-up (plan 10.1)
m2 = date(2027, 2, 21)
row("lead time (master-bom.csv, UNVERIFIED)", f"{lead}", "days")
row("order by, to have wafers at S08 start (2027-03-22)", f"{m4_start - timedelta(days=lead)}", "")
row("arrival if ordered the day after M2 (2027-02-22)", f"{m2 + timedelta(days=1 + lead)}", "")

