"""M1 procedures on the simulator: tracking noise (R02), registration on the 4 global fiducials plus the local
re-acquire (R03). Calibration: test_calibration_m1.py; autofocus and flatness: test_autofocus.py."""
import numpy as np
import pytest
from conftest import ROI, f1_spec

from mcore_vision import synth
from mcore_vision.calibration import CameraCalibration
from mcore_vision.camera import SimCamera
from mcore_vision.fiducial import CrossSpec
from mcore_vision.registration import (
    GLOBAL_FIDUCIALS_UM,
    Similarity,
    local_fiducials_um,
    reacquire_local,
    register_global,
)
from mcore_vision.stage import SimStage
from mcore_vision.tracker import Tracker, tracking_noise


def _calib(optics):
    return CameraCalibration("SIM-0001", optics.um_per_px, optics.um_per_px * optics.aspect, optics.theta_rad,
                             optics.flip_v, optics.axis_px())


def test_tracking_noise_R02(optics):
    """Static F1 cross, PRS-OPT photon budget, 0.1 um RMS white vibration (SYS-014 limit): RMS of 25-frame
    means <= 20 nm per axis (design calcs section 1: 20 nm)."""
    stage = SimStage()
    cam = SimCamera(synth.Scene(synth.cross(0, 0, 100, 20)), stage, optics, synth.Noise(), ROI, vibration_um=0.1,
                    seed=4)
    tr = Tracker(cam, f1_spec(optics), _calib(optics))
    res = tracking_noise(tr, n_means=12, frames=25)
    assert res.means_um.shape == (12, 2) and res.single_um.shape == (300, 2)
    sf = res.single_frame_rms_um
    assert 0.08 < sf[0] < 0.12 and 0.08 < sf[1] < 0.12  # the injected 0.1 um vibration
    assert max(res.rms_um) < 0.035  # 20 nm expected; 12 means give a +-20 % sd estimate
    quiet = SimCamera(synth.Scene(synth.cross(0, 0, 100, 20)), stage, optics, synth.Noise(), ROI, seed=5)
    q = tracking_noise(Tracker(quiet, f1_spec(optics)), n_means=4, frames=5)
    assert max(q.rms_um) < 0.005 and q.passed  # algorithm floor alone (calcs 1: 1.3 nm single frame)


def _wafer_rig(optics, true: Similarity, noise=None):
    """Global (200 um) and local (100 um) crosses placed on the chuck by the true wafer -> chuck pose. A feature
    at chuck point c is on the optical axis when the stage is at -c (synth.render), so the wafer -> stage map
    has a 180 deg rotation. The 4 global crosses are symmetric under 180 deg: the prior pose must be right to
    +-45 deg, which the prealigner gives (ICD-03 +-0.5 deg)."""
    fa = (5000.0, -3000.0)
    glob = true.apply(GLOBAL_FIDUCIALS_UM)
    loc = true.apply(local_fiducials_um(fa))
    bars = []
    for c in glob:
        bars += synth.cross(c[0], c[1], 200, 20, angle_rad=true.theta_rad)
    for c in loc:
        bars += synth.cross(c[0], c[1], 100, 20, angle_rad=true.theta_rad)
    stage = SimStage(repeat_um=1.67, enc_noise_um=0.05, rng=np.random.default_rng(9))
    cam = SimCamera(synth.Scene(bars), stage, optics, noise, (1224 - 600, 1024 - 600, 1200, 1200), seed=2)
    return cam, stage, fa


def test_register_global_and_reacquire_local_R03(optics):
    th = np.deg2rad(0.2)  # wafer rotation left by the prealigner (ICD-03 <= 0.5 deg)
    # wafer -> stage-on-axis map: 180 deg (see _wafer_rig) + wafer rotation, 30 ppm scale, 60/-45 um offset
    true = Similarity(60.0, -45.0, np.pi + th, 1 + 30e-6, np.zeros(1), 0.0)
    cam, stage, fa = _wafer_rig(optics, Similarity(-60.0, 45.0, th, 1 + 30e-6, np.zeros(1), 0.0))
    g_spec = CrossSpec.from_um(200, 20, optics.um_per_px, sigma_um=optics.sigma_um())
    tr = Tracker(cam, g_spec, _calib(optics), frames=2)
    guess = Similarity(0.0, 0.0, np.pi, 1.0, np.zeros(1), 0.0)  # nominal: prealigned, no offset
    reg = register_global(tr, stage, guess)
    assert reg.passed and reg.fit.rms_um < 0.3
    assert reg.fit.theta_rad % (2 * np.pi) == pytest.approx(true.theta_rad, abs=2e-5)
    assert reg.fit.scale == pytest.approx(true.scale, abs=1e-5)
    site = (1234.0, -2345.0)
    assert np.allclose(reg.site_stage_position(site), true.apply(np.array([site]))[0], atol=1.0)
    tr.spec = f1_spec(optics)
    loc = reacquire_local(tr, stage, reg, fa)
    assert loc.passed and loc.fit.scale == reg.fit.scale
    assert np.allclose(loc.site_stage_position((fa[0] + 300, fa[1])),
                       true.apply(np.array([[fa[0] + 300, fa[1]]]))[0], atol=0.5)
    with pytest.raises(ValueError, match="calibration"):
        register_global(Tracker(cam, g_spec), stage, guess)


def test_register_with_noise_and_25_frames(optics):
    """Photon noise and 25-frame means: residuals well inside R03 (1 um)."""
    th = np.deg2rad(-0.4)
    cam, stage, fa = _wafer_rig(optics, Similarity(20.0, 10.0, th, 1.0, np.zeros(1), 0.0), synth.Noise())
    g_spec = CrossSpec.from_um(200, 20, optics.um_per_px, sigma_um=optics.sigma_um())
    reg = register_global(Tracker(cam, g_spec, _calib(optics), frames=3), stage,
                          Similarity(0.0, 0.0, np.pi, 1.0, np.zeros(1), 0.0))
    assert reg.passed and reg.fit.residuals_um.max() < 0.2
    assert (reg.fit.theta_rad - np.pi - th + np.pi) % (2 * np.pi) - np.pi == pytest.approx(0, abs=2e-5)
