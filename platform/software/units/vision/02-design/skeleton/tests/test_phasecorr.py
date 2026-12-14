import pytest

from mcore_vision import synth
from mcore_vision.phasecorr import phase_correlate

ROI = (1224 - 128, 1024 - 128, 256, 256)


@pytest.mark.parametrize("d", [(0.1, 0.0), (1.37, -2.21), (-3.05, 0.48), (7.6, 5.2)])
def test_shift_recovered(d):
    op = synth.Optics(theta_rad=0.0, flip_v=False)
    sc = synth.Scene(synth.cross(5, -3, 60, 8) + synth.micrometer(-40, -30, pitch=20, n=6), texture_amp=0.05)
    ref = synth.render(sc, (0, 0), op, ROI)
    img = synth.render(sc, (d[0] * 0.345, d[1] * 0.345), op, ROI)
    du, dv, peak = phase_correlate(ref, img)
    assert abs(du - d[0]) < 0.03 and abs(dv - d[1]) < 0.03  # 0.03 px = 10 nm
    assert peak > 0.5
