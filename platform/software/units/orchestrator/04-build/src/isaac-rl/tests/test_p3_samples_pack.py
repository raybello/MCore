"""Phase 3 (MCORE-265): covering radii of the point models (the lower-bound guarantee) and the twin pack."""

import json
import math

import numpy as np
import pytest

from mcore_isaac_rl import surface_samples as S
from mcore_isaac_rl import twin_pack as P
from mcore_isaac_rl.cell_spec import compute_transits_geometry_hash
from mcore_isaac_rl.sources import find_repo_root
from mcore_isaac_rl.twin_rules import TWIN_YAML_REL, load_twin_rules


def _box(lo, hi):
    x0, y0, z0 = lo
    x1, y1, z1 = hi
    v = np.array([[x0, y0, z0], [x1, y0, z0], [x1, y1, z0], [x0, y1, z0],
                  [x0, y0, z1], [x1, y0, z1], [x1, y1, z1], [x0, y1, z1]], float)
    f = np.array([[0, 2, 1], [0, 3, 2], [4, 5, 6], [4, 6, 7], [0, 1, 5], [0, 5, 4], [1, 2, 6], [1, 6, 5],
                  [2, 3, 7], [2, 7, 6], [3, 0, 4], [3, 4, 7]])
    return v, f


def _surface_points(v, f, n, rng):
    a, b, c = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]
    area = np.linalg.norm(np.cross(b - a, c - a), axis=1)
    i = rng.choice(len(f), n, p=area / area.sum())
    u, w = rng.random(n), rng.random(n)
    flip = u + w > 1
    u[flip], w[flip] = 1 - u[flip], 1 - w[flip]
    return a[i] + (b[i] - a[i]) * u[:, None] + (c[i] - a[i]) * w[:, None]


def test_cover_radius_cases():
    a = np.array([[0.0, 0, 0]])
    eq = S.cover_radius(a, np.array([[1.0, 0, 0]]), np.array([[0.5, math.sqrt(3) / 2, 0]]))
    assert eq[0] == pytest.approx(1 / math.sqrt(3))
    obt = S.cover_radius(a, np.array([[10.0, 0, 0]]), np.array([[5.0, 0.5, 0]]))
    assert obt[0] == pytest.approx(10 / math.sqrt(2))
    deg = S.cover_radius(a, np.array([[2.0, 0, 0]]), np.array([[1.0, 0, 0]]))
    assert deg[0] <= 2.0


@pytest.mark.parametrize("sampler", ["mesh", "edges"])
def test_samples_cover_the_surface(sampler):
    rng = np.random.default_rng(1)
    v, f = _box((0, 0, 0), (40, 3, 25))          # long slivers once triangulated
    if sampler == "mesh":
        p, r = S.sample_mesh(v, f, 0.75)
        assert r.max() <= 0.75 + 1e-12
        x = _surface_points(v, f, 4000, rng)
    else:
        p, r = S.sample_edges(v, f, 0.5)
        assert r.max() <= 0.25 + 1e-12
        e = np.array([[0, 1], [1, 2], [0, 4], [6, 7], [0, 2]])
        t = rng.random((4000, 1))
        k = rng.integers(0, len(e), 4000)
        x = v[e[k, 0]] + (v[e[k, 1]] - v[e[k, 0]]) * t
    d = np.linalg.norm(x[:, None, :] - p[None, :, :], axis=2)
    assert np.all((d - r[None, :]).min(1) <= 1e-9)     # every surface point is inside some sample's radius


def test_grouping_levels_cover_members():
    rng = np.random.default_rng(2)
    p = rng.random((3000, 3)) * 40
    r = rng.random(3000) * 0.3
    g = S.group_points(p, r, 8.0)
    assert g.start[-1] == len(p) and g.sub0[-1] == len(g.sub_centre)
    for k in range(len(g.sub_centre)):
        m = slice(g.start[k], g.start[k + 1])
        assert np.all(np.linalg.norm(g.points[m] - g.sub_centre[k], axis=1) + g.radius[m] <= g.sub_radius[k] + 1e-9)
    for gi in range(g.n_groups):
        m = slice(g.start[g.sub0[gi]], g.start[g.sub0[gi + 1]])
        assert np.all(np.linalg.norm(g.points[m] - g.centre[gi], axis=1) + g.radius[m] <= g.group_radius[gi] + 1e-9)


def test_spheres_and_wafer():
    c, r = S.sphere_points(np.array([[1.0, 2.0, 3.0, 0.5], [0, 0, 0, 9.3]]))
    assert r.tolist() == pytest.approx([1.0 / 0.93, 10.0])
    v, f = S.wafer_prism(0.55)
    assert v[:, 2].max() == pytest.approx(0.55) and v[:, 1].max() == pytest.approx(47.29)
    assert np.linalg.norm(v[:, :2], axis=1).max() >= 50.0


def _mini_pack(path, rules, meta):
    v, f = _box((0, 0, 0), (10, 10, 10))
    lv, lf = _box((-5, -5, -5), (5, 5, 5))
    arrays = {
        "pack_meta": np.array(json.dumps(meta)),
        "static_meta": np.array(json.dumps([{"key": "U", "unit": "U", "station": "U", "part": "", "deviation": 0.1,
                                             "structure": False, "mount": False, "cradle": False,
                                             "articulation": None}])),
        "s0::v": v, "s0::f": f,
        "moving_meta": np.array(json.dumps([
            {"name": "link1", "kind": "link", "frame": "fr1", "deviation": 0.0},
            {"name": "tool-fork", "kind": "tool", "frame": "flange", "deviation": 0.0},
            {"name": "wafer", "kind": "wafer", "frame": "paddle", "deviation": 0.0}])),
        "m:link1::spheres": np.array([[0, 0, 0, 5.0], [10, 0, 0, 5.0]]), "m:link1::aabb": lv,
        "m:tool-fork::v": lv, "m:tool-fork::f": lf,
        "self_meta": np.array(json.dumps({"links": ["base_link", "link1"], "tool_bodies": ["tool-fork"],
                                          "mounted_on": {}})),
        "v:base_link::v": lv, "v:base_link::f": lf, "v:base_link::dev": np.array(0.2),
        "v:link1::v": lv, "v:link1::f": lf, "v:link1::dev": np.array(0.3),
        "band_box": np.array([[0, 0, 0], [1, 1, 1.0]]), "walls": np.array(json.dumps({"x": [0, 1]})),
        "kin::scalars": np.array(json.dumps({"flange_z6": 0.05})), "kin::mount": np.eye(4),
        "kin::fixed": np.stack([np.eye(4)] * 6), "kin::zsign": np.ones(6, np.int32), "kin::q_lo": -np.ones(6),
        "kin::q_hi": np.ones(6),
    }
    np.savez(path, **arrays)


def test_twin_pack_load_check_and_cache(tmp_path):
    root = find_repo_root()
    rules = load_twin_rules(root)
    good = {"twin_yaml_sha16": P._lf_sha16(root / TWIN_YAML_REL),
            "geometry_hash16": compute_transits_geometry_hash(root)[1]}
    path = tmp_path / "pack.npz"
    _mini_pack(path, rules, good)
    pk = P.load_twin_pack(path, rules=rules, repo_root=root, radius=1.0)
    names = [m.name for m in pk.moving]
    assert names == ["link1", "tool-fork", "wafer", "base_link~v", "link1~v", "link1~f"]
    assert pk.model("link1~f").model == "vendorface" and pk.model("link1~f").groups.radius.max() <= 0.75 + 1e-9
    assert pk.model("wafer").aabb_verts[:, 2].max() == pytest.approx(float(rules.wafer_t_max.value))
    assert pk.model("link1~v").model == "vendor" and pk.model("link1~v").deviation == pytest.approx(0.3)
    assert pk.model("link1").groups.radius.max() == pytest.approx(5.0 / 0.93)
    assert list(tmp_path.glob("samples_*.npz"))
    again = P.load_twin_pack(path, rules=rules, repo_root=root, radius=1.0)      # from the cache
    assert [m.name for m in again.moving] == names
    np.testing.assert_allclose(again.model("tool-fork").groups.points, pk.model("tool-fork").groups.points)
    stale = tmp_path / "stale.npz"
    _mini_pack(stale, rules, dict(good, geometry_hash16="0000000000000000"))
    with pytest.raises(P.StalePackError):
        P.load_twin_pack(stale, rules=rules, repo_root=root)
