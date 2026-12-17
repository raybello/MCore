#!/usr/bin/env python3
"""Generate annotated engineering figures for FDR-UPC design & review:
  1. 02-design/img/fdr_upc_cutaway.png   — Optical stack XZ cutaway & ray geometry
  2. 02-design/img/fdr_upc_fdr_zone.png  — FDR zone layout, clearances & PRS-T4N inspection pose
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches
import numpy as np

HERE = Path(__file__).resolve().parent
IMG_DIR = HERE.parent / "img"
IMG_DIR.mkdir(parents=True, exist_ok=True)
sys.path.insert(0, str(HERE))

import upc_params as P


def make_cutaway() -> None:
    fig, ax = plt.subplots(figsize=(10.5, 7.2), dpi=160)
    ax.set_aspect("equal")

    # Deck top z = 0
    ax.axhspan(-8, 0, color="#D5D8DC", zorder=0)
    ax.axhline(0, color="#2C3E50", lw=1.8)
    ax.text(-56, -4.5, "FRM-BAS 6061-T6 deck top (bench z = 186.18 mm, PE bonded)", fontsize=8.5, color="#2C3E50", va="center")

    # Type P Z pads (z = 0..1)
    for px in (-36, 36):
        ax.add_patch(patches.Rectangle((px - 7, 0), 14, 1.0, fc="#99A3A4", ec="#2C3E50", lw=0.8))

    # UPC-BAS (100 x 11, z = 1..12)
    ax.add_patch(patches.Rectangle((-50, 1.0), 100, 11.0, fc="#B9BDC2", ec="#2C3E50", lw=1.2, label="UPC-BAS (6061-T6, Carvera)"))
    # Compact Type P / M6 markers at +-25
    for mx in (-25, 25):
        ax.add_patch(patches.Rectangle((mx - 3.3, 0), 6.6, 12.0, fc="#FFFFFF", ec="#566573", lw=0.8, ls="--"))
        ax.add_patch(patches.Rectangle((mx - 5.5, 5.8), 11.0, 6.2, fc="#FFFFFF", ec="#566573", lw=0.8, ls="--"))

    # UPC-HSG walls (z = 12..56, x = +-26 outer, +-19.4 inner, bottom-bolted 4x M3)
    ax.add_patch(patches.Rectangle((-26, 12), 6.6, 44, fc="#4A4E54", ec="#1B1C1F", lw=1.0, label="UPC-HSG (6061-T6, Carvera)"))
    ax.add_patch(patches.Rectangle((19.4, 12), 6.6, 44, fc="#4A4E54", ec="#1B1C1F", lw=1.0))

    # UPC-CAM IMX296 body (38 x 32, z = 12..44) + USB3 plug on -X
    ax.add_patch(patches.Rectangle((-19, 12.1), 38, 31.9, fc="#3B3F46", ec="#111111", lw=1.2, label="UPC-CAM (Arducam IMX296 USB3)"))
    ax.add_patch(patches.Rectangle((-29, 19.0), 10, 12.0, fc="#1F618D", ec="#111111", lw=1.0))
    ax.text(0, 27.5, "IMX296 Mono GS\n1456×1088 · 3.45 µm", color="white", fontsize=8, ha="center", va="center", weight="bold")
    # Sensor plane line
    ax.plot([-10, 10], [26.5, 26.5], color="#F1C40F", lw=2.0)

    # 17.5 mm C-mount extension tube (z = 44..61.5, Ø32)
    ax.add_patch(patches.Rectangle((-16, 44.1), 32, 17.4, fc="#212F3C", ec="#000000", lw=1.0))
    ax.text(0, 52.8, "17.5 mm C-ext", color="#D6DBDF", fontsize=7.5, ha="center", va="center")

    # 25 mm 5 MP C-mount lens (z = 61.5..93.5, Ø34)
    ax.add_patch(patches.Rectangle((-17, 61.6), 34, 31.9, fc="#1B1C1F", ec="#000000", lw=1.2, label="UPC-LNS (25 mm f/8 C-mount)"))
    ax.text(0, 77.5, "25 mm f/8\n5 MP C-mount\nM = 0.70×", color="white", fontsize=8, ha="center", va="center", weight="bold")

    # UPC-HOD matte-black ESD-PETG-CF hood (z = 56..90, Ø78 outer, Ø36 inner, upper well Ø70)
    ax.add_patch(patches.Rectangle((-39, 56.1), 21, 21.0, fc="#26292E", ec="#111111", lw=1.0, label="UPC-HOD/BEZ (AD5M ESD-PETG-CF)"))
    ax.add_patch(patches.Rectangle((18, 56.1), 21, 21.0, fc="#26292E", ec="#111111", lw=1.0))
    ax.add_patch(patches.Rectangle((-39, 77.1), 4.0, 12.9, fc="#26292E", ec="#111111", lw=1.0))
    ax.add_patch(patches.Rectangle((35, 77.1), 4.0, 12.9, fc="#26292E", ec="#111111", lw=1.0))

    # UPC-LED JLCPCB FR4 dual-zone 590 nm amber LED ring PCB (z = 78..79.6, Ø68 OD / Ø38 ID)
    ax.add_patch(patches.Rectangle((-34, 78.0), 15, 1.8, fc="#1E5B3A", ec="#0E3B22", lw=0.9))
    ax.add_patch(patches.Rectangle((19, 78.0), 15, 1.8, fc="#1E5B3A", ec="#0E3B22", lw=0.9, label="UPC-LED (JLCPCB FR4, 590 nm)"))
    # Amber LED emitter markers
    for lx in (-31, -24, 24, 31):
        ax.add_patch(patches.Rectangle((lx - 1.6, 79.8), 3.2, 1.5, fc="#FF9F00", ec="#B9770E", lw=0.6))

    # UPC-BEZ quick-swap bezel (z = 90..98, Ø78 OD / Ø44 ID)
    ax.add_patch(patches.Rectangle((-39, 90.1), 17, 7.9, fc="#383E46", ec="#111111", lw=1.0))
    ax.add_patch(patches.Rectangle((22, 90.1), 17, 7.9, fc="#383E46", ec="#111111", lw=1.0))

    # UPC-GLS replaceable Ø50 x 2 mm AR cover glass (z = 95.5..97.5)
    ax.add_patch(patches.Rectangle((-25, 95.5), 50, 2.0, fc="#85C1E9", ec="#2471A3", lw=1.2, alpha=0.65, label="UPC-GLS (Ø50 AR cover glass)"))

    # Optical FOV cone (from lens front z=93.5 to focal plane z=140.0, width 7.18 mm)
    ax.plot([-10, -3.59], [93.5, 140.0], color="#2E86C1", lw=1.3, ls="--")
    ax.plot([10, 3.59], [93.5, 140.0], color="#2E86C1", lw=1.3, ls="--")
    ax.fill([-10, -3.59, 3.59, 10], [93.5, 140.0, 140.0, 93.5], color="#AED6F1", alpha=0.22)

    # Dual-zone 590 nm amber illumination rays (60° brightfield & 20° darkfield grazing)
    for sx in (-24, 24):
        ax.plot([sx, 0], [81.3, 140.0], color="#F39C12", lw=1.3, ls=":")
    for sx in (-31, 31):
        ax.plot([sx, 0], [81.3, 140.0], color="#E67E22", lw=1.3, ls="-.")

    # Focal plane & SOIC-8 + PRS-T4N nozzle tip at z = 140.0 mm
    ax.axhline(140.0, color="#C0392B", lw=1.3, ls="--")
    ax.add_patch(patches.Rectangle((-3.0, 140.0), 6.0, 1.8, fc="#2C3E50", ec="#000000", lw=1.0))  # SOIC-8
    ax.add_patch(patches.Polygon([(-2.2, 141.8), (2.2, 141.8), (4.5, 158.0), (-4.5, 158.0)], fc="#BDC3C7", ec="#2C3E50", lw=1.1))
    ax.text(0, 161.5, "PRS-T4N Juki 50x nozzle + SOIC-8 (6.0×4.9 mm)", fontsize=8.5, ha="center", weight="bold", color="#2C3E50")

    # Dimensions & callouts
    ax.annotate("", xy=(46, 98.0), xytext=(46, 140.0), arrowprops=dict(arrowstyle="<->", color="#C0392B", lw=1.3))
    ax.text(48, 119.0, "WD = 42.0 mm\n(req ≥ 25 mm)\nFocal plane z = 140.0\nFOV 7.18 × 5.36 mm\n4.93 µm/px · ±0.19 mm DOF",
            fontsize=8.2, color="#922B21", va="center")

    ax.annotate("", xy=(-55, 0.0), xytext=(-55, 98.0), arrowprops=dict(arrowstyle="<->", color="#1F618D", lw=1.3))
    ax.text(-57.5, 49.0, "98.0 mm\n(≤ 100 mm)", fontsize=8.5, color="#1F618D", ha="right", va="center", weight="bold")

    ax.annotate("Quick-swap Ø50 AR\ncover glass (< 60 s)", xy=(25, 96.5), xytext=(46, 91.0),
                arrowprops=dict(arrowstyle="->", color="#2471A3", lw=1.0), fontsize=8, color="#1B4F72", va="center")
    ax.annotate("590 nm amber LED ring\n(60° BF + 20° DF, DR-11)\nJLCPCB FR4 (0 FR4 on Carvera)", xy=(34, 79.0), xytext=(46, 72.0),
                arrowprops=dict(arrowstyle="->", color="#D35400", lw=1.0), fontsize=8, color="#A04000", va="center")
    ax.annotate("Right-angle USB3\ncable exit (-X)", xy=(-29, 25.0), xytext=(-68, 25.0),
                arrowprops=dict(arrowstyle="->", color="#1F618D", lw=1.0), fontsize=8, color="#1F618D", ha="right", va="center")

    ax.set_xlim(-82, 92)
    ax.set_ylim(-10, 170)
    ax.set_xlabel("Local Fu X (mm, optical axis at X = 0)", fontsize=9.5)
    ax.set_ylabel("Height above FRM-BAS deck top Z (mm)", fontsize=9.5)
    ax.set_title("FDR-UPC Optical Stack Section Cutaway (XZ Plane, Bench OA = (887.5, 237.5))", fontsize=11, weight="bold")
    ax.grid(True, alpha=0.22, ls=":")
    ax.legend(loc="lower right", fontsize=7.5, framealpha=0.92)
    plt.tight_layout()
    out = IMG_DIR / "fdr_upc_cutaway.png"
    fig.savefig(out, dpi=160)
    plt.close(fig)
    print(f"Wrote {out}")


def make_fdr_zone() -> None:
    fig, ax = plt.subplots(figsize=(10.0, 6.8), dpi=160)
    ax.set_aspect("equal")

    # FRM-ENC inner walls
    ax.axvline(970, color="#C0392B", lw=2.2, ls="-", label="FRM-ENC inner walls (x=970, y=30)")
    ax.axhline(30, color="#C0392B", lw=2.2, ls="-")
    ax.axvspan(970, 1000, color="#FADBD8", alpha=0.4)
    ax.axhspan(0, 30, color="#FADBD8", alpha=0.4)

    # Neighbouring units
    ax.add_patch(patches.Rectangle((451, 58), 154, 260, fc="#D5DBDB", ec="#566573", lw=1.2, alpha=0.75))
    ax.text(528, 188, "CTS-SPN\n(Layout E)\nmax x=605", ha="center", va="center", fontsize=8.5, color="#2C3E50")

    ax.add_patch(patches.Rectangle((645, 60), 280, 90, fc="#AED6F1", ec="#2471A3", lw=1.4, alpha=0.75))
    ax.text(785, 105, "FDR-TAP (6-lane tape feeders)\nx 645–925, y 60–150, z ≤ 97", ha="center", va="center", fontsize=8.5, color="#154360", weight="bold")

    ax.add_patch(patches.Rectangle((625, 165), 175, 130, fc="#A9DFBF", ec="#1E8449", lw=1.4, alpha=0.75))
    ax.text(712.5, 230, "FDR-TRY (3-bay die trays)\nx 625–800, y 165–295, z ≤ 15.5", ha="center", va="center", fontsize=8.5, color="#145A32", weight="bold")

    ax.add_patch(patches.Rectangle((675, 310), 170, 90, fc="#F9E79F", ec="#B7950B", lw=1.4, alpha=0.75))
    ax.text(760, 355, "ARM-WEE (parked slot 5)\nx 675–845, y 310–460", ha="center", va="center", fontsize=8.5, color="#7D6608", weight="bold")

    # FDR-UPC base plate & circular hood
    ax.add_patch(patches.Rectangle((837.5, 195.0), 100.0, 85.0, fc="#F5B041", ec="#A04000", lw=2.0, alpha=0.85, label="FDR-UPC (x 837.5–937.5, y 195–280)"))
    ax.add_patch(patches.Circle((887.5, 237.5), 39.0, fc="#2E4053", ec="#1B2631", lw=1.4, alpha=0.85))
    ax.add_patch(patches.Circle((887.5, 237.5), 25.0, fc="#85C1E9", ec="#2471A3", lw=1.2, alpha=0.80))
    ax.plot(887.5, 237.5, "+", color="#C0392B", ms=10, mew=2.0)

    # Compact Type P pins & M6 bolts
    ax.plot([862.5, 912.5], [212.5, 262.5], color="white", lw=1.0, ls="--")
    for (px, py, lbl) in [(862.5, 212.5, "L1"), (912.5, 262.5, "L2"), (912.5, 212.5, "M6"), (862.5, 262.5, "M6")]:
        ax.plot(px, py, "o", color="white", mec="black", ms=5.5)
        ax.text(px + (5 if px > 887 else -5), py + (6 if py > 237 else -7), lbl, fontsize=7.5, color="black", weight="bold", ha="center")

    # Clearance callouts
    def dim(x0, y0, x1, y1, txt, tx, ty):
        ax.annotate("", xy=(x1, y1), xytext=(x0, y0), arrowprops=dict(arrowstyle="<->", color="#1B4F72", lw=1.4))
        ax.text(tx, ty, txt, fontsize=8.2, color="#1B4F72", weight="bold", ha="center", va="center",
                bbox=dict(boxstyle="round,pad=0.2", fc="white", ec="#AED6F1", alpha=0.9))

    dim(800.0, 237.5, 837.5, 237.5, "37.5 mm", 818.8, 252.0)
    dim(887.5, 150.0, 887.5, 195.0, "45.0 mm", 914.0, 172.5)
    dim(937.5, 237.5, 970.0, 237.5, "32.5 mm\n(0 dev)", 954.0, 212.0)
    dim(845.0, 280.0, 845.0, 310.0, "30.0 mm", 880.0, 295.0)

    # Inspection pose info box
    ax.text(887.5, 360.0,
            "FDR-UPC Inspection Pose\nOA = (887.5, 237.5), z_deck = 140.0 mm\nARM-INT + PRS-T4N IK: 7/7 PASS\nWall clr ≥ 54.2 mm (59.2 nom)\nJoint margin ≥ 46.1° (47.0° nom)",
            fontsize=8.2, ha="center", va="center",
            bbox=dict(boxstyle="round,pad=0.4", fc="#FEF9E7", ec="#D4AC0D", lw=1.2))

    ax.set_xlim(570, 995)
    ax.set_ylim(10, 405)
    ax.set_xlabel("Bench / Deck X (mm)", fontsize=9.5)
    ax.set_ylabel("Bench / Deck Y (mm)", fontsize=9.5)
    ax.set_title("Feeder (FDR) Zone Layout — FDR-UPC Clearances (All ≥ 30.0 mm, Zero Wall Deviations)", fontsize=11, weight="bold")
    ax.grid(True, alpha=0.22, ls=":")
    ax.legend(loc="lower left", fontsize=8, framealpha=0.92)
    plt.tight_layout()
    out = IMG_DIR / "fdr_upc_fdr_zone.png"
    fig.savefig(out, dpi=160)
    plt.close(fig)
    print(f"Wrote {out}")


if __name__ == "__main__":
    make_cutaway()
    make_fdr_zone()
