"""The reported GPU success excludes any twin violation or red in the episode (MCORE-266, coordinator 2026-12-21:
251 of 252 Gen 3 policy episodes with a violation had counted as a success, k3823 among them)."""
import pytest

torch = pytest.importorskip("torch")

from mcore_isaac_rl.gpu.transit_core import TransitCore  # noqa: E402


def test_a_violation_or_red_anywhere_in_the_episode_is_not_a_success():
    viol = torch.tensor([0.0, 1.0, 0.0, 1.0], dtype=torch.float64)
    red = torch.tensor([0.0, 0.0, 1.0, 1.0], dtype=torch.float64)
    at_goal = torch.ones(4, dtype=torch.bool)
    ok = at_goal & TransitCore.clean_episode(viol, red)
    assert ok.tolist() == [True, False, False, False]


def test_the_core_uses_the_clean_flag_for_the_reported_success():
    import inspect
    src = inspect.getsource(TransitCore)
    assert 'ep["success"] = torch.maximum(ep["success"], (success & clean).double())' in src
    assert "clean = self.clean_episode(" in src


def test_drop_or_slip_failure_is_not_a_success():
    z = torch.zeros(2, dtype=torch.float64)
    one = torch.tensor([0.0, 1.0], dtype=torch.float64)
    assert TransitCore.clean_episode(z, z, one, z).tolist() == [True, False]
    assert TransitCore.clean_episode(z, z, z, one).tolist() == [True, False]


def test_the_split_gate_uses_the_core_resolution_margin():
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
    import p4_gate_split as G
    assert G.GPU_RESOLVED_MM == TransitCore.GPU_RESOLVED_MM
    e = {"outcome": {"success": 1.0, "violation": 0.0, "red": 0.0, "drop": 0.0, "slip_fail": 0.0, "min_clear": 0.5}}
    assert G.gpu_ok(e) and not G.gpu_pass(e)           # under the margin: the native grade decides
    assert G.final_ok(e, {"success": False}) is False
    e["outcome"]["min_clear"] = 2.0
    assert G.gpu_pass(e) and G.final_ok(e, None)
    e["outcome"]["violation"] = 1.0                     # the old flag would have passed this (k3823)
    assert not G.gpu_ok(e)


def test_cross_track_error_ignores_lag_along_the_path():
    import types
    import math
    E = 2
    core = types.SimpleNamespace()
    core.dev = torch.device("cpu")
    core.ref = torch.zeros(E, 3, 6, dtype=torch.float64)
    core.ref[:, 1, 0] = 1.0
    core.ref[:, 2, 0] = 2.0                           # a straight reference along J1, 0 .. 2 rad
    core.ref_arc = torch.tensor([[0.0, 1.0, 2.0]] * E, dtype=torch.float64)
    core.ref_L = torch.full((E,), 2.0, dtype=torch.float64)
    core.s = torch.tensor([1.0, 1.0], dtype=torch.float64)   # commanded arc position
    core.q = torch.zeros(E, 6, dtype=torch.float64)
    core.q[0, 0] = 0.8                                # 0.2 rad behind on the path: lag, no cross-track error
    core.q[1, 0] = 1.0
    core.q[1, 2] = math.radians(0.3)                  # 0.3 deg off the path in J3
    core.TRACK_WINDOW, core.TRACK_K = TransitCore.TRACK_WINDOW, TransitCore.TRACK_K
    core.ref_at_many = lambda s: TransitCore.ref_at_many(core, s)
    e = TransitCore.cross_track_err_deg(core)
    assert float(e[0].max()) < 1e-3                   # 0.2 rad of lag is not counted (it would be 11.5 deg)
    assert abs(float(e[1, 2]) - 0.3) < 1e-9 and float(e[1, 0]) < 1e-3   # the search resolution: < 0.001 deg
