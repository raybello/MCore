"""Wafer hand-off seats for the P2 chuck-seating test, read from ``00-program/layout/placements.yaml``.

Plane: [MCORE-264](https://plane.raybello.com/voltpak/browse/MCORE-264/) (SW-ORC Phase 2)

Every station that holds a wafer has a row in the ``handoffs:`` block of ``placements.yaml`` (ICD-03 3.4 seat poses:
deck ``xy``, seat height ``z_s`` above the deck top, paddle heading, approach height ``A``). Test C seats the wafer
on every one of them, so a station added to ``handoffs:`` is tested without touching the script. A cassette row
with a list of ``z_s`` values gives one seat per slot. ``z_s: TBD`` (PRS-CHK) is resolved from the unit's frame
chain in ``placements.yaml`` and the chuck seat height in the unit's design.md.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

from .sources import find_repo_root

PLACEMENTS_REL = "00-program/layout/placements.yaml"
PRS_CHK_DESIGN_REL = "stations/precision-station/units/vacuum-chuck/02-design/design.md"
_PRS_CHK_ZS_RE = re.compile(r"\*\*seat top Z_s\*\*\s*\|\s*\*\*([0-9.]+)\*\*")


@dataclass(frozen=True)
class HandoffSeat:
    """One wafer seat: deck-frame position (deck top = z 0), paddle heading and approach height."""

    station: str
    slot: int | None
    xy_m: tuple[float, float]
    z_s_m: float
    heading_deg: float
    approach_mm: float
    source: str

    @property
    def label(self) -> str:
        return self.station if self.slot is None else f"{self.station} slot {self.slot}"


def _line_of(text: str, needle: str) -> int:
    for idx, line in enumerate(text.splitlines(), start=1):
        if needle in line:
            return idx
    raise KeyError(needle)


def _prs_chk_seat_z_mm(placements: dict[str, Any], repo_root: Path) -> tuple[float, str]:
    """PRS-CHK seat above the deck top = PRS frame z + PRS-CHK z + chuck Z_s (design.md 2.1) - deck top z."""
    design_text = (repo_root / PRS_CHK_DESIGN_REL).read_text(encoding="utf-8")
    m = _PRS_CHK_ZS_RE.search(design_text)
    if not m:
        raise KeyError(f"seat top Z_s row not found in {PRS_CHK_DESIGN_REL}")
    z_chuck = float(m.group(1))
    frame_z = float(placements["frames"]["PRS"]["position"][2])
    unit = placements["units"]["PRS-CHK"]
    if unit.get("frame") != "PRS":
        raise ValueError("PRS-CHK is expected in the PRS frame")
    unit_z = float(unit["position"][2])
    deck = float(placements["bench"]["deck_top_z"])
    line = _line_of(design_text, "**seat top Z_s**")
    src = (
        f"{PLACEMENTS_REL} frames.PRS z {frame_z} + units.PRS-CHK z {unit_z} + "
        f"{PRS_CHK_DESIGN_REL}:{line} Z_s {z_chuck} - deck_top_z {deck}"
    )
    return frame_z + unit_z + z_chuck - deck, src


def load_handoff_seats(repo_root: Path | None = None) -> list[HandoffSeat]:
    """Return every wafer seat in ``placements.yaml`` ``handoffs:`` (one per cassette slot)."""
    root = repo_root or find_repo_root()
    text = (root / PLACEMENTS_REL).read_text(encoding="utf-8")
    data = yaml.safe_load(text)
    seats: list[HandoffSeat] = []
    for station, row in data["handoffs"].items():
        line = _line_of(text, f"  {station}:  {{xy:")
        src = f"{PLACEMENTS_REL}:{line}"
        x_mm, y_mm = (float(v) for v in row["xy"])
        a_raw = row.get("A")
        # Cassette rows give the approach as text ("horizontal entry at Z_s + 2"): take the number after "Z_s +".
        if isinstance(a_raw, (int, float)):
            approach = float(a_raw)
        else:
            m = re.search(r"Z_s\s*\+\s*([0-9.]+)", str(a_raw))
            if not m:
                raise ValueError(f"{station}: cannot read approach height from {a_raw!r}")
            approach = float(m.group(1))
        z_raw = row["z_s"]
        if isinstance(z_raw, list):
            z_list: list[tuple[int | None, float, str]] = [
                (k + 1, float(z), src) for k, z in enumerate(z_raw)
            ]
        elif isinstance(z_raw, (int, float)):
            z_list = [(None, float(z_raw), src)]
        elif station == "PRS-CHK":
            z_mm, z_src = _prs_chk_seat_z_mm(data, root)
            z_list = [(None, z_mm, f"{src}; z_s from {z_src}")]
        else:
            raise ValueError(f"{station}: z_s {z_raw!r} is not resolvable")
        for slot, z_mm, z_src in z_list:
            seats.append(
                HandoffSeat(
                    station=str(station),
                    slot=slot,
                    xy_m=(x_mm * 1e-3, y_mm * 1e-3),
                    z_s_m=z_mm * 1e-3,
                    heading_deg=float(row["heading"]),
                    approach_mm=approach,
                    source=z_src,
                )
            )
    return seats
