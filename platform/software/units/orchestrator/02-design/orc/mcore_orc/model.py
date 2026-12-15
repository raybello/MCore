"""Cell model: wafers, tools and stations, with their state machines (SW-ORC-R03, R20).

The model is what the engine believes; every hardware fact it relies on is re-read from the devices in the
interlock check of each step (interlocks.py, SW-ORC-R26). Locations are station ids, `PADDLE`, or `WIO-CAS:<slot>`.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from enum import Enum

STATIONS = ("WIO-CAS", "WIO-PAL", "CTS-SPN", "CUR-HOT", "WET-BNC", "PRS-CHK")
SEATS = ("WIO-PAL", "CTS-SPN", "CUR-HOT", "WET-BNC", "PRS-CHK")  # one wafer each; WIO-CAS has slots

# ICD-02 §2.7 tool ID codes: resistor to GND, 10 k pull-up to 3.3 V. Code 6 = teach pin tool (owner 2026-12-15).
TOOL_CODES = {1: ("scribe", 1_000), 2: ("probe", 2_200), 3: ("dispense", 4_700), 4: ("nozzle", 10_000),
              5: ("fork", 22_000), 6: ("teach", 47_000)}
TOOL_BY_NAME = {v[0]: k for k, v in TOOL_CODES.items()}
PRODUCTION_TOOLS = ("scribe", "probe", "dispense", "nozzle", "fork")   # 5 tools, 5 rack slots (ARM-RCK)
DOCKING_TOOLS = ("scribe", "probe", "dispense", "nozzle")


def id_voltage(code: int | None) -> float:
    if code is None:
        return 3.3
    r = TOOL_CODES[code][1]
    return 3.3 * r / (r + 10_000)


def classify_id(v: float | str | None) -> int | None:
    """Tool code from the ID voltage (decision windows at the midpoints, ICD-02 §2.7); None = open (no tool).
    Raises ValueError for an unavailable reading (SW-ORC-R26)."""
    if v is None or isinstance(v, str):
        raise ValueError(f"tool ID read-back unavailable ({v!r})")
    levels = sorted([(id_voltage(c), c) for c in TOOL_CODES] + [(3.3, None)])
    best = min(levels, key=lambda lc: abs(lc[0] - v))
    return best[1]


class WaferState(str, Enum):
    LOADED = "loaded"          # in the carrier, not yet picked
    IN_PROCESS = "in_process"
    DONE = "done"              # back in the carrier, flow complete
    EMPTY_SLOT = "empty_slot"  # touch check found no wafer (SW-ORC-R16)
    SCRAPPED = "scrapped"


@dataclass
class Wafer:
    id: str
    slot: int
    location: str
    state: WaferState = WaferState.LOADED
    steps_done: list[str] = field(default_factory=list)
    flat_aligned: bool = False      # true only straight after WIO-PAL (SW-ORC-R13, R12)
    last_station: str = "WIO-CAS"
    radius_mm: float | None = None  # WIO-PAL measurement
    offset_mm: tuple[float, float] = (0.0, 0.0)
    coated: bool = False
    baked: bool = False


@dataclass
class Tool:
    name: str
    code: int
    location: str  # "RCK:<slot>", "FLANGE", "DOCK"


class ModelError(Exception):
    pass


@dataclass
class CellModel:
    wafers: dict[str, Wafer] = field(default_factory=dict)
    tools: dict[str, Tool] = field(default_factory=dict)
    rack_slots: dict[int, str | None] = field(default_factory=dict)

    @classmethod
    def default(cls) -> "CellModel":
        m = cls()
        for slot, name in enumerate(PRODUCTION_TOOLS, start=1):
            m.tools[name] = Tool(name, TOOL_BY_NAME[name], f"RCK:{slot}")
            m.rack_slots[slot] = name
        return m

    # ---- tools (tool state machine: RCK:n <-> FLANGE <-> DOCK)
    def flange_tool(self) -> Tool | None:
        return next((t for t in self.tools.values() if t.location == "FLANGE"), None)

    def dock_tool(self) -> Tool | None:
        return next((t for t in self.tools.values() if t.location == "DOCK"), None)

    def move_tool(self, name: str, dest: str) -> None:
        t = self.tools[name]
        legal = {("RCK", "FLANGE"), ("FLANGE", "RCK"), ("FLANGE", "DOCK"), ("DOCK", "FLANGE")}
        if (t.location.split(":")[0], dest.split(":")[0]) not in legal:
            raise ModelError(f"tool {name}: {t.location} -> {dest} is not a legal move")
        if dest == "FLANGE" and self.flange_tool():
            raise ModelError("flange already carries a tool")
        if dest == "DOCK" and self.dock_tool():
            raise ModelError("dock already holds a tool")
        if dest.startswith("RCK:"):
            slot = int(dest[4:])
            if self.rack_slots.get(slot) != name:
                raise ModelError(f"rack slot {slot} belongs to {self.rack_slots.get(slot)}")
        t.location = dest

    # ---- wafers (wafer state machine: one wafer per seat and on the paddle)
    def wafer_at(self, loc: str) -> Wafer | None:
        return next((w for w in self.wafers.values() if w.location == loc), None)

    def load_cassette(self, slots: list[int], prefix: str = "W") -> list[Wafer]:
        out = []
        for s in slots:
            w = Wafer(id=f"{prefix}{s:02d}", slot=s, location=f"WIO-CAS:{s}")
            self.wafers[w.id] = w
            out.append(w)
        return out

    def move_wafer(self, wid: str, dest: str) -> None:
        w = self.wafers[wid]
        if dest != w.location and self.wafer_at(dest) is not None:
            raise ModelError(f"{dest} already holds {self.wafer_at(dest).id}")
        if (w.location == "PADDLE") == (dest == "PADDLE"):
            raise ModelError(f"wafer {wid}: {w.location} -> {dest} must go through the paddle")
        if w.location != "PADDLE":
            w.last_station = w.location.split(":")[0]
        w.location = dest
        if dest not in ("PADDLE",):
            w.flat_aligned = dest == "WIO-PAL" or (w.flat_aligned and dest in ("PRS-CHK",) and
                                                    w.last_station == "WIO-PAL")
        if w.state is WaferState.LOADED and dest == "PADDLE":
            w.state = WaferState.IN_PROCESS

    def snapshot(self) -> dict:
        return {"wafers": [asdict(w) | {"state": w.state.value} for w in self.wafers.values()],
                "tools": [asdict(t) for t in self.tools.values()]}
