"""ARM-RCK calculation functions shared by rck_calcs.py and ../img/render_rck.py (inputs: rck_params.py)."""
import math

import numpy as np

import rck_params as P

MU0 = 4e-7 * math.pi
G = P.G


def polar(r, a):
    return np.array([r * math.cos(math.radians(a)), r * math.sin(math.radians(a))])


def mag_pull(gap, D=P.MAG_D, T=P.MAG_T, Br=P.MAG_BR, D_t=P.TARGET_D):
    """Pull (N) of an axially magnetised disc on a steel target of diameter D_t across `gap` (mm): Maxwell stress with
    the on-axis field of the disc at the target face, B = Br/2 [(T+z)/sqrt(R^2+(T+z)^2) - z/sqrt(R^2+z^2)], over the
    target face. Ignores the image (steel) enhancement and edge fringing: an estimate, UNVERIFIED; measured with a
    force gauge and set by shims in 04/05 (as the PRS-DCK dock magnet). Returns (B at the face [T], pull [N])."""
    R, z = D / 2, gap
    B = Br / 2 * ((T + z) / math.hypot(R, T + z) - z / math.hypot(R, z))
    A = math.pi * (D_t / 2) ** 2 * 1e-6
    return B, B * B * A / (2 * MU0)


def reactions(cls, m_g, cg, F_lat=(0.0, 0.0), magnet=0.0):
    """Vertical vee reactions (N) for a rigid tool on 3 vees (Fm): weight at cg (x, y, z), a horizontal load F_lat at
    cg, a magnet pull `magnet` (down) at the target. Force balance and moment balance about the plate axis in the vee
    plane (tau = r x F); the lateral vee reactions act in the vee plane and add no moment there."""
    pts = np.array([polar(P.VEE_R, a) for a in P.VEE_ANG[cls]])
    W = m_g / 1000 * G
    loads = [(np.array([cg[0], cg[1]]), W)]
    if magnet:
        loads.append((polar(P.TARGET_R, P.MAG_TAB[cls]), magnet))
    Fz = sum(f for _, f in loads)
    Mx = sum(f * p[1] for p, f in loads)
    My = sum(f * p[0] for p, f in loads)
    h = cg[2] - P.COLLAR_Z[1]
    Mx += h * F_lat[1]
    My += h * F_lat[0]
    A = np.vstack([np.ones(3), pts[:, 1], pts[:, 0]])
    return np.linalg.solve(A, np.array([Fz, Mx, My]))


def tip_margin(cls, cg_xy):
    """distance (mm) of the CG inside the vee triangle (negative = outside)."""
    pts = [polar(P.VEE_R, a) for a in P.VEE_ANG[cls]]
    d = []
    for i in range(3):
        a, b, c = pts[i], pts[(i + 1) % 3], pts[(i + 2) % 3]
        n = np.array([-(b - a)[1], (b - a)[0]])
        n /= np.linalg.norm(n)
        if np.dot(c - a, n) < 0:
            n = -n
        d.append(float(np.dot(np.asarray(cg_xy) - a, n)))
    return min(d)


def magnet_needed(cg, factor=2.0):
    """smallest magnet pull (N) that keeps every vee loaded with `factor` x the docking-tool weight at cg."""
    lo, hi = 0.0, 50.0
    for _ in range(60):
        mid = (lo + hi) / 2
        if min(reactions("D", factor * P.M_DOCK_TOOL, cg, magnet=mid)) >= 0:
            hi = mid
        else:
            lo = mid
    return hi


NEED = magnet_needed((0.0, P.CG_DOCK_Y[1], P.CG_DOCK_Z))


def capture_dir(cls, th, use_posts):
    """capture (mm) for a translation along direction th (rad, Fm). Vee mouth: the ball lands in every vee while the
    offset across each vee is < its depth (90 deg vee: half-mouth = depth). Posts: if a tab moves toward a post on
    its side, the tab-side chamfer meets the post inside gap + chamfer and the funnel guides the tool back."""
    u = np.array([math.cos(th), math.sin(th)])
    d_ok, guided = 9e9, False
    for a in P.VEE_ANG[cls]:
        t = np.array([-math.sin(math.radians(a)), math.cos(math.radians(a))])
        perp = abs(float(u @ t))
        d_ok = min(d_ok, P.VEE_DEPTH[cls] / perp if perp > 1e-9 else 9e9)
        if use_posts and any(s * float(u @ t) > 0.3 for s in P.POST_SIDES[cls][a]):
            guided = True
    if guided:
        d_ok = max(d_ok, P.POST_GAP + P.POST_CHAMFER)
    return min(d_ok, 3.0)
