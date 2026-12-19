"""MCORE-271: the twin never passes a link pair whose vendor mesh is under the rule.

Before: the link's first check was a hull grown radially from its centroid (enclosing neither the ARM-INT point model
nor the vendor mesh), and the vendor mesh was measured only at the park cradle once the spheres were under the rule.
Parity state 220 of Isaac Sim Phase 3 (MCORE-265): link2 to the C13 tie rod passed at 11.12 mm on the spheres while
the vendor mesh was in contact.
"""
import numpy as np
import pytest
import trimesh

from mcore_orc import kinematics as K
from mcore_orc.twin import linkmodel
from mcore_orc.twin.selfcol import DATA as VENDOR
from mcore_orc.twin.validator import Twin

STATE_220 = {"q": [-149.70386628843875, -165.1814151858556, -40.51762989224218, -95.88458190865202,
                    71.28704533316792, -155.88596810364191], "tool": "fork", "wafer": False, "own": "FDR",
             "arts": {"CUR-HOT.lid": 1.0}, "locations": {"fork": "FLANGE", "scribe": "DOCK", "probe": "RCK:2",
                                                         "dispense": "RCK:3", "nozzle": "RCK:4"}}
TIE_ROD = "ARM-INT|part:ARM-INT-C13 park cradle tie-rod link3 (COTS, simplified)"


@pytest.fixture(scope="module")
def twin():
    return Twin()


@pytest.fixture(scope="module")
def twin_220():
    """The cell of state 220: the ARM-INT park cradle of PR #84 had a tie-rod under its link3 head. MCORE-240 Step 0
    (option A') moved the support outboard, so the old rod (M6, axis at deck (564.29, 265.714), deck z 1 to 395.83,
    ARM-INT CAD of PR #84) is put back as a cradle part to keep this regression on the case that found it."""
    from mcore_orc.twin.geometry import Part, load_cell, tess_deviation
    geo = load_cell()
    rod = trimesh.creation.cylinder(radius=3.0, height=394.83, sections=32)
    rod.apply_translation([564.29, 265.714, 186.18 + 1.0 + 394.83 / 2])
    v = np.asarray(rod.vertices, float)
    geo.parts.append(Part("ARM-INT", TIE_ROD.split(":", 1)[1], v, np.asarray(rod.faces, np.int64), tess_deviation(v),
                          "test"))
    return Twin(geo=geo)


def test_cache_is_current():
    z = np.load(linkmodel.DATA)
    assert str(z["hash"]) == linkmodel.inputs_hash(), "run python -m mcore_orc.twin.linkmodel"


@pytest.mark.parametrize("ln", linkmodel.LINKS)
def test_check_hull_encloses_both_models(ln):
    lm = linkmodel.load()
    hull = trimesh.Trimesh(lm[f"{ln}::hull_v"], lm[f"{ln}::hull_f"])
    n = hull.face_normals
    o = hull.vertices[hull.faces[:, 0]]
    vendor = np.load(VENDOR)[f"{ln}::v"].astype(float)
    ico = linkmodel._icosphere_verts(K.link_points()[ln])
    for pts in (vendor, ico):
        signed = np.einsum("pfk,fk->pf", pts[:, None, :] - o[None], n)
        assert signed.max() <= 1e-6          # every point on the inner side of every hull face
    assert float(lm[f"{ln}::gap"]) >= float(lm[f"{ln}::dev"])


def test_vendor_contact_is_refused(twin_220):
    twin = twin_220
    s = STATE_220
    twin.sync_tools(s["locations"])
    for a in twin.articulation_values:
        twin.set_articulation(a, s["arts"].get(a, 0.0))
    r = twin.check_pose(s["q"], s["tool"], s["wafer"], s["own"])
    p = next(p for p in r.min_by_pair if p.a == "link2" and p.b == TIE_ROD)
    m = next(m for b, m in twin.placed_moving(s["q"], s["tool"], s["wafer"]) if b.name == "link2")
    sb = next(b for b in twin.static if b.key == TIE_ROD)
    vendor = twin._vendor_distance("link2", m, sb)[0]
    assert vendor < p.rule_mm
    assert p.status != "ok" and not r.ok
    assert p.distance_mm <= round(vendor, 2) + 0.011


def test_passing_link_pairs_clear_on_the_vendor_mesh(twin):
    """Random poses: every link pair the twin passes (not a box-gap bound) clears its rule on the vendor mesh."""
    rng = np.random.default_rng(271)
    lo, hi = np.degrees(K.Q_LO), np.degrees(K.Q_HI)
    twin.sync_tools({"fork": "FLANGE", "scribe": "DOCK", "probe": "RCK:2", "dispense": "RCK:3", "nozzle": "RCK:4"})
    for a in twin.articulation_values:
        twin.set_articulation(a, 0.0)
    statics = {b.key: b for b in twin.static}
    checked = 0
    for i in range(40):
        q = list(np.clip(np.array(K.PARK_DEG) + rng.normal(0, 30, 6), lo, hi)) if i % 2 else list(rng.uniform(lo, hi))
        r = twin.check_pose(q, "fork", True)
        placed = {b.name: m for b, m in twin.placed_moving(q, "fork", True)}
        for p in r.min_by_pair:
            if p.a.startswith("link") and p.b in statics and p.status == "ok" and not p.bound and p.rule_mm > -1e8:
                assert twin._vendor_distance(p.a, placed[p.a], statics[p.b])[0] >= p.rule_mm - 1e-9, (q, p)
                checked += 1
    assert checked > 50
