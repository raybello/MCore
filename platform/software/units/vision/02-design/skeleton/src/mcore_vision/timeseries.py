"""Time-series tools for the M1 evidence: 60 min drift log (SW-VIS-R08, SYS-013), vibration (R09, SYS-014),
step plot and repeatability (R10, PRS-FST-R02/R03, PRS-CXY-R04), Allan deviation (choice of averaging, R02).
"""
from __future__ import annotations

import csv
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

import numpy as np


@dataclass
class DriftReport:
    duration_s: float
    n: int
    window_s: float
    pp_um_per_window: np.ndarray  # max peak-to-peak (radial) in each window
    worst_window_um: float
    slope_um_per_10min: tuple[float, float]
    limit_um: float = 1.0  # SYS-013: <= 1 um / 10 min after warm-up

    @property
    def passed(self) -> bool:
        return bool(self.worst_window_um <= self.limit_um)


def drift_report(t_s: np.ndarray, x_um: np.ndarray, y_um: np.ndarray, window_s: float = 600.0,
                 warmup_s: float = 0.0, limit_um: float = 1.0) -> DriftReport:
    """Peak-to-peak radial excursion within each consecutive window after warm-up (SYS-013 wording)."""
    t = np.asarray(t_s, dtype=float)
    x = np.asarray(x_um, dtype=float)
    y = np.asarray(y_um, dtype=float)
    keep = t >= t[0] + warmup_s
    t, x, y = t[keep], x[keep], y[keep]
    edges = np.arange(t[0], t[-1] + 1e-9, window_s)
    pps = []
    for a in edges:
        sel = (t >= a) & (t < a + window_s)
        if sel.sum() < 2 or (t[sel][-1] - t[sel][0]) < 0.9 * window_s:
            continue
        xs, ys = x[sel], y[sel]
        d = np.hypot(xs[:, None] - xs[None, :], ys[:, None] - ys[None, :]) if sel.sum() <= 2000 else \
            np.hypot(np.ptp(xs), np.ptp(ys))
        pps.append(float(np.max(d)))
    sx = float(np.polyfit(t, x, 1)[0] * 600.0)
    sy = float(np.polyfit(t, y, 1)[0] * 600.0)
    pp = np.array(pps)
    return DriftReport(float(t[-1] - t[0]), len(t), window_s, pp, float(pp.max()) if len(pp) else float("nan"),
                       (sx, sy), limit_um)


def drift_log(measure: Callable[[], tuple[float, float]], clock: Callable[[], float],
              wait: Callable[[float], None], duration_s: float = 3600.0, interval_s: float = 1.0,
              csv_path: str | Path | None = None, temperature: Callable[[], float] | None = None,
              ) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Log a static fiducial: measure() -> (x_um, y_um) in stage coordinates. Writes CSV rows as it goes so a
    crash keeps the data. Returns (t, x, y)."""
    ts, xs, ys = [], [], []
    f = open(csv_path, "w", newline="") if csv_path else None  # noqa: SIM115
    w = csv.writer(f) if f else None
    if w:
        w.writerow(["t_s", "x_um", "y_um", "temp_c"])
    t0 = clock()
    try:
        while True:
            t = clock() - t0
            if t > duration_s:
                break
            x, y = measure()
            tc = temperature() if temperature else float("nan")
            ts.append(t)
            xs.append(x)
            ys.append(y)
            if w:
                w.writerow([f"{t:.3f}", f"{x:.4f}", f"{y:.4f}", f"{tc:.2f}"])
            wait(interval_s)
    finally:
        if f:
            f.close()
    return np.array(ts), np.array(xs), np.array(ys)


def vibration_rms(x_um: np.ndarray, y_um: np.ndarray, detrend: bool = True) -> tuple[float, float]:
    """RMS displacement per axis (SYS-014: <= 0.1 um RMS, 30 fps, 60 s). Linear trend removed (drift)."""
    out = []
    for a in (np.asarray(x_um, float), np.asarray(y_um, float)):
        if detrend:
            n = np.arange(len(a))
            a = a - np.polyval(np.polyfit(n, a, 1), n)
        out.append(float(np.sqrt(np.mean((a - a.mean()) ** 2))))
    return out[0], out[1]


@dataclass
class StepReport:
    levels_um: np.ndarray
    sigma_um: np.ndarray
    steps_um: np.ndarray
    resolved: bool  # every step >= k x pooled plateau sigma


def step_report(labels: np.ndarray, pos_um: np.ndarray, k: float = 5.0) -> StepReport:
    """Plateau means/sigmas from samples labelled by commanded step index (R10)."""
    labels = np.asarray(labels)
    pos = np.asarray(pos_um, dtype=float)
    ids = np.unique(labels)
    lv = np.array([pos[labels == i].mean() for i in ids])
    sd = np.array([pos[labels == i].std(ddof=1) for i in ids])
    st = np.diff(lv)
    pooled = float(np.sqrt(np.mean(sd**2)))
    return StepReport(lv, sd, st, bool(np.all(np.abs(st) >= k * pooled)))


def repeatability_3sigma(pos_um: np.ndarray) -> float:
    """3 sigma of a set of returns to one target (PRS-FST-R03, PRS-CXY-R04)."""
    return float(3.0 * np.std(np.asarray(pos_um, dtype=float), ddof=1))


def allan_deviation(x: np.ndarray, taus: list[int]) -> np.ndarray:
    """Overlapping Allan deviation of position samples for averaging lengths `taus` (samples). The minimum
    sets the best averaging window between white noise and drift (R02 frames to average)."""
    x = np.asarray(x, dtype=float)
    out = []
    for m in taus:
        if 2 * m >= len(x):
            out.append(np.nan)
            continue
        c = np.cumsum(np.r_[0.0, x])
        avg = (c[m:] - c[:-m]) / m
        d = avg[m:] - avg[:-m]
        out.append(np.sqrt(0.5 * np.mean(d**2)))
    return np.array(out)
