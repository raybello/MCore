"""MCore SW-ORC Isaac Sim & Isaac Lab RL configuration and manifest package.

Plane: [MCORE-262](https://plane.raybello.com/voltpak/browse/MCORE-262/) (SW-ORC)
ADR: ``00-program/decisions/ADR-0025-isaac-sim-rl-arm-motion.md``

Pure-Python metadata, runtime configuration, hard safety-shield invariants, and
benchmark telemetry validation. Intentionally requires no GPU or Omniverse runtime
so Linux/macOS CI executes full unit tests cleanly.
"""

from .config import (
    DEFAULT_RBPC_CONFIG,
    HARD_SAFETY_INVARIANT,
    BenchmarkSummary,
    RbpcRuntimeConfig,
    SafetyShieldInvariant,
)
from .manifest import (
    EPIC_PLANE_ID,
    PHASE_ROADMAP,
    PhaseSpec,
    load_baseline_report,
    plane_browse_url,
    validate_baseline_report,
)

__all__ = [
    "BenchmarkSummary",
    "DEFAULT_RBPC_CONFIG",
    "EPIC_PLANE_ID",
    "HARD_SAFETY_INVARIANT",
    "PHASE_ROADMAP",
    "PhaseSpec",
    "RbpcRuntimeConfig",
    "SafetyShieldInvariant",
    "load_baseline_report",
    "plane_browse_url",
    "validate_baseline_report",
]
