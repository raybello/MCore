import pytest
import yaml

from mcore_cam import cli, synth
from mcore_cam.config import CamConfig
from mcore_cam.jobs import dispense_dots
from mcore_cam.pipeline import DrcError, run, write


def test_dispense_dots(tv1_result):
    dots = tv1_result.record["dispense"]
    assert all(100 <= d["d_um"] <= 300 for d in dots)
    # 8 x 0402 pads: 1 dot each; 2 x 0603 LED pads (720 x 855 paste): 2 x 3; 8 x SOIC (1395 x 540 paste): 4 x 2
    assert len(dots) == 8 * 1 + 2 * 6 + 8 * 8
    with pytest.raises(ValueError):
        dispense_dots(tv1_result.board, CamConfig.from_dict({"dot_um": 50.0}))


def test_placement_list(tv1_result):
    pl = tv1_result.record["placement"]
    assert {p["ref"] for p in pl} == {"U1", "C1", "R1", "R2", "R3", "D1"}
    assert all(p["in_field"] and p["clear_of_probe"] for p in pl)


def test_dft_map_tv1(tv1_result):
    m = tv1_result.record["dft_map"]["arrays"]["DFT1"]
    nets = {e["pad"]: e["net"] for e in m["pads"]}
    assert nets[1] == nets[9] == "GND" and nets[2] == nets[10] == "VDD" and nets[3] == "OUT" and nets[4] is None
    roles = {e["pad"]: e["role"] for e in m["pads"]}
    assert roles[1] == "force" and roles[9] == "sense" and roles[8] == roles[16] == "guard"
    kinds = [t["test"] for t in m["tests"]]
    assert kinds.count("isolation") == 3 and "functional" in kinds and kinds.count("continuity") == 3


def test_dft_map_tv0_r4w_matches_geometry(tv0_result):
    arr = tv0_result.record["dft_map"]["arrays"]
    assert len(arr) == 5
    r4w = [t for a in arr.values() for t in a["tests"] if t["test"] == "r4w"]
    assert len(r4w) == 5
    by = {t["net"]: t["expect_ohm"] for t in r4w}
    assert by["SP10"] > by["SP20"] > by["SP40"]


def test_deterministic_and_written(tmp_path, tv1):
    a = run(tv1.name, tv1.copper, tv1.paste, tv1.pos, tv1.extra)
    b = run(tv1.name, tv1.copper, tv1.paste, tv1.pos, tv1.extra)
    assert a.program == b.program and a.record == b.record
    files = write(a, tmp_path)
    rec = yaml.safe_load(files["job"].read_text())
    assert rec["scribe"]["program_sha256"] == a.record["scribe"]["program_sha256"]
    assert rec["inputs_sha256"]["copper"] == a.record["inputs_sha256"]["copper"]
    assert files["program"].read_text() == a.program


def test_refuses_on_drc_errors():
    sb = synth.tv0()
    with pytest.raises(DrcError):
        run(sb.name, sb.copper, extra={})
    with pytest.raises(DrcError):
        run(sb.name, sb.copper, extra={"cam": {**sb.extra["cam"], "scribe": {"force_mN": 50.0}}})
    r = run(sb.name, sb.copper, extra={}, force=True, include_global_fiducials=False)
    assert any(f["rule"] == "G-MIN" for f in r.record["drc"])


def test_cli_synth_and_files(tmp_path, tv1):
    assert cli.main(["--synth", "tv1", "-o", str(tmp_path / "s"), "--preview"]) == 0
    assert (tmp_path / "s" / "preview.png").stat().st_size > 10_000
    (tmp_path / "c.gbr").write_text(tv1.copper)
    (tmp_path / "p.gbr").write_text(tv1.paste)
    (tmp_path / "b.pos").write_text(tv1.pos)
    (tmp_path / "cam.yaml").write_text(yaml.safe_dump(tv1.extra))
    args = [str(tmp_path / "c.gbr"), "--paste", str(tmp_path / "p.gbr"), "--pos", str(tmp_path / "b.pos"),
            "--cam", str(tmp_path / "cam.yaml"), "--name", "TV-1", "-o", str(tmp_path / "f")]
    assert cli.main(args) == 0
    sb = synth.tv0()
    (tmp_path / "t0.gbr").write_text(sb.copper)
    assert cli.main([str(tmp_path / "t0.gbr"), "-o", str(tmp_path / "g")]) == 2
    with pytest.raises(SystemExit):
        cli.main(["-o", str(tmp_path / "h")])


def test_preview_zoom(tmp_path, tv1_result):
    from mcore_cam.preview import plot
    p = plot(tv1_result, str(tmp_path / "z.png"), zoom_um=(-17_000, 6_000, -14_000, 8_000), show_tiles=False)
    assert (tmp_path / "z.png").stat().st_size > 10_000 and p.endswith("z.png")
