"""M1 calibration procedures (SW-VIS-R01, build-plan B3): pixel scale over many micrometer sections, rotation
over many grid locations, the calibration file."""
import numpy as np
import pytest
from conftest import f1_spec

from mcore_vision import synth
from mcore_vision.calibration import (
    CameraCalibration,
    MicrometerCertificate,
    build_calibration,
    calibrate_pixel_scale,
    calibrate_rotation,
    rotation_model_sigma_rad,
)
from mcore_vision.camera import SimCamera
from mcore_vision.stage import SimStage

WIDE = (0, 1024 - 120, 2448, 240)
BAND = (60, 180)


def _scale_rig(optics, errors=None, noise=None, seed=0, axis="u"):
    n = 501  # 50 mm of 0.1 mm divisions
    if axis == "u":
        bars = synth.micrometer(-400.0, -30.0, n=n, line=3.0, length=60.0, line_errors=errors)
        roi = WIDE
    else:
        bars = synth.micrometer(30.0, -400.0, n=n, line=3.0, length=60.0, angle_rad=np.pi / 2, line_errors=errors)
        roi = (1224 - 120, 0, 240, 2048)
    stage = SimStage(repeat_um=1.0, enc_noise_um=0.05, rng=np.random.default_rng(seed))
    cam = SimCamera(synth.Scene(bars), stage, optics, noise, roi, seed=seed)
    return cam, stage


def test_pixel_scale_25_sections_uncorrected_R01(optics):
    """+-1 um (k = 2) line errors not known to the software: 25 sections give <= 0.05 % at k = 2 (calcs 2)."""
    rng = np.random.default_rng(7)
    err = rng.normal(size=501) * 0.5
    cam, stage = _scale_rig(optics, err, synth.Noise(), seed=3)
    r = calibrate_pixel_scale(cam, stage, BAND, 3 / 0.345, n_sections=25, section_step_um=-2000.0, frames=1)
    assert len(r.sections_um_per_px) == 25 and r.axis == "u"
    # calcs section 2 assumed 8 lines per frame (0.077 % per section); the band used here holds 9 (Sxx = 60 x 100^2)
    assert r.model_frac == pytest.approx(0.5 / np.sqrt(6.0e5) / 5, rel=1e-6) and r.model_frac < 0.077e-2 / 5
    assert abs(r.um_per_px / 0.345 - 1) < r.expanded_frac
    assert r.passed and r.expanded_frac < 0.04e-2
    assert np.std(r.residuals_um) == pytest.approx(0.5, rel=0.25)  # residuals show the per-line scatter


def test_pixel_scale_with_certificate_corrections(optics):
    """Per-line certificate values remove the line errors: the result is then exact to the image noise."""
    rng = np.random.default_rng(8)
    err = rng.normal(size=501) * 0.5
    cam, stage = _scale_rig(optics, err)
    cert = MicrometerCertificate(sigma_line_um=0.05, corrections_um={k: float(e) for k, e in enumerate(err)})
    r = calibrate_pixel_scale(cam, stage, BAND, 3 / 0.345, n_sections=5, section_step_um=-2000.0, frames=1,
                              cert=cert)
    assert abs(r.um_per_px / 0.345 - 1) < 2e-5
    assert np.abs(r.residuals_um).max() < 0.01


def test_pixel_scale_along_v(optics):
    cam, stage = _scale_rig(optics, axis="v")
    r = calibrate_pixel_scale(cam, stage, BAND, 3 / 0.345, axis="v", n_sections=3, section_step_um=-2000.0,
                              frames=1)
    assert abs(r.um_per_px / 0.345 - 1) < 5e-5 and r.axis == "v"


def test_certificate_defaults():
    c = MicrometerCertificate()
    assert c.systematic_frac == pytest.approx(4e-5)  # 0.004 %, calcs section 2
    assert list(c.line_position_um(np.array([0, 3]))) == [0.0, 300.0]


def test_rotation_model_matches_calcs():
    # calcs section 3: +-250 um 5 x 5 grid, 50 nm encoder noise -> 0.040 mrad, 0.085 um ripple -> 0.068 mrad
    assert rotation_model_sigma_rad(250, 5, 0.05) * 1e3 == pytest.approx(0.040, abs=5e-4)
    assert rotation_model_sigma_rad(250, 5, 0.085) * 1e3 == pytest.approx(0.068, abs=5e-4)


def test_rotation_over_locations_and_calibration_file(optics, tmp_path):
    spec = f1_spec(optics)
    clock = [0.0]
    stage = SimStage(repeat_um=1.67, scale_err=4.3e-3, enc_noise_um=0.01, clock=clock,
                     rng=np.random.default_rng(2))
    cam = SimCamera(synth.Scene(synth.cross(0, 0, 100, 20)), stage, optics, None, (1224 - 300, 1024 - 300, 600, 600))
    locs = np.array([[-20.0, -20.0], [20.0, -20.0], [20.0, 20.0], [-20.0, 20.0]])
    rot = calibrate_rotation(cam, stage, spec, locs, 0.345, 0.345, span_um=40.0, n=3,
                             a_nominal=optics.matrix(), read_noise_um=0.01)
    assert abs(rot.theta_rad - 3e-3) < 0.1e-3
    assert rot.theta_per_location_rad.shape == (4,) and np.isfinite(rot.model_ratio)
    assert rot.stage_scale_err[0] == pytest.approx(4.3e-3, abs=3e-4)
    assert rot.expanded_rad == pytest.approx(2 * rot.sd_rad / 2)
    cam_u, st_u = _scale_rig(optics)
    su = calibrate_pixel_scale(cam_u, st_u, BAND, 3 / 0.345, n_sections=3, section_step_um=-2000.0, frames=1)
    cam_v, st_v = _scale_rig(optics, axis="v")
    sv = calibrate_pixel_scale(cam_v, st_v, BAND, 3 / 0.345, axis="v", n_sections=3, section_step_um=-2000.0,
                               frames=1)
    cal = build_calibration(su, sv, rot, "SIM-0001", optics.axis_px(), fine=rot)
    assert np.allclose(cal.matrix(), optics.matrix(), rtol=0, atol=2e-5)
    assert np.allclose(cal.a_fine, optics.matrix(), atol=2e-5)
    assert "k=2" in cal.notes
    cal.save(tmp_path / "cam-scope.yaml")
    back = CameraCalibration.load(tmp_path / "cam-scope.yaml")
    assert back.id == cal.id and np.allclose(back.matrix(), cal.matrix())
