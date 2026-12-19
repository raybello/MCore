"""Phase 3 (MCORE-265): safety invariants read from SAF-HAZ / ICD-09 / ADR-0019, and the CMDP functions."""

import math

import numpy as np
import pytest

from mcore_isaac_rl import cmdp_spec as C
from mcore_isaac_rl import safety_spec as F
from mcore_isaac_rl.sources import find_repo_root
from mcore_isaac_rl.twin_rules import RuleClass


@pytest.fixture(scope="module")
def spec():
    return F.load_safety_spec()


def test_safety_numbers_traced(spec):
    root = find_repo_root()
    assert spec.tcp_speed_cap_mm_s.value == spec.tcp_speed_cap_adr_mm_s.value == 250.0
    assert spec.tcp_corridor_mm_s.value == 20.0
    assert (spec.cat1_decel_m_s2.value, spec.cat1_decel_wafer_m_s2.value) == (2.0, 1.0)
    assert spec.k5_open_s.value == 0.5 and spec.arm_stop_ms.value == 20.0
    assert spec.stop_category.value == "Cat 1"
    assert spec.wafer_slip_mm.value == 0.5
    assert spec.moving_mass_kg.value == pytest.approx(4.3)
    for row in spec.table():
        src = row["source"]
        if src.startswith(F.UNVERIFIED):
            continue
        path, line = src.rsplit(":", 1)
        assert (root / path).read_text(encoding="utf-8").splitlines()[int(line) - 1]
    unver = [r for r in spec.table() if str(r["source"]).startswith(F.UNVERIFIED)]
    assert {r["invariant"] for r in unver} == {"kinetic_energy_cap_j", "iso10218_clause"}
    assert spec.kinetic_energy_cap_j is None
    assert spec.kinetic_energy_reference_j == pytest.approx(0.5 * 4.3 * 0.25 ** 2)


def test_text_value_missing():
    with pytest.raises(KeyError):
        F.text_value(F.ICD09_REL, r"no such text \d+", find_repo_root())


def test_stop_envelope(spec):
    env = F.stop_envelope(spec, wafer=True)
    assert env.decel_m_s2 == 1.0
    t = np.array([0.0, 0.1, 0.2, 0.6])
    v = env.max_speed_m_s(np.full(4, 0.25), t, np)
    assert v[0] == pytest.approx(0.25 + env.tolerance_m_s)
    assert v[1] == pytest.approx(0.15 + env.tolerance_m_s)
    assert v[3] == pytest.approx(env.tolerance_m_s)       # after K5 opens: no motion
    assert F.stop_envelope(spec, wafer=False).decel_m_s2 == 2.0


def test_action_filter_and_speed_scale():
    a = C.ActionSpec(math.radians(60.0), 1.0 / 60.0, 0.5)
    dq, v = C.filter_action(np, np.array([[2.0, -2.0, 0, 0, 0, 0.5]]), np.zeros((1, 6)), a)
    assert np.all(np.abs(dq) <= a.dq_max_rad + 1e-15)
    assert v[0, 0] == pytest.approx(0.5 * math.radians(60))
    k = C.tcp_speed_scale(np, np.array([0.1, 0.5, 0.0]), 0.25)
    assert k.tolist() == pytest.approx([1.0, 0.5, 1.0])


def test_barrier():
    rs = C.RewardSpec()
    b = C.log_barrier(np, np.array([20.0, 10.0, 1.0, 0.0, -5.0]), 10.0, 1e-3)
    assert b[0] == 0 and b[1] == 0 and b[2] == pytest.approx(math.log(10))
    assert b[3] == b[4] == pytest.approx(-math.log(1e-3))
    m = np.full((2, len(C.BARRIER_CLASSES)), np.inf)
    m[1, C.BARRIER_CLASSES.index(RuleClass.ARM_OTHER_STATION)] = 1.0
    m[1, C.BARRIER_CLASSES.index(RuleClass.SELF_NEAR)] = 0.5          # contact-only: no potential
    pot = C.barrier_potential(np, m, rs)
    assert pot[0] == 0 and pot[1] == pytest.approx(math.log(10))
    assert np.isfinite(pot).all()


def test_reward_costs_terminations():
    rs = C.RewardSpec()
    q = np.linspace(0, 1, 6)[None]
    assert C.jerk_sq(np, q * 3, q * 2, q * 1, q * 0, 0.1)[0] == pytest.approx(0.0)     # constant velocity
    assert C.torque_rate_sq(np, np.ones((1, 6)), np.zeros((1, 6)), 0.5)[0] == pytest.approx(24.0)
    r = C.reward(np, rs, np.array([0.10]), np.array([0.09]), np.array([1.0]), np.array([0.5]), np.array([0.0]),
                 np.array([0.0]), np.array([0.8]), np.array([0.0]), np.array([1.0]))
    assert r["progress"][0] == pytest.approx(0.1) and r["barrier"][0] == pytest.approx(0.025)
    assert r["friction"][0] == pytest.approx(-0.3) and r["tilt"][0] == pytest.approx(-rs.w_tilt * rs.tilt_floor_rad)
    assert r["total"][0] == pytest.approx(sum(v[0] for k, v in r.items() if k != "total"))
    cs = C.costs(np, np.array([0, 1, 0, 0]), np.array([False, False, True, False]), np.array([0.1, 0.1, 0.1, 0.3]),
                 0.25, np.array([0.1, 0.1, 0.1, 2.0]), np.zeros(4), C.CostSpec())
    assert cs["violation"].tolist() == [0, 1, 1, 0] and cs["speed"].tolist() == [0, 0, 0, 1]
    assert cs["friction"].tolist() == [0, 0, 0, 1] and cs["kinetic_energy"].tolist() == [0, 0, 0, 0]
    ke = C.costs(np, np.zeros(2), np.zeros(2, bool), np.zeros(2), 0.25, np.zeros(2), np.array([0.1, 0.3]),
                 C.CostSpec(kinetic_energy_cap_j=0.2))
    assert ke["kinetic_energy"].tolist() == [0, 1]
    br = C.interlock_breach(np, np.array([True, True, True, False]), np.array([False, True, False, False]),
                            np.array([0.3, 0.3, 0.01, 0.3]), np.array([0.1, 0.1, 0.1, 0.1]),
                            np.array([False, False, False, True]))
    assert br.tolist() == [True, False, False, True]
    t = C.terminations(np, np.array([2, 1, 0, 0]), np.array([0.0, 0.0006, 0.0, 0.0]), 0.0005,
                       np.array([False, False, True, False]), np.array([False, False, False, False]))
    assert t["any"].tolist() == [True, True, True, False]


def test_obs_dims():
    assert C.obs_dim(C.ACTOR_TERMS) == 34
    assert C.obs_dim(C.PRIVILEGED_TERMS) == len(C.BARRIER_CLASSES) + 10
