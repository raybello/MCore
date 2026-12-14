import numpy as np
import pytest
from conftest import ROI, f1_spec, true_px

from mcore_vision import synth
from mcore_vision.fiducial import CrossSpec, coarse_locate, locate_cross

NM_PER_PX = 345.0


def test_coarse_locate_finds_cross_anywhere(optics):
    spec = f1_spec(optics)
    for s in [(0.0, 0.0), (40.0, -25.0), (-60.0, 50.0)]:
        img = synth.render(synth.Scene(synth.cross(0, 0, 100, 20)), s, optics, ROI)
        u, v, peak = coarse_locate(img, spec)
        assert np.hypot(*(np.array([u, v]) - true_px(optics, s))) < 1.0
        assert peak > 0.5


def test_bias_over_subpixel_phases_R02(optics):
    """Noiseless: bias vs the true sub-pixel position <= 10 nm p-p (SW-VIS-R02 refined)."""
    spec = f1_spec(optics)
    errs = []
    for f in np.linspace(0.0, 1.0, 9):
        s = (f * 0.345, 0.37 * f * 0.345)
        img = synth.render(synth.Scene(synth.cross(0, 0, 100, 20)), s, optics, ROI)
        r = locate_cross(img, spec)
        errs.append((np.array([r.u, r.v]) - true_px(optics, s)) * NM_PER_PX)
    errs = np.array(errs)
    assert np.ptp(errs, axis=0).max() < 10.0
    assert np.abs(errs).max() < 10.0


@pytest.mark.parametrize("angle_mrad", [-15.0, 8.0])
def test_rotated_cross(optics, angle_mrad):
    spec = f1_spec(optics)
    img = synth.render(synth.Scene(synth.cross(0, 0, 100, 20, angle_rad=angle_mrad * 1e-3)), (3.0, -2.0),
                       optics, ROI)
    r = locate_cross(img, spec)
    assert np.hypot(*(np.array([r.u, r.v]) - true_px(optics, (3.0, -2.0)))) * NM_PER_PX < 10.0


def test_single_frame_noise_floor_R02(optics, rng):
    """At the PRS-OPT photon budget the single-frame algorithm noise is <= 5 nm RMS per axis."""
    spec = f1_spec(optics)
    sc = synth.Scene(synth.cross(0, 0, 100, 20))
    pts = []
    for _ in range(40):
        img = synth.render(sc, (0, 0), optics, ROI, synth.Noise(), rng=rng)
        r = locate_cross(img, spec, guess=tuple(true_px(optics, (0, 0))))
        pts.append((r.u, r.v))
    sd = np.std(pts, axis=0, ddof=1) * NM_PER_PX
    assert sd.max() < 5.0


def test_25_frame_average_meets_20nm_with_sys014_vibration(optics, rng):
    """R02: mean of 25 frames <= 20 nm RMS even with 0.1 um RMS vibration (SYS-014 limit)."""
    spec = f1_spec(optics)
    sc = synth.Scene(synth.cross(0, 0, 100, 20))
    means = []
    for _ in range(12):
        pts = []
        for _ in range(25):
            jit = rng.normal(size=2) * 0.1
            img = synth.render(sc, tuple(jit), optics, ROI, synth.Noise(), rng=rng)
            r = locate_cross(img, spec, guess=tuple(true_px(optics, (0, 0))))
            pts.append((r.u, r.v))
        means.append(np.mean(pts, axis=0))
    sd = np.std(means, axis=0, ddof=1) * NM_PER_PX
    assert sd.max() < 20.0 * 1.6  # 12 samples: 95 % upper bound of an RMS of 20 nm is ~1.6 x
    assert np.sqrt(np.mean(sd**2)) < 32.0


def test_narrow_bright_cross_uses_centroid(optics):
    """Chuck fiducial variant: 4 um bright line (centroid mode, line < 6 sigma)."""
    spec = CrossSpec.from_um(80, 4, optics.um_per_px, dark=False, sigma_um=optics.sigma_um())
    img = synth.render(synth.Scene(synth.cross(0, 0, 80, 4, contrast=0.8)), (1.1, 0.4), optics, ROI)
    r = locate_cross(img, spec)
    assert r.ok
    assert np.hypot(*(np.array([r.u, r.v]) - true_px(optics, (1.1, 0.4)))) * NM_PER_PX < 10.0


def test_global_fiducial_200um(optics):
    spec = CrossSpec.from_um(200, 20, optics.um_per_px, sigma_um=optics.sigma_um())
    roi = (1224 - 400, 1024 - 400, 800, 800)
    img = synth.render(synth.Scene(synth.cross(0, 0, 200, 20)), (5.0, 5.0), optics, roi)
    r = locate_cross(img, spec)
    assert np.hypot(*(np.array([r.u, r.v]) - true_px(optics, (5.0, 5.0), roi))) * NM_PER_PX < 10.0
    su, sv = r.sigma_px()
    assert su >= 0 and sv >= 0
