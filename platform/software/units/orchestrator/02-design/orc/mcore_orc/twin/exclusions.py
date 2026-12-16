"""The named simulation exclusions in force, as the SW-UI status bar lists them (PM review round 1 of PR #77).

Exclusions are applied only when the engine is started with `twin_exclusions=[...]`, which only the simulated cell
does (`cli._sim_cell`, SIM_EXCLUSIONS); the default twin and the real cell refuse every one of these moves. Each entry
names the finding, the reason (from twin.yaml or twin/selfcol.py) and what removes it.
"""
from __future__ import annotations

REMOVED_WHEN = {
    "park-departure-arm-int": "park cradle PR (new PARK_DEG clear of the riser)",
    "wet-handoff-link3-p04": "park cradle PR (P04 removed)",
    "cts-handoff-riser-arm-int": "CTS-SPN layout change (PGM-REQ, after F9 study): the deck layout study that follows "
                                 "PR #77 (candidate: swap CTS-SPN with CUR-HOT)",
    "park-rest-p04-arm-int-r06": "park cradle PR (new PARK_DEG clear of the riser)",
    "cts-lid-arm-int-neck": "the twin carries the ARM-WEE fork geometry in the flange frame (SW-ORC design Q5, finding "
                            "F3): then the CTS raised-lid pair is checked at its 10 mm rule",
    "arm-self-fold-arm-int-r06": "ARM-INT re-teaches park (ARM-INT-R06; proposed [0, -62.5, -45, 70, 0, 0] deg) and "
                                 "SW-ORC re-plans the stored transits (PM decision 2026-12-15, finding F9)",
    "cts-handoff-link4-base": "ARM-INT / CTS-SPN re-teach the CTS hand-off so link4 keeps 5 mm from the arm base "
                              "(routed with the ARM-INT park change, PM decision 2026-12-15, finding F9)",
}
CELL_PROVISIONAL = {
    "park-rest-p04-arm-int-r06": {
        "bodies": ["link4"], "parts": ["ARM-INT-P04 park rest"], "near_deg": 3.0, "anchor": "park",
        "reason": "at the ARM-INT park [0, -75, -10, 70, 0, 0] deg the forearm (link4) rests on the printed park rest "
                  "ARM-INT-P04 by design (vendor mesh 0.0 mm, ARM-INT design 6.2 passive drop). The arm structure is a "
                  "hard collision body (owner direction 2026-12-15); the simulation accepts link4 on P04 only within "
                  "3 deg of park; every other body and every other pose keeps the 10 mm rule",
    },
    "park-departure-arm-int": {
        "bodies": ["link4", "link5", "link6", "tool-none", "tool-fork", "tool-docking", "fork-neck", "fork-tines"],
        "parts": ["ARM-INT-C01 riser tube", "ARM-INT-P01 riser top plate", "ARM-INT-P04 park rest"],
        "anchor": "leg", "leg": "park", "max_penetration_mm": 1.0,
        "reason": "at the ARM-INT park [0, -75, -10, 70, 0, 0] deg the forearm rests on P04 and the changer, fork neck "
                  "and tines hang 1-9 mm beside the riser tube C01 and top plate P01; every way off park brings them "
                  "into C01 / P01 / P04 (exact geometry) until about 20 deg from park. The arm leaves and enters park "
                  "only on one fixed straight joint leg park <-> PARK_EXIT (park + [0, 5, -25, -10, 0, 0] deg); the "
                  "simulation accepts only these bodies against C01 / P01 / P04, only on that leg, with the worst "
                  "penetration bounded at 1.0 mm (checked and logged at start-up); off the leg, including other poses "
                  "near park, every rule applies; the wafer is never excused",
    },
    "wet-handoff-link3-p04": {
        "bodies": ["link3"], "parts": ["ARM-INT-P04 park rest"], "near_deg": 0.0, "anchor": "handoff",
        "station": "WET-BNC",
        "reason": "on the taught WET-BNC hand-off the upper arm (link3) passes 9.04 mm from the printed park rest "
                  "ARM-INT-P04 (exact geometry), under the 10 mm arm-structure rule (amber, refused in every mode). "
                  "The simulation accepts only link3 against P04, only on the WET-BNC hand-off segments",
    },
    "cts-handoff-riser-arm-int": {
        "bodies": ["link6", "tool-fork", "fork-neck", "link3", "link4"],   # fork-neck: the fork's own neck (5.75 mm)
        "parts": ["ARM-INT-C01 riser tube", "ARM-INT-P01 riser top plate", "ARM-INT-P04 park rest"],
        "near_deg": 3.0, "anchor": "handoff", "station": "CTS-SPN", "leg": "cts-stage", "max_penetration_mm": 1.0,
        "reason": "the taught CTS-SPN hand-off (approach q [91.2, -133.9, -26.3, 36.7, 31.2, 159.5] deg) puts link6 and "
                  "the fork into the riser tube C01 (-0.7 mm) and top plate P01 (-0.39 mm), the fork into the park rest "
                  "P04 (-0.32 mm), the fork neck within 5.75 mm of C01 and link3 / link4 within 1.8-5.3 mm of P04 (exact geometry, lid raised). The F9 study "
                  "(MCORE-240) found no re-teach, fork change or local coater move that fixes it. The simulation "
                  "accepts only these bodies (link6, the fork and its neck, link3, link4) against C01 / P01 / P04, "
                  "only on the CTS-SPN hand-off segments, within 3 deg of their end poses, and on the fixed straight "
                  "CTS staging leg CTS_STAGE <-> CTS approach (CTS_STAGE = approach + [-6.1, 8.0, -5.6, 1.1, 7.5, 0.6] "
                  "deg; transits plan to and from CTS_STAGE, never into the pocket), worst penetration bounded at "
                  "1.0 mm (checked and logged at start-up); the wafer keeps the full rule (102.4 mm from C01 on the "
                  "leg); every other pair keeps its rule",
    },
}
FINDING = {"park-rest-p04-arm-int-r06": "F10", "cts-handoff-riser-arm-int": "F11", "wet-handoff-link3-p04": "F10", "park-departure-arm-int": "F10", "cts-lid-arm-int-neck": "F3", "arm-self-fold-arm-int-r06": "F9", "cts-handoff-link4-base": "F9"}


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


CTS_STAGE_DELTA = (-6.1, 8.0, -5.6, 1.1, 7.5, 0.6)   # deg, PM decision 2026-12-15 (PR #77)
_LEGS: dict[str, list] = {}


def fixed_legs(which: str | None = None) -> list[tuple[list[float], list[float]]]:
    """The fixed straight joint legs (inner end, outer end): the park exit / entry leg and the CTS-SPN staging leg.
    The arm reaches the inner end only along its leg; transits are planned to and from the outer end."""
    from .. import kinematics as K
    from .. import poses as P
    if not _LEGS:
        _LEGS["park"] = [(list(K.PARK_DEG), list(K.PARK_EXIT_DEG))]
        ends = []
        for kind, pick_end in (("place", False), ("pick", True)):
            plan = P.wafer_path("CTS-SPN", kind, None)
            if plan.ok:
                q = plan.segments[-1].q[-1] if pick_end else plan.segments[0].q[0]
                if not any(max(abs(a - b) for a, b in zip(q, e)) < 0.05 for e in ends):
                    ends.append(list(q))
        _LEGS["cts-stage"] = [(e, [a + d for a, d in zip(e, CTS_STAGE_DELTA)]) for e in ends]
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
