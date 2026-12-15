#!/usr/bin/env python3
"""Frame and enclosure, Canada sourcing list and assembly kit 1 / kit 2 buy lists (FRM-BAS MCORE-46, FRM-ENC MCORE-47).

    python3 00-program/bom/calcs/frame_enclosure_canada.py      -> writes 00-program/bom/frame-enclosure-canada.md

Every price is CAD and carries its basis:
  LISTING   read from the seller's page or a search-result snippet of it on DATE (link given); still check at checkout.
  ESTIMATE  no listing read; the basis is stated (repo estimate converted at RATE, or a reasoned guess). Replace it with
            the cart/quote price when the owner orders (owner-action items in Plane).
Exchange rate: RATE CAD per USD = 1.40 (Finder, 2026-11-05: 1.4020; exchange-rates.org peak 1.4247 on 2026-10-02;
https://www.finder.com/ca/international-money-transfers/currency-exchange-rates/usd-cad-exchange-rate). Prices exclude
13 % Ontario HST (charged on local buys and collected on imports; SendCutSend collects duties and taxes at checkout,
https://sendcutsend.com/canada/). Stdlib only.
"""
from __future__ import annotations

from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "frame-enclosure-canada.md"
DATE = "2026-12-14"
RATE = 1.40
HST = 0.13
USD = lambda x: round(x * RATE, 2)  # noqa: E731

# ------------------------------------------------------------------------------------------------ orders
# order id: (store, where, shipping/lead, why this store)
ORDERS = {
    "K1-SCS": ("SendCutSend", "online (Reno NV / Paso Robles CA), ships to Ottawa",
               "Priority International 'as low as' US$19, 2-4 d transit after 2-6 d production; duties and taxes "
               "collected at checkout (https://sendcutsend.com/canada/, https://sendcutsend.com/shipping/)",
               "only route for the laser-cut deck (R02) and the bent P07 brackets; the PC door panels and HDPE seal "
               "frame ride in the same box"),
    "K1-EXT": ("3D Printing Canada (4040) + Spool3D (2020)", "online, Ontario; ships in Canada",
               "3DPC: shipping at checkout (ESTIMATE CA$30, 2-4 d); Spool3D: free over CA$140 before tax",
               "Canadian stock, no customs; owner cuts the 1 m bars to the cut list (one stop block per length)"),
    "K1-AMZ": ("Amazon.ca + Bearings Canada", "online, ships in Canada (Prime 1-3 d for most lines)",
               "free over CA$35 (Amazon); Bearings Canada at checkout (ESTIMATE CA$15)",
               "metric A2 fasteners, slot-8 / slot-6 T-nuts and 2020 hardware in 50-100 packs; the Ottawa big-box "
               "stores sell metric stainless only in 2-4 piece packs"),
    "K1-OTT": ("Ottawa local run: Home Depot, Canadian Tire, Metal Supermarkets Ottawa, Laird Plastics Ottawa",
               "Ottawa (pickup)", "same day / next day (Laird cut-to-size: quote, typically a few days)",
               "bulky sheet and tube that ships badly (Home Depot reviews: 4 x 8 multiwall freight arrived bent)"),
    "K1-FEET": ("Elesa Canada (Ganter GN 343.2) or JW Winco", "online, Mississauga ON / US",
                "ESTIMATE CA$20 shipping, 3-10 d", "the only DR-09 (M6) foot with a published static load found"),
    "K2-PILZ": ("Pilz (eshop) or Wolf Automation", "online", "ESTIMATE 5-10 d", "safety parts: exact part numbers, "
                "no substitution"),
    "K2-DK": ("DigiKey.ca", "online, ships in Canada duty-paid", "free over CA$100 (ESTIMATE), 1-3 d",
              "fans, Δp sensor, sensor breakouts"),
    "K2-MISC": ("SendCutSend (2nd order) + Amazon.ca + filter vendor", "online", "see each line", "kit 2 sheet parts and consumables"),
}

# ------------------------------------------------------------------------------------------------ lines
# (kit, order, ref, item, qty, unit CAD, basis, source / link, local option, online option, substitution + impact)
L = [
    # ---- SendCutSend
    ("1", "K1-SCS", "FRM-BAS-P01/P02", "Deck plates rev B 500 x 850 x 6.35, 6061-T6, cut only (Ø5.0 grid)", 2,
     USD(300), "ESTIMATE", "cost-allocations.md: US$300 each ASSUMPTION until the ORD-017 quote",
     "none (no Ottawa laser shop quoted; Metal Supermarkets sells plate but does not hole-cut 1 000 positions)",
     "SendCutSend (recommended)", "none: R02 names SendCutSend; tapped variant only if it adds < ~US$250 (D1)"),
    ("1", "K1-SCS", "FRM-BAS-P03/P04", "Arm pedestal (6061 0.25 in) + 4 foot brackets (5052 0.190 in, bent, tapped)",
     1, USD(45), "ESTIMATE", "cost-allocations.md: P03-P05 US$50 (P05 moved to the Carvera)", "-", "SendCutSend",
     "none"),
    ("1", "K1-SCS", "FRM-BAS-P07", "Corner / hold-down bracket, 5052 0.125 in, bent", 76, USD(4.0), "ESTIMATE",
     "cost-allocations.md: US$4 each ASSUMPTION", "cast 4040 corner brackets (Amazon.ca, ~50 g)", "SendCutSend",
     "cast brackets would add ~2.0 kg and break FRM-BAS-R12 (32.2 + 2.0 > 34 kg, BAS-2): keep P07"),
    ("1", "K1-SCS", "FRM-ENC-P01..P05", "Solid PC 0.177 in: 2 front doors 767 x 472, wet door, wet lower, back lower",
     1, USD(142), "ESTIMATE", "FRM-ENC bom.csv P01-P05 US$142 (SendCutSend estimate)",
     "Laird Plastics Ottawa cut-to-size 3/16 in (4.76 mm) PC, quote (https://lairdplastics.com/ottawa/)",
     "SendCutSend (recommended: holes and cut-outs cut, same box)",
     "3/16 in from Laird is allowed: >= 4 mm (R01), thicker for R12, +6 % mass on 1.2 m2 (+0.08 kg)"),
    ("1", "K1-SCS", "FRM-ENC-P06", "Wet sealing frame HDPE 3/8 in with the collar aperture", 1, USD(32), "ESTIMATE",
     "FRM-ENC bom.csv P06 US$32", "Laird Plastics Ottawa HDPE sheet + jigsaw", "SendCutSend", "none"),
    ("1", "K1-SCS", "ship", "SendCutSend Priority International to Ottawa", 1, USD(19), "LISTING",
     "https://sendcutsend.com/canada/ ('as low as $19', read via search " + DATE + ")", "-", "-", "-"),
    # ---- extrusion
    ("1", "K1-EXT", "FRM-BAS-C01..C04", "4040 T-slot, slot 8, 1.0 m bar (cut: 2 x 1000, 6 x 770, 2 x 210, 4 x 110)",
     8, 44.07, "LISTING", "3D Printing Canada 4040 T-slot 1 m, 8 mm slot, 15 mm web: CA$41.83-44.07 sale, CA$59.95 "
     "regular (https://3dprintingcanada.com/products/4040-tslot-extrusion-1m, RobotShop CA mirror, " + DATE + ")",
     "none in Ottawa big-box stores (not stocked; Metal Supermarkets: raw shapes only, call to confirm)",
     "Misumi USA HFS8-4040 cut ±0.2 mm via its Canadian Customer Care program (FedEx prepaid, "
     "https://us.misumi-ec.com/service/promotion/canada/), price not read: ESTIMATE US$40/m = CA$56/m",
     "any 4040 slot-8 profile with Ix >= 6.9 cm4 and a centre bore >= Ø6.2 (M6 foot stud): R10 with the as-built PRS "
     "pucks needs 6.9 cm4 (04-build calcs/prs_recheck.md worst 0.231 mm at 9.0 cm4 scaled to 0.30); confirm on the "
     "seller's drawing"),
    ("1", "K1-EXT", "FRM-ENC-C01", "2020 slot-6 profile, 1.0 m bar (cut list 16.4 m: 4 x 980, 6 x 790, 8 x 750.8, "
     "2 x 305, 2 x 256, 1 x 600)", 21, 16.00, "LISTING",
     "Spool3D 2020 'Misumi clone' CA$15.00-16.00 per bar, 1000 mm option (https://spool3d.ca/2020-aluminum-extrusion-misumi-clone/, " + DATE + ")",
     "3D Printing Canada 2020 V-slot 1 m CA$20.95 (pickup/ship)",
     "Misumi HFS5-2020 cut to length, FRM-ENC bom ESTIMATE US$5/m incl. cutting (no listing read)",
     "any slot-6 2020 (B-type, Misumi clone or V-slot): the M5 cage bolt head (dk 9.5) and M5 hammer nuts fit all of "
     "them; 0.5 kg/m (FRM-ENC A9)"),
    ("1", "K1-EXT", "ship", "3D Printing Canada shipping (Spool3D free over CA$140)", 1, 30.00, "ESTIMATE",
     "shipping 'calculated at checkout', not read", "-", "-", "-"),
    # ---- Amazon.ca / Bearings Canada
    ("1", "K1-AMZ", "FRM-BAS-C06", "M6 T-nut for slot 8 (drop-in/hammer), zinc: 80 joint + 36 hold-down + 4 pedestal + "
     "8 foot bracket = 128", 2, 22.00, "ESTIMATE", "100-pack; per-piece LISTING basis US$1.07-1.34 (80/20 13119, "
     "Steiner/Global Industrial) is the branded upper bound", "-", "Amazon.ca 100-pack",
     "slot 8 only (not 10 mm '40 series' nuts: 3D Printing Canada's M6 pack is for 10 mm slots)"),
    ("1", "K1-AMZ", "FRM-ENC-C04", "M5 T-nut for slot 8 (perimeter band, 38) ", 1, 15.00, "ESTIMATE", "50-pack",
     "-", "Amazon.ca", "M5 instead of M6 (deviation BD-03, build-log): DR-09 allows M2-M6"),
    ("1", "K1-AMZ", "FRM-ENC-C03", "2020 inside corner bracket sets (bracket + 2 M5 hammer nuts + 2 M5 screws)", 60,
     0.85, "ESTIMATE", "20-pack ~CA$17", "-", "Amazon.ca", "any slot-6 2020 bracket"),
    ("1", "K1-AMZ", "FRM-BAS-C07", "M6 x 12 SHCS A2-70 ISO 4762 (124)", 2, 14.00, "ESTIMATE",
     "100-pack; US LISTING basis Mutual Screw 18-8 M6x12 US$3.96/100, Zoro US$30.49/100", "Home Depot/Home Hardware "
     "Paulin metric stainless 2-4 packs (~CA$1 each, ESTIMATE)", "Amazon.ca 100-pack or Würth Canada "
     "(https://shop.wurth.ca, A2 M6x12 listed, pack price not read)",
     "metric A2 only (DR-09); never imperial 1/4-20 for these joints"),
    ("1", "K1-AMZ", "FRM-BAS-C08", "M6 x 8 SHCS A2 (36 hold-downs, from below; M6 x 10 would protrude 0.5 mm, C6)",
     1, 10.00, "ESTIMATE", "50-pack", "-", "Amazon.ca", "length is critical: 8 mm"),
    ("1", "K1-AMZ", "FRM-BAS-C10/C11/C16", "M6 x 20 SHCS A2 (4), M6 washers A2 (10), M6 jam nuts A2 (4)", 1, 12.00,
     "ESTIMATE", "small packs", "Home Depot Paulin packs", "Amazon.ca", "-"),
    ("1", "K1-AMZ", "FRM-ENC-C04", "M5 x 30 ISO 7380 button head A2 (38 band bolts)", 1, 14.00, "ESTIMATE",
     "50-pack", "-", "Amazon.ca", "BD-03: M5 head dk 9.5 fits every slot-6 channel (M6 dk 10.5 was UNVERIFIED, P8)"),
    ("1", "K1-AMZ", "FRM-ENC-C02", "M4 rivnuts (steel, for 0.065 in wall) + M4 x 10 button A2, door frames, hinges, "
     "gussets (~40)", 1, 18.00, "ESTIMATE", "rivnut kit", "-", "Amazon.ca", "-"),
    ("1", "K1-AMZ", "FRM-ENC-C09", "2020 profile hinge, zinc alloy, M5 (4 front + 2 wet door)", 6, 9.50, "LISTING",
     "Bearings Canada 2020 hinge CA$9.50 (https://bearingscanada.com/products/2020-aluminum-profile-accessory-zinc-al-0559, "
     + DATE + ")", "-", "Bearings Canada", "any 2020 hinge rated for the 2 kg door (14 N per hinge, calc E)"),
    ("1", "K1-AMZ", "FRM-ENC-C09", "Magnetic door catch (3)", 3, 4.00, "ESTIMATE", "-",
     "Home Depot / Canadian Tire cabinet catches", "Amazon.ca", "-"),
    ("1", "K1-AMZ", "FRM-BAS-C14", "Stainless shim stock 0.05 / 0.1 / 0.25 mm", 1, 25.00, "ESTIMATE", "-",
     "Princess Auto shim stock (imperial 0.002/0.004/0.010 in is fine: R03 is set by measurement)", "Amazon.ca",
     "imperial shim thicknesses allowed"),
    ("1", "K1-AMZ", "FRM-ENC-P10 / FRM-BAS-P06", "PETG 1 kg (panel clips, handles) + TPU 1 kg (pass-through "
     "grommets), AD5M", 2, 32.00, "ESTIMATE", "filament spools", "Canada Computers / Best Buy Ottawa",
     "Amazon.ca", "-"),
    # ---- Ottawa local
    ("1", "K1-OTT", "FRM-ENC-C17", "Aluminium foil tape Nashua 322, 1.89 in x 50.3 yd (deck underside rows + seam)", 1,
     15.98, "LISTING", "Home Depot Canada 1000179073 (https://homedepot.ca/product/nashua-tape-1-89-in-x-50-3-yd-322-multi-purpose-hvac-foil-tape/1000179073, " + DATE + ")",
     "Home Depot (recommended)", "3M 425 2 in x 60 yd CA$113.39 (Cobalt Industrial)", "Nashua 322 for 3M 425: same "
     "function (closes Ø5 holes, pierced by station bolts); 46 m covers the ~30 m needed"),
    ("1", "K1-OTT", "FRM-ENC-C06", "EPDM foam tape Frost King 1/8 in x 17 ft (band gasket, door and panel seals)", 5,
     15.99, "LISTING", "Canadian Tire 0640975P (https://canadiantire.ca/en/pdp/frost-king-epdm-rubber-weatherstripping-k-shape-foam-seal-tape-1-8-in-x-17-ft-white-0640975p.html, " + DATE + ")",
     "Canadian Tire (recommended)", "Würth EPDM cellular tape 30 x 3 mm (price not read)",
     "3.2 mm for the 3 mm compressed band strip: same leakage budget (calc A3); reviews say weak adhesive: clean with IPA"),
    ("1", "K1-OTT", "FRM-ENC-C02", "Aluminium square tube 3/4 x 0.065 in 6063, 2 x 8 ft (door frames, 4.65 m)", 2,
     40.00, "ESTIMATE", "Metal Supermarkets lists 0.750 x 0.065 6063 (price on request); MetalsRUs CA$10.58/ft T6 "
     "LISTING is the upper bound (https://metalsrus.ca/products/aluminum-square-tube-3-4-x-065-6063-t6)",
     "Metal Supermarkets Ottawa (recommended, cut to length on request)", "MetalsRUs (business accounts)",
     "19.05 x 1.65 mm for 20 x 1.5: bending stiffness -8 %, mass +3 % (+0.03 kg); rivnuts M4 as designed"),
    ("1", "K1-OTT", "FRM-ENC-C05", "Two-wall PC 6 mm, clear, UV, 4 x 8 ft (walls, roof, skirt 3.0 m2), with a UL 94 "
     "document at 6 mm (Q7)", 2, 130.00, "ESTIMATE", "Laird quote not read; basis: Home Depot US Lexan Thermoclear "
     "6 mm 4 x 8 US$95.98 LISTING (https://www.homedepot.com/p/205202473) = CA$134; Plant A Greenhouses CA$70 + "
     "CA$250-450 freight (https://plantagreenhouses.ca/products/twin-wall-clear-6mm-polycarbonate-sheets)",
     "Laird Plastics Ottawa (recommended: SABIC/Palram dealer, cut to size, can supply the UL 94 card) or Home Depot "
     "Ottawa Lexan Thermoclear 6 mm (homedepot.ca 1001706829, price not read)", "Plant A Greenhouses (freight)",
     "SAFETY-RELATED (R13, F-03): buy only with a UL 94 rating at 6 mm in writing (SABIC brochure claims UL 94 "
     "without a class; Palram Sunlite lists ASTM D-635 CC-1 only for Sunlite FR). No document: PM fallback Q7 "
     "(solid PC roof or FR-core ACM)"),
    ("1", "K1-OTT", "FRM-ENC-C06", "Flute sealing: PC U-profile 6 mm + vent tape (twin-wall edges)", 1, 40.00,
     "ESTIMATE", "-", "Laird Plastics / Home Depot (Lexan/Suntuf U-channel)", "-", "-"),
    ("1", "K1-FEET", "FRM-BAS-C13", "Levelling foot Ganter GN 343.2-25-M6-63-KR (steel, M6 stud 63, Ø25 base, "
     "rubber pad)", 4, 25.00, "ESTIMATE",
     "Ganter GN 343.2 datasheet row 25-M6: static load 7.5 kN (https://reiman.pt/pub/media/technical_data/GANTER/datasheets/GN%20343.2.pdf); "
     "US analogue GN 343.6-25-M6-40-KRE on Zoro; Elesa Canada B2B store (https://elesa.com/en/elesab2bstoreca)",
     "none rated (Bearings Canada M6 furniture levelers: no load rating; Grizzly G7158 M6: 50 kg)",
     "Elesa Canada (Elesa+Ganter) or JW Winco",
     "replaces Elesa LS.A-40-8.5-AS: Elesa makes the 40/8.5 series only in M8/M10/M12 (LS.A datasheet), which DR-09 "
     "(M2-M6) excludes. 7.5 kN = 765 kg >= 150 kg (R04), factor 14.4 on the worst foot 53.2 kg (C9); Ø25 pad: "
     "1.06 MPa on the bench; nominal pad-to-bracket 25 mm kept by setting the stud"),
    ("1", "K1-FEET", "ship", "Feet shipping", 1, 20.00, "ESTIMATE", "-", "-", "-", "-"),
    # ---------------------------------------------------------------- kit 2 (FFU, safety, sensors, film)
    ("2", "K2-PILZ", "FRM-ENC-C07", "Pilz PSENmlock mini PSEN mlm 1 ba 2.2 unit B (6K000017), guard locking", 2,
     788.20, "LISTING", "Wolf Automation US$563.00 (https://www.wolfautomation.com/safety-switches/6k000017/, "
     + DATE + "); Pilz UK eshop GBP 267.89 (Pilz Canada eshop price not read)", "Pilz Canada (Mississauga) by phone",
     "Pilz eshop / Wolf Automation", "SAFETY PART: no substitution (R02, ADR-0019 PL d)"),
    ("2", "K2-PILZ", "FRM-ENC-C08", "Pilz PSEN ma1.4p-59 / PSEN ma1.4-10 (506348), wet door", 1, USD(98.30),
     "LISTING", "pilz.com US eshop US$98.30 (FRM-ENC bom, 2026-12-14)", "-", "Pilz eshop",
     "SAFETY PART: no substitution; risk time from the operating manual at order (Q4), IT-03 measures"),
    ("2", "K2-DK", "FRM-ENC-C11", "Fan San Ace 9LG1224P1G001 120 x 38 24 V PWM", 2, USD(136.88), "LISTING",
     "DigiKey US 1688-1732-ND US$136.88 (" + DATE + "); Mouser US$93.72", "-", "DigiKey.ca / Mouser.ca", "-"),
    ("2", "K2-DK", "FRM-ENC-C15", "Sensirion SDP810-125Pa", 1, USD(35), "ESTIMATE", "FRM-ENC bom", "-", "DigiKey.ca", "-"),
    ("2", "K2-DK", "FRM-ENC-C14", "TMP117 x 3 + SHT45 breakouts", 1, USD(62), "ESTIMATE", "FRM-ENC bom", "-",
     "DigiKey.ca (Adafruit/SparkFun)", "-"),
    ("2", "K2-MISC", "FRM-ENC-C10", "H13 mini-pleat 305 x 305 x 69, aluminium frame", 1, USD(60), "ESTIMATE",
     "FRM-ENC bom; Made-in-China H13 aluminium frame US$38.56 (MOQ 20) and 69 mm is not a stock depth", "-",
     "filter vendor (quote 305 x 305 x 69 or 70)", "70 mm depth allowed (+1 mm on the FFU stack, top 1083 <= 1100)"),
    ("2", "K2-MISC", "FRM-ENC-P07..P09", "FFU plenum, CUR canopy, grille holder (5052, SendCutSend 2nd order)", 1,
     USD(64), "ESTIMATE", "FRM-ENC bom P07-P09", "-", "SendCutSend", "-"),
    ("2", "K2-MISC", "FRM-ENC-C12", "Amber UV-blocking film 5 m2 (< 1 % below 500 nm, data sheet)", 1, USD(120),
     "ESTIMATE", "FRM-ENC bom", "-", "safelight film supplier", "DR-11: only with a transmission curve"),
    ("2", "K2-MISC", "FRM-ENC-C13/C16/C18/C19/C20", "LED strips + channel, Ø100 backdraft damper, bonding straps, "
     "cable glands, G4 pad + fan guards", 1, USD(30 + 15 + 18 + 25 + 10), "ESTIMATE", "FRM-ENC bom", "Home Depot "
     "(Ø4 in backdraft damper, cable glands)", "Amazon.ca", "-"),
]

TOOLS = [
    ("M6 x 1.0 hand tap (plug + bottoming) + tap wrench", 30), ("Ø5.0 HSS drills (2) + Ø6.6 (or 17/64 in = 6.75 mm)", 15),
    ("transfer punch set (deck band holes into the 2020 rails)", 25), ("M4 rivnut setting tool", 40),
    ("metric hex keys + 1-6 N·m torque screwdriver", 80), ("1 m steel straightedge + feeler gauges", 55),
    ("machinist level 200 mm, 0.05 mm/m", 60), ("mitre saw non-ferrous blade 10 in (80 T+)", 60),
    ("deburring tool, file, IPA", 20), ("Ø40 bi-metal hole saw (CTS exhaust hole at install, F07)", 20),
]


def main() -> None:
    o = []
    w = o.append
    w("# Frame and enclosure · Canada sourcing list and assembly kits")
    w("")
    w("Plane: [MCORE-46](https://plane.raybello.com/voltpak/browse/MCORE-46/) (FRM-BAS), "
      "[MCORE-47](https://plane.raybello.com/voltpak/browse/MCORE-47/) (FRM-ENC). Generated by "
      "`calcs/frame_enclosure_canada.py` on " + DATE + "; do not edit by hand. Build order and renders: "
      "`platform/frame-enclosure/units/base-frame/04-build/build-plan.md`.")
    w("")
    w(f"Prices in **CAD**, before 13 % HST. USD lines at **{RATE:.2f} CAD/USD** (Finder 2026-11-05: 1.4020). "
      "**LISTING** = read from the seller page (or its search snippet) on " + DATE + "; **ESTIMATE** = no listing "
      "read, basis stated. Every ESTIMATE is replaced by the cart or quote price when the owner orders. Agents do "
      "not order (AGENTS.md 4); each order below is one `[YOU]` owner-action item in Plane.")
    w("")
    w("**Substitution rules.** A local part replaces the design part when it meets the requirement; the impact is in "
      "the last column. Fasteners stay metric A2 (DR-09): imperial screws are never a substitute. Safety parts "
      "(guard locks, door sensor) and the UL 94 rating of the panels are never substituted without an equivalent "
      "rating.")
    w("")
    for kit in ("1", "2"):
        title = ("Kit 1 · frame, deck, cage, panels, doors, skirt (start now)" if kit == "1" else
                 "Kit 2 · FFU, guard locks, door sensor, environment sensors, lights, film (after ELC-PWR wiring)")
        w(f"## {title}")
        w("")
        ktot = 0.0
        for oid, (store, where, ship, why) in ORDERS.items():
            rows = [r for r in L if r[0] == kit and r[1] == oid]
            if not rows:
                continue
            sub = sum(r[4] * r[5] for r in rows)
            ktot += sub
            w(f"### {oid} · {store}")
            w(f"*{where}. Shipping/lead: {ship}. Why: {why}.*")
            w("")
            w("| Ref | Item | Qty | Unit CAD | Ext CAD | Basis | Source | Local Ottawa option | Online option | Substitution / requirement impact |")
            w("|---|---|---|---|---|---|---|---|---|---|")
            for r in rows:
                w(f"| {r[2]} | {r[3]} | {r[4]} | {r[5]:,.2f} | {r[4] * r[5]:,.2f} | {r[6]} | {r[7]} | {r[8]} | {r[9]} | {r[10]} |")
            w(f"| | **Subtotal {oid}** | | | **{sub:,.2f}** | | | | | |")
            w("")
        listing = sum(r[4] * r[5] for r in L if r[0] == kit and r[6] == "LISTING")
        w(f"**Kit {kit} total: CA${ktot:,.2f} before HST** (CA${ktot * (1 + HST):,.2f} with 13 % HST); "
          f"CA${listing:,.2f} of it is LISTING, the rest ESTIMATE.")
        w("")
        if kit == "1":
            k1 = ktot
        else:
            k2 = ktot
    tt = sum(t[1] for t in TOOLS)
    w("## Tools for kit 1 (only what the owner does not already have; Princess Auto / Canadian Tire / Home Depot Ottawa)")
    w("")
    w("| Tool | ESTIMATE CAD |\n|---|---|")
    for t, c in TOOLS:
        w(f"| {t} | {c:,.2f} |")
    w(f"| **Total if all bought** | **{tt:,.2f}** |")
    w("")
    w("## Against the cost allocations (AGENTS.md 4a)")
    w("")
    w(f"* Kit 1 + kit 2 = **CA${k1 + k2:,.2f}** = US${(k1 + k2) / RATE:,.0f} (tools excluded) vs FRM-BAS + FRM-ENC "
      "allocations **US$1,563 + US$2,066 = US$3,629** (`cost-allocations.md`).")
    w("* The difference to the design BOM prices comes from Canadian retail lines (extrusion bought as 1 m bars, "
      "hinges, foam tape) and the guard-lock reseller price (US$563 vs the GBP 267.89 Pilz UK listing used in the "
      "design). The guard locks alone are CA$" + f"{2 * 788.20:,.2f}" + " of kit 2; a Pilz Canada quote is the lever.")
    w("")
    w("## Sources (read " + DATE + ")")
    w("")
    for u in ("https://sendcutsend.com/canada/", "https://sendcutsend.com/shipping/",
              "https://3dprintingcanada.com/products/4040-tslot-extrusion-1m",
              "https://spool3d.ca/2020-aluminum-extrusion-misumi-clone/",
              "https://us.misumi-ec.com/service/promotion/canada/", "https://lairdplastics.com/ottawa/",
              "https://homedepot.ca/product/nashua-tape-1-89-in-x-50-3-yd-322-multi-purpose-hvac-foil-tape/1000179073",
              "https://canadiantire.ca/en/pdp/frost-king-epdm-rubber-weatherstripping-k-shape-foam-seal-tape-1-8-in-x-17-ft-white-0640975p.html",
              "https://metalsrus.ca/products/aluminum-square-tube-3-4-x-065-6063-t6",
              "https://www.metalsupermarkets.com/product/aluminum-square-tube-6061/",
              "https://bearingscanada.com/products/2020-aluminum-profile-accessory-zinc-al-0559",
              "https://plantagreenhouses.ca/products/twin-wall-clear-6mm-polycarbonate-sheets",
              "https://www.homedepot.com/p/205202473",
              "https://www.sabic.com/ar/Images/LEXAN%E2%84%A2%20THERMOCLEAR%E2%84%A2%20Technical%20Manual%20-%20AME%20-%20EN_tcm12-5028.pdf",
              "https://www.palram.com/us/product/sunlite/",
              "https://elesa-ganter.be/technicaldatasheet/LS.A.pdf/en",
              "https://reiman.pt/pub/media/technical_data/GANTER/datasheets/GN%20343.2.pdf",
              "https://elesa.com/en/elesab2bstoreca",
              "https://www.wolfautomation.com/safety-switches/6k000017/",
              "https://www.pilz.com/en-GB/eshop/Sensor-technology/Safety-switches-with-guard-locking/PSENmlock-mini-safety-locking-devices/PSENmlock-mini-/PSEN-mlm-1-ba-2-2-unit-b/p/6K000017",
              "https://azcus.digikey.com/en/products/detail/sanyo-denki-america-inc/9LG1224P1G001/6192448",
              "https://www.finder.com/ca/international-money-transfers/currency-exchange-rates/usd-cad-exchange-rate"):
        w(f"* {u}")
    OUT.write_text("\n".join(o) + "\n")
    print(f"kit 1 CA${k1:,.2f}  kit 2 CA${k2:,.2f}  tools CA${tt:,.2f}  -> {OUT}")


if __name__ == "__main__":
    main()
