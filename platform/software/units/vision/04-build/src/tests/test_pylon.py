"""PylonCamera against a fake pypylon (SW-VIS-R07, ICD-06 6.4). Real-camera checks: build-plan B4."""
from pathlib import Path

import fake_pylon
import pytest
import yaml

from mcore_vision import config, synth
from mcore_vision.camera import SimCamera, open_camera
from mcore_vision.pylon import PylonCamera
from mcore_vision.stage import SimStage


def _cfg(**kw):
    d = yaml.safe_load((Path(__file__).parents[1] / "config" / "cameras.yaml").read_text())
    d["cam-scope"].update(kw)
    return config.parse(d)["cam-scope"]


def test_template_config_has_icd06_values():
    c = _cfg()
    assert (c.sdk, c.bit_depth, c.fps, c.exposure_us, c.gain_db, c.trigger) == ("pylon", 12, 75, 210, 0, "free-run")
    assert c.nominal_um_per_px == pytest.approx(0.345)


def test_open_by_serial_and_apply_config():
    pyl = fake_pylon.make()
    cam = open_camera(_cfg(serial="40123456"), pylon=pyl)
    assert isinstance(cam, PylonCamera)
    log = dict(cam._cam.log)
    assert log["PixelFormat"] == "Mono12p" and log["Gain"] == 0.0 and log["TriggerMode"] == "Off"
    assert log["AcquisitionFrameRate"] == 75.0 and log["ExposureTime"] == 210.0
    assert cam.roi == (0, 0, 2448, 2048)


def test_not_found_and_bad_trigger():
    with pytest.raises(RuntimeError, match="not found"):
        PylonCamera("999", pylon=fake_pylon.make())
    with pytest.raises(ValueError):
        PylonCamera("40123456", trigger="soft", pylon=fake_pylon.make())


def test_hardware_trigger():
    cam = PylonCamera("40123456", trigger="hardware", pylon=fake_pylon.make())
    log = dict(cam._cam.log)
    assert log["TriggerMode"] == "On" and log["TriggerSource"] == "Line1" and log["TriggerSelector"] == "FrameStart"


def test_roi_rounded_to_increments_and_frames_carry_metadata():
    cam = PylonCamera("40123456", fps=50, tick_ns=8.0, pylon=fake_pylon.make())
    cam.set_exposure(300)
    cam.set_roi((967, 767, 513, 511))
    assert cam.roi == (964, 766, 512, 510)
    fr = cam.grab(3)
    assert [f.frame_id for f in fr] == [1, 2, 3]
    assert fr[0].data.shape == (510, 512) and fr[0].roi == (964, 766, 512, 510)
    assert fr[1].t_device_ns == 2 * 1000 * 8 and fr[0].exposure_us == 300.0 and fr[0].serial == "40123456"
    assert not cam._cam.IsGrabbing()
    cam.close()
    assert not cam._cam.open


def test_grab_failure_raises_and_stops():
    cam = PylonCamera("40123456", pylon=fake_pylon.make())
    cam._cam.fail_at = 2
    with pytest.raises(RuntimeError, match="grab failed"):
        cam.grab(3)
    assert not cam._cam.IsGrabbing()


def test_open_sim_camera():
    stage = SimStage()

    def sim(cfg):
        return SimCamera(synth.Scene(synth.cross(0, 0, 100, 20)), stage, noise=None, serial=cfg.serial)

    cam = open_camera(_cfg(sdk="sim", roi=[0, 0, 64, 32], exposure_us=100), sim=sim)
    f = cam.grab()[0]
    assert f.data.shape == (32, 64) and f.exposure_us == 100 and f.serial == "TBD-ORD-005"
    with pytest.raises(ValueError, match="simulator"):
        open_camera(_cfg(sdk="sim"))
    with pytest.raises(ValueError, match="sdk"):
        _cfg(sdk="aravis")
