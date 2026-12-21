# FW-IO-R06: the channel table is generated from the ELC-IOB census and is never stale. Plane: MCORE-53 (FW-IO).
import csv
import json
import shutil

import pytest
import yaml

from mcore_iob_sim import gen_channels as g


def test_generated_files_are_current():
    assert g.main(["--check"]) == 0


def test_every_live_census_signal_is_a_channel():
    root = g.repo_root()
    y = yaml.safe_load((root / g.CENSUS_DIR / "io_census.yaml").read_text())
    ch = json.loads(g.OUT_JSON.read_text())["channels"]
    assert [c["id"] for c in ch] == [s["id"] for s in y["signals"]]
    assert len(ch) == 147  # 146 + arm_park_seated (MCORE-245, PGM-REQ catch-up 2026-12-21)
    h = g.OUT_H.read_text()
    for s in y["signals"]:
        assert f"  {s['id']},\n" in h


def test_hw_blocks_are_mapped():
    ch = {c["id"]: c for c in json.loads(g.OUT_JSON.read_text())["channels"]}
    assert ch["cts_lock"]["hb"] == ["HB2"]
    assert "HB1" in ch["cts_en"]["hb"]
    assert ch["heater1_ot"]["hb"] == ["HB3"]
    assert "HB4" in ch["V17_drain_OX"]["hb"]
    assert "HB5" in ch["drain_SOL_open"]["hb"] and "HB6" in ch["drain_SOL_open"]["hb"]
    assert "HB7" in ch["P_SOL"]["hb"]


def _copy_census(tmp_path):
    root = g.repo_root()
    (tmp_path / "00-program").mkdir()
    (tmp_path / "plan.md").write_text("x")
    dst = tmp_path / g.CENSUS_DIR
    dst.mkdir(parents=True)
    for f in ("io_census.yaml", "io_census.csv"):
        shutil.copy(root / g.CENSUS_DIR / f, dst / f)
    return tmp_path, dst


def test_stale_csv_is_detected(tmp_path):
    root, dst = _copy_census(tmp_path)
    rows = list(csv.DictReader((dst / "io_census.csv").open()))
    rows[3]["type"] = "DOLS"
    with (dst / "io_census.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    with pytest.raises(ValueError, match="census check failed"):
        g.build(root)


def test_renamed_signal_is_detected(tmp_path):
    root, dst = _copy_census(tmp_path)
    y = yaml.safe_load((dst / "io_census.yaml").read_text())
    y["signals"][0]["id"] = "arm_stop_renamed"
    (dst / "io_census.yaml").write_text(yaml.safe_dump(y))
    with pytest.raises(ValueError):
        g.build(root)


def test_check_reports_stale_output(tmp_path, monkeypatch):
    monkeypatch.setattr(g, "OUT_MD", tmp_path / "channels.md")
    (tmp_path / "channels.md").write_text("edited by hand\n")
    assert g.main(["--check"]) == 1
    assert g.main([]) == 0
    assert g.main(["--check"]) == 0


def test_repo_root_not_found(tmp_path):
    with pytest.raises(FileNotFoundError):
        g.repo_root(tmp_path)
