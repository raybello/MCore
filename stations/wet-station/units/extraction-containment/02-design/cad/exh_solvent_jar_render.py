#!/usr/bin/env python3
"""Before/after render of the WET-EXH solvent drawer: 400 ml low-form bottle (before) -> 237 ml HDPE jar (after).

Owner decision 2026-12-21 on PR #114 (Plane: [MCORE-61](https://plane.raybello.com/voltpak/browse/MCORE-61/) (PGM-REQ)).
Reads the WET-EXH export at a git ref (default origin/main) and in the worktree, keeps the cabinet drawers, bottles,
caps and level switches, and renders both with the same camera to
stations/wet-station/units/extraction-containment/04-build/img/solvent_jar_before_after.png.

    TMPDIR=$PWD/.work/tmp nice -n 10 /Users/raybello/.venvs/mcore-cad/bin/python \
        stations/wet-station/units/extraction-containment/02-design/cad/exh_solvent_jar_render.py [--before <ref>]
"""
import argparse
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[6]
sys.path.insert(0, str(ROOT / "tools"))
import render as R  # noqa: E402

REL = "stations/wet-station/units/extraction-containment/02-design/cad/export/WET-EXH.step"
OUT = ROOT / "stations/wet-station/units/extraction-containment/04-build/img/solvent_jar_before_after.png"
KEEP = ("drawer_", "bottle_", "cap_", "level_switch_")


def meshes(step: Path):
    parts = [p for p in R.read_step(step) if p.name.startswith(KEEP)]
    out = R.meshes_from_parts(parts, "WET-EXH", R.Materials())
    for m in out:
        if "SOL_waste" in m.name or m.name.endswith("level_switch_SOL"):
            m.look.colour = (0.10, 0.45, 0.85)
        elif "drawer_" in m.name:
            m.look.opacity = 0.35
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--before", default="origin/main")
    a = ap.parse_args()
    with tempfile.TemporaryDirectory(dir=ROOT / ".work") as tmp:
        old = Path(tmp) / "before.step"
        old.write_bytes(subprocess.run(["git", "-C", str(ROOT), "show", f"{a.before}:{REL}"], check=True,
                                       capture_output=True).stdout)
        scenes = [("BEFORE: 400 ml low-form bottle (unsourced)", meshes(old)),
                  ("AFTER: 237 ml HDPE jar, Berlin PLD-06536, float at 200 ml", meshes(ROOT / REL))]
    lo = np.min([R._bbox_of(m)[0] for _, m in scenes], axis=0)
    hi = np.max([R._bbox_of(m)[1] for _, m in scenes], axis=0)
    ims = [R.render(m, R.Camera.named(v, (lo, hi)), size=(900, 600), title=f"{t} · {v}")
           for v in ("iso", "top") for t, m in scenes]
    out = R.sheet(ims, cols=2)
    bar = Image.new("RGB", (out.size[0], 44), (246, 247, 249))
    ImageDraw.Draw(bar).text((16, 12), "WET-EXH chemical cabinet drawers (OX, IOD, SOL). Blue = solvent waste. Jar dia 73.4 x 77.5 mm in the "
                             "79 mm SOL tray; a 10-wafer run fills 100 ml (SAF-HAZ calc 1)", fill=(60, 64, 70), font=R._font(18))
    full = Image.new("RGB", (out.size[0], out.size[1] + 44))
    full.paste(out, (0, 0))
    full.paste(bar, (0, out.size[1]))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    full.save(OUT)
    print(f"wrote {OUT.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
