"""tools/visuals_dedupe.py: noise-only visuals are skipped, real changes are always committed (MCORE-266)."""
from __future__ import annotations

import importlib.util
import io
import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("visuals_dedupe", ROOT / "tools" / "visuals_dedupe.py")
vd = importlib.util.module_from_spec(spec)
sys.modules["visuals_dedupe"] = vd          # dataclasses look the module up
spec.loader.exec_module(vd)

BENCH = {
    "plane_item": "MCORE-265", "timestamp_utc": "2026-12-20T02:24:55Z", "mcore_git_sha": "a" * 40,
    "transits_geometry_hash16": "a4c935d2cd3b07d5", "pass": True, "false_negatives": 0, "n_states": 500,
    "init_s": 42.2, "nvidia_smi_used_mib_after": 3503.0,
    "throughput": [{"envs": 256, "states_per_s": 709.0, "torch_peak_mib": 382.0}],
    "worst_distance_mm": {"WALLS": {"max_gpu_above_twin": 0.03035396217600983}},
    "frames": {"cam-up": {"bytes": "585122", "shape": [1024, 1280]}},
}


def _b(d) -> bytes:
    return json.dumps(d, indent=1).encode()


def _noisy(**over):
    d = json.loads(json.dumps(BENCH))
    d.update(timestamp_utc="2026-12-24T00:56:31Z", mcore_git_sha="b" * 40, init_s=40.9,
             nvidia_smi_used_mib_after=3611.0)
    d["throughput"][0].update(states_per_s=702.4, torch_peak_mib=375.5)
    d["worst_distance_mm"]["WALLS"]["max_gpu_above_twin"] = 0.03035396217600999
    d["frames"]["cam-up"]["bytes"] = "585127"
    d.update(over)
    return d


# ------------------------------------------------------------------------------------------------ JSON
def test_json_noise_only_is_skipped():
    v = vd.judge("benchmarks/p3_clearance_parity.json", _b(BENCH), _b(_noisy()))
    assert not v.changed, v.why


@pytest.mark.parametrize("over, field", [
    ({"pass": False}, ".pass"),                                  # a failing result is always committed
    ({"false_negatives": 1}, ".false_negatives"),                # counts compare exactly
    ({"transits_geometry_hash16": "fbef6b459b9172db"}, ".transits_geometry_hash16"),   # input hash
    ({"n_states": 499}, ".n_states"),
    ({"new_field": 1}, "added or removed"),
])
def test_json_real_change_is_committed(over, field):
    v = vd.judge("benchmarks/x.json", _b(BENCH), _b(_noisy(**over)))
    assert v.changed and field in v.why, v.why


def test_json_float_beyond_tolerance_is_committed():
    d = _noisy()
    d["worst_distance_mm"]["WALLS"]["max_gpu_above_twin"] = 0.04
    v = vd.judge("benchmarks/x.json", _b(BENCH), _b(d))
    assert v.changed and "max_gpu_above_twin" in v.why


def test_json_int_float_and_tiny_floats():
    assert vd.json_diff({"g": 61.0}, {"g": 60.99995}) is None
    assert vd.json_diff({"g": 61}, {"g": 61.00001}) is None
    assert vd.json_diff({"p": 1e-05}, {"p": 3e-05}) is None          # below abs_tol
    assert vd.json_diff({"p": 0.0}, {"p": 0.01}) is not None
    assert vd.json_diff({"ok": True}, {"ok": 1}) is not None          # bool is not a number here
    assert vd.json_diff({"l": [1, 2]}, {"l": [1, 2, 3]}) is not None


def test_json_one_step_in_last_written_decimal_is_on_the_boundary_not_over_it():
    """-0.0174 -> -0.0175 differs by 1.0000000000000113e-4 in floating point, exactly the 1e-4 tolerance (run
    51768475888 committed it); three steps is a real change."""
    assert abs(-0.0174 - -0.0175) > 1e-4                               # the floating-point boundary case
    assert vd.json_diff({"error": -0.0174}, {"error": -0.0175}) is None
    assert vd.json_diff({"error": -0.0174}, {"error": -0.0177}) is not None
    assert vd.json_diff({"error": 0.0}, {"error": 0.0002}) is not None  # nothing else is widened


# ------------------------------------------------------------------------------------------------ Markdown
MD = "- **Timestamp (UTC):** `2026-12-19T03:51:12+00:00` · **Git SHA:** `{sha}`\n| a | `{x}` | **PASS** |\n"


def test_md_follows_its_json():
    old = MD.format(sha="a1c7ac55a15e1ae21c248dbe8f30e805244bd2d4", x="0.4830").encode()
    new = MD.format(sha="6ac393d38258821c879336dbf70b1a5b04220689", x="0.4831").encode()
    same = vd.Verdict("x.json", False, "")
    assert not vd.judge("x.md", old, new, same).changed
    assert vd.judge("x.md", old, new, vd.Verdict("x.json", True, "")).changed
    worded = new.replace(b"**PASS**", b"**FAIL**")
    assert vd.judge("x.md", old, worded, same).changed                # report text changed
    assert vd.judge("y.md", old, new, None).changed                   # no .json next to it: bytes decide


# ------------------------------------------------------------------------------------------------ images
def _png(arr) -> bytes:
    from PIL import Image

    buf = io.BytesIO()
    Image.fromarray(arr).save(buf, format="PNG")
    return buf.getvalue()


def _gif(frames, durations) -> bytes:
    from PIL import Image

    ims = [Image.fromarray(f) for f in frames]
    buf = io.BytesIO()
    ims[0].save(buf, format="GIF", save_all=True, append_images=ims[1:], duration=durations, loop=0)
    return buf.getvalue()


def test_image_noise_vs_change():
    np = pytest.importorskip("numpy")
    pytest.importorskip("PIL")
    rng = np.random.default_rng(0)
    base = rng.integers(0, 256, (200, 300, 3), dtype=np.uint8)
    noisy = np.clip(base.astype(int) + rng.integers(-2, 3, base.shape), 0, 255).astype(np.uint8)
    assert not vd.judge("img/a.png", _png(base), _png(noisy)).changed
    moved = base.copy()
    moved[50:120, 80:200] = 255                                      # a part moved: a real change
    assert vd.judge("img/a.png", _png(base), _png(moved)).changed
    assert vd.judge("img/a.png", _png(base), _png(base[:100])).changed          # size


def test_image_local_change_is_committed():
    """A changed caption (strong, local, far below 0.2 % of the frame) is a real change; faint scattered noise is not."""
    np = pytest.importorskip("numpy")
    pytest.importorskip("PIL")
    rng = np.random.default_rng(1)
    base = np.full((600, 1000, 3), 200, np.uint8)
    noisy = base.copy()
    idx = rng.integers(0, base.shape[0] * base.shape[1], 300)          # 0.05 % of pixels, |d| <= 59 as measured
    noisy.reshape(-1, 3)[idx] = 200 - 59
    assert not vd.judge("img/a.png", _png(base), _png(noisy)).changed
    caption = base.copy()
    caption[580:590, 900:940] = 20                                      # 400 px = 0.07 %, all in two blocks
    v = vd.judge("img/a.png", _png(base), _png(caption))
    assert v.changed and "block" in v.why, v.why


def test_time_mean_clips():
    """Wall-clock clips: frames differ by timing, the time-averaged scene does not; a moved static part still counts."""
    np = pytest.importorskip("numpy")
    pytest.importorskip("PIL")

    def clip(phase, part_x=10):
        fr = []
        for i in range(12):
            f = np.full((64, 96, 3), 90, np.uint8)
            f[8:20, part_x:part_x + 12] = 250                           # static part
            x = int(40 + 30 * np.sin(2 * np.pi * (i + phase) / 12))    # arm swinging through the same range
            f[30:50, x:x + 6] = 10
            fr.append(f)
        return _gif(fr, [100] * 12)

    old, late = clip(0.0), clip(0.6)                                    # same motion, sampled 0.6 frame later
    assert vd.judge("img/a.gif", old, late).changed                     # per-frame: timing looks like a change
    assert not vd.judge("img/p2b_cam_spare_live.gif", old, late).changed
    assert vd.judge("img/p2b_cam_spare_live.gif", old, clip(0.6, part_x=50)).changed
    assert vd.judge("img/p2b_cam_spare_live.gif", old, _gif([np.zeros((64, 96, 3), np.uint8)] * 11, [100] * 11)).changed


def test_key_tol_only_for_its_file_and_keys():
    old = {"scope": {"autofocus": {"runs": [{"z_best_um": -0.0523}], "three_sigma_um": 0.5429, "passed": True},
                     "white_level": 3.348}}
    new = json.loads(json.dumps(old))
    new["scope"]["autofocus"]["runs"][0]["z_best_um"] = -0.18           # measured run-to-run spread
    new["scope"]["autofocus"]["three_sigma_um"] = 0.5279
    new["scope"]["white_level"] = 3.238
    assert not vd.judge("benchmarks/p2b_cameras.json", _b(old), _b(new)).changed
    assert vd.judge("benchmarks/other.json", _b(old), _b(new)).changed  # default tolerance elsewhere
    far = json.loads(json.dumps(new))
    far["scope"]["autofocus"]["three_sigma_um"] = 0.60
    assert vd.judge("benchmarks/p2b_cameras.json", _b(old), _b(far)).changed
    failed = json.loads(json.dumps(new))
    failed["scope"]["autofocus"]["passed"] = False
    assert vd.judge("benchmarks/p2b_cameras.json", _b(old), _b(failed)).changed


def test_gif_frames_and_durations():
    np = pytest.importorskip("numpy")
    pytest.importorskip("PIL")
    f = [np.full((40, 60, 3), c, np.uint8) for c in (0, 128, 255)]
    g = _gif(f, [100, 100, 100])
    assert not vd.judge("img/a.gif", g, _gif(f, [100, 100, 100])).changed
    assert vd.judge("img/a.gif", g, _gif(f[:2], [100, 100])).changed
    assert vd.judge("img/a.gif", g, _gif(f, [100, 200, 100])).changed


def test_new_and_deleted_files_are_committed():
    assert vd.judge("img/n.png", None, b"x").changed
    assert vd.judge("img/n.png", b"x", None).changed
    assert not vd.judge("img/n.txt", b"x", b"x").changed


# ------------------------------------------------------------------------------------------------ end to end in git
def test_apply_restores_only_noise(tmp_path, monkeypatch):
    def git(*a):
        subprocess.run(["git", *a], cwd=tmp_path, check=True, capture_output=True)

    git("init", "-q")
    git("config", "user.email", "ci@example.invalid")
    git("config", "user.name", "ci")
    b = tmp_path / "bench"
    b.mkdir()
    (b / "noise.json").write_bytes(_b(BENCH))
    (b / "real.json").write_bytes(_b(BENCH))
    git("add", ".")
    git("commit", "-qm", "base")
    (b / "noise.json").write_bytes(_b(_noisy()))
    (b / "real.json").write_bytes(_b(_noisy(**{"pass": False})))
    (b / "added.json").write_bytes(_b(BENCH))
    monkeypatch.setattr(vd, "ROOT", tmp_path)
    vs = {Path(v.path).name: v.changed for v in vd.run(["bench"], apply=True)}
    assert vs == {"noise.json": False, "real.json": True, "added.json": True}
    assert json.loads((b / "noise.json").read_bytes()) == BENCH        # restored (line endings per git config)
    assert json.loads((b / "real.json").read_bytes())["pass"] is False  # kept
