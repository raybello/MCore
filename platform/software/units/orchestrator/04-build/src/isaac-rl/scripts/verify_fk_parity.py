#!/usr/bin/env python3
"""100-Pose FK & Articulated Mechanism Parity Verification in Isaac Sim 5.1 (MCORE-263).

Plane: [MCORE-263](https://plane.raybello.com/voltpak/browse/MCORE-263/) (SW-ORC)

Loads ``outputs/usd/mcore_cell.usd`` in headless Isaac Sim 5.1 (PhysX 5) and verifies:
1. 100 random valid 6-DOF joint configurations of ``/World/Arm`` against BOTH
   ``stations/arm-station/units/arm-integration/02-design/calcs/arm_model.py`` and
   ``mcore_isaac_rl.kinematics_ref`` for every link (``base_link..link6``),
   wrist ``flange`` (``FLANGE_Z6 = 0.053 m``), and ``ARM-WEE`` ``pad_center``:
   - Requires 100/100 PASS with max position error <= 0.10 mm and max orientation error <= 0.05 deg.
2. All 4 articulated station mechanisms (``CTS-SPN.lid``, ``WET-BNC.lid``,
   ``CUR-HOT.lid``, ``WET-EXH.shutter``) stroking cleanly 0.0 -> 0.5 -> 1.0 against
   ``twin.yaml`` / ``mcore_orc.twin.validator.Twin.articulation_matrix``.

Writes ``benchmarks/p1_fk_parity.json`` and ``benchmarks/p1_fk_parity.md``.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import math
import os
import sys
import time
from pathlib import Path
from typing import Any

import numpy as np

SCRIPT_DIR = Path(__file__).resolve().parent
PACKAGE_ROOT = SCRIPT_DIR.parent
if str(PACKAGE_ROOT) not in sys.path:
    sys.path.insert(0, str(PACKAGE_ROOT))

from mcore_isaac_rl.cell_spec import articulation_transform_m, load_cell_spec  # noqa: E402
from mcore_isaac_rl.kinematics_ref import (  # noqa: E402
    FLANGE_Z6_M,
    LINK_NAMES,
    fk_frames_deck,
    fm_from_fp_m,
    make_transform,
    pose_error_mm_deg,
    quat_wxyz_to_rot,
    sample_valid_joint_configs,
)
from mcore_isaac_rl.parity import FK_MAX_ORI_ERR_DEG, FK_MAX_POS_ERR_MM  # noqa: E402


def _pose_to_mat(pos_xyz: np.ndarray, quat_wxyz: np.ndarray) -> np.ndarray:
    return make_transform(quat_wxyz_to_rot(quat_wxyz), pos_xyz)


def _link_transform_xyzw_to_mat(row7: np.ndarray) -> np.ndarray:
    """Convert PhysX tensor link transform [x, y, z, qx, qy, qz, qw] to 4x4 matrix."""
    pos = np.asarray(row7[:3], dtype=float)
    qx, qy, qz, qw = (float(v) for v in row7[3:7])
    return _pose_to_mat(pos, np.array([qw, qx, qy, qz], dtype=float))


def _format_markdown(report: dict[str, Any]) -> str:
    fk = report["fk_parity"]
    mech = report["mechanisms_parity"]
    lines = [
        "# Phase 1 · 100-Pose FK & Articulated Mechanism Parity Report",
        "",
        "- **Plane:** [MCORE-263](https://plane.raybello.com/voltpak/browse/MCORE-263/) (SW-ORC)",
        f"- **Timestamp (UTC):** `{report['timestamp_utc']}`",
        f"- **Git SHA:** `{report['mcore_git_sha']}`",
        (
            f"- **Transits Geometry Hash:** `{report['transits_geometry_hash16']}` "
            f"(`{report['transits_geometry_sha256']}`)"
        ),
        f"- **Overall Result:** **{'PASS' if report['passed'] else 'FAIL'}**",
        "",
        "## 1. 100-Pose reBot B601-DM + ARM-WEE Forward Kinematics Parity",
        "",
        f"Compared **100 random valid joint configurations** (seed `{fk['seed']}`, within soft limits) in "
        f"Isaac Sim 5.1 PhysX 5 against `arm_model.py` and `mcore_isaac_rl.kinematics_ref`.",
        "",
        f"- **Pass Rate:** **{fk['passed_poses']}/{fk['num_poses']}**",
        f"- **Max Position Error:** **`{fk['max_pos_err_mm']:.6f} mm`** (limit `<= {FK_MAX_POS_ERR_MM:.2f} mm`)",
        f"- **Max Orientation Error:** **`{fk['max_ori_err_deg']:.6f} deg`** (limit `<= {FK_MAX_ORI_ERR_DEG:.2f} deg`)",
        f"- **Direct `arm_model.py` Cross-Check Max Diff:** **`{fk['arm_model_cross_check_max_pos_mm']:.6f} mm`**",
        "",
        "| Body / Frame | Max Pos Err (mm) | Mean Pos Err (mm) | Max Ori Err (deg) | Mean Ori Err (deg) | Status |",
        "|---|---:|---:|---:|---:|---|",
    ]
    for name, stats in fk["per_frame"].items():
        ok_row = stats["max_pos_err_mm"] <= FK_MAX_POS_ERR_MM and stats["max_ori_err_deg"] <= FK_MAX_ORI_ERR_DEG
        st = "PASS" if ok_row else "FAIL"
        lines.append(
            f"| `{name}` | `{stats['max_pos_err_mm']:.6f}` | `{stats['mean_pos_err_mm']:.6f}` | "
            f"`{stats['max_ori_err_deg']:.6f}` | `{stats['mean_ori_err_deg']:.6f}` | **{st}** |"
        )

    lines += [
        "",
        "## 2. Articulated Station Mechanisms (`twin.yaml` 0.0 -> 0.5 -> 1.0 Parity)",
        "",
        f"- **Mechanisms Passed:** **{mech['passed']}/{mech['checked']}**",
        f"- **Max Position Error:** **`{mech['max_pos_err_mm']:.6f} mm`**",
        f"- **Max Orientation Error:** **`{mech['max_ori_err_deg']:.6f} deg`**",
        "",
        "| Mechanism | Type | Target Stroke | Max Pos Err (mm) | Max Ori Err (deg) | Status |",
        "|---|---|---|---:|---:|---|",
    ]
    for key, m in mech["details"].items():
        lines.append(
            f"| `{key}` | {m['type']} | {m['target_stroke']} | `{m['max_pos_err_mm']:.6f}` | "
            f"`{m['max_ori_err_deg']:.6f}` | **{'PASS' if m['passed'] else 'FAIL'}** |"
        )

    lines.append("")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    os.environ.setdefault("CUDA_VISIBLE_DEVICES", "0")
    os.environ.setdefault("OMNI_KIT_ACCEPT_EULA", "YES")

    parser = argparse.ArgumentParser(description="Verify 100-pose FK & articulated mechanism parity in Isaac Sim.")
    parser.add_argument(
        "--usd",
        type=Path,
        default=PACKAGE_ROOT / "outputs" / "usd" / "mcore_cell.usd",
        help="Path to mcore_cell.usd",
    )
    parser.add_argument(
        "--manifest",
        type=Path,
        default=PACKAGE_ROOT / "benchmarks" / "p1_usd_manifest.json",
        help="Path to p1_usd_manifest.json",
    )
    parser.add_argument("--num-poses", type=int, default=100, help="Number of random valid joint poses to verify")
    parser.add_argument("--seed", type=int, default=263, help="Random seed for joint sampling")
    parser.add_argument(
        "--out-json",
        type=Path,
        default=PACKAGE_ROOT / "benchmarks" / "p1_fk_parity.json",
    )
    parser.add_argument(
        "--out-md",
        type=Path,
        default=PACKAGE_ROOT / "benchmarks" / "p1_fk_parity.md",
    )
    args = parser.parse_args(argv)

    t0 = time.perf_counter()
    spec = load_cell_spec()
    manifest = json.loads(args.manifest.resolve().read_text(encoding="utf-8"))

    # Also import ARM-INT authoritative arm_model.py directly for independent cross-check
    arm_calcs_dir = spec.repo_root / "stations" / "arm-station" / "units" / "arm-integration" / "02-design" / "calcs"
    sys.path.insert(0, str(arm_calcs_dir))
    import arm_model as AM  # noqa: E402

    mount_am = AM.Mount(riser=0.200)
    fork_tool_am = AM.TOOLS["fork"]

    from isaaclab.app import AppLauncher

    app_launcher = AppLauncher({"headless": True})
    sim_app = app_launcher.app
    try:
        import omni.usd
        from isaacsim.core.api import SimulationContext
        from isaacsim.core.prims import SingleArticulation

        usd_path = args.usd.resolve()
        assert usd_path.exists(), f"USD not found: {usd_path}"

        usd_ctx = omni.usd.get_context()
        assert usd_ctx.open_stage(str(usd_path)), f"Failed to open {usd_path}"
        stage = usd_ctx.get_stage()

        # Verify embedded customLayerData matches live CellSpec
        custom = stage.GetRootLayer().customLayerData
        assert custom.get("transits_geometry_hash16") == spec.transits_geometry_hash16, (
            f"USD transits hash mismatch: {custom.get('transits_geometry_hash16')} vs {spec.transits_geometry_hash16}"
        )

        # Disable gravity during pure kinematic FK verification so zero-dt/1-step reads exact joint states
        from pxr import UsdPhysics

        phys_scene = UsdPhysics.Scene.Get(stage, "/World/PhysicsScene")
        if phys_scene:
            phys_scene.GetGravityMagnitudeAttr().Set(0.0)

        sim = SimulationContext(physics_dt=1.0 / 240.0, rendering_dt=1.0 / 60.0, stage_units_in_meters=1.0)
        sim.initialize_physics()

        arm = SingleArticulation(prim_path="/World/Arm", name="rebot_b601dm")
        sim.reset()
        arm.initialize()

        dof_names = list(arm.dof_names)
        print(f"[verify_fk_parity] Arm DOFs ({arm.num_dof}): {dof_names}", flush=True)
        expected_dofs = [f"joint{i}" for i in range(1, 7)]
        assert dof_names == expected_dofs, f"Unexpected DOF names: {dof_names}"

        # Map body indices inside the articulation view
        art_view = arm._articulation_view
        body_names = list(art_view.body_names)
        print(f"[verify_fk_parity] Arm bodies: {body_names}", flush=True)
        body_idx = {name: idx for idx, name in enumerate(body_names)}
        for req in (*LINK_NAMES, "arm_wee_fork"):
            assert req in body_idx, f"Missing articulation body {req!r} in {body_names}"

        T_link6_to_flange = make_transform(np.eye(3), (0.0, 0.0, FLANGE_Z6_M))
        T_fm_to_fp = fm_from_fp_m()

        # Sample 100 random valid joint poses
        q_samples = sample_valid_joint_configs(args.num_poses, seed=args.seed, use_soft_limits=True)
        tracked_frames = (*LINK_NAMES, "flange", "wee_pad_center")
        pos_errs: dict[str, list[float]] = {k: [] for k in tracked_frames}
        ori_errs: dict[str, list[float]] = {k: [] for k in tracked_frames}
        am_cross_max_pos_mm = 0.0
        passed_poses = 0

        for idx, q in enumerate(q_samples):
            arm.set_joint_positions(q)
            arm.set_joint_velocities(np.zeros(6, dtype=float))
            sim.physics_sim_view.update_articulations_kinematic()

            # Read link poses directly from PhysX 5 articulation tensor view: [1, N_bodies, 7] (xyz + xyzw)
            raw_tf = art_view._physics_view.get_link_transforms()
            tf_np = np.asarray(raw_tf[0], dtype=float)  # (N_bodies, 7)

            ref = fk_frames_deck(q)

            # Independent cross-check against ARM-INT arm_model.py
            fr_am = AM.fk_frames(q, mount_am)
            fl_am = AM.flange(q, mount_am)
            tcp_am, _ = AM.tcp(q, mount_am, fork_tool_am)
            am_cross_max_pos_mm = max(
                am_cross_max_pos_mm,
                float(np.linalg.norm(fr_am[-1][:3, 3] - ref["link6"][:3, 3]) * 1000.0),
                float(np.linalg.norm(fl_am[:3, 3] - ref["flange"][:3, 3]) * 1000.0),
                float(np.linalg.norm(tcp_am - ref["wee_pad_center"][:3, 3]) * 1000.0),
            )

            pose_ok = True
            for lname in LINK_NAMES:
                bi = body_idx[lname]
                T_sim = _link_transform_xyzw_to_mat(tf_np[bi])
                pe, oe = pose_error_mm_deg(ref[lname], T_sim)
                pos_errs[lname].append(pe)
                ori_errs[lname].append(oe)
                if pe > FK_MAX_POS_ERR_MM or oe > FK_MAX_ORI_ERR_DEG:
                    pose_ok = False

            # Wrist flange (rigid offset FLANGE_Z6 = 0.053 m along link6 +Z)
            bi6 = body_idx["link6"]
            T_flange_sim = _link_transform_xyzw_to_mat(tf_np[bi6]) @ T_link6_to_flange
            pe_f, oe_f = pose_error_mm_deg(ref["flange"], T_flange_sim)
            pos_errs["flange"].append(pe_f)
            ori_errs["flange"].append(oe_f)
            if pe_f > FK_MAX_POS_ERR_MM or oe_f > FK_MAX_ORI_ERR_DEG:
                pose_ok = False

            # ARM-WEE pad center (rigid Fp frame inside arm_wee_fork PhysX body)
            bi_wee = body_idx["arm_wee_fork"]
            T_pad_sim = _link_transform_xyzw_to_mat(tf_np[bi_wee]) @ T_fm_to_fp
            pe_w, oe_w = pose_error_mm_deg(ref["wee_pad_center"], T_pad_sim)
            pos_errs["wee_pad_center"].append(pe_w)
            ori_errs["wee_pad_center"].append(oe_w)
            if pe_w > FK_MAX_POS_ERR_MM or oe_w > FK_MAX_ORI_ERR_DEG:
                pose_ok = False

            if pose_ok:
                passed_poses += 1
            elif idx < 5:
                print(
                    f"[verify_fk_parity] Pose {idx} FAIL: flange=({pe_f:.4f} mm, {oe_f:.4f} deg), "
                    f"wee=({pe_w:.4f} mm, {oe_w:.4f} deg)",
                    flush=True,
                )

        per_frame_summary = {
            k: {
                "max_pos_err_mm": round(float(max(pos_errs[k])), 6),
                "mean_pos_err_mm": round(float(np.mean(pos_errs[k])), 6),
                "max_ori_err_deg": round(float(max(ori_errs[k])), 6),
                "mean_ori_err_deg": round(float(np.mean(ori_errs[k])), 6),
            }
            for k in tracked_frames
        }
        fk_max_pos_mm = max(v["max_pos_err_mm"] for v in per_frame_summary.values())
        fk_max_ori_deg = max(v["max_ori_err_deg"] for v in per_frame_summary.values())
        print(
            f"[verify_fk_parity] FK 100-pose result: {passed_poses}/{args.num_poses} PASS, "
            f"max_pos={fk_max_pos_mm:.6f} mm, max_ori={fk_max_ori_deg:.6f} deg",
            flush=True,
        )

        # ------------------------------------------------------------------ Verify all 4 station mechanisms
        mech_details: dict[str, Any] = {}
        mech_passed = 0
        mech_max_pos = 0.0
        mech_max_ori = 0.0

        for art_spec in spec.articulations:
            ainfo = manifest["articulations"][art_spec.key]
            mroot = ainfo["articulation_root"]
            pivot_deck = tuple(float(v) for v in ainfo["pivot_deck_m"])
            mart = SingleArticulation(prim_path=mroot, name=art_spec.key.replace(".", "_"))
            mart.initialize()
            mview = mart._articulation_view
            m_bnames = list(mview.body_names)
            mover_idx = m_bnames.index("mover")

            T_closed = make_transform(np.eye(3), pivot_deck)
            m_pos_errs: list[float] = []
            m_ori_errs: list[float] = []
            samples_out: list[dict[str, Any]] = []

            for val in (0.0, 0.5, 1.0):
                if art_spec.joint_type == "prismatic":
                    assert art_spec.translate_mm is not None
                    q_target = float(np.linalg.norm(art_spec.translate_mm) * 1e-3 * val)
                    target_desc = f"+{np.linalg.norm(art_spec.translate_mm):.1f} mm (+Z)"
                else:
                    assert art_spec.rotate_y_deg is not None
                    q_target = math.radians(art_spec.rotate_y_deg * val)
                    target_desc = f"+{art_spec.rotate_y_deg:.1f} deg (+Y @ +X edge)"

                mart.set_joint_positions(np.array([q_target], dtype=float))
                mart.set_joint_velocities(np.array([0.0], dtype=float))
                sim.physics_sim_view.update_articulations_kinematic()

                mtf = np.asarray(mview._physics_view.get_link_transforms()[0], dtype=float)
                T_sim = _link_transform_xyzw_to_mat(mtf[mover_idx])
                T_delta_ref = articulation_transform_m(art_spec, val, pivot_deck_m=pivot_deck)
                T_ref = T_delta_ref @ T_closed
                pe, oe = pose_error_mm_deg(T_ref, T_sim)
                m_pos_errs.append(pe)
                m_ori_errs.append(oe)
                samples_out.append(
                    {
                        "value": val,
                        "joint_cmd": round(q_target, 6),
                        "pos_err_mm": round(pe, 6),
                        "ori_err_deg": round(oe, 6),
                    }
                )

            max_p = max(m_pos_errs)
            max_o = max(m_ori_errs)
            ok = max_p <= FK_MAX_POS_ERR_MM and max_o <= FK_MAX_ORI_ERR_DEG
            if ok:
                mech_passed += 1
            mech_max_pos = max(mech_max_pos, max_p)
            mech_max_ori = max(mech_max_ori, max_o)
            mech_details[art_spec.key] = {
                "unit_id": art_spec.unit_id,
                "type": art_spec.joint_type,
                "target_stroke": target_desc,
                "pivot_deck_m": list(pivot_deck),
                "max_pos_err_mm": round(max_p, 6),
                "max_ori_err_deg": round(max_o, 6),
                "samples": samples_out,
                "passed": ok,
            }
            print(
                f"[verify_fk_parity] Mechanism {art_spec.key:16s}: max_pos={max_p:.6f} mm, "
                f"max_ori={max_o:.6f} deg -> {'PASS' if ok else 'FAIL'}",
                flush=True,
            )

        overall_pass = bool(
            passed_poses == args.num_poses
            and fk_max_pos_mm <= FK_MAX_POS_ERR_MM
            and fk_max_ori_deg <= FK_MAX_ORI_ERR_DEG
            and mech_passed == len(spec.articulations)
            and mech_max_pos <= FK_MAX_POS_ERR_MM
            and mech_max_ori <= FK_MAX_ORI_ERR_DEG
        )

        report = {
            "schema_version": "1.0",
            "plane_item": "MCORE-263",
            "timestamp_utc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "mcore_git_sha": spec.mcore_git_sha,
            "transits_geometry_sha256": spec.transits_geometry_sha256,
            "transits_geometry_hash16": spec.transits_geometry_hash16,
            "wall_clock_s": round(time.perf_counter() - t0, 3),
            "passed": overall_pass,
            "fk_parity": {
                "seed": args.seed,
                "num_poses": args.num_poses,
                "passed_poses": passed_poses,
                "limit_pos_err_mm": FK_MAX_POS_ERR_MM,
                "limit_ori_err_deg": FK_MAX_ORI_ERR_DEG,
                "max_pos_err_mm": round(fk_max_pos_mm, 6),
                "max_ori_err_deg": round(fk_max_ori_deg, 6),
                "arm_model_cross_check_max_pos_mm": round(am_cross_max_pos_mm, 6),
                "per_frame": per_frame_summary,
            },
            "mechanisms_parity": {
                "checked": len(spec.articulations),
                "passed": mech_passed,
                "max_pos_err_mm": round(mech_max_pos, 6),
                "max_ori_err_deg": round(mech_max_ori, 6),
                "details": mech_details,
            },
        }

        out_json = args.out_json.resolve()
        out_json.parent.mkdir(parents=True, exist_ok=True)
        out_json.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")

        out_md = args.out_md.resolve()
        out_md.write_text(_format_markdown(report), encoding="utf-8")
        print(f"[verify_fk_parity] Wrote {out_json} and {out_md} (passed={overall_pass})", flush=True)
        return 0 if overall_pass else 1
    except Exception:
        import traceback

        traceback.print_exc()
        sys.stdout.flush()
        sys.stderr.flush()
        return 1
    finally:
        sim_app.close()


if __name__ == "__main__":
    sys.exit(main())
