"""MCORE-266 Step 0b: validate_plan checks the carried tool on rack and dock couple / release.

Finding of PR #109 (ARM-INT park cradle, MCORE-240): a cradle column at deck (626, 312) stood 3.5 mm from the fork in
rack slot 5, so the fork carried on the couple lift came to 0 mm (rule 10), yet every plan passed: `Cell.validate_plan`
checked the whole tool path in its starting state (flange empty, the tool in the rack). Now the segments after the
"dock" segment are checked in the state after the change (couple: the tool on the flange, no racked copy; release:
the flange empty, the tool standing in its slot), with the Python and the native checker alike.

The obstacle here is a 6 mm cube at the lowest point of the carried tool at the top of the lift: only the carried
tool can reach it (the racked tool is 60 mm lower, the empty changer is a tool length above it).
"""
from types import SimpleNamespace

import numpy as np
import pytest
import trimesh

from mcore_orc import poses as P
from mcore_orc.cell import Cell, tool_change_phases

LOCS = {"fork": "RCK:5", "scribe": "DOCK", "probe": "RCK:2", "dispense": "RCK:3", "nozzle": "RCK:4"}
CUBE = "ARM-INT|part:ARM-INT-T01 test block (MCORE-266 0b)"
CASES = [("RCK:5", "fork"), ("RCK:2", "probe"), ("PRS-DCK", "scribe")]


def _checkers():
    out = ["python"]
    try:
        import mcore_twin_native  # noqa: F401
        out.append("native")
    except ImportError:
        pass
    return out


def _cube_at_tool_tip(where: str, tool: str):
    """A 6 mm cube at the lowest vertex of `tool` on the flange at the end of the couple lift."""
    from mcore_orc.twin.validator import Twin
    tw = Twin(checker="python")
    q = P.tool_path(where, "couple").segments[-1].q[-1]
    pts = [(m[:3, :3] @ b.local_verts.T).T + m[:3, 3]
           for b, m in tw.placed_moving(q, tool, False) if b.kind == "tool"]
    pts = np.vstack(pts)
    return pts[np.argmin(pts[:, 2])]


def _twin(checker: str, centre):
    from mcore_orc.twin.geometry import Part, load_cell, tess_deviation
    from mcore_orc.twin.validator import Twin
    geo = load_cell()
    box = trimesh.creation.box(extents=(6.0, 6.0, 6.0))
    box.apply_translation(centre)
    v = np.asarray(box.vertices, float)
    geo.parts.append(Part("ARM-INT", CUBE.split(":", 1)[1], v, np.asarray(box.faces, np.int64), tess_deviation(v),
                          "test"))
    return Twin(geo=geo, checker=checker)


def _validate(twin, plan, tool, locs):
    cell = SimpleNamespace(twin=twin, _motion_cache={}, model=None)
    return Cell.validate_plan(cell, plan, {}, tool=tool, locs=locs)


def _as_plain(plan):
    """The same segments under a name that is not a tool path: checked in the starting state throughout (the old
    behaviour of validate_plan for every plan)."""
    return P.PathPlan("plain " + plan.name, plan.station, plan.tool, list(plan.segments))


def test_phases_split_at_the_dock_segment():
    plan = P.tool_path("RCK:2", "couple")
    idx = next(i for i, s in enumerate(plan.segments) if s.label.startswith("dock"))
    ph = tool_change_phases(plan, None, LOCS)
    assert [t for t, _ in ph[: idx + 1]] == [None] * (idx + 1)
    assert all(t == "probe" and loc["probe"] == "FLANGE" for t, loc in ph[idx + 1:])
    held = dict(LOCS, probe="FLANGE")
    rel = tool_change_phases(P.tool_path("RCK:2", "release"), "probe", held)
    assert all(t == "probe" and loc["probe"] == "FLANGE" for t, loc in rel[: idx + 1])
    assert all(t is None and loc["probe"] == "RCK:2" for t, loc in rel[idx + 1:])
    dock = tool_change_phases(P.tool_path("PRS-DCK", "couple"), None, LOCS)
    assert dock[-1][0] == "scribe" and dock[-1][1]["scribe"] == "FLANGE"
    # one half of a tool path, as the engine runs it (`_validated_move`): its own state throughout
    half = P.PathPlan("couple RCK:2 lift..", "RCK:2", "none", plan.segments[idx + 1:])
    assert tool_change_phases(half, "probe", held) == [("probe", held)] * len(half.segments)
    with pytest.raises(ValueError):
        tool_change_phases(P.tool_path("RCK:1", "couple"), None, LOCS)          # nothing in slot 1
    with pytest.raises(ValueError):
        tool_change_phases(plan, None, held)                                     # probe already on the flange


@pytest.mark.parametrize("checker", _checkers())
@pytest.mark.parametrize("where,tool", CASES)
def test_carried_tool_is_checked_on_the_couple_lift(checker, where, tool):
    twin = _twin(checker, _cube_at_tool_tip(where, tool))
    plan = P.tool_path(where, "couple")
    old = _validate(twin, _as_plain(plan), None, LOCS)
    assert old.ok, "the obstacle must be invisible to the starting-state check (the PR #109 case)"
    new = _validate(twin, plan, None, LOCS)
    assert not new.ok and new.status == "red"
    assert any(v.b == CUBE for v in new.violations), [(v.a, v.b) for v in new.violations][:5]


@pytest.mark.parametrize("checker", _checkers())
@pytest.mark.parametrize("where,tool", CASES)
def test_release_checks_the_approach_carrying_and_the_lift_empty(checker, where, tool):
    """Release runs the couple geometry the other way: the approach carries the tool (the block at the top of the
    path is hit), and on the lift the flange is empty while the released tool stands in its place (drawn in the
    scene, so the arm leaving it is checked against it)."""
    from mcore_orc.twin.validator import CheckResult
    twin = _twin(checker, _cube_at_tool_tip(where, tool))
    at = "DOCK" if where == "PRS-DCK" else where
    held = dict(LOCS, **{tool: "FLANGE"})
    unit = twin.cfg["tool_units"][tool]["unit"]
    plan = P.tool_path(where, "release")
    r = _validate(twin, plan, tool, held)
    if where != "PRS-DCK":  # the dock lift leaves to the front, 34 mm from the side entry: the block is off its path
        assert not r.ok and any(v.b == CUBE and v.a.startswith(("tool", "fork")) for v in r.violations)
    seen = []
    orig = twin.check_path

    def spy(path, tool=None, **kw):
        seen.append((tool, unit in twin.absent))
        return CheckResult(True, "ok")
    twin.check_path = spy
    try:
        _validate(twin, plan, tool, held)
    finally:
        twin.check_path = orig
    idx = next(i for i, s in enumerate(plan.segments) if s.label.startswith("dock"))
    assert seen[: idx + 1] == [(tool, True)] * (idx + 1)            # carried, not in its place
    assert seen[idx + 1:] == [(None, False)] * (len(plan.segments) - idx - 1)   # left in its place, flange empty
    assert held[tool] == "FLANGE" and at in LOCS.values()
