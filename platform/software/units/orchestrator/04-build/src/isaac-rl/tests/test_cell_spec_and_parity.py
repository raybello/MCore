"""GPU-free CI unit tests for Phase 1 CAD-to-USD spec, kinematics reference, and parity artifacts.

Plane: [MCORE-263](https://plane.raybello.com/voltpak/browse/MCORE-263/) (SW-ORC)
"""

from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np
import pytest

from mcore_isaac_rl import (
    DECK_TOP_Z_M,
    EFFORT_LIMITS_NM,
    FK_MAX_ORI_ERR_DEG,
    FK_MAX_POS_ERR_MM,
    FLANGE_Z6_M,
    LINK_NAMES,
    MOUNT_DECK_POS_M,
    PRS_TOOLS,
    Q_HI_RAD,
    Q_LO_RAD,
    REQUIRED_ARTICULATIONS,
    REQUIRED_USD_ASSETS,
    URDF_JOINTS,
    WAFER_100MM,
    WEE_PADS_FP_M,
    ArticulationSpec,
    FkParitySummary,
    UsdBuildManifestSummary,
    articulation_transform_m,
    axis_angle_to_rot,
    compute_transits_geometry_hash,
    find_repo_root,
    fk_frames_deck,
    flange_to_fp_m,
    fork_fm_to_flange_m,
    fp_from_fm_m,
    frame_matrix_mm,
    load_cell_spec,
    load_fk_parity_report,
    load_usd_manifest,
    make_transform,
    mount_transform_deck,
    pose_error_mm_deg,
    quat_wxyz_to_rot,
    resolve_material,
    rot_to_quat_wxyz,
    rpy_to_rot,
    sample_valid_joint_configs,
    transform_mm,
    validate_fk_parity_report,
    validate_usd_manifest,
)

PACKAGE_ROOT = Path(__file__).resolve().parent.parent


def test_cell_spec_loads_all_30_hardware_units_and_4_articulations() -> None:
    spec = load_cell_spec()
    assert len(spec.units) == 30
    assert all(u.source_kind != "envelope" for u in spec.units)
    assert abs(spec.deck_top_z_m - DECK_TOP_Z_M) < 1e-9

    # All 4 articulated mechanisms from twin.yaml
    art_keys = [a.key for a in spec.articulations]
    assert set(art_keys) == set(REQUIRED_ARTICULATIONS)

    # Enclosure walls match twin.yaml verbatim
    assert spec.walls.x_bounds_m == pytest.approx((0.030, 0.970))
    assert spec.walls.y_bounds_m == pytest.approx((0.030, 0.820))
    assert spec.walls.deck_z_deck_m == 0.0
    assert spec.walls.roof_z_deck_m == pytest.approx((980.0 - 186.18) * 1e-3)

    # Transits geometry hash matches committed transits.json verbatim (CRLF-safe)
    transits_json = (
        spec.repo_root
        / "platform"
        / "software"
        / "units"
        / "orchestrator"
        / "02-design"
        / "orc"
        / "mcore_orc"
        / "twin"
        / "data"
        / "transits.json"
    )
    expected_hash16 = json.loads(transits_json.read_text(encoding="utf-8"))["geometry"]
    sha256_full, sha16 = compute_transits_geometry_hash(spec.repo_root)
    assert len(sha256_full) == 64
    assert sha16 == expected_hash16
    assert spec.transits_geometry_hash16 == expected_hash16


def test_transform_frame_material_and_articulation_math() -> None:
    # Nested frame resolution + cycle guard
    frames = {
        "A": {"position": [100, 0, 0], "rotation": [0, 0, 90]},
        "B": {"frame": "A", "position": [0, 50, 10], "rotation": [0, 0, 0]},
    }
    M_b = frame_matrix_mm("B", frames)
    assert M_b[:3, 3] == pytest.approx([50.0, 0.0, 10.0])
    assert frame_matrix_mm(None, frames) == pytest.approx(np.eye(4))
    with pytest.raises(KeyError):
        frame_matrix_mm("UNKNOWN", frames)

    # Transform convention: X -> Y -> Z fixed-axis
    M_t = transform_mm((10.0, 20.0, 30.0), (0.0, 0.0, 90.0))
    assert M_t[:3, 3] == pytest.approx([10.0, 20.0, 30.0])
    assert M_t[:3, :3] @ np.array([1.0, 0.0, 0.0]) == pytest.approx([0.0, 1.0, 0.0])

    # Materials lookup (specific pattern, inline dict, envelope, default)
    spec = load_cell_spec()
    m_wafer = resolve_material(spec.materials_raw, "PRS-CHK", "WAFER_100mm")
    assert m_wafer.colour_hex == "#D4AF37"
    assert m_wafer.metallic == pytest.approx(1.0)
    m_peek = resolve_material(spec.materials_raw, "ARM-WEE", "WEE-P01 vacuum pad")
    assert m_peek.colour_hex == "#2B2B2B"
    m_env = resolve_material(spec.materials_raw, "PRS-MFR", "PRS-MFR envelope")
    assert m_env.opacity < 0.5
    m_def = resolve_material(spec.materials_raw, "UNKNOWN-UNIT", "foo")
    assert m_def.name == "unspecified"

    # Articulation transforms
    art_by_key = {a.key: a for a in spec.articulations}
    M_cts = articulation_transform_m(art_by_key["CTS-SPN.lid"], 1.0)
    assert M_cts[:3, 3] == pytest.approx([0.0, 0.0, 0.055])
    M_wet = articulation_transform_m(art_by_key["WET-BNC.lid"], 1.0)
    assert M_wet[:3, 3] == pytest.approx([0.0, 0.0, 0.065])
    M_sh = articulation_transform_m(art_by_key["WET-EXH.shutter"], 1.0)
    assert M_sh[:3, 3] == pytest.approx([0.0, 0.0, 0.090])

    piv = (0.940, 0.458, 0.1569)
    M_cur = articulation_transform_m(art_by_key["CUR-HOT.lid"], 1.0, pivot_deck_m=piv)
    # Pivot stays fixed under rotation; a point at -0.10 m in X lifts upward (+Z)
    p_piv_after = M_cur[:3, :3] @ np.array(piv) + M_cur[:3, 3]
    assert p_piv_after == pytest.approx(piv, abs=1e-9)
    p_lid = np.array([piv[0] - 0.10, piv[1], piv[2]])
    p_lid_after = M_cur[:3, :3] @ p_lid + M_cur[:3, 3]
    assert p_lid_after[2] > piv[2] + 0.099

    with pytest.raises(ValueError, match="pivot_deck_m"):
        articulation_transform_m(art_by_key["CUR-HOT.lid"], 1.0)
    with pytest.raises(ValueError, match="Unsupported"):
        articulation_transform_m(ArticulationSpec("bad", "X", "planar", ("*",)), 1.0)


def test_kinematics_ref_wafer_fork_and_prs_tools_specs() -> None:
    assert len(URDF_JOINTS) == 6
    assert len(LINK_NAMES) == 7
    assert EFFORT_LIMITS_NM == (27.0, 27.0, 27.0, 7.0, 7.0, 7.0)
    assert FLANGE_Z6_M == pytest.approx(0.053)
    assert MOUNT_DECK_POS_M == pytest.approx((0.480, 0.400, 0.20635))
    assert len(WEE_PADS_FP_M) == 3

    # Exact thin-disk wafer inertia: Ixx=Iyy=(1/4)mR^2, Izz=(1/2)mR^2
    assert WAFER_100MM.diameter_m == pytest.approx(0.100)
    assert WAFER_100MM.thickness_m == pytest.approx(0.000525)
    assert WAFER_100MM.mass_kg == pytest.approx(0.0096)
    expected_ixx = 0.25 * WAFER_100MM.mass_kg * (WAFER_100MM.radius_m**2)
    expected_izz = 0.50 * WAFER_100MM.mass_kg * (WAFER_100MM.radius_m**2)
    assert WAFER_100MM.inertia_diag_kg_m2 == pytest.approx((expected_ixx, expected_ixx, expected_izz), rel=1e-9)

    # All 4 PRS tools present with positive physical masses
    assert [t.unit_id for t in PRS_TOOLS] == ["PRS-T1S", "PRS-T2P", "PRS-T3D", "PRS-T4N"]
    assert all(0.05 < t.mass_kg < 0.25 for t in PRS_TOOLS)

    # Quaternion round-trip across all 4 trace branches
    for rpy in ((0.0, 0.0, 0.0), (math.pi, 0.0, 0.0), (0.0, math.pi, 0.0), (0.0, 0.0, math.pi), (0.7, -1.1, 2.3)):
        R = rpy_to_rot(*rpy)
        q = rot_to_quat_wxyz(R)
        R2 = quat_wxyz_to_rot(q)
        assert R2 == pytest.approx(R, abs=1e-12)

    # FK & fork frame consistency against arm_model.py geometry
    T_fl_fp = flange_to_fp_m()
    assert T_fl_fp[:3, 3] == pytest.approx([0.021650635, -0.085, 0.1575], abs=1e-6)
    assert fork_fm_to_flange_m().shape == (4, 4)
    assert fp_from_fm_m().shape == (4, 4)
    assert mount_transform_deck()[:3, 3] == pytest.approx(MOUNT_DECK_POS_M)

    qs = sample_valid_joint_configs(10, seed=263)
    assert qs.shape == (10, 6)
    assert np.all(qs >= Q_LO_RAD) and np.all(qs <= Q_HI_RAD)
    fr = fk_frames_deck(qs[0])
    assert set(fr.keys()) == {*LINK_NAMES, "flange", "wee_pad_center"}
    pe, oe = pose_error_mm_deg(fr["wee_pad_center"], fr["wee_pad_center"])
    assert pe == pytest.approx(0.0, abs=1e-12)
    assert oe == pytest.approx(0.0, abs=1e-12)

    T_shift = make_transform(axis_angle_to_rot((0, 0, 1), math.radians(1.5)), (0.002, 0.0, 0.0))
    pe2, oe2 = pose_error_mm_deg(np.eye(4), T_shift)
    assert pe2 == pytest.approx(2.0, abs=1e-9)
    assert oe2 == pytest.approx(1.5, abs=1e-9)

    with pytest.raises(ValueError, match="Expected 6"):
        fk_frames_deck([0.0, 0.0])


def test_committed_phase1_manifest_and_fk_parity_reports_pass_all_gates() -> None:
    spec = load_cell_spec()

    manifest = load_usd_manifest()
    msum = validate_usd_manifest(manifest)
    assert msum.plane_item == "MCORE-263"
    assert msum.total_units == 30
    assert msum.cad_units == 30
    assert msum.transits_geometry_hash16 == spec.transits_geometry_hash16
    assert set(REQUIRED_USD_ASSETS).issubset(set(msum.assets))
    assert set(REQUIRED_ARTICULATIONS).issubset(set(msum.articulations))

    parity = load_fk_parity_report()
    psum = validate_fk_parity_report(parity)
    assert psum.num_poses >= 100
    assert psum.passed_poses == psum.num_poses
    assert psum.max_pos_err_mm <= FK_MAX_POS_ERR_MM
    assert psum.max_ori_err_deg <= FK_MAX_ORI_ERR_DEG
    assert psum.mechanisms_checked == 4
    assert psum.mechanisms_passed == 4
    assert parity["transits_geometry_hash16"] == spec.transits_geometry_hash16

    # Negative guards
    bad_manifest = {**manifest, "units_summary": {**manifest["units_summary"], "cad_units": 29}}
    assert UsdBuildManifestSummary.from_dict(bad_manifest).meets_phase1_criteria() is False
    with pytest.raises(ValueError, match="USD manifest failed"):
        validate_usd_manifest(bad_manifest)

    bad_parity = {**parity, "fk_parity": {**parity["fk_parity"], "max_pos_err_mm": 0.25}}
    assert FkParitySummary.from_dict(bad_parity).meets_phase1_criteria() is False
    with pytest.raises(ValueError, match="FK parity report failed"):
        validate_fk_parity_report(bad_parity)


def test_phase1_repo_hygiene_and_adr_0025_roadmap_sync() -> None:
    root = find_repo_root()
    # Ensure no heavy USD binaries exist inside tracked repo tree (except gitignored outputs/)
    for ext in ("*.usd", "*.usda", "*.usdc", "*.usdz"):
        hits = [p for p in PACKAGE_ROOT.rglob(ext) if "outputs" not in p.parts]
        assert hits == [], f"Unexpected USD binary outside gitignored outputs/: {hits}"

    # Verify all 3 Phase 1 rendered PNGs exist and are lightweight (< 500 KB)
    img_dir = PACKAGE_ROOT / "img"
    for fname in ("p1_cell_iso_closed.png", "p1_cell_iso_open_lids.png", "p1_arm_wee_closeup.png"):
        p = img_dir / fname
        assert p.exists(), f"Missing rendered Phase 1 image: {p}"
        assert 10_000 < p.stat().st_size < 500_000, f"Unexpected image size for {fname}: {p.stat().st_size} bytes"

    # Verify ADR-0025 roadmap table matches authoritative Plane IDs verbatim
    adr = (root / "00-program" / "decisions" / "ADR-0025-isaac-sim-rl-arm-motion.md").read_text(encoding="utf-8")
    for expected in (
        "MCORE-262",
        "MCORE-263",
        "MCORE-264",
        "MCORE-270",
        "MCORE-265",
        "MCORE-266",
        "MCORE-267",
        "MCORE-268",
        "MCORE-269",
    ):
        assert expected in adr
    assert "Phase 2b" in adr and "P2b Realtime RTX camera simulation" in adr
