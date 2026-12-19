"""GPU-free tests for the Phase 2b camera specs, sensor model, test targets and frame wire format (MCORE-270)."""

from __future__ import annotations

import math

import numpy as np
import pytest

from mcore_isaac_rl.cam_targets import (
    SCRIBE_REFLECTANCE,
    au_reflectance,
    measure_part,
    part_specs,
    registration_errors,
    registration_truth,
    runs_above,
    scribe_contrast,
    stage_axes_deck,
)
from mcore_isaac_rl.camera_spec import (
    UNVERIFIED,
    camera_poses,
    fiducial_spec,
    load_camera_specs,
    plane_mismatches,
)
from mcore_isaac_rl.frame_wire import decode_frame, encode_frame
from mcore_isaac_rl.sensor_model import (
    SensorModel,
    blur,
    box_downsample,
    gaussian_kernel,
    luminance,
    radial_distort_coords,
    to_display_u8,
)


@pytest.fixture(scope="module")
def specs():
    return load_camera_specs()


def test_scope_numbers_from_prs_opt(specs):
    s = specs["cam-scope"]
    assert (s.width_px.value, s.height_px.value, s.pixel_um.value, s.magnification.value) == (2448, 2048, 3.45, 10.0)
    assert s.um_per_px == pytest.approx(0.345)
    assert s.fov_mm == pytest.approx((0.845, 0.707), abs=1e-3)
    assert s.na.value == 0.28 and s.extra["wd_mm"].value == 34.0 and s.wavelength_nm.value == 590
    assert s.psf_sigma_um() == pytest.approx(0.21 * 0.59 / 0.28)
    assert s.full_well_e.value == 10000 and s.fill.value == pytest.approx(0.70)
    assert s.extra["icd06_pixel_size_um"].value == 3.45 and s.extra["icd06_magnification"].value == 10.0
    assert "design.md:" in s.width_px.ref and s.distortion_pct.path.startswith(UNVERIFIED)


def test_up_numbers_from_fdr_upc(specs):
    u = specs["cam-up"]
    assert (u.width_px.value, u.height_px.value, u.pixel_um.value) == (1456, 1088, 3.45)
    assert u.magnification.value == pytest.approx(0.700)
    assert u.um_per_px == pytest.approx(4.929, abs=1e-3)
    assert u.fov_mm == pytest.approx((7.176, 5.362), abs=1e-3)
    assert u.fps.value == 60 and u.dof_um.value == pytest.approx(383.0) and u.distortion_pct.value == 0.1
    assert u.extra["wd_cover_glass_mm"].value == 42.0
    assert u.object_na() == pytest.approx(0.7 / (2 * 8.0 * 1.7))
    assert u.read_noise_e.path.startswith(UNVERIFIED)


def test_spare_is_unverified(specs):
    sp = specs["cam-spare"]
    rows = sp.source_rows()
    assert all(r["source"].startswith(UNVERIFIED) for r in rows if "derived" not in r["quantity"])
    assert sp.bits == 8 and sp.object_na() == 0.05


def test_defocus_blur_matches_dof(specs):
    s = specs["cam-scope"]
    assert s.defocus_sigma_um(0.0) == 0.0
    # at the edge of the quoted DOF (8.8 um full) the geometric blur is ~ the diffraction core
    assert s.defocus_sigma_um(4.4) == pytest.approx(0.5 * 4.4 * 0.28 / math.sqrt(1 - 0.28**2))


def test_plane_vs_repo_table(specs):
    m = {(r["role"], r["quantity"]): r["status"] for r in plane_mismatches(specs)}
    assert m[("cam-scope", "um/px")] == "match" and m[("cam-up", "um/px")] == "match"
    assert m[("cam-up", "WD mm")] == "match" and m[("cam-up", "DOF mm")] == "match"
    assert m[("cam-up", "ICD-06 pixel_size_um")] == "match"  # ICD-06 6.4 set to 3.45 (FDR-UPC-R01), MCORE-270
    assert m[("cam-scope", "ICD-06 fps")] == "info"


def test_poses_and_fiducials():
    p = camera_poses()
    sc, up = p["cam-scope"], p["cam-up"]
    assert sc.target_deck_m == pytest.approx((0.21, 0.65, 0.343))  # PRS frame + H_w in the deck frame
    assert sc.eye_deck_m[2] - sc.target_deck_m[2] == pytest.approx(0.033)
    assert up.target_deck_m == pytest.approx((0.8875, 0.2375, 0.140))
    assert up.target_deck_m[2] - up.eye_deck_m[2] == pytest.approx(25.0 * (1 + 1 / 0.7) * 1e-3)
    assert "UNVERIFIED" in p["cam-spare"].source
    f = fiducial_spec()
    assert (f["global_xy_mm"].value, f["global_arm_um"].value, f["global_line_um"].value) == (24.0, 200.0, 20.0)


def test_reflectances_and_stage_axes():
    assert au_reflectance() == 0.9 and scribe_contrast() == 0.6
    assert SCRIBE_REFLECTANCE() == pytest.approx(0.36)
    a = stage_axes_deck()
    assert a @ np.array([1.0, 0.0]) == pytest.approx([0.0, 1.0], abs=1e-12)  # PRS frame rotated +90 deg


def test_registration_truth_and_errors():
    t = registration_truth((37.0, -21.0), 0.0035)
    w = np.array([[24000.0, 0.0]])
    c = np.array([math.cos(0.0035) * 24000 + 37.0, math.sin(0.0035) * 24000 - 21.0])
    assert t.apply(w)[0] == pytest.approx(-c)  # stage puts the point on the axis at S = -c
    nominal = np.array([[-24000.0, -24000.0], [24000.0, -24000.0], [24000.0, 24000.0], [-24000.0, 24000.0]])
    meas = t.apply(nominal) + np.array([[0.1, 0.0], [0.0, -0.2], [0.0, 0.0], [0.05, 0.05]])
    e = registration_errors(t, nominal, meas, t.tx + 0.01, t.ty, t.theta_rad + 1e-7, 1.0 + 1e-6)
    assert e["max_fiducial_err_um"] == pytest.approx(0.2)
    assert e["fit_dtx_um"] == pytest.approx(0.01) and e["fit_dtheta_urad"] == pytest.approx(0.1)
    assert e["fit_dscale_ppm"] == pytest.approx(1.0)


def test_kernel_blur_downsample():
    assert gaussian_kernel(0.0).tolist() == [1.0]
    k = gaussian_kernel(1.3)
    assert k.sum() == pytest.approx(1.0) and len(k) == 2 * math.ceil(4 * 1.3) + 1
    img = np.zeros((21, 21))
    img[10, 10] = 1.0
    b = blur(img, 1.5)
    assert b.sum() == pytest.approx(1.0) and b[10, 10] < 1.0
    assert np.unravel_index(np.argmax(b), b.shape) == (10, 10)
    assert blur(img, 0.0) is img
    assert box_downsample(np.ones((6, 6)), 1).shape == (6, 6)
    d = box_downsample(np.arange(16.0).reshape(4, 4), 2)
    assert d.tolist() == [[2.5, 4.5], [10.5, 12.5]]


def test_distortion_coords():
    sy, sx = radial_distort_coords(11, 11, 0.0)
    yy, xx = np.mgrid[0:11, 0:11]
    assert np.allclose(sy, yy) and np.allclose(sx, xx)
    sy, sx = radial_distort_coords(11, 11, 0.1)
    assert sx[0, 0] < 0.0  # barrel: the corner samples from outside the frame by 0.1 %
    assert sx[5, 5] == pytest.approx(5.0)


def test_sensor_model_exposure_noise_adc(specs):
    m = SensorModel(specs["cam-scope"], white_level=2.0, supersample=2, noise=False)
    lum = np.full((40, 40), 2.0)
    dn = m.apply(lum)
    assert dn.dtype == np.uint16 and dn.shape == (20, 20)
    assert int(dn[10, 10]) == round(0.70 * 4095)
    m.noise = True
    noisy = m.apply(lum, rng=np.random.default_rng(1)).astype(float)
    # shot noise sqrt(7000 e) + read noise 2.5 e at 4095 / 10000 DN per e
    assert noisy.std() == pytest.approx(math.sqrt(7000 + 2.5**2) * 4095 / 10000, rel=0.25)
    assert m.blur_sigma_px(0.0) == pytest.approx(specs["cam-scope"].psf_sigma_um() / 0.345)
    assert m.blur_sigma_px(20.0) > m.blur_sigma_px(0.0)
    up = SensorModel(specs["cam-up"], white_level=1.0, noise=False)
    out = up.apply(np.ones((30, 40)))
    assert out.shape == (30, 40)  # distortion path (0.1 %) keeps the size
    sp = SensorModel(specs["cam-spare"], white_level=1.0, noise=False)
    assert sp.apply(np.ones((8, 8))).dtype == np.uint8


def test_luminance_and_display():
    rgba = np.zeros((2, 2, 4), np.float32)
    rgba[..., :3] = [0.3, 0.6, 0.9]
    assert luminance(rgba) == pytest.approx(np.full((2, 2), 0.6))
    assert to_display_u8(np.array([[4095, 16]], np.uint16), 12).tolist() == [[255, 1]]


def test_runs_above():
    p = np.array([0, 0, 1, 1, 1, 0, 0, 1, 1, 0], float)
    r = runs_above(p, 0.5)
    assert r == [(1.5, 4.5), (6.5, 8.5)]
    assert runs_above(np.ones(3), 0.5) == [(-0.5, 2.5)]


def _render_part(spec, um_per_px=4.929, w=1456, h=1088, bg=0.03):
    """Box-model render of a part's imaged face (orthographic, bright = reflectance), for the analysis."""
    img = np.full((h, w), bg)
    mm = um_per_px * 1e-3
    yy, xx = np.mgrid[0:h, 0:w]
    x = (xx - (w - 1) / 2) * mm
    y = (yy - (h - 1) / 2) * mm
    for cx, cy, z0, sx, sy, _sz, mat in sorted(spec.boxes_mm, key=lambda b: -b[2]):
        refl = spec.materials[mat][0]
        sel = (abs(x - cx) <= sx / 2) & (abs(y - cy) <= sy / 2)
        img[sel] = refl
    return blur(img, 1.0)


@pytest.mark.parametrize("key", ["die4", "0402", "soic8"])
def test_measure_part_on_box_render(key):
    spec = part_specs()[key]
    res = measure_part(_render_part(spec), key, 4.929, spec)
    assert res["resolved"], res
    for name, f in res["features"].items():
        assert f["measured"] is not None, name
        if name != "leads":
            assert abs(f["error_px"]) <= 1.5, (name, f)
        else:
            assert f["measured"] == 8


def test_measure_part_unknown():
    with pytest.raises(ValueError):
        measure_part(np.zeros((10, 10)), "qfn", 5.0, part_specs()["die4"])


def test_frame_wire_roundtrip():
    msg = encode_frame({"role": "cam-up", "frame_id": 3, "t_glass_ns": 5, "w": 3, "h": 2, "encoding": "gray8"},
                       bytes(range(6)))
    assert msg[:4] == len(msg[4:-6]).to_bytes(4, "big")
    h, p = decode_frame(msg)
    assert h["frame_id"] == 3 and p == bytes(range(6))
    with pytest.raises(ValueError):
        decode_frame(msg[:-1])


def test_rgb_overview_camera(specs):
    from mcore_isaac_rl.sensor_model import apply_rgb

    sp = specs["cam-spare"]
    assert sp.channels == 3 and specs["cam-scope"].channels == 1
    m = SensorModel(sp, supersample=2, noise=False)
    rgba = np.zeros((4, 6, 4), np.uint8)
    rgba[..., 0], rgba[..., 1], rgba[..., 2] = 200, 100, 10
    out = apply_rgb(m, rgba)
    assert out.shape == (2, 3, 3) and out.dtype == np.uint8 and out[0, 0].tolist() == [200, 100, 10]
    m.noise = True
    assert apply_rgb(m, rgba, np.random.default_rng(0)).std() > 0
    m1 = SensorModel(sp, supersample=1, noise=False)
    assert apply_rgb(m1, rgba).shape == (4, 6, 3)


def test_rgb8_wire():
    msg = encode_frame({"role": "cam-spare", "frame_id": 1, "t_glass_ns": 0, "w": 2, "h": 1, "encoding": "rgb8"},
                       bytes(range(6)))
    h, p = decode_frame(msg)
    assert h["encoding"] == "rgb8" and len(p) == 6
    with pytest.raises(ValueError):
        decode_frame(encode_frame({"role": "x", "frame_id": 1, "t_glass_ns": 0, "w": 1, "h": 1, "encoding": "yuv"},
                                  b"\0"))


def test_enclosure_strip_lights():
    from mcore_isaac_rl.camera_spec import enclosure_lights

    front, back = enclosure_lights()
    assert front.length_m == pytest.approx(0.94) and front.width_m == pytest.approx(0.012)
    assert front.centre_deck_m[1] == pytest.approx(0.036) and back.centre_deck_m[1] == pytest.approx(0.814)
    assert front.centre_deck_m[2] == pytest.approx((980.0 - 20.0 - 5.0 - 186.18) * 1e-3)
    assert "design.md:" in front.source and "enc_params.py:" in front.source
