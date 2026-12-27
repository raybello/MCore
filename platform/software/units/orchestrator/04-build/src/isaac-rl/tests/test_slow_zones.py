"""Slow zones in the transit core and the TOPP-RA baseline (MCORE-266, SW-ORC Q18, MCORE-261): the park-cradle approach
and the rack docking approach at the tool's own slot run at <= 100 mm/s and <= 0.12 rad/s after a 1.0 s lead-in rest,
both when entering a zone from motion and when starting at rest at s = 0 inside a slow zone (0 s added on non-zoned
legs), and add the derived slow-zone traversal time to ``step_limit``."""
import math
import sys
import types
from pathlib import Path

import pytest

torch = pytest.importorskip("torch")

from mcore_isaac_rl.gpu.transit_core import TransitCore  # noqa: E402
from mcore_isaac_rl.rl.tasks import episode_zones  # noqa: E402


def _core(s, zones, tcp_per_rad=0.5, base_t_lim=None, episode_steps=800, dt=0.05):
    E = len(s)
    c = types.SimpleNamespace(
        dev=torch.device("cpu"),
        s=torch.tensor(s, dtype=torch.float64),
        _tcp_per_rad=torch.full((E,), tcp_per_rad, dtype=torch.float64),
        zone=None,
        dt=dt,
        cfg=types.SimpleNamespace(episode_steps=episode_steps),
        slow_zone_extra_s=TransitCore.slow_zone_extra_s,
    )
    if base_t_lim is not None:
        c._base_t_lim = torch.tensor(base_t_lim, dtype=torch.float64)
        c.step_limit = torch.clamp((c._base_t_lim / dt).ceil().long(), max=episode_steps)
    for k in ("ZONE_MAX", "ZONE_TCP_M_S", "ZONE_JOINT_CAP_RAD_S", "ZONE_LEAD_IN_S"):
        setattr(c, k, getattr(TransitCore, k))
    TransitCore.set_zones(c, torch.arange(E), zones)
    return c


def test_inside_a_zone_the_speed_is_capped_and_outside_it_is_not():
    c = _core([0.5, 2.0], [[[0.0, 1.0]], [[0.0, 1.0]]])
    lim, hold = TransitCore.zone_limit(c, 0.05, 1.0)
    assert float(lim[0]) == pytest.approx(min(0.1 / 0.5, 0.12)) and math.isinf(float(lim[1]))
    assert not bool(hold.any())                                   # already past z0 = 0.0


def test_starting_at_rest_inside_slow_zone_s0_holds_one_second_and_non_zoned_adds_zero():
    """Condition (c): legs starting at s = 0 inside a slow zone hold 1.0 s before moving; non-zoned legs add 0 s."""
    c = _core([0.0, 0.0], [[[0.0, 0.3]], []])
    assert not bool(c.zone_done[0, 0])
    # Env 1 (no slow zone) is never held and has infinite zone limit on step 0
    lim0, hold0 = TransitCore.zone_limit(c, 0.05, 1.0)
    assert bool(hold0[0]) and float(lim0[0]) == 0.0
    assert (not bool(hold0[1])) and math.isinf(float(lim0[1]))
    n = 1
    while True:
        lim, hold = TransitCore.zone_limit(c, 0.05, 1.0)
        assert (not bool(hold[1])) and math.isinf(float(lim[1]))
        if not bool(hold[0]):
            break
        assert float(lim[0]) == 0.0
        n += 1
    assert n * 0.05 == pytest.approx(TransitCore.ZONE_LEAD_IN_S, abs=0.051)
    assert float(lim[0]) == pytest.approx(min(0.1 / 0.5, 0.12))  # released at slow-zone speed after 1.0 s settle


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


def test_slow_zone_extra_s_and_step_limit_budget():
    """Condition (b): slow-zone traversal time is derived from zone lengths & speeds and added to step_limit only
    as far as the zones need; non-zoned legs keep their exact base step_limit."""
    assert TransitCore.slow_zone_extra_s(None) == 0.0
    assert TransitCore.slow_zone_extra_s([]) == 0.0
    # Single zone [0.0, 0.24]: 1.0 s lead-in + 0.24 / 0.12 s = 3.0 s
    assert TransitCore.slow_zone_extra_s([[0.0, 0.24]]) == pytest.approx(3.0)
    # Two zones (like heldout-recipe-0000): 2 * 1.0 s + (0.214885 + 1.994789) / 0.12 = 20.41395 s
    z_0000 = [[0.0, 0.214885], [1.271385, 3.266174]]
    expected_extra = 2.0 + (0.214885 + (3.266174 - 1.271385)) / 0.12
    assert TransitCore.slow_zone_extra_s(z_0000) == pytest.approx(expected_extra)

    # Env 0: zoned leg (base 30.68 s + 20.414 s = 51.094 s -> 1022 steps, > base cap 800)
    # Env 1: non-zoned leg (base 15.0 s -> 300 steps, unchanged)
    # Env 2: non-zoned leg clamped at base cap 800 (base 50.0 s -> stays 800, not raised)
    c = _core([0.0, 0.0, 0.0], [z_0000, [], []], base_t_lim=[30.68, 15.0, 50.0], episode_steps=800, dt=0.05)
    assert int(c.step_limit[0]) == math.ceil((30.68 + expected_extra) / 0.05)
    assert int(c.step_limit[1]) == 300
    assert int(c.step_limit[2]) == 800


def test_episode_zones_mirror_and_shift():
    row = {"zones": [[0.0, 0.3], [1.5, 2.0]]}
    assert episode_zones(row, True, 0.0, 2.0) == [[0.0, 0.3], [1.5, 2.0]]
    assert episode_zones(row, False, 0.0, 2.0) == [[0.0, 0.5], [1.7, 2.0]]
    assert episode_zones(row, True, 1.0, 2.0) == [[0.5, 1.0]]


def test_the_baseline_uses_the_core_zone_limits_and_s0_lead_in():
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
    import p4_baseline as B
    assert (B.ZONE_TCP, B.ZONE_JOINT_CAP, B.ZONE_LEAD_IN) == (TransitCore.ZONE_TCP_M_S,
                                                              TransitCore.ZONE_JOINT_CAP_RAD_S,
                                                              TransitCore.ZONE_LEAD_IN_S)
    # Non-zoned leg: 0 s added
    t0, s0, sd0 = B.insert_zone_lead_in([0.0, 1.0, 2.0], [0.0, 0.5, 1.0], [0.0, 0.5, 0.0], [])
    assert t0 == [0.0, 1.0, 2.0] and s0 == [0.0, 0.5, 1.0]
    # Zoned leg starting at s = 0 plus mid-leg zone at s = 1.0: +1.0 s at s = 0 and +1.0 s at s = 1.0
    t1, s1, sd1 = B.insert_zone_lead_in(
        [0.0, 2.0, 4.0, 6.0], [0.0, 0.3, 1.0, 1.5], [0.0, 0.12, 0.0, 0.0], [[0.0, 0.3], [1.0, 1.5]],
    )
    assert t1[0] == 0.0 and t1[1] == pytest.approx(B.ZONE_LEAD_IN) and s1[0] == 0.0 and s1[1] == 0.0
    assert sd1[1] == 0.0
    assert t1[-1] == pytest.approx(6.0 + 2.0 * B.ZONE_LEAD_IN)
