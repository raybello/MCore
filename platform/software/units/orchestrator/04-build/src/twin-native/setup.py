"""Builds the C++ core against the Coal headers and library of the `libcoal` wheel (and Eigen / Boost from cmeel)."""
import sysconfig
from pathlib import Path

from pybind11.setup_helpers import Pybind11Extension, build_ext
from setuptools import setup


def cmeel_prefix() -> Path:
    for key in ("purelib", "platlib"):
        p = Path(sysconfig.get_paths()[key]) / "cmeel.prefix"
        if (p / "include" / "coal").is_dir():
            return p
    import pybind11  # isolated build: every build requirement shares one site-packages

    p = Path(pybind11.__file__).resolve().parents[1] / "cmeel.prefix"
    if not (p / "include" / "coal").is_dir():
        raise RuntimeError("Coal headers not found: is libcoal installed?")
    return p


P = cmeel_prefix()
setup(
    ext_modules=[Pybind11Extension(
        "mcore_twin_native._core",
        ["src/core.cpp"],
        include_dirs=[str(P / "include"), str(P / "include" / "eigen3")],
        library_dirs=[str(P / "lib")],
        libraries=["coal"],
        extra_compile_args=["-O3"],
        cxx_std=17,
    )],
    cmdclass={"build_ext": build_ext},
)
