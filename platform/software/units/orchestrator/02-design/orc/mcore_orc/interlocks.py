"""Interlock checks (SW-ORC-R03, R26). Each check re-reads the hardware it relies on, in the same call as the step,
and returns None (satisfied) or a Refusal. A read-back that is missing, "unavailable" or not answering is a refusal
with code ORC_READBACK, never a pass. These checks come on top of the hardware barriers; they never replace them.
"""
from __future__ import annotations

from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import TYPE_CHECKING

from .devices.base import DeviceError, ReadbackUnavailable
from .model import classify_id

if TYPE_CHECKING:
    from .cell import Cell


@dataclass
class Refusal:
    check: str
    code: str
    message: str
    source: str

    def as_dict(self) -> dict:
        return self.__dict__.copy()


Check = Callable[["Cell", dict], Awaitable[Refusal | None]]
CHECKS: dict[str, tuple[Check, str]] = {}
AIR_LOW_KPA = 400.0       # S2 "low" threshold (5 bar supply, ICD-07; threshold UNVERIFIED, design Q8)
PADDLE_VAC_KPA = -50.0    # ICD-03 §3.2: >= 50 kPa below ambient at the pads
COATER_FINE_RPM = 1000.0  # SW-ORC-R12 (CTS-SPN Q5)
CUR_PICK_MAX_C = 60.0     # CUR-HOT-R04


def check(name: str, source: str):
    def deco(fn: Check) -> Check:
        CHECKS[name] = (fn, source)
        return fn
    return deco


def _ref(name: str, code: str, msg: str) -> Refusal:
    return Refusal(name, code, msg, CHECKS[name][1])


async def run_checks(cell: Cell, names: list[str], args: dict) -> list[Refusal]:
    out: list[Refusal] = []
    for n in names:
        fn, src = CHECKS[n]
        try:
            r = await fn(cell, args)
        except ReadbackUnavailable as e:
            r = Refusal(n, "ORC_READBACK", str(e), src)
        except DeviceError as e:
            r = Refusal(n, "ORC_READBACK" if e.code in ("ORC_TIMEOUT", "ORC_LINK_LOST") else e.code, str(e), src)
        if r:
            out.append(r)
    return out


def _bool(v, what: str) -> bool:
    if v is None or isinstance(v, str):
        raise ReadbackUnavailable("iob", f"{what} = {v!r}")
    return bool(v)


@check("safety_ok", "SW-ORC-R25; ICD-09 §9.6")
async def safety_ok(cell, a):
    s = await cell.iob.safety()
    inp = s["inputs"]
    for k in ("main_ok", "arm_stop", "estop_front", "estop_wet"):
        if not _bool(inp.get(k), f"safety/{k}"):
            return _ref("safety_ok", "E_SAFETY", f"{k} is off")
    if not str(s.get("state", "")).startswith("ok"):  # "ok_no_wet_permit" is healthy; WET checks need the permit
        return _ref("safety_ok", "E_SAFETY", f"safety state {s.get('state')}")
    return None


@check("readback_ok", "SW-ORC-R26; FW-IO design §5 (HB1-HB8)")
async def readback_ok(cell, a):
    rb = await cell.iob.readback()
    if not rb["wd_ok"]:
        return _ref("readback_ok", "E_HWMISMATCH", "HB8 output watchdog not OK")
    return None


@check("arm_parked", "ARM-INT-R06; SW-ORC-R22")
async def arm_parked(cell, a):
    st = cell.arm.state()
    if not st.parked:
        return _ref("arm_parked", "ARM_E08", "arm not parked (joints > 0.5° from the park pose or moving)")
    return None


@check("coater_slow", "SW-ORC-R12 (CTS-SPN review Q5)")
async def coater_slow(cell, a):
    st = await cell.iob.get("spin/0/state")
    if not isinstance(st, dict) or "rpm" not in st:
        raise ReadbackUnavailable("iob", "spin/0/state")
    if st["rpm"] > COATER_FINE_RPM:
        return _ref("coater_slow", "E_INTERLOCK", f"coater at {st['rpm']:.0f} rpm > 1000")
    return None


@check("cur_lid_closed", "SW-ORC-R14 (MCORE-208 row 3)")
async def cur_lid_closed(cell, a):
    v = await cell.iob.get("heater/1/lid")
    if v != "closed":
        return _ref("cur_lid_closed", "E_INTERLOCK", f"CUR lid is {v}, must be closed for a WIO move")
    return None


@check("air_ok", "SW-ORC-R10 (CUR-HOT design 4.1; air supply sensor S2)")
async def air_ok(cell, a):
    v = await cell.iob.get("ain/2/kpa")
    if not isinstance(v, (int, float)):
        raise ReadbackUnavailable("iob", "ain/2/kpa")
    if v < AIR_LOW_KPA:
        return _ref("air_ok", "E_INTERLOCK", f"air supply S2 {v:.0f} kPa < {AIR_LOW_KPA:.0f}: arm stays out of CUR")
    return None


@check("carrier_ok", "SW-ORC-R17 (WIO-CAS-R11)")
async def carrier_ok(cell, a):
    seated = _bool(await cell.iob.get("din/wio_carrier_seated"), "wio_carrier_seated")
    parked = _bool(await cell.iob.get("din/wio_bar_parked"), "wio_bar_parked")
    if not (seated and parked):
        return _ref("carrier_ok", "E_INTERLOCK", f"carrier seated={seated}, bar parked={parked}")
    return None


@check("cts_ready", "SW-ORC-R22 (CTS-SPN-R03, ICD-03 §3.4)")
async def cts_ready(cell, a):
    lid = await cell.iob.get("spin/0/lid")
    st = await cell.iob.get("spin/0/state")
    if st.get("zero_hw") in (None, "unavailable"):
        raise ReadbackUnavailable("iob", "spin/0/state.zero_hw")
    if lid != "open":
        return _ref("cts_ready", "E_INTERLOCK", f"CTS lid {lid}")
    if st["rpm"] != 0 or not st["zero_hw"]:
        return _ref("cts_ready", "E_INTERLOCK", "CTS spindle not at zero (HB2)")
    return None


@check("wet_ready", "SW-ORC-R11, R22, R23 (WET-EXH design §10)")
async def wet_ready(cell, a):
    lid = await cell.iob.get("wet/0/lid")
    sh = await cell.iob.get("wet/shutter")
    inp = (await cell.iob.safety())["inputs"]
    if cell.packml.mode.value == "Maintenance":
        return _ref("wet_ready", "E_SAFETY", "no WET in development (Maintenance) mode")
    if lid != "open" or sh != "open":
        return _ref("wet_ready", "E_INTERLOCK", f"WET lid {lid}, shutter {sh}")
    if not (_bool(inp.get("airflow"), "airflow") and _bool(inp.get("wet_permit"), "wet_permit")):
        return _ref("wet_ready", "E_SAFETY", "extraction not proven (airflow / WET PERMIT)")
    return None


@check("wet_closed_for_dispense", "SW-ORC-R11 (no dispense with the shutter open)")
async def wet_closed_for_dispense(cell, a):
    sh = await cell.iob.get("wet/shutter")
    if sh != "closed":
        return _ref("wet_closed_for_dispense", "E_INTERLOCK", f"shutter {sh}")
    return None


@check("dock_empty", "SW-ORC-R08 (ICD-02 §2.9 rule 5)")
async def dock_empty(cell, a):
    d = await cell.iob.get("dock/state")
    if not isinstance(d, dict) or d.get("state") in (None, "unavailable"):
        raise ReadbackUnavailable("iob", "dock/state")
    code = classify_id(d.get("id_v"))
    if d["state"] != "EMPTY" or code is not None:
        return _ref("dock_empty", "E_INTERLOCK", f"dock {d['state']}, tool ID {code}")
    return None


@check("paddle_vacuum", "ICD-03 §3.4 (pick: paddle vacuum before the seat releases)")
async def paddle_vacuum(cell, a):
    v = await cell.sensors.paddle_kpa()
    if v > PADDLE_VAC_KPA:
        return _ref("paddle_vacuum", "ARM_E06", f"paddle vacuum {v:.0f} kPa > {PADDLE_VAC_KPA:.0f}")
    return None


@check("cur_pick_cool", "CUR-HOT-R04; SW-ORC-R22")
async def cur_pick_cool(cell, a):
    st = await cell.iob.get("heater/1/state")
    if st["temp_c"] > CUR_PICK_MAX_C:
        return _ref("cur_pick_cool", "E_INTERLOCK", f"plate {st['temp_c']:.1f} °C > 60 °C for a cured pick")
    return None


@check("cur_lid_open", "ICD-03 §3.4 (CUR hand-off)")
async def cur_lid_open(cell, a):
    v = await cell.iob.get("heater/1/lid")
    if v != "open":
        return _ref("cur_lid_open", "E_INTERLOCK", f"CUR lid {v}")
    return None


@check("not_maintenance", "SW-ORC-R23, ADR-0019 (no chemistry in development mode)")
async def not_maintenance(cell, a):
    if cell.packml.mode.value == "Maintenance":
        return _ref("not_maintenance", "E_SAFETY", "step not allowed in development (Maintenance) mode")
    return None


@check("di_checked", "SW-ORC-R23 (WET-BNC 4.2 DI inlet check)")
async def di_checked(cell, a):
    if not cell.run_flags.get("di_ok"):
        return _ref("di_checked", "E_DI_QUALITY", "no passing DI inlet check in this run")
    return None


@check("flat_aligned", "SW-ORC-R13 (MCORE-208 routing)")
async def flat_aligned(cell, a):
    w = cell.model.wafer_at("PRS-CHK")
    if w is None or not w.flat_aligned:
        return _ref("flat_aligned", "ORC_ROUTE", "flat-critical PRS step needs a wafer that came straight from WIO-PAL")
    return None
