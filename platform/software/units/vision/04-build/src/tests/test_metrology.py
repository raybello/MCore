import numpy as np
import pytest

from mcore_vision import synth
from mcore_vision.metrology import gap, line_width, scribe_defects, vernier_readout
from mcore_vision.partpose import part_pose


@pytest.mark.parametrize("w_um", [10.0, 20.0, 50.0])
def test_gap_width_R05(w_um):
    """Scribed gap (dark line) of 10-200 um: bias <= 0.5 um, repeat <= 0.15 um with photon noise."""
    op = synth.Optics(theta_rad=0.0, flip_v=False)
    sc = synth.Scene([synth.Bar(0.0, 0.0, 300.0, w_um, np.pi / 2, -0.8)])
    roi = (1224 - 200, 1024 - 100, 400, 200)
    rng = np.random.default_rng(int(w_um))
    ws = []
    for _ in range(10):
        img = synth.render(sc, (0.0, 0.0), op, roi, synth.Noise(), rng=rng)
        r = gap(img, 199.5, w_um / 0.345, 0.345)
        ws.append(r.width_um)
    assert abs(np.mean(ws) - w_um) < 0.5
    assert np.std(ws, ddof=1) < 0.15
    assert r.n_rows == 200


def test_bright_trace_width():
    op = synth.Optics(theta_rad=0.0, flip_v=False)
    sc = synth.Scene([synth.Bar(3.0, 0.0, 300.0, 20.0, np.pi / 2, 0.5)])
    img = synth.render(sc, (0.0, 0.0), op, (1224 - 200, 1024 - 100, 400, 200))
    r = line_width(img, 199.5 + 3 / 0.345, 20 / 0.345, 0.345, dark=False)
    assert abs(r.width_um - 20.0) < 0.05


def test_stubs_raise():
    with pytest.raises(NotImplementedError):
        vernier_readout(np.zeros((4, 4)), 10.0, 9.9)
    with pytest.raises(NotImplementedError):
        scribe_defects(np.zeros((4, 4)), 20.0, 0.345)
    with pytest.raises(NotImplementedError):
        part_pose(np.zeros((4, 4)), "0402", (0.0, 0.0), 5.0)
    with pytest.raises(ValueError):
        part_pose(np.zeros((4, 4)), "QFN-32", (0.0, 0.0), 5.0)
