"""Assemble the simulated-run animation of the app's 3D view (SW-UI design §12) from the frames that
`app/e2e/visuals.spec.ts` captured (02-design/img/frames/, not committed) into 02-design/img/ui_sim_run.gif.

Run with the shared CAD venv (Pillow): /Users/raybello/.venvs/mcore-cad/bin/python calcs/make_gif.py
Keeps every 2nd frame, scales to 720 px wide, 8 fps, adaptive palette; prints the frame count and file size.
"""
from __future__ import annotations

import json
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent
IMG = HERE.parent / "img"
FRAMES = IMG / "frames"
OUT = IMG / "ui_sim_run.gif"
WIDTH = 720
STEP = 2
FPS = 8


def main() -> None:
    files = sorted(FRAMES.glob("f*.png"))[::STEP]
    if not files:
        raise SystemExit("no frames: run VISUALS=1 pnpm e2e --project=electron e2e/visuals.spec.ts first")
    frames = []
    for f in files:
        im = Image.open(f).convert("RGB")
        h = round(im.height * WIDTH / im.width)
        frames.append(im.resize((WIDTH, h), Image.LANCZOS).quantize(colors=128, method=Image.Quantize.MEDIANCUT))
    frames[0].save(OUT, save_all=True, append_images=frames[1:], duration=int(1000 / FPS), loop=0, optimize=True)
    meta = json.loads((FRAMES / "meta.json").read_text()) if (FRAMES / "meta.json").exists() else {}
    print(f"{OUT.name}: {len(frames)} frames, {OUT.stat().st_size / 1e6:.2f} MB; capture {meta.get('frames')} frames "
          f"in {meta.get('seconds')} s; view stats {meta.get('stats')}")


if __name__ == "__main__":
    main()
