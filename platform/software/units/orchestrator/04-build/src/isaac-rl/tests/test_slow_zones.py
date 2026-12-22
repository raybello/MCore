"""Slow zones in the transit core and the TOPP-RA baseline (MCORE-266, SW-ORC Q18): the park-cradle approach and the
rack docking approach at the tool's own slot run at <= 100 mm/s after a 1 s lead-in rest, as SW-ORC runs them."""
import math
import sys
import types
from pathlib import Path

import pytest

torch = pytest.importorskip("torch")

from mcore_isaac_rl.gpu.transit_core import TransitCore  # noqa: E402
from mcore_isaac_rl.rl.tasks import episode_zones  # noqa: E402


def _core(s, zones, tcp_per_rad=0.5):
    E = len(s)
    c = types.SimpleNamespace(dev=torch.device("cpu"), s=torch.tensor(s, dtype=torch.float64),
                              _tcp_per_rad=torch.full((E,), tcp_per_rad, dtype=torch.float64), zone=None)
    for k in ("ZONE_MAX", "ZONE_TCP_M_S", "ZONE_JOINT_CAP_RAD_S", "ZONE_LEAD_IN_S"):
        setattr(c, k, getattr(TransitCore, k))
    TransitCore.set_zones(c, torch.arange(E), zones)
    return c


def test_inside_a_zone_the_speed_is_capped_and_outside_it_is_not():
    c = _core([0.5, 2.0], [[[0.0, 1.0]], [[0.0, 1.0]]])
    lim, hold = TransitCore.zone_limit(c, 0.05, 1.0)
    assert float(lim[0]) == pytest.approx(min(0.1 / 0.5, 0.12)) and math.isinf(float(lim[1]))
    assert not bool(hold.any())                                   # started inside at rest: no lead-in


def test_a_zone_ahead_needs_a_stop_and_a_one_second_lead_in():
    c = _core([0.9], [[[1.0, 1.5]]])
    lim, hold = TransitCore.zone_limit(c, 0.05, 1.0)
    assert float(lim[0]) <= 0.1 / 0.05 + 1e-12 and float(lim[0]) <= math.sqrt(2 * 1.0 * 0.1) + 1e-12
    c.s[0] = 1.0                                                  # at the entry: hold
    n = 0
    while True:
        lim, hold = TransitCore.zone_limit(c, 0.05, 1.0)
        if not bool(hold[0]):
            break
        assert float(lim[0]) == 0.0
        n += 1
    assert n * 0.05 == pytest.approx(TransitCore.ZONE_LEAD_IN_S, abs=0.051)
    assert float(lim[0]) == pytest.approx(min(0.1 / 0.5, 0.12))  # then on through the zone at the zone speed


def test_episode_zones_mirror_and_shift():
    row = {"zones": [[0.0, 0.3], [1.5, 2.0]]}
    assert episode_zones(row, True, 0.0, 2.0) == [[0.0, 0.3], [1.5, 2.0]]
    assert episode_zones(row, False, 0.0, 2.0) == [[0.0, 0.5], [1.7, 2.0]]
    assert episode_zones(row, True, 1.0, 2.0) == [[0.5, 1.0]]


def test_the_baseline_uses_the_core_zone_limits():
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
    import p4_baseline as B
    assert (B.ZONE_TCP, B.ZONE_JOINT_CAP, B.ZONE_LEAD_IN) == (TransitCore.ZONE_TCP_M_S,
                                                              TransitCore.ZONE_JOINT_CAP_RAD_S,
                                                              TransitCore.ZONE_LEAD_IN_S)
