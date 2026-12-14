"""M1 runners and CLI on the simulated bench (build-plan B3), PNG records (R12), acquisition search (R03)."""
import json
import struct
import zlib

import numpy as np
import pytest

from mcore_vision import m1, synth
from mcore_vision.fiducial import find_cross
from mcore_vision.registration import acquire
from mcore_vision.tracker import Tracker
from mcore_vision.types import save_png16


def _read_png16(path):
    b = path.read_bytes()
    assert b[:8] == b"\x89PNG\r\n\x1a\n"
    pos, chunks = 8, {}
    while pos < len(b):
        n = struct.unpack(">I", b[pos:pos + 4])[0]
        kind = b[pos + 4:pos + 8]
        chunks[kind] = chunks.get(kind, b"") + b[pos + 8:pos + 8 + n]
        pos += 12 + n
    w, h, depth, ctype = struct.unpack(">IIBB", chunks[b"IHDR"][:10])
    raw = zlib.decompress(chunks[b"IDAT"])
    rows = [np.frombuffer(raw[i * (1 + 2 * w) + 1:(i + 1) * (1 + 2 * w)], dtype=">u2") for i in range(h)]
    return depth, ctype, chunks[b"sBIT"], np.array(rows)


def test_png16_roundtrip(tmp_path):
    a = (np.arange(12, dtype=np.uint16).reshape(3, 4) * 341)
    save_png16(tmp_path / "x.png", a)
    depth, ctype, sbit, back = _read_png16(tmp_path / "x.png")
    assert (depth, ctype, sbit) == (16, 0, bytes([12])) and np.array_equal(back, a)
    with pytest.raises(ValueError):
        save_png16(tmp_path / "y.png", np.zeros(3))


def test_run_tracking_writes_record(tmp_path):
    rig = m1.sim_rig(vibration_um=0.0, seed=1)
    tr = Tracker(rig.camera, m1.f1_spec(rig.optics), m1.nominal_calibration(rig.optics))
    r = m1.run_tracking(tr, n_means=3, frames=4, out=tmp_path)
    rec = json.loads((tmp_path / "tracking.json").read_text())
    assert rec["passed"] and len(rec["means_um"]) == 3 and r.passed
    assert rec["calibration_id"].startswith("SIM-0001@")


def test_run_drift_recovers_injected_drift(tmp_path):
    """R08 on the virtual clock: 0.06 um / 10 min injected drift, 20 min at 0.1 Hz, PNG once a minute."""
    rig = m1.sim_rig(vibration_um=0.0, drift_um_per_s=(1e-4, 0.0), seed=2)
    tr = Tracker(rig.camera, m1.f1_spec(rig.optics), m1.nominal_calibration(rig.optics))

    def wait(s):
        rig.clock[0] += s

    rep = m1.run_drift(tr, rig.stage, lambda: rig.clock[0], wait, duration_s=1200, interval_s=10.0, frames=2,
                       out=tmp_path)
    assert rep.passed and rep.duration_s >= 1190
    # the camera sees the chuck move +X; the stage position that re-centres it moves the other way
    assert rep.slope_um_per_10min[0] == pytest.approx(-0.06, abs=0.01)
    assert len(list((tmp_path / "drift_png").glob("*.png"))) >= 19
    assert (tmp_path / "drift.csv").read_text().count("\n") > 100
    assert json.loads((tmp_path / "drift.json").read_text())["passed"]


def test_run_autofocus_record(tmp_path):
    rig = m1.sim_rig(vibration_um=0.0, roi=(1224 - 128, 1024 - 128, 256, 256), seed=3)
    rig.camera.scene = synth.Scene(synth.cross(0, 0, 100, 20) + synth.micrometer(-300, 60, n=7))
    rig.stage.repeat_um = 0.5 / 3
    rec = m1.run_autofocus(rig.camera, rig.stage, runs=4, out=tmp_path)
    assert rec["passed"] and len(rec["z_best_um"]) == 4
    assert rec["time_max_s"] == pytest.approx(1.72, abs=0.01)  # 39 frames + 40 moves; calcs section 5: 1.72-1.73 s


@pytest.mark.parametrize("proc", ["tracking", "autofocus"])
def test_cli_sim(tmp_path, capsys, proc):
    args = [proc, "--sim", "--out", str(tmp_path), "--means", "2", "--runs", "2"]
    assert m1.main(args) == 0
    assert (tmp_path / f"{proc}.json").exists()
    assert ("tracking RMS" if proc == "tracking" else "autofocus repeat") in capsys.readouterr().out


def test_cli_drift_and_usage(tmp_path, capsys):
    assert m1.main(["drift", "--sim", "--minutes", "0.5", "--out", str(tmp_path)]) == 0
    assert "drift worst" in capsys.readouterr().out
    with pytest.raises(SystemExit):
        m1.main(["tracking"])


def test_find_cross_rejects_empty_and_edge():
    op = synth.Optics()
    spec = m1.f1_spec(op)
    roi = (1224 - 256, 1024 - 256, 512, 512)
    assert find_cross(synth.render(synth.Scene([]), (0, 0), op, roi, synth.Noise(), rng=np.random.default_rng(0)),
                      spec) is None
    sc = synth.Scene(synth.cross(0, 0, 100, 20))
    assert find_cross(synth.render(sc, (0, 0), op, roi), spec) is not None
    assert find_cross(synth.render(sc, (95.0, 0), op, roi), spec) is None  # centre outside the image


def test_acquire_not_found_raises():
    rig = m1.sim_rig(vibration_um=0.0, noise=False, roi=(1224 - 128, 1024 - 128, 256, 256))
    rig.camera.scene = synth.Scene([])
    tr = Tracker(rig.camera, m1.f1_spec(rig.optics), m1.nominal_calibration(rig.optics))
    with pytest.raises(RuntimeError, match="not found"):
        acquire(tr, rig.stage, np.array([0.0, 0.0]), rings=1)
