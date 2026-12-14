import numpy as np

from mcore_vision import synth
from mcore_vision.camera import SimCamera
from mcore_vision.fiducial import CrossSpec
from mcore_vision.stage import SimStage
from mcore_vision.timeseries import (
    allan_deviation,
    drift_log,
    drift_report,
    repeatability_3sigma,
    step_report,
    vibration_rms,
)
from mcore_vision.tracker import Tracker


def test_drift_report_flags_sys013():
    t = np.arange(0, 3600, 1.0)
    rng = np.random.default_rng(0)
    x = 0.5 / 600 * t + rng.normal(size=t.size) * 0.02  # 0.5 um / 10 min
    y = rng.normal(size=t.size) * 0.02
    r = drift_report(t, x, y)
    assert len(r.pp_um_per_window) == 6
    assert r.passed and 0.45 < r.worst_window_um < 0.7
    assert abs(r.slope_um_per_10min[0] - 0.5) < 0.01
    r2 = drift_report(t, 2 * x, y)
    assert not r2.passed


def test_drift_log_end_to_end_R08(tmp_path, monkeypatch):
    """60 min log on the simulator with a virtual clock: CSV written, injected drift recovered."""
    clock = [0.0]
    op = synth.Optics()
    stage = SimStage(drift_um_per_s=(0.6 / 600, -0.2 / 600), clock=clock)
    cam = SimCamera(synth.Scene(synth.cross(0, 0, 100, 20)), stage, op, synth.Noise(), seed=1)
    from mcore_vision.calibration import CameraCalibration

    cal = CameraCalibration("SIM", 0.345, 0.345, op.theta_rad, True, op.axis_px())
    tr = Tracker(cam, CrossSpec.from_um(100, 20, 0.345), cal, frames=3)

    def measure():
        m = tr.measure((0.0, 0.0))
        return m.values["x_um"], m.values["y_um"]

    def wait(s):
        clock[0] += s

    path = tmp_path / "drift.csv"
    t, x, y = drift_log(measure, lambda: clock[0], wait, duration_s=3600, interval_s=20.0, csv_path=path)
    assert path.read_text().count("\n") == len(t) + 1
    r = drift_report(t, x, y)
    # the feature moves by +drift, so the stage position that centres it moves by -drift
    assert abs(r.slope_um_per_10min[0] + 0.6) < 0.02 and abs(r.slope_um_per_10min[1] - 0.2) < 0.02
    assert r.passed


def test_vibration_rms_R09():
    rng = np.random.default_rng(1)
    n = 30 * 60
    x = rng.normal(size=n) * 0.1 + np.linspace(0, 0.5, n)
    y = rng.normal(size=n) * 0.03
    vx, vy = vibration_rms(x, y)
    assert abs(vx - 0.1) < 0.01 and abs(vy - 0.03) < 0.005


def test_step_report_50nm_R10():
    rng = np.random.default_rng(3)
    labels = np.repeat(np.arange(10), 25)
    pos = labels * 0.050 + rng.normal(size=labels.size) * 0.008
    r = step_report(labels, pos)
    assert r.resolved and np.allclose(r.steps_um, 0.05, atol=0.01)
    r2 = step_report(labels, labels * 0.05 + rng.normal(size=labels.size) * 0.03)
    assert not r2.resolved
    assert abs(repeatability_3sigma(rng.normal(size=1000) * 0.1) - 0.3) < 0.03


def test_allan_white_noise_falls_as_sqrt_tau():
    x = np.random.default_rng(4).normal(size=20000)
    a = allan_deviation(x, [1, 4, 16, 20000])
    assert abs(a[0] / a[2] - 4.0) < 0.5 and np.isnan(a[3])
