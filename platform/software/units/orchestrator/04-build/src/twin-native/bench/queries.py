"""Seeded planner queries: start / goal poses the Python checker accepts, around the park and hand-off poses."""
from __future__ import annotations

import mcore_orc.kinematics as K
import numpy as np


def planner_queries(twin, n: int = 8, seed: int = 3, tool: str = "fork", wafer: bool = False) -> list[tuple]:
    rng = np.random.default_rng(seed)
    lo, hi = np.degrees(K.Q_LO) + 10, np.degrees(K.Q_HI) - 10
    good: list[list[float]] = []
    while len(good) < 2 * n:
        q = np.clip(np.array(K.PARK_EXIT_DEG) + rng.normal(0, 35, 6), lo, hi)
        q = [round(float(v), 3) for v in q]
        if twin.pose_ok(q, tool, wafer):
            good.append(q)
    return [(good[2 * i], good[2 * i + 1], tool, wafer) for i in range(n)]
