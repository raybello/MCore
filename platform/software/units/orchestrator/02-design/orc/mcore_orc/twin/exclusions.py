"""The named simulation exclusions in force, as the SW-UI status bar lists them (PM review round 1 of PR #77).

Exclusions are applied only when the engine is started with `twin_exclusions=[...]`, which only the simulated cell
does (`cli._sim_cell`, SIM_EXCLUSIONS); the default twin and the real cell refuse every one of these moves. Each entry
names the finding, the reason (from twin.yaml or twin/selfcol.py) and what removes it.
"""
from __future__ import annotations

# Every allowance of the PR #77 / #84 era is gone (layout E, ADR-0023, MCORE-38; finding F3 closed by the ARM-WEE fork
# in the twin): arm-self-fold-arm-int-r06, cts-handoff-link4-base, cts-handoff-riser-arm-int (and the CTS staging
# leg it needed), cts-lid-arm-int-neck. The mechanism stays for a future named allowance, which needs the owner.
REMOVED_WHEN: dict[str, str] = {}
CELL_PROVISIONAL: dict[str, dict] = {}
FINDING: dict[str, str] = {}


def describe(twin) -> list[dict]:
    from .selfcol import PROVISIONAL

    out = []
    for name in list(twin.exclusions) + list(twin.self_exclusions):
        src = PROVISIONAL.get(name) or CELL_PROVISIONAL.get(name) or twin.cfg.get("provisional_exclusions", {}).get(name, {})
        out.append({"name": name, "finding": FINDING.get(name, ""), "reason": src.get("reason", ""),
                    "removed_when": REMOVED_WHEN.get(name, "the owning unit resolves the finding"),
                    "simulation_only": True, "real_cell": "refused (the default twin applies no exclusion)"})
    return out


def scoped_anchor_poses(entry: dict) -> list[list[float]]:
    """End poses the allowance is anchored to: park, or every segment end of the station's taught hand-offs."""
    from .. import kinematics as K
    from .. import poses as P
    if entry.get("anchor") == "park":
        return [list(K.PARK_DEG)]
    if entry.get("anchor") == "leg":
        return []
    out = []
    for kind in ("pick", "place"):
        plan = P.wafer_path(entry["station"], kind, None)
        if plan.ok:
            out += [list(s.q[0]) for s in plan.segments] + [list(s.q[-1]) for s in plan.segments]
    return out


_LEGS: dict[str, list] = {}


def fixed_legs(which: str | None = None) -> list[tuple[list[float], list[float]]]:
    """The fixed straight joint legs (inner end, outer end): the park exit / entry leg (the ARM-INT park cradle's
    fixed final leg). The arm reaches the inner end only along its leg; transits are planned to and from the outer
    end. (The CTS-SPN staging leg went with layout E, ADR-0023: the CTS hand-off clears the riser.)"""
    from .. import kinematics as K
    if not _LEGS:
        _LEGS["park"] = [(list(K.PARK_DEG), list(K.PARK_EXIT_DEG))]
    if which is None:
        return [leg for v in _LEGS.values() for leg in v]
    return _LEGS[which]


def on_leg(q_deg, inner, outer, tol_deg: float = 0.05) -> bool:
    """True if q lies on the straight joint segment inner -> outer (either direction), within tol_deg."""
    import numpy as np
    p0 = np.asarray(inner, float)
    d = np.asarray(outer, float) - p0
    v = np.asarray(q_deg, float) - p0
    t = float(np.dot(v, d) / np.dot(d, d))
    if t < -1e-6 or t > 1 + 1e-6:
        return False
    return float(np.max(np.abs(v - t * d))) <= tol_deg


def on_park_exit_leg(q_deg, tol_deg: float = 0.05) -> bool:
    return on_leg(q_deg, *fixed_legs("park")[0], tol_deg)
