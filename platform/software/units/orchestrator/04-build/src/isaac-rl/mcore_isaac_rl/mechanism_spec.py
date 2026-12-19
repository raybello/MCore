"""Station mechanism (lid / shutter) mass and actuator model for the Isaac Sim cell (MCORE-270 Step 0).

Plane: [MCORE-270](https://plane.raybello.com/voltpak/browse/MCORE-270/) (SW-ORC Phase 2b)

Phase 1 gave every lid and shutter the same 0.35 kg mover and a 1000 N/m (500 N m/rad) drive. Under gravity
that drive let the WET-BNC lid sag (7.2 N lid / 1000 N/m = 7.2 mm). The real actuators are pneumatic cylinders
and a rotary actuator that hold the part against their end stop, so this module

* reads each moving mass and actuator force from the owning unit's calcs output (``file:line``), never copies it;
* sizes a stiff position drive that reaches the actuator's force after ``HOLD_SATURATION`` of error, so the
  gravity sag at a hold is ``weight / force * HOLD_SATURATION`` (well inside ``HOLD_TOL``);
* gives the stroke speed used by the dynamic stroke check (meter-out flow controls).

Values without a source in the repo are labelled ``UNVERIFIED`` in ``source``.
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass
from pathlib import Path

from .sources import SourcedValue, find_repo_root, repo_constant

G = 9.81

CTS_CALCS_OUTPUT_REL = "stations/coat-station/units/spin-coater/02-design/calcs/cts_calcs_output.txt"
BNC_CALCS_OUTPUT_REL = "stations/wet-station/units/wet-bench/02-design/calcs/bnc_calcs_output.txt"
CUR_CALCS_OUTPUT_REL = "stations/cure-station/units/cure-hotplate/02-design/calcs/cur_calcs_output.txt"
CUR_PARAMS_REL = "stations/cure-station/units/cure-hotplate/02-design/calcs/cur_params.py"
CUR_DESIGN_REL = "stations/cure-station/units/cure-hotplate/02-design/design.md"
EXH_CALCS_OUTPUT_REL = "stations/wet-station/units/extraction-containment/02-design/calcs/exh_calcs_output.txt"

# Drive sizing (model choices, not design numbers): full actuator force at 0.02 mm (linear) or 0.02 mm at the lid
# tip (rotary) of position error; critically damped. HOLD_TOL is the pass limit of the stroke check.
HOLD_SATURATION_M = 2.0e-5
HOLD_TOL_MM = 0.05
TRACK_TOL_MM = 0.50  # ramp tracking is reported, not a pass criterion (stroke times are partly UNVERIFIED)
PENETRATION_TOL_MM = 0.0  # "zero interpenetration": any contact separation below -PENETRATION_REPORT_MM fails
PENETRATION_REPORT_MM = 0.01  # PhysX solver noise floor below which a contact is reported as touching, not penetrating


# Designed sliding fits between a mechanism's moving parts and its own actuator: the pair is not a collision in the
# real machine (a rod runs inside its cylinder, a lock pin is retracted before the lid moves), so the USD filters
# exactly these pairs and nothing else. Every other static part, also of the same unit, keeps colliding with the mover.
# (part name glob in the static CAD parts, source file, text that locates the design statement)
DESIGNED_FITS: dict[str, tuple[tuple[str, str, str], ...]] = {
    "CTS-SPN.lid": (
        ("C02 guided cylinder*", "stations/coat-station/units/spin-coater/02-design/calcs/cts_calcs_output.txt",
         "E11 lid lift force"),
        ("C03 solenoid lock*", "stations/coat-station/units/spin-coater/02-design/design.md", "lid lock bolt"),
    ),
    "WET-BNC.lid": (
        ("C02 guided cylinder*", "stations/wet-station/units/wet-bench/02-design/design.md",
         "CTS twin-rod cylinder family"),
        ("C03W pneumatic lock pin*", "stations/wet-station/units/wet-bench/02-design/design.md",
         "lock pin Ø10 spring-extended"),
    ),
    # The pan's side faces lie on the bracket faces at y = +-80 (knuckle seat, zero gap by design); the C10 pin is
    # NOT filtered: with the hinge on the pin axis the pan never reaches it (2.0 mm radial gap), so a pin contact
    # still fails the check.
    "CUR-HOT.lid": (
        ("M07 hinge bracket*", "stations/cure-station/units/cure-hotplate/02-design/cad/cur_cad.py",
         "the knuckles sit on the pin between them"),
    ),
    "WET-EXH.shutter": (
        ("cyl_body", "stations/wet-station/units/extraction-containment/02-design/cad/exh_cad.py",
         'parts["cyl_body"]'),
    ),
}


def designed_fit_refs(repo_root: Path | None = None) -> dict[str, list[dict[str, str]]]:
    """``DESIGNED_FITS`` with each source resolved to ``path:line`` (raises if the design text moved)."""
    from .sources import text_line_ref

    root = repo_root or find_repo_root()
    return {
        key: [{"part": pat, "source": text_line_ref(rel, needle, root)} for pat, rel, needle in fits]
        for key, fits in DESIGNED_FITS.items()
    }


def text_value(rel_path: str, pattern: str, repo_root: Path | None = None, group: int = 1) -> SourcedValue:
    """First regex match of ``pattern`` in a text file, as a float with its ``path:line``."""
    root = repo_root or find_repo_root()
    rx = re.compile(pattern)
    for idx, line in enumerate((root / rel_path).read_text(encoding="utf-8").splitlines(), start=1):
        m = rx.search(line)
        if m:
            return SourcedValue(name=pattern, value=float(m.group(group)), path=rel_path, line=idx)
    raise KeyError(f"{pattern!r} not found in {rel_path}")


@dataclass(frozen=True)
class MechanismDrive:
    """Mass, actuator and drive gains of one articulated station mechanism."""

    key: str
    joint_type: str  # "prismatic" | "revolute"
    mass_kg: float
    mass_source: str
    actuator_max: float  # N (prismatic) or N m (revolute)
    actuator_source: str
    stroke_speed: float  # m/s (prismatic) or rad/s (revolute)
    speed_source: str
    lever_m: float = 0.0  # revolute: distance hinge -> lid tip used to turn HOLD_SATURATION into an angle

    @property
    def saturation(self) -> float:
        """Position error (m or rad) at which the drive delivers ``actuator_max``."""
        if self.joint_type == "revolute":
            return HOLD_SATURATION_M / max(self.lever_m, 1e-3)
        return HOLD_SATURATION_M

    @property
    def stiffness(self) -> float:
        """Drive stiffness: N/m (prismatic) or N m/rad (revolute)."""
        return self.actuator_max / self.saturation

    @property
    def inertia(self) -> float:
        """Effective inertia seen by the joint: kg (prismatic) or kg m^2 about the hinge (thin plate, revolute)."""
        if self.joint_type == "revolute":
            return self.mass_kg * self.lever_m**2 / 3.0
        return self.mass_kg

    @property
    def damping(self) -> float:
        """Critical damping for ``stiffness`` and ``inertia``."""
        return 2.0 * math.sqrt(self.stiffness * self.inertia)

    def gravity_load(self) -> float:
        """Worst static load on the drive: weight (N) or gravity torque with the lid horizontal (N m)."""
        if self.joint_type == "revolute":
            return self.mass_kg * G * 0.5 * self.lever_m
        return self.mass_kg * G

    def predicted_sag(self) -> float:
        """Steady hold error under gravity, m (prismatic) or m at the lid tip (revolute)."""
        err = self.gravity_load() / self.stiffness
        return err * self.lever_m if self.joint_type == "revolute" else err

    def as_dict(self) -> dict[str, object]:
        return {
            "key": self.key,
            "joint_type": self.joint_type,
            "mass_kg": round(self.mass_kg, 6),
            "mass_source": self.mass_source,
            "actuator_max": round(self.actuator_max, 4),
            "actuator_unit": "N m" if self.joint_type == "revolute" else "N",
            "actuator_source": self.actuator_source,
            "stroke_speed": round(self.stroke_speed, 6),
            "speed_unit": "rad/s" if self.joint_type == "revolute" else "m/s",
            "speed_source": self.speed_source,
            "stiffness": round(self.stiffness, 3),
            "damping": round(self.damping, 4),
            "predicted_sag_mm": round(self.predicted_sag() * 1e3, 6),
        }


def load_mechanism_drives(repo_root: Path | None = None) -> dict[str, MechanismDrive]:
    """Mechanism models keyed like ``twin.yaml`` ``articulations``, every number read from its source file."""
    root = repo_root or find_repo_root()

    # CTS-SPN: "E11 lid lift force at 1.5 bar(g) net of the lid weight  21.9 N  moving mass 167 g"
    cts_net = text_value(CTS_CALCS_OUTPUT_REL, r"E11 lid lift force.*?([\d.]+) N", root)
    cts_mass = text_value(CTS_CALCS_OUTPUT_REL, r"moving mass ([\d.]+) g", root)
    cts_speed = text_value(CTS_CALCS_OUTPUT_REL, r"E13 lid kinetic energy at ([\d.]+) mm/s", root)
    cts_m = cts_mass.value * 1e-3

    # WET-BNC: "G8 ... lift needs 21 N at 1.5 bar(g) for 7.2 N of lid"
    bnc_f = text_value(BNC_CALCS_OUTPUT_REL, r"lift needs ([\d.]+) N at", root)
    bnc_w = text_value(BNC_CALCS_OUTPUT_REL, r"for ([\d.]+) N of lid", root)

    # CUR-HOT: "S4 lid mass / gravity torque about the hinge  0.164 kg / 0.129 N m"; actuator 0.3 N m assumed (OI-4)
    cur_mass = text_value(CUR_CALCS_OUTPUT_REL, r"S4 lid mass.*?([\d.]+) kg", root)
    cur_torque = text_value(CUR_DESIGN_REL, r"OI-4 rotary actuator torque.*?\(([\d.]+) N m assumed", root)
    cur_lever = repo_constant(CUR_PARAMS_REL, "LID_L", root)

    # WET-EXH: "I3 shutter: HDPE 190 x 130 x 6.35 = 149 g (1.46 N); cylinder ... open stroke 15.7 N"
    exh_mass = text_value(EXH_CALCS_OUTPUT_REL, r"I3 shutter: .*?= ([\d.]+) g", root)
    exh_f = text_value(EXH_CALCS_OUTPUT_REL, r"open stroke ([\d.]+) N", root)

    v_lin = cts_speed.value * 1e-3
    return {
        "CTS-SPN.lid": MechanismDrive(
            "CTS-SPN.lid", "prismatic", cts_m, cts_mass.ref,
            cts_net.value + cts_m * G, f"{cts_net.ref} (net lift + lid weight)",
            v_lin, cts_speed.ref,
        ),
        "WET-BNC.lid": MechanismDrive(
            "WET-BNC.lid", "prismatic", bnc_w.value / G, f"{bnc_w.ref} (7.2 N lid weight / g)",
            bnc_f.value, bnc_f.ref,
            v_lin, f"{cts_speed.ref} (same CTS-SPN cylinder family, bnc_params.py reuse rule)",
        ),
        "CUR-HOT.lid": MechanismDrive(
            "CUR-HOT.lid", "revolute", cur_mass.value, cur_mass.ref,
            cur_torque.value, f"{cur_torque.ref} (UNVERIFIED: assumed in the CUR-HOT design, OI-4)",
            math.radians(85.0), "UNVERIFIED: no lid opening time in the CUR-HOT design; 85 deg in 1.0 s",
            lever_m=float(cur_lever.value) * 1e-3,
        ),
        "WET-EXH.shutter": MechanismDrive(
            "WET-EXH.shutter", "prismatic", exh_mass.value * 1e-3, exh_mass.ref,
            exh_f.value, exh_f.ref,
            v_lin, f"{cts_speed.ref} (UNVERIFIED for WET-EXH: CTS-SPN meter-out speed used)",
        ),
    }


@dataclass(frozen=True)
class StrokeResult:
    """Measured dynamic stroke of one mechanism (collisions on, gravity on), all lengths in mm at the part."""

    key: str
    reached_open: float  # fraction of the commanded stroke reached at the open hold (1.0 = full stroke)
    hold_err_open_mm: float  # |q - target| at the open hold (gravity sag), mm (rotary: at the lid tip)
    hold_err_closed_mm: float
    max_track_err_mm: float  # largest |q - target| while the target ramps
    max_penetration_mm: float  # deepest contact between the mover and any other collider (positive = overlap)
    worst_contact: str
    finite: bool  # no NaN / divergence (Phase 1 CUR-HOT lid: -2.7e5 rad after 3 steps)

    def checks(self) -> dict[str, bool]:
        return {
            "finite": self.finite,
            "full_stroke": self.reached_open >= 1.0 - 1e-3,
            "hold_open": self.hold_err_open_mm <= HOLD_TOL_MM,
            "hold_closed": self.hold_err_closed_mm <= HOLD_TOL_MM,
            "no_interpenetration": self.max_penetration_mm <= PENETRATION_REPORT_MM,
        }

    @property
    def passed(self) -> bool:
        return all(self.checks().values())

    def as_dict(self) -> dict[str, object]:
        return {
            "key": self.key,
            "reached_open": round(self.reached_open, 6),
            "hold_err_open_mm": round(self.hold_err_open_mm, 6),
            "hold_err_closed_mm": round(self.hold_err_closed_mm, 6),
            "max_track_err_mm": round(self.max_track_err_mm, 6),
            "max_penetration_mm": round(self.max_penetration_mm, 6),
            "worst_contact": self.worst_contact,
            "finite": self.finite,
            "checks": self.checks(),
            "passed": self.passed,
        }


def stroke_profile(drive: MechanismDrive, full_stroke: float, dt: float) -> list[tuple[str, float]]:
    """Joint targets per physics step: settle closed 0.5 s, ramp open at the stroke speed, hold 1.0 s, ramp
    closed, hold 0.5 s. Each item is (phase, target) with phase in settle/open_ramp/open_hold/close_ramp/close_hold."""
    n_ramp = max(1, int(math.ceil(full_stroke / drive.stroke_speed / dt)))
    out: list[tuple[str, float]] = [("settle", 0.0)] * int(round(0.5 / dt))
    out += [("open_ramp", full_stroke * (i + 1) / n_ramp) for i in range(n_ramp)]
    out += [("open_hold", full_stroke)] * int(round(1.0 / dt))
    out += [("close_ramp", full_stroke * (1.0 - (i + 1) / n_ramp)) for i in range(n_ramp)]
    out += [("close_hold", 0.0)] * int(round(0.5 / dt))
    return out


def evaluate_stroke(
    drive: MechanismDrive,
    full_stroke: float,
    phases: list[str],
    targets: list[float],
    positions: list[float],
    min_separation_m: float,
    worst_contact: str,
    hold_window: int,
) -> StrokeResult:
    """Reduce a stepped stroke trace (joint units: m or rad) to a :class:`StrokeResult`."""
    to_mm = (drive.lever_m if drive.joint_type == "revolute" else 1.0) * 1e3
    finite = all(math.isfinite(p) and abs(p) < 10.0 * max(full_stroke, 1e-6) + 1.0 for p in positions)
    err = [abs(p - t) for p, t in zip(positions, targets)] if finite else [float("inf")]

    def tail(phase: str) -> list[float]:
        idx = [i for i, ph in enumerate(phases) if ph == phase]
        return [err[i] for i in idx[-hold_window:]] if finite else [float("inf")]

    open_pos = [positions[i] for i, ph in enumerate(phases) if ph == "open_hold"][-hold_window:] if finite else [0.0]
    ramp_err = [err[i] for i, ph in enumerate(phases) if ph.endswith("_ramp")] if finite else [float("inf")]
    return StrokeResult(
        key=drive.key,
        reached_open=float(sum(open_pos) / len(open_pos) / full_stroke) if full_stroke else 1.0,
        hold_err_open_mm=max(tail("open_hold")) * to_mm,
        hold_err_closed_mm=max(tail("close_hold")) * to_mm,
        max_track_err_mm=max(ramp_err) * to_mm,
        max_penetration_mm=max(0.0, -min_separation_m * 1e3),
        worst_contact=worst_contact,
        finite=finite,
    )
