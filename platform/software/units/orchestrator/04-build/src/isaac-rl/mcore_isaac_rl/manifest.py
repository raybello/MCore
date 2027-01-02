"""Canonical Isaac Sim & Isaac Lab migration roadmap (MCORE-261..MCORE-270) and report helpers.

Plane: [MCORE-262](https://plane.raybello.com/voltpak/browse/MCORE-262/),
[MCORE-263](https://plane.raybello.com/voltpak/browse/MCORE-263/) (SW-ORC)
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

    phase: str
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


# Ordered in execution sequence matching Plane Epic MCORE-261 and ADR-0025 verbatim.
PHASE_ROADMAP: tuple[PhaseSpec, ...] = (
    PhaseSpec("P0", "MCORE-262", "Provisioning & ADR-0025 (RBPC native Windows 11, 1024-env smoke baseline)"),
    PhaseSpec("P1", "MCORE-263", "CAD-to-USD pipeline & articulated 30-unit cell"),
    PhaseSpec("P2", "MCORE-264", "PhysX 5 wafer-on-fork slip/tilt, vacuum & B601-DM dynamics"),
    PhaseSpec(
        "P2b",
        "MCORE-270",
        "Realtime RTX camera simulation (PRS-OPT, FDR-UPC, cam-spare) & SW-ORC/SW-VIS bridge",
    ),
    PhaseSpec("P3", "MCORE-265", "Hard safety constraints, GPU clearance engine & CMDP"),
    PhaseSpec("P4", "MCORE-266", "Isaac Lab training harness, Gen 0-4 curriculum & full DR", "Gen 0-4"),
    PhaseSpec("P5", "MCORE-267", "Model registry, generation versioning & reproducibility manifests"),
    PhaseSpec("P6", "MCORE-268", "Independent validation harness, 10k MC stress & C++ twin parity"),
    PhaseSpec(
        "P7",
        "MCORE-269",
        "Runtime safety shield, SW-ORC/SW-UI pure-NumPy integration & sim-to-real commissioning",
    ),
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
