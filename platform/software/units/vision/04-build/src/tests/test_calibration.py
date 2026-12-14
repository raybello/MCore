import numpy as np
from conftest import f1_spec

from mcore_vision import synth
from mcore_vision.calibration import (
    CameraCalibration,
    calibrate_stage_mapping,
    combine,
    combine_sections,
    fit_affine,
    nearest_line_offset,
    nozzle_offset_from_touch,
    pixel_scale_from_micrometer,
    tool_wp_update,
)
from mcore_vision.camera import SimCamera
from mcore_vision.stage import SimStage

WIDE = (0, 1024 - 120, 2448, 240)  # full width, 240 rows around the axis
BAND = (60, 180)  # rows crossing every graduation (short lines span +-87 rows)


def _micro(x0=-400.0, n=9, errors=None, angle=0.0):
    return synth.Scene(synth.micrometer(x0, -30.0, pitch=100.0, n=n, line=3.0, length=60.0, angle_rad=angle,
                                        line_errors=errors))


def test_pixel_scale_single_section_noiseless(optics):
    img = synth.render(_micro(), (0, 0), optics, WIDE)
    f = pixel_scale_from_micrometer(img, BAND, line_px=3 / 0.345, sigma_px=optics.sigma_um() / 0.345)
    assert f.n_lines == 9
    assert abs(f.um_per_px / 0.345 - 1) < 2e-5  # 0.002 %
    assert abs(f.angle_rad - (-3e-3)) < 2e-4 or abs(f.angle_rad - 3e-3) < 2e-4


def test_pixel_scale_with_certificate_errors_R01(optics, rng):
    """+-1 um (k=2) per-line errors, photon noise, 25 sections of the 50 mm scale: <= 0.05 % (k=2)."""
    fits = []
    for _ in range(25):
        err = rng.normal(size=9) * 0.5
        img = synth.render(_micro(errors=err), (rng.uniform(-20, 20), 0.0), optics, WIDE, synth.Noise(), rng=rng)
        fits.append(pixel_scale_from_micrometer(img, BAND, line_px=3 / 0.345))
    s, se = combine_sections(fits)
    assert abs(s / 0.345 - 1) < 5e-4
    assert 2 * se / s < 5e-4


def test_scale_along_v_axis(optics):
    """Scale laid along stage Y appears along image v (second orientation for s_v)."""
    sc = synth.Scene(synth.micrometer(30.0, -300.0, pitch=100.0, n=7, line=3.0, length=60.0, angle_rad=np.pi / 2))
    img = synth.render(sc, (0.0, 0.0), optics, (1224 - 120, 0, 240, 2048))
    f = pixel_scale_from_micrometer(img, BAND, line_px=3 / 0.345, axis="v")
    assert f.n_lines == 7
    assert abs(f.um_per_px / 0.345 - 1) < 5e-5


def test_line_finder_R11(optics):
    img = synth.render(_micro(x0=-412.3), (0, 0), optics, WIDE)
    off_um, _ = nearest_line_offset(img, BAND, 3 / 0.345, 0.345)
    # graduation at chuck x = -12.3 um; on the band centre the camera rotation adds a tiny term
    assert abs(off_um - (-12.3)) < 0.05


def test_fit_affine_exact():
    rng = np.random.default_rng(0)
    a = np.array([[0.345, 0.001], [0.0012, -0.3449]])
    p = rng.uniform(0, 2000, size=(20, 2))
    s = p @ a.T + np.array([10.0, -5.0])
    f = fit_affine(p, s)
    assert np.allclose(f.a, a) and f.rms_um < 1e-9
    d = f.decompose()
    assert d["flip_v"] == 1.0


def test_stage_mapping_rotation_R01(optics):
    """Coarse stage with 5 um (3 sigma) repeatability and 0.43 % scale error: rotation from read-back
    positions to <= 0.05 mrad; magnitude replaced by the micrometer scale."""
    clock = [0.0]
    stage = SimStage(repeat_um=1.67, scale_err=4.3e-3, enc_noise_um=0.02, clock=clock,
                     rng=np.random.default_rng(5))
    roi = (1224 - 560, 1024 - 460, 1120, 920)
    cam = SimCamera(synth.Scene(synth.cross(0, 0, 100, 20)), stage, optics, synth.Noise(), roi, seed=3)
    spec = f1_spec(optics)
    fits = []
    for x0, y0 in [(0, 0), (20, -10), (-15, 25)]:
        stage.move_to(x0, y0)
        fits.append(calibrate_stage_mapping(cam, stage, spec, span_um=100.0, n=5, frames=1,
                                            a_nominal=optics.matrix()))
    cal, info = combine(fits, 0.345, 0.345, cam.serial, optics.axis_px())
    assert abs(cal.theta_rad - optics.theta_rad) < 5e-5
    assert cal.flip_v
    assert abs(info["stage_scale_err_x"] - 4.3e-3) < 1e-3  # the camera sees the stage scale error
    assert np.allclose(cal.matrix(), optics.matrix(), atol=0.345 * 1e-4)


def test_calibration_roundtrip_and_feature_position(tmp_path, optics):
    cal = CameraCalibration("SIM", 0.345, 0.345, optics.theta_rad, True, optics.axis_px(),
                            tool_wp_px={"scribe": (1300.5, 1001.25)}, nozzle_offset_um=(22000.0, 3.0))
    p = tmp_path / "cam-scope.yaml"
    cal.save(p)
    back = CameraCalibration.load(p)
    assert back == cal
    # a feature seen at the axis pixel is already centred
    assert np.allclose(back.feature_stage_position(optics.axis_px(), (10.0, 20.0)), (10.0, 20.0))
    # a feature seen 100 px right of the axis needs a stage move of A @ (c0 - p)
    pos = back.feature_stage_position((optics.axis_px()[0] + 100, optics.axis_px()[1]), (0.0, 0.0))
    assert np.allclose(pos, optics.matrix() @ np.array([-100.0, 0.0]))


def test_tool_wp_update_and_nozzle_offset(optics):
    sc = synth.Scene([synth.Bar(0, 30, 60, 8, np.pi / 2, -0.7), synth.Bar(0, 0, 8, 8, 0, -0.7)], texture_amp=0.03)
    roi = (1224 - 128, 1024 - 128, 256, 256)
    ref = synth.render(sc, (0, 0), optics, roi)
    img = synth.render(sc, (0.4, -0.25), optics, roi)  # tool re-seated 0.47 um away
    wp = tool_wp_update(ref, (128.0, 128.0), img)
    expect = np.array([128.0, 128.0]) + np.linalg.solve(optics.matrix(), [0.4, -0.25])
    # phase correlation on a small tool feature near the window edge: ~30 nm, still << 1 um (ICD-02 2.6)
    assert np.hypot(*(np.array(wp) - expect)) * 345 < 50.0
    assert nozzle_offset_from_touch((1000.0, 500.0), (23000.5, 498.0)) == (22000.5, -2.0)
