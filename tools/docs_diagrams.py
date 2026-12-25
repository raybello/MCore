"""Export design figures as SVG from their original plotting routines for Pages."""
from pathlib import Path
import runpy
import sys
from unittest.mock import patch

import matplotlib

matplotlib.use("Agg")
from matplotlib.figure import Figure

ROOT = Path(__file__).resolve().parents[1]
SOURCES = (
    "electronics/units/power-safety/02-design/cad/diagrams.py",
    "electronics/units/station-io-board/02-design/cad/diagrams.py",
    "software/units/orchestrator/02-design/calcs/diagrams.py",
    "process/units/recipes/02-design/calcs/prc_visuals.py",
)
save = Figure.savefig


def export(figure, filename, **kwargs):
    relative = Path(filename).relative_to(ROOT).with_suffix(".svg")
    target = ROOT / "docs/generated/diagrams" / relative
    target.parent.mkdir(parents=True, exist_ok=True)
    save(figure, target, metadata={"Date": None}, **kwargs)
    target.write_text("\n".join(line.rstrip() for line in target.read_text().splitlines()) + "\n")


if __name__ == "__main__":
    # The unit scripts normally overwrite PNGs in their stage directories.
    with patch.object(Figure, "savefig", export), patch.object(sys, "argv", [__file__]):
        for script in SOURCES:
            with matplotlib.rc_context({"svg.hashsalt": "MCore"}):
                runpy.run_path(str(ROOT / "platform" / script), run_name="__main__")
