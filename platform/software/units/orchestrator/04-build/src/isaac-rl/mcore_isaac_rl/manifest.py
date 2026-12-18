"""Canonical Isaac Sim & Isaac Lab migration roadmap (MCORE-261..MCORE-270) and report helpers.

Plane: [MCORE-262](https://plane.raybello.com/voltpak/browse/MCORE-262/) (SW-ORC)
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .config import BenchmarkSummary

PLANE_BROWSE_PREFIX = "https://plane.raybello.com/voltpak/browse/"
EPIC_PLANE_ID = "MCORE-261"


@dataclass(frozen=True)
class PhaseSpec:
    """Single migration phase tracked in Plane under Epic MCORE-261."""

    phase: int
    plane_id: str
    title: str
    rl_generation: str | None = None

    @property
    def plane_url(self) -> str:
        return plane_browse_url(self.plane_id)


def plane_browse_url(plane_id: str) -> str:
    """Return the canonical MCore browse URL for a Plane work item ID (AGENTS.md §2)."""
    if not plane_id.startswith("MCORE-") or not plane_id.removeprefix("MCORE-").isdigit():
        raise ValueError(f"Invalid Plane work item ID: {plane_id!r}")
    return f"{PLANE_BROWSE_PREFIX}{plane_id}/"


PHASE_ROADMAP: tuple[PhaseSpec, ...] = (
    PhaseSpec(0, "MCORE-262", "RBPC native Windows 11 provisioning, compatibility check, 1024-env baseline & ADR-0025"),
    PhaseSpec(1, "MCORE-263", "Automated ADR-0018 CAD-to-USD cell pipeline & reBot B601-DM articulated USD"),
    PhaseSpec(2, "MCORE-264", "PhysX 5 wafer-on-fork slip/tilt/vacuum physics & mcore_twin_native parity"),
    PhaseSpec(3, "MCORE-265", "Realtime RTX camera rigs (PRS-OPT, FDR-UPC, cam-spare) & SW-VIS bridge"),
    PhaseSpec(4, "MCORE-266", "Gen 0-1 CMDP RL arm reach & obstacle-avoiding cell transit environments", "Gen 0-1"),
    PhaseSpec(
        5,
        "MCORE-267",
        "Gen 2-3 CMDP RL wafer-carrying transits, hand-offs & PRS-DCK docking with DR",
        "Gen 2-3",
    ),
    PhaseSpec(6, "MCORE-268", "SW-ORC ONNX policy server + deterministic mcore_twin_native safety shield"),
    PhaseSpec(7, "MCORE-269", "Gen 4 vision-in-the-loop & closed-loop sim-to-real SysID on B601-DM", "Gen 4"),
    PhaseSpec(8, "MCORE-270", "End-to-end TV-1 RL+shield regression benchmark & release evidence"),
)


def default_baseline_json_path() -> Path:
    """Return the repository path to the committed Phase 0 RBPC baseline JSON."""
    return Path(__file__).resolve().parent.parent / "benchmarks" / "p0_rbpc_baseline.json"


def load_baseline_report(path: Path | None = None) -> dict[str, Any]:
    """Load the Phase 0 baseline benchmark JSON file."""
    target = path or default_baseline_json_path()
    return json.loads(target.read_text(encoding="utf-8"))


def validate_baseline_report(payload: dict[str, Any]) -> BenchmarkSummary:
    """Parse and assert all MCORE-262 Phase 0 gates on a benchmark payload."""
    summary = BenchmarkSummary.from_dict(payload)
    if not summary.meets_phase0_criteria():
        raise ValueError(f"Phase 0 benchmark failed criteria: {summary}")
    return summary
