#!/usr/bin/env python3
"""Before/after renders of the ARM-ATC placement fix (MCORE-246), same camera, from the unit CAD exports.

Plane: [MCORE-246](https://plane.raybello.com/voltpak/browse/MCORE-246/) (ARM-ATC).
Scene: ARM-INT export (riser, park cradle, B601-DM link boxes in the new park pose, its untilted reference master)
placed per placements.yaml, plus ARM-ATC.step at the old entry (retired park [0, -75, -10, 70, 0, 0]) and at the new
entry from arm_atc_park_placement.py. Writes 00-program/layout/img/arm_atc_park_before_after.png.

    TMPDIR=$PWD/.work/tmp nice -n 10 /Users/raybello/.venvs/mcore-cad/bin/python \
        00-program/layout/calcs/arm_atc_park_renders.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import render as R  # noqa: E402
import arm_atc_park_placement as P  # noqa: E402
from mcore import load_yaml  # noqa: E402

OUT = ROOT / "00-program/layout/img/arm_atc_park_before_after.png"


def main() -> int:
    pl = load_yaml(ROOT / "00-program/layout/placements.yaml")
    units = pl.get("units", pl)
    mats = R.Materials()
    arm = units["ARM-INT"]
    arm_m = R.transform(arm["position"], arm.get("rotation", [0, 0, 0]))
    arm_parts = R.read_step(ROOT / "stations/arm-station/units/arm-integration/02-design/cad/export/ARM-INT.step")
    base = R.meshes_from_parts(arm_parts, "ARM-INT", mats, arm_m)
    for m in base:                      # see-through arm boxes, so a master inside them stays visible
        if "B601-DM" in m.name or "master" in m.name:
            m.look.opacity = 0.30
    atc_parts = R.read_step(P.ATC_DIR / "cad/export/ARM-ATC.step")

    old_pos, old_rot = P.OLD_ENTRY
    new_pos, new_rot, _ = P.placement(__import__("json").loads(
        (P.ARM_CALCS / "data/park.json").read_text())["q_deg"])
    scenes = []
    for label, pos, rot in (("BEFORE: retired park [0,-75,-10,70,0,0]", old_pos, old_rot),
                            ("AFTER: park [-147.5,-80,-30,-8,-8,-90]", new_pos, new_rot)):
        atc = R.meshes_from_parts(atc_parts, "ARM-ATC", mats, R.transform(pos, rot))
        for m in atc:
            m.look.colour = (0.86, 0.18, 0.16) if label.startswith("BEFORE") else (0.10, 0.62, 0.30)
        scenes.append((label, pos, base + atc))
    lo = np.min([R._bbox_of(s[2])[0] for s in scenes], axis=0)
    hi = np.max([R._bbox_of(s[2])[1] for s in scenes], axis=0)
    ims = []
    for view in ("iso", "iso-left"):
        for label, pos, meshes in scenes:
            cam = R.Camera.named(view, (lo, hi))
            ims.append(R.render(meshes, cam, size=(900, 640), title=f"{label} · {view}",
                                caption=f"ARM-ATC interface T at bench ({pos[0]:.1f}, {pos[1]:.1f}, {pos[2]:.1f}) mm"))
    out = R.sheet(ims, cols=2)
    bar = Image.new("RGB", (out.size[0], 44), (246, 247, 249))
    ImageDraw.Draw(bar).text((16, 12), "MCORE-246: ARM-ATC master (red = old entry, green = new) on the ARM-INT export in the seated park; "
                             "arm = translucent ARM-INT link boxes, ARM-INT reference master translucent", fill=(60, 64, 70), font=R._font(18))
    full = Image.new("RGB", (out.size[0], out.size[1] + 44))
    full.paste(out, (0, 0))
    full.paste(bar, (0, out.size[1]))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    full.save(OUT)
    print(f"wrote {OUT.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
