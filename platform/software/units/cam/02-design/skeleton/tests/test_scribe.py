import numpy as np
import pytest
from shapely.geometry import LineString

from mcore_cam.config import CamConfig
from mcore_cam.isolation import ScribePath
from mcore_cam.scribe import build_scribe_job, checks, order_tile, seam_crossings, tile_paths, touchdown_s, with_overrun


def test_tv1_tiles_inside_fine_stroke(tv1_result):
    job = tv1_result.scribe
    cfg = tv1_result.cfg
    assert job.stats["max_fine_offset_um"] <= cfg.fine_limit_um
    e = cfg.scribe.seam_overlap_factor * cfg.scribe.line_width_um
    for t in job.tiles:
        x0, y0, x1, y1 = t.bounds
        for p in t.paths:
            assert p.pts[:, 0].min() >= x0 - e - 1e-6 and p.pts[:, 0].max() <= x1 + e + 1e-6
            assert p.pts[:, 1].min() >= y0 - e - 1e-6 and p.pts[:, 1].max() <= y1 + e + 1e-6


def test_seam_split_overlaps_and_keeps_direction():
    cfg = CamConfig()
    line = ScribePath(np.array([[100.0, 10.0], [9000.0, 10.0]]), False, "iso")
    tiles = tile_paths([line], cfg, offset=(0.0, 0.0))
    pieces = [p for t in tiles for p in t.paths]
    assert len(pieces) == 2
    a, b = sorted(pieces, key=lambda p: p.pts[0, 0])
    assert a.pts[-1, 0] - b.pts[0, 0] == pytest.approx(2 * 4 * 5.0)   # 2 e of double scribing at the seam
    assert all(p.pts[-1, 0] > p.pts[0, 0] for p in pieces)            # direction kept
    assert seam_crossings([line], cfg.tile_um, 0.0, 0.0) == 1


def test_closed_ring_split_across_seam_and_merge():
    cfg = CamConfig()
    ring = LineString([(4700, 0), (4900, 0), (4900, 100), (4700, 100), (4700, 0)])
    sp = ScribePath(np.asarray(ring.coords), True, "iso")
    tiles = tile_paths([sp], cfg, offset=(0.0, 0.0))
    assert len(tiles) == 2
    assert all(not p.closed for t in tiles for p in t.paths)


def test_ordering_rotates_rings_to_nearest_vertex():
    cfg = CamConfig()
    sq = np.array([[0, 0], [100, 0], [100, 100], [0, 100], [0, 0]], float)
    tiles = tile_paths([ScribePath(sq, True, "iso"), ScribePath(sq + 300, True, "iso")], cfg, offset=(-1000, -1000))
    end = order_tile(tiles[0], (110.0, 110.0))
    first = tiles[0].paths[0]
    assert tuple(first.pts[0]) == (100.0, 100.0) and first.closed
    assert np.allclose(first.pts[0], first.pts[-1])
    assert end == pytest.approx(tuple(tiles[0].paths[1].pts[-1]))


def test_overrun():
    sq = ScribePath(np.array([[0, 0], [100, 0], [100, 100], [0, 100], [0, 0]], float), True, "iso")
    o = with_overrun(sq, 150.0)
    assert tuple(o[-1]) == (100.0, 50.0)
    op = ScribePath(np.array([[0, 0], [1, 0]], float), False, "iso")
    assert with_overrun(op, 10.0) is op.pts


def test_touchdown_and_checks(tv1_result):
    cfg = CamConfig()
    assert 0.05 < touchdown_s(cfg) < 0.2
    job = tv1_result.scribe
    assert checks(job, cfg, is_tv1=True) == []
    bad = CamConfig.from_dict({"scribe": {"force_mN": 30.0, "speed_mm_s": 10.0}})
    msgs = checks(job, bad)
    assert sum(m.startswith("error") for m in msgs) == 2
    slow = CamConfig.from_dict({"tv1_time_warn_h": 0.01, "fine_limit_um": 100.0})
    assert len(checks(job, slow, is_tv1=True)) == 2
    short_tip = CamConfig.from_dict({"tip_life_m": 0.1})
    job2 = build_scribe_job([p for t in job.tiles for p in t.paths][:50], short_tip)
    assert job2.stats["tip_use_fraction"] < 1 or checks(job2, short_tip)


def test_job_stats_consistent(tv1_result):
    s = tv1_result.scribe.stats
    assert s["time_s"]["total"] >= s["time_s"]["scribe"]
    assert s["paths"] == sum(len(t.paths) for t in tv1_result.scribe.tiles)
    job2 = build_scribe_job([p for t in tv1_result.scribe.tiles for p in t.paths], tv1_result.cfg,
                            offset=tv1_result.scribe.grid_offset)
    assert job2.stats["scribe_length_mm"] == pytest.approx(s["scribe_length_mm"], rel=0.02)
