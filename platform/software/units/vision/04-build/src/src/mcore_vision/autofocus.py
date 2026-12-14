"""Autofocus by Z sweep (SW-VIS-R04, PRS-OPT-R05). Time and repeat budget: design calcs section 5.

Metric: normalised Tenengrad, mean(|grad I|^2) / mean(I)^2, so that LED or exposure drift does not move the
peak. Sweep: coarse steps of ~DOF/2 over the search range, then fine steps around the best coarse point; the
peak is the vertex of a parabola fitted to log(metric) of the top points (a Gaussian in z).
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np


def sharpness(img: np.ndarray) -> float:
    im = np.asarray(img, dtype=np.float64)
    gx = im[:, 2:] - im[:, :-2]
    gy = im[2:, :] - im[:-2, :]
    m = im.mean()
    return float(((gx[1:-1, :] ** 2).mean() + (gy[:, 1:-1] ** 2).mean()) / (m * m + 1e-12))


def gaussian_peak(z: np.ndarray, m: np.ndarray, n_top: int = 5) -> float:
    """Vertex of a parabola through log(metric) of the n_top best samples around the maximum."""
    z = np.asarray(z, dtype=float)
    m = np.asarray(m, dtype=float)
    i = int(np.argmax(m))
    lo = max(0, i - n_top // 2)
    hi = min(len(z), lo + n_top)
    lo = max(0, hi - n_top)
    zz, mm = z[lo:hi], np.log(np.clip(m[lo:hi], 1e-30, None))
    c2, c1, _ = np.polyfit(zz - z[i], mm, 2)
    if c2 >= 0:
        return float(z[i])
    return float(z[i] - c1 / (2 * c2))


@dataclass
class FocusResult:
    z_best: float
    frames: int
    moves: int
    z_samples: np.ndarray
    metric: np.ndarray

    def time_s(self, frame_s: float, move_settle_s: float) -> float:
        return self.frames * frame_s + self.moves * move_settle_s


def autofocus(camera, stage, z_center: float, search_um: float = 34.0, coarse_step: float = 4.0,
              fine_step: float = 0.5, fine_half: float = 5.0, frames_per_step: int = 1) -> FocusResult:
    """Sweep Z (fine stage) and return the best-focus Z. The caller restores X/Y; only Z moves."""
    zs, ms = [], []
    moves = frames = 0

    def sample(z: float) -> float:
        nonlocal moves, frames
        stage.move_to(z=z)
        moves += 1
        fr = camera.grab(frames_per_step)
        frames += len(fr)
        return float(np.mean([sharpness(f.data) for f in fr]))

    coarse = np.arange(z_center - search_um, z_center + search_um + 1e-9, coarse_step)
    cm = np.array([sample(z) for z in coarse])
    zs += list(coarse)
    ms += list(cm)
    zc = gaussian_peak(coarse, cm, 3)
    fine = np.arange(zc - fine_half, zc + fine_half + 1e-9, fine_step)
    fm = np.array([sample(z) for z in fine])
    zs += list(fine)
    ms += list(fm)
    zb = gaussian_peak(fine, fm, 7)
    stage.move_to(z=zb)
    moves += 1
    return FocusResult(zb, frames, moves, np.array(zs), np.array(ms))


def focus_fine(camera, stage, z_center: float, half_um: float = 5.0, step_um: float = 0.5,
               frames_per_step: int = 1) -> FocusResult:
    """Fine sweep only (21 planes for +-5 um in 0.5 um steps) around a predicted Z: the per-point focus of the
    flatness map (PRS-OPT review_checks R3: 21 planes + move and settle per point)."""
    zs = np.arange(z_center - half_um, z_center + half_um + 1e-9, step_um)
    ms = []
    for z in zs:
        stage.move_to(z=z)
        ms.append(float(np.mean([sharpness(f.data) for f in camera.grab(frames_per_step)])))
    m = np.array(ms)
    zb = gaussian_peak(zs, m, 7)
    stage.move_to(z=zb)
    return FocusResult(zb, len(zs) * frames_per_step, len(zs) + 1, zs, m)


# ---------------------------------------------------------------- flatness map (PRS-OPT-R16, PRS-CHK-R01)

def fit_plane(x: np.ndarray, y: np.ndarray, z: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Least-squares plane z = c0 + c1 x + c2 y. Returns (coefficients, residuals)."""
    m = np.column_stack([np.ones_like(x), x, y])
    c, *_ = np.linalg.lstsq(m, z, rcond=None)
    return c, z - m @ c


@dataclass
class FlatnessMap:
    x_um: np.ndarray  # stage positions of the grid points (relative to the chuck centre)
    y_um: np.ndarray
    z_um: np.ndarray  # best-focus Z at each point
    plane: np.ndarray
    residual_um: np.ndarray  # z minus the best-fit plane
    edge_hits: int  # points whose fine sweep peaked at its edge and were refocused with a full sweep
    time_s: float  # time model from the frames and moves actually used (not wall clock)
    limit_um: float = 5.0  # PRS-CHK-R01 seat flatness

    @property
    def pv_um(self) -> float:
        return float(np.ptp(self.residual_um))

    @property
    def passed(self) -> bool:
        return self.pv_um <= self.limit_um


def flatness_map(camera, stage, z_start: float, n: int = 7, half_um: float = 25000.0,
                 center: tuple[float, float] = (0.0, 0.0), frame_s: float = 1 / 75.0, z_settle_s: float = 0.030,
                 xy_move_s: float = 0.5, limit_um: float = 5.0) -> FlatnessMap:
    """Autofocus height map of the bare chuck seat (owner decision 33, PRS-OPT-R16): n x n points over
    +-half_um (7 x 7 at 8.33 mm over the +-25 mm square), serpentine order. The first point gets a full
    autofocus; every later point a fine sweep around the Z predicted from the points so far (plane once 3 are
    known), refocused with a full sweep if the peak lands on the sweep edge. The best-fit plane (stage and seat
    tilt, PRS-OPT-R14) is removed; the peak-to-valley is compared with PRS-CHK-R01 (<= 5 um).
    Time model per point: the Z planes (frame + 30 ms fine-Z settle each, calcs section 5) plus one 0.5 s XY move
    and settle (PRS-OPT review_checks R3, which left out the per-plane Z settle: 0.78 s there, 1.44 s here).
    The map time has no requirement; 49 points take about 1.2 min."""
    g = np.linspace(-half_um, half_um, n)
    pts = [(gx, gy) for j, gy in enumerate(g) for gx in (g if j % 2 == 0 else g[::-1])]
    xs, ys, zs = [], [], []
    hits = 0
    t = 0.0
    for i, (gx, gy) in enumerate(pts):
        stage.move_to(center[0] + gx, center[1] + gy)
        if i == 0:
            r = autofocus(camera, stage, z_start)
        else:
            if i >= 3:
                c, _ = fit_plane(np.array(xs), np.array(ys), np.array(zs))
                zp = float(c[0] + c[1] * gx + c[2] * gy) if np.linalg.matrix_rank(
                    np.column_stack([np.ones(i), xs, ys])) == 3 else zs[-1]
            else:
                zp = zs[-1]
            r = focus_fine(camera, stage, zp)
            k = int(np.argmax(r.metric))
            if k < 2 or k > len(r.metric) - 3 or abs(r.z_best - zp) > 5.0:  # peak at the sweep edge or beyond
                hits += 1
                t += r.time_s(frame_s, z_settle_s)
                r = autofocus(camera, stage, zp)
        t += r.time_s(frame_s, z_settle_s) + xy_move_s
        xs.append(gx)
        ys.append(gy)
        zs.append(r.z_best)
    x, y, z = np.array(xs), np.array(ys), np.array(zs)
    c, res = fit_plane(x, y, z)
    return FlatnessMap(x, y, z, c, res, hits, t, limit_um)


_TERMS = ((2, 0), (2, 2), (3, 1), (3, 3), (4, 0), (4, 2), (4, 4))  # (n, m): r^n cos/sin(m phi), no piston/tilt


def _polar_basis(x: np.ndarray, y: np.ndarray, r0: float, m_exclude: tuple[int, ...] = ()) -> np.ndarray:
    r = np.hypot(x, y) / r0
    ph = np.arctan2(y, x)
    cols = []
    for n, m in _TERMS:
        if m in m_exclude:
            continue
        cols.append(r**n * np.cos(m * ph))
        if m:
            cols.append(r**n * np.sin(m * ph))
    return np.column_stack(cols)


@dataclass
class RunoutSeparation:
    chuck_um: np.ndarray  # chuck form on the grid of the first map (chuck frame), plane removed
    runout_um: np.ndarray  # coarse-stage Z runout on the same grid (stage frame), plane removed
    residual_rms_um: float

    @property
    def chuck_pv_um(self) -> float:
        return float(np.ptp(self.chuck_um))

    @property
    def runout_pv_um(self) -> float:
        return float(np.ptp(self.runout_um))


def separate_runout(maps: list[FlatnessMap], angles_deg: list[float]) -> RunoutSeparation:
    """Three maps with the chuck re-seated at 0, 120 and 240 deg (PRS-OPT review_checks R3): the chuck form
    turns with the chuck, the coarse-stage Z runout stays. Both are modelled with polar terms up to r^4 (piston
    and tilt are per-map unknowns: re-seating changes them, PRS-CHK-R06) and fitted jointly.
    Terms unchanged by a 120 deg turn (m = 0 and m = 3) cannot be split by this set of angles; they are
    attributed to the chuck, which is the conservative side for PRS-CHK-R01."""
    if len(maps) != len(angles_deg) or len(maps) < 2:
        raise ValueError("need >= 2 maps with their seat angles")
    r0 = float(max(np.hypot(maps[0].x_um, maps[0].y_um).max(), 1e-9))
    rows, rhs = [], []
    nm = len(maps)
    for k, (mp, a) in enumerate(zip(maps, angles_deg, strict=True)):
        ca, sa = np.cos(np.radians(a)), np.sin(np.radians(a))
        xc = ca * mp.x_um + sa * mp.y_um  # stage point -> chuck frame (chuck turned by +a)
        yc = -sa * mp.x_um + ca * mp.y_um
        bc = _polar_basis(xc, yc, r0)
        be = _polar_basis(mp.x_um, mp.y_um, r0, m_exclude=(0, 3))
        pl = np.zeros((len(mp.z_um), 3 * nm))
        pl[:, 3 * k:3 * k + 3] = np.column_stack([np.ones_like(mp.x_um), mp.x_um / r0, mp.y_um / r0])
        rows.append(np.hstack([bc, be, pl]))
        rhs.append(mp.z_um)
    m = np.vstack(rows)
    z = np.concatenate(rhs)
    coef, *_ = np.linalg.lstsq(m, z, rcond=None)
    nc = _polar_basis(np.ones(1), np.ones(1), 1.0).shape[1]
    ne = _polar_basis(np.ones(1), np.ones(1), 1.0, (0, 3)).shape[1]
    x0, y0 = maps[0].x_um, maps[0].y_um
    chuck = _polar_basis(x0, y0, r0) @ coef[:nc]
    run = _polar_basis(x0, y0, r0, (0, 3)) @ coef[nc:nc + ne]
    _, chuck = fit_plane(x0, y0, chuck)
    _, run = fit_plane(x0, y0, run)
    res = z - m @ coef
    return RunoutSeparation(chuck, run, float(np.sqrt(np.mean(res**2))))
