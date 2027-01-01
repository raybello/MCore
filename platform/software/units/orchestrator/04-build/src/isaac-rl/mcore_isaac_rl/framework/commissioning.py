"""Sim-to-real commissioning protocol, bench-data analyzer, and DR feedback generator (MCORE-269).

Plane: [MCORE-269](https://plane.raybello.com/voltpak/browse/MCORE-269/) (SW-ORC Phase 7)

Provides the scripted commissioning workflow for physical ``reBot B601-DM`` + ``ARM-WEE``
bring-up when hardware arrives (runs nothing on hardware and buys nothing):
1. Kinematic ``FLANGE_Z6`` measurement against URDF nominal ``53.0 mm`` (``kinematics.py:30``).
2. Per-joint Coulomb friction, viscous damping, bi-directional backlash, and USB-CAN control
   latency characterization.
3. Progressive speed-ramp checklist at **10%, 25%, 50%, and 100%** with a dummy 100 mm Si wafer
   and optical slip verification (``<= 0.25 mm`` Phase 4/6 limit, ``<= 0.50 mm`` ICD-03 limit).
4. Vacuum seal hold-time and leak-down curve ``P(t)`` characterization (fitting exponential
   ``tau_leak_s``), feeding the paddle-vacuum robustness work motivated by Phase 6's unmitigated
   vacuum-loss wafer slide-offs (``420/750`` episodes).
5. Deterministic feedback of measured hardware parameters into ``mcore-rl`` domain randomisation
   (DR) overrides without weakening conservative safety bounds.
"""
from __future__ import annotations

import json
import math
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
import yaml

from ..actuator_spec import DEFAULT_COULOMB_FRICTION_NM, DEFAULT_JOINT_DAMPING_NM_S_RAD
from ..p4_spec import CONTROL_HZ, SLIP_LIMIT_P4_MM, VACUUM_DETECT_S, dr_ranges
from ..wafer_physics import S5_FAULT_REQ_MAX_S

NOMINAL_FLANGE_Z6_MM = 53.0  # mcore_orc/kinematics.py:30 FLANGE_Z6 = 0.053 m
FLANGE_Z6_WARN_DELTA_MM = 0.50
FLANGE_Z6_RMS_MAX_MM = 0.25
REQUIRED_RAMP_PCTS: tuple[int, ...] = (10, 25, 50, 100)
ICD03_SLIP_LIMIT_MM = 0.50
TRACKING_BUDGET_MM = 2.40  # Phase 4 drive mode (c) max tracking displacement (MCORE-266)
VACUUM_NOMINAL_KPA = -50.0  # ARM-WEE-R03 >= 50 kPa vacuum
VACUUM_RELEASE_KPA = -5.0  # V6 vent threshold (wee_calcs_output.txt:60)
V6_RELEASE_REQ_MAX_MS = 300.0  # ARM-WEE-R15 <= 300 ms
S5_DETECT_REQ_MAX_MS = S5_FAULT_REQ_MAX_S * 1000.0  # 50.0 ms (ARM-WEE-R03)


@dataclass(frozen=True)
class LeakDownFit:
    """Exponential vacuum leak-down fit ``P(t) = P0 * exp(-t / tau_leak_s)``."""

    p0_kpa: float
    tau_leak_s: float
    r_squared: float
    hold_time_to_50kpa_s: float
    hold_time_to_20kpa_s: float
    hold_time_to_release_s: float
    samples: int

    def as_dict(self) -> dict[str, Any]:
        return {
            "p0_kpa": round(self.p0_kpa, 2),
            "tau_leak_s": round(self.tau_leak_s, 4),
            "r_squared": round(self.r_squared, 4),
            "hold_time_to_50kpa_s": round(self.hold_time_to_50kpa_s, 3),
            "hold_time_to_20kpa_s": round(self.hold_time_to_20kpa_s, 3),
            "hold_time_to_release_s": round(self.hold_time_to_release_s, 3),
            "samples": self.samples,
        }


def fit_leak_down_curve(curve: Sequence[Mapping[str, Any]]) -> LeakDownFit:
    """Fit ``P(t) = P0 * exp(-t / tau_leak_s)`` to gauge vacuum samples ``[{t_s, p_kpa}, ...]``."""
    pts = sorted(
        [(float(r["t_s"]), float(r["p_kpa"])) for r in curve],
        key=lambda x: x[0],
    )
    if len(pts) < 3:
        raise ValueError("leak_down_curve requires at least 3 (t_s, p_kpa) samples")
    t = np.asarray([p[0] for p in pts], dtype=np.float64)
    p = np.asarray([p[1] for p in pts], dtype=np.float64)
    t = t - t[0]
    mag = np.maximum(-p, 1e-3)  # gauge vacuum magnitude [kPa] (negative gauge pressure)
    p0_mag = float(mag[0])
    if p0_mag < 5.0:
        raise ValueError(f"initial vacuum magnitude {p0_mag:.2f} kPa is too weak (< 5 kPa)")

    # Log-linear regression on valid samples above noise floor (> 1.0 kPa)
    mask = mag > 1.0
    if int(np.sum(mask)) < 2:
        raise ValueError("insufficient samples above 1.0 kPa vacuum magnitude for leak-down fit")
    tm = t[mask]
    ym = np.log(mag[mask])
    slope, intercept = np.polyfit(tm, ym, 1)
    y_pred = slope * tm + intercept
    ss_res = float(np.sum((ym - y_pred) ** 2))
    ss_tot = float(np.sum((ym - float(np.mean(ym))) ** 2))
    r2 = 1.0 - (ss_res / ss_tot) if ss_tot > 1e-12 else 1.0

    # Negative slope means pressure decays toward 0; guard against flat (near-zero leak)
    tau = float(-1.0 / slope) if slope < -1e-6 else 1e4
    p0_fit = -float(math.exp(intercept))

    def _crossing_time(thresh_kpa: float) -> float:
        # First interpolated time where p_kpa rises above thresh_kpa (less negative)
        if p[0] >= thresh_kpa:
            return 0.0
        for i in range(len(p) - 1):
            if p[i] < thresh_kpa <= p[i + 1]:
                frac = (thresh_kpa - p[i]) / max(p[i + 1] - p[i], 1e-9)
                return float(t[i] + frac * (t[i + 1] - t[i]))
        # Extrapolate via fitted exponential if curve did not cross within recording window
        ratio = abs(thresh_kpa) / max(abs(p0_fit), 1e-6)
        if 0.0 < ratio < 1.0 and tau < 1e4:
            return float(-tau * math.log(ratio))
        return float(t[-1])

    return LeakDownFit(
        p0_kpa=float(p[0]),
        tau_leak_s=tau,
        r_squared=max(0.0, min(1.0, r2)),
        hold_time_to_50kpa_s=_crossing_time(-50.0),
        hold_time_to_20kpa_s=_crossing_time(-20.0),
        hold_time_to_release_s=_crossing_time(VACUUM_RELEASE_KPA),
        samples=len(pts),
    )


def blank_template() -> dict[str, Any]:
    """Return an annotated blank measurement template for physical B601-DM + ARM-WEE commissioning."""
    return {
        "schema_version": 1,
        "plane_item": "MCORE-269",
        "arm_serial": "B601-DM-TBD",
        "wee_serial": "ARM-WEE-REV1-TBD",
        "operator": "owner",
        "measured_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "hardware_verified": False,
        "flange_z6": {
            "method": "gauge_block_multi_pose_dial_indicator",
            "nominal_mm": NOMINAL_FLANGE_Z6_MM,
            "measured_mm": 53.0,
            "residual_rms_mm": 0.12,
            "poses_measured": 8,
        },
        "joints": {
            "coulomb_friction_nm": list(DEFAULT_COULOMB_FRICTION_NM),
            "viscous_damping_nm_s_rad": list(DEFAULT_JOINT_DAMPING_NM_S_RAD),
            "backlash_deg": [0.04, 0.04, 0.04, 0.05, 0.05, 0.05],
        },
        "latency": {
            "method": "usb_can_step_response_20_trials",
            "p50_ms": 18.0,
            "p95_ms": 32.0,
            "max_ms": 42.0,
            "samples": 20,
        },
        "static_friction_tilt_deg": None,
        "speed_ramps": [
            {
                "pct": pct,
                "wafer_type": "dummy_100mm_Si_9.6g",
                "tcp_cap_mm_s": round(250.0 * pct / 100.0, 2),
                "joint_cap_deg_s": round(60.0 * pct / 100.0, 2),
                "optical_slip_mm": 0.0,
                "tracking_error_mm": 0.0,
                "shield_fallbacks": 0,
                "shield_holds": 0,
                "passed": False,
            }
            for pct in REQUIRED_RAMP_PCTS
        ],
        "vacuum": {
            "pump_model": "ARM-WEE-vacuum-supply",
            "sensor_s5_detect_ms": 12.0,
            "valve_v6_release_ms": 35.0,
            "leak_down_curve": [
                {"t_s": 0.0, "p_kpa": -65.0},
                {"t_s": 0.25, "p_kpa": -58.0},
                {"t_s": 0.50, "p_kpa": -51.5},
                {"t_s": 1.00, "p_kpa": -40.5},
                {"t_s": 2.00, "p_kpa": -25.0},
                {"t_s": 4.00, "p_kpa": -9.5},
                {"t_s": 6.00, "p_kpa": -3.5},
            ],
        },
    }


def analyze_commissioning(
    data: Mapping[str, Any],
    *,
    repo_root: Path | None = None,
) -> dict[str, Any]:
    """Validate bench commissioning data and derive updated ``mcore-rl`` DR overrides."""
    base_dr = dr_ranges(repo_root)
    checks: dict[str, bool] = {}
    findings: list[str] = []

    # 1. FLANGE_Z6 kinematic calibration
    fz = data.get("flange_z6") or {}
    z6_meas = float(fz["measured_mm"])
    z6_rms = float(fz["residual_rms_mm"])
    z6_delta = z6_meas - NOMINAL_FLANGE_Z6_MM
    checks["flange_z6_rms_ok"] = z6_rms <= FLANGE_Z6_RMS_MAX_MM
    checks["flange_z6_within_urdf_tol"] = abs(z6_delta) <= FLANGE_Z6_WARN_DELTA_MM
    if not checks["flange_z6_within_urdf_tol"]:
        findings.append(
            f"FLANGE_Z6 delta {z6_delta:+.3f} mm exceeds +/-{FLANGE_Z6_WARN_DELTA_MM:.2f} mm: "
            "open PGM-REQ / ARM-INT kinematics update and re-plan transits before RL deployment"
        )
    if not checks["flange_z6_rms_ok"]:
        findings.append(
            f"FLANGE_Z6 fit RMS {z6_rms:.3f} mm > {FLANGE_Z6_RMS_MAX_MM:.2f} mm: repeat touch-probe calibration"
        )

    # 2. Joint friction, damping, backlash, and control latency
    j = data.get("joints") or {}
    coulomb = [float(x) for x in j["coulomb_friction_nm"]]
    damping = [float(x) for x in j["viscous_damping_nm_s_rad"]]
    backlash = [float(x) for x in j["backlash_deg"]]
    if not (len(coulomb) == len(damping) == len(backlash) == 6):
        raise ValueError("joints.coulomb_friction_nm, viscous_damping_nm_s_rad, and backlash_deg must have 6 values")
    if any(x <= 0.0 for x in coulomb) or any(x <= 0.0 for x in damping) or any(x < 0.0 for x in backlash):
        raise ValueError("friction/damping must be > 0 and backlash >= 0")

    fric_ratios = [m / d for m, d in zip(coulomb, DEFAULT_COULOMB_FRICTION_NM)]
    damp_ratios = [m / d for m, d in zip(damping, DEFAULT_JOINT_DAMPING_NM_S_RAD)]
    max_backlash = max(backlash)

    lat = data.get("latency") or {}
    lat_p95 = float(lat["p95_ms"])
    lat_max = float(lat["max_ms"])
    dt_ms = 1000.0 / CONTROL_HZ  # 50.0 ms at 20 Hz
    measured_lat_steps = max(1, math.ceil(lat_max / dt_ms))
    checks["latency_within_2_steps"] = lat_max <= 2.0 * dt_ms
    if not checks["latency_within_2_steps"]:
        findings.append(f"Max control latency {lat_max:.1f} ms exceeds 2 policy ticks ({2.0 * dt_ms:.0f} ms)")

    # 3. Speed ramps at 10, 25, 50, 100% with dummy wafer + optical slip check
    ramps = list(data.get("speed_ramps") or [])
    ramp_by_pct = {int(r["pct"]): r for r in ramps}
    checks["speed_ramps_all_pcts_present"] = all(p in ramp_by_pct for p in REQUIRED_RAMP_PCTS)
    ramps_ok = checks["speed_ramps_all_pcts_present"]
    max_slip = 0.0
    max_track = 0.0
    for pct in REQUIRED_RAMP_PCTS:
        r = ramp_by_pct.get(pct)
        if r is None:
            findings.append(f"Missing speed ramp entry for {pct}%")
            continue
        slip = float(r["optical_slip_mm"])
        trk = float(r["tracking_error_mm"])
        max_slip = max(max_slip, slip)
        max_track = max(max_track, trk)
        step_ok = (
            bool(r.get("passed", False))
            and slip <= SLIP_LIMIT_P4_MM
            and trk <= TRACKING_BUDGET_MM
            and int(r.get("shield_holds", 0)) == 0
        )
        checks[f"speed_ramp_{pct}pct_ok"] = step_ok
        if not step_ok:
            ramps_ok = False
            findings.append(
                f"Speed ramp {pct}% failed: optical_slip={slip:.3f} mm (limit {SLIP_LIMIT_P4_MM}), "
                f"tracking={trk:.2f} mm (budget {TRACKING_BUDGET_MM}), holds={r.get('shield_holds', 0)}"
            )
    checks["speed_ramps_all_passed"] = ramps_ok

    # 4. Vacuum seal hold-time & leak-down curve
    vac = data.get("vacuum") or {}
    leak = fit_leak_down_curve(vac["leak_down_curve"])
    s5_ms = float(vac["sensor_s5_detect_ms"])
    v6_ms = float(vac["valve_v6_release_ms"])
    checks["vacuum_initial_ok"] = leak.p0_kpa <= VACUUM_NOMINAL_KPA
    checks["vacuum_s5_detect_ok"] = s5_ms <= S5_DETECT_REQ_MAX_MS
    checks["vacuum_v6_release_ok"] = v6_ms <= V6_RELEASE_REQ_MAX_MS
    checks["vacuum_hold_exceeds_detect"] = leak.hold_time_to_50kpa_s >= (s5_ms / 1000.0)
    if not checks["vacuum_initial_ok"]:
        findings.append(f"Initial vacuum {leak.p0_kpa:.1f} kPa weaker than {VACUUM_NOMINAL_KPA:.1f} kPa (ARM-WEE-R03)")
    if not checks["vacuum_s5_detect_ok"]:
        findings.append(f"S5 detection latency {s5_ms:.1f} ms > {S5_DETECT_REQ_MAX_MS:.1f} ms (ARM-WEE-R03)")
    if not checks["vacuum_v6_release_ok"]:
        findings.append(f"V6 release time {v6_ms:.1f} ms > {V6_RELEASE_REQ_MAX_MS:.1f} ms (ARM-WEE-R15)")

    # 5. Compute calibrated DR overrides for mcore-rl (envelope-widening: never narrower than Phase 4 safety DR)
    fric_lo = round(min(base_dr["joint_friction_scale"].lo, min(fric_ratios) * 0.85), 3)
    fric_hi = round(max(base_dr["joint_friction_scale"].hi, max(fric_ratios) * 1.15), 3)
    damp_lo = round(min(base_dr["joint_damping_scale"].lo, min(damp_ratios) * 0.85), 3)
    damp_hi = round(max(base_dr["joint_damping_scale"].hi, max(damp_ratios) * 1.15), 3)
    q_noise_hi = round(max(base_dr["q_noise_deg"].hi, 0.5 * max_backlash * 1.25), 4)
    lat_hi = max(int(base_dr["latency_steps"].hi), measured_lat_steps)

    mu_lo = base_dr["mu_s"].lo
    mu_hi = base_dr["mu_s"].hi
    if data.get("static_friction_tilt_deg") is not None:
        mu_meas = math.tan(math.radians(float(data["static_friction_tilt_deg"])))
        mu_lo = round(min(mu_lo, mu_meas * 0.85), 4)
        mu_hi = round(max(mu_hi, mu_meas * 1.15), 4)

    dr_overrides = {
        "schema_version": 1,
        "source_plane_item": "MCORE-269",
        "arm_serial": data.get("arm_serial"),
        "wee_serial": data.get("wee_serial"),
        "measured_at": data.get("measured_at"),
        "flange_z6_measured_mm": round(z6_meas, 3),
        "flange_z6_delta_mm": round(z6_delta, 3),
        "dr_ranges": {
            "joint_friction_scale": [fric_lo, fric_hi],
            "joint_damping_scale": [damp_lo, damp_hi],
            "q_noise_deg": [-q_noise_hi, q_noise_hi],
            "latency_steps": [0, lat_hi],
            "mu_s": [mu_lo, mu_hi],
        },
        "measured_actuator_nominal": {
            "coulomb_friction_nm": coulomb,
            "viscous_damping_nm_s_rad": damping,
            "backlash_deg": backlash,
            "latency_p95_ms": round(lat_p95, 2),
            "latency_max_ms": round(lat_max, 2),
        },
        "vacuum_robustness_inputs": {
            **leak.as_dict(),
            "sensor_s5_detect_ms": round(s5_ms, 2),
            "valve_v6_release_ms": round(v6_ms, 2),
            "detect_req_ms": round(VACUUM_DETECT_S * 1000.0, 1),
        },
    }

    all_passed = all(checks.values())
    return {
        "passed": all_passed,
        "checks": checks,
        "findings": findings,
        "summary": {
            "flange_z6_mm": round(z6_meas, 3),
            "flange_z6_delta_mm": round(z6_delta, 3),
            "flange_z6_rms_mm": round(z6_rms, 3),
            "max_backlash_deg": round(max_backlash, 4),
            "latency_max_ms": round(lat_max, 2),
            "latency_steps_20hz": measured_lat_steps,
            "max_optical_slip_mm": round(max_slip, 4),
            "max_tracking_error_mm": round(max_track, 3),
            "vacuum_leak_down": leak.as_dict(),
        },
        "dr_overrides": dr_overrides,
    }


def render_commissioning_markdown(result: Mapping[str, Any]) -> str:
    """Render a human-readable Markdown commissioning summary report."""
    s = result["summary"]
    vac = s["vacuum_leak_down"]
    dr = result["dr_overrides"]["dr_ranges"]
    verdict = "PASS" if result["passed"] else "FAIL — ACTION REQUIRED"
    z6_ok = result["checks"]["flange_z6_within_urdf_tol"] and result["checks"]["flange_z6_rms_ok"]
    lat_ok = result["checks"]["latency_within_2_steps"]
    ramp_ok = result["checks"]["speed_ramps_all_passed"]
    trk_ok = s["max_tracking_error_mm"] <= TRACKING_BUDGET_MM
    vac_ok = result["checks"]["vacuum_initial_ok"]
    lines = [
        "# Sim-to-Real Commissioning Report (`reBot B601-DM` + `ARM-WEE`)",
        "",
        f"**Verdict:** **{verdict}**",
        "",
        "## Measured Hardware Summary",
        "",
        "| Parameter | Measured | Requirement / Nominal | Status |",
        "|---|---:|---|---|",
        (
            f"| `FLANGE_Z6` | `{s['flange_z6_mm']:.3f} mm` (`{s['flange_z6_delta_mm']:+.3f} mm`, "
            f"RMS `{s['flange_z6_rms_mm']:.3f} mm`) | `53.000 ± 0.500 mm`, RMS `<= 0.25 mm` | "
            f"{'PASS' if z6_ok else 'FAIL'} |"
        ),
        f"| Max joint backlash | `{s['max_backlash_deg']:.4f} deg` | feeds `q_noise_deg` DR | INFO |",
        (
            f"| Max control latency | `{s['latency_max_ms']:.1f} ms` (`{s['latency_steps_20hz']}` ticks @ 20 Hz) "
            f"| `<= 100 ms` (2 ticks) | {'PASS' if lat_ok else 'FAIL'} |"
        ),
        (
            f"| Speed ramps (10/25/50/100%) optical slip | `{s['max_optical_slip_mm']:.3f} mm` "
            f"| `<= 0.25 mm` (ICD-03 `0.50 mm`) | {'PASS' if ramp_ok else 'FAIL'} |"
        ),
        (
            f"| Speed ramps peak tracking error | `{s['max_tracking_error_mm']:.2f} mm` "
            f"| `<= 2.40 mm` | {'PASS' if trk_ok else 'FAIL'} |"
        ),
        (
            f"| Vacuum initial / `tau_leak` | `{vac['p0_kpa']:.1f} kPa` / `tau = {vac['tau_leak_s']:.2f} s` "
            f"(`R² = {vac['r_squared']:.3f}`) | `<= -50.0 kPa` (ARM-WEE-R03) | {'PASS' if vac_ok else 'FAIL'} |"
        ),
        (
            f"| Seal hold time (to `-50 / -20 / -5 kPa`) | `{vac['hold_time_to_50kpa_s']:.2f} / "
            f"{vac['hold_time_to_20kpa_s']:.2f} / {vac['hold_time_to_release_s']:.2f} s` "
            "| feeds paddle-vacuum robustness | INFO |"
        ),
        "",
        "## Calibrated `mcore-rl` DR Overrides",
        "",
        "```yaml",
        yaml.safe_dump(dr, sort_keys=True).strip(),
        "```",
    ]
    if result["findings"]:
        lines += ["", "## Findings", ""]
        lines += [f"- {f}" for f in result["findings"]]
    return "\n".join(lines) + "\n"


def write_commissioning_outputs(
    measurements_path: Path,
    *,
    out_dr: Path | None = None,
    out_report: Path | None = None,
    repo_root: Path | None = None,
) -> dict[str, Any]:
    """Load measurements JSON/YAML, run analysis, and optionally write DR YAML + Markdown report."""
    raw_text = Path(measurements_path).read_text(encoding="utf-8")
    data = yaml.safe_load(raw_text) if measurements_path.suffix.lower() in (".yaml", ".yml") else json.loads(raw_text)
    result = analyze_commissioning(data, repo_root=repo_root)
    if out_dr is not None:
        out_dr.parent.mkdir(parents=True, exist_ok=True)
        out_dr.write_text(yaml.safe_dump(result["dr_overrides"], sort_keys=False), encoding="utf-8")
    if out_report is not None:
        out_report.parent.mkdir(parents=True, exist_ok=True)
        out_report.write_text(render_commissioning_markdown(result), encoding="utf-8")
    return result
