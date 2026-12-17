import sys
from pathlib import Path

ORCH = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ORCH / "02-design" / "orc"))

import mcore_orc.kinematics as K
import numpy as np
import pytest
from mcore_orc.cli import SIM_EXCLUSIONS
from mcore_orc.twin.validator import Twin

from mcore_twin_native import NativeTwin

TOOL_LOCATIONS = {"fork": "FLANGE", "scribe": "RCK:1", "probe": "RCK:2", "dispense": "RCK:3", "nozzle": "RCK:4"}


@pytest.fixture(scope="session", params=["strict", "sim"] if SIM_EXCLUSIONS else ["strict"])
def pair(request):
    twin = Twin(exclusions=SIM_EXCLUSIONS if request.param == "sim" else ())
    twin.sync_tools(TOOL_LOCATIONS)
    return twin, NativeTwin(twin)


def random_poses(n: int, seed: int = 1):
    """Half anywhere inside the joint limits (mostly colliding), half near park (mostly clear or close)."""
    rng = np.random.default_rng(seed)
    lo, hi = np.degrees(K.Q_LO), np.degrees(K.Q_HI)
    for i in range(n):
        q = rng.uniform(lo, hi) if i % 2 else np.clip(np.array(K.PARK_DEG) + rng.normal(0, 25, 6), lo, hi)
        yield [round(float(v), 3) for v in q]
