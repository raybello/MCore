import numpy as np

from mcore_vision import synth
from mcore_vision.autofocus import autofocus, gaussian_peak, sharpness
from mcore_vision.camera import SimCamera
from mcore_vision.stage import SimStage


def test_sharpness_peaks_in_focus():
    op = synth.Optics()
    sc = synth.Scene(synth.cross(0, 0, 100, 20) + synth.micrometer(-300, 60, n=7))
    roi = (1224 - 200, 1024 - 200, 400, 400)
    m = [sharpness(synth.render(sc, (0, 0), op, roi, defocus_um=z)) for z in (-8, -4, 0, 4, 8)]
    assert int(np.argmax(m)) == 2


def test_gaussian_peak_exact():
    z = np.linspace(-5, 5, 11)
    m = np.exp(-((z - 0.37) ** 2) / 8)
    assert abs(gaussian_peak(z, m, 7) - 0.37) < 1e-9


def test_autofocus_repeat_and_time_R04():
    """30 runs from random offsets within +-30 um: 3-sigma repeat <= 1 um with the fine-stage Z repeat
    (PRS-FST-R03 0.5 um 3-sigma) included; time <= 5 s at 75 fps and 30 ms move+settle per step."""
    rng = np.random.default_rng(7)
    op = synth.Optics()
    sc = synth.Scene(synth.cross(0, 0, 100, 20) + synth.micrometer(-300, 60, n=7))
    errs, times = [], []
    for i in range(30):
        stage = SimStage(repeat_um=0.5 / 3, rng=np.random.default_rng(100 + i))
        focus = rng.uniform(-30, 30)
        cam = SimCamera(sc, stage, op, synth.Noise(), (1224 - 128, 1024 - 128, 256, 256), focus_z_um=focus,
                        seed=i)
        res = autofocus(cam, stage, z_center=0.0, search_um=34.0)
        errs.append(stage.true_position()[2] - focus)
        times.append(res.time_s(1 / 75, 0.030))
    assert 3 * np.std(errs, ddof=1) <= 1.0
    assert abs(np.mean(errs)) < 0.3
    assert max(times) <= 5.0


# ---------------------------------------------------------------- flatness map (PRS-OPT-R16, decision 33)
import pytest  # noqa: E402

from mcore_vision.autofocus import (  # noqa: E402
    fit_plane,
    flatness_map,
    focus_fine,
    separate_runout,
)

R0 = 25000.0 * np.sqrt(2)


def _chuck_form(xc, yc):
    """1.5 um astigmatism + 1.0 um coma in the chuck frame (lapped seat with a twist)."""
    r, ph = np.hypot(xc, yc) / R0, np.arctan2(yc, xc)
    return 1.5 * r**2 * np.cos(2 * ph) + 1.0 * r**3 * np.cos(ph)


def _runout(x, y):
    """0.8 um saddle of the coarse-stage Z (stage frame)."""
    r, ph = np.hypot(x, y) / R0, np.arctan2(y, x)
    return 0.8 * r**2 * np.sin(2 * ph)


def _map_rig(angle_deg, tilt=(4e-4, -2e-4), seed=0):
    a = np.radians(angle_deg)

    def surface(x, y):
        xc, yc = np.cos(a) * x + np.sin(a) * y, -np.sin(a) * x + np.cos(a) * y
        return _chuck_form(xc, yc) + _runout(x, y) + tilt[0] * x + tilt[1] * y + 3.0

    stage = SimStage(repeat_um=0.5 / 3, rng=np.random.default_rng(seed))
    sc = synth.Scene(synth.cross(0, 0, 24, 3), period_um=40.0)  # lap-texture stand-in, < FOV (44 um) period
    cam = SimCamera(sc, stage, synth.Optics(), synth.Noise(), (1224 - 64, 1024 - 64, 128, 128), surface_um=surface,
                    seed=seed)
    return cam, stage, surface


def test_focus_fine_finds_offset():
    cam, stage, _ = _map_rig(0)
    stage.move_to(0, 0)
    r = focus_fine(cam, stage, 1.0)
    assert abs(r.z_best - 3.0) < 0.5 and r.frames == 21 and r.moves == 22


def test_fit_plane_exact():
    x, y = np.meshgrid(np.arange(3.0), np.arange(4.0))
    c, res = fit_plane(x.ravel(), y.ravel(), 1 + 2 * x.ravel() - 3 * y.ravel())
    assert np.allclose(c, [1, 2, -3]) and np.abs(res).max() < 1e-9


def test_flatness_map_R16():
    """7 x 7 map over +-25 mm: PV after plane removal matches the true surface PV to < 1 um (per-point repeat
    PRS-FST 0.5 um 3 sigma); tilt removed; about 1.2 min per map (time model in flatness_map)."""
    cam, stage, surface = _map_rig(0)
    m = flatness_map(cam, stage, z_start=0.0)
    truth = np.array([surface(x, y) for x, y in zip(m.x_um, m.y_um, strict=True)])
    _, tres = fit_plane(m.x_um, m.y_um, truth)
    assert len(m.z_um) == 49
    assert np.sqrt(np.mean((m.residual_um - tres) ** 2)) < 0.3
    assert abs(m.pv_um - np.ptp(tres)) < 1.0
    assert m.plane[1] == pytest.approx(4e-4, abs=2e-5) and m.passed
    assert 1.0 * 60 < m.time_s < 1.4 * 60 and m.edge_hits == 0


def test_flatness_map_steep_tilt_refocuses():
    cam, stage, _ = _map_rig(0, tilt=(1.2e-3, 0.0), seed=1)
    m = flatness_map(cam, stage, z_start=0.0, n=3)
    assert m.edge_hits >= 1 and m.plane[1] == pytest.approx(1.2e-3, abs=5e-5)


def test_separate_runout_three_seatings():
    """Maps at 0/120/240 deg: chuck form and stage runout recovered (noise-free focus surface model)."""
    g = np.linspace(-25000, 25000, 7)
    x, y = (a.ravel() for a in np.meshgrid(g, g))
    from mcore_vision.autofocus import FlatnessMap

    maps = []
    for k, ang in enumerate((0.0, 120.0, 240.0)):
        a = np.radians(ang)
        xc, yc = np.cos(a) * x + np.sin(a) * y, -np.sin(a) * x + np.cos(a) * y
        z = _chuck_form(xc, yc) + _runout(x, y) + 1e-4 * k * x + 5.0 * k
        c, res = fit_plane(x, y, z)
        maps.append(FlatnessMap(x, y, z, c, res, 0, 0.0))
    sep = separate_runout(maps, [0.0, 120.0, 240.0])
    _, chuck_true = fit_plane(x, y, _chuck_form(x, y))
    _, run_true = fit_plane(x, y, _runout(x, y))
    assert np.abs(sep.chuck_um - chuck_true).max() < 1e-6
    assert np.abs(sep.runout_um - run_true).max() < 1e-6
    assert sep.chuck_pv_um == pytest.approx(np.ptp(chuck_true)) and sep.runout_pv_um > 0.5
    assert sep.residual_rms_um < 1e-9
    with pytest.raises(ValueError):
        separate_runout(maps[:1], [0.0])
