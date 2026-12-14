#!/usr/bin/env python3
"""MCore EA rev A (MCORE-101): deterministic fab/doc exports with kicad-cli.

    python3 export_fab.py            # run from anywhere; writes ../reports, ../fab, ../cad, ../img

Outputs (names fixed by PRD.md section 5):
  reports/erc.rpt, reports/drc.rpt
  fab/enable_adapter_gerbers.zip, fab/enable_adapter_bom_jlc.csv, fab/enable_adapter_cpl_jlc.csv,
  fab/enable_adapter_bom_full.csv
  img/schematic.pdf, img/schematic.png, img/pcb_top.png, img/pcb_bottom.png
Requires kicad-cli (KiCad 10) and pdftoppm (poppler) on PATH.
"""
import csv
import shutil
import subprocess
import sys
import tempfile
import zipfile
from collections import OrderedDict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
PCB = HERE / "enable_adapter.kicad_pcb"
SCH = HERE / "enable_adapter.kicad_sch"

# Hand-soldered by the owner, or not a part: never in the JLC BOM/CPL.
OWNER = {"A1": "Raspberry Pi Pico 2 module on 2x 1x20 male headers",
         "J1": "JST B4B-XH-A, THT",
         "J2": "1x20 male header, THT, bottom side",
         "J3": "1x20 male header, THT, bottom side"}
COPPER_ONLY = {"TP1", "TP2", "TP3", "TP4", "TP5", "TP6"}

# JLC placement rotation offsets (deg) by footprint prefix, from the community table used by
# kicad-jlcpcb-tools (rotations.csv). Polarised parts must still be checked in JLC's CPL preview.
ROT_FIX = [("Package_TO_SOT_SMD:SOT-23", 180.0), ("Package_SO:SOP-4", 270.0)]

# Unit prices (USD, 1-piece tier, JLC/LCSC snapshot 2026-12-13) for the full BOM.
# C17673 (4.7k) and C17630 (330R): same UNI-ROYAL 0805 1 % basic series as C17513, priced at its tier.
PRICE = {"C4310": 0.0027, "C17475": 0.0028, "C17414": 0.0031, "C17673": 0.0028, "C17513": 0.0028,
         "C17630": 0.0028, "C49678": 0.0138, "C19077517": 0.0319, "C2128": 0.0097, "C2297": 0.0164, "C115450": 0.0775,
         "C7666": 0.0469, "C144395": 0.0499, "C7501591": 0.1518}


def crop(png, pad=24):
    """Trim the white page around a plot (needs Pillow)."""
    from PIL import Image, ImageOps
    im = Image.open(png).convert("RGB")
    bb = ImageOps.invert(im).getbbox()
    if bb:
        im.crop((max(0, bb[0] - pad), max(0, bb[1] - pad), min(im.width, bb[2] + pad),
                 min(im.height, bb[3] + pad))).save(png)


def run(*args):
    print("+", " ".join(str(a) for a in args))
    subprocess.run([str(a) for a in args], check=True)


def bom_rows():
    tmp = Path(tempfile.mkdtemp()) / "bom.csv"
    run("kicad-cli", "sch", "export", "bom", "--output", tmp,
        "--fields", "Reference,Value,Footprint,LCSC,MPN,Manufacturer,${DNP}",
        "--labels", "Reference,Value,Footprint,LCSC,MPN,Manufacturer,DNP",
        "--group-by", "", "--sort-field", "Reference", SCH)
    with tmp.open(newline="") as f:
        return list(csv.DictReader(f))


def main():
    for d in ("reports", "fab", "cad", "img"):
        (ROOT / d).mkdir(exist_ok=True)
    run("kicad-cli", "sch", "erc", "--output", ROOT / "reports/erc.rpt", "--format", "report",
        "--units", "mm", "--severity-all", SCH)
    run("kicad-cli", "pcb", "drc", "--output", ROOT / "reports/drc.rpt", "--format", "report",
        "--units", "mm", "--severity-all", "--refill-zones", "--schematic-parity", PCB)

    # Gerbers + drill -> zip
    g = Path(tempfile.mkdtemp())
    run("kicad-cli", "pcb", "export", "gerbers", "--output", g, "--layers",
        "F.Cu,B.Cu,F.Paste,B.Paste,F.Silkscreen,B.Silkscreen,F.Mask,B.Mask,Edge.Cuts",
        "--subtract-soldermask", "--use-drill-file-origin", "--precision", "6", PCB)
    run("kicad-cli", "pcb", "export", "drill", "--output", g, "--format", "excellon",
        "--drill-origin", "absolute", "--excellon-units", "mm", "--excellon-zeros-format", "decimal",
        "--generate-map", "--map-format", "gerberx2", PCB)
    z = ROOT / "fab/enable_adapter_gerbers.zip"
    with zipfile.ZipFile(z, "w", zipfile.ZIP_DEFLATED) as zf:
        for p in sorted(g.iterdir()):
            zf.write(p, p.name)
    print("wrote", z)

    rows = bom_rows()
    # JLC BOM: SMD parts placed by JLC
    groups = OrderedDict()
    for r in rows:
        ref = r["Reference"]
        if ref in OWNER or ref in COPPER_ONLY or r["DNP"].strip() or not r["LCSC"].strip():
            continue
        key = (r["Value"], r["Footprint"], r["LCSC"])
        groups.setdefault(key, []).append(ref)
    with (ROOT / "fab/enable_adapter_bom_jlc.csv").open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Comment", "Designator", "Footprint", "LCSC"])
        for (val, fp, lcsc), refs in groups.items():
            w.writerow([val, ",".join(refs), fp.split(":")[-1], lcsc])
    jlc_refs = {ref for refs in groups.values() for ref in refs}

    # CPL
    raw = Path(tempfile.mkdtemp()) / "pos.csv"
    run("kicad-cli", "pcb", "export", "pos", "--output", raw, "--format", "csv", "--units", "mm",
        "--side", "both", "--use-drill-file-origin", PCB)
    fps = {r["Reference"]: r["Footprint"] for r in rows}
    with raw.open(newline="") as f, (ROOT / "fab/enable_adapter_cpl_jlc.csv").open("w", newline="") as o:
        w = csv.writer(o)
        w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
        for r in csv.DictReader(f):
            if r["Ref"] not in jlc_refs:
                continue
            rot = float(r["Rot"])
            for prefix, off in ROT_FIX:
                if fps[r["Ref"]].startswith(prefix):
                    rot = (rot + off) % 360
            layer = "T" if r["Side"].lower() in ("top", "front") else "B"
            w.writerow([r["Ref"], f"{float(r['PosX']):.4f}mm", f"{float(r['PosY']):.4f}mm", layer, f"{rot:g}"])

    # Full BOM incl. hand-soldered parts
    full = OrderedDict()
    for r in rows:
        ref = r["Reference"]
        if ref in COPPER_ONLY:
            continue
        dnp = bool(r["DNP"].strip())
        source = "owner" if ref in OWNER else ("DNP" if dnp else "JLC SMT")
        key = (r["Value"], r["MPN"], r["LCSC"], source)
        full.setdefault(key, {"refs": [], "fp": r["Footprint"].split(":")[-1]})["refs"].append(ref)
    with (ROOT / "fab/enable_adapter_bom_full.csv").open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Reference", "Value", "Footprint", "MPN", "LCSC", "Qty/board", "Qty for 5",
                    "Unit $", "Ext $ (5 boards)", "Source"])
        for (val, mpn, lcsc, source), d in full.items():
            qty = len(d["refs"])
            if source == "DNP":
                q5, unit = 0, 0.0
            else:
                q5 = qty * 5
                unit = PRICE.get(lcsc, 0.0)
            if d["refs"] == ["A1"]:
                unit = 5.00  # Raspberry Pi Pico 2 list price (raspberrypi.com, USD 5)
            w.writerow([" ".join(d["refs"]), val, d["fp"], mpn, lcsc, qty, q5, f"{unit:.4f}",
                        f"{unit * q5:.2f}", source])
        # Pico header pins: 2x 1x20 per Pico (owner), same part as J2/J3
        w.writerow(["(A1 headers)", "1x20 male header 2.54 mm", "PinHeader_1x20_P2.54mm_Vertical",
                    "PH2.54-01-20PZD", "C7501591", 2, 10, f"{PRICE['C7501591']:.4f}",
                    f"{PRICE['C7501591'] * 10:.2f}", "owner"])

    # 3D: cad/enable_adapter.step and cad/ea_on_v4.step come from ../cad/build_ea_on_v4.py

    # Schematic plot
    run("kicad-cli", "sch", "export", "pdf", "--output", ROOT / "img/schematic.pdf", SCH)
    run("pdftoppm", "-r", "150", "-png", "-singlefile", ROOT / "img/schematic.pdf", ROOT / "img/schematic")

    # 2D layer views
    for side, layers, mirror in (("top", "F.Cu,F.Mask,F.Silkscreen,Edge.Cuts", False),
                                 ("bottom", "B.Cu,B.Mask,B.Silkscreen,Edge.Cuts", True)):
        pdf = Path(tempfile.mkdtemp()) / f"{side}.pdf"
        args = ["kicad-cli", "pcb", "export", "pdf", "--output", pdf, "--layers", layers,
                "--mode-single", "--scale", "0", "--drill-shape-opt", "2"]
        if mirror:
            args.append("--mirror")
        run(*args, PCB)
        run("pdftoppm", "-r", "300", "-png", "-singlefile", pdf, ROOT / f"img/pcb_{side}")
        crop(ROOT / f"img/pcb_{side}.png")
    return 0


if __name__ == "__main__":
    sys.exit(main())
