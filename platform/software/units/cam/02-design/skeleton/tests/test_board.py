import pytest

from mcore_cam.board import build_board, parse_pos
from mcore_cam.config import CamConfig
from mcore_cam.gerber import GerberWriter


def test_connectivity_names_when_no_net_attribute():
    g = GerberWriter()
    g.track([(0, 0), (1000, 0)], 50.0)
    g.track([(1000, 0), (1000, 1000)], 50.0)
    g.track([(3000, 0), (4000, 0)], 50.0)
    b = build_board("x", g.text())
    assert sorted(b.nets) == ["N$1", "N$2"]
    assert {o.net for o in b.copper} == {"N$1", "N$2"}


def test_origin_shift_clear_polarity_and_pos():
    g = GerberWriter()
    g.flash(10_000, 10_000, "R", (500, 500), net="A", pad=("R1", "1"))
    txt = g.text().replace("M02*", "%LPC*%\nD10*\nX10000000Y10000000D03*\nM02*")
    cfg = CamConfig.from_dict({"design_origin_um": [10_000.0, 10_000.0]})
    pos = "# Ref Val Package PosX PosY Rot Side\nR1 1k R_0402 10.0 10.5 90 top\n"
    b = build_board("x", txt, None, pos, cfg=cfg)
    assert b.pad("R1.1").centre == (0.0, 0.0)
    assert b.nets["A"].is_empty
    assert b.placements[0].x == pytest.approx(0.0) and b.placements[0].y == pytest.approx(500.0)
    with pytest.raises(KeyError):
        b.pad("R9.9")


def test_pos_bad_line():
    with pytest.raises(ValueError):
        parse_pos("R1 1k\n")


def test_tv1_board(tv1_result):
    b = tv1_result.board
    assert {"GND", "VDD", "OUT", "TRIG", "DIS", "LEDA"} <= set(b.nets)
    assert len(b.dft_arrays()["DFT1"]) == 16
    assert len(b.placements) == 7 and len(b.paste) == 18
