"""Build the FW-IO host binaries (simulator and C++ unit tests) from the firmware sources with the system C++
compiler (FW-IO-R18, R19). Plane: MCORE-53 (FW-IO).

    python3 -m mcore_iob_sim.build          # builds build/iob_sim and build/iob_tests, runs the tests
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def fw_dir() -> Path:
    return HERE.parent.parent / "fw"


def build_dir() -> Path:
    return HERE.parent.parent / "build"


def _compiler() -> str:
    for c in (os.environ.get("CXX"), "c++", "g++", "clang++"):
        if c and shutil.which(c):
            return c
    raise RuntimeError("no C++ compiler (set CXX)")


def _sources(*extra: str) -> list[Path]:
    fw = fw_dir()
    core = sorted((fw / "lib" / "iobcore").glob("*.cpp"))
    return core + [fw / e for e in extra]


def build_host(target: str = "iob_sim", force: bool = False) -> Path:
    """Compile `iob_sim` or `iob_tests`; rebuilds when a source is newer than the binary. Returns the path."""
    fw = fw_dir()
    if target == "iob_sim":
        srcs = _sources("host/sim_hal.cpp", "host/sim_main.cpp")
    elif target == "iob_tests":
        srcs = _sources("host/sim_hal.cpp", *[f"test/{p.name}" for p in sorted((fw / "test").glob("test_*.cpp"))])
    else:
        raise ValueError(target)
    out = build_dir() / target
    deps = srcs + sorted((fw / "lib" / "iobcore").glob("*.h")) + sorted((fw / "host").glob("*.h")) + \
        sorted((fw / "test").glob("*.h"))
    if not force and out.exists() and all(out.stat().st_mtime >= d.stat().st_mtime for d in deps):
        return out
    out.parent.mkdir(parents=True, exist_ok=True)
    cmd = [_compiler(), "-std=c++17", "-O1", "-Wall", "-Wextra",
           f"-I{fw / 'lib' / 'iobcore'}", f"-I{fw / 'host'}", f"-I{fw / 'test'}", *map(str, srcs), "-o", str(out)]
    subprocess.run(cmd, check=True)
    return out


def main() -> int:
    build_host("iob_sim", force=True)
    tests = build_host("iob_tests", force=True)
    return subprocess.run([str(tests)], check=False).returncode


if __name__ == "__main__":
    sys.exit(main())
