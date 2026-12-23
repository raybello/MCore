"""Time-optimal timing along a fixed joint path: TOPP-RA (reachability analysis), the classic baseline (MCORE-266).

Plane: [MCORE-266](https://plane.raybello.com/voltpak/browse/MCORE-266/) (SW-ORC)

Owner decision 2026-12-20: from Gen 3 on the policy outputs only the timing along the planned, twin-checked reference;
Gen 4 must be at least as fast as a classic time-optimal parameterization of the same references under the same
limits. This module is that baseline's solver, pure NumPy (CI runs it without Isaac Sim).

**Method** (Pham & Pham, "A New Approach to Time-Optimal Path Parameterization Based on Reachability Analysis",
IEEE T-RO 2018). Path q(s) on a grid s_0 .. s_N; per grid point every limit is linear in u = s'' and x = s'^2:

    a_i u + b_i x + c_i <= 0            (rows of A_i, B_i, C_i)

with x_(i+1) = x_i + 2 (s_(i+1) - s_i) u_i (constant u between grid points). A backward pass computes the
controllable sets K_i = [lo_i, hi_i] (the x_i from which the stop at s_N stays reachable), each the x-range of a
2-variable polygon; a forward pass from rest takes the largest u_i that keeps x_(i+1) in K_(i+1). The x-range is exact
and O(m^2): eliminating u, every pair (row bounding u from below, row bounding it from above) is one half-line in x.

The constraint rows (``rows_*``) cover the limits the policy runs under: joint speed (Chebyshev arc speed), the path
acceleration of the drive, the corner velocity jump at reference waypoints, the TCP speed cap, the joint torques
through inverse dynamics, and the wafer's no-slip friction cone on the paddle (inner polygon of the cone).
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

BIG_U = 1.0e4     # |s''| box [rad/s^2] (keeps the 2-variable LP bounded)
BIG_X = 1.0e4     # s'^2 box [rad^2/s^2]
TOL = 1.0e-9


def lp2(A: np.ndarray, B: np.ndarray, C: np.ndarray, cu: float, cx: float) -> tuple[float, float] | None:
    """Maximise cu u + cx x subject to A u + B x + C <= 0, |u| <= BIG_U, 0 <= x <= BIG_X. Returns (u, x) or None
    (infeasible). Exact: the optimum of a bounded 2-variable LP lies on a vertex of two active rows."""
    A = np.concatenate([np.asarray(A, float), [1.0, -1.0, 0.0, 0.0]])
    B = np.concatenate([np.asarray(B, float), [0.0, 0.0, 1.0, -1.0]])
    C = np.concatenate([np.asarray(C, float), [-BIG_U, -BIG_U, -BIG_X, 0.0]])
    i, j = np.triu_indices(len(A), 1)
    det = A[i] * B[j] - A[j] * B[i]
    ok = np.abs(det) > 1e-14
    i, j, det = i[ok], j[ok], det[ok]
    u = (-C[i] * B[j] + C[j] * B[i]) / det
    x = (-A[i] * C[j] + A[j] * C[i]) / det
    feas = (A[None, :] * u[:, None] + B[None, :] * x[:, None] + C[None, :] <= 1e-7 * (1.0 + np.abs(C[None, :]))).all(1)
    if not feas.any():
        return None
    u, x = u[feas], x[feas]
    k = int(np.argmax(cu * u + cx * x))
    return float(u[k]), float(x[k])


def x_range(A: np.ndarray, B: np.ndarray, C: np.ndarray) -> tuple[float, float] | None:
    """[min x, max x] over {(u, x): A u + B x + C <= 0, |u| <= BIG_U, 0 <= x <= BIG_X}, or None if empty. For fixed x,
    u is feasible iff every lower bound (rows with A < 0) is <= every upper bound (A > 0): one linear inequality in x
    per pair; rows with A = 0 bound x directly."""
    A = np.concatenate([np.asarray(A, float), [1.0, -1.0]])
    B = np.concatenate([np.asarray(B, float), [0.0, 0.0]])
    C = np.concatenate([np.asarray(C, float), [-BIG_U, -BIG_U]])
    lo, hi = 0.0, BIG_X
    z = np.abs(A) <= 1e-14
    for b, c in zip(B[z], C[z]):        # b x + c <= 0
        if b > 1e-14:
            hi = min(hi, -c / b)
        elif b < -1e-14:
            lo = max(lo, -c / b)
        elif c > 1e-9:
            return None
    dn, up = A < -1e-14, A > 1e-14
    # u >= (-B x - C) / A (A < 0) and u <= (-B x - C) / A (A > 0): l_i(x) <= h_j(x)
    pl, ql = -B[dn] / A[dn], -C[dn] / A[dn]
    ph, qh = -B[up] / A[up], -C[up] / A[up]
    al = (pl[:, None] - ph[None, :]).ravel()     # al x + be <= 0
    be = (ql[:, None] - qh[None, :]).ravel()
    pos, neg = al > 1e-14, al < -1e-14
    if pos.any():
        hi = min(hi, float((-be[pos] / al[pos]).min()))
    if neg.any():
        lo = max(lo, float((-be[neg] / al[neg]).max()))
    flat = ~(pos | neg)
    if (be[flat] > 1e-9 * (1.0 + np.abs(be[flat]))).any():
        return None
    if lo > hi + 1e-12 * (1.0 + abs(hi)):
        return None
    return lo, max(lo, hi)


@dataclass
class ToppResult:
    s: np.ndarray        # grid [rad of Chebyshev arc]
    x: np.ndarray        # s'^2 at the grid points
    u: np.ndarray        # s'' on each interval [N]
    t: np.ndarray        # time at the grid points [s]
    feasible: bool
    lo: np.ndarray       # controllable sets
    hi: np.ndarray

    @property
    def duration_s(self) -> float:
        return float(self.t[-1])

    def s_of_t(self, t: np.ndarray) -> np.ndarray:
        """Path position at times t (constant acceleration between grid points)."""
        t = np.clip(np.asarray(t, float), 0.0, self.t[-1])
        k = np.clip(np.searchsorted(self.t, t, side="right") - 1, 0, len(self.s) - 2)
        tau = t - self.t[k]
        sd0 = np.sqrt(np.maximum(self.x[k], 0.0))
        return np.minimum(self.s[k] + sd0 * tau + 0.5 * self.u[k] * tau * tau, self.s[k + 1])


def solve(s: np.ndarray, rows: list[tuple[np.ndarray, np.ndarray, np.ndarray]], x_start: float = 0.0,
          x_end: float = 0.0) -> ToppResult:
    """TOPP-RA on grid ``s`` [N+1] with ``rows[i] = (A_i, B_i, C_i)`` per grid point. Rest to rest by default."""
    s = np.asarray(s, float)
    N = len(s) - 1
    ds = np.diff(s)
    lo, hi = np.zeros(N + 1), np.zeros(N + 1)
    lo[N] = hi[N] = x_end
    feasible = True
    for i in range(N - 1, -1, -1):
        A, B, C = (np.asarray(r, float) for r in rows[i])
        # x + 2 ds u in [lo_(i+1), hi_(i+1)]
        A2 = np.concatenate([A, [2.0 * ds[i], -2.0 * ds[i]]])
        B2 = np.concatenate([B, [1.0, -1.0]])
        C2 = np.concatenate([C, [-hi[i + 1], lo[i + 1]]])
        xr = x_range(A2, B2, C2)
        if xr is None:
            feasible = False
            lo[: i + 1] = hi[: i + 1] = 0.0
            break
        lo[i], hi[i] = max(xr[0], 0.0), max(xr[1], 0.0)
    x = np.zeros(N + 1)
    u = np.zeros(N)
    x[0] = min(max(x_start, lo[0]), hi[0])
    if feasible:
        for i in range(N):
            A, B, C = (np.asarray(r, float) for r in rows[i])
            rhs = -(B * x[i] + C)                  # A u <= rhs
            up = rhs[A > 1e-12] / A[A > 1e-12]
            dn = rhs[A < -1e-12] / A[A < -1e-12]
            u_max = min(up.min() if up.size else BIG_U, (hi[i + 1] - x[i]) / (2.0 * ds[i]))
            u_min = max(dn.max() if dn.size else -BIG_U, (lo[i + 1] - x[i]) / (2.0 * ds[i]))
            ui = u_max if u_max >= u_min else u_min
            u[i] = ui
            x[i + 1] = min(max(x[i] + 2.0 * ds[i] * ui, lo[i + 1]), hi[i + 1])
            u[i] = (x[i + 1] - x[i]) / (2.0 * ds[i])
    sd = np.sqrt(np.maximum(x, 0.0))
    dt = np.where(sd[:-1] + sd[1:] > 1e-12, 2.0 * ds / np.maximum(sd[:-1] + sd[1:], 1e-12), np.inf)
    t = np.concatenate([[0.0], np.cumsum(dt)])
    return ToppResult(s, x, u, t, feasible and bool(np.isfinite(t[-1])), lo, hi)


# ------------------------------------------------------------------ constraint rows (u = s'', x = s'^2)
def rows_box_speed(v_max: float, qd_s: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """|q'(s)| s' <= v_max per joint: x <= (v_max / |q'_j|)^2 (one row, the tightest joint)."""
    m = float(np.abs(qd_s).max())
    if m < 1e-12:
        return np.zeros(0), np.zeros(0), np.zeros(0)
    return np.array([0.0]), np.array([1.0]), np.array([-(v_max / m) ** 2])


def rows_accel(a_max: float, qd_s: np.ndarray, qdd_s: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """|q'_j u + q''_j x| <= a_max per joint (rows for every joint that moves)."""
    keep = (np.abs(qd_s) > 1e-12) | (np.abs(qdd_s) > 1e-12)
    a, b = qd_s[keep], qdd_s[keep]
    return np.concatenate([a, -a]), np.concatenate([b, -b]), np.full(2 * len(a), -a_max)


def rows_speed_cap(x_max: float) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """x <= x_max (a corner's velocity-jump limit, the TCP speed cap)."""
    return np.array([0.0]), np.array([1.0]), np.array([-x_max])


def rows_torque(M_qd: np.ndarray, M_qdd_c: np.ndarray, g: np.ndarray, tau_max: np.ndarray
                ) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """|M q' u + (M q'' + c(q, q')) x + g| <= tau_max per joint (c(q, q') the Coriolis and centrifugal torque at
    unit path speed, quadratic in it)."""
    return (np.concatenate([M_qd, -M_qd]), np.concatenate([M_qdd_c, -M_qdd_c]),
            np.concatenate([g - tau_max, -g - tau_max]))


def rows_friction(R: np.ndarray, p_d: np.ndarray, p_dd: np.ndarray, gvec: np.ndarray, mu: float,
                  f_vac_per_m: float, k: int = 8) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """No slip of the wafer on the paddle. Specific force in the paddle frame f = R^T (a - g), a = p' u + p'' x (the
    wafer centre); paddle normal = R[:, 2]. Kept: f_n >= 0 (pressed on the paddle) and |f_t| <= mu (f_n +
    F_vac / m), the tangential circle replaced by its inscribed k-gon (conservative)."""
    Rt = np.asarray(R, float).T
    fa, fb, fc = Rt @ p_d, Rt @ p_dd, Rt @ (-np.asarray(gvec, float))       # f = fa u + fb x + fc
    A, B, C = [-fa[2]], [-fb[2]], [-fc[2]]                                   # -f_n <= 0
    cosk = np.cos(np.pi / k)
    for th in np.linspace(0.0, 2.0 * np.pi, k, endpoint=False):
        e = np.array([np.cos(th), np.sin(th)])
        # e . f_t - mu cos(pi/k) (f_n + fv) <= 0
        A.append(e @ fa[:2] - mu * cosk * fa[2])
        B.append(e @ fb[:2] - mu * cosk * fb[2])
        C.append(e @ fc[:2] - mu * cosk * (fc[2] + f_vac_per_m))
    return np.array(A), np.array(B), np.array(C)


def stack(*parts: tuple[np.ndarray, np.ndarray, np.ndarray]) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    return tuple(np.concatenate([p[k] for p in parts]) for k in range(3))   # type: ignore[return-value]
