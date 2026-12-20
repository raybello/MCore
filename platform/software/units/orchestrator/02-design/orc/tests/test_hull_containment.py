"""MCORE-266 Step 0b: a static part wholly inside a convex hull is never cleared by the hull's surface distance.

Found by the Isaac Sim Phase 3 parity rerun at geometry 879845c513873fb6 (PR #109 park cradle): parity state 313,
link3 against the ARM-INT C15 spigot under the link6 head. All 390 spigot vertices lie inside the link3 check hull,
so the hull's mesh-to-mesh (surface) distance was 12.85 mm and the twin passed the pair at 11.91 mm while the vendor
link mesh was 2.56 mm from it (rule 10). Python and native alike now test one vertex of every connected component of
the static part against the hull's half-spaces (`validator.inside_hull`); inside means no bound.
"""
import numpy as np
import pytest
import trimesh

from mcore_orc.twin.validator import Twin, component_reps, hull_planes, inside_hull

STATE_313 = {"q": [-145.0762290302765, -156.19795859458046, -51.35127823930877, -68.80292981531682,
                   -0.7487375923750004, -135.00553586501195], "own": "CUR-HOT",
             "arts": {"CTS-SPN.lid": 0.3759518566506934, "CUR-HOT.lid": 1.0},
             "locations": {"fork": "RCK:5", "scribe": "DOCK", "probe": "RCK:2", "dispense": "RCK:3", "nozzle": "RCK:4"}}
SPIGOT = "ARM-INT-C15 park cradle spigot link6"


def _checkers():
    out = ["python"]
    try:
        import mcore_twin_native  # noqa: F401
        out.append("native")
    except ImportError:
        pass
    return out


def test_inside_hull_and_component_reps():
    box = trimesh.creation.box(extents=(10, 10, 10))
    pl = hull_planes(box.vertices)
    m = np.eye(4)
    m[:3, 3] = [100.0, 0, 0]
    assert inside_hull(pl, m, np.array([[101.0, 2.0, -3.0]]))
    assert not inside_hull(pl, m, np.array([[106.0, 0.0, 0.0]]))
    a, b = trimesh.creation.box(extents=(1, 1, 1)), trimesh.creation.box(extents=(1, 1, 1))
    b.apply_translation([50, 0, 0])
    two = trimesh.util.concatenate([a, b])
    soup = np.asarray(two.vertices)[np.asarray(two.faces).reshape(-1)]   # unmerged triangle soup, same shape
    assert len(component_reps(soup, np.arange(len(soup)).reshape(-1, 3))) == 2
    assert len(component_reps(two.vertices, two.faces)) == 2


@pytest.mark.parametrize("checker", _checkers())
def test_part_inside_the_link_check_hull_is_measured(checker):
    tw = Twin(checker=checker)
    s = STATE_313
    tw.sync_tools(s["locations"])
    for a in tw.articulation_values:
        tw.set_articulation(a, s["arts"].get(a, 0.0))
    sb = next(b for b in tw.static if SPIGOT in b.key)
    link3, m = next((b, m) for b, m in tw.placed_moving(s["q"], None, False) if b.name == "link3")
    assert inside_hull(link3.planes, m, sb.reps_world())          # the case: the spigot is inside the hull
    vendor = tw._vendor_distance("link3", m, sb)[0]
    r = tw.check_path([s["q"]], None, False, s["own"])             # native when checker == "native"
    p = next(p for p in r.min_by_pair if p.a == "link3" and SPIGOT in p.b)
    assert vendor < p.rule_mm
    assert p.distance_mm <= round(vendor, 2) + 0.011 and p.status != "ok"
