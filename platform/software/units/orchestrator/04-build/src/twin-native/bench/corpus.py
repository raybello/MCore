"""Record every check_path call of a real simulated run (with the scene at that moment), so both checkers replay it."""
from __future__ import annotations

import asyncio
import copy
import sys
import tempfile
from pathlib import Path

ORCH = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ORCH / "02-design" / "orc"))

from mcore_orc.cli import simulate
from mcore_orc.twin.validator import Twin


def record(recipe: str = "tv1", slots=(1,)) -> list[dict]:
    calls: list[dict] = []
    original = Twin.check_path

    def wrapper(self, path_deg, tool=None, wafer=False, own_station=None, contact_ok=False, step_mm=4.0, q_start=None):
        kwargs = {"path_deg": [list(q) for q in path_deg], "tool": tool, "wafer": wafer, "own_station": own_station,
                      "contact_ok": contact_ok, "step_mm": step_mm, "q_start": list(q_start) if q_start else None}
        calls.append({"kwargs": copy.deepcopy(kwargs), "absent": set(self.absent),
                          "articulation": dict(self.articulation_values), "exclusions": list(self.exclusions)})
        return original(self, **kwargs)

    Twin.check_path = wrapper
    try:
        with tempfile.TemporaryDirectory() as out:
            asyncio.run(simulate(recipe, list(slots), Path(out)))
    finally:
        Twin.check_path = original
    return calls


def apply_scene(twin: Twin, call: dict) -> None:
    twin.absent = set(call["absent"])
    for key, value in call["articulation"].items():
        twin.set_articulation(key, value)  # moves the collision objects and their boxes, as the engine does
