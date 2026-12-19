#!/usr/bin/env python3
"""PGM-BOM cost roll-up. Prints ../cost-rollup.md.

Run: python3 00-program/bom/calcs/rollup.py > 00-program/bom/cost-rollup.md
One source of truth (MCORE-62, 2026-12-14): the per-cell number and the category table come from the bottom-up
model in allocations.py (unit BOMs + allocations). The category view is a derived summary; plan.md section 9
ranges are shown only for comparison. This file adds the long-lead purchase list, the utilities allowance A11,
program equipment and program consumables (master-bom.csv). SYS-022 = one cell, excl. labour and consumables.
"""
from __future__ import annotations

import csv
import re
from pathlib import Path

import importlib.util

_spec = importlib.util.spec_from_file_location("allocations", Path(__file__).resolve().parent / "allocations.py")
allocations = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(allocations)

BOM = Path(__file__).resolve().parent.parent / "master-bom.csv"
REPO = Path(__file__).resolve().parents[3]

CONSUMABLES = "Consumables (MVP program)"
# plan.md sec. 9 top-down estimate per category, for comparison only (v1.2 values before the design BOMs replaced
# them: coat+wet+cure ADR-0021, electronics plan v1.1 1,000-1,800, utilities A11). Wafer I/O and safety labels had none.
SEC9_ORIG = {
    "Arm": (1754, 1754), "Precision station": (1600, 3200), "Fine stage": (250, 400),
    "Coat + wet + cure": (840, 1470), "Feeders + up-camera": (350, 700), "Frame + enclosure": (900, 1600),
    "Electronics": (1000, 1800), "Utilities": (363, 891),
}
SEC9_LO = sum(a for a, _ in SEC9_ORIG.values())
SEC9_HI = sum(b for _, b in SEC9_ORIG.values())

# Utilities allowance A11 (calcs/allowances.md): on-board items only, compressor off the cell (ADR-0017, ICD-07 7.5).
# FX assumptions (UNVERIFIED, same practice as A1): USD per GBP, EUR, AUD.
GBP, EUR, AUD = 1.27, 1.05, 0.65
# item -> (low USD, high USD, basis)
UTILITIES = {
    "Vacuum pump, oil-free diaphragm, >= -70 kPa (ICD-07 7.1)": (
        89.0, 347.94, "low: eBay 20-23 L/min oilless diaphragm listings $89-94 (vacuum and voltage not stated); "
                      "high: Thomas 007BDC19/24, -780 mbar, 24 V DC, smcpneumatics.com $347.94"),
    "Inlet lockout shut-off valve, SMC VHS20 G1/4": (
        29.21 * EUR, 70.40 * AUD, "RS Ireland VHS20-F02A EUR 29.21; RS Australia VHS20-F02B-S AUD 70.40"),
    "5 um point-of-use filter, SMC AF20": (
        28.19, 53.20, "Zoro AF20-N01-Z-D $28.19; Motion AF20-02C-2-A-X2141 $53.20"),
    "Air supply sensor S2, 0-10 bar": (
        20.0, 136.72, "low: generic 0.5-4.5 V transducer, ASSUMPTION (no listing read); high: Omega PX119-150GI $136.72"),
    "PRS dispense precision regulator, SMC IR1000": (
        71.06 * GBP, 164.88, "RS UK IR1000 GBP 71.06; Motion IR1000-01BED-A $164.88"),
    "PU tube 6 mm OD x 20 m, 2 spools (air black, vacuum blue; ICD-07 7.2)": (
        2 * 18.78 * GBP, 2 * 18.78 * GBP, "RS UK SMC TU0604 GBP 18.78 per 20 m spool"),
    "Push-in fittings, 6-10 packs of 5 (30-50 fittings)": (
        6 * 9.49, 10 * 9.49, "US listing $9.49 per 5-pack of 6 mm push-to-connect fittings"),
}
UTIL_LO = sum(v[0] for v in UTILITIES.values())
UTIL_HI = sum(v[1] for v in UTILITIES.values())
# part_id -> (category, qty counted per production cell). Spares and program consumables are excluded
# from the per-cell number. Assumptions are stated in cost-rollup.md.
MAP = {
    "LL-01": ("Arm", 1),
    "LL-02": ("Precision station", 2),      # 4 bought = 2 per cell + 2 program spares
    "LL-03": ("Precision station", 1),
    "LL-04": ("Precision station", 1),
    "LL-05": ("Precision station", 1),
    "LL-06": ("Precision station", 1),
    "LL-07": ("Precision station", 1),
    "LL-21": ("Precision station", 2),  # PRS-MFR bridge columns, TBD price (quotes pending)
    "LL-09": ("Precision station", 6),      # assumption: 3 fine stage + 2 coarse XY + 1 nozzle theta; 2 spares
    "LL-13": ("Precision station", 1),
    "LL-10": ("Fine stage", 1),
    "LL-22": ("Electronics", 2),            # EA rev A adapter: MCB-A + MCB-B; 3 spares (MCORE-101)
    "LL-23": ("Arm", 1),                    # B601-DM power discharge module (ARM-INT Q7)
    "LL-IMP-001": ("Arm", 1),              # import costs (GST/HST + duty + broker) for ORD-001, DAP CN→CA; ESTIMATE
    "LL-14": ("Frame + enclosure", 1),
    "LL-15": ("Frame + enclosure", 2),
    "LL-08a": (CONSUMABLES, None),     # 10 bare wafers bought: 9 -> batch 2 substrates, 1 bare for scribe trials (CAD price in USD)
    "LL-08b": (CONSUMABLES, None),     # batch 2 services: oxidation + Cr/Au on 9 of the LL-08a wafers
    "LL-11": (CONSUMABLES, None),
    "LL-12": (CONSUMABLES, None),
    "LL-16": (CONSUMABLES, None),
    "LL-17": (CONSUMABLES, None),
    "LL-18": (CONSUMABLES, None),
    "LL-19": (CONSUMABLES, None),
    "LL-20": (CONSUMABLES, None),
}


def price(row: dict) -> float | None:
    try:
        return float(row["unit_cost_usd"])
    except ValueError:
        return None


def main() -> None:
    rows = list(csv.DictReader(BOM.open()))
    m = allocations.model()
    cell_total, prog_total = m["total"], m["prog_total"]
    cons = sum(price(r) * int(r["qty"]) for r in rows
               if MAP[r["part_id"]][0] == CONSUMABLES and price(r) is not None)
    gap = cell_total - allocations.TARGET
    print("# Cost roll-up (generated by `calcs/rollup.py`; do not edit by hand)\n")
    print(f"**Projected one shipped cell (SYS-022 basis): ${cell_total:,.0f}** vs target $12,000 "
          f"(gap ${gap:,.0f}, {gap / allocations.TARGET:.0%} over) / stretch $9,000. Bottom-up: unit design BOMs + "
          "allocations, per unit in `cost-allocations.md` (`calcs/allocations.py`).\n")
    print(f"Program equipment (not per cell): **${prog_total:,.0f}** · program consumables (master BOM, ordered "
          f"qty): **${cons:,.0f}** · **program total ${cell_total + prog_total + cons:,.0f}**\n")

    print("## Per-category view (derived from the bottom-up model)\n")
    print("| Category | Units | plan.md sec. 9 estimate | Bottom-up one cell | Difference |")
    print("|---|---|---|---|---|")
    for c, keys in allocations.CATEGORY.items():
        lo_hi = SEC9_ORIG.get(c)
        est = f"{lo_hi[0]:,} – {lo_hi[1]:,}" if lo_hi else "none"
        diff = m["categories"][c] - (lo_hi[1] if lo_hi else 0)
        print(f"| {c} | {', '.join(k for k in keys)} | {est} | {m['categories'][c]:,.0f} | "
              f"{diff:+,.0f} vs high end |")
    print(f"| **One cell** | | **{SEC9_LO:,} – {SEC9_HI:,}** | **{cell_total:,.0f}** | "
          f"{cell_total - SEC9_HI:+,.0f} |")
    c = m["categories"]
    print("\n**What the old category estimate missed** (it gave $13,271 – $15,697 on 2026-12-14: plan sec. 9 ranges "
          "for every category except coat + wet + cure and ELC-PWR, which already came from design BOMs). "
          f"(1) Frame + enclosure was $900 – 1,600 for both units; FRM-BAS alone is ${m['byid']['FRM-BAS']['total']:,.0f} "
          "(deck plates, 7.5 m of 4040, 76 bent brackets) and FRM-ENC needs guard-locking door switches and a "
          f"H13 fan filter unit (allocation ${m['byid']['FRM-ENC']['total']:,.0f}). "
          f"(2) Precision station was its priced long-lead items ($3,715, above the $1,600 – 3,200 range); the nine units come to ${c['Precision station']:,.0f}, "
          "with the microscope's illumination and optics hardware, the dock, the scribe tool and the probe, dispense and "
          "nozzle tools that the range never listed. "
          f"(3) Coat + wet + cure carried WET-BNC at $210 – 368; its reference design (CTS-SPN) is $885. "
          f"(4) The arm line was the kit only; the riser, changer, end effector and rack add ${c['Arm'] - 1754:,.0f} "
          f"(MV cost-down lever, ARM-INT Q9: the park cradle cantilevers P10 / P11 from PRS/ATC 1 in 6061 offcuts, -$32; "
          f"`cost-allocations.md` overruns). "
          f"(5) Wafer I/O had no line at all (${c['Wafer I/O']:,.0f}). "
          "(6) Electronics was ELC-PWR plus an allowance; ELC-MCB, ELC-IOB and ELC-TMB are now their own lines. "
          "Program equipment (calibration references, test equipment, tools, PPE, prototype boards, spares) is now "
          "outside the per-cell number; the old roll-up counted the stage micrometer per cell.")

    by_basis: dict[str, float] = {}
    order_total = 0.0
    unpriced = []
    print("\n## Long-lead purchase list (as ordered quantities)\n")
    print("| Part | Name | Qty | Unit $ | Ext $ | Basis | Order |")
    print("|---|---|---|---|---|---|---|")
    for r in rows:
        p, q = price(r), int(r["qty"])
        ext = p * q if p is not None else None
        if ext is None:
            unpriced.append(r["part_id"])
        else:
            order_total += ext
            by_basis[r["price_basis"]] = by_basis.get(r["price_basis"], 0) + ext
        print(f"| {r['part_id']} | {r['name']} | {q} | {p if p is not None else 'TBD'} | "
              f"{f'{ext:,.2f}' if ext is not None else 'TBD'} | {r['price_basis']} | {r['order_id']} |")
    print(f"\nPriced long-lead total (ordered qty): **${order_total:,.2f}**; unpriced: {', '.join(unpriced)} "
          "(each has an allocation in `cost-allocations.md`)")
    print("By basis: " + ", ".join(f"{k} ${v:,.2f}" for k, v in sorted(by_basis.items())))

    print("\n## Utilities allowance A11 (compressor off the cell, ADR-0017)\n")
    print("| Item | Low $ | High $ | Basis |")
    print("|---|---|---|---|")
    for k, (lo, hi, basis) in UTILITIES.items():
        print(f"| {k} | {lo:,.2f} | {hi:,.2f} | {basis} |")
    print(f"| **Total** | **{UTIL_LO:,.2f}** | **{UTIL_HI:,.2f}** | the cell model uses the low end |")

    print("\n## Program totals\n")
    print("| Block | USD | Source |")
    print("|---|---|---|")
    print(f"| One shipped cell (SYS-022) | {cell_total:,.0f} | `cost-allocations.md` |")
    print(f"| Program equipment (calibration references, test equipment, tools, PPE, prototype boards, spares) | "
          f"{prog_total:,.0f} | `cost-allocations.md` program-equipment table |")
    print(f"| Program consumables (wafers + services, styli, epoxy, chemicals) | {cons:,.0f} | master BOM, ordered qty |")
    print(f"| **Program total** | **{cell_total + prog_total + cons:,.0f}** | |")


if __name__ == "__main__":
    main()
