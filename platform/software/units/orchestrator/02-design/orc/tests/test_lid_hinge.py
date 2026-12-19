# CUR-HOT lid hinge (MCORE-270 Step 0): the lid turns about the C10 pin, 4.0 mm outboard of the pan edge
# (cur_params.py HINGE_X = LID_HALF + 4.0). The twin used the pan edge as the axis, so the pan swept through the pin
# (-7.9 mm at 85 deg) and the Isaac Sim lid diverged at its stop.
import fcl
import numpy as np
import pytest

from mcore_orc.twin.validator import _bvh, hinge_x


def test_hinge_x_rule():
    v = np.array([[0.0, 0.0, 0.0], [10.0, 0.0, 0.0]])
    assert hinge_x({"hinge_side": "max"}, v) == 10.0
    assert hinge_x({"hinge_side": "max", "hinge_offset": 4.0}, v) == 14.0
    assert hinge_x({"hinge_side": "min", "hinge_offset": 4.0}, v) == -4.0
    assert hinge_x({}, v) == 0.0


def _part(twin, unit, sub):
    return next(p for p in twin.geo.parts if p.unit == unit and sub in p.name)


def test_cur_hot_axis_is_on_the_pin(strict_twin):
    lid = next(b for b in strict_twin.static if b.articulation == "CUR-HOT.lid")
    pin = _part(strict_twin, "CUR-HOT", "C10 hinge pin")
    a = strict_twin.cfg["articulations"]["CUR-HOT.lid"]
    pin_axis = 0.5 * (pin.verts.min(0) + pin.verts.max(0))
    assert hinge_x(a, lid.verts) == pytest.approx(pin_axis[0], abs=0.05)
    assert float(a["hinge_z"]) == pytest.approx(pin_axis[2], abs=0.05)   # both bench frame


@pytest.mark.parametrize("deg", [0, 20, 45, 70, 85])
def test_cur_hot_lid_never_reaches_the_pin(strict_twin, deg):
    lid = next(b for b in strict_twin.static if b.articulation == "CUR-HOT.lid")
    pin = _part(strict_twin, "CUR-HOT", "C10 hinge pin")
    try:
        m = strict_twin.articulation_matrix("CUR-HOT.lid", deg / 85.0, lid)
        w = lid.verts @ m[:3, :3].T + m[:3, 3]
        d = fcl.distance(fcl.CollisionObject(_bvh(w, lid.faces)), fcl.CollisionObject(_bvh(pin.verts, pin.faces)),
                         fcl.DistanceRequest(), fcl.DistanceResult())
    finally:
        strict_twin.set_articulation("CUR-HOT.lid", 0.0)
    assert d >= 1.9   # pan edge 4.0 mm from the axis, pin radius 2.0
