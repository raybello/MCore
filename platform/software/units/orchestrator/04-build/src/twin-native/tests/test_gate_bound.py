"""The Phase 4 margin gate's S bounds every point displacement for random poses and joint offsets (MCORE-266)."""
import itertools
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "bench"))

from gate_bound import check, check_pairs, compute, compute_pairs


def test_s_is_the_sum_of_the_joint_radii():
    res = compute()
    r = [res["r_mm"][f"J{j}"] for j in range(1, 7)]
    assert all(a >= b for a, b in itertools.pairwise(r))          # a joint carries everything its successors carry
    assert abs(sum(r) - res["S_mm_per_rad"]) < 0.01


def test_displacement_never_exceeds_s_times_the_offset():
    got = check(n=120, seed=7)
    assert got["holds"], got
    assert got["worst_ratio_to_S_dinf"] <= 1.0 and got["worst_ratio_to_sum_r_dj"] <= 1.0


def test_pair_bounds_use_only_the_joints_between():
    """Per-pair self bounds (MCORE-274): same link -> 0; never above 2 S; a farther pair never has the smaller S_pair
    than a nearer pair to the same far body."""
    S = compute()["S_mm_per_rad"]
    tab = compute_pairs()
    assert tab["link6|fork-neck"] == 0.0 and tab["link6|wafer"] == 0.0
    assert all(0.0 <= v <= 2.0 * S for v in tab.values())
    assert tab["link4|link6"] < tab["link3|link6"] < tab["link2|link6"] < tab["link1|link6"]


def test_relative_displacement_never_exceeds_s_pair_times_the_offset():
    got = check_pairs(n=60, seed=11)
    assert got["holds"], got
