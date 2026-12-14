import numpy as np
import pytest
from shapely.geometry import LineString, Point
from shapely.ops import unary_union

from mcore_cam.board import build_board
from mcore_cam.config import CamConfig
from mcore_cam.gerber import GerberWriter
from mcore_cam.isolation import cross_passes, fiducial_passes, isolation_passes, local_fiducials
from mcore_cam.synth import dft_pad_positions


def two_nets(gap):
    g = GerberWriter()
    g.track([(0, 0), (2000, 0)], 100.0, net="A")
    g.track([(0, 100 + gap), (2000, 100 + gap)], 100.0, net="B")
    return build_board("t", g.text())


@pytest.mark.parametrize("w", [3.0, 5.0, 8.0])
def test_passes_stay_in_channel_and_clear_it(w):
    cfg = CamConfig.from_dict({"scribe": {"line_width_um": w}})
    b = two_nets(400.0)
    passes = isolation_passes(b, cfg)
    cu = b.all_copper
    for p in passes:
        d = np.array([cu.distance(Point(x, y)) for x, y in p.pts])
        assert d.min() >= w / 2 - 0.1          # R06: never closer than w/2 to copper
        assert d.max() <= 20.0 - w / 2 + 0.1   # never beyond the channel
    cleared = unary_union([LineString(p.pts).buffer(w / 2, quad_segs=24) for p in passes])
    channel = cu.buffer(20.0, quad_segs=24).difference(cu)
    missed = channel.difference(cleared)
    assert missed.area / channel.area < 1e-3
    n, _ = cfg.pass_count(20.0)
    assert len({p.k for p in passes}) == n


def test_narrow_gap_fully_cleared():
    cfg = CamConfig()
    b = two_nets(20.0)
    passes = isolation_passes(b, cfg)
    cleared = unary_union([LineString(p.pts).buffer(2.5, quad_segs=24) for p in passes])
    gap = LineString([(1000, 50), (1000, 70)])     # across the 20 um gap, between the nets
    assert cleared.covers(gap.buffer(0.01)) or gap.difference(cleared).length < 0.05


def test_dft_pads_get_50um_channel():
    cfg = CamConfig()
    g = GerberWriter()
    for pin, x, y in dft_pad_positions((0.0, 0.0)):
        g.flash(x, y, "R", (150, 150), net=f"N{pin}", pad=("DFT1", str(pin)))
    b = build_board("t", g.text())
    passes = isolation_passes(b, cfg)
    cu = b.all_copper
    far = max(cu.distance(Point(*p.pts[0])) for p in passes)
    assert far == pytest.approx(50.0 - 2.5, abs=0.2)
    for p in passes:
        assert min(cu.distance(Point(x, y)) for x, y in p.pts) >= 2.4
    loc = local_fiducials(b, cfg)["DFT1"]
    assert loc[0] == pytest.approx((1500.0, -400.0)) and loc[1] == pytest.approx((-1500.0, 400.0))


def test_cross_and_fiducials():
    cfg = CamConfig()
    cp = cross_passes((0.0, 0.0), 200.0, cfg)
    n, _ = cfg.pass_count(20.0)
    assert len(cp) == 2 * n
    xs = np.concatenate([p.pts for p in cp])
    assert np.abs(xs).max() == pytest.approx(200 - 2.5)
    b = two_nets(400.0)
    assert len(fiducial_passes(b, cfg)) == 4 * 2 * n
    assert len(fiducial_passes(b, cfg, include_global=False)) == 0


def test_ring_orientation_and_lengths(tv1_result):
    paths = [p for t in tv1_result.scribe.tiles for p in t.paths]
    assert all(p.length > 0 for p in paths)
    assert {p.kind for p in paths} == {"iso", "fid"}
