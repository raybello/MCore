#!/usr/bin/env python3
"""PGM-BOM wafer batches after the owner decisions of 2026-12-13 and 2026-12-14.

2026-12-13: 40 wafers -> two batches (batch 1 bare, batch 2 = 9 coated, one Cr/Au deposition lot).
2026-12-14: batch 2's oxide comes from a thermal-oxidation SERVICE on our own bare wafers (not bought
oxidised wafers); 9 of the 10 bare stonylab wafers already bought become batch 2, 1 stays bare for scribe
trials; more bare wafers are bought later for PRS-T1S; the $45.99 price is CAD.

Run: python3 00-program/bom/calcs/wafer_batches.py > 00-program/bom/calcs/wafer_batches.out.txt
Sources: owner decisions 2026-12-13 / 2026-12-14 (plan.md 14 #24, #25); calcs/allowances.md A5 (lot prices);
Bank of Canada FXUSDCAD (Valet API, https://www.bankofcanada.ca/valet/observations/FXUSDCAD/json);
00-program/decisions/calcs/pgm_rsk_calcs.py C13 (program wafer need); plan.md 10.1 (sprint dates);
master-bom.csv lead time.
"""
from __future__ import annotations

import math
from datetime import date, timedelta


def h(title: str) -> None:
    print(f"\n## {title}")


def row(label: str, value: str, unit: str = "", note: str = "") -> None:
    print(f"  {label:<62}{value:>12} {unit:<8} {note}".rstrip())


# ------------------------------------------------------------------------------------------
h("W0 Currency: the stonylab price is CAD (owner, 2026-12-14)")
usdcad = 1.4371            # CAD per USD, Bank of Canada daily average FXUSDCAD, 2026-12-11
usdcad_date = "2026-12-11"  # last business day before the purchase (2026-12-13, a Sunday)
cad_unit = 45.99           # Amazon.ca stonylab listing, owner-reported, CAD, excl. tax and shipping
usd_unit = round(cad_unit / usdcad, 2)
row("USD/CAD (Bank of Canada FXUSDCAD)", f"{usdcad:.4f}", "CAD/USD", f"daily average {usdcad_date}")
row("unit price", f"{cad_unit:.2f}", "CAD", f"= {usd_unit:.2f} USD")

# ------------------------------------------------------------------------------------------
h("W1 Bare wafers bought by the owner (LL-08a; Amazon.ca, stonylab listing, 2026-12-13)")
bought = 10
to_b2, kept_bare = 9, 1    # owner decision 2026-12-14
assert to_b2 + kept_bare == bought
row("bought", f"{bought}", "wafers", "4 in prime, N-type (phosphorus), <100>, SSP, low resistivity; no oxide, no metal")
row("  -> batch 2 substrates (oxidation service, then Cr/Au)", f"{to_b2}", "wafers")
row("  -> kept bare (batch 1, scribe-tool trials only)", f"{kept_bare}", "wafer")
b1_cad = bought * cad_unit
b1 = bought * usd_unit
row("cost", f"{b1_cad:.2f}", "CAD", f"= {b1:.2f} USD at {usdcad} ({usdcad_date}); excl. tax and shipping")

# ------------------------------------------------------------------------------------------
h("W2 Batch 2: 9 of our bare wafers -> 0.5-1 um thermal oxide (service) -> Cr 10 nm / Au 200 nm (allowance, A5 basis)")
b2_qty = to_b2
oxide_run_usd = 1800.0     # A5: Rogue Valley wet-oxide lot of 25 INCLUDING substrates (top of $1,400-1,800);
                           # used as a ceiling for one oxidation-service run on customer wafers (no service price
                           # was found published; Pure Wafer / Rogue Valley quote on request)
dep_lot, dep_lot_usd = 9, 980.0  # A5: University Wafer example, 9 x 100 mm wafers per metallisation lot
dep_lots = math.ceil(b2_qty / dep_lot)
dep_cost = dep_lots * dep_lot_usd
b2 = oxide_run_usd + dep_cost
row("oxidation service: 1 furnace run (ceiling)", f"{oxide_run_usd:.0f}", "USD", "A5 oxidised-lot price incl. 25 substrates; a service on our wafers should cost less")
row("Cr/Au deposition: lots of 9", f"{dep_lots} x {dep_lot_usd:.0f}", "USD", f"= {dep_cost:.0f}")
row("batch 2 service allowance", f"{b2:.2f}", "USD", f"= {b2 / b2_qty:.2f} per wafer (ALLOWANCE, UNVERIFIED); substrates are in LL-08a")
row("isolation check: low-resistivity Si without oxide", "short", "", "traces over bare low-rho Si fail SYS-009 isolation -> oxide is required")

# ------------------------------------------------------------------------------------------
# ------------------------------------------------------------------------------------------
h("W3 Wafer spend now vs earlier plans")
old = 40 * 212.50
prev = 10 * cad_unit + b2  # 2026-12-13 roll-up: 459.90 at face value + 2780
new = b1 + b2
row("40 coated wafers at 212.50 (A5, superseded)", f"{old:.2f}", "USD")
row("2026-12-13 plan (batch 1 at face value 459.90 + batch 2)", f"{prev:.2f}", "USD")
row("LL-08a (USD) + batch 2 services", f"{new:.2f}", "USD", f"change {new - prev:+.2f} vs 2026-12-13; {new - old:+.2f} vs 40 wafers")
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
row("C13 program need (coated wafers)", f"{need}", "wafers", "bare scribe-trial wafers are extra, not in C13")
row("C13 need up to and including M2", f"{to_m2}", "wafers", f"batch 2 = {b2_qty}: short {to_m2 - b2_qty}, no spare")
row("  closing the M2 gap", "1", "wafer", "CTS spin curve on 1 wafer, stripped and re-coated, instead of 2 (C13 line is re-coatable)")
row("later purchase (C13 need - batch 2)", f"{later}", "wafers", "M4-M6 coated wafers; buy once TV-0 yield is known")
row("later purchase if beta sites supply their own wafers", f"{later - c13['M6 beta acceptance 2 cells x 2'][1]}", "wafers", "kit-level beta, owner decision 7")
row("later purchase at the 40-qty A5 rate (212.50), not budgeted", f"{later * 212.50:.2f}", "USD", "reference only; small lots cost more (W2)")
lead = 35  # master-bom.csv LL-08 lead time, UNVERIFIED
m4_start = date(2027, 3, 22)  # S08 start, TV-1 bring-up (plan 10.1)
m2 = date(2027, 2, 21)
row("lead time (master-bom.csv, UNVERIFIED)", f"{lead}", "days")
row("order by, to have wafers at S08 start (2027-03-22)", f"{m4_start - timedelta(days=lead)}", "")
row("arrival if ordered the day after M2 (2027-02-22)", f"{m2 + timedelta(days=1 + lead)}", "")


# ------------------------------------------------------------------------------------------
h("W5 Later purchase of bare wafers for PRS-T1S scribe trials (owner, 2026-12-14)")
s04 = date(2027, 1, 25)    # plan.md 10.1: S04 (dock, scribe tool) starts; LL-08a need-by
m2_t1s = date(2027, 2, 21)  # plan.md 10.2: PRS-T1S released at M2
amazon_lead = 14           # ASSUMPTION, UNVERIFIED: replace with batch 1's measured order-to-delivery time
row("bare wafers kept for scribe trials now", f"{kept_bare}", "wafer", "covers the first S04 force/line-width trials only")
row("later bare purchase: quantity", "TBD", "", "set by the PRS-T1S test plan; reference: one more pack of 10")
row("  reference cost, pack of 10 (same listing)", f"{bought * cad_unit:.2f}", "CAD", f"= {bought * usd_unit:.2f} USD; not in the roll-up")
row("need by (S04 start, PRS-T1S scribe trials)", f"{s04}", "", f"PRS-T1S must be released at M2 {m2_t1s}")
row("order by (need-by - assumed lead)", f"{s04 - timedelta(days=amazon_lead)}", "", f"lead {amazon_lead} d ASSUMED")
