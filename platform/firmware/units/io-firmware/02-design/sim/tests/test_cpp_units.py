# FW-IO-R19: the C++ host unit tests (protocol, PID, auto-tune, ramp tables, latches, interlocks, Modbus,
# watchdog) built with the system compiler and run here, so CI runs them on every PR. Plane: MCORE-53 (FW-IO).
import re
import subprocess

from mcore_iob_sim import build_host
from mcore_iob_sim.build import main as build_main


def test_cpp_host_unit_tests_pass():
    exe = build_host("iob_tests")
    r = subprocess.run([str(exe)], check=False, capture_output=True, text=True, timeout=600)
    print(r.stdout)
    m = re.search(r"(\d+) tests, (\d+) checks, (\d+) failed tests, (\d+) failed checks", r.stdout)
    assert m, r.stdout
    assert int(m.group(1)) >= 40
    assert m.group(3) == "0" and m.group(4) == "0", r.stdout
    assert r.returncode == 0


def test_build_main_rebuilds_and_runs():
    assert build_main() == 0
