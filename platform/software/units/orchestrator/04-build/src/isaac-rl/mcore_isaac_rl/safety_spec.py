"""SAF-HAZ / ICD-09 safety invariants of the Phase 3 CMDP, each read from its source line at run time (MCORE-265).

Plane: [MCORE-265](https://plane.raybello.com/voltpak/browse/MCORE-265/) (SW-ORC)

Numbers are parsed from the owning text (ICD-09, ADR-0019, SAF-HAZ ``interlocks.md`` / requirements, SW-ORC
``devices/arm.py``, ARM-INT ``calcs/arm_calcs.py``, ICD-03) with ``path:line``; a value with no source is
``UNVERIFIED`` and says so. Nothing here replaces the hardware safety chain (ELC-PWR / SAF-HAZ, ADR-0014, ADR-0019),
which stays the sole safety authority, or the SW-ORC twin shield (ADR-0025): the RL environment applies these
invariants so a policy is trained never to rely on them, and its episodes end on any breach.

Invariants (``SafetySpec``):

* **Door interlock** (SAF-HAZ SF-02 / SF-11, ICD-09 9.5 / 9.8): in AUTO the front doors stay guard-locked until the
  arm is parked and unpowered; a door opening with the arm powered (fault, or development mode without the enabling
  device) runs the **Cat 1** arm stop: controlled stop at <= 2 m/s^2 (1 m/s^2 with a wafer), K5 opens <= 0.5 s after
  the trigger, ARM STOP reaches the driver <= 20 ms. The environment overrides the policy with that stop and ends
  the episode (interlock breach) if the arm is still moving outside the stop envelope.
* **Shutter-closed keep-out** (twin.yaml ``shutter_band``): no arm, fork or wafer within x 696-715 + 10 mm while the
  WET-EXH shutter is not fully open.
* **TCP speed**: <= 250 mm/s (ADR-0019, ICD-09 9.8; SW-ORC ``SPEED_MM_S['free']``), <= 20 mm/s in approach corridors
  (SW-ORC ``SPEED_MM_S['corridor']``, ARM-INT-R03).
* **Kinetic energy**: no MCore source gives a cap. ``kinetic_energy_cap_j`` is **UNVERIFIED**; the reference value
  is derived (ARM-INT's ~4.3 kg moving mass at the 250 mm/s cap) and is not a requirement. IEC 61010-1 is the
  compliance basis (SAF-HAZ-R04); ISO 10218-1 is cited by ADR-0019 for the reduced speed, its clause UNVERIFIED.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from .sources import SourcedValue, find_repo_root, repo_constant

ICD09_REL = "00-program/interfaces/ICD-09-power-safety-signals.md"
ICD03_REL = "00-program/interfaces/ICD-03-wafer-handoff.md"
ADR0019_REL = "00-program/decisions/ADR-0019-arm-cat1-stop-guard-locking-development-mode.md"
INTERLOCKS_REL = "platform/safety/units/hazard-analysis/02-design/interlocks.md"
SAFHAZ_REQ_REL = "platform/safety/units/hazard-analysis/01-requirements/requirements.md"
ARM_CALCS_REL = "stations/arm-station/units/arm-integration/02-design/calcs/arm_calcs.py"
ARM_REQ_REL = "stations/arm-station/units/arm-integration/01-requirements/requirements.md"
SW_ORC_ARM_REL = "platform/software/units/orchestrator/02-design/orc/mcore_orc/devices/arm.py"
UNVERIFIED = "UNVERIFIED"


def text_value(rel: str, pattern: str, root: Path, group: int = 1, cast: Any = float) -> SourcedValue:
    """The first regex match in ``rel`` (``group`` cast with ``cast``) with its ``path:line``."""
    rx = re.compile(pattern)
    for i, line in enumerate((root / rel).read_text(encoding="utf-8").splitlines(), start=1):
        m = rx.search(line)
        if m:
            return SourcedValue(pattern, cast(m.group(group)), rel, i)
    raise KeyError(f"{pattern!r} not found in {rel}")


@dataclass(frozen=True)
class SafetySpec:
    tcp_speed_cap_mm_s: SourcedValue
    tcp_speed_cap_adr_mm_s: SourcedValue
    tcp_corridor_mm_s: SourcedValue
    cat1_decel_m_s2: SourcedValue
    cat1_decel_wafer_m_s2: SourcedValue
    k5_open_s: SourcedValue
    arm_stop_ms: SourcedValue
    stop_category: SourcedValue
    door_auto: SourcedValue          # SF-11 text: doors locked until parked and unpowered
    door_open_stop: SourcedValue     # SF-02 text
    dev_mode: SourcedValue           # SF-14 text
    dev_mode_logic: SourcedValue     # ICD-09 9.8 logic row
    compliance: SourcedValue         # SAF-HAZ-R04 (IEC/UL 61010-1)
    iso10218: SourcedValue           # ADR-0019 cites ISO 10218-1 for the reduced speed
    wafer_slip_mm: SourcedValue      # ICD-03 hand-off test: no slip > 0.5 mm
    never_slips: SourcedValue        # ARM-INT-R03
    moving_mass_kg: SourcedValue     # ARM-INT arm_calcs (~4.3 kg), for the derived KE reference only
    kinetic_energy_cap_j: float | None = None    # UNVERIFIED: no source
    extras: dict[str, Any] = field(default_factory=dict)

    @property
    def kinetic_energy_reference_j(self) -> float:
        """Derived (not a requirement): 0.5 * moving mass * (TCP cap)^2."""
        v = float(self.tcp_speed_cap_mm_s.value) * 1e-3
        return 0.5 * float(self.moving_mass_kg.value) * v * v

    def table(self) -> list[dict[str, Any]]:
        rows = []
        for name in ("tcp_speed_cap_mm_s", "tcp_speed_cap_adr_mm_s", "tcp_corridor_mm_s", "cat1_decel_m_s2",
                     "cat1_decel_wafer_m_s2", "k5_open_s", "arm_stop_ms", "stop_category", "door_auto",
                     "door_open_stop", "dev_mode", "dev_mode_logic", "compliance", "iso10218", "wafer_slip_mm",
                     "never_slips", "moving_mass_kg"):
            sv: SourcedValue = getattr(self, name)
            rows.append({"invariant": name, "value": sv.value, "source": sv.ref})
        rows.append({"invariant": "kinetic_energy_cap_j", "value": self.kinetic_energy_cap_j,
                     "source": f"{UNVERIFIED}: no MCore, SAF-HAZ or ICD source; derived reference "
                               f"{self.kinetic_energy_reference_j:.3f} J = 0.5 x {self.moving_mass_kg.value} kg "
                               f"({self.moving_mass_kg.ref}) x ({self.tcp_speed_cap_mm_s.value:.0f} mm/s)^2, "
                               "not a requirement"})
        rows.append({"invariant": "iso10218_clause", "value": None,
                     "source": f"{UNVERIFIED}: ADR-0019 cites ISO 10218-1 reduced speed without a clause "
                               "(SAF-HAZ fmea_build.py says 'clause UNVERIFIED')"})
        return rows


def load_safety_spec(repo_root: Path | None = None) -> SafetySpec:
    root = repo_root or find_repo_root()
    speeds = repo_constant(SW_ORC_ARM_REL, "SPEED_MM_S", root)
    return SafetySpec(
        tcp_speed_cap_mm_s=SourcedValue("SPEED_MM_S['free']", float(speeds.value["free"]), speeds.path, speeds.line),
        tcp_speed_cap_adr_mm_s=text_value(ADR0019_REL, r"arm TCP speed \*\*≤ (\d+) mm/s\*\*", root),
        tcp_corridor_mm_s=SourcedValue("SPEED_MM_S['corridor']", float(speeds.value["corridor"]), speeds.path,
                                       speeds.line),
        cat1_decel_m_s2=text_value(ICD09_REL, r"controlled stop \(([\d.]+) m/s², ([\d.]+) m/s² with a wafer\)", root),
        cat1_decel_wafer_m_s2=text_value(ICD09_REL, r"controlled stop \(([\d.]+) m/s², ([\d.]+) m/s² with a wafer\)",
                                         root, group=2),
        k5_open_s=text_value(ICD09_REL, r"K5 opens ≤ ([\d.]+) s after the trigger", root),
        arm_stop_ms=text_value(ICD09_REL, r"≤ (\d+) ms to the driver", root),
        stop_category=text_value(ICD09_REL, r"runs a \*\*(Cat 1)\*\* stop of the arm", root, cast=str),
        door_auto=text_value(INTERLOCKS_REL, r"^\| SF-11 \|.*?(arm parks \(Cat 1\), arm power off, then door unlocks)",
                             root, cast=str),
        door_open_stop=text_value(INTERLOCKS_REL, r"^\| SF-02 \|.*?(motion \+ heater rails off; WET PERMIT off)", root,
                                  cast=str),
        dev_mode=text_value(INTERLOCKS_REL, r"^\| SF-14 \|.*?(arm only while the enabling button is held, ≤ 250 mm/s)",
                            root, cast=str),
        dev_mode_logic=text_value(ICD09_REL,
                                  r"(arm rail \(K5\) may stay closed with a front door open \*\*only if\*\*)",
                                  root, cast=str),
        compliance=text_value(SAFHAZ_REQ_REL, r"(IEC/UL 61010-1)", root, cast=str),
        iso10218=text_value(ADR0019_REL, r"(ISO 10218-1) reduced speed", root, cast=str),
        wafer_slip_mm=text_value(ICD03_REL, r"no wafer slip > ([\d.]+) mm", root),
        never_slips=text_value(ARM_REQ_REL, r"(never slips on the paddle)", root, cast=str),
        moving_mass_kg=text_value(ARM_CALCS_REL, r"~([\d.]+) kg moving mass", root),
    )


@dataclass(frozen=True)
class StopEnvelope:
    """The Cat 1 stop the environment applies when a door opens with the arm powered (ICD-09 9.5)."""

    decel_m_s2: float
    k5_open_s: float
    tolerance_m_s: float = 0.002   # numerical slack of the envelope check (2 mm/s); not a safety number

    def max_speed_m_s(self, v0_m_s: Any, t_since_trigger_s: Any, xp: Any) -> Any:
        """Largest TCP speed inside the envelope: ``max(v0 - a t, 0)`` before K5 opens, 0 after (plus tolerance)."""
        v = xp.maximum(v0_m_s - self.decel_m_s2 * t_since_trigger_s, 0.0 * v0_m_s)
        return xp.where(t_since_trigger_s >= self.k5_open_s, 0.0 * v0_m_s, v) + self.tolerance_m_s


def stop_envelope(spec: SafetySpec, wafer: bool) -> StopEnvelope:
    a = spec.cat1_decel_wafer_m_s2 if wafer else spec.cat1_decel_m_s2
    return StopEnvelope(float(a.value), float(spec.k5_open_s.value))
