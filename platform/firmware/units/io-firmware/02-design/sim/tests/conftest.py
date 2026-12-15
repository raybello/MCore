# FW-IO (Plane: MCORE-53) test fixtures: one simulator process per test (fresh power-up).
import pytest

from mcore_iob_sim import IobSim, build_host


@pytest.fixture(scope="session")
def sim_binary():
    return build_host("iob_sim")


@pytest.fixture
def iob(sim_binary):
    with IobSim(binary=sim_binary) as s:
        s.advance(0.6)  # inputs settle, HB2 zero-speed timers elapse
        yield s
