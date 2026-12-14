import numpy as np
import pytest
import yaml

from mcore_vision import config, synth
from mcore_vision.camera import SimCamera
from mcore_vision.stage import SimStage

GOOD = {
    "cam-scope": {
        "serial": "40123456", "sdk": "pylon", "pixel_size_um": 3.45, "magnification": 10.0, "bit_depth": 12,
        "fps": 75, "exposure_us": 210, "gain_db": 0, "roi": [0, 0, 2448, 2048], "trigger": "free-run",
        "calibration": "calib/cam-scope.yaml",
    }
}


def test_config_load(tmp_path):
    p = tmp_path / "cameras.yaml"
    p.write_text(yaml.safe_dump(GOOD))
    c = config.load(p)["cam-scope"]
    assert c.nominal_um_per_px == pytest.approx(0.345)
    assert c.roi == (0, 0, 2448, 2048)


@pytest.mark.parametrize("bad", [{"trigger": "soft"}, {"bit_depth": 16}, {"roi": [0, 0, 1]}])
def test_config_rejects(bad):
    d = {"cam-scope": {**GOOD["cam-scope"], **bad}}
    with pytest.raises(ValueError):
        config.parse(d)
    with pytest.raises(ValueError):
        config.parse({"cam-x": GOOD["cam-scope"]})
    with pytest.raises(ValueError):
        config.parse({"cam-scope": {"serial": "1"}})


def test_sim_camera_frames_R07():
    stage = SimStage()
    cam = SimCamera(synth.Scene(synth.cross(0, 0, 100, 20)), stage, noise=None, roi=(0, 0, 64, 48))
    cam.set_exposure(300.0)
    cam.set_roi((10, 20, 32, 16))
    fr = cam.grab(3)
    assert [f.frame_id for f in fr] == [1, 2, 3]
    assert fr[0].data.shape == (16, 32) and fr[0].data.dtype == np.uint16
    assert fr[1].t_device_ns > fr[0].t_device_ns
    assert fr[0].exposure_us == 300.0 and fr[0].roi == (10, 20, 32, 16)
    cam.close()
