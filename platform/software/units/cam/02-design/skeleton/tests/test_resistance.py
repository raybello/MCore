import pytest

from mcore_cam import synth
from mcore_cam.board import build_board
from mcore_cam.config import CamConfig
from mcore_cam.gerber import GerberWriter
from mcore_cam.resistance import drop_check, network


def test_straight_track_and_t_junction():
    g = GerberWriter()
    g.flash(0, 0, "R", (200, 200), net="A", pad=("P", "1"))
    g.flash(10_000, 0, "R", (200, 200), net="A", pad=("P", "2"))
    g.flash(5_000, 5_000, "R", (200, 200), net="A", pad=("P", "3"))
    g.track([(0, 0), (10_000, 0)], 100.0, net="A")
    g.track([(5_000, 0), (5_000, 5_000)], 100.0, net="A")     # joins mid-segment
    b = build_board("t", g.text())
    nw = network(b, "A")
    assert nw.resistance("P.1", "P.2") == pytest.approx(0.15 * 10_000 / 100, rel=1e-6)
    assert nw.resistance("P.1", "P.3") == pytest.approx(0.15 * (5_000 + 5_000) / 100, rel=1e-6)


def test_region_is_a_node():
    g = GerberWriter()
    g.region([(-500, -500), (500, -500), (500, 500), (-500, 500)], net="A")
    g.flash(5_000, 0, "R", (200, 200), net="A", pad=("P", "1"))
    g.track([(0, 0), (5_000, 0)], 50.0, net="A")
    b = build_board("t", g.text())
    assert len(network(b, "A").nodes) == 2


def test_tv1_drop_500_passes_200_fails():
    ok = synth.tv1()
    b = build_board(ok.name, ok.copper, ok.paste, ok.pos, ok.extra)
    r = drop_check(b, CamConfig())
    assert r["ok"] and 0.01 < r["fraction"] < 0.05
    thin = synth.tv1(power_um=200.0)
    b2 = build_board(thin.name, thin.copper, thin.paste, thin.pos, thin.extra)
    r2 = drop_check(b2, CamConfig())
    assert not r2["ok"] and r2["fraction"] == pytest.approx(r["fraction"] * 2.5, rel=0.15)


def test_no_loads():
    g = GerberWriter()
    g.track([(0, 0), (10, 0)], 50.0, net="A")
    assert drop_check(build_board("t", g.text()), CamConfig())["checked"] is False
