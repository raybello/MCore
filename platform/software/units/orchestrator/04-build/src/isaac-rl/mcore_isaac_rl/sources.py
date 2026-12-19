"""Read design constants from their source files in the repository, with file:line provenance.

Plane: [MCORE-264](https://plane.raybello.com/voltpak/browse/MCORE-264/) (SW-ORC Phase 2)

The Isaac Sim package must not keep a second hard-coded copy of numbers that belong to another unit
(wafer mass, pad friction, SW-ORC speed caps). This module parses the owning Python file with ``ast``
(no import, no code execution) and returns the literal value with the path and line it came from, so
reports can cite ``file:line`` and a change in the owning unit flows through on the next run.
"""

from __future__ import annotations

import ast
import math
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any

WEE_PARAMS_REL = "stations/arm-station/units/wafer-end-effector/02-design/calcs/wee_params.py"
WEE_CALCS_OUTPUT_REL = "stations/arm-station/units/wafer-end-effector/02-design/calcs/wee_calcs_output.txt"
SW_ORC_ARM_REL = "platform/software/units/orchestrator/02-design/orc/mcore_orc/devices/arm.py"
CAS_PARAMS_REL = "stations/wafer-io-station/units/cassette-load-port/02-design/calcs/cas_params.py"


@dataclass(frozen=True)
class SourcedValue:
    """A literal design constant and where it was read from."""

    name: str
    value: Any
    path: str
    line: int

    @property
    def ref(self) -> str:
        """``path:line`` reference for reports."""
        return f"{self.path}:{self.line}"


def find_repo_root(start: Path | None = None) -> Path:
    """Walk up from ``start`` (default: this file) to the MCore repo root (holds ``00-program/``)."""
    here = (start or Path(__file__)).resolve()
    for cand in (here, *here.parents):
        if (cand / "00-program").is_dir() and (cand / "stations").is_dir():
            return cand
    raise FileNotFoundError(f"MCore repository root not found above {here}")


@lru_cache(maxsize=None)
def _module_constants(abs_path: str) -> dict[str, tuple[Any, int]]:
    tree = ast.parse(Path(abs_path).read_text(encoding="utf-8"), filename=abs_path)
    out: dict[str, tuple[Any, int]] = {}
    for node in tree.body:
        targets: list[ast.expr] = []
        if isinstance(node, ast.Assign):
            targets = list(node.targets)
        elif isinstance(node, ast.AnnAssign) and node.value is not None:
            targets = [node.target]
        if not targets:
            continue
        value_node = node.value  # type: ignore[union-attr]
        try:
            value = ast.literal_eval(value_node)
        except ValueError:
            continue
        for tgt in targets:
            if isinstance(tgt, ast.Name):
                out[tgt.id] = (value, node.lineno)
            elif isinstance(tgt, ast.Tuple) and isinstance(value, tuple) and len(tgt.elts) == len(value):
                for elt, val in zip(tgt.elts, value):
                    if isinstance(elt, ast.Name):
                        out[elt.id] = (val, node.lineno)
    return out


def repo_constant(rel_path: str, name: str, repo_root: Path | None = None) -> SourcedValue:
    """Return the literal module-level constant ``name`` from ``rel_path`` (repo-relative)."""
    root = repo_root or find_repo_root()
    consts = _module_constants(str((root / rel_path).resolve()))
    if name not in consts:
        raise KeyError(f"{name} is not a literal module-level constant in {rel_path}")
    value, line = consts[name]
    return SourcedValue(name=name, value=value, path=rel_path, line=line)


def text_line_ref(rel_path: str, needle: str, repo_root: Path | None = None) -> str:
    """Return ``path:line`` of the first line in a text file that contains ``needle``."""
    root = repo_root or find_repo_root()
    for idx, line in enumerate((root / rel_path).read_text(encoding="utf-8").splitlines(), start=1):
        if needle in line:
            return f"{rel_path}:{idx}"
    raise KeyError(f"{needle!r} not found in {rel_path}")


# ------------------------------------------------------------------ constants used by the P2 model
def wafer_mass_kg() -> SourcedValue:
    """100 mm wafer mass (ICD-03 3.1 C5, 9.6 g) from ``wee_params.WAFER_MASS_G``."""
    sv = repo_constant(WEE_PARAMS_REL, "WAFER_MASS_G")
    return SourcedValue(sv.name, round(float(sv.value) * 1e-3, 12), sv.path, sv.line)


def wafer_thickness_m() -> SourcedValue:
    """100 mm wafer mean thickness (0.525 mm) from ``wee_params.WAFER_T``."""
    sv = repo_constant(WEE_PARAMS_REL, "WAFER_T")
    return SourcedValue(sv.name, round(float(sv.value) * 1e-3, 12), sv.path, sv.line)


def wafer_thickness_max_m() -> SourcedValue:
    """100 mm wafer maximum thickness (0.550 mm) from ``wee_params.WAFER_T_MAX``."""
    sv = repo_constant(WEE_PARAMS_REL, "WAFER_T_MAX")
    return SourcedValue(sv.name, round(float(sv.value) * 1e-3, 12), sv.path, sv.line)


def pad_friction_mu() -> SourcedValue:
    """PEEK-on-Si static friction (min, nominal, max) from ``wee_params.MU_PEEK_SI`` (UNVERIFIED there)."""
    return repo_constant(WEE_PARAMS_REL, "MU_PEEK_SI")


def sw_orc_joint_speed_rad_s() -> SourcedValue:
    """SW-ORC joint-space speed cap (60 deg/s, UNVERIFIED for the real arm) in rad/s."""
    sv = repo_constant(SW_ORC_ARM_REL, "JOINT_SPEED_DEG_S")
    return SourcedValue(sv.name, math.radians(float(sv.value)), sv.path, sv.line)


def sw_orc_tcp_speeds_m_s() -> SourcedValue:
    """SW-ORC TCP speed classes (free 250, corridor 20, final 5 mm/s, ...) in m/s."""
    sv = repo_constant(SW_ORC_ARM_REL, "SPEED_MM_S")
    return SourcedValue(sv.name, {k: float(v) * 1e-3 for k, v in sv.value.items()}, sv.path, sv.line)


def thin_disk_inertia_kg_m2(mass_kg: float, radius_m: float) -> tuple[float, float, float]:
    """Thin-disk principal moments about the CoM: ``Ixx = Iyy = m R^2 / 4``, ``Izz = m R^2 / 2``."""
    ixx = 0.25 * mass_kg * radius_m * radius_m
    return (ixx, ixx, 2.0 * ixx)


def stadium_area_mm2(length_mm: float, width_mm: float) -> float:
    """Stadium (slot) area, same formula as ``wee_calcs.stadium_area``."""
    return (length_mm - width_mm) * width_mm + math.pi * (width_mm / 2.0) ** 2


def wee_pad_vacuum_areas_m2() -> dict[str, Any]:
    """Per-pad vacuum areas from the ``wee_params`` pad and slot sizes (``wee_calcs`` section C).

    ``slot``: the 6 x 0.8 slot alone (lower bound); ``effective``: slot + half the land (linear pressure drop
    across a lapped land). Returns the values in m^2 plus the ``wee_params`` line refs.
    """
    pad_l = repo_constant(WEE_PARAMS_REL, "PAD_L")
    pad_w = repo_constant(WEE_PARAMS_REL, "PAD_W")
    slot_l = repo_constant(WEE_PARAMS_REL, "SLOT_L")
    slot_w = repo_constant(WEE_PARAMS_REL, "SLOT_W")
    a_slot = stadium_area_mm2(float(slot_l.value), float(slot_w.value))
    a_land = stadium_area_mm2(float(pad_l.value), float(pad_w.value))
    a_eff = a_slot + 0.5 * (a_land - a_slot)
    return {
        "slot_m2": a_slot * 1e-6,
        "land_m2": a_land * 1e-6,
        "effective_m2": a_eff * 1e-6,
        "refs": [pad_l.ref, slot_l.ref],
    }


# ------------------------------------------------------------------ thick-hull clearance check (WIO-CAS stack)
CAS_CALCS_OUTPUT_REL = "stations/wafer-io-station/units/cassette-load-port/02-design/calcs/cas_calcs_output.txt"
# Arm z repeatability 0.2 mm + 1 deg paddle tilt over 62 mm (1.08 mm): the tolerance cas_calcs B subtracts.
CAS_STACK_TOLERANCE_MM = 0.2 + 1.08


def wafer_hull_clearances(hull_mm: float, repo_root: Path | None = None) -> dict[str, Any]:
    """Clearances in the WIO-CAS slot stack for the real wafer and for a bottom-aligned hull of ``hull_mm``.

    The hull grows only upward from the real underside, so it can never hide a contact under the wafer (pads,
    buttons, chucks); it can only cause a false contact above it. The two places where something passes close
    above a wafer are the cassette cases of ``cas_calcs`` B: (1) a lifted wafer at hover under the shelf above,
    (2) an empty paddle entering above the wafer in the slot below. Station overheads are measured in Test C.
    """
    root = repo_root or find_repo_root()
    pitch = repo_constant(CAS_PARAMS_REL, "PITCH", root)
    shelf_t = repo_constant(CAS_PARAMS_REL, "SHELF_T", root)
    button_h = repo_constant(CAS_PARAMS_REL, "BUTTON_H", root)
    hover = repo_constant(WEE_PARAMS_REL, "HOVER", root)
    release = repo_constant(WEE_PARAMS_REL, "RELEASE_DEPTH", root)
    paddle_t = repo_constant(WEE_PARAMS_REL, "PADDLE_T", root)
    pad_proud = repo_constant(WEE_PARAMS_REL, "PAD_PROUD", root)
    t_max = repo_constant(WEE_PARAMS_REL, "WAFER_T_MAX", root)
    shelf_above_underside = float(pitch.value) - float(button_h.value) - float(shelf_t.value)
    tine_bottom = -(float(release.value) + float(paddle_t.value) + float(pad_proud.value))
    tol = CAS_STACK_TOLERANCE_MM

    def _case(top_real: float, obstacle: float, above: bool) -> dict[str, float]:
        # above=True: obstacle above the wafer top; above=False: wafer top below the obstacle bottom (tine)
        real = obstacle - top_real
        hull = real - (hull_mm - float(t_max.value))
        return {
            "real_mm": round(real, 3),
            "hull_mm": round(hull, 3),
            "real_with_tol_mm": round(real - tol, 3),
            "hull_with_tol_mm": round(hull - tol, 3),
        }

    lifted = _case(float(hover.value) + float(t_max.value), shelf_above_underside, True)
    below = _case(-float(pitch.value) + float(t_max.value), tine_bottom, False)
    return {
        "hull_thickness_mm": hull_mm,
        "wafer_t_max_mm": float(t_max.value),
        "tolerance_mm": tol,
        "tolerance_source": text_line_ref(CAS_CALCS_OUTPUT_REL, "arm z repeatability", root),
        "lifted_wafer_to_shelf_above": lifted,
        "paddle_entry_to_wafer_below": below,
        "all_positive_with_tol": lifted["hull_with_tol_mm"] > 0.0 and below["hull_with_tol_mm"] > 0.0,
        "refs": [pitch.ref, shelf_t.ref, button_h.ref, hover.ref, release.ref, paddle_t.ref, t_max.ref],
    }


# ------------------------------------------------------------------ P2 input-number trace table
def _range_ref(ref: str, first: int, last: int) -> str:
    path, line = ref.rsplit(":", 1)
    return f"{path}:{int(line) + first}-{int(line) + last}"


def p2_source_table(repo_root: Path | None = None) -> list[dict[str, str]]:
    """Every P2 input number with its source ``file:line``; ``NO SOURCE`` where the repo has none."""
    root = repo_root or find_repo_root()
    wee_req = "stations/arm-station/units/wafer-end-effector/01-requirements/requirements.md"
    wee_calcs = "stations/arm-station/units/wafer-end-effector/02-design/calcs/wee_calcs.py"
    arm_model = "stations/arm-station/units/arm-integration/02-design/calcs/arm_model.py"
    arm_design = "stations/arm-station/units/arm-integration/02-design/design.md"
    icd03 = "00-program/interfaces/ICD-03-wafer-handoff.md"
    out = "stations/arm-station/units/wafer-end-effector/02-design/calcs/wee_calcs_output.txt"

    def t(rel: str, needle: str) -> str:
        return text_line_ref(rel, needle, root)

    def c(rel: str, name: str) -> str:
        return repo_constant(rel, name, root).ref

    no = "NO SOURCE"
    return [
        {"quantity": "B601-DM effort limits [27, 27, 27, 7, 7, 7] N·m and URDF velocity tags [50 x3, 200 x3] rad/s",
         "source": f"{_range_ref(t(arm_model, 'URDF_JOINTS = ['), 1, 6)} (verbatim from the URDF named at "
                   f"{t(arm_model, 'ReBot_Arm_DM.urdf')})"},
        {"quantity": "Joint velocity cap 60 deg/s (1.047 rad/s), all joints",
         "source": f"{c(SW_ORC_ARM_REL, 'JOINT_SPEED_DEG_S')} "
                   "(SW-ORC value, marked UNVERIFIED for the real arm there)"},
        {"quantity": "Joint acceleration / jerk caps", "source": f"{no}: UNVERIFIED placeholders, P7 calibrates"},
        {"quantity": "TCP speed classes 250 / 20 / 5 mm/s",
         "source": f"{c(SW_ORC_ARM_REL, 'SPEED_MM_S')}; {_range_ref(t(icd03, 'Free-space speed'), 0, 2)} "
                   "(5 mm/s is a proposal, "
                   "TBD-ARM-INT); " + t(arm_design, "| R03 speeds |")},
        {"quantity": "TCP accel <= 1.0 m/s², jerk <= 10 m/s³ with a wafer",
         "source": f"{t(arm_design, '| R03 speeds |')} (ARM-INT-R03 itself: 'acceleration limits set so a wafer never "
                   f"slips'); {c(WEE_PARAMS_REL, 'A_TRANSFER')}"},
        {"quantity": "Armature, joint damping, Coulomb friction, PD gains",
         "source": f"{no}: UNVERIFIED placeholders with domain-randomisation ranges, P7 sim-to-real calibrates"},
        {"quantity": "Vacuum ≥ 50 kPa (ARM-WEE-R03)", "source": t(wee_req, "| ARM-WEE-R03 |")},
        {"quantity": "A_eff 31.8 mm² (3 × (slot + half land) = 3 × 10.61)",
         "source": f"{t(wee_calcs, 'a_eff = a_slot')}; sizes {c(WEE_PARAMS_REL, 'PAD_L')}, "
                   f"{c(WEE_PARAMS_REL, 'SLOT_L')}; result {t(out, 'effective vacuum area per pad')}"},
        {"quantity": "F_vac 1.59 N nominal", "source": t(out, "50 kPa, effective, mu 0.20")},
        {"quantity": "F_vac randomisation 0.70 N (slot only, 50 kPa) .. 2.07 N (effective, 65 kPa)",
         "source": f"{t(out, '50 kPa, slot only (lower bound), mu 0.20')}; {t(out, '65 kPa, effective, mu 0.20')}"},
        {"quantity": "Pad seal-gap threshold 0.15 mm",
         "source": f"{no}: placeholder (equals the slot depth {c(WEE_PARAMS_REL, 'SLOT_D')}); P6 bench test"},
        {"quantity": "Single-pad seal-loss pressure collapse 10 ms", "source": f"{no}: placeholder (< S5 time)"},
        {"quantity": "V6 release ramp 30 ms",
         "source": f"{t(out, 'release: pads above -5 kPa(g) after V6 vents')} (29.74 ms); "
                   f"R15 limit {t(wee_req, '| ARM-WEE-R15 |')}"},
        {"quantity": "S5 fault flag 8 ms (model parameter, not a simulated result)",
         "source": f"{t(out, 'loss detection, one pad open, S5 on the forearm')} (7.96 ms)"},
        {"quantity": "S5 loss detection ≤ 50 ms requirement",
         "source": f"{t(wee_req, '| ARM-WEE-R03 |')}; {t(wee_req, '| ARM-WEE-R15 |')}"},
        {"quantity": "Pad friction mu_s 0.20 / 0.25 / 0.35",
         "source": f"{c(WEE_PARAMS_REL, 'MU_PEEK_SI')} (UNVERIFIED there: coupon test in ARM-WEE 05)"},
        {"quantity": "mu_d / mu_s", "source": f"{no}: model uses 1.0 (see onset study), randomised 0.85..1.0"},
        {"quantity": "Wafer mass 9.6 g", "source": f"{c(WEE_PARAMS_REL, 'WAFER_MASS_G')}; {t(icd03, '| Mass |')}"},
        {"quantity": "Wafer thickness 0.525 mm (max 0.550)",
         "source": f"{c(WEE_PARAMS_REL, 'WAFER_T')}; {c(WEE_PARAMS_REL, 'WAFER_T_MAX')}"},
        {"quantity": "Hand-off seats (xy, z_s, heading, A)",
         "source": f"{_range_ref(t('00-program/layout/placements.yaml', 'handoffs:'), 1, 6)}; PRS-CHK z_s from "
                   f"{t('stations/precision-station/units/vacuum-chuck/02-design/design.md', '**seat top Z_s**')}"},
    ]
