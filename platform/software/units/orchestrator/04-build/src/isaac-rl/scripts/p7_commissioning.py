#!/usr/bin/env python3
"""CLI wrapper for Phase 7 B601-DM + ARM-WEE sim-to-real commissioning (MCORE-269).

Plane: [MCORE-269](https://plane.raybello.com/voltpak/browse/MCORE-269/) (SW-ORC Phase 7)

Usage:
    python scripts/p7_commissioning.py template --out .work/bench_template.json
    python scripts/p7_commissioning.py analyze bench_measurements.json \\
        --out-dr .work/dr_calibrated.yaml --out-report .work/commissioning_report.md
"""
from __future__ import annotations

import sys
from pathlib import Path

PKG_ROOT = Path(__file__).resolve().parents[1]
if str(PKG_ROOT) not in sys.path:
    sys.path.insert(0, str(PKG_ROOT))

from mcore_isaac_rl.cli import main  # noqa: E402

if __name__ == "__main__":
    sys.exit(main(["commission", *sys.argv[1:]]))
