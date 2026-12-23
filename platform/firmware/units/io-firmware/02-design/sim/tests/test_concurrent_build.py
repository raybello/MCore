"""Regression test for ETXTBSY on concurrent builds (MCORE-57 / SW-UI CI fix).

Before the fix: build_host() compiled directly to the final path with -o <out>.
On Linux that raises OSError [Errno 26] Text file busy when the binary is running.

After the fix: build_host() compiles to a temp file and os.replace()s it atomically,
so the old inode keeps running while the new binary lands.  A file lock plus a
threading.Lock() serialise concurrent callers.
"""
from __future__ import annotations

import concurrent.futures
import subprocess

import pytest

from mcore_iob_sim.build import build_host


@pytest.fixture(scope="module")
def iob_exe():
    return build_host("iob_sim", force=True)


def test_concurrent_builds_while_binary_runs(iob_exe):
    """Two forced rebuilds succeed even while the binary is currently executing."""
    # Run the simulator; it blocks waiting for stdin, so the binary stays in-use
    proc = subprocess.Popen(
        [str(iob_exe)],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
    )
    try:
        with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
            f1 = pool.submit(build_host, "iob_sim", True)
            f2 = pool.submit(build_host, "iob_sim", True)
            p1 = f1.result(timeout=120)
            p2 = f2.result(timeout=120)

        # Both returned the same final path and it still exists
        assert p1 == p2
        assert p1.exists()

        # The rebuilt binary is functional
        result = subprocess.run(
            [str(p1), "--version"],
            stdin=subprocess.DEVNULL,
            capture_output=True,
            timeout=5,
        )
        # The binary may not support --version; we only need it not to crash with SIGILL etc.
        assert result.returncode in (0, 1, 2)
    finally:
        proc.stdin.close()
        proc.wait(timeout=5)


def test_up_to_date_binary_skips_rebuild(iob_exe):
    """build_host() returns without rebuilding when the binary is already current."""
    mtime_before = iob_exe.stat().st_mtime
    result = build_host("iob_sim", force=False)
    assert result == iob_exe
    assert iob_exe.stat().st_mtime == mtime_before
