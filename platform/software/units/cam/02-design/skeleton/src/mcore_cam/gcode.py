"""Render a scribe job to the ICD-06 section 6.2 command set (R08).

Output: one line per command, ``<board> <command>``, board ``A`` (MCB-A, fine stage + force loop) or ``B`` (MCB-B,
coarse X/Y). Lines starting with ``;`` are comments and are never sent. SW-ORC sends each line, waits for ``ok``
(ICD-06 framing), and for ``B M53`` / ``A M53`` polls until the reply is 1. Only these codes are used:
G0, G1, G4, M53, M100, M101, M110, M111 (all in ICD-06 6.2).

Frames: path points are in Fw (um). ``Similarity`` (from SW-VIS registration, SW-VIS-R03) maps Fw to the stage frame
(um, the stage position that puts the point on the optical axis); the tool working-point offset (PRS-T1S-R14) is then
added. ``StageMap`` turns stage-frame um into each board's own mm (SW-VIS mapping matrices; identity by default).
"""
from __future__ import annotations

import math
from collections.abc import Callable
from dataclasses import dataclass

import numpy as np

from .config import CamConfig
from .scribe import ScribeJob, touchdown_s, with_overrun

ALLOWED = {"G0", "G1", "G4", "M53", "M100", "M101", "M110", "M111"}


@dataclass(frozen=True)
class Similarity:
    tx: float = 0.0
    ty: float = 0.0
    theta_rad: float = 0.0
    scale: float = 1.0

    def apply(self, pts: np.ndarray) -> np.ndarray:
        c, s = math.cos(self.theta_rad), math.sin(self.theta_rad)
        r = self.scale * np.array([[c, -s], [s, c]])
        return np.asarray(pts, dtype=float) @ r.T + np.array([self.tx, self.ty])


@dataclass(frozen=True)
class StageMap:
    m: tuple[tuple[float, float], tuple[float, float]] = ((1.0, 0.0), (0.0, 1.0))
    origin_mm: tuple[float, float] = (0.0, 0.0)

    def to_mm(self, s_um: np.ndarray) -> np.ndarray:
        return np.asarray(s_um, dtype=float) @ np.array(self.m).T / 1000.0 + np.array(self.origin_mm)


@dataclass(frozen=True)
class Machine:
    reg: Similarity = Similarity()
    tool_offset_um: tuple[float, float] = (0.0, 0.0)
    coarse: StageMap = StageMap()
    fine: StageMap = StageMap()
    surface_z_mm: Callable[[float, float], float] | float = 0.0   # fine Z at contact (SW-VIS autofocus map)

    def z(self, x_um: float, y_um: float) -> float:
        f = self.surface_z_mm
        return float(f(x_um, y_um)) if callable(f) else float(f)


def _f(v: float) -> str:
    """10 nm quantisation (R08): 5 decimals in mm."""
    s = f"{v:.5f}"
    return "0.00000" if s == "-0.00000" else s


def render(job: ScribeJob, cfg: CamConfig, mach: Machine = Machine(), header: list[str] | None = None) -> str:
    sc = cfg.scribe
    out = [f"; {h}" for h in (header or [])]
    out += ["A M110 R200 P F E", f"A G1 Z{_f(-3.0)} F{sc.travel_mm_s:.1f}"]   # telemetry on; wafer 3 mm below the tip
    ov = 2 * sc.line_width_um
    dwell_ms = math.ceil(touchdown_s(cfg) * 1000)
    for tl in job.tiles:
        tgt = np.array(tl.target)
        c_stage = mach.reg.apply(tgt[None])[0] + np.array(mach.tool_offset_um)
        cx, cy = mach.coarse.to_mm(c_stage[None])[0]
        out.append(f"; tile {tl.ix},{tl.iy} target Fw {tgt[0]:.1f},{tgt[1]:.1f} um, {len(tl.paths)} paths")
        out.append(f"B G1 X{_f(cx)} Y{_f(cy)} F{cfg.coarse_speed_mm_s:.1f}")
        out.append("B M53")
        for p in tl.paths:
            pts = with_overrun(p, ov)
            s = mach.reg.apply(pts) + np.array(mach.tool_offset_um) - c_stage
            fm = mach.fine.to_mm(s)
            zc = mach.z(*pts[0])
            z_hover, z_lift = zc - sc.hover_um / 1000, zc - sc.lift_um / 1000
            out.append(f"A G0 X{_f(fm[0, 0])} Y{_f(fm[0, 1])} Z{_f(z_lift)} F{sc.travel_mm_s:.1f}")
            out.append(f"A G1 Z{_f(z_hover)} F1.0")
            out.append("A M53")
            out.append(f"A M100 S{sc.force_mN:.2f} L{sc.force_limit_mN:.2f} K{sc.flexure_k_N_per_m:.1f}")
            out.append(f"A G4 P{dwell_ms}")
            for x, y in fm[1:]:
                out.append(f"A G1 X{_f(x)} Y{_f(y)} F{sc.speed_mm_s:.2f}")
            out.append("A M53")
            out.append("A M101")
            ze = mach.z(*pts[-1]) - sc.lift_um / 1000
            out.append(f"A G1 Z{_f(ze)} F1.0")
    out += [f"A G1 Z{_f(-3.0)} F{sc.travel_mm_s:.1f}", "A M53", "A M111"]
    return "\n".join(out) + "\n"


def validate(program: str) -> list[str]:
    """Every non-comment line is `<A|B> <code> ...` with a code from ICD-06 6.2 (R08)."""
    bad = []
    for i, line in enumerate(program.splitlines(), 1):
        if not line or line.startswith(";"):
            continue
        parts = line.split()
        if len(parts) < 2 or parts[0] not in ("A", "B") or parts[1] not in ALLOWED:
            bad.append(f"line {i}: {line}")
    return bad
