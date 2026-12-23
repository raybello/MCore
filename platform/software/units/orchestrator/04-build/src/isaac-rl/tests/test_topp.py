"""TOPP-RA baseline solver (MCORE-266): analytic cases."""
import numpy as np

from mcore_isaac_rl import topp


def _box(s, v, a):
    q1 = np.array([1.0])
    return [topp.stack(topp.rows_box_speed(v, q1), topp.rows_accel(a, q1, np.zeros(1))) for _ in s]


def test_trapezoid_matches_the_analytic_time():
    L, v, a = 2.0, 1.0, 2.0
    s = np.linspace(0.0, L, 801)
    r = topp.solve(s, _box(s, v, a))
    assert r.feasible
    assert abs(r.duration_s - (L / v + v / a)) < 5e-3
    assert np.sqrt(r.x).max() <= v + 1e-9


def test_triangle_when_the_path_is_short():
    L, v, a = 0.1, 1.0, 2.0
    s = np.linspace(0.0, L, 401)
    r = topp.solve(s, _box(s, v, a))
    assert abs(r.duration_s - 2.0 * np.sqrt(L / a)) < 2e-3


def test_corner_cap_and_torque_rows_hold():
    s = np.linspace(0.0, 1.0, 401)
    rows = []
    for k, si in enumerate(s):
        parts = [topp.rows_box_speed(1.0, np.array([1.0])), topp.rows_accel(5.0, np.array([1.0]), np.zeros(1)),
                 topp.rows_torque(np.array([2.0]), np.array([0.0]), np.array([1.0]), np.array([4.0]))]
        if k == 200:
            parts.append(topp.rows_speed_cap(0.04))
        rows.append(topp.stack(*parts))
    r = topp.solve(s, rows)
    assert r.feasible and r.x[200] <= 0.04 + 1e-9
    tau = 2.0 * r.u + 1.0                       # torque on each interval
    assert np.all(tau <= 4.0 + 1e-6) and np.all(tau >= -4.0 - 1e-6)
    tt = np.linspace(0.0, r.duration_s, 50)
    assert np.all(np.diff(r.s_of_t(tt)) >= -1e-12)


def test_friction_rows_keep_the_specific_force_in_the_cone():
    R = np.eye(3)
    p_d, p_dd = np.array([0.3, 0.0, 0.0]), np.array([0.0, 0.0, 0.0])
    A, B, C = topp.rows_friction(R, p_d, p_dd, np.array([0.0, 0.0, -9.81]), mu=0.3, f_vac_per_m=0.0)
    for u in (-20.0, -9.0, 0.0, 9.0, 9.7, 20.0):
        ok = np.all(A * u + C <= 1e-9)
        assert ok == (abs(0.3 * u) <= 0.3 * 9.81 * np.cos(np.pi / 8) + 1e-9)


def test_x_range_matches_the_vertex_lp():
    rng = np.random.default_rng(3)
    for _ in range(200):
        m = 12
        A, B = rng.normal(size=m), rng.normal(size=m)
        C = -np.abs(rng.normal(size=m)) * 3
        r = topp.x_range(A, B, C)
        top, bot = topp.lp2(A, B, C, 0.0, 1.0), topp.lp2(A, B, C, 0.0, -1.0)
        assert (r is None) == (top is None)
        if r is not None:
            assert abs(r[1] - top[1]) < 1e-6 * (1 + abs(top[1])) and abs(r[0] - bot[1]) < 1e-6 * (1 + abs(bot[1]))
