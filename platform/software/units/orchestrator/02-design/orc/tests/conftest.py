# SW-ORC (Plane: MCORE-54) test fixtures. The FW-IO simulator (PR #74) is built from the firmware sources by
# mcore_iob_sim.build_host on first use (needs a C++17 compiler, as the FW-IO tests do).
import asyncio

import pytest

from mcore_orc.cli import SIM_EXCLUSIONS
from mcore_orc.paths import import_iob_sim

import_iob_sim()


def run(coro):
    return asyncio.run(coro)


@pytest.fixture(scope="session")
def twin():
    from mcore_orc.twin.validator import Twin
    return Twin(exclusions=SIM_EXCLUSIONS)


@pytest.fixture(scope="session")
def strict_twin():
    from mcore_orc.twin.validator import Twin
    return Twin()


async def sim_cell(twin=None, **kw):
    from mcore_orc.cell import Cell
    return await Cell.simulated(twin=twin, **kw)
