import pytest

from mcore_cam import synth
from mcore_cam.board import build_board
from mcore_cam.config import CamConfig
from mcore_cam.drc import errors, run_drc
from mcore_cam.gerber import GerberWriter


def rules(board, cfg=None):
    return {f.rule for f in errors(run_drc(board, cfg or CamConfig()))}


def test_tv1_clean_except_neck_warnings(tv1_result):
    assert errors(tv1_result.drc) == []
    assert {f.rule for f in tv1_result.drc} == {"P-NECK"}


def test_width_gap_power():
    g = GerberWriter()
    g.track([(0, 0), (1000, 0)], 15.0, net="A")          # too narrow
    g.track([(0, 30), (1000, 30)], 30.0, net="B")         # 7.5 um from A
    g.track([(0, 2000), (3000, 2000)], 200.0, net="VDD")  # power too narrow, long
    g.track([(5000, 2000), (5500, 2000)], 200.0, net="GND")  # short neck: warning only
    b = build_board("t", g.text())
    r = rules(b)
    assert {"W-MIN", "G-MIN", "P-MIN"} <= r
    assert any(f.rule == "P-NECK" for f in run_drc(b, CamConfig()))


def test_pad_corners_are_not_width_errors():
    g = GerberWriter()
    g.flash(0, 0, "R", (150, 150), net="A")
    g.track([(0, 0), (0, 1000)], 20.0, net="A")
    assert "W-MIN" not in rules(build_board("t", g.text()))


def test_dft_rules_keepouts_field_and_placement():
    g = GerberWriter()
    for pin, x, y in synth.dft_pad_positions((0.0, 0.0)):
        net = {1: "VDD", 9: "VDD", 2: "GND", 10: "GND"}.get(pin)
        g.flash(x, y, "R", (150, 150), net=net, pad=("DFT1", str(pin)))
    g.track([(-1050, 260), (1000, 260)], 30.0, net="X")       # 35 um from row B pads, other net
    g.track([(1500, -400), (1600, -400)], 30.0, net="Y")      # inside the local F1 keep-out
    g.track([(24_000, 24_000), (24_100, 24_000)], 30.0, net="Z")  # global fiducial keep-out
    g.track([(26_000, 0), (26_100, 0)], 30.0, net="W")        # outside the field
    pos = "# Ref Val Package PosX PosY Rot Side\nR1 1k R 0.0 -2.0 0 top\nR2 1k R 0.0 -20.0 0 top\n"
    b = build_board("t", g.text(), None, pos)
    r = rules(b)
    assert {"D-CLR", "D-R1", "D-R2", "K-FID", "F-FIELD", "PL-FIELD", "PL-PROBE"} <= r


def test_dft_pad_count():
    g = GerberWriter()
    g.flash(0, 0, "R", (150, 150), net="A", pad=("DFT1", "1"))
    assert "D-PADS" in rules(build_board("t", g.text()))


def test_tv0_needs_its_coupon_rules():
    sb = synth.tv0()
    strict = build_board(sb.name, sb.copper, cfg=CamConfig())
    assert "G-MIN" in rules(strict)            # 10 and 15 um gaps break SYS-004 on purpose
    cfg = CamConfig.from_dict(sb.extra["cam"])
    assert rules(build_board(sb.name, sb.copper, cfg=cfg), cfg) == set()


def test_placement_field_derived_from_geometry_q4():
    from mcore_cam.drc import place_field_from_geometry
    cfg = CamConfig()
    centre, size = place_field_from_geometry()   # nozzle (0,-22) bench, flat toward bench +Y, +-25 mm coarse
    assert centre[0] == pytest.approx(0.0, abs=1e-6) and centre[1] == pytest.approx(11_000.0)
    assert size == pytest.approx((50_000.0, 28_000.0))
    assert centre == pytest.approx(cfg.place_field_centre_um) and size == pytest.approx(cfg.place_field_um)
    # sign check: with the flat toward bench -Y (Fw = bench frame) the field would sit at (0, -11) mm
    c2, s2 = place_field_from_geometry(flat_dir_bench=(0.0, -1.0))
    assert c2[1] == pytest.approx(-11_000.0) and s2 == pytest.approx((50_000.0, 28_000.0))
