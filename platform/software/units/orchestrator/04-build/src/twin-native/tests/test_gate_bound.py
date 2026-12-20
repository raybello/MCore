"""The Phase 4 margin gate's S bounds every point displacement for random poses and joint offsets (MCORE-266)."""
import itertools
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "bench"))

from gate_bound import check, compute


def test_s_is_the_sum_of_the_joint_radii():
    res = compute()
    r = [res["r_mm"][f"J{j}"] for j in range(1, 7)]
    assert all(a >= b for a, b in itertools.pairwise(r))          # a joint carries everything its successors carry
    assert abs(sum(r) - res["S_mm_per_rad"]) < 0.01


def test_displacement_never_exceeds_s_times_the_offset():
    got = check(n=120, seed=7)
    assert got["holds"], got
    assert got["worst_ratio_to_S_dinf"] <= 1.0 and got["worst_ratio_to_sum_r_dj"] <= 1.0
