"""Park cradle outboard support (MCORE-240 Step 0, option A'): 3D frame model of the column and the two cantilevers.

Imported by arm_calcs.py section L. Units: SI inside (m, N, Pa, kg), mm in the reports.

Structure (cad/arm_int_cad.py, cad_report.json "cradle_fixing"): one 1 x 1/8 in 6061-T6 square tube column on the
Carvera base plate P07, two 25 x 25 mm 6061 cantilever plates (P11 at the link6 head height, P10 on top at the link3
head height), each ending in a 3/4 in square 6061 bar spigot under a TPU head. The stack is clamped by one M6 A2-70
tie-rod. Model: Euler-Bernoulli 3D frame (12-DOF beam elements, St Venant torsion), the column clamped at the P07 top,
the tube-in-pocket joints rigid (checked separately for opening under the tie-rod preload), rigid offsets from each
cantilever tip to the head's contact line. Lumped masses at the nodes for the first natural frequency.
"""
from __future__ import annotations

import math

import numpy as np

E_6061, G_6061, SY_6061 = 68.9e9, 26.0e9, 276e6   # 6061-T6: ASM Aerospace Specification Metals data sheet
RIGID = 1e3                                       # stiffness multiplier of the rigid offsets


def tube_props(b: float, t: float) -> dict:
    """Square tube b x b, wall t: area, I, St Venant J (thin wall, Bredt), section modulus, torsion modulus."""
    I_ = (b ** 4 - (b - 2 * t) ** 4) / 12
    A_ = b ** 2 - (b - 2 * t) ** 2
    bm = b - t
    J_ = 4 * (bm ** 2) ** 2 * t / (4 * bm)
    return dict(A=A_, Iy=I_, Iz=I_, J=J_, Z=I_ / (b / 2), Zt=2 * bm ** 2 * t)


def bar_props(w: float, h: float) -> dict:
    """Solid rectangle w (horizontal) x h (vertical): bending about the horizontal axis uses h."""
    a, b_ = max(w, h), min(w, h)
    J_ = a * b_ ** 3 * (1 / 3 - 0.21 * b_ / a * (1 - b_ ** 4 / (12 * a ** 4)))     # Roark table 10.1, case 4
    return dict(A=w * h, Iy=w * h ** 3 / 12, Iz=h * w ** 3 / 12, J=J_, Z=w * h ** 2 / 6, Zz=h * w ** 2 / 6,
                Zt=J_ / b_)


def _beam_k(p0, p1, s, E=E_6061, G=G_6061, scale=1.0):
    """12x12 global stiffness of a 3D beam p0 -> p1 with section s (A, Iy, Iz, J); local y is horizontal."""
    d = np.asarray(p1, float) - np.asarray(p0, float)
    L = float(np.linalg.norm(d))
    ex = d / L
    ref = np.array([0, 0, 1.0]) if abs(ex[2]) < 0.9 else np.array([1.0, 0, 0])
    ey = np.cross(ref, ex)
    ey /= np.linalg.norm(ey)
    ez = np.cross(ex, ey)
    A, Iy, Iz, J = (s["A"] * scale, s["Iy"] * scale, s["Iz"] * scale, s["J"] * scale)
    k = np.zeros((12, 12))
    k[0, 0] = k[6, 6] = E * A / L
    k[0, 6] = k[6, 0] = -E * A / L
    k[3, 3] = k[9, 9] = G * J / L
    k[3, 9] = k[9, 3] = -G * J / L
    for (v, th, I_, sg) in ((1, 5, Iz, 1), (2, 4, Iy, -1)):
        c = E * I_ / L ** 3
        idx = [v, th, v + 6, th + 6]
        m = c * np.array([[12, sg * 6 * L, -12, sg * 6 * L], [sg * 6 * L, 4 * L * L, -sg * 6 * L, 2 * L * L],
                          [-12, -sg * 6 * L, 12, -sg * 6 * L], [sg * 6 * L, 2 * L * L, -sg * 6 * L, 4 * L * L]])
        for a_, ia in enumerate(idx):
            for b_, ib in enumerate(idx):
                k[ia, ib] += m[a_, b_]
    R = np.vstack([ex, ey, ez])
    T = np.zeros((12, 12))
    for i in range(4):
        T[3 * i:3 * i + 3, 3 * i:3 * i + 3] = R
    return T.T @ k @ T, L, R


class Frame:
    def __init__(self):
        self.nodes: list[np.ndarray] = []
        self.elems: list[tuple] = []
        self.mass: dict[int, float] = {}

    def node(self, p) -> int:
        self.nodes.append(np.asarray(p, float))
        return len(self.nodes) - 1

    def beam(self, a: int, b: int, s: dict, name: str, rigid: bool = False):
        self.elems.append((a, b, s, name, rigid))

    def K(self):
        n = len(self.nodes)
        K = np.zeros((6 * n, 6 * n))
        for a, b, s, _nm, rigid in self.elems:
            k, _L, _R = _beam_k(self.nodes[a], self.nodes[b], s, scale=RIGID if rigid else 1.0)
            idx = list(range(6 * a, 6 * a + 6)) + list(range(6 * b, 6 * b + 6))
            K[np.ix_(idx, idx)] += k
        return K

    def solve(self, fixed: int, loads: dict[int, np.ndarray]):
        K = self.K()
        n = len(self.nodes)
        free = [i for i in range(6 * n) if i // 6 != fixed]
        F = np.zeros(6 * n)
        for nd, f in loads.items():
            F[6 * nd:6 * nd + len(f)] += f
        u = np.zeros(6 * n)
        u[free] = np.linalg.solve(K[np.ix_(free, free)], F[free])
        return u

    def member_forces(self, u):
        """End forces of every element in its local frame at node a: (N, Vy, Vz, T, My, Mz) and at node b."""
        out = {}
        for a, b, s, nm, rigid in self.elems:
            if rigid:
                continue
            k, L, R = _beam_k(self.nodes[a], self.nodes[b], s)
            T = np.zeros((12, 12))
            for i in range(4):
                T[3 * i:3 * i + 3, 3 * i:3 * i + 3] = R
            ue = np.r_[u[6 * a:6 * a + 6], u[6 * b:6 * b + 6]]
            kl = T @ k @ T.T
            fl = kl @ (T @ ue)
            out[nm] = (fl[:6], fl[6:], s, L)
        return out

    def first_frequency(self, fixed: int) -> float:
        K = self.K()
        n = len(self.nodes)
        free = [i for i in range(6 * n) if i // 6 != fixed]
        M = np.zeros(6 * n)
        M[:] = 1e-6                                      # massless nodes (rigid offsets): a floor keeps M definite
        for nd, m in self.mass.items():
            M[6 * nd:6 * nd + 3] += m
            M[6 * nd + 3:6 * nd + 6] += m * 1e-6           # small rotary inertia (well-posed eigenproblem)
        Kf = K[np.ix_(free, free)]
        Mf = np.diag(M[free])
        from scipy.linalg import eigh
        w2 = eigh(Kf, Mf, eigvals_only=True, subset_by_index=[0, 0])[0]
        return math.sqrt(max(w2, 0.0)) / 2 / math.pi


def stress(fe) -> tuple[float, float]:
    """Max normal stress (axial + biaxial bending) and shear from torsion at one element end."""
    (f, s) = fe
    N, _Vy, _Vz, T, My, Mz = f
    zy = s.get("Z")
    zz = s.get("Zz", s.get("Z"))
    sig = abs(N) / s["A"] + abs(My) / zy + abs(Mz) / zz
    tau = abs(T) / s["Zt"]
    return sig, tau
