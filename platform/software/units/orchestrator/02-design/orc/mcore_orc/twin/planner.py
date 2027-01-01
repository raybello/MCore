"""Free-space transit planner (SW-ORC-R27): RRT-Connect in joint space with the twin's pair rules as the validity
test, then shortcut smoothing. Used only when the direct joint move and the simple via moves fail; the result is
always re-checked with the full whole-path check before the arm moves. Deterministic (seeded) so a dry run and the
run that follows plan the same path. This is the "automatic path" of the offline-programming tools (design.md §2).
"""
from __future__ import annotations

import random

import numpy as np

from .. import kinematics as K

MARGIN = 10.0  # deg, the ICD-03 joint-margin rule
LO = K.Q_LO / K.D2R + MARGIN
HI = K.Q_HI / K.D2R - MARGIN


def _edge_ok(twin, a, b, tool, wafer, own=None) -> bool:
    """Same sampling as the full whole-path check (TCP ≤ 4 mm and ≤ 1° per sample), so a planned edge never
    fails the final check between samples."""
    from .validator import sample_path
    for q in sample_path([list(a), list(b)], tool)[1:]:
        if not twin.pose_ok(q, tool, wafer, own):
            return False
    return True


def rrt_connect(twin, q_start, q_goal, tool, wafer, own=None, iters: int = 1500, step: float = 12.0, seed: int = 7):
    """`_rrt_connect` (Python) or the native planner, per the twin's checker (validator.CHECKER_ENV). The planned
    path is always re-checked with the whole-path check before the arm moves."""
    mode = getattr(twin, "checker", "python")
    # plan mode with the clearance table: the planner keeps the static pairs at rule + the tracking margin but the
    # self pairs at the plain plan margin (their need is per pair, applied by the whole-path check). The native
    # pose_ok has one margin for both until its Model.self_plan_margin is built (MCORE-266), so this RRT is Python.
    split = (getattr(twin, "_tilt_plan", 0) > 0 and getattr(twin, "plan_clearance", lambda: None)() is not None
             and not hasattr(twin.native().model, "self_plan_margin") if mode != "python" else False)
    if mode == "python" or split:
        return _rrt_connect(twin, q_start, q_goal, tool, wafer, own, iters, step, seed)
    got = twin.native().rrt_connect(q_start, q_goal, tool, wafer, own, iters=iters, step=step, seed=seed)
    if mode == "native":
        return got
    ref = _rrt_connect(twin, q_start, q_goal, tool, wafer, own, iters, step, seed)
    twin.shadow_log["rrt_connect"] += 1
    if got != ref:
        twin.shadow_disagree("rrt_connect", f"{q_start} -> {q_goal} tool={tool} wafer={wafer} own={own} seed={seed}: "
                             f"python {ref} native {got}")
        return None  # refused: the leg is declared unplannable with this seed
    return ref


def _rrt_connect(twin, q_start, q_goal, tool, wafer, own=None, iters: int = 1500, step: float = 12.0, seed: int = 7):
    rng = random.Random(seed)
    a0, b0 = np.array(q_start, float), np.array(q_goal, float)
    A, B = [a0], [b0]
    pa, pb = [-1], [-1]

    def extend(T, P, q):
        d = [float(np.linalg.norm(x - q)) for x in T]
        i = int(np.argmin(d))
        near = T[i]
        v = q - near
        dist = float(np.linalg.norm(v))
        new = q if dist <= step else near + v * (step / dist)
        if _edge_ok(twin, near, new, tool, wafer, own):
            T.append(new)
            P.append(i)
            return len(T) - 1, dist <= step
        return None, False

    margin = float(twin.rules["joint_margin_deg"]) + float(getattr(twin, "JOINT_PLAN_MARGIN_DEG", 0.0))
    lo_lim = K.Q_LO / K.D2R + margin
    hi_lim = K.Q_HI / K.D2R - margin
    box_lo = np.maximum(np.minimum(a0, b0) - 60.0, lo_lim)
    box_hi = np.minimum(np.maximum(a0, b0) + 60.0, hi_lim)
    for k in range(iters):
        u = rng.random()
        if u < 0.1:
            q = b0 if k % 2 == 0 else a0
        elif u < 0.7:  # most samples in the joint box around start and goal (+-60 deg)
            q = np.array([rng.uniform(lo, hi) for lo, hi in zip(box_lo, box_hi)])
        else:
            q = np.array([rng.uniform(lo, hi) for lo, hi in zip(lo_lim, hi_lim)])
        ia, _ = extend(A, pa, q)
        if ia is None:
            A, B, pa, pb = B, A, pb, pa
            continue
        target = A[ia]
        while True:
            ib, reached = extend(B, pb, target)
            if ib is None:
                break
            if reached:
                pathA, i = [], ia
                while i != -1:
                    pathA.append(A[i])
                    i = pa[i]
                pathB, i = [], ib
                while i != -1:
                    pathB.append(B[i])
                    i = pb[i]
                path = pathA[::-1] + pathB
                if not np.allclose(path[0], a0):
                    path = path[::-1]
                return _shortcut(twin, path, tool, wafer, rng, own)
        A, B, pa, pb = B, A, pb, pa
    return None


def _shortcut(twin, path, tool, wafer, rng, own=None, rounds: int = 60):
    path = list(path)
    for _ in range(rounds):
        if len(path) <= 2:
            break
        i, j = sorted(rng.sample(range(len(path)), 2))
        if j - i < 2:
            continue
        if _edge_ok(twin, path[i], path[j], tool, wafer, own):
            path = path[: i + 1] + path[j:]
    return [[round(float(v), 3) for v in q] for q in path]
