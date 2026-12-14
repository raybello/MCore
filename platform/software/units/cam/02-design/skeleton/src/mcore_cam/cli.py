"""mcore-cam CLI: `mcore-cam <copper.gbr> [--paste p.gbr] [--pos f.pos] [--cam cam.yaml] -o outdir [--preview]`
and `mcore-cam --synth tv0|tv1 -o outdir`."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import yaml

from . import synth
from .pipeline import DrcError, run, write


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="mcore-cam")
    ap.add_argument("copper", nargs="?")
    ap.add_argument("--paste", default="")
    ap.add_argument("--pos", default="")
    ap.add_argument("--cam", default="")
    ap.add_argument("--name", default="board")
    ap.add_argument("--synth", choices=["tv0", "tv1"])
    ap.add_argument("-o", "--out", required=True)
    ap.add_argument("--preview", action="store_true")
    a = ap.parse_args(argv)
    if a.synth:
        sb = synth.tv0() if a.synth == "tv0" else synth.tv1((-12_000.0, 11_000.0))
        name, copper, paste, pos, extra = sb.name, sb.copper, sb.paste, sb.pos, sb.extra
    elif a.copper:
        read = lambda p: Path(p).read_text() if p else ""  # noqa: E731
        name, copper, paste, pos = a.name, read(a.copper), read(a.paste), read(a.pos)
        extra = yaml.safe_load(read(a.cam)) or {}
    else:
        ap.error("give a copper Gerber or --synth")
    try:
        res = run(name, copper, paste, pos, extra)
    except DrcError as e:
        print(f"refused: {e}", file=sys.stderr)
        return 2
    files = write(res, a.out)
    if a.preview:
        from .preview import plot
        plot(res, str(Path(a.out) / "preview.png"))
    s = res.record["scribe"]
    print(f"{name}: {s['paths']} paths, {s['scribe_length_mm']} mm, est {s['time_s']['total']} s -> {files['job']}")
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
