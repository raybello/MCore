import pytest

from mcore_cam import synth
from mcore_cam.pipeline import run

TV1_AT = (-12_000.0, 11_000.0)


@pytest.fixture(scope="session")
def tv1():
    return synth.tv1(TV1_AT)


@pytest.fixture(scope="session")
def tv1_result(tv1):
    return run(tv1.name, tv1.copper, tv1.paste, tv1.pos, tv1.extra)


@pytest.fixture(scope="session")
def tv0_result():
    sb = synth.tv0()
    return run(sb.name, sb.copper, sb.paste, sb.pos, sb.extra)
