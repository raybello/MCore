#!/usr/bin/env python3
"""Extract facts from the upstream v4 control board and generate JLCPCB BOM + CPL files.

Source: MicroManipulatorStepper (github.com/0x23/MicroManipulatorStepper, MIT), commit 552f7736,
        electronics/control_board/ControlBoard_v1.kicad_pcb (PCB v1.3, KiCad 9).

Usage:
    python3 v4_extract.py [path/to/MicroManipulatorStepper]
Writes (relative to this file):
    v4_board_facts.md                       board outline, holes, parts, GPIO map (evidence for design.md)
    ../cad/v4-jlcpcb/ControlBoard_v1.3_bom_jlc.csv   JLCPCB BOM (Comment, Designator, Footprint, LCSC)
    ../cad/v4-jlcpcb/ControlBoard_v1.3_cpl_jlc.csv   JLCPCB CPL (Designator, Mid X, Mid Y, Layer, Rotation)

No KiCad installation is needed; the .kicad_pcb S-expression is parsed with regular expressions.
"""
from __future__ import annotations

import csv
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
UPSTREAM = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("/Users/raybello/Github/MicroManipulatorStepper")
PCB = UPSTREAM / "electronics/control_board/ControlBoard_v1.kicad_pcb"
OUT_CAD = HERE.parent / "cad" / "v4-jlcpcb"

# What JLCPCB places for the Rev A order (option A; order 00-program/bom/orders/ORD-009, which replaced long-lead-order-draft.md).
# designator -> (comment, LCSC part or "" when the owner must pick it in the JLC BOM tool, assembly note)
JLC_PARTS: dict[str, tuple[str, str, str]] = {
    "D2": ("PMEG4010CEH,115 40V 1A Schottky SOD-123F", "C193342", "SMT top; replaces THT D1 (D1 = DNP)"),
    "J4": ("JST B8B-PH-K-S(LF)(SN) 8p 2.0mm", "C157974", "THT; encoder bus"),
    "J5": ("JST B4B-PH-K-S(LF)(SN) 4p 2.0mm", "C131334", "THT; I2C/tool header; LCSC C131334 = JST B4B-PH-K-S(LF)(SN), extended part (review 2026-12-14)"),
    "J7": ("Amass XT60-M male PCB", "C98733", "THT; power in - confirm vertical PCB variant fits AMASS_XT60-M footprint"),
    "C1": ("470uF 16V radial 8mm P3.5mm", "C1579331", "THT; LCSC C1579331 = Panasonic ECA-1CM471BJ 470 uF 16 V D8 x L11.5 P3.5 mm (review 2026-12-14; 11.5 mm tall like a standard 8 mm can); alt C89786 (D8 x L16); check stock in the BOM matcher"),
    "C2": ("470uF 16V radial 8mm P3.5mm", "C1579331", "THT; LCSC C1579331 = Panasonic ECA-1CM471BJ 470 uF 16 V D8 x L11.5 P3.5 mm (review 2026-12-14; 11.5 mm tall like a standard 8 mm can); alt C89786 (D8 x L16); check stock in the BOM matcher"),
    "C3": ("470uF 16V radial 8mm P3.5mm", "C1579331", "THT; LCSC C1579331 = Panasonic ECA-1CM471BJ 470 uF 16 V D8 x L11.5 P3.5 mm (review 2026-12-14; 11.5 mm tall like a standard 8 mm can); alt C89786 (D8 x L16); check stock in the BOM matcher"),
    "J1": ("Pin header 1x4 2.54mm vertical", "C5116483", "THT; motor connector (mates JST-XH 2.54 housing per upstream BOM); LCSC C5116483 = ZHOURI 2.54-1*4, 2.5 A (review 2026-12-14)"),
    "J2": ("Pin header 1x4 2.54mm vertical", "C5116483", "THT; motor connector (mates JST-XH 2.54 housing per upstream BOM); LCSC C5116483 = ZHOURI 2.54-1*4, 2.5 A (review 2026-12-14)"),
    "J3": ("Pin header 1x4 2.54mm vertical", "C5116483", "THT; motor connector (mates JST-XH 2.54 housing per upstream BOM); LCSC C5116483 = ZHOURI 2.54-1*4, 2.5 A (review 2026-12-14)"),
}
# Parts JLC does not place (owner fits them, see 00-program/bom/orders/ORD-009-jlcpcb-fine-stage-pcbs.md).
OWNER_FIT = {
    "A1": "Raspberry Pi Pico 2 module, solder directly (castellated/through-hole)",
    "U1": "TB6612FNG breakout (SparkFun ROB-14450 pin-out), on 2x 1x8 2.54 mm headers",
    "U2": "TB6612FNG breakout, as U1",
    "U3": "TB6612FNG breakout, as U1",
    "U4": "5 V fixed buck module 17 x 12 mm (upstream BOM), solder pads",
    "D1": "DNP (D2 fitted instead; upstream allows either)",
    "R1": "optional 4k7 0603 I2C pull-up, bottom side - fit only if the I2C device lacks pull-ups",
    "R2": "optional 4k7 0603 I2C pull-up, bottom side",
    "C4": "optional 10 uF 0603 VM decoupling, bottom side - recommended, hand-solder",
    "C5": "optional, as C4",
    "C6": "optional, as C4",
}


def footprints(text: str) -> list[dict]:
    out = []
    for blk in re.split(r"\n\t\(footprint ", text)[1:]:
        lib = blk.split('"')[1]
        ref = re.search(r'\(property "Reference" "([^"]+)"', blk).group(1)
        val = re.search(r'\(property "Value" "([^"]+)"', blk).group(1)
        layer = re.search(r'\(layer "([^"]+)"\)', blk).group(1)
        x, y, *rot = re.search(r"\(at ([\d.-]+) ([\d.-]+)(?: ([\d.-]+))?\)", blk).groups()
        attr = re.search(r"\(attr ([^)]*)\)", blk)
        pads = re.findall(r'\(pad "([^"]*)" .*?\(net \d+ "([^"]+)"\)(?:.*?\(pinfunction "([^"]*)")?', blk, re.S)
        out.append(dict(ref=ref, val=val, lib=lib, layer=layer, x=float(x), y=float(y),
                        rot=float(rot[0]) if rot and rot[0] else 0.0,
                        attr=attr.group(1) if attr else "", pads=pads))
    return out


def outline(text: str) -> tuple[float, float, float, float]:
    xs, ys = [], []
    for blk in re.split(r"\n\t\(", text):
        if not blk.startswith("gr_") or '(layer "Edge.Cuts")' not in blk:
            continue
        for x, y in re.findall(r"\((?:start|end|mid|center) ([\d.-]+) ([\d.-]+)\)", blk):
            xs.append(float(x)); ys.append(float(y))
    return min(xs), min(ys), max(xs), max(ys)


def main() -> int:
    text = PCB.read_text()
    fps = footprints(text)
    x0, y0, x1, y1 = outline(text)
    w, h = x1 - x0, y1 - y0
    by_ref = {f["ref"]: f for f in fps}

    OUT_CAD.mkdir(parents=True, exist_ok=True)
    # --- JLC BOM ---
    with open(OUT_CAD / "ControlBoard_v1.3_bom_jlc.csv", "w", newline="") as fh:
        wr = csv.writer(fh)
        wr.writerow(["Comment", "Designator", "Footprint", "LCSC Part #", "Note"])
        groups: dict[tuple, list[str]] = {}
        for ref, (comment, lcsc, note) in JLC_PARTS.items():
            fp = by_ref[ref]["lib"].split(":")[-1]
            groups.setdefault((comment, fp, lcsc, note), []).append(ref)
        for (comment, fp, lcsc, note), refs in groups.items():
            wr.writerow([comment, ",".join(sorted(refs)), fp, lcsc, note])
    # --- JLC CPL (KiCad Y axis points down; JLC expects Y up, origin at board lower-left) ---
    with open(OUT_CAD / "ControlBoard_v1.3_cpl_jlc.csv", "w", newline="") as fh:
        wr = csv.writer(fh)
        wr.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
        for ref in JLC_PARTS:
            f = by_ref[ref]
            wr.writerow([ref, f"{f['x'] - x0:.3f}mm", f"{y1 - f['y']:.3f}mm",
                         "Top" if f["layer"] == "F.Cu" else "Bottom", f"{f['rot'] % 360:.0f}"])

    # --- facts ---
    L = ["# v4 control board facts (generated by v4_extract.py — do not edit)", "",
         f"Source: `{PCB}` (upstream commit 552f7736)", "",
         f"* Board outline: **{w:.2f} × {h:.2f} mm** (Edge.Cuts bounding box, 1 mm corner radius), "
         f"stack-up thickness {re.search(r'[(]thickness ([0-9.]+)[)]', text).group(1)} mm, 2 copper layers.",
         "* Mounting holes (M2.5, 2.7 mm pad-via), relative to the lower-left corner (x right, y up):"]
    for f in sorted((f for f in fps if f["ref"].startswith("H")), key=lambda f: (f["x"], f["y"])):
        L.append(f"  * {f['ref']}: ({f['x'] - x0:.2f}, {y1 - f['y']:.2f}) mm")
    L += ["", "## Parts", "", "| Ref | Value | Footprint | Side | Type | Rev A order |", "|---|---|---|---|---|---|"]
    for f in sorted(fps, key=lambda f: f["ref"]):
        if f["ref"].startswith(("H", "REF")):
            continue
        who = "JLC" if f["ref"] in JLC_PARTS else ("owner: " + OWNER_FIT.get(f["ref"], "?"))
        L.append(f"| {f['ref']} | {f['val']} | `{f['lib'].split(':')[-1]}` | {f['layer'][0]} | {f['attr'] or '-'} | {who} |")
    L += ["", "## Pico 2 (A1) GPIO map", "", "| GPIO | Net |", "|---|---|"]
    a1 = by_ref["A1"]
    seen = set()
    for pad, net, fn in a1["pads"]:
        if fn.startswith("GPIO") and fn not in seen:
            seen.add(fn)
            L.append(f"| {fn} | {'not connected' if net.startswith('unconnected') else net} |")
    for pad, net, fn in a1["pads"]:
        if fn in ("VSYS", "3V3") and (fn, net) not in seen:
            seen.add((fn, net)); L.append(f"| {fn} | {net} |")
    L += ["", "## Power path", ""]
    for ref in ("J7", "U4", "D1", "D2", "U1"):
        pads = sorted({(fn or pad, net) for pad, net, fn in by_ref[ref]["pads"]})
        L.append(f"* {ref} ({by_ref[ref]['val']}): " + ", ".join(f"{a}→{b}" for a, b in pads if not b.startswith("Net-(J")))
    (HERE / "v4_board_facts.md").write_text("\n".join(L) + "\n")
    print(f"outline {w:.2f} x {h:.2f} mm; wrote BOM/CPL to {OUT_CAD} and v4_board_facts.md")
    return 0


if __name__ == "__main__":
    sys.exit(main())
