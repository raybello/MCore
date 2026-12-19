"""CI-safe tests: P2 input numbers come from their source files, hand-off seats, thick-hull clearances.

Plane: [MCORE-264](https://plane.raybello.com/voltpak/browse/MCORE-264/) (SW-ORC Phase 2)
"""

from __future__ import annotations

import math
from pathlib import Path

import pytest

from mcore_isaac_rl import actuator_spec, physics_spec, wafer_physics
from mcore_isaac_rl.handoff_seats import load_handoff_seats
from mcore_isaac_rl.kinematics_ref import WAFER_100MM
from mcore_isaac_rl.sources import (
    SW_ORC_ARM_REL,
    WEE_PARAMS_REL,
    find_repo_root,
    p2_source_table,
    pad_friction_mu,
    repo_constant,
    stadium_area_mm2,
    sw_orc_joint_speed_rad_s,
    text_line_ref,
    thin_disk_inertia_kg_m2,
    wafer_hull_clearances,
    wafer_mass_kg,
    wee_pad_vacuum_areas_m2,
)


def test_repo_constants_resolve_with_line_refs() -> None:
    root = find_repo_root()
    assert (root / "00-program").is_dir()
    mass = wafer_mass_kg()
    assert mass.value == pytest.approx(0.0096)
    assert mass.path == WEE_PARAMS_REL and mass.line > 0
    assert mass.ref.endswith(f":{mass.line}")
    line_text = (root / mass.path).read_text(encoding="utf-8").splitlines()[mass.line - 1]
    assert line_text.startswith("WAFER_MASS_G")
    assert pad_friction_mu().value == (0.20, 0.25, 0.35)
    assert sw_orc_joint_speed_rad_s().value == pytest.approx(math.radians(60.0))
    assert repo_constant(SW_ORC_ARM_REL, "SPEED_MM_S").value["final"] == pytest.approx(5.0)
    # tuple-assignment targets (PAD_L, PAD_W = ...) resolve too
    assert repo_constant(WEE_PARAMS_REL, "PAD_W").value == pytest.approx(2.2)
    with pytest.raises(KeyError):
        repo_constant(WEE_PARAMS_REL, "NOT_A_CONSTANT")
    with pytest.raises(KeyError):
        text_line_ref(WEE_PARAMS_REL, "this text is not in the file")
    with pytest.raises(FileNotFoundError):
        find_repo_root(Path("/"))


def test_wafer_spec_uses_source_mass_and_thin_disk_inertia() -> None:
    assert WAFER_100MM.mass_kg == pytest.approx(0.0096)
    assert WAFER_100MM.inertia_diag_kg_m2 == pytest.approx(thin_disk_inertia_kg_m2(0.0096, 0.050))
    assert WAFER_100MM.inertia_diag_kg_m2[2] == pytest.approx(2.0 * WAFER_100MM.inertia_diag_kg_m2[0])


def test_vacuum_numbers_match_wee_calcs() -> None:
    areas = wee_pad_vacuum_areas_m2()
    assert areas["slot_m2"] * 1e6 == pytest.approx(4.663, abs=1e-3)       # wee_calcs_output.txt:32
    assert areas["land_m2"] * 1e6 == pytest.approx(16.56, abs=1e-2)       # wee_calcs_output.txt:33
    assert areas["effective_m2"] * 1e6 == pytest.approx(10.61, abs=1e-2)  # wee_calcs_output.txt:34
    assert stadium_area_mm2(6.0, 0.8) == pytest.approx(4.663, abs=1e-3)
    assert wafer_physics.VACUUM_HOLD_FORCE_N == pytest.approx(1.59, abs=0.005)
    lo, hi = wafer_physics.VACUUM_HOLD_FORCE_RANGE_N
    assert lo == pytest.approx(0.70, abs=0.005) and hi == pytest.approx(2.07, abs=0.005)


def test_friction_sweep_and_dynamic_ratio_from_source() -> None:
    assert physics_spec.PEEK_STATIC_FRICTION_SWEEP == (0.20, 0.25, 0.35)
    assert physics_spec.PEEK_STATIC_FRICTION_NOMINAL == pytest.approx(0.25)
    assert physics_spec.PEEK_DYNAMIC_FRICTION_RATIO == pytest.approx(1.0)
    lo, hi = physics_spec.PEEK_DYNAMIC_FRICTION_RATIO_RANGE
    assert 0.0 < lo < hi <= 1.0
    assert physics_spec.WAFER_COLLISION_THICKNESS_M > physics_spec.WAFER_MIN_COOKABLE_HULL_M


def test_actuator_caps_shared_with_sw_orc() -> None:
    assert actuator_spec.OPERATIONAL_VELOCITY_LIMITS_RAD_S == (pytest.approx(math.radians(60.0)),) * 6
    assert actuator_spec.SW_ORC_JOINT_SPEED_SOURCE.startswith(SW_ORC_ARM_REL)
    assert actuator_spec.TCP_SPEED_CAP_WAFER_M_S == pytest.approx(0.250)
    assert actuator_spec.TCP_SPEED_CAP_CORRIDOR_M_S == pytest.approx(0.020)
    assert actuator_spec.TCP_SPEED_CAP_FINAL_M_S == pytest.approx(0.005)
    for name in actuator_spec.UNVERIFIED_ACTUATOR_PARAMS:
        assert hasattr(actuator_spec.DEFAULT_ACTUATOR_SPEC, name)
    for lo, hi in actuator_spec.ACTUATOR_DR_SCALE_RANGES.values():
        assert 0.0 < lo < 1.0 < hi


def test_handoff_seats_cover_every_wafer_station() -> None:
    seats = load_handoff_seats()
    stations = {s.station for s in seats}
    assert stations == {"WIO-CAS", "WIO-PAL", "CTS-SPN", "WET-BNC", "CUR-HOT", "PRS-CHK"}
    assert len(stations) >= physics_spec.TEST_C_MIN_CHUCKS
    cas = [s for s in seats if s.station == "WIO-CAS"]
    assert [s.slot for s in cas] == [1, 2, 3, 4, 5]
    assert [round(s.z_s_m * 1e3, 3) for s in cas] == [180.0, 190.0, 200.0, 210.0, 220.0]
    assert all(s.approach_mm == pytest.approx(2.0) for s in cas)
    prs = next(s for s in seats if s.station == "PRS-CHK")
    # 289.18 (PRS frame) + 227.4 (PRS-CHK) + 12.075 (chuck Z_s) - 186.18 (deck top)
    assert prs.z_s_m * 1e3 == pytest.approx(342.475, abs=1e-6)
    assert "design.md" in prs.source
    pal = next(s for s in seats if s.station == "WIO-PAL")
    assert pal.xy_m == pytest.approx((0.255, 0.120)) and pal.label == "WIO-PAL"
    assert cas[0].label == "WIO-CAS slot 1"


def test_thick_hull_clearances_in_cassette_stack() -> None:
    real = wafer_hull_clearances(0.550)
    assert real["lifted_wafer_to_shelf_above"]["real_mm"] == pytest.approx(4.95)   # cas_calcs B
    assert real["paddle_entry_to_wafer_below"]["real_mm"] == pytest.approx(3.45)   # cas_calcs B
    assert real["lifted_wafer_to_shelf_above"]["real_with_tol_mm"] == pytest.approx(3.67)
    assert real["paddle_entry_to_wafer_below"]["real_with_tol_mm"] == pytest.approx(2.17)
    hull = wafer_hull_clearances(1.0)
    assert hull["lifted_wafer_to_shelf_above"]["hull_mm"] == pytest.approx(4.50)
    assert hull["paddle_entry_to_wafer_below"]["hull_mm"] == pytest.approx(3.00)
    assert hull["all_positive_with_tol"] is True
    assert wafer_hull_clearances(2.0)["paddle_entry_to_wafer_below"]["hull_with_tol_mm"] == pytest.approx(0.72)
    assert wafer_hull_clearances(4.0)["all_positive_with_tol"] is False


def test_source_table_has_every_input_and_no_blank_sources() -> None:
    rows = p2_source_table()
    assert len(rows) >= 20
    for row in rows:
        assert row["quantity"] and row["source"]
    joined = " ".join(r["quantity"] for r in rows)
    for needle in ("effort", "Joint velocity", "TCP speed", "Vacuum", "A_eff", "seal-gap", "V6", "S5", "mu_s",
                   "Wafer mass", "Hand-off"):
        assert needle in joined
    no_source = [r["quantity"] for r in rows if r["source"].startswith("NO SOURCE")]
    assert any("seal-gap" in q for q in no_source)
    assert any("collapse" in q for q in no_source)
