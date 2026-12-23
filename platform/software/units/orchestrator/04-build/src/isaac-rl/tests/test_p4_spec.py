"""Phase 4 specification (MCORE-266): DR ranges with their sources, generations, Lagrangian, start / goal sets."""
import math

import numpy as np
import pytest

from mcore_isaac_rl import p4_spec as S
from mcore_isaac_rl.sources import find_repo_root, repo_constant


def _line(rel: str, n: int) -> str:
    return (find_repo_root() / rel).read_text(encoding="utf-8").splitlines()[n - 1]


def test_dr_ranges_come_from_their_sources():
    dr = S.dr_ranges()
    mu = repo_constant(S.WEE_PARAMS_REL, "MU_PEEK_SI").value
    assert dr["mu_s"].lo == 0.12 and dr["mu_s"].hi >= max(mu) and dr["mu_s"].hi >= 0.30   # covers Plane and source
    m = repo_constant(S.WEE_PARAMS_REL, "WAFER_MASS_G").value
    assert dr["wafer_mass_g"].lo == pytest.approx(0.9 * m) and dr["wafer_mass_g"].hi == pytest.approx(1.1 * m)
    assert "0.2 mm" in _line(S.ICD01_REL, 28) and "5–29" in _line(S.ICD01_REL, 126) and "150" in _line(S.ICD01_REL, 125)
    assert dr["station_xy_mm"].hi == pytest.approx(0.2 + 0.029)
    assert dr["station_yaw_deg"].hi == pytest.approx(math.degrees(math.atan(0.4 / 150.0)), abs=1e-3)
    assert dr["latency_steps"].lo == 0 and dr["latency_steps"].hi == 2
    assert dr["joint_friction_scale"].lo == 0.75 and dr["joint_damping_scale"].hi == 1.25
    assert (dr["ff_model_scale"].lo, dr["ff_model_scale"].hi) == (0.85, 1.15)
    assert (dr["ff_payload_scale"].lo, dr["ff_payload_scale"].hi) == (0.90, 1.10)
    assert all(r.source for r in dr.values())
    assert "50 ms" in _line(S.WEE_REQ_REL, 20) and S.VACUUM_DETECT_S == 0.050


def test_dr_conflict_table_names_what_was_used():
    q = {c["quantity"]: c for c in S.DR_CONFLICTS}
    assert q["mu_s"]["used"] == "[0.12, 0.35]"
    assert q["station pose"]["used"] == "+-0.229 mm / +-0.153 deg"
    s = S.sample_dr(np.random.default_rng(0), 500, S.dr_ranges())
    assert 0.12 <= s["mu_s"].min() and s["mu_s"].max() <= 0.35 and set(np.unique(s["latency_steps"])) <= {0, 1, 2}


def test_generations_follow_mcore_266():
    g = {x.gen: x for x in S.GENERATIONS}
    assert sorted(g) == [0, 1, 2, 3, 4]
    assert g[0].cell == "minimal" and g[0].wafer == "none" and not g[0].dr
    assert g[1].cell == "full" and g[1].wafer == "none"
    assert g[2].wafer == "mixed" and g[2].tools == ("fork",)
    assert g[3].articulated and g[3].dr and set(g[3].tools) == {"fork", "none", "docking"}
    assert g[4].dr and g[4].w_time > g[3].w_time and g[4].w_jerk > g[3].w_jerk


def test_lagrangian_follows_the_cost_rate():
    lag = S.Lagrangian()
    for _ in range(200):                 # 30 % of the episodes with a cost: steady state floor + 15 x 0.3
        lag.update(0.3)
    assert lag.lam == pytest.approx(0.5 + 15 * 0.3, rel=1e-3)
    for _ in range(200):                 # cost gone: back toward the floor (the first rule could only grow)
        lag.update(0.0)
    assert lag.lam == pytest.approx(0.5, abs=1e-3)
    hi = S.Lagrangian(lam_max=2.0)
    assert hi.update(1.0) <= 2.0 and len(hi.history) == 1


def test_goal_and_gravity_only_rules():
    assert S.joint_goal_reached(np.array([[0, 0, 0, 0, 0, 0.4]]), np.zeros((1, 6)), 0.5)[0]
    assert not S.joint_goal_reached(np.array([[0, 0, 0, 0.6, 0, 0]]), np.zeros((1, 6)), 0.5)[0]
    assert S.friction_angle_deg(0.12) == pytest.approx(6.843, abs=1e-3)
    assert S.gravity_only_feasible(5.0, 0.12) and not S.gravity_only_feasible(8.0, 0.12)


def test_stored_legs_and_wafer_hub():
    legs = S.stored_legs()
    hub = S.hub_poses()
    wafer = [lg for lg in legs if S.is_wafer_leg(lg)]
    assert len(legs) > 40 and wafer
    hw = np.asarray(hub["HUB_WAFER_DEG"].value)
    # every wafer transit runs through the level wafer hub, except the via sub-legs between two taught WIO-CAS place
    # entries, at most Cell.VIA_MAX_DEG (45 deg) apart (SW-ORC design 8.10: the via pose; under the plan clearance
    # table the via is the other slot's place entry, 43 deg away, MCORE-266)
    off_hub = [lg for lg in wafer if min(np.abs(np.asarray(lg["q0"]) - hw).max(),
                                         np.abs(np.asarray(lg["q1"]) - hw).max()) >= 0.01]
    assert len(off_hub) < len(wafer)
    assert all("WIO" in lg["own"] and np.abs(np.asarray(lg["q0"]) - np.asarray(lg["q1"])).max() <= 45.0
               for lg in off_hub)
    q = S.random_q(np.random.default_rng(1), 100, np.full(6, -170.0), np.full(6, 170.0))
    assert q.min() >= -155.0 and q.max() <= 155.0
