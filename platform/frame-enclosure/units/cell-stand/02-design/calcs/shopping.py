#!/usr/bin/env python3
"""FRM-STD shopping list and bom.csv (MCORE-236). Writes ../shopping_list.md and ../bom.csv.

Prices in CAD before 13 % HST. LISTING = price and stock read from the retailer on 2026-12-15 (Home Depot Canada
product API, store 7158 South Keys, 2056 Bank St, Ottawa; also checked at 7026 Nepean and 7108 Kanata), or from the
seller page; ESTIMATE = not read, basis stated. bom.csv unit_cost_usd at 1.4371 CAD per USD (Bank of Canada
2026-12-11, plan.md decision 25).
"""
from __future__ import annotations

import csv
from pathlib import Path

HERE = Path(__file__).resolve().parent
D = HERE.parent
FX = 1.4371
HD = "https://www.homedepot.ca/product/{}"

# (ref, item, store, sku, unit CAD, qty, basis, link, part letters / use, stock note)
LINES = [
    ("S01", "3/4 in x 4 x 8 ft standard spruce plywood (18.5 mm, square edge)", "Home Depot", "1000401027", 61.48, 4,
     "LISTING", HD.format("1000401027"), "A, B, C, D, E (sheets 1-4)", "South Keys 345, Nepean 72, Kanata 113"),
    ("S02", "2 x 6 x 8 ft SPF premium stud, kiln dried, 2&Btr", "Home Depot", "1000117995", 7.15, 7, "LISTING",
     HD.format("1000117995"), "G, H, J, L, M (6 boards + 1 spare)", "South Keys 569"),
    ("S03", "2 x 4 x 8 ft SPF premium stud, kiln dried, 2&Btr", "Home Depot", "1000112108", 3.98, 4, "LISTING",
     HD.format("1000112108"), "K legs (2 boards), P/Q ballast cleats (1), 1 spare", "South Keys 3121"),
    ("S04", "Paulin 3/8-16 x 6 in carriage bolt, zinc, grade 2", "Home Depot", "1000133540", 2.34, 20, "LISTING",
     HD.format("1000133540"), "beams and rails to legs (12 + 8)", "South Keys 264"),
    ("S05", "Paulin 3/8-16 finished hex nut, zinc, grade 5", "Home Depot", "1000123459", 0.35, 20, "LISTING",
     HD.format("1000123459"), "carriage bolts", "South Keys 357"),
    ("S06", "Paulin 3/8 in plain steel washer, zinc (each)", "Home Depot", "1000131522", 0.26, 20, "LISTING",
     HD.format("1000131522"), "carriage bolts (nut side)", "South Keys 4744"),
    ("S07", "Paulin 3/8 x 3 in hex lag bolt, zinc", "Home Depot", "1000136904", 1.32, 8, "LISTING",
     HD.format("1000136904"), "side aprons J to legs", "South Keys 244"),
    ("S08", "Paulin 5/16 x 2-1/2 in hex lag bolt, zinc", "Home Depot", "1000136531", 0.91, 16, "LISTING",
     HD.format("1000136531"), "casters to sills", "Nepean 182, South Keys 281"),
    ("S09", "Paulin 5/16 in plain steel washer, zinc (each)", "Home Depot", "1000131518", 0.21, 16, "LISTING",
     HD.format("1000131518"), "caster lags", "South Keys 4614"),
    ("S10", "GRK #9 x 2-1/2 in R4 multi-purpose screws, 100 pcs", "Home Depot", "1000739588", 25.18, 2, "LISTING",
     HD.format("1000739588"), "laminations, top A, foot blocks (≈ 122 used)", "South Keys 17"),
    ("S11", "GRK #9 x 1-3/4 in R4 multi-purpose screws, 100 pcs", "Home Depot", "1000739587", 20.58, 1, "LISTING",
     HD.format("1000739587"), "panels C, D, shelf E (58 used)", "South Keys 10"),
    ("S12", "Paulin #8 x 1-1/4 in flat-head square-drive wood screws, zinc, 100 pcs", "Home Depot", "1000141297", 6.95,
     1, "LISTING", HD.format("1000141297"), "top B to A (≈ 30)", "South Keys 39"),
    ("S13", "Simpson Strong-Tie A35Z ZMAX framing angle", "Home Depot", "1000152141", 2.83, 8, "LISTING",
     HD.format("1000152141"), "legs to sills", "South Keys 152"),
    ("S14", "Simpson Strong-Drive SD9112 connector screw #9 x 1-1/2 in, 100 pcs", "Home Depot", "1000670114", 14.88, 1,
     "LISTING", HD.format("1000670114"), "A35Z angles (96)", "South Keys 67"),
    ("S15", "LePage Pro Carpenter's wood glue, interior, 400 ml", "Home Depot", "1000119746", 14.43, 2, "LISTING",
     HD.format("1000119746"), "all glued joints (≈ 2.6 m2)", "South Keys 53"),
    ("S16", "Varathane Professional oil-based polyurethane, satin clear, 946 ml", "Home Depot", "1000111868", 36.62, 2,
     "LISTING", HD.format("1000111868"), "3 coats, all faces of the top, panels, shelf (≈ 6.5 m2)", "Nepean 12"),
    ("S17", "VEVOR levelling casters GD-80F type, set of 4, 63 mm nylon wheel, 90 x 90 plate 70 x 70, 102 mm "
            "(rolling only; their rubber pads stay up)", "vevor.ca (online, ships in Canada)", "GD-80F set (p_010955679946)",
     71.99, 1, "LISTING",
     "https://www.vevor.ca/leveling-caster-c_10475/leveling-casters-gd-80f-4pcs-low-noise-1000kg-2200lbs-footmaster-caster-p_010955679946",
     "4 levelling casters", "online; free shipping assumed, check at checkout"),
    ("S18", "Machined 6061-T6 1400 × 840 × 2 metal top, 12 aluminium inserts, 13 M6 bolt sets, PE lug and bonding film", "Ottawa sheet shop",
     "metal-top.dxf", 443.00, 1, "ESTIMATE", "https://www.metalsupermarkets.com/location/ottawa/",
     "sheet allowance CAD 200 + machining 130 + hardware and film 65 + inserts 12 × 4, no quote", "cut to order"),
    ("S23", "Ganter GN 343.2-60-M16-80-OS levelling foot, steel, no cap (Ø60 base, M16 x 80 stud, 7 kN static, "
            "one hex nut included)", "Elesa Canada B2B store (add to the kit-1 feet order MCORE-194)",
     "GN 343.2-60-M16-80-OS", 35.00, 4, "ESTIMATE", "https://elesa.com/en/elesab2bstoreca",
     "parked support, 4 corners", "basis: J.W. Winco stainless GN 343.6-60-M16 US$41-60 (zoro.com, chipsfind); the "
     "zinc-steel GN 343.2 is cheaper; replace with the Elesa cart price"),
    ("S24", "M16 x 2.0 hex nut, zinc, class 8 (pack of 5 or more)", "Amazon.ca or Fastenal Ottawa", "-", 10.00, 1,
     "ESTIMATE", "https://www.amazon.ca/s?k=M16+hex+nut+zinc", "nut epoxied in each foot block (4)",
     "the foot's own nut is the jam nut"),
    ("S25", "2-part epoxy (J-B Weld or Gorilla), 25-60 ml", "Home Depot", "-", 12.00, 1, "ESTIMATE",
     "https://www.homedepot.ca/en/home/categories/decor/paint/adhesives-and-sealants/glues-and-epoxy.html",
     "fix the M16 nuts in the blocks", ""),
    ("S26", "SAKRETE concrete mix 30 kg bag (ballast, never opened)", "Home Depot", "1000109060", 6.98, 2, "LISTING",
     HD.format("1000109060"), "60 kg ballast on the shelf, front-left, inside lip R and cleats P/Q (calc S2)", "South Keys 268"),
    ("S27", "Heavy-duty contractor garbage bags (wrap the 2 ballast bags so no dust escapes)", "Home Depot", "-", 10.00,
     1, "ESTIMATE", "https://www.homedepot.ca/en/home/categories/cleaning.html",
     "ballast wrap (lip R and cleats P/Q hold the bags in place)", ""),
    ("S19", "1 in spade or Forstner bit (counterbores)", "Home Depot", "-", 8.00, 1, "ESTIMATE",
     "https://www.homedepot.ca/en/home/categories/tools/power-tool-accessories/drill-bits-and-accessories.html",
     "18 counterbores", "skip if owned"),
    ("S20", "3/8 in x 6 in (150 mm) long wood drill bit (ship auger or brad point)", "Home Depot", "-", 15.00, 1,
     "ESTIMATE", "https://www.homedepot.ca/en/home/categories/tools/power-tool-accessories/drill-bits-and-accessories.html",
     "bolt holes through 127 mm", "skip if owned"),
    ("S21", "Wood filler, stainable, ~ 250 ml", "Home Depot", "-", 9.00, 1, "ESTIMATE",
     "https://www.homedepot.ca/en/home/categories/decor/paint/painting-supplies.html", "screw holes in B", ""),
    ("S22", "Sandpaper 120 and 180 grit, foam brush or roller, mineral spirits", "Home Depot", "-", 25.00, 1, "ESTIMATE",
     "https://www.homedepot.ca/en/home/categories/decor/paint.html", "finishing", "skip what you have"),
    # ---- exhaust duct inside the stand (owner Q8, PM decision 2026-12-15; calc S13)
    ("S28", "Imperial 4 in x 30 in galvanized round pipe, 26 ga", "Home Depot", "1000402735", 17.52, 1, "LISTING",
     HD.format("1000402735"), "4 in top run and drop through the top (≈ 0.25 m used)", "South Keys 15, Nepean 21"),
    ("S29", "Imperial 4 in 90° adjustable elbow, 26 ga", "Home Depot", "1000402740", 6.51, 2, "LISTING",
     HD.format("1000402740"), "elbows 1 and 2 (left wing)", "South Keys 66"),
    ("S30", "Imperial 5 in to 4 in galvanized increaser/reducer, no crimp, 30 ga", "Home Depot", "1000107400", 21.44, 1,
     "LISTING", HD.format("1000107400"), "4 -> 5 in increaser under the top", "South Keys 17, Nepean 29"),
    ("S31", "Imperial 5 in 90° adjustable elbow, 26 ga", "Home Depot", "1000402742", 10.98, 1, "LISTING",
     HD.format("1000402742"), "low elbow 3 (drain point)", "South Keys 35"),
    ("S32", "Imperial 5 in x 60 in galvanized round pipe, 30 ga", "Home Depot", "1000107376", 16.96, 1, "LISTING",
     HD.format("1000107376"), "5 in run to panel C (1.14 m used)", "South Keys 37"),
    ("S33", "3M 3340 aluminium foil tape, 2-1/2 in x 50 yd, UL 181A-P and UL 181B-FX listed, -40 to 150 °C, resists "
            "chemicals (Uline S-24297)", "Uline Canada (online, ships to Ottawa from Milton ON)", "S-24297", 64.00, 1,
     "LISTING", "https://www.uline.ca/Product/Detail/S-24297/3M-Foil-Tape/3M-3340-Aluminum-Foil-Tape-2-1-2-x-50-yds",
     "listed sealant on every duct joint and the drain screw (the duct carries solvent vapour, PM 2026-12-15); one "
     "roll (46 m) also covers the owner part", "in stock, 64.00 CAD per roll (uline.ca 2026-12-15)"),
    ("S34", "Paulin #8 x 1/2 in Drill-X hex washer self-drilling screws, zinc, 16 pcs", "Home Depot", "1000116648", 4.48,
     1, "LISTING", HD.format("1000116648"), "3 per duct joint (≈ 12) + drain screw", "South Keys 9"),
    ("S35", "Dahl All Round galvanized strapping, 24 ga, 3/4 in x 25 ft", "Home Depot", "1000115952", 11.21, 1, "LISTING",
     HD.format("1000115952"), "2 duct hangers from the top underside + 1 at the increaser", "South Keys 26"),
    ("S36", "Southwire 10 AWG stranded T90 wire, green, cut by the metre", "Home Depot", "1000157439", 2.28, 3, "LISTING",
     HD.format("1000157439"), "bond the galvanized duct to the cell PE (ICD-07)", "South Keys 293 m"),
    ("S37", "Gardner Bender ring terminals 12-10 AWG, #8-10 stud, 15 pcs", "Home Depot", "1000844127", 7.61, 1,
     "LISTING", HD.format("1000844127"), "bonding wire ends (duct screw, cell PE stud)", "South Keys 6"),
]

# Owner part: the site run from the stand's right panel to the window (PM decision 2026-12-15). Not in the stand cost:
# a site item, listed so the owner can buy it in the same trip. Fan: WET-EXH EXH-FAN (Cloudline PRO S4, 4 in).
SITE = [
    ("W1", "Imperial 5 in x 60 in galvanized round pipe, 30 ga", "Home Depot", "1000107376", 16.96, 2, "LISTING",
     HD.format("1000107376"), "≤ 3 m of rigid 5 in from panel C to the window", "South Keys 37"),
    ("W1a", "alternative to W1: Everbilt 5 in x 8 ft aluminium semi-rigid duct", "Home Depot", "1001803918", 19.98, 1,
     "LISTING", HD.format("1001803918"), "only if a rigid run does not fit; stretch it straight, no sags", "South Keys 17"),
    ("W2", "Imperial 5 in 90° adjustable elbow, 30 ga", "Home Depot", "1000107354", 7.82, 2, "LISTING",
     HD.format("1000107354"), "≤ 2 elbows (up to the window, out through it)", "South Keys 53"),
    ("W3", "Vortex Powerfan 5 in backdraft damper, galvanized, in-line", "Home Depot (online)", "1001690360", 37.00, 1,
     "LISTING", HD.format("1001690360"), "backdraft damper, flap hinge on top, arrow toward the window",
     "online only; not in Ottawa stores 2026-12-15"),
    ("W4", "Window terminal: Everbilt 5 in premium wall exhaust hood with screen and damper, painted galvanized, "
           "mounted in a plywood window insert panel", "Home Depot",
     "1001801625", 42.42, 1, "LISTING", HD.format("1001801625"),
     "window terminal, mounted through a window insert panel (plywood offcut of sheet 3, cut to the sash opening, "
     "sealed with foam tape)", "South Keys 10"),
    ("W5", "Imperial 5 in to 4 in reducer/increaser, 30 ga", "Home Depot", "1000107400", 21.44, 2, "LISTING",
     HD.format("1000107400"), "into and out of the 4 in WET-EXH fan (skip with a 5 in fan)", "South Keys 17"),
    ("W6", "Paulin #8 x 1/2 in Drill-X hex washer self-drilling screws, zinc, 16 pcs (+ the UL 181 tape roll S33)",
     "Home Depot", "1000116648", 4.48, 1, "LISTING", HD.format("1000116648"),
     "3 screws + UL 181 tape on every joint", "South Keys 9"),
]


GROUPS = {"plywood": ("S01",), "lumber": ("S02", "S03"),
          "steel levelling feet + nuts + epoxy": ("S23", "S24", "S25"), "casters": ("S17",),
          "bolts, lags, screws, angles": ("S04", "S05", "S06", "S07", "S08", "S09", "S10", "S11", "S12", "S13", "S14"),
          "finish (glue, polyurethane, filler, sandpaper)": ("S15", "S16", "S21", "S22"),
          "metal top": ("S18",), "drill bits": ("S19", "S20"), "ballast + wrap": ("S26", "S27"),
          "exhaust duct (stand part)": tuple(f"S{i}" for i in range(28, 38))}


def groups():
    out = {}
    for name, refs in GROUPS.items():
        out[name] = sum(l[4] * l[5] for l in LINES if l[0] in refs)
    assert abs(sum(out.values()) - sum(l[4] * l[5] for l in LINES)) < 0.01
    return out


def main():
    total = sum(l[4] * l[5] for l in LINES)
    listing = sum(l[4] * l[5] for l in LINES if l[6] == "LISTING")
    hst = total * 0.13
    md = ["# FRM-STD cell stand · shopping list", "",
          "Generated by `calcs/shopping.py` (do not edit by hand). Plane: "
          "[MCORE-236](https://plane.raybello.com/voltpak/browse/MCORE-236/) (FRM-STD). Prices in **CAD before 13 % HST**, "
          "read 2026-12-15. LISTING = price and stock read from the retailer (Home Depot Canada product data for store "
          "7158 South Keys, 2056 Bank St, Ottawa; most lines also stocked at 7026 Nepean, 1900 Baseline Rd); ESTIMATE = "
          "not read. **Do not buy until the owner approves the design (03-review).**", "",
          "| Ref | Item | Store | SKU | Unit CAD | Qty | Ext CAD | Basis | For | Stock 2026-12-15 |",
          "|---|---|---|---|---|---|---|---|---|---|"]
    for ref, item, store, sku, u, q, basis, link, use, stock in LINES:
        md.append(f"| {ref} | [{item}]({link}) | {store} | {sku} | {u:.2f} | {q} | {u * q:.2f} | {basis} | {use} | "
                  f"{stock} |")
    md += ["", f"* **Total {total:.2f} CAD** before tax ({listing:.2f} LISTING, {total - listing:.2f} ESTIMATE); "
               f"HST 13 % {hst:.2f}; **{total + hst:.2f} CAD with tax**. Tools the owner already has are not counted.",
           "* **What drives the cost:** " + ", ".join(f"{k} {v:.0f} CAD ({v / total * 100:.0f} %)" for k, v in
                                                          sorted(groups().items(), key=lambda kv: -kv[1])) + ".",
           "* Duct sealant: only the UL 181 listed tape S33 (Uline Canada, online, 1-2 days to Ottawa) or a UL 181 "
           "listed duct mastic; no unlisted foil tape, because the duct carries solvent vapour.",
           "* One trip to Home Depot South Keys covers S01-S16 and S19-S22; S17 is ordered online from vevor.ca "
           "(order first: it is the longest lead, typically 3-7 days); S18 by local sheet shop, quote pending.",
           "* **Exhaust duct (owner Q8):** S28-S37 are the stand part (4 in over the wing, 5 in from under the top to the "
           "right panel C; calc S13). The site run from the panel to the window is the **owner part** below.",
           "* In-store cutting: ask for the panel-saw cuts marked S on the sheet diagrams (`img/cut_sheet_1..4.png`) so "
           "the plywood fits in a car; ask for clean cuts, ±3 mm is fine, all final cuts are made at home.",
           "* Alternatives (same stores): RONA / Lowe's and Home Hardware stock the same SPF and 3/4 in spruce plywood; "
           "Canadian Tire and Princess Auto carry carriage bolts and lags. Plain locking casters (e.g. Everbilt 4 in "
           "1001030488, 136 kg) are NOT a substitute (calc S10).", ""]
    site_tot = sum(l[4] * l[5] for l in SITE if l[0] != "W1a")
    md += ["## Owner part: site exhaust run, stand panel C to the window (not in the stand cost)", "",
           "PM decision 2026-12-15 (calc S13): **5 in rigid galvanized** (or semi-rigid aluminium, W1a), sealed joints, "
           "**at most 2 elbows and 3 m**, a **backdraft damper** and a **window terminal**; it rises toward the window "
           "so condensate runs back to the drain screw in the stand. The WET-EXH fan sits in this run (4 in, with W5). "
           "Worst case (dirty filter, full speed, 2 elbows, 3 m, damper, terminal) the fan leaves 25.8 Pa more suction "
           "than WET-EXH needs at 148 m³/h. The WET-EXH airflow switch stops chemistry if the flow is low, so a poor run "
           "fails safe, but the run must meet this spec.", "",
           "| Ref | Item | Store | SKU | Unit CAD | Qty | Ext CAD | Basis | For | Stock 2026-12-15 |",
           "|---|---|---|---|---|---|---|---|---|---|"]
    for ref, item, store, sku, u, q, basis, link, use, stock in SITE:
        md.append(f"| {ref} | [{item}]({link}) | {store} | {sku} | {u:.2f} | {q} | {u * q:.2f} | {basis} | {use} | "
                  f"{stock} |")
    md += ["", f"* Owner part total (W1-W6, rigid) **{site_tot:.2f} CAD** before tax, {site_tot * 1.13:.2f} with HST. "
               "No window insert for a 4-5 in duct is sold at Home Depot Canada; the insert panel is cut from an offcut.",
           ""]
    (D / "shopping_list.md").write_text("\n".join(md))
    cols = ["part_id", "name", "qty", "fab_route", "material", "size_x_mm", "size_y_mm", "size_z_mm", "supplier",
            "part_number", "unit_cost_usd", "lead_time_days", "notes"]
    sizes = {"S18": (1400,840,2), "S01": (2438, 1219, 18.5), "S02": (2438, 140, 38), "S03": (2438, 89, 38)}
    mats = {"S18": "6061-T6", "S01": "spruce plywood (CSA O151)", "S02": "SPF No.2&Btr KD", "S03": "SPF No.2&Btr KD"}
    with open(D / "bom.csv", "w", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(cols)
        for ref, item, store, sku, u, q, basis, link, use, stock in LINES:
            sx, sy, sz = sizes.get(ref, ("", "", ""))
            lead = 5 if ref == "S17" else (3 if ref == "S18" else 0)
            w.writerow([f"FRM-STD-{ref}", item, q, "cots", mats.get(ref, "steel / consumable"), sx, sy, sz, store, sku,
                        f"{u / FX:.2f}", lead, f"CAD {u:.2f} {basis} 2026-12-15; {use}; owner cuts the wood parts "
                        "(cut list in build-guide.md)"])
    print(f"total {total:.2f} CAD + HST {hst:.2f} = {total + hst:.2f}; USD {total / FX:.2f}")
    return total


if __name__ == "__main__":
    main()
