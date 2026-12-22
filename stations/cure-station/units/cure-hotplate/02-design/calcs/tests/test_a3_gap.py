"""A3 DR-06: rack cradles >= 30 mm from the CUR-HOT hot zone.

The hot zone is the plate/lid at +-80 mm from the wafer centre.  With CUR at STATION_XY = (860, 458)
(MCORE-257) the hot rectangle is x [780, 940], y [378, 538].  Each rack cradle is 60 x 60 mm (±30).
"""
import math

import pytest

from cur_a3 import rect_to_rect_gap

# CUR-HOT at (860, 458), LID_HALF = 80 → hot zone
HOT = (780.0, 378.0, 940.0, 538.0)

# Current ARM-RCK slot positions from rck_params.SLOTS (MCORE-257; never hard-code, kept here as regression fixture)
SLOTS = {
    1: (170.0, 280.0),  # scribe
    2: (290.0, 310.0),  # probe
    3: (435.0, 675.0),  # dispense
    4: (170.0, 385.0),  # nozzle
    5: (650.0, 450.0),  # fork
}

CRADLE_HALF = 30.0
DR06_MIN = 30.0


@pytest.mark.parametrize("slot_n,cx,cy,expected_mm", [
    (5, 650.0, 450.0, 100.0),   # fork, closest slot: 100 mm gap
    (3, 435.0, 675.0, 333.0),   # dispense
    (2, 290.0, 310.0, 462.0),   # probe
    (4, 170.0, 385.0, 580.0),   # nozzle
    (1, 170.0, 280.0, 584.0),   # scribe
])
def test_slot_gap_expected(slot_n, cx, cy, expected_mm):
    gap = rect_to_rect_gap(cx, cy, CRADLE_HALF, *HOT)
    assert abs(gap - expected_mm) < 1.0, f"slot {slot_n} gap {gap:.1f} mm, expected ~{expected_mm}"


def test_a3_all_slots_clear_dr06():
    """Every live slot must be >= 30 mm from the hot zone (DR-06)."""
    for n, (cx, cy) in SLOTS.items():
        gap = rect_to_rect_gap(cx, cy, CRADLE_HALF, *HOT)
        assert gap >= DR06_MIN, f"slot {n} ({cx},{cy}) gap {gap:.1f} mm violates DR-06 (< {DR06_MIN} mm)"


def test_a3_detects_violation():
    """The check must fail for a cradle placed inside 30 mm of the hot zone."""
    # cradle at (749, 450): right edge at 779, hot_x0=780 → 1 mm gap in x
    gap = rect_to_rect_gap(749.0, 450.0, CRADLE_HALF, *HOT)
    assert gap < DR06_MIN, "formula should detect a 1-mm gap as a violation"


def test_gap_formula_symmetry():
    """Gap is the same regardless of which side the cradle approaches from."""
    hot = (100.0, 100.0, 200.0, 200.0)
    gap_left = rect_to_rect_gap(50.0, 150.0, 10.0, *hot)   # cradle left of hot
    gap_right = rect_to_rect_gap(250.0, 150.0, 10.0, *hot)  # cradle right of hot
    assert abs(gap_left - gap_right) < 1e-9


def test_gap_formula_overlap_is_zero():
    gap = rect_to_rect_gap(150.0, 150.0, 10.0, 100.0, 100.0, 200.0, 200.0)
    assert gap == 0.0


def test_gap_formula_corner():
    """Corner-to-corner gap: (0,0) cradle ±10 → right edge at 10; hot [30,30] to [60,60]; dx=dy=20 → 20√2."""
    gap = rect_to_rect_gap(0.0, 0.0, 10.0, 30.0, 30.0, 60.0, 60.0)
    assert abs(gap - 20.0 * math.sqrt(2)) < 1e-9
