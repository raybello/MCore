"""Two-sided rectangle-to-rectangle gap helper for A3 (DR-06).

Importable by both cur_calcs.py (for the check) and the tests (for the formula unit test).
No I/O, no side effects.
"""
import math


def rect_to_rect_gap(cx: float, cy: float, half: float,
                     hot_x0: float, hot_y0: float,
                     hot_x1: float, hot_y1: float) -> float:
    """Return the minimum Euclidean distance between a square centred at (cx, cy) with side 2*half
    and an axis-aligned rectangle [hot_x0..hot_x1] × [hot_y0..hot_y1].

    Returns 0 if they overlap.  Both rectangles may be in any relative position.
    """
    dx = max(hot_x0 - (cx + half), (cx - half) - hot_x1, 0.0)
    dy = max(hot_y0 - (cy + half), (cy - half) - hot_y1, 0.0)
    return math.hypot(dx, dy)
