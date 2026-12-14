import numpy as np
import pytest

from mcore_vision.registration import GLOBAL_FIDUCIALS_UM, fit_similarity, local_fiducials_um


def test_global_similarity_R03():
    rng = np.random.default_rng(2)
    tx, ty, th, sc = 1234.5, -876.0, np.deg2rad(0.4), 1 + 30e-6  # 0.4 deg (ICD-03 +-0.5 deg), 30 ppm thermal
    c, s = np.cos(th), np.sin(th)
    dst = GLOBAL_FIDUCIALS_UM @ (sc * np.array([[c, -s], [s, c]])).T + [tx, ty]
    meas = dst + rng.normal(size=dst.shape) * 0.33  # 1 um 3-sigma fiducial location
    fit = fit_similarity(GLOBAL_FIDUCIALS_UM, meas)
    assert abs(fit.tx - tx) < 1.0 and abs(fit.ty - ty) < 1.0
    assert abs(fit.theta_rad - th) < 3e-5
    assert abs(fit.scale - sc) < 3e-5
    # predicted site positions anywhere in the 50 x 50 field within 1 um
    sites = rng.uniform(-25000, 25000, size=(50, 2))
    err = fit.apply(sites) - (sites @ (sc * np.array([[c, -s], [s, c]])).T + [tx, ty])
    assert np.abs(err).max() < 1.0
    assert np.allclose(fit.inverse_apply(fit.apply(sites)), sites)
    assert fit.rms_um < 1.0


def test_local_rigid_two_fiducials():
    f = local_fiducials_um((5000.0, -3000.0))
    assert np.allclose(f[0] - f[1], [3000.0, -800.0])
    th = 1e-3
    c, s = np.cos(th), np.sin(th)
    dst = f @ np.array([[c, -s], [s, c]]).T + [10.0, 20.0]
    fit = fit_similarity(f, dst, fix_scale=True)
    assert abs(fit.theta_rad - th) < 1e-9 and fit.scale == 1.0


def test_needs_two_points():
    with pytest.raises(ValueError):
        fit_similarity(np.zeros((1, 2)), np.zeros((1, 2)))
