"""The links' stored deviations are the rigorous one-sided Hausdorff bounds (MCORE-266, L1a; calcs/arm_link_hausdorff.py).

Plane: [MCORE-266](https://plane.raybello.com/voltpak/browse/MCORE-266/) (SW-ORC)

Recomputes link2 (about a minute) from the full-resolution vendor mesh and checks it matches the value stored in
twin/data/b601dm_collision.npz. Needs the fetched vendor cache (calcs/arm_selfcol_cache.py); skipped without it.
"""
import sys
from pathlib import Path

import numpy as np
import pytest

from mcore_orc.twin import selfcol

CALCS = Path(__file__).resolve().parents[2] / "calcs"


@pytest.mark.skipif(not (selfcol.FULL_DIR / "link2.STL").exists(), reason="vendor mesh cache absent")
def test_link2_deviation_is_the_recomputed_rigorous_bound():
    sys.path.insert(0, str(CALCS))
    import arm_link_hausdorff as H
    r = H.compute(["link2"])["link2"]
    z = np.load(selfcol.DATA, allow_pickle=False)
    assert float(z["link2::dev"]) == pytest.approx(r["dev"]["bound_mm"], abs=0.002)
    assert float(z["link2::cdev"]) == pytest.approx(r["cdev"]["bound_mm"], abs=0.002)
    assert r["dev"]["bound_mm"] >= r["dev"]["max_seen_mm"]          # a bound, never below what was seen
