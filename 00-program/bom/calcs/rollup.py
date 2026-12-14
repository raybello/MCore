#!/usr/bin/env python3
"""PGM-BOM cost roll-up. Reads ../master-bom.csv and prints the tables used in ../cost-rollup.md.

Run: python3 00-program/bom/calcs/rollup.py
Category ranges are plan.md section 9 (estimate). SYS-022 = one cell, excl. labour and consumables (plan.md 4, 9).
"""
from __future__ import annotations

import csv
import re
from pathlib import Path

BOM = Path(__file__).resolve().parent.parent / "master-bom.csv"
REPO = Path(__file__).resolve().parents[3]

# plan.md section 9 categories: (low, high) USD
SEC9 = {
    "Arm": (1500, 2500),
    "Precision station": (1600, 3200),
    "Fine stage": (250, 400),
    "Coat + wet + cure": (840, 1470),       # one hotplate since ADR-0021 (H6: $60-130 less; was 900-1600). The
    # wet extraction fan is site-supplied (ADR-0022): not in the product cell; the $89.99 prototype fan is a program cost.
    "Feeders + up-camera": (350, 700),
    "Frame + enclosure": (900, 1600),
    "Electronics": None,  # set below: ELC-PWR design + the rest (was (1000, 1800); owner decision Q1, MCORE-48)
    "Utilities": None,  # set from UTILITIES below (allowances.md A11); was (300, 600) with the compressor
    "Consumables (MVP program)": (1200, 2500),
}
CONSUMABLES = "Consumables (MVP program)"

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
SEC9["Utilities"] = (round(UTIL_LO), round(UTIL_HI))
# Electronics (owner decision Q1 on the ELC-PWR design review, PR #54, MCORE-48, 2026-12-14): the ELC-PWR design
# estimate replaces its share of the old $1,000-1,800 range. ELC-PWR is read from its calc M; the rest of the line is an
# allowance (ALLOWANCE, UNVERIFIED: no listings read for these rows here).
PWR_OUT = BOM.parents[2] / "platform/electronics/units/power-safety/02-design/calcs/pwr_calcs_output.txt"
_m = re.search(r"ELC-PWR total \(ESTIMATE\)\s+([\d.]+) USD", PWR_OUT.read_text())
if not _m:
    raise SystemExit(f"rollup: ELC-PWR total not found in {PWR_OUT}; update the parser")
ELC_PWR_USD = float(_m.group(1))
ELECTRONICS_REST = {
    "Cell PC, N100-class mini PC (12 V input)": (150.0, 250.0),
    "ELC-IOB + ELC-TMB PCBs x 2 builds (JLCPCB PCBA)": (200.0, 500.0),
    "Powered USB3 hubs": (40.0, 80.0),
    "Cell cabling, connectors, ducts outside the power enclosure": (100.0, 200.0),
}
EL_LO = ELC_PWR_USD + sum(v[0] for v in ELECTRONICS_REST.values())
EL_HI = ELC_PWR_USD + sum(v[1] for v in ELECTRONICS_REST.values())
SEC9["Electronics"] = (round(EL_LO), round(EL_HI))
# Categories whose whole content is one priced long-lead line: projected = that price (no sec. 9 range).
FULLY_COVERED = {"Arm"}

# Categories whose units have passed their design gate: projected = the priced lines of the units' 02-design/bom.csv
# (qty x unit_cost_usd, ALLOWANCE/ESTIMATE/LISTING as stated per line; lines named "PROTOTYPE ONLY" are program
# costs, not cell costs) + an allowance for the units not designed yet. Milled/printed parts are owner shop time
# (no unit cost in the unit BOMs); their stock is a priced line where the unit lists one.
DESIGNED = {
    "Coat + wet + cure": {
        "units": {"CTS-SPN": "stations/coat-station/units/spin-coater/02-design/bom.csv",
                  "WET-EXH": "stations/wet-station/units/extraction-containment/02-design/bom.csv",
                  "CUR-HOT": "stations/cure-station/units/cure-hotplate/02-design/bom.csv"},
        # WET-BNC (spin-etch processor) has no design yet: ASSUMPTION one quarter of the sec. 9 range (4 units)
        "allowance": ("WET-BNC (not designed; 1/4 of sec. 9 840-1470, ASSUMPTION)", 210.0, 367.5),
    },
}


def unit_bom_total(path: str) -> float:
    total = 0.0
    for r in csv.DictReader((REPO / path).open()):
        if r["name"].strip().upper().startswith("PROTOTYPE ONLY"):
            continue
        try:
            total += float(r["unit_cost_usd"]) * float(r["qty"])
        except ValueError:
            pass
    return total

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

    print("\n## Utilities allowance A11 (compressor off the cell, ADR-0017)\n")
    print("| Item | Low $ | High $ | Basis |")
    print("|---|---|---|---|")
    for k, (lo, hi, basis) in UTILITIES.items():
        print(f"| {k} | {lo:,.2f} | {hi:,.2f} | {basis} |")
    print(f"| **Total** | **{UTIL_LO:,.2f}** | **{UTIL_HI:,.2f}** | was $300 - $600 incl. the compressor (plan.md sec. 9 v1.2) |")

    cell: dict[str, float] = {c: 0.0 for c in SEC9}
    for r in rows:
        cat, per_cell = MAP[r["part_id"]]
        p = price(r)
        if p is None:
            continue
        cell[cat] += p * (per_cell if per_cell is not None else int(r["qty"]))

    designed_proj: dict[str, tuple[float, float]] = {}
    for c, d in DESIGNED.items():
        print(f"\n## {c}: unit design BOMs (priced lines)\n")
        print("| Unit | BOM | Priced total $ |")
        print("|---|---|---|")
        tot = 0.0
        for u, path in d["units"].items():
            t = unit_bom_total(path)
            tot += t
            print(f"| {u} | `{path}` | {t:,.2f} |")
        name, alo, ahi = d["allowance"]
        print(f"| {name} | allowance | {alo:,.2f} – {ahi:,.2f} |")
        print(f"| **Total** | | **{tot + alo:,.2f} – {tot + ahi:,.2f}** |")
        designed_proj[c] = (tot + alo, tot + ahi)
    print("\n## Electronics (ELC-PWR design + allowance; owner decision Q1, MCORE-48)\n")
    print("| Item | Low $ | High $ | Basis |")
    print("|---|---|---|---|")
    print(f"| ELC-PWR power and safety chain (design estimate) | {ELC_PWR_USD:,.2f} | {ELC_PWR_USD:,.2f} | "
          f"ELC-PWR 02-design calcs M (bom.csv); first item of the MV cost-down study |")
    for k, (lo, hi) in ELECTRONICS_REST.items():
        print(f"| {k} | {lo:,.2f} | {hi:,.2f} | ALLOWANCE, UNVERIFIED |")
    print(f"| **Total** | **{EL_LO:,.2f}** | **{EL_HI:,.2f}** | was $1,000 - $1,800 (plan.md sec. 9 v1.2) |")

    print("\n## Per-category comparison with plan.md section 9\n")
    print("| Category | Sec. 9 low | Sec. 9 high | Priced LL in category | Projected low | Projected high |")
    print("|---|---|---|---|---|---|")
    plo = phi = 0.0
    clo = chi = 0.0
    for c, (lo, hi) in SEC9.items():
        s = cell[c]
        a, b = (s, s) if c in FULLY_COVERED else (max(lo, s), max(hi, s))
        if c in designed_proj:
            a, b = designed_proj[c]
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
