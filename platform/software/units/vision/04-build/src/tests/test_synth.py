import math

import numpy as np

from mcore_vision import synth


def test_erf_matches_math_erf():
    x = np.linspace(-4, 4, 801)
    ref = np.array([math.erf(v) for v in x])
    assert np.max(np.abs(synth.erf(x) - ref)) < 2e-7
    assert np.allclose(synth.erf(-x), -synth.erf(x))


def test_cross_centre_level_and_background():
    op = synth.Optics(theta_rad=0.0, flip_v=False)
    img = synth.render(synth.Scene(synth.cross(0, 0, 100, 20, contrast=-0.6)), (0, 0), op, (968, 768, 512, 512))
    full = 10000 * 0.7
    assert abs(img[0, 0] - full) < 1e-6 * full  # far from the cross: background
    c = img[256, 256]  # near the axis pixel (1223.5, 1023.5) -> inside the centre square
    assert abs(c - 0.4 * full) < 1e-3 * full  # centre square counted once


def test_sigma_and_matrix():
    op = synth.Optics()
    assert 0.44 < op.sigma_um() < 0.47  # 0.21 lambda/NA = 0.4425 um plus the pixel box
    assert op.sigma_um(10.0) > 1.0  # defocus blurs
    a = op.matrix()
    assert np.isclose(abs(np.linalg.det(a)), 0.345**2)
    assert np.linalg.det(a) < 0  # flipped rows


def test_noise_statistics(rng):
    op = synth.Optics()
    img = synth.render(synth.Scene(), (0, 0), op, (0, 0, 200, 200), synth.Noise(), rng=rng)
    assert img.dtype == np.uint16
    # 7000 e- background: shot noise 84 e- = 34.4 DN
    assert abs(img.mean() - 7000 / 10000 * 4095) < 1.0
    assert 32 < img.std() < 37
