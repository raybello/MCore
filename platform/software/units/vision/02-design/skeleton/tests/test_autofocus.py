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
