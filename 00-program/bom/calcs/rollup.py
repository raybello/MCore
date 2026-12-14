#!/usr/bin/env python3
"""PGM-BOM cost roll-up. Reads ../master-bom.csv and prints the tables used in ../cost-rollup.md.

Run: python3 00-program/bom/calcs/rollup.py
Category ranges are plan.md section 9 (estimate). SYS-022 = one cell, excl. labour and consumables (plan.md 4, 9).
"""
from __future__ import annotations

import csv
from pathlib import Path

BOM = Path(__file__).resolve().parent.parent / "master-bom.csv"

# plan.md section 9 categories: (low, high) USD
SEC9 = {
    "Arm": (1500, 2500),
    "Precision station": (1600, 3200),
    "Fine stage": (250, 400),
    "Coat + wet + cure": (900, 1600),
    "Feeders + up-camera": (350, 700),
    "Frame + enclosure": (900, 1600),
    "Electronics": (1000, 1800),
    "Utilities": (300, 600),
    "Consumables (MVP program)": (1200, 2500),
}
CONSUMABLES = "Consumables (MVP program)"
# Categories whose whole content is one priced long-lead line: projected = that price (no sec. 9 range).
FULLY_COVERED = {"Arm"}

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
    "LL-09": ("Precision station", 6),      # assumption: 3 fine stage + 2 coarse XY + 1 nozzle theta; 2 spares
    "LL-13": ("Precision station", 1),
    "LL-10": ("Fine stage", 1),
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
    by_basis: dict[str, float] = {}
    order_total = 0.0
    unpriced = []
    print("## Long-lead purchase list (as ordered quantities)\n")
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
    print(f"\nPriced long-lead total (ordered qty): **${order_total:,.2f}**; unpriced: {', '.join(unpriced)}")
    print("By basis: " + ", ".join(f"{k} ${v:,.2f}" for k, v in sorted(by_basis.items())))

    cell: dict[str, float] = {c: 0.0 for c in SEC9}
    for r in rows:
        cat, per_cell = MAP[r["part_id"]]
        p = price(r)
        if p is None:
            continue
        cell[cat] += p * (per_cell if per_cell is not None else int(r["qty"]))

    print("\n## Per-category comparison with plan.md section 9\n")
    print("| Category | Sec. 9 low | Sec. 9 high | Priced LL in category | Projected low | Projected high |")
    print("|---|---|---|---|---|---|")
    plo = phi = 0.0
    clo = chi = 0.0
    for c, (lo, hi) in SEC9.items():
        s = cell[c]
        a, b = (s, s) if c in FULLY_COVERED else (max(lo, s), max(hi, s))
        print(f"| {c} | {lo:,} | {hi:,} | {s:,.2f} | {a:,.2f} | {b:,.2f} |")
        if c == CONSUMABLES:
            clo, chi = a, b
        else:
            plo += a
            phi += b
    print(f"\nProjected one-cell BOM excl. consumables (SYS-022 basis): **${plo:,.0f} – ${phi:,.0f}** "
          f"vs target $12,000 / stretch $9,000")
    print(f"Projected program consumables: **${clo:,.0f} – ${chi:,.0f}** vs sec. 9 $1,200 – $2,500")
    print(f"Projected total incl. consumables: **${plo + clo:,.0f} – ${phi + chi:,.0f}** vs sec. 9 $8,000 – $14,900")


if __name__ == "__main__":
    main()
