"""Arm timing selector ([MCORE-261](https://plane.raybello.com/voltpak/browse/MCORE-261/), owner decision 2026-12-23).

A *timing* turns a validated joint path into one duration per segment. The arm simulator moves with it, the WET band
budget estimates with it, and the run record names it. **"classic"** is the default and, today, the only working
option: every segment lasts ``max(TCP length / speed-class cap, largest joint angle / JOINT_SPEED_DEG_S)``, i.e. each
segment runs at its speed-class cap. It is the fastest timing the caps allow, and the baseline the trained speed
controller (the RL training PR) is measured against.

**Hook for a trained policy.** A policy is any object with ``name``, ``description`` and
``durations(points_rad, speed_mm_s, tool_model) -> list[float]`` (``TimingModel`` below). Register it with
``register(model)``; it then shows as available in ``GET /timings`` and is accepted by ``POST /plan`` / ``POST /runs``
``{"timing": name}`` and ``mcore-orc run --timing name``. ``POLICY_SLOT`` ("rl-policy") is listed as *unavailable*
until a policy registers under that name.

**Safety (SW-ORC design 7, speed-class clamp).** Whatever a timing returns, ``segment_durations`` raises every
segment to at least its classic duration, so no timing can move the TCP faster than its speed-class cap (ICD-03 3.4:
free 250, opening 100, slow_zone 100, corridor 20, final 5, dock 2 mm/s) or a joint faster than its joint-speed cap
(``SLOW_ZONE_V_RAD_S`` = 0.12 rad/s in ``SLOW_ZONE_CLASSES``, else ``JOINT_SPEED_DEG_S`` = 60 deg/s). The clamp sits
in the arm driver path, not in the policy, so it holds in every mode. A non-finite or non-positive duration is refused
(``TimingError``). The twin check of every move is unchanged: a timing changes *when* the arm is on the validated path,
never the path.
"""
from __future__ import annotations

import itertools
import math
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Protocol, runtime_checkable

import numpy as np

from . import kinematics as K

DEFAULT = "classic"
POLICY_SLOT = "rl-policy"   # where the trained speed controller plugs in (RL training PR); unavailable until then
MIN_SEGMENT_S = 1e-3


class TimingError(ValueError):
    """An unknown or unavailable timing name, or a timing that returned unusable durations."""

    def __init__(self, message: str, valid: list[str] | None = None):
        super().__init__(message)
        self.valid = valid or available_names()


@runtime_checkable
class TimingModel(Protocol):
    name: str
    description: str

    def durations(self, points_rad: Sequence[np.ndarray], speed_mm_s: float, tool_model) -> list[float]:
        """One duration [s] per segment between consecutive points (len(points) - 1 values)."""
        ...


def classic_durations(points_rad: Sequence[np.ndarray], speed_mm_s: float, tool_model,
                      slow_zone: bool = False) -> list[float]:
    """The classic law: each segment at its speed-class TCP cap or its joint-speed cap (``SLOW_ZONE_V_RAD_S`` =
    0.12 rad/s on ``SLOW_ZONE_CLASSES``, else ``JOINT_SPEED_DEG_S`` = 60 deg/s), whichever is slower."""
    from .devices.arm import JOINT_SPEED_DEG_S, SLOW_ZONE_V_RAD_S
    jcap_deg = math.degrees(SLOW_ZONE_V_RAD_S) if slow_zone else JOINT_SPEED_DEG_S
    out = []
    for a, b in itertools.pairwise(points_rad):
        la = float(np.linalg.norm(K.tcp(b, tool_model)[0] - K.tcp(a, tool_model)[0])) * 1000.0
        ja = float(np.max(np.abs(np.asarray(b) - np.asarray(a)))) / K.D2R
        out.append(max(la / speed_mm_s, ja / jcap_deg, MIN_SEGMENT_S))
    return out


@dataclass(frozen=True)
class Classic:
    name: str = DEFAULT
    description: str = ("every segment at its speed-class cap (free 250, opening 100, slow_zone 100, corridor 20, "
                        "final 5, dock 2 mm/s) or the joint-speed cap (0.12 rad/s in slow zones, 60 deg/s otherwise); "
                        "the fastest timing the caps allow")

    def durations(self, points_rad, speed_mm_s, tool_model) -> list[float]:
        return classic_durations(points_rad, speed_mm_s, tool_model)


_REGISTRY: dict[str, TimingModel] = {DEFAULT: Classic()}
_SLOTS: dict[str, str] = {POLICY_SLOT: "trained speed controller (RL training PR); not trained on the current "
                                       "geometry yet, so not available"}


def register(model: TimingModel) -> None:
    """Make a timing selectable (the trained-policy hook). It cannot replace "classic"."""
    if not isinstance(model, TimingModel):
        raise TypeError("a timing needs name, description and durations(points_rad, speed_mm_s, tool_model)")
    if model.name == DEFAULT:
        raise ValueError("'classic' is built in and cannot be replaced")
    _REGISTRY[model.name] = model


def unregister(name: str) -> None:
    if name != DEFAULT:
        _REGISTRY.pop(name, None)


def available_names() -> list[str]:
    return sorted(_REGISTRY)


def catalogue() -> list[dict]:
    """`GET /timings`: every selectable timing and every known slot, with availability."""
    rows = []
    for n, m in sorted(_REGISTRY.items()):
        row: dict = {"name": n, "description": m.description, "available": True, "default": n == DEFAULT}
        prov = getattr(m, "provenance", None)
        if prov is not None:
            row["model_id"] = prov.model_id
            row["stage"] = prov.stage
            row["version"] = prov.version
            row["format"] = prov.export_format
        rows.append(row)
    rows += [{"name": n, "description": d, "available": False, "default": False}
             for n, d in sorted(_SLOTS.items()) if n not in _REGISTRY]
    return rows


def get(name: str | None) -> TimingModel:
    """The timing called `name` (None = classic). Unknown or unavailable names raise TimingError: never replaced."""
    n = DEFAULT if name is None else name
    if n in _REGISTRY:
        return _REGISTRY[n]
    if n in _SLOTS:
        raise TimingError(f"timing '{n}' is not available: {_SLOTS[n]}")
    raise TimingError(f"unknown timing '{n}'")


def segment_durations(model: TimingModel, points_rad: Sequence[np.ndarray], speed_mm_s: float,
                      tool_model, slow_zone: bool = False) -> list[float]:
    """The durations the arm runs: the model's, each raised to at least the classic one (speed-class clamp,
    including ``SLOW_ZONE_V_RAD_S`` = 0.12 rad/s on slow-zone segments)."""
    floor = classic_durations(points_rad, speed_mm_s, tool_model, slow_zone=slow_zone)
    if model.name == DEFAULT:
        return floor
    got = [float(x) for x in model.durations(points_rad, speed_mm_s, tool_model)]
    if len(got) != len(floor):
        raise TimingError(f"timing '{model.name}' returned {len(got)} durations for {len(floor)} segments")
    if any(not math.isfinite(x) or x <= 0.0 for x in got):
        raise TimingError(f"timing '{model.name}' returned a non-finite or non-positive duration")
    return [max(g, f) for g, f in zip(got, floor)]
