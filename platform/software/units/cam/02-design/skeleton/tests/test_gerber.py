import math

import pytest

from mcore_cam.gerber import GerberError, GerberWriter, parse

HEAD = "%FSLAX46Y46*%\n%MOMM*%\n"


def test_writer_round_trip():
    g = GerberWriter()
    g.track([(0, 0), (1000, 0), (1000, 500)], 30.0, net="A")
    g.flash(2000, 0, "R", (150, 150), net="B", pad=("DFT1", "1"))
    g.flash(3000, 0, "C", (200,), net="C")
    g.region([(0, 1000), (500, 1000), (500, 1500), (0, 1500)], net="D")
    layer = parse(g.text())
    kinds = [o.kind for o in layer.objects]
    assert kinds == ["track", "track", "flash", "flash", "region"]
    tr = layer.objects[0]
    assert tr.net == "A" and tr.width == pytest.approx(30.0) and tr.points == [(0, 0), (1000, 0)]
    assert tr.geom.area == pytest.approx(1000 * 30 + math.pi * 15**2, rel=1e-3)
    fl = layer.objects[2]
    assert fl.pad == ("DFT1", "1") and fl.geom.area == pytest.approx(150 * 150)
    assert layer.objects[3].geom.area == pytest.approx(math.pi * 100**2, rel=1e-3)
    assert layer.objects[4].geom.area == pytest.approx(500 * 500)
    assert layer.attributes["FileFunction"].startswith("Copper")


def test_obround_inch_and_clear_polarity():
    txt = ("%FSLAX24Y24*%\n%MOIN*%\n%ADD10O,0.0400X0.0200*%\n%ADD11O,0.0200X0.0400*%\nD10*\nX0Y0D03*\n"
           "D11*\nX1000Y0D03*\n%LPC*%\nX2000Y0D03*\nM02*\n")
    layer = parse(txt)
    a = layer.objects[0].geom
    assert a.bounds[2] - a.bounds[0] == pytest.approx(1016.0, rel=1e-3)   # 0.04 in
    b = layer.objects[1].geom
    assert b.bounds[3] - b.bounds[1] == pytest.approx(1016.0, rel=1e-3)
    assert layer.objects[2].polarity == "C"


def test_arcs_and_regions_with_arcs():
    # quarter circle radius 1 mm, CCW, stroked with 0.1 mm
    txt = HEAD + ("%ADD10C,0.100000*%\nD10*\nG75*\nX1000000Y0D02*\nG03X0Y1000000I-1000000J0D01*\n"
                  "G36*\nX5000000Y0D02*\nG01X7000000Y0D01*\nG03X5000000Y0I-1000000J0D01*\nG37*\nM02*\n")
    layer = parse(txt)
    arc = layer.objects[0]
    assert arc.geom.area == pytest.approx(math.pi / 2 * 1000 * 100 + math.pi * 50**2, rel=2e-3)
    half_disc = layer.objects[1].geom
    assert half_disc.area == pytest.approx(math.pi * 1000**2 / 2, rel=1e-3)
    cw = parse(HEAD + "%ADD10C,0.1*%\nD10*\nX0Y1000000D02*\nG02X1000000Y0I0J-1000000D01*\nM02*\n")
    assert cw.objects[0].geom.area == pytest.approx(arc.geom.area, rel=1e-3)


@pytest.mark.parametrize("txt", [
    HEAD + "%AMRoundRect*1,1,0.1,0,0*%\n",
    HEAD + "%ADD10RoundRect,0.1*%\n",
    "X0Y0D03*\n",
    HEAD + "X0Y0D01*\n",
    HEAD + "X0Y0D03*\n",
    HEAD + "G54X0*\n",
    "%FSTAX46Y46*%\n",
    "%FSLAX46Y46*%\n%MOFT*%\n",
])
def test_rejects_unsupported(txt):
    with pytest.raises(GerberError):
        parse(txt)


def test_comments_attributes_and_multi_contour_region():
    txt = HEAD + ("G04 comment*\n%TA.AperFunction,Conductor*%\n%TO.N,X*%\nG36*\nX0Y0D02*\nG01X1000000Y0D01*\n"
                  "X1000000Y1000000D01*\nX0Y0D01*\nX2000000Y0D02*\nX3000000Y0D01*\nX3000000Y1000000D01*\n"
                  "X2000000Y0D01*\nG37*\n%TD*%\nM02*\n")
    layer = parse(txt)
    assert len(layer.objects) == 2 and all(o.net == "X" for o in layer.objects)
