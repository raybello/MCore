"""GPU-free tests for the station mechanism model and the dynamic stroke evaluator (MCORE-270 Step 0)."""

from __future__ import annotations

import math

import pytest

from mcore_isaac_rl.cell_spec import load_cell_spec
from mcore_isaac_rl.mechanism_spec import (
    DESIGNED_FITS,
    HOLD_SATURATION_M,
    HOLD_TOL_MM,
    PENETRATION_REPORT_MM,
    MechanismDrive,
    designed_fit_refs,
    evaluate_stroke,
    load_mechanism_drives,
    stroke_profile,
    text_value,
)


@pytest.fixture(scope="module")
def drives() -> dict[str, MechanismDrive]:
    return load_mechanism_drives()


def test_every_articulation_has_a_drive_and_fit_list(drives):
    keys = {a.key for a in load_cell_spec().articulations}
    assert keys == set(drives) == set(DESIGNED_FITS)


def test_masses_and_forces_are_read_from_their_sources(drives):
    # Values as printed in the owning units' calcs outputs (a change there flows through; this pins the parse).
    assert drives["CTS-SPN.lid"].mass_kg == pytest.approx(0.167)
    assert drives["WET-BNC.lid"].mass_kg == pytest.approx(7.2 / 9.81)
    assert drives["WET-BNC.lid"].actuator_max == pytest.approx(21.0)
    assert drives["CUR-HOT.lid"].mass_kg == pytest.approx(0.164)
    assert drives["CUR-HOT.lid"].lever_m == pytest.approx(0.160)
    assert drives["WET-EXH.shutter"].mass_kg == pytest.approx(0.149)
    for d in drives.values():
        assert ".txt:" in d.mass_source or ".md:" in d.mass_source
        assert d.actuator_max > d.gravity_load(), f"{d.key}: actuator cannot hold its own weight"
    assert "UNVERIFIED" in drives["CUR-HOT.lid"].actuator_source


def test_predicted_sag_is_inside_hold_tolerance(drives):
    for d in drives.values():
        assert 0.0 < d.predicted_sag() * 1e3 < HOLD_TOL_MM
        assert d.damping > 0.0
    # Phase 1 drive (1000 N/m on the 7.2 N WET-BNC lid) sagged 7.2 mm, far outside the tolerance.
    assert 7.2 / 1000.0 * 1e3 > HOLD_TOL_MM


def test_rotary_saturation_is_scaled_to_the_lid_tip(drives):
    cur = drives["CUR-HOT.lid"]
    assert cur.saturation == pytest.approx(HOLD_SATURATION_M / cur.lever_m)
    assert cur.inertia == pytest.approx(cur.mass_kg * cur.lever_m**2 / 3.0)
    lin = drives["WET-BNC.lid"]
    assert lin.saturation == HOLD_SATURATION_M and lin.inertia == lin.mass_kg
    d = cur.as_dict()
    assert d["actuator_unit"] == "N m" and d["speed_unit"] == "rad/s"


def test_designed_fit_sources_resolve():
    refs = designed_fit_refs()
    assert refs["CUR-HOT.lid"][0]["part"] == "M07 hinge bracket*"
    assert all(":" in r["source"] for rs in refs.values() for r in rs)
    # The CUR-HOT hinge pin must never be filtered: a pin contact is exactly the Phase 1 defect.
    assert not any("pin" in pat.lower() for pat, _r, _n in DESIGNED_FITS["CUR-HOT.lid"])


def test_text_value_missing_raises(tmp_path):
    (tmp_path / "a.txt").write_text("no number here\n", encoding="utf-8")
    with pytest.raises(KeyError):
        text_value("a.txt", r"mass ([\d.]+) g", tmp_path)


def _trace(drive: MechanismDrive, full: float, lag: float = 0.0, sag: float = 0.0):
    prof = stroke_profile(drive, full, 1.0 / 480.0)
    phases = [p for p, _ in prof]
    targets = [t for _, t in prof]
    pos = [t - lag if ph.endswith("_ramp") else t - (sag if ph == "open_hold" else 0.0) for ph, t in prof]
    return phases, targets, pos


def test_stroke_profile_shape(drives):
    d = drives["WET-BNC.lid"]
    prof = stroke_profile(d, 0.065, 1.0 / 480.0)
    phases = [p for p, _ in prof]
    assert phases[0] == "settle" and phases[-1] == "close_hold"
    assert max(t for _, t in prof) == pytest.approx(0.065)
    n_ramp = phases.count("open_ramp")
    assert n_ramp == math.ceil(0.065 / d.stroke_speed * 480.0)


def test_evaluate_passes_clean_stroke(drives):
    d = drives["WET-BNC.lid"]
    phases, targets, pos = _trace(d, 0.065, lag=0.0002)
    r = evaluate_stroke(d, 0.065, phases, targets, pos, -0.000001, "bowl", 96)
    assert r.passed, r.checks()
    assert r.max_track_err_mm == pytest.approx(0.2)
    assert r.as_dict()["passed"] is True


def test_evaluate_fails_sag_penetration_and_divergence(drives):
    d = drives["WET-BNC.lid"]
    phases, targets, pos = _trace(d, 0.065, sag=0.0034)
    r = evaluate_stroke(d, 0.065, phases, targets, pos, 0.0, "", 96)
    assert not r.checks()["hold_open"] and r.hold_err_open_mm == pytest.approx(3.4)
    assert not r.checks()["full_stroke"]
    phases, targets, pos = _trace(d, 0.065)
    r = evaluate_stroke(d, 0.065, phases, targets, pos, -0.0039, "C03W lock pin", 96)
    assert r.max_penetration_mm == pytest.approx(3.9) and not r.checks()["no_interpenetration"]
    assert r.max_penetration_mm > PENETRATION_REPORT_MM
    cur = drives["CUR-HOT.lid"]
    full = math.radians(85.0)
    phases, targets, pos = _trace(cur, full)
    pos[600] = -2.7e5  # Phase 1 CUR-HOT divergence
    r = evaluate_stroke(cur, full, phases, targets, pos, 0.0, "", 96)
    assert not r.finite and not r.passed
