#!/usr/bin/env python3
"""PRS-MFR-R04 / R09: bridge stiffness and natural frequencies by 3D frame FEA (design rev. B, plan v1.2).

Model: Euler-Bernoulli 3D beam elements (12 dof), consistent mass, numpy only.
  * 2 columns (COL_X x COL_Y 6061) standing on the granite; column base = 6-dof spring (end-face contact
    + foot angles + granite bolts), see base_springs().
  * Bridge plate behind the axis (25.4 x 150 6061, back pockets), beam elements along X; bolted to the column
    back faces by 2 bolt rows per column, each row a two-node joint spring (friction shear + face contact).
  * Microscope (PRS-OPT 1.25 kg, CG 45 mm in front of the face) rigid to the plate centre.
  * Dock + heaviest tool (PRS-DCK 0.417 + 0.25 kg) lumped half on each column front face at the dock bolts:
    the dock bar is NOT counted as a tie between the columns (conservative for f1).
Load case R04 (scope: bridge deflection only, task brief / MCORE-67): 0.5 N vertical at the tool working point,
carried by a rigid dock bar to the two column front faces; the tip moves with those faces (rigid-body lever).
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
        self.springs2 = []  # (node a, node b, 6-vector): two-node joint spring in global axes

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
        for (a, b, kv) in self.springs2:
            kd = np.diag(kv)
            ia, ib = slice(6 * a, 6 * a + 6), slice(6 * b, 6 * b + 6)
            K[ia, ia] += kd; K[ib, ib] += kd; K[ia, ib] -= kd; K[ib, ia] -= kd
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
def base_springs(col_x=P.COL_X, scale=1.0):
    """Column-base 6-dof spring to the granite (design.md 2.3).

    The milled column end face bears on the granite, clamped by the front and back foot angles (4 granite M6).
    Rocking = end-face contact (K_CONTACT x second moment of the end face) + granite bolts; translations =
    friction (8 bolts); twist taken at 10 % of the bolt-shear value.  `scale` multiplies everything."""
    kc, kb = P.K_CONTACT, P.K_BOLT
    b, d = col_x * M, P.COL_Y * M                      # end face: b along X, d along Y
    kz = kc * b * d + 4 * kb
    # fore-aft rocking (about X): contact + the two angles (leg bending in series with their bolts, as v1.0)
    t, w = P.ANG_T * M, P.ANG_L * M
    a = (P.FOOT_BOLT_Y - (P.COL_Y / 2 + P.ANG_T)) * M
    k_leg = 3 * P.AL_E * (w * t**3 / 12) / a**3
    k_ang = 1 / (1 / k_leg + 1 / (2 * kb))
    arm = (P.COL_Y / 2 + P.ANG_T / 2) * M
    k_rx = kc * b * d**3 / 12 + 2 * k_ang * arm**2
    # side rocking (about Y): contact + 4 granite bolts at +/- FOOT_BOLT_DX
    k_ry = kc * d * b**3 / 12 + 4 * kb * (P.FOOT_BOLT_DX * M) ** 2
    k_t = 8 * kb
    k_rz = 0.1 * 8 * kb * (P.FOOT_BOLT_Y * M) ** 2
    kv = np.array([k_t, k_t, kz, k_rx, k_ry, k_rz]) * scale
    return kv, dict(kz=kz, k_rx=k_rx, k_ry=k_ry, k_rz=k_rz)


def column_section(col_x, z_mm):
    """Column section (m units) at height z: local y = global X (width col_x), local z = global Y (depth).
    Between the pockets' z limits the front and/or back face has a w x d pocket centred in X."""
    b, h = col_x * M, P.COL_Y * M
    A, Iy, Iz, J = rect_section(b, h)
    pk = P.COL_POCKET
    w, d = pk["w"] * M, pk["d"] * M
    n = sum(lo < z_mm < hi for lo, hi in (pk["front"], pk["back"]))
    if n:
        A -= n * w * d
        Iz -= n * d * w**3 / 12                                   # bending in X (about the column's Y axis)
        Iy -= n * (w * d**3 / 12 + w * d * (h / 2 - d / 2) ** 2)  # bending in Y
        J = rect_section(b - w, h)[3] + rect_section(w, h - n * d)[3]
    return A, Iy, Iz, J


def plate_section(x_mid):
    """Bridge plate section as a beam along X at station x (m units). Local y = global Y (thickness),
    local z = global Z (height).  End flanges (|x| > span/2) are 14.6 thick; pocket zone removes 12.7 x 110."""
    H = P.BP_H * M
    half = P.CLEAR_SPAN / 2
    if abs(x_mid) * 1e3 > half:
        T = P.BP_FLANGE_T * M
        A, Iy, Iz, J = rect_section(T, H)
        return A, Iy, Iz, J
    T = P.BP_T * M
    A, Iy, Iz, J = rect_section(T, H)
    pk = P.BP_POCKET
    in_pocket = any(abs(abs(x_mid) * 1e3 - abs(xc)) < pk["w"] / 2 for xc in pk["xs"])
    if in_pocket:
        d, hp = pk["d"] * M, pk["h"] * M
        A -= d * hp
        Iz_rem = hp * d**3 / 12 + d * hp * ((T - d) / 2) ** 2      # bending in Y (local z axis = Z, so Iz)
        Iy -= d * hp**3 / 12
        Iz -= Iz_rem
        J = rect_section(T - d, H)[3] + 2 * rect_section(d, (H - hp) / 2)[3]
    return A, Iy, Iz, J


# ---------------------------------------------------------------- bridge model
def build(clear_h, col_x=P.COL_X, base_scale=1.0, joint_scale=1.0):
    f = Frame()
    E, G, rho = P.AL_E, P.AL_G, P.AL_RHO * 1e9
    cx = (P.CLEAR_SPAN / 2 + col_x / 2) * M
    zd = sum(P.DOCK_BOLT_Z) / 2 * M
    zc = (clear_h + P.BP_H / 2) * M
    yb = (P.OPT_FACE_Y + P.BP_T / 2) * M                       # plate centroid line (pad)
    yface = P.COL_BACK_Y * M
    zr = [(clear_h + r) * M for r in P.BP_ROWS]
    nd = {}
    pk = P.COL_POCKET
    edges = {pk["front"][0] * M, pk["front"][1] * M, pk["back"][1] * M}
    for s in (-1, 1):
        zs = sorted({0.0, 0.18, zd, *zr, P.COL_Z * M} | edges)
        ns = [f.node(s * cx, 0, z) for z in zs]
        for a, b in zip(ns, ns[1:]):
            zm = (f.nodes[a][2] + f.nodes[b][2]) / 2 / M
            f.beam(a, b, E, G, rho, *column_section(col_x, zm), ref=(0, 1, 0))
        kv, info = base_springs(col_x, base_scale)
        f.springs.append((ns[0], kv))
        nd[("dock", s)] = ns[zs.index(zd)]
        for i, z in enumerate(zr):
            nd[(f"r{i}", s)] = ns[zs.index(z)]
    # plate beam along X
    xs = [-cx, -0.105, -0.07, -0.035, 0.0, 0.035, 0.07, 0.105, cx]
    row = [f.node(x, yb, zc) for x in xs]
    for a, b in zip(row, row[1:]):
        xm = (f.nodes[a][0] + f.nodes[b][0]) / 2
        A, Iy, Iz, J = plate_section(xm)
        f.beam(a, b, E, G, rho, A, Iy, Iz, J, ref=(0, 0, 1))
    # bolted joints: 2 rows per column, each a two-node spring at the back face
    kr = P.K_PLATE_ROW * joint_scale
    k_face = 1e9 * joint_scale                                # contact normal to the face (Y)
    kv_row = [kr, k_face, kr, 1e6 * joint_scale, 2 * P.K_BOLT * (P.BP_BOLT_DX * M) ** 2 * joint_scale,
              1e6 * joint_scale]
    for s, pend in ((-1, row[0]), (1, row[-1])):
        for i, z in enumerate(zr):
            key = f"r{i}"
            fc = f.node(s * cx, yface, z); f.rigid(nd[(key, s)], fc)
            fp = f.node(s * cx, yface, z); f.rigid(pend, fp)
            f.springs2.append((fc, fp, kv_row))
    centre = row[4]
    mic = f.node(P.MICRO_CG[0] * M, P.MICRO_CG[1] * M, P.MICRO_CG[2] * M)
    f.rigid(centre, mic)
    m = P.M_MICROSCOPE
    f.masses.append((mic, m, m * 0.30**2 / 12, m * 0.30**2 / 12, m * 0.08**2 / 12))   # tall tube train (UNVERIFIED)
    dock_nodes = []
    for s in (-1, 1):
        dn = f.node(s * P.DOCK_BOLT_X * M, P.COL_FRONT_Y * M, zd)
        f.rigid(nd[("dock", s)], dn)
        m = (P.M_DOCK + P.M_TOOL) / 2
        f.masses.append((dn, m, 1e-5, 1e-5, 1e-5))
        dock_nodes.append(dn)
    return f, dock_nodes, mic, centre


def tip_response(f, dock_nodes, F):
    """0.5 N at the tool working point (0, 0, H_w), split equally on the two dock-bar ends (rigid bar)."""
    tip = np.array([0.0, 0.0, P.H_W * M])
    F = np.asarray(F, float) / 2
    loads = []
    for dn in dock_nodes:
        r = tip - f.nodes[dn]
        loads.append((dn, np.r_[F, np.cross(r, F)]))
    u = f.static(loads)
    disp = []
    for dn in dock_nodes:
        r = tip - f.nodes[dn]
        ut, th = u[6 * dn:6 * dn + 3], u[6 * dn + 3:6 * dn + 6]
        disp.append(ut + np.cross(th, r))
    return np.mean(disp, axis=0)


def mode_label(f, phi_full_vec, mic):
    v = phi_full_vec[6 * mic:6 * mic + 3]
    return "XYZ"[int(np.argmax(np.abs(v)))] + " at microscope"


def modes_full(f, count=4):
    """modes() returns shapes on the reduced dofs; recompute a full-length vector for labelling."""
    K, Mm = f.assemble()
    n = K.shape[0]
    clamped = np.zeros(n, bool)
    for (nd_, kv) in f.springs:
        clamped[6 * nd_:6 * nd_ + 6] |= np.asarray(kv) >= 1e14
    massless = np.abs(Mm).sum(axis=1) < 1e-12
    s = np.where(~clamped & massless)[0]
    m = np.where(~clamped & ~massless)[0]
    fr, ph = f.modes(count)
    full = np.zeros((n, count))
    full[m] = ph
    full[s] = -np.linalg.solve(K[np.ix_(s, s)], K[np.ix_(s, m)] @ ph)
    return fr, full


def granite_bending(col_x=P.COL_X):
    """Information only (outside the R04 scope): granite as a simply supported beam between the columns,
    0.5 N reaction at the centre."""
    L = 2 * (P.CLEAR_SPAN / 2 + col_x / 2) * M
    b, h = P.GRANITE["y"] * M, P.GRANITE["z"] * M
    return 0.5 * L**3 / (48 * P.GR_E * b * h**3 / 12)


CASES = ((1.0, 1.0, "nominal"), (0.1, 1.0, "foot joint 0.1×"), (1.0, 0.1, "plate joint 0.1×"))
SECTIONS = (1.0 * 25.4, 1.5 * 25.4, 1.75 * 25.4)


def main():
    assert self_check()
    out = ["# Bridge frame FEA results (generated by bridge_fea.py — do not edit)", "",
           "Design rev. B (plan v1.2). Self-check: simply supported beam and cantilever frequency match closed form "
           "(< 0.5 %).", ""]
    kv, info = base_springs()
    out.append(f"Column base spring (per column, {P.COL_X:.1f} mm column): k_z = {info['kz']:.3g} N/m, "
               f"k_rx (fore-aft rocking) = {info['k_rx']:.3g} N·m/rad, k_ry (side rocking) = {info['k_ry']:.3g} N·m/rad, "
               f"k_rz = {info['k_rz']:.3g} N·m/rad.")
    out += ["", "## 1. Column section study (R09 f1, nominal joints)", "",
            "Plate joint stiffness per row is the chosen-design value in every row. Why the 1 × 4 in bar of v1.0 is not kept: at the raised height the first mode is the portal swaying in X "
            "on the weak axis of the columns.", "",
            "| Column X × Y (mm) | f1 at 260 | f1 at 310 | f1 at 310, foot joint 0.1× |", "|---|---|---|---|"]
    for cxw in SECTIONS:
        r = []
        for h, bs in ((260.0, 1.0), (310.0, 1.0), (310.0, 0.1)):
            fm, *_ = build(h, cxw, bs)
            r.append(fm.modes(1)[0][0])
        out.append(f"| {cxw:.2f} × {P.COL_Y:.1f} | {r[0]:.0f} | {r[1]:.0f} | {r[2]:.0f} |")
    out += ["", f"Chosen: **{P.COL_X:.2f} × {P.COL_Y:.1f}** (1.75 × 4 in 6061, front/back lightening pockets), the widest "
            "section whose outer face stays on the granite (149.45 ≤ 152.4). Wider is not possible; f1 is then set by the "
            "base contact and the plate joint (section 3). Rows of this table use the same pocket, joint and payload model.", ""]

    gb = granite_bending()
    out += ["## 2. R04 static: 0.5 N at the tool working point (bridge deflection only)", "",
            "| Clear height (mm) | Case | Vertical tip δ (µm) | Lateral δ, 0.5 N in X (µm) | in Y (µm) | R04 ≤ 0.2 µm |",
            "|---|---|---|---|---|---|"]
    worst = 0.0
    for h in P.CLEAR_HEIGHTS:
        for bs, js, label in CASES:
            fm, dn, *_ = build(h, P.COL_X, bs, js)
            uz = abs(tip_response(fm, dn, [0, 0, -0.5])[2])
            ux = abs(tip_response(fm, dn, [0.5, 0, 0])[0])
            uy = abs(tip_response(fm, dn, [0, 0.5, 0])[1])
            worst = max(worst, uz)
            out.append(f"| {h:.1f} | {label} | {uz*1e6:.4f} | {ux*1e6:.4f} | {uy*1e6:.4f} | "
                       f"{'PASS' if uz <= 0.2e-6 else 'FAIL'} |")
    out += ["", f"**Worst vertical tip deflection (bridge): {worst*1e6:.4f} µm vs 0.2 µm → margin × {0.2e-6/worst:.0f}.** "
            f"For information (outside the R04 scope): granite bending between the columns adds {gb*1e6:.5f} µm.", ""]

    out += ["## 3. R09 modal: first 4 natural frequencies (Hz), with payload", "",
            "| Clear height (mm) | Case | f1 | f2 | f3 | f4 | f1 mode | R09 f1 ≥ 200 Hz |", "|---|---|---|---|---|---|---|---|"]
    fmin, fmin_case = 1e9, {}
    for h in P.CLEAR_HEIGHTS:
        for bs, js, label in CASES:
            fm, dn, mic, _ = build(h, P.COL_X, bs, js)
            fr, full = modes_full(fm, 4)
            fmin_case[label] = min(fmin_case.get(label, 1e9), fr[0])
            if label == "nominal":
                fmin = min(fmin, fr[0])
            out.append(f"| {h:.1f} | {label} | " + " | ".join(f"{x:.0f}" for x in fr) +
                       f" | {mode_label(fm, full[:, 0], mic)} | {'PASS' if fr[0] >= 200 else 'FAIL'} |")
    out += ["", f"**Lowest f1 with nominal joints: {fmin:.0f} Hz (R09 ≥ 200 Hz).** Lowest f1 with the foot joint at 0.1×: "
            f"{fmin_case['foot joint 0.1×']:.0f} Hz; with the plate joint at 0.1×: {fmin_case['plate joint 0.1×']:.0f} Hz. "
            "The joint rows show sensitivity to the unverified joint stiffnesses; the tap test in 05-verification measures "
            "the real value, and the fallback (inboard foot brackets) is in design.md § 9.", ""]
    fb = []
    for h in (P.CLEAR_HEIGHTS[0], P.CLEAR_HEIGHTS[-1]):
        fm, *_ = build(h, P.COL_X, 3.0, 1.0)
        fb.append(fm.modes(1)[0][0])
    out += ["## 4. Fallback estimate: inboard foot brackets (design.md § 9)", "",
            "A milled bracket on the inner face of each column, bolted to two more granite inserts at |x| ≈ 95, widens the "
            "rocking base in X from 44.45 mm to ≈ 57 mm and adds a bolt pair; modelled here as the column base spring × 3 "
            f"(estimate). f1 = {fb[0]:.0f} Hz at 260 and {fb[1]:.0f} Hz at 310. Built only if the tap test fails (task brief: "
            "ADR only then).", ""]
    path = Path(__file__).with_name("bridge_fea_results.md")
    path.write_text("\n".join(out) + "\n")
    print("\n".join(out))


if __name__ == "__main__":
    main()
