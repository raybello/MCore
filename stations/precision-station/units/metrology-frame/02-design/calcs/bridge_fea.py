#!/usr/bin/env python3
"""PRS-MFR-R04 / R09: bridge stiffness and natural frequencies by 3D frame FEA.

Model: Euler-Bernoulli 3D beam elements (12 dof), consistent mass, numpy only.
  * 2 columns (25.4 x 101.6 bar) from the foot joint to the top.
  * Twin beam plates (12.7 x 63.5) front and back, rigidly joined to the columns (bolted, preloaded
    friction joint: slip moment >> applied loads, see design.md 4.4).
  * Deck + tie plates modelled as 3 cross members (each a 40 mm strip of the two plates acting as flanges).
  * Column base: 6-dof spring to ground from the foot-angle joint estimate (K_BOLT, angle-leg bending).
  * Microscope and dock+tool as rigid point masses; tool working point rigidly linked to the bridge centre.
Load case R04: 0.5 N vertical at the tool working point (plus a 0.5 N lateral case for information).
Granite bending between bridge feet and stage base is added analytically.
Self-check: simply supported beam and cantilever frequency against closed form (asserts).

Run:  python3 bridge_fea.py            (writes bridge_fea_results.md next to this file)
"""
from __future__ import annotations

import math
from pathlib import Path

import numpy as np

import params as P

M = 1e-3  # mm -> m


# ---------------------------------------------------------------- element matrices
def rect_section(b, h):
    """b along local y, h along local z (m). Returns A, Iy (about local y), Iz, J."""
    A = b * h
    Iy = b * h**3 / 12
    Iz = h * b**3 / 12
    a, c = max(b, h), min(b, h)
    J = a * c**3 * (1 / 3 - 0.21 * c / a * (1 - c**4 / (12 * a**4)))  # Roark, rectangular torsion
    return A, Iy, Iz, J


def local_k(E, G, A, Iy, Iz, J, L):
    k = np.zeros((12, 12))
    def put(i, j, v):
        k[i, j] += v
        if i != j:
            k[j, i] += v
    ea = E * A / L
    put(0, 0, ea); put(6, 6, ea); put(0, 6, -ea)
    gj = G * J / L
    put(3, 3, gj); put(9, 9, gj); put(3, 9, -gj)
    # bending in local x-y plane (Iz): dofs v1=1, rz1=5, v2=7, rz2=11
    c = E * Iz / L**3
    put(1, 1, 12 * c); put(7, 7, 12 * c); put(1, 7, -12 * c)
    put(1, 5, 6 * L * c); put(1, 11, 6 * L * c); put(7, 5, -6 * L * c); put(7, 11, -6 * L * c)
    put(5, 5, 4 * L**2 * c); put(11, 11, 4 * L**2 * c); put(5, 11, 2 * L**2 * c)
    # bending in local x-z plane (Iy): dofs w1=2, ry1=4, w2=8, ry2=10
    c = E * Iy / L**3
    put(2, 2, 12 * c); put(8, 8, 12 * c); put(2, 8, -12 * c)
    put(2, 4, -6 * L * c); put(2, 10, -6 * L * c); put(8, 4, 6 * L * c); put(8, 10, 6 * L * c)
    put(4, 4, 4 * L**2 * c); put(10, 10, 4 * L**2 * c); put(4, 10, 2 * L**2 * c)
    return k


def local_m(rho, A, J, Iy, Iz, L):
    """Consistent mass (Przemieniecki)."""
    m = np.zeros((12, 12))
    mm = rho * A * L
    def put(i, j, v):
        m[i, j] += v
        if i != j:
            m[j, i] += v
    put(0, 0, mm / 3); put(6, 6, mm / 3); put(0, 6, mm / 6)
    ip = rho * (Iy + Iz) * L
    put(3, 3, ip / 3); put(9, 9, ip / 3); put(3, 9, ip / 6)
    for (v1, r1, v2, r2, s) in ((1, 5, 7, 11, 1), (2, 4, 8, 10, -1)):
        put(v1, v1, 13 * mm / 35); put(v2, v2, 13 * mm / 35); put(v1, v2, 9 * mm / 70)
        put(v1, r1, s * 11 * L * mm / 210); put(v2, r2, -s * 11 * L * mm / 210)
        put(v1, r2, -s * 13 * L * mm / 420); put(v2, r1, s * 13 * L * mm / 420)
        put(r1, r1, L**2 * mm / 105); put(r2, r2, L**2 * mm / 105); put(r1, r2, -L**2 * mm / 140)
    return m


def rotation(p1, p2, ref):
    ex = (p2 - p1) / np.linalg.norm(p2 - p1)
    if abs(np.dot(ex, ref)) > 0.99:
        ref = np.array([1.0, 0, 0]) if abs(ex[0]) < 0.9 else np.array([0, 1.0, 0])
    ey = np.cross(ref, ex); ey /= np.linalg.norm(ey)
    ez = np.cross(ex, ey)
    lam = np.vstack([ex, ey, ez])
    T = np.zeros((12, 12))
    for i in range(4):
        T[3 * i:3 * i + 3, 3 * i:3 * i + 3] = lam
    return T


class Frame:
    def __init__(self):
        self.nodes: list[np.ndarray] = []
        self.elems = []
        self.springs = []   # (node, 6-vector of stiffness to ground)
        self.masses = []    # (node, m, Ixx, Iyy, Izz)

    def node(self, x, y, z):
        self.nodes.append(np.array([x, y, z], float))
        return len(self.nodes) - 1

    def beam(self, a, b, E, G, rho, A, Iy, Iz, J, ref=(0, 0, 1)):
        self.elems.append((a, b, E, G, rho, A, Iy, Iz, J, np.array(ref, float)))

    def rigid(self, a, b):
        # very stiff, massless link
        self.beam(a, b, P.ST_E * 1e3, P.ST_E * 4e2, 0.0, 1e-2, 1e-5, 1e-5, 2e-5)

    def assemble(self):
        n = 6 * len(self.nodes)
        K = np.zeros((n, n)); Mm = np.zeros((n, n))
        for (a, b, E, G, rho, A, Iy, Iz, J, ref) in self.elems:
            p1, p2 = self.nodes[a], self.nodes[b]
            L = np.linalg.norm(p2 - p1)
            T = rotation(p1, p2, ref)
            ke = T.T @ local_k(E, G, A, Iy, Iz, J, L) @ T
            me = T.T @ local_m(rho, A, J, Iy, Iz, L) @ T
            idx = np.r_[6 * a:6 * a + 6, 6 * b:6 * b + 6]
            K[np.ix_(idx, idx)] += ke
            Mm[np.ix_(idx, idx)] += me
        for (nd, kv) in self.springs:
            K[6 * nd:6 * nd + 6, 6 * nd:6 * nd + 6] += np.diag(kv)
        for (nd, m, ixx, iyy, izz) in self.masses:
            Mm[6 * nd:6 * nd + 6, 6 * nd:6 * nd + 6] += np.diag([m, m, m, ixx, iyy, izz])
        return K, Mm

    def static(self, loads):
        K, _ = self.assemble()
        f = np.zeros(K.shape[0])
        for nd, vec in loads:
            f[6 * nd:6 * nd + 6] += vec
        return np.linalg.solve(K, f)

    def modes(self, count=6):
        """Generalised eigenproblem.  Dofs held by ground springs >= 1e14 are removed (clamped);
        massless dofs (rigid-link nodes) are removed by exact static (Guyan) condensation, so the
        Cholesky factor of M stays well conditioned."""
        K, Mm = self.assemble()
        n = K.shape[0]
        clamped = np.zeros(n, bool)
        for (nd, kv) in self.springs:
            clamped[6 * nd:6 * nd + 6] |= np.asarray(kv) >= 1e14
        massless = np.abs(Mm).sum(axis=1) < 1e-12
        s = np.where(~clamped & massless)[0]
        m = np.where(~clamped & ~massless)[0]
        Kc = K[np.ix_(m, m)] - K[np.ix_(m, s)] @ np.linalg.solve(K[np.ix_(s, s)], K[np.ix_(s, m)])
        Mc = Mm[np.ix_(m, m)]
        L = np.linalg.cholesky(Mc)
        Li = np.linalg.inv(L)
        w2, v = np.linalg.eigh(Li @ Kc @ Li.T)
        return np.sqrt(np.maximum(w2[:count], 0)) / (2 * math.pi), (Li.T @ v)[:, :count]


# ---------------------------------------------------------------- self-check
def self_check():
    E, G, rho = P.AL_E, P.AL_G, P.AL_RHO * 1e9
    A, Iy, Iz, J = rect_section(0.02, 0.04)
    # simply supported, centre load, 4 elements
    f = Frame(); L = 0.3
    ns = [f.node(x, 0, 0) for x in np.linspace(0, L, 5)]
    for a, b in zip(ns, ns[1:]):
        f.beam(a, b, E, G, rho, A, Iy, Iz, J)
    f.springs.append((ns[0], [1e15, 1e15, 1e15, 1e15, 0, 0]))
    f.springs.append((ns[-1], [0, 1e15, 1e15, 0, 0, 0]))
    u = f.static([(ns[2], [0, 0, -100, 0, 0, 0])])
    exact = 100 * L**3 / (48 * E * Iy)
    assert abs(-u[6 * ns[2] + 2] / exact - 1) < 1e-3, "SS beam check failed"
    # cantilever first frequency: 1.875^2/(2 pi L^2) sqrt(EI/(rho A))
    f = Frame()
    ns = [f.node(x, 0, 0) for x in np.linspace(0, L, 11)]
    for a, b in zip(ns, ns[1:]):
        f.beam(a, b, E, G, rho, A, Iy, Iz, J)
    f.springs.append((ns[0], [1e15] * 6))
    fr, _ = f.modes(1)
    exact = 1.8751**2 / (2 * math.pi * L**2) * math.sqrt(E * min(Iy, Iz) / (rho * A))
    assert abs(fr[0] / exact - 1) < 5e-3, f"cantilever check failed {fr[0]} vs {exact}"
    return True


# ---------------------------------------------------------------- base joint springs
def base_springs(scale=1.0):
    """Column-base 6-dof spring from the two foot angles (front + back). See design.md 4.4."""
    kb = P.K_BOLT
    t, w = P.ANG_T * M, P.ANG_L * M
    a = (P.FOOT_BOLT_Y - (P.COL_Y / 2 + P.ANG_T)) * M          # heel-to-bolt lever of horizontal leg
    k_leg = 3 * P.AL_E * (w * t**3 / 12) / a**3
    k_ang = 1 / (1 / k_leg + 1 / (2 * kb))                      # leg bending in series with 2 bolts
    arm = (P.COL_Y / 2 + P.ANG_T / 2) * M
    k_rx = 2 * k_ang * arm**2                                   # fore-aft rocking (about X)
    k_ry = 2 * 2 * kb * (P.FOOT_BOLT_DX * M) ** 2               # side rocking (about Y): 4 bolts at +/-dx
    k_t = 4 * kb                                                # translations: 4 bolts, friction/shear
    k_rz = 2 * 2 * kb * (P.FOOT_BOLT_Y * M) ** 2 * 0 + 1e5      # twist: taken low, 1e5 N m/rad
    return np.array([2 * k_t, 2 * k_t, k_t, k_rx, k_ry, k_rz]) * scale, dict(
        k_leg=k_leg, k_ang=k_ang, k_rx=k_rx, k_ry=k_ry)


# ---------------------------------------------------------------- bridge model
def build(clear_h, base_scale=1.0, payload=True, box_eff=1.0):
    f = Frame()
    E, G, rho = P.AL_E, P.AL_G, P.AL_RHO * 1e9
    cx = P.COL_CX * M
    z_tie_bot = clear_h * M
    z_beam = z_tie_bot + P.PLATE_T * M + P.BEAM_H / 2 * M      # beam-plate centroid
    z_deck = z_tie_bot + (P.PLATE_T + P.BEAM_H + P.PLATE_T / 2) * M
    z_tie = z_tie_bot + P.PLATE_T / 2 * M
    col = rect_section(P.COL_X * M, P.COL_Y * M)   # vertical column, ref Y: local y = global X, local z = global Y
    nodes = {}
    for side in (-1, 1):
        base = f.node(side * cx, 0, P.COL_GAP * M)
        joint = f.node(side * cx, 0, z_beam)
        top = f.node(side * cx, 0, P.COL_Z * M + P.COL_GAP * M)
        f.beam(base, joint, E, G, rho, *col, ref=(0, 1, 0))
        f.beam(joint, top, E, G, rho, *col, ref=(0, 1, 0))
        kv, info = base_springs(base_scale)
        f.springs.append((base, kv))
        nodes[("base", side)] = base
        nodes[("joint", side)] = joint
    # Beam = closed box: twin web plates + full-length deck (top) and tie (bottom) flange plates,
    # bolted (design.md 4.4).  `box_eff` knocks down the bolted-box properties for sensitivity.
    ow, oh = P.PLATE_Y * M, (P.BEAM_H + 2 * P.PLATE_T) * M
    iw, ih = (P.PLATE_Y - 2 * P.BEAM_T) * M, P.BEAM_H * M
    t = P.PLATE_T * M
    def box(window):
        fw = ow - (P.WINDOW_D * M if window else 0)          # flange width left beside the window
        A = 2 * P.BEAM_T * M * ih + 2 * fw * t
        Iy = 2 * (P.BEAM_T * M * ih**3 / 12) + 2 * (fw * t**3 / 12 + fw * t * ((oh - t) / 2) ** 2)
        Iz = 2 * (ih * (P.BEAM_T * M) ** 3 / 12 + ih * P.BEAM_T * M * ((ow - P.BEAM_T * M) / 2) ** 2) + 2 * t * fw**3 / 12
        Am = (ow - P.BEAM_T * M) * (oh - t)
        per = 2 * ((ow - P.BEAM_T * M) / t * t + (oh - t))
        J = 4 * Am**2 * t / per
        if window:
            J *= 0.5            # window cuts both flanges: take half the closed-section torsion constant
        return A * box_eff, Iy * box_eff, Iz * box_eff, J * box_eff
    xs = [-cx, -0.09, -0.03, 0.0, 0.03, 0.09, cx]
    row = [nodes[("joint", -1)]] + [f.node(x, 0, z_beam) for x in xs[1:-1]] + [nodes[("joint", 1)]]
    for i, (a, b) in enumerate(zip(row, row[1:])):
        A_, Iy_, Iz_, J_ = box(window=abs(xs[i] + xs[i + 1]) / 2 < 0.031)
        rho_eff = rho * (2 * P.BEAM_T * ih * M + 2 * ow * t) / A_   # real material mass
        f.beam(a, b, E, G, rho_eff, A_, Iy_, Iz_, J_, ref=(0, 0, 1))
    centre = row[3]
    plate_mass = 0.0
    tip = f.node(0, 0, z_tie_bot - P.TIP_BELOW_TIE * M)
    f.rigid(centre, tip)
    if payload:
        mic = f.node(0, 0, z_deck + (P.PLATE_T / 2 + P.MICRO_CG_ABOVE_DECK) * M)
        f.rigid(centre, mic)
        m = P.M_MICROSCOPE
        f.masses.append((mic, m, m * 0.06**2 / 6, m * 0.06**2 / 6, m * 0.06**2 / 6))
        dock = f.node(0, P.DOCK_OFFSET_Y * M, z_tie - 0.03)
        f.rigid(centre, dock)
        m = P.M_DOCK_TOOL
        f.masses.append((dock, m, m * 0.04**2 / 6, m * 0.04**2 / 6, m * 0.04**2 / 6))
    return f, tip, info, dict(z_beam=z_beam, plate_mass=plate_mass)


def granite_bending():
    """Granite as a simply supported beam between the bridge feet, stage reaction at centre (conservative:
    real plate is 300 wide and the load spreads over the stage base)."""
    L = 2 * P.COL_CX * M
    b, h = P.GRANITE["y"] * M, P.GRANITE["z"] * M
    I = b * h**3 / 12
    return 0.5 * L**3 / (48 * P.GR_E * I)


CASES = ((1.0, 1.0, "nominal"), (0.1, 1.0, "foot joint 0.1×"), (1.0, 0.5, "bolted box 0.5×"))


def main():
    assert self_check()
    out = ["# Bridge frame FEA results (generated by bridge_fea.py — do not edit)", ""]
    out.append("Self-check: simply supported beam and cantilever frequency match closed form (< 0.5 %).")
    out.append("")
    kv, info = base_springs()
    out.append(f"Base joint estimate per column: k_leg = {info['k_leg']:.3g} N/m, "
               f"k_rx (fore-aft rocking) = {info['k_rx']:.3g} N·m/rad, k_ry (side rocking) = {info['k_ry']:.3g} N·m/rad")
    out.append("")
    gb = granite_bending()
    out.append("## R04 static: 0.5 N at the tool working point")
    out.append("")
    out.append("| Clear height (mm) | Case | Vertical tip δ, bridge (µm) | + granite (µm) | Lateral δ for 0.5 N in X (µm) | in Y (µm) | R04 ≤ 0.2 µm |")
    out.append("|---|---|---|---|---|---|---|")
    worst = 0.0
    for h in P.CLEAR_HEIGHTS:
        for scale, eff, label in CASES:
            f, tip, _, _ = build(h, scale, box_eff=eff)
            uz = f.static([(tip, [0, 0, -0.5, 0, 0, 0])])[6 * tip + 2]
            ux = f.static([(tip, [0.5, 0, 0, 0, 0, 0])])[6 * tip + 0]
            uy = f.static([(tip, [0, 0.5, 0, 0, 0, 0])])[6 * tip + 1]
            tot = abs(uz) + gb
            worst = max(worst, tot)
            out.append(f"| {h:.1f} | {label} | {abs(uz)*1e6:.4f} | {tot*1e6:.4f} | {abs(ux)*1e6:.4f} | {abs(uy)*1e6:.4f} | {'PASS' if tot <= 0.2e-6 else 'FAIL'} |")
    out.append("")
    out.append(f"Granite bending term (SS beam, L = {2*P.COL_CX:.1f} mm, E = {P.GR_E/1e9:.0f} GPa): {gb*1e6:.5f} µm.")
    out.append(f"**Worst vertical tip deflection: {worst*1e6:.4f} µm vs 0.2 µm → margin × {0.2e-6/worst:.0f}.**")
    out.append("")
    out.append("## R09 modal: first 4 natural frequencies (Hz), with payload")
    out.append("")
    out.append("| Clear height (mm) | Case | f1 | f2 | f3 | f4 | R09 f1 ≥ 200 Hz |")
    out.append("|---|---|---|---|---|---|---|")
    fmin = 1e9
    for h in P.CLEAR_HEIGHTS:
        for scale, eff, label in CASES:
            f, _, _, _ = build(h, scale, box_eff=eff)
            fr, phi = f.modes(4)
            if scale == 1.0 and eff == 1.0:
                fmin = min(fmin, fr[0])
            out.append(f"| {h:.1f} | {label} | " + " | ".join(f"{x:.0f}" for x in fr) +
                       f" | {'PASS' if fr[0] >= 200 else 'FAIL'} |")
    out.append("")
    out.append(f"**Lowest f1 with nominal joints: {fmin:.0f} Hz.** The 'foot joint 0.1×' and 'bolted box 0.5×' rows "
               "show sensitivity to the unverified joint stiffnesses; the tap test in 05-verification measures the real value.")
    path = Path(__file__).with_name("bridge_fea_results.md")
    path.write_text("\n".join(out) + "\n")
    print("\n".join(out))


if __name__ == "__main__":
    main()
