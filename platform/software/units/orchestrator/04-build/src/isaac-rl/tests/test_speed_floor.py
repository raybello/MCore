"""The minimum-speed floor of the speed-only core (MCORE-266, coordinator 2026-12-21): the leg always starts, and every
limit after the floor still binds."""
import math
import types

import numpy as np
import pytest

torch = pytest.importorskip("torch")

from mcore_isaac_rl.gpu.transit_core import TransitCore  # noqa: E402


def test_zero_policy_output_at_standstill_still_progresses():
    sd = TransitCore.limit_speed(torch.zeros(3, dtype=torch.float64), torch.zeros(3, dtype=torch.float64), 0.05, 0.1,
                                 torch.full((3,), math.inf, dtype=torch.float64))
    assert bool((sd > 0).all()) and torch.allclose(sd, torch.full((3,), 0.05, dtype=torch.float64))


def test_the_floored_speed_never_exceeds_the_clamps():
    rng = np.random.default_rng(0)
    for _ in range(200):
        n = 16
        sd = torch.as_tensor(rng.uniform(0, 1.2, n))
        prev = torch.as_tensor(rng.uniform(0, 1.2, n))
        v_ok = torch.as_tensor(rng.uniform(0, 1.2, n))
        floor = float(rng.uniform(0, 0.2))
        out = TransitCore.limit_speed(sd, prev, floor, 0.1, v_ok)
        assert bool((out <= v_ok + 1e-12).all()) and bool((out <= prev + 0.1 + 1e-12).all())


def test_strict_corners_still_cap_the_floored_speed():
    self = types.SimpleNamespace(tcfg=types.SimpleNamespace(corner_dv_rad_s=0.1))
    self.ref_arc = torch.tensor([[0.0, 1e-4, 1.0, 1.0]], dtype=torch.float64)
    self.corner_v = torch.tensor([[math.inf, 0.02, math.inf, 0.0]], dtype=torch.float64)
    self.s = torch.tensor([0.0], dtype=torch.float64)
    floored = TransitCore.limit_speed(torch.zeros(1, dtype=torch.float64), torch.zeros(1, dtype=torch.float64), 0.05,
                                      0.1, torch.full((1,), math.inf, dtype=torch.float64))
    out = TransitCore.strict_speed(self, floored, 0.05)
    assert float(out[0]) <= 0.02 + 1e-12 and float(out[0]) > 0.0   # the tight corner binds; the leg still starts
