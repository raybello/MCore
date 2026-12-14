#!/usr/bin/env python3
"""ELC-MCB design-review visuals (AGENTS.md 6a), generated from the KiCad sources — do not edit the PNGs by hand.

    KICAD_CLI=/path/to/kicad-cli python3 render_review.py      (KiCad 10 kicad-cli, cairosvg, pillow)

Inputs: 02-design/cad/v4-kicad/control_board/ControlBoard_v1.kicad_pcb and EncoderBoard.kicad_pcb (upstream v4, PCB v1.3,
unchanged), 02-design/cad/v4-jlcpcb/ControlBoard_v1.3_bom_jlc.csv (what JLC places on 2 of the 5 control boards, ORD-009).
Outputs next to this script: mcb_control_board_v13.png (3D render + layout), mcb_encoder_board.png (3D render).
"""
import csv
import os
import subprocess
import tempfile
from pathlib import Path

import cairosvg
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
CAD = HERE.parents[1] / "02-design" / "cad"
K = os.environ.get("KICAD_CLI", "kicad-cli")
CTL = CAD / "v4-kicad" / "control_board" / "ControlBoard_v1.kicad_pcb"
ENC = CAD / "v4-kicad" / "EncoderBoard.kicad_pcb"
try:
    FONT = ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial.ttf", 22)
except OSError:
    FONT = ImageFont.load_default()


def run(*a):
    subprocess.run([K, *map(str, a)], check=True, capture_output=True)


def caption(img, lines):
    w = img.width
    h = 14 + 30 * len(lines)
    out = Image.new("RGB", (w, img.height + h), "white")
    out.paste(img, (0, 0))
    d = ImageDraw.Draw(out)
    for i, t in enumerate(lines):
        d.text((14, img.height + 8 + 30 * i), t, fill="black", font=FONT)
    return out


def main():
    with tempfile.TemporaryDirectory() as t:
        t = Path(t)
        run("pcb", "render", "-o", t / "iso.png", "-w", 1500, "-h", 1050, "--quality", "high", "--background", "opaque",
            "--rotate", "-45,0,30", "--zoom", "0.9", CTL)
        run("pcb", "export", "svg", "-o", t / "lay.svg", "--layers", "F.Cu,B.Cu,F.SilkS,Edge.Cuts", "--mode-single",
            "--fit-page-to-board", "--exclude-drawing-sheet", CTL)
        cairosvg.svg2png(url=str(t / "lay.svg"), write_to=str(t / "lay.png"), output_height=1050, background_color="white")
        iso, lay = Image.open(t / "iso.png").convert("RGB"), Image.open(t / "lay.png").convert("RGB")
        both = Image.new("RGB", (iso.width + lay.width + 20, max(iso.height, lay.height)), "white")
        both.paste(iso, (0, 0)); both.paste(lay, (iso.width + 20, 0))
        jlc = list(csv.DictReader(open(CAD / "v4-jlcpcb" / "ControlBoard_v1.3_bom_jlc.csv")))
        placed = ", ".join(f"{r['Designator']} {r['LCSC Part #']}" for r in jlc)
        caption(both, [
            "MCB-A / MCB-B: upstream v4 control board, PCB v1.3, 64.0 x 85.0 mm, 2 layers, 6 x M2.5 (unchanged; ORD-009 x 5, PCBA on 2)",
            f"JLC places: {placed}",
            "Owner fits: Pico 2 (A1), 3 x TB6612 breakout (U1-U3), 5 V buck (U4), C4-C6, R1/R2 on MCB-A. D1 shown in the render is DNP (D2 fitted).",
            "J5: sensor SDA goes to the pin labelled SCL (GPIO16 = I2C0 SDA, MCORE-97). MCB-A runs at amplitude 0.4: VM power 3.2 W at 5 V.",
        ]).save(HERE / "mcb_control_board_v13.png", optimize=True)
        run("pcb", "render", "-o", t / "enc.png", "-w", 1100, "-h", 800, "--quality", "high", "--background", "opaque",
            "--rotate", "-45,0,30", ENC)
        caption(Image.open(t / "enc.png").convert("RGB"), [
            "Encoder splitter (upstream EncoderBoard), 36.0 x 36.0 mm, bare PCB x 5 on ORD-009",
            "MCB-B: X/Y linear MT6835 + theta MT6835 (CS3); theta via the tool port only through the buffer (MCORE-125)",
        ]).save(HERE / "mcb_encoder_board.png", optimize=True)


if __name__ == "__main__":
    main()
    print("wrote", sorted(p.name for p in HERE.glob("*.png")))
