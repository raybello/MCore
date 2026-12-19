"""Repository paths. SW-ORC reads the same placements, CAD exports and unit models as tools/assemble_cell.py."""
from __future__ import annotations

import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def repo_root() -> Path:
    """The MCore checkout (MCORE_ROOT overrides): the first parent that holds plan.md and 00-program/."""
    env = os.environ.get("MCORE_ROOT")
    if env:
        return Path(env)
    for p in HERE.parents:
        if (p / "plan.md").exists() and (p / "00-program").is_dir():
            return p
    raise FileNotFoundError("MCore repository root not found; set MCORE_ROOT")


def text_bytes(path: Path) -> bytes:
    """A text file's bytes with CRLF line ends as LF, so a hash is the same on a Windows checkout (git
    core.autocrlf=true) as on Linux and macOS (RBPC, MCORE-265: the raw hash sent the twin to the GLB fork)."""
    return Path(path).read_bytes().replace(b"\r\n", b"\n")


def placements() -> Path:
    return repo_root() / "00-program" / "layout" / "placements.yaml"


def units_registry() -> Path:
    return repo_root() / "00-program" / "units.yaml"


def arm_points() -> Path:
    """ARM-INT collision point cloud of the B601-DM links (ARM-INT design, calcs/data)."""
    return (repo_root() / "stations/arm-station/units/arm-integration/02-design/calcs/data/b601dm_collision_points.csv")


def fork_export() -> Path:
    """ARM-WEE fork as designed (ADR-0018 export in its own frame Fm; MCORE-34): the twin's fork body (finding F3)."""
    return repo_root() / "stations/arm-station/units/wafer-end-effector/02-design/cad/export/ARM-WEE.glb"


def iob_sim_dir() -> Path:
    """FW-IO host simulator package (PR #74): the IOB driver contract."""
    return repo_root() / "platform/firmware/units/io-firmware/02-design/sim"


def import_iob_sim():
    """Import mcore_iob_sim from the FW-IO unit folder (installed or from the checkout)."""
    try:
        import mcore_iob_sim
    except ImportError:
        sys.path.insert(0, str(iob_sim_dir()))
    import mcore_iob_sim

    return mcore_iob_sim
