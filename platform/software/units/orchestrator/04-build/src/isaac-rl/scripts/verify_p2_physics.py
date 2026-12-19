#!/usr/bin/env python3
"""Phase 2 PhysX 5 Quantitative Physics Validation Suite (MCORE-264).

Plane: [MCORE-264](https://plane.raybello.com/voltpak/browse/MCORE-264/) (SW-ORC Phase 2)

Executes 3 quantitative PhysX 5 TGS validation suites natively on RBPC (Isaac Sim 5.1.0). The wafer sits on 3
separate ESD-PEEK pad colliders (WEE-P01..P03) with a 1.0 mm collision hull grown upward from its real underside,
mass 9.6 g (wee_params.WAFER_MASS_G), mu_d = mu_s (see the slip-onset study):
  - Test A: tilt-slide (0 -> 20 deg at 0.5 deg/s, F_vac = 0, mu_s = wee_params.MU_PEEK_SI 0.20 / 0.25 / 0.35);
            asserts |theta_meas - arctan(mu_s)| <= 0.50 deg. Also re-runs the first-draft model (merged pad hull,
            2.0 mm hull, mu_d = 0.85 mu_s) and a slip-onset study (mu_d ratio, equal pad loads, ramp rate).
  - Test B: lateral acceleration ([0.5 .. 2.5] m/s^2, mu_s = 0.20, a_crit = 1.961 m/s^2): F_vac = 0 onset within
            +/-5 %, F_vac = 1.59 N (and the 0.70 N slot-only lower bound) holds to 5 m/s^2, and a mid-acceleration
            single-pad seal loss (the S5 flag delay is a model parameter, 8 ms from wee_calcs).
  - Test C: seats the wafer on every hand-off seat in placements.yaml `handoffs:` (WIO-CAS slots 1-5, WIO-PAL,
            CTS-SPN, WET-BNC, CUR-HOT, PRS-CHK) in mcore_cell.usd; support and overhead found by raycast on the
            live colliders; asserts < 0.05 mm steady penetration and < 0.10 mm lateral shift.

Also runs a settle ablation over wafer hull thickness (0.525 .. 2.0 mm) on 3 separate pads and on the merged pad
hull, which shows that hulls thinner than PhysX's 0.7 mm convex-cooking tolerance fall through the pads.

Writes:
  - ``benchmarks/p2_physics_validation.json``
  - ``benchmarks/p2_physics_validation.md``
  - ``img/p2_tilt_slip_validation.png``

Usage (RBPC):
  set CUDA_VISIBLE_DEVICES=0
  set OMNI_KIT_ACCEPT_EULA=YES
  C:\\venvs\\mcore-isaac\\Scripts\\python.exe scripts/verify_p2_physics.py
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

from mcore_isaac_rl.actuator_spec import (  # noqa: E402
    ACTUATOR_DR_SCALE_RANGES,
    DEFAULT_ACTUATOR_SPEC,
    UNVERIFIED_ACTUATOR_PARAMS,
    check_singularity,
)
from mcore_isaac_rl.cell_spec import load_cell_spec  # noqa: E402
from mcore_isaac_rl.handoff_seats import load_handoff_seats  # noqa: E402
from mcore_isaac_rl.kinematics_ref import (  # noqa: E402
    HUB_DEG,
    PARK_DEG,
    WAFER_100MM,
    WEE_PADS_FP_M,
    axis_angle_to_rot,
    fp_from_fm_m,
    make_transform,
    quat_wxyz_to_rot,
    rot_to_quat_wxyz,
)
from mcore_isaac_rl.physics_spec import (  # noqa: E402
    HIGH_PRECISION_SOLVER_SPEC,
    PEEK_DYNAMIC_FRICTION_RATIO,
    PEEK_STATIC_FRICTION_MIN,
    PEEK_STATIC_FRICTION_NOMINAL,
    PEEK_STATIC_FRICTION_SWEEP,
    TEST_A_MAX_TILT_ERR_DEG,
    TEST_A_SLIP_THRESHOLD_MM,
    TEST_B_ACCEL_LEVELS_M_S2,
    TEST_B_S5_DETECT_MAX_MS,
    TEST_B_THRESHOLD_TOL_REL,
    TEST_C_MAX_LATERAL_SHIFT_MM,
    TEST_C_MAX_PENETRATION_MM,
    TEST_C_MIN_CHUCKS,
    WAFER_COLLISION_THICKNESS_M,
    ContactMaterialSpec,
    PhysxSolverSpec,
    WaferContactSpec,
    make_wafer_peek_material,
)
from mcore_isaac_rl.sources import (  # noqa: E402
    CAS_PARAMS_REL,
    p2_source_table,
    repo_constant,
    wafer_hull_clearances,
)
from mcore_isaac_rl.wafer_physics import (  # noqa: E402
    DEFAULT_VACUUM_SPEC,
    VACUUM_HOLD_FORCE_N,
    VACUUM_HOLD_FORCE_RANGE_N,
    VACUUM_SLOT_ONLY_AREA_M2,
    VacuumRetentionModel,
    VacuumSpec,
    critical_lateral_accel_m_s2,
    critical_tilt_deg,
)


def _set_xform(prim, M: np.ndarray) -> None:
    from pxr import Gf, UsdGeom

    xf = UsdGeom.Xformable(prim)
    xf.ClearXformOpOrder()
    t = M[:3, 3]
    q = rot_to_quat_wxyz(M[:3, :3])
    xf.AddTranslateOp(UsdGeom.XformOp.PrecisionDouble).Set(Gf.Vec3d(float(t[0]), float(t[1]), float(t[2])))
    xf.AddOrientOp(UsdGeom.XformOp.PrecisionDouble).Set(Gf.Quatd(q[0], Gf.Vec3d(q[1], q[2], q[3])))


def _configure_physx_scene(stage, solver: PhysxSolverSpec, scene_path: str = "/World/PhysicsScene") -> None:
    from pxr import Gf, PhysxSchema, UsdPhysics

    solver.validate()
    scene = UsdPhysics.Scene.Get(stage, scene_path)
    if not scene:
        scene = UsdPhysics.Scene.Define(stage, scene_path)
    scene.CreateGravityDirectionAttr(Gf.Vec3f(0.0, 0.0, -1.0))
    scene.CreateGravityMagnitudeAttr(float(solver.gravity_m_s2))

    pscene = PhysxSchema.PhysxSceneAPI.Apply(scene.GetPrim())
    pscene.CreateSolverTypeAttr(solver.solver_type)
    pscene.CreateBroadphaseTypeAttr(solver.broadphase_type)
    pscene.CreateEnableGPUDynamicsAttr(bool(solver.enable_gpu_dynamics))
    pscene.CreateEnableCCDAttr(bool(solver.enable_ccd))
    pscene.CreateEnableStabilizationAttr(bool(solver.enable_stabilization))
    pscene.CreateEnableEnhancedDeterminismAttr(bool(solver.enable_enhanced_determinism))
    pscene.CreateEnableExternalForcesEveryIterationAttr(bool(solver.enable_external_forces_every_iteration))
    pscene.CreateBounceThresholdAttr(float(solver.bounce_threshold_velocity_m_s))
    pscene.CreateFrictionCorrelationDistanceAttr(float(solver.friction_correlation_distance_m))
    pscene.CreateFrictionOffsetThresholdAttr(float(solver.friction_offset_threshold_m))
    pscene.CreateMinPositionIterationCountAttr(int(solver.min_position_iteration_count))
    pscene.CreateMaxPositionIterationCountAttr(int(max(64, solver.min_position_iteration_count * 2)))
    pscene.CreateMinVelocityIterationCountAttr(int(solver.min_velocity_iteration_count))
    pscene.CreateMaxVelocityIterationCountAttr(int(max(8, solver.min_velocity_iteration_count)))
    pscene.CreateTimeStepsPerSecondAttr(int(round(1.0 / solver.physics_dt_s)))


def _create_physics_material(stage, path: str, mat_spec: ContactMaterialSpec):
    from pxr import PhysxSchema, UsdPhysics, UsdShade

    mat_spec.validate()
    mat = UsdShade.Material.Define(stage, path)
    up = UsdPhysics.MaterialAPI.Apply(mat.GetPrim())
    up.CreateStaticFrictionAttr(float(mat_spec.static_friction))
    up.CreateDynamicFrictionAttr(float(mat_spec.dynamic_friction))
    up.CreateRestitutionAttr(float(mat_spec.restitution))

    pm = PhysxSchema.PhysxMaterialAPI.Apply(mat.GetPrim())
    pm.CreateFrictionCombineModeAttr(mat_spec.friction_combine_mode)
    pm.CreateRestitutionCombineModeAttr(mat_spec.restitution_combine_mode)
    return mat


def _bind_physics_material(prim, material, mat_spec: ContactMaterialSpec) -> None:
    from pxr import PhysxSchema, UsdShade

    binding = UsdShade.MaterialBindingAPI.Apply(prim)
    binding.Bind(material, UsdShade.Tokens.weakerThanDescendants, "physics")

    pcol = PhysxSchema.PhysxCollisionAPI.Apply(prim)
    pcol.CreateContactOffsetAttr(float(mat_spec.contact_offset_m))
    pcol.CreateRestOffsetAttr(float(mat_spec.rest_offset_m))
    pcol.CreateTorsionalPatchRadiusAttr(float(mat_spec.torsional_patch_radius_m))
    pcol.CreateMinTorsionalPatchRadiusAttr(float(mat_spec.min_torsional_patch_radius_m))


def _wafer_prism_verts_faces(thickness_m: float, n: int = 64) -> tuple[np.ndarray, np.ndarray]:
    """Build 100 mm Si wafer prism with SEMI flat at +Y = 47.29 mm and bottom plane exact z = 0.0."""
    r = WAFER_100MM.radius_m
    flat_y = WAFER_100MM.flat_dist_m
    ring = [(r * math.cos(a), r * math.sin(a)) for a in np.linspace(0.0, 2.0 * math.pi, n, endpoint=False)]
    poly: list[tuple[float, float]] = []
    for (x0, y0), (x1, y1) in zip(ring, ring[1:] + ring[:1]):
        if y0 <= flat_y:
            poly.append((x0, y0))
        if (y0 - flat_y) * (y1 - flat_y) < 0.0:
            s = (flat_y - y0) / (y1 - y0)
            poly.append((x0 + s * (x1 - x0), flat_y))
    k = len(poly)
    verts = np.array([(x, y, 0.0) for x, y in poly] + [(x, y, thickness_m) for x, y in poly], dtype=float)
    faces: list[tuple[int, int, int]] = []
    for i in range(1, k - 1):
        faces.append((0, i + 1, i))
        faces.append((k, k + i, k + i + 1))
    for i in range(k):
        j = (i + 1) % k
        faces.append((i, j, k + j))
        faces.append((i, k + j, k + i))
    return verts, np.array(faces, dtype=np.int64)


def _add_wafer_prim(
    stage,
    wafer_path: str,
    init_pose_m: np.ndarray,
    phys_mat,
    mat_spec: ContactMaterialSpec,
    solver: PhysxSolverSpec,
    collision_thickness_m: float,
) -> None:
    """Spawn a single-RigidBody 100 mm Si wafer (zero nested RigidBodyAPI) with exact mass & inertia."""
    from pxr import Gf, PhysxSchema, UsdGeom, UsdPhysics, Vt

    wafer_xf = UsdGeom.Xform.Define(stage, wafer_path)
    wafer_prim = wafer_xf.GetPrim()
    _set_xform(wafer_prim, init_pose_m)

    rb = UsdPhysics.RigidBodyAPI.Apply(wafer_prim)
    rb.CreateRigidBodyEnabledAttr(True)
    rb.CreateKinematicEnabledAttr(False)

    mass_api = UsdPhysics.MassAPI.Apply(wafer_prim)
    mass_api.CreateMassAttr(float(WAFER_100MM.mass_kg))
    mass_api.CreateCenterOfMassAttr(Gf.Vec3f(0.0, 0.0, float(0.5 * WAFER_100MM.thickness_m)))
    ix, iy, iz = WAFER_100MM.inertia_diag_kg_m2
    mass_api.CreateDiagonalInertiaAttr(Gf.Vec3f(float(ix), float(iy), float(iz)))

    prb = PhysxSchema.PhysxRigidBodyAPI.Apply(wafer_prim)
    prb.CreateEnableCCDAttr(True)
    prb.CreateSolverPositionIterationCountAttr(int(solver.min_position_iteration_count))
    prb.CreateSolverVelocityIterationCountAttr(int(solver.min_velocity_iteration_count))
    prb.CreateLinearDampingAttr(0.0)
    prb.CreateAngularDampingAttr(0.0)
    prb.CreateCfmScaleAttr(float(solver.cfm_scale))
    prb.CreateSleepThresholdAttr(float(solver.sleep_threshold))
    prb.CreateStabilizationThresholdAttr(float(solver.stabilization_threshold))

    # Visual mesh: exact 100.0 x 0.525 mm Si wafer with SEMI flat
    vis_v, vis_f = _wafer_prism_verts_faces(thickness_m=WAFER_100MM.thickness_m, n=64)
    vis_mesh = UsdGeom.Mesh.Define(stage, f"{wafer_path}/visual")
    vis_mesh.CreatePointsAttr(Vt.Vec3fArray([Gf.Vec3f(float(x), float(y), float(z)) for x, y, z in vis_v]))
    vis_mesh.CreateFaceVertexCountsAttr(Vt.IntArray([3] * len(vis_f)))
    vis_mesh.CreateFaceVertexIndicesAttr(Vt.IntArray(vis_f.reshape(-1).astype(np.int32).tolist()))

    # Collider mesh: bottom contact plane locked at exact z = 0.000 mm
    col_v, col_f = _wafer_prism_verts_faces(thickness_m=collision_thickness_m, n=64)
    col_mesh = UsdGeom.Mesh.Define(stage, f"{wafer_path}/collider")
    col_mesh.CreatePointsAttr(Vt.Vec3fArray([Gf.Vec3f(float(x), float(y), float(z)) for x, y, z in col_v]))
    col_mesh.CreateFaceVertexCountsAttr(Vt.IntArray([3] * len(col_f)))
    col_mesh.CreateFaceVertexIndicesAttr(Vt.IntArray(col_f.reshape(-1).astype(np.int32).tolist()))
    lo, hi = col_v.min(axis=0), col_v.max(axis=0)
    col_mesh.CreateExtentAttr(
        Vt.Vec3fArray(
            [
                Gf.Vec3f(float(lo[0]), float(lo[1]), float(lo[2])),
                Gf.Vec3f(float(hi[0]), float(hi[1]), float(hi[2])),
            ]
        )
    )
    col_mesh.CreatePurposeAttr(UsdGeom.Tokens.guide)
    col_prim = col_mesh.GetPrim()
    UsdPhysics.CollisionAPI.Apply(col_prim)
    UsdPhysics.MeshCollisionAPI.Apply(col_prim).CreateApproximationAttr("convexHull")
    _bind_physics_material(col_prim, phys_mat, mat_spec)


def _load_fork_parts_fp_m(repo_root: Path) -> list[tuple[str, np.ndarray, np.ndarray]]:
    """Load exact 0.1 mm ARM-WEE fork parts transformed into Fp pad-top frame [m]."""
    cache_path = (
        repo_root
        / "platform"
        / "software"
        / "units"
        / "orchestrator"
        / "02-design"
        / "orc"
        / "mcore_orc"
        / "twin"
        / "data"
        / "fork_cache.npz"
    )
    M_fp = fp_from_fm_m()
    out: list[tuple[str, np.ndarray, np.ndarray]] = []
    with np.load(cache_path, allow_pickle=False) as z:
        for i, name in enumerate(z["names"]):
            v_fm = z[f"{i}::v"].astype(float) * 1e-3
            v_fp = v_fm @ M_fp[:3, :3].T + M_fp[:3, 3]
            f = z[f"{i}::f"].astype(np.int32)
            out.append((str(name), v_fp, f))
    return out


def _build_fork_frame_stage(
    usd_ctx,
    fork_parts_fp: list[tuple[str, np.ndarray, np.ndarray]],
    solver: PhysxSolverSpec,
    mat_spec: ContactMaterialSpec,
    collision_thickness_m: float,
    *,
    unified_pad_patch: bool = False,
) -> None:
    """Build the Fp fork-frame stage: ARM-WEE pads WEE-P01..P03 + 100 mm wafer, pad tops at z = 0.

    Default: each pad is its own convex collider, as on the real fork. ``unified_pad_patch=True`` rebuilds the first
    draft's single hull over all three pads (a solid triangle under the wafer), kept only for the before/after
    comparison in the report; it lets the wafer rest between the pads and hides single-pad effects.
    """
    from pxr import Gf, UsdGeom, UsdPhysics, Vt

    assert usd_ctx.new_stage()
    stage = usd_ctx.get_stage()
    UsdGeom.SetStageMetersPerUnit(stage, 1.0)
    UsdGeom.SetStageUpAxis(stage, UsdGeom.Tokens.z)
    world = UsdGeom.Xform.Define(stage, "/World")
    stage.SetDefaultPrim(world.GetPrim())

    _configure_physx_scene(stage, solver)
    phys_mat = _create_physics_material(stage, "/World/PhysicsMaterials/WaferPeek", mat_spec)

    fork_xf = UsdGeom.Xform.Define(stage, "/World/ARM_WEE")
    _set_xform(fork_xf.GetPrim(), make_transform(np.eye(3), (0.0, 0.0, 0.25)))

    pad_vs: list[np.ndarray] = []
    pad_fs: list[np.ndarray] = []
    v_off = 0
    for idx, (pname, v_fp, f) in enumerate(fork_parts_fp):
        if pname.startswith("WEE-P0"):
            pad_vs.append(v_fp)
            pad_fs.append(f + v_off)
            v_off += len(v_fp)
            if not unified_pad_patch:
                m = UsdGeom.Mesh.Define(stage, f"/World/ARM_WEE/pad_{idx}")
                m.CreatePointsAttr(Vt.Vec3fArray([Gf.Vec3f(float(x), float(y), float(z)) for x, y, z in v_fp]))
                m.CreateFaceVertexCountsAttr(Vt.IntArray([3] * len(f)))
                m.CreateFaceVertexIndicesAttr(Vt.IntArray(f.reshape(-1).tolist()))
                UsdPhysics.CollisionAPI.Apply(m.GetPrim())
                UsdPhysics.MeshCollisionAPI.Apply(m.GetPrim()).CreateApproximationAttr("convexHull")
                _bind_physics_material(m.GetPrim(), phys_mat, mat_spec)
        elif pname.startswith("WEE-M02"):
            # Paddle body visual (z = [-3.0, -0.5] mm, 0.5 mm below the 3 ESD-PEEK pads)
            m = UsdGeom.Mesh.Define(stage, f"/World/ARM_WEE/paddle_{idx}")
            m.CreatePointsAttr(Vt.Vec3fArray([Gf.Vec3f(float(x), float(y), float(z)) for x, y, z in v_fp]))
            m.CreateFaceVertexCountsAttr(Vt.IntArray([3] * len(f)))
            m.CreateFaceVertexIndicesAttr(Vt.IntArray(f.reshape(-1).tolist()))

    if unified_pad_patch:
        merged_v = np.vstack(pad_vs)
        merged_f = np.vstack(pad_fs)
        m = UsdGeom.Mesh.Define(stage, "/World/ARM_WEE/wee_peek_pads_support_hull")
        m.CreatePointsAttr(Vt.Vec3fArray([Gf.Vec3f(float(x), float(y), float(z)) for x, y, z in merged_v]))
        m.CreateFaceVertexCountsAttr(Vt.IntArray([3] * len(merged_f)))
        m.CreateFaceVertexIndicesAttr(Vt.IntArray(merged_f.reshape(-1).astype(np.int32).tolist()))
        UsdPhysics.CollisionAPI.Apply(m.GetPrim())
        UsdPhysics.MeshCollisionAPI.Apply(m.GetPrim()).CreateApproximationAttr("convexHull")
        _bind_physics_material(m.GetPrim(), phys_mat, mat_spec)

    # Spawn the wafer on the z = 0 pad-top plane (0.01 mm settle gap)
    wafer_init = make_transform(np.eye(3), (0.0, 0.0, 0.25001))
    _add_wafer_prim(
        stage,
        "/World/Wafer",
        wafer_init,
        phys_mat,
        mat_spec,
        solver,
        collision_thickness_m=collision_thickness_m,
    )


ABLATION_THICKNESSES_MM: tuple[float, ...] = (0.525, 0.550, 0.600, 0.700, 0.800, 1.000, 2.000)


def _run_thin_wafer_ablation(
    usd_ctx,
    fork_parts_fp: list[tuple[str, np.ndarray, np.ndarray]],
    solver: PhysxSolverSpec,
) -> dict[str, Any]:
    """Settle the wafer on the fork for each hull thickness, on 3 separate pads and on the merged pad hull.

    Separates the two changes the first P2 draft made together (2.0 mm hull + merged pads): which one is needed.
    """
    from isaacsim.core.api import SimulationContext
    from isaacsim.core.prims import RigidPrim

    out: dict[str, Any] = {}
    mat_spec = make_wafer_peek_material(PEEK_STATIC_FRICTION_NOMINAL, dynamic_ratio=PEEK_DYNAMIC_FRICTION_RATIO)
    cases = [(t, False) for t in ABLATION_THICKNESSES_MM] + [(0.525, True), (2.000, True)]
    for col_mm, unified in cases:
        key = f"{'merged' if unified else '3pads'}_{col_mm:.3f}mm"
        _build_fork_frame_stage(
            usd_ctx,
            fork_parts_fp,
            solver,
            mat_spec,
            collision_thickness_m=col_mm * 1e-3,
            unified_pad_patch=unified,
        )
        sim = SimulationContext(
            physics_dt=solver.physics_dt_s, rendering_dt=solver.control_dt_s, stage_units_in_meters=1.0
        )
        sim.initialize_physics()
        wafer_view = RigidPrim(prim_paths_expr="/World/Wafer", name=f"wafer_abl_{key}")
        sim.reset()
        wafer_view.initialize()

        z_mm: list[float] = []
        for _ in range(int(round(0.20 / solver.physics_dt_s))):
            sim.step(render=False)
            wp, _ = wafer_view.get_world_poses()
            z_mm.append(float((wp[0][2] - 0.25) * 1000.0))
        sim.stop()
        sim.clear_instance()

        tail = z_mm[-40:]
        z_final = float(np.mean(tail))
        z_rms = float(np.std(tail))
        tunneled = z_final < -0.05
        out[key] = {
            "pad_colliders": "merged hull" if unified else "3 separate pads",
            "collision_thickness_mm": col_mm,
            "steady_z_mm": round(z_final, 5),
            "z_jitter_rms_mm": round(z_rms, 6),
            "tunneled": tunneled,
        }
        print(
            f"[Wafer Ablation] {key}: steady_z={z_final:+.5f} mm, z_rms={z_rms:.6f} mm, tunneled={tunneled}",
            flush=True,
        )
    return out


TEST_A_CREEP_THRESHOLD_MM = 0.01


def detection_lag_deg(theta_crit_deg: float, tilt_rate_deg_s: float, gravity_m_s2: float) -> float:
    """Tilt past the Coulomb limit before a 0.20 mm slip is seen on a linear tilt ramp (mu_d = mu_s).

    Past ``theta_c`` the wafer accelerates at ``a = g (sin t - mu cos t) ~= g w t / cos(theta_c)``, so it travels
    ``s = g w t^3 / (6 cos theta_c)``; the lag is ``w t`` at ``s = TEST_A_SLIP_THRESHOLD_MM``.
    """
    w = math.radians(tilt_rate_deg_s)
    t = (6.0 * TEST_A_SLIP_THRESHOLD_MM * 1e-3 * math.cos(math.radians(theta_crit_deg)) / (gravity_m_s2 * w)) ** (1 / 3)
    return math.degrees(w * t)


def _run_test_a_single(
    usd_ctx,
    fork_parts_fp: list[tuple[str, np.ndarray, np.ndarray]],
    solver: PhysxSolverSpec,
    mu_s: float,
    collision_thickness_m: float,
    tilt_rate_deg_s: float = 0.5,
    max_tilt_deg: float = 20.0,
    *,
    unified_pad_patch: bool = False,
    dynamic_ratio: float = PEEK_DYNAMIC_FRICTION_RATIO,
    com_offset_y_m: float = 0.0,
) -> dict[str, Any]:
    """Test A: Inclined-plane static tilt-slide (0 -> 20 deg at 0.5 deg/s, F_vac = 0).

    ``com_offset_y_m`` moves the wafer CoM along Fp +Y (control case: at the pad centroid all 3 pads carry equal load).
    """
    from isaacsim.core.api import SimulationContext
    from isaacsim.core.prims import RigidPrim
    from pxr import Gf, UsdPhysics

    mat_spec = make_wafer_peek_material(mu_s, dynamic_ratio=dynamic_ratio)
    _build_fork_frame_stage(
        usd_ctx,
        fork_parts_fp,
        solver,
        mat_spec,
        collision_thickness_m=collision_thickness_m,
        unified_pad_patch=unified_pad_patch,
    )
    stage = usd_ctx.get_stage()
    scene = UsdPhysics.Scene.Get(stage, "/World/PhysicsScene")
    if com_offset_y_m:
        UsdPhysics.MassAPI(stage.GetPrimAtPath("/World/Wafer")).GetCenterOfMassAttr().Set(
            Gf.Vec3f(0.0, float(com_offset_y_m), float(0.5 * WAFER_100MM.thickness_m))
        )

    dt = solver.physics_dt_s
    substeps = solver.substeps  # 4 PhysX steps per 120 Hz control tick
    ctrl_dt = solver.control_dt_s

    sim = SimulationContext(physics_dt=dt, rendering_dt=ctrl_dt, stage_units_in_meters=1.0)
    sim.initialize_physics()
    wafer_view = RigidPrim(prim_paths_expr="/World/Wafer", name=f"wafer_tilt_{int(mu_s * 100)}")
    sim.reset()
    wafer_view.initialize()

    # Phase 1: Settle wafer level at 0 deg for 0.25 s
    z_samples_mm: list[float] = []
    for _ in range(int(round(0.25 / ctrl_dt))):
        for _s in range(substeps):
            sim.step(render=False)
        wp, _ = wafer_view.get_world_poses()
        z_samples_mm.append(float((wp[0][2] - 0.25) * 1000.0))

    wp0, _ = wafer_view.get_world_poses()
    p0 = np.asarray(wp0[0], float)
    settle_z_steady_mm = float(np.mean(z_samples_mm[-20:]))
    settle_z_jitter_rms_mm = float(np.std(z_samples_mm[-20:]))

    # Phase 2: Slowly tilt fork plane from 0 deg to 20 deg at 0.5 deg/s (exact Fp-frame gravity rotation)
    tilt_rate_rad_s = math.radians(tilt_rate_deg_s)
    total_ticks = int(round((max_tilt_deg / tilt_rate_deg_s) / ctrl_dt))
    theory_deg = critical_tilt_deg(mu_s, f_vac_n=0.0, gravity_m_s2=solver.gravity_m_s2)

    theta_trace_deg: list[float] = []
    disp_trace_mm: list[float] = []
    slip_onset_deg: float | None = None
    creep_onset_deg: float | None = None
    pre_slip_max_dr_mm = 0.0
    max_penetration_mm = max(0.0, -settle_z_steady_mm)

    for tick in range(1, total_ticks + 1):
        for s in range(substeps):
            t_s = (tick - 1) * ctrl_dt + (s + 1) * dt
            th_rad = tilt_rate_rad_s * t_s
            scene.GetGravityDirectionAttr().Set(Gf.Vec3f(0.0, math.sin(th_rad), -math.cos(th_rad)))
            sim.step(render=False)

        t_tick = tick * ctrl_dt
        theta_meas_deg = tilt_rate_deg_s * t_tick
        wp, _ = wafer_view.get_world_poses()
        pos = np.asarray(wp[0], float)
        dr_mm = float(np.linalg.norm((pos - p0)[:2]) * 1000.0)
        pen_mm = max(0.0, float((0.25 - pos[2]) * 1000.0))
        if pen_mm > max_penetration_mm and dr_mm < 5.0:
            max_penetration_mm = pen_mm

        if tick % 12 == 0:
            theta_trace_deg.append(round(theta_meas_deg, 3))
            disp_trace_mm.append(round(dr_mm, 4))

        if creep_onset_deg is None and dr_mm > TEST_A_CREEP_THRESHOLD_MM:
            creep_onset_deg = theta_meas_deg
        if slip_onset_deg is None:
            if dr_mm > TEST_A_SLIP_THRESHOLD_MM:
                slip_onset_deg = theta_meas_deg
                theta_trace_deg.append(round(theta_meas_deg, 3))
                disp_trace_mm.append(round(dr_mm, 4))
            elif theta_meas_deg < theory_deg - 1.0:
                pre_slip_max_dr_mm = max(pre_slip_max_dr_mm, dr_mm)
        elif dr_mm > 3.0 or theta_meas_deg >= min(max_tilt_deg, slip_onset_deg + 1.0):
            theta_trace_deg.append(round(theta_meas_deg, 3))
            disp_trace_mm.append(round(dr_mm, 4))
            break

    sim.stop()
    sim.clear_instance()

    err_deg = float("nan") if slip_onset_deg is None else (slip_onset_deg - theory_deg)
    passed = (slip_onset_deg is not None) and (abs(err_deg) <= TEST_A_MAX_TILT_ERR_DEG)
    lag_deg = detection_lag_deg(theory_deg, tilt_rate_deg_s, solver.gravity_m_s2)

    print(
        f"[Test A] mu_s={mu_s:.2f}: theory={theory_deg:.3f} deg, measured={slip_onset_deg:.3f} deg, "
        f"err={err_deg:+.3f} deg (limit +/-{TEST_A_MAX_TILT_ERR_DEG:.2f}), pre_dr={pre_slip_max_dr_mm:.5f} mm, "
        f"z_steady={settle_z_steady_mm:+.5f} mm, z_rms={settle_z_jitter_rms_mm:.6f} mm -> "
        f"{'PASS' if passed else 'FAIL'}",
        flush=True,
    )
    return {
        "mu_s": mu_s,
        "mu_d": round(mu_s * dynamic_ratio, 4),
        "dynamic_ratio": dynamic_ratio,
        "pad_colliders": "merged hull" if unified_pad_patch else "3 separate pads",
        "collision_thickness_mm": round(collision_thickness_m * 1e3, 3),
        "tilt_rate_deg_s": tilt_rate_deg_s,
        "com_offset_y_mm": round(com_offset_y_m * 1e3, 3),
        "theory_crit_deg": round(theory_deg, 4),
        "predicted_detection_lag_deg": round(lag_deg, 4),
        "creep_onset_deg": None if creep_onset_deg is None else round(creep_onset_deg, 4),
        "tan_onset_over_mu_s": (
            None if slip_onset_deg is None else round(math.tan(math.radians(slip_onset_deg)) / mu_s, 4)
        ),
        "measured_slip_deg": None if slip_onset_deg is None else round(slip_onset_deg, 4),
        "angle_err_deg": None if slip_onset_deg is None else round(err_deg, 4),
        "abs_angle_err_deg": None if slip_onset_deg is None else round(abs(err_deg), 4),
        "pre_slip_max_dr_mm": round(pre_slip_max_dr_mm, 5),
        "settle_z_steady_mm": round(settle_z_steady_mm, 5),
        "settle_z_jitter_rms_mm": round(settle_z_jitter_rms_mm, 6),
        "max_penetration_mm": round(max_penetration_mm, 5),
        "passed": passed,
        "trace_theta_deg": theta_trace_deg,
        "trace_disp_mm": disp_trace_mm,
    }


def _run_test_b_impulse_case(
    usd_ctx,
    fork_parts_fp: list[tuple[str, np.ndarray, np.ndarray]],
    solver: PhysxSolverSpec,
    mu_s: float,
    a_lat_m_s2: float,
    vacuum_on: bool,
    collision_thickness_m: float,
    duration_s: float = 0.45,
    inject_fault_at_s: float | None = None,
    *,
    unified_pad_patch: bool = False,
    dynamic_ratio: float = PEEK_DYNAMIC_FRICTION_RATIO,
    vacuum_spec: VacuumSpec | None = None,
) -> dict[str, Any]:
    """Test B: Lateral acceleration impulse on a level fork (F_vac = 0, F_vac = 1.59 N, or seal fault)."""
    from isaacsim.core.api import SimulationContext
    from isaacsim.core.prims import RigidPrim
    from pxr import Gf, UsdPhysics

    mat_spec = make_wafer_peek_material(mu_s, dynamic_ratio=dynamic_ratio)
    _build_fork_frame_stage(
        usd_ctx,
        fork_parts_fp,
        solver,
        mat_spec,
        collision_thickness_m=collision_thickness_m,
        unified_pad_patch=unified_pad_patch,
    )
    stage = usd_ctx.get_stage()
    scene = UsdPhysics.Scene.Get(stage, "/World/PhysicsScene")

    dt = solver.physics_dt_s
    substeps = solver.substeps
    ctrl_dt = solver.control_dt_s
    g = solver.gravity_m_s2

    sim = SimulationContext(physics_dt=dt, rendering_dt=ctrl_dt, stage_units_in_meters=1.0)
    sim.initialize_physics()
    tag = (
        f"{int(a_lat_m_s2 * 10000)}_{'vac' if vacuum_on else 'dry'}_{'flt' if inject_fault_at_s else 'ok'}_"
        f"{'m' if unified_pad_patch else 's'}{int(dynamic_ratio * 100)}_{int(time.perf_counter() * 1e6) % 100000}"
    )
    wafer_view = RigidPrim(prim_paths_expr="/World/Wafer", name=f"wafer_lat_{tag}")
    sim.reset()
    wafer_view.initialize()

    vac_model = VacuumRetentionModel(vacuum_spec or DEFAULT_VACUUM_SPEC)
    vac_state = vac_model.reset(vacuum_on=vacuum_on, sealed=True)

    # Vacuum pulls equally on the 3 pads (same pressure, same area): resultant at the pad centroid, not the CoM.
    pad_centroid_fp = np.mean(np.array([pos for _, pos in WEE_PADS_FP_M], dtype=float), axis=0)

    def _apply_vacuum(f_down: float) -> None:
        if f_down <= 0.0:
            return
        wp_now, _ = wafer_view.get_world_poses()
        at = np.asarray(wp_now[0], float) + np.array([pad_centroid_fp[0], pad_centroid_fp[1], 0.0])
        wafer_view.apply_forces_and_torques_at_pos(
            forces=np.array([[0.0, 0.0, -f_down]], dtype=float), positions=at.reshape(1, 3), is_global=True
        )

    # Settle wafer at rest on level pads for 0.15 s
    for _ in range(int(round(0.15 / dt))):
        _apply_vacuum(vac_state.f_vac_total_n)
        sim.step(render=False)

    wp0, _ = wafer_view.get_world_poses()
    p0 = np.asarray(wp0[0], float)

    # Reset vacuum model clock to t = 0 at lateral acceleration onset
    vac_state = vac_model.reset(vacuum_on=vacuum_on, sealed=True)

    steps = int(round(duration_s / dt))
    ramp_s = 0.050  # smooth 50 ms ramp into constant lateral acceleration a_lat
    max_dr_mm = 0.0
    final_dr_mm = 0.0
    slip_time_s: float | None = None
    pre_fault_max_dr_mm = 0.0
    fault_injected = False
    s5_detect_time_s: float | None = None
    s5_detect_latency_ms: float | None = None

    t_trace_ms: list[float] = []
    dr_trace_mm: list[float] = []
    fvac_trace_n: list[float] = []
    s5_trace_flag: list[int] = []

    for step_idx in range(1, steps + 1):
        t_s = step_idx * dt
        if inject_fault_at_s is not None and (not fault_injected) and t_s >= inject_fault_at_s - 1e-12:
            vac_model.inject_seal_fault(pad_index=0)
            fault_injected = True

        # Exact non-inertial fork-frame D'Alembert acceleration: g_eff = (0, -a_lat, -g)
        a_cur = a_lat_m_s2 * min(1.0, t_s / ramp_s)
        g_mag = math.hypot(a_cur, g)
        scene.GetGravityDirectionAttr().Set(Gf.Vec3f(0.0, -a_cur / g_mag, -g / g_mag))
        scene.GetGravityMagnitudeAttr().Set(float(g_mag))

        # Step coupled VacuumRetentionModel using live pad-to-wafer gap
        wp_cur, _ = wafer_view.get_world_poses()
        z_gap = max(0.0, float(wp_cur[0][2] - 0.25))
        vac_state = vac_model.step(dt, pad_gaps_m=(z_gap, z_gap, z_gap))

        if vac_state.s5_fault_detected and s5_detect_time_s is None:
            s5_detect_time_s = t_s
            s5_detect_latency_ms = float(vac_state.fault_detection_latency_s * 1000.0)

        f_down = vac_state.f_vac_total_n
        _apply_vacuum(f_down)
        sim.step(render=False)

        wp, _ = wafer_view.get_world_poses()
        dr_mm = float(np.linalg.norm((np.asarray(wp[0], float) - p0)[:2]) * 1000.0)
        final_dr_mm = dr_mm
        max_dr_mm = max(max_dr_mm, dr_mm)
        if inject_fault_at_s is not None and not fault_injected:
            pre_fault_max_dr_mm = max(pre_fault_max_dr_mm, dr_mm)
        if slip_time_s is None and dr_mm > TEST_A_SLIP_THRESHOLD_MM:
            slip_time_s = t_s

        if inject_fault_at_s is not None and step_idx % substeps == 0:
            t_trace_ms.append(round(t_s * 1000.0, 2))
            dr_trace_mm.append(round(dr_mm, 4))
            fvac_trace_n.append(round(f_down, 4))
            s5_trace_flag.append(1 if vac_state.s5_fault_detected else 0)

    sim.stop()
    sim.clear_instance()

    slipped = max_dr_mm > TEST_A_SLIP_THRESHOLD_MM
    out: dict[str, Any] = {
        "a_cmd_m_s2": a_lat_m_s2,
        "a_achieved_m_s2": round(a_lat_m_s2, 4),
        "vacuum_on": vacuum_on,
        "pad_colliders": "merged hull" if unified_pad_patch else "3 separate pads",
        "f_vac_n": round((vacuum_spec or DEFAULT_VACUUM_SPEC).max_hold_force_n, 4) if vacuum_on else 0.0,
        "max_dr_mm": round(max_dr_mm, 5),
        "final_dr_mm": round(final_dr_mm, 5),
        "slipped": slipped,
        "slip_time_s": None if slip_time_s is None else round(slip_time_s, 4),
    }
    if inject_fault_at_s is not None:
        out.update(
            {
                "fault_injected_at_s": inject_fault_at_s,
                "pre_fault_max_dr_mm": round(pre_fault_max_dr_mm, 5),
                "s5_detect_time_s": None if s5_detect_time_s is None else round(s5_detect_time_s, 4),
                "s5_detect_ms": None if s5_detect_latency_ms is None else round(s5_detect_latency_ms, 3),
                "post_fault_slipped": slipped and (slip_time_s is not None and slip_time_s > inject_fault_at_s),
                "trace_t_ms": t_trace_ms,
                "trace_dr_mm": dr_trace_mm,
                "trace_fvac_n": fvac_trace_n,
                "trace_s5_flag": s5_trace_flag,
            }
        )
    return out


# Docked-tool prims with a ``dockState`` variant; Test C selects "empty" (a PRS hand-off needs the dock EMPTY,
# PRS-DCK-R15). The variant replaces the Phase 2 workaround that deleted the prim.
PRS_DOCKED_TOOL_PRIMS: list[str] = ["/World/Units/PRS_T1S"]
# Mechanisms opened for Test C with their colliders switched off. Empty since MCORE-270 Step 0: the CUR-HOT lid
# turns about its C10 pin (twin.yaml hinge_offset) and strokes 0..85 deg with colliders on (verify_mechanisms.py).
NONCOLLIDING_OPEN_MECHANISMS: tuple[str, ...] = ()


def _footprint_grid_local_m(step_m: float = 0.001, r_max_m: float = 0.0490) -> np.ndarray:
    """Ray grid over the wafer footprint in the wafer frame (flat at +Y 47.29 mm excluded)."""
    n = int(math.ceil(r_max_m / step_m))
    ax = np.arange(-n, n + 1, dtype=float) * step_m
    gx, gy = np.meshgrid(ax, ax)
    pts = np.stack([gx.ravel(), gy.ravel()], axis=1)
    keep = (np.hypot(pts[:, 0], pts[:, 1]) <= r_max_m) & (pts[:, 1] <= WAFER_100MM.flat_dist_m - 0.0005)
    return pts[keep]


def _raycast_footprint(
    sq, centre_xy: tuple[float, float], yaw_rad: float, z0: float, direction: float, max_dist: float
) -> tuple[float | None, str | None, int]:
    """Cast vertical rays from z0 over the wafer footprint; return nearest hit z, its prim path and hit count."""
    c, s_ = math.cos(yaw_rad), math.sin(yaw_rad)
    best_z: float | None = None
    best_path: str | None = None
    hits = 0
    for lx, ly in _footprint_grid_local_m():
        x = centre_xy[0] + c * lx - s_ * ly
        y = centre_xy[1] + s_ * lx + c * ly
        hit = sq.raycast_closest((float(x), float(y), float(z0)), (0.0, 0.0, float(direction)), float(max_dist))
        if not hit["hit"]:
            continue
        hits += 1
        z_hit = float(hit["position"][2])
        if best_z is None or (direction < 0 and z_hit > best_z) or (direction > 0 and z_hit < best_z):
            best_z = z_hit
            best_path = str(hit.get("collision", hit.get("rigidBody", "")))
    return best_z, best_path, hits


def _run_test_c_chucks(
    usd_ctx,
    cell_usd: Path,
    manifest: dict[str, Any],
    solver: PhysxSolverSpec,
    collision_thickness_m: float,
) -> dict[str, Any]:
    """Test C: seat the 100 mm wafer on every hand-off seat in placements.yaml, in mcore_cell.usd.

    For each seat (``load_handoff_seats``: WIO-CAS slots 1-5, WIO-PAL, CTS-SPN, WET-BNC, CUR-HOT, PRS-CHK):
      1. Raycast down over the wafer footprint (1 mm grid) on the live USD colliders: the support top ``z_sup``
         under the wafer, compared with the placements.yaml seat height ``z_s``.
      2. Raycast up from the real wafer top: the lowest overhead collider, compared with the approach height
         ``A`` plus the wafer collision hull (false-collision check for the thick hull).
      3. Drop the wafer 0.20 mm above ``z_sup`` at 5 mm/s and measure steady penetration below ``z_sup``,
         lateral shift, tilt and z jitter.
    """
    from isaacsim.core.api import SimulationContext
    from isaacsim.core.prims import RigidPrim, SingleArticulation
    from omni.physx import get_physx_scene_query_interface
    from pxr import Usd, UsdPhysics

    spec = load_cell_spec()
    seats = load_handoff_seats(spec.repo_root)
    mat_spec = make_wafer_peek_material(PEEK_STATIC_FRICTION_NOMINAL, dynamic_ratio=PEEK_DYNAMIC_FRICTION_RATIO)
    cas_backoff = repo_constant(CAS_PARAMS_REL, "PLACE_BACKOFF", spec.repo_root)

    results: list[dict[str, Any]] = []
    dt = solver.physics_dt_s
    ctrl_dt = solver.control_dt_s

    for seat in seats:
        st_name = seat.station
        heading = math.radians(seat.heading_deg)
        sx, sy = seat.xy_m
        if st_name == "WIO-CAS":
            # A returned wafer is set down PLACE_BACKOFF short of the stop pins (cas_params.py), along -heading.
            sx -= cas_backoff.value * 1e-3 * math.cos(heading)
            sy -= cas_backoff.value * 1e-3 * math.sin(heading)
        z_s = seat.z_s_m
        yaw_rad = math.radians(seat.heading_deg - 90.0)
        R_yaw = axis_angle_to_rot((0.0, 0.0, 1.0), yaw_rad)
        q_yaw = rot_to_quat_wxyz(R_yaw)

        assert usd_ctx.open_stage(str(cell_usd.resolve()))
        stage = usd_ctx.get_stage()
        _configure_physx_scene(stage, solver, scene_path="/World/PhysicsScene")
        phys_mat = _create_physics_material(stage, "/World/PhysicsMaterials/ChuckContact", mat_spec)

        hidden = ["/World/Arm", "/World/Wafer", "/World/Units/PRS_CHK/WAFER"]
        # PRS-DCK design.md:157 (PRS-DCK-R15, owner decision 30): a PRS wafer hand-off starts only with the dock
        # EMPTY. The docked tool's in-use pose has its stylus tip on the focal plane (= a wafer top at focus).
        for tpath in PRS_DOCKED_TOOL_PRIMS:
            tprim = stage.GetPrimAtPath(tpath)
            if tprim and tprim.GetVariantSets().HasVariantSet("dockState"):
                tprim.GetVariantSets().GetVariantSet("dockState").SetVariantSelection("empty")
            elif tprim and st_name == "PRS-CHK":
                hidden.append(tpath)  # USD exported before MCORE-270 (no variant)
        for ppath in hidden:
            p = stage.GetPrimAtPath(ppath)
            if p:
                p.SetActive(False)
        # Phase 1 had the CUR-HOT lid on the wrong hinge axis (it diverged at 85 deg with colliders on); fixed in
        # MCORE-270 Step 0, so this list is empty and every lid keeps its colliders.
        for art_key in NONCOLLIDING_OPEN_MECHANISMS:
            mover = stage.GetPrimAtPath(manifest["articulations"][art_key]["mover_prim"])
            for p in Usd.PrimRange(mover):
                if p.HasAPI(UsdPhysics.CollisionAPI):
                    UsdPhysics.CollisionAPI(p).GetCollisionEnabledAttr().Set(False)

        unit_prim = stage.GetPrimAtPath(f"/World/Units/{st_name.replace('-', '_')}")
        assert unit_prim and unit_prim.IsValid(), f"Missing station prim for {st_name}"
        for p in Usd.PrimRange(unit_prim):
            if p.HasAPI(UsdPhysics.CollisionAPI):
                _bind_physics_material(p, phys_mat, mat_spec)

        # Wafer parked 2 m outside the cell while the support and overhead are raycast
        _add_wafer_prim(
            stage,
            "/World/TestWafer",
            make_transform(R_yaw, (sx + 2.0, sy, z_s)),
            phys_mat,
            mat_spec,
            solver,
            collision_thickness_m=collision_thickness_m,
        )

        sim = SimulationContext(physics_dt=dt, rendering_dt=ctrl_dt, stage_units_in_meters=1.0)
        sim.initialize_physics()
        mech_arts: dict[str, SingleArticulation] = {}
        for art_spec in spec.articulations:
            mroot = manifest["articulations"][art_spec.key]["articulation_root"]
            mech_arts[art_spec.key] = SingleArticulation(prim_path=mroot, name=f"chk_{seat.label}_{art_spec.key}")
        wafer_view = RigidPrim(prim_paths_expr="/World/TestWafer", name=f"wafer_chk_{seat.label}")
        sim.reset()
        wafer_view.initialize()
        for art_spec in spec.articulations:
            mart = mech_arts[art_spec.key]
            mart.initialize()
            cmd = (
                float(np.linalg.norm(art_spec.translate_mm) * 1e-3)
                if art_spec.joint_type == "prismatic"
                else math.radians(float(art_spec.rotate_y_deg))
            )
            mart.set_joint_positions(np.array([cmd], dtype=float))
            mart.set_joint_velocities(np.array([0.0], dtype=float))
            mart._articulation_view.set_joint_position_targets(np.array([[cmd]], dtype=float))
        sim.physics_sim_view.update_articulations_kinematic()
        for _ in range(4):
            sim.step(render=False)

        sq = get_physx_scene_query_interface()
        z_sup, sup_path, sup_hits = _raycast_footprint(sq, (sx, sy), yaw_rad, z_s + 0.003, -1.0, 0.030)
        wafer_top_real = (z_sup if z_sup is not None else z_s) + WAFER_100MM.thickness_m
        z_over, over_path, _ = _raycast_footprint(sq, (sx, sy), yaw_rad, wafer_top_real + 1e-5, 1.0, 0.200)
        assert z_sup is not None, f"{seat.label}: no support collider under the wafer footprint"
        support_vs_zs_mm = (z_sup - z_s) * 1000.0
        overhead_gap_mm = None if z_over is None else (z_over - z_sup) * 1000.0
        need_mm = seat.approach_mm + collision_thickness_m * 1000.0
        need_real_mm = seat.approach_mm + WAFER_100MM.thickness_m * 1000.0

        # Drop 0.20 mm above the measured support at -5 mm/s (final speed class)
        wafer_view.set_world_poses(
            positions=np.array([[sx, sy, z_sup + 0.00020]], dtype=float),
            orientations=np.array([[q_yaw[0], q_yaw[1], q_yaw[2], q_yaw[3]]], dtype=float),
        )
        wafer_view.set_linear_velocities(np.array([[0.0, 0.0, -0.005]], dtype=float))
        wafer_view.set_angular_velocities(np.array([[0.0, 0.0, 0.0]], dtype=float))

        z_series_mm: list[float] = []
        lat_series_mm: list[float] = []
        tilt_series_deg: list[float] = []
        for _ in range(int(round(0.40 / dt))):
            sim.step(render=False)
            wp, wq = wafer_view.get_world_poses()
            pos = np.asarray(wp[0], float)
            R_w = quat_wxyz_to_rot(np.asarray(wq[0], float))
            z_series_mm.append((pos[2] - z_sup) * 1000.0)
            lat_series_mm.append(math.hypot(pos[0] - sx, pos[1] - sy) * 1000.0)
            tilt_series_deg.append(math.degrees(math.acos(max(-1.0, min(1.0, float(R_w[2, 2]))))))
        sim.stop()
        sim.clear_instance()

        tail = z_series_mm[-60:]
        steady_z_err_mm = float(np.mean(tail))
        steady_pen_mm = max(0.0, -steady_z_err_mm)
        max_pen_mm = max(0.0, -float(np.min(z_series_mm)))
        z_jitter_rms_mm = float(np.std(tail))
        steady_lat_shift_mm = float(np.mean(lat_series_mm[-60:]))
        max_lat_bounce_mm = float(np.max(lat_series_mm))
        steady_tilt_deg = float(np.mean(tilt_series_deg[-60:]))
        overhead_ok = overhead_gap_mm is None or overhead_gap_mm > need_mm

        ok = (
            steady_pen_mm < TEST_C_MAX_PENETRATION_MM
            and max_lat_bounce_mm < TEST_C_MAX_LATERAL_SHIFT_MM
            and steady_lat_shift_mm < TEST_C_MAX_LATERAL_SHIFT_MM
            and abs(steady_z_err_mm) < 0.15
        )
        print(
            f"[Test C] {seat.label:15s}: z_sup-z_s={support_vs_zs_mm:+.3f} mm ({sup_hits} hits, {sup_path}), "
            f"pen={steady_pen_mm:.5f} (max {max_pen_mm:.5f}), lat={steady_lat_shift_mm:.5f} (max "
            f"{max_lat_bounce_mm:.5f}), tilt={steady_tilt_deg:.4f} deg, z_rms={z_jitter_rms_mm:.6f}, "
            f"overhead={overhead_gap_mm} mm vs A+hull {need_mm:.3f} ({over_path}) -> {'PASS' if ok else 'FAIL'}",
            flush=True,
        )
        results.append(
            {
                "station": st_name,
                "seat": seat.label,
                "slot": seat.slot,
                "heading_deg": seat.heading_deg,
                "approach_mm": seat.approach_mm,
                "seat_source": seat.source,
                "seat_xyz_deck_m": [round(sx, 5), round(sy, 5), round(z_s, 5)],
                "support_z_deck_m": round(z_sup, 6),
                "support_minus_zs_mm": round(support_vs_zs_mm, 4),
                "support_prim": sup_path,
                "support_ray_hits": sup_hits,
                "overhead_gap_mm": None if overhead_gap_mm is None else round(overhead_gap_mm, 3),
                "overhead_prim": over_path,
                "overhead_needed_hull_mm": round(need_mm, 3),
                "overhead_needed_real_mm": round(need_real_mm, 3),
                "overhead_ok": overhead_ok,
                "steady_z_offset_mm": round(steady_z_err_mm, 5),
                "steady_penetration_mm": round(steady_pen_mm, 5),
                "max_penetration_mm": round(max_pen_mm, 5),
                "steady_lateral_shift_mm": round(steady_lat_shift_mm, 5),
                "max_lateral_bounce_mm": round(max_lat_bounce_mm, 5),
                "steady_tilt_deg": round(steady_tilt_deg, 5),
                "z_jitter_rms_mm": round(z_jitter_rms_mm, 6),
                "passed": ok,
            }
        )

    passed_count = sum(1 for r in results if r["passed"])
    stations = sorted({r["station"] for r in results})
    return {
        "seats_tested": len(results),
        "chucks_tested": len(stations),
        "stations": stations,
        "chucks_passed": sum(
            1 for st in stations if all(r["passed"] for r in results if r["station"] == st)
        ),
        "seats_passed": passed_count,
        "max_steady_penetration_mm": round(max(r["steady_penetration_mm"] for r in results), 5),
        "max_release_lateral_shift_mm": round(
            max(max(r["steady_lateral_shift_mm"], r["max_lateral_bounce_mm"]) for r in results), 5
        ),
        "all_overhead_ok": all(r["overhead_ok"] for r in results),
        "passed": passed_count == len(results) and len(stations) >= TEST_C_MIN_CHUCKS,
        "chucks": results,
    }


def _generate_plot(report: dict[str, Any], out_png: Path) -> int:
    """Generate lightweight (< 500 KB) 3-panel quantitative validation figure."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    plt.rcParams.update(
        {
            "font.size": 9.5,
            "axes.grid": True,
            "grid.alpha": 0.25,
            "axes.spines.top": False,
            "axes.spines.right": False,
        }
    )

    fig, axes2d = plt.subplots(2, 2, figsize=(12.8, 8.6), dpi=120)
    axes = axes2d.ravel()

    # Panel 1: Test A - Measured vs theoretical arctan(mu_s) with +/- 0.5 deg band
    ax = axes[0]
    mu_line = np.linspace(0.17, 0.38, 100)
    th_line = np.degrees(np.arctan(mu_line))
    ax.fill_between(mu_line, th_line - 0.5, th_line + 0.5, color="#3b82f6", alpha=0.16, label="±0.50° pass band")
    ax.plot(mu_line, th_line, color="#1d4ed8", lw=2.0, label=r"Theory $\theta_{\mathrm{crit}}=\arctan(\mu_s)$")
    ta_cases = report["test_a_tilt_slide"]["cases"]
    mus = [c["mu_s"] for c in ta_cases]
    meas = [c["measured_slip_deg"] for c in ta_cases]
    ax.scatter(mus, meas, s=68, color="#dc2626", zorder=5, label="PhysX 5 measured (3 pads, mu_d = mu_s)")
    draft = report["test_a_tilt_slide"]["first_draft_model"]
    ax.scatter(
        [c["mu_s"] for c in draft],
        [c["measured_slip_deg"] for c in draft],
        s=40,
        marker="x",
        color="#6b7280",
        zorder=4,
        label="First draft (merged pads, mu_d = 0.85 mu_s)",
    )
    for c in ta_cases:
        ax.annotate(
            f"{c['measured_slip_deg']:.2f}°\n({c['angle_err_deg']:+.2f}°)",
            (c["mu_s"], c["measured_slip_deg"]),
            textcoords="offset points",
            xytext=(0, -26),
            ha="center",
            fontsize=8.2,
            color="#991b1b",
        )
    ax.set_title("Test A: Inclined-Plane Slip (F_vac = 0)")
    ax.set_xlabel(r"Static friction $\mu_s$ (ESD-PEEK / Si)")
    ax.set_ylabel("Tilt angle at slip onset [deg]")
    ax.set_xlim(0.175, 0.375)
    ax.set_ylim(9.0, 21.5)
    ax.legend(loc="upper left", fontsize=8.0, frameon=True)

    # Panel 2: Test B - Lateral acceleration impulse (Vacuum OFF vs Vacuum ON)
    ax = axes[1]
    tb = report["test_b_lateral_impulse"]
    a_vals = [c["a_cmd_m_s2"] for c in tb["vacuum_off"]["sweep"]]
    dr_off = [c["max_dr_mm"] for c in tb["vacuum_off"]["sweep"]]
    dr_on = [c["max_dr_mm"] for c in tb["vacuum_on"]["sweep"]]
    x = np.arange(len(a_vals))
    w = 0.36
    ax.bar(x - w / 2, dr_off, width=w, color="#ef4444", alpha=0.85, label="Regime 1: F_vac = 0 N")
    ax.bar(x + w / 2, dr_on, width=w, color="#10b981", alpha=0.90, label="Regime 2: F_vac = 1.59 N")
    ax.set_yscale("symlog", linthresh=0.01)
    ax.axhline(TEST_A_SLIP_THRESHOLD_MM, color="#374151", ls="--", lw=1.2, label="Slip threshold (0.20 mm)")
    crit_x = 2.0 + (tb["a_crit_theory_m_s2"] - 1.5) / 0.5
    ax.axvline(crit_x, color="#1d4ed8", ls=":", lw=1.6, label=f"a_crit = {tb['a_crit_theory_m_s2']:.3f} m/s²")
    ax.set_xticks(x)
    ax.set_xticklabels([f"{a:.1f}" for a in a_vals])
    ax.set_title("Test B: Lateral Impulse Slip (μ_s = 0.20)")
    ax.set_xlabel("Fork lateral acceleration [m/s²]")
    ax.set_ylabel("Peak in-plane wafer slip Δr [mm]")
    ax.legend(loc="upper left", fontsize=7.8, frameon=True)

    # Panel 3: Test B - Mid-acceleration vacuum failure transient & 8 ms S5 fault detection
    ax = axes[2]
    flt = tb["vacuum_failure_fault"]
    t_ms = np.array(flt["trace_t_ms"], dtype=float)
    dr_mm = np.array(flt["trace_dr_mm"], dtype=float)
    fvac_n = np.array(flt["trace_fvac_n"], dtype=float)
    t_flt_ms = flt["fault_injected_at_s"] * 1000.0
    t_s5_ms = flt["s5_detect_time_s"] * 1000.0

    ax.plot(t_ms, fvac_n, color="#0284c7", lw=2.0, label="F_vac [N]")
    ax.axvline(t_flt_ms, color="#f59e0b", ls="--", lw=1.4, label=f"Seal loss ({t_flt_ms:.0f} ms)")
    ax.axvline(t_s5_ms, color="#dc2626", ls="-.", lw=1.5, label=f"S5 fault (+{flt['s5_detect_ms']:.1f} ms)")
    ax.set_xlabel("Time [ms]")
    ax.set_ylabel("Vacuum hold force F_vac [N]", color="#0284c7")
    ax.tick_params(axis="y", labelcolor="#0284c7")
    ax.set_ylim(-0.1, 1.85)

    ax2 = ax.twinx()
    ax2.spines["top"].set_visible(False)
    ax2.plot(t_ms, dr_mm, color="#b91c1c", lw=1.8, label="Wafer slip Δr [mm]")
    ax2.set_ylabel("Wafer slip Δr [mm]", color="#b91c1c")
    ax2.tick_params(axis="y", labelcolor="#b91c1c")
    ax.set_title(f"Test B Fault: Seal Loss at {flt['a_cmd_m_s2']:.1f} m/s² (S5 delay = model parameter)")

    lines1, labels1 = ax.get_legend_handles_labels()
    lines2, labels2 = ax2.get_legend_handles_labels()
    ax.legend(lines1 + lines2, labels1 + labels2, loc="upper left", fontsize=7.5, frameon=True)

    # Panel 4: slip-onset study (tan(theta_slip) / mu_s per variant)
    ax = axes[3]
    study = report["test_a_tilt_slide"]["onset_study"]
    labels = [c["label"].replace(", ", "\n", 1) for c in study]
    vals = [c["tan_onset_over_mu_s"] or 0.0 for c in study]
    colors = ["#10b981" if abs(v - 1.0) <= 0.02 else "#f59e0b" for v in vals]
    y = np.arange(len(study))
    ax.barh(y, vals, color=colors)
    ax.axvline(1.0, color="#1d4ed8", ls=":", lw=1.4, label="Coulomb: tan(theta) = mu_s")
    for yi, v in zip(y, vals):
        ax.text(v + 0.003, yi, f"{v:.3f}", va="center", fontsize=7.8)
    ax.set_yticks(y)
    ax.set_yticklabels(labels, fontsize=7.0)
    ax.invert_yaxis()
    ax.set_xlim(0.8, 1.06)
    ax.set_xlabel("tan(theta at 0.2 mm slip) / mu_s   (mu_s = 0.20)")
    ax.set_title("Slip-onset study: onset follows mu_d")
    ax.legend(loc="lower right", fontsize=7.5)

    fig.suptitle(
        "MCORE-264 Phase 2 · PhysX 5 wafer-on-fork contact & vacuum validation "
        "(RBPC, dt = 1/480 s, 1.0 mm hull, 3 separate pads, wafer 9.6 g)",
        fontsize=10.4,
        fontweight="bold",
        y=0.99,
    )
    fig.tight_layout(rect=(0.0, 0.0, 1.0, 0.94))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, format="png", dpi=130)
    plt.close(fig)

    from PIL import Image

    img = Image.open(out_png).convert("RGB")
    img.save(out_png, format="PNG", optimize=True, compress_level=9)
    sz = out_png.stat().st_size
    if sz > 480_000:
        img.quantize(colors=256, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE).save(
            out_png, format="PNG", optimize=True, compress_level=9
        )
        sz = out_png.stat().st_size
    return sz


def _f(v: Any, fmt: str = ".3f") -> str:
    return "n/a" if v is None else format(v, fmt)


def _format_markdown(report: dict[str, Any]) -> str:
    sol = report["solver"]
    wf = report["wafer_calibration"]
    ta = report["test_a_tilt_slide"]
    tb = report["test_b_lateral_impulse"]
    tc = report["test_c_chuck_seating"]
    act = report["actuator_summary"]
    clr = wf["clearances"]
    flt = tb["vacuum_failure_fault"]
    vo = tb["vacuum_off"]
    von = tb["vacuum_on"]
    lines = [
        "# Phase 2 · PhysX 5 Wafer-on-Fork Contact, Vacuum Retention & B601-DM Dynamics Validation",
        "",
        "- **Plane:** [MCORE-264](https://plane.raybello.com/voltpak/browse/MCORE-264/) (SW-ORC) · Epic: "
        "[MCORE-261](https://plane.raybello.com/voltpak/browse/MCORE-261/)",
        f"- **Timestamp (UTC):** `{report['timestamp_utc']}` · **Git SHA (run base):** `{report['mcore_git_sha']}`",
        f"- **Generated by:** `scripts/verify_p2_physics.py` on RBPC (Isaac Sim 5.1, RTX 5070 Ti), "
        f"{report['elapsed_s']:.0f} s · **Overall result:** **{'PASS' if report['passed'] else 'FAIL'}**",
        "",
        "All numbers below are measured by the script from the live PhysX scene unless marked *model parameter*. "
        "Section 6 traces every input number to its source file and line.",
        "",
        "## 1. Solver, contact model and wafer collider",
        "",
        f"- **Solver:** PhysX 5 TGS, GPU dynamics + GPU broadphase, `physics_dt = 1/{round(1 / sol['physics_dt_s'])} s`"
        " (validation; training default 1/240 s), "
        f"`min_position_iteration_count = {sol['min_position_iteration_count']}`, "
        f"`min_velocity_iteration_count = {sol['min_velocity_iteration_count']}`, CCD on, stabilization on, "
        f"`cfm_scale = {sol['cfm_scale']}`, external forces applied every iteration.",
        "- **Contact material:** friction and restitution combine `min`, restitution 0, patch friction with torsional "
        "patch radius 2.0 mm, `contact_offset = 0.5 mm`, `rest_offset = 0`.",
        f"- **Wafer:** Ø100 mm, visual mesh 0.525 mm, mass **{wf['mass_g']:.1f} g** (`wee_params.WAFER_MASS_G`, "
        f"ICD-03 3.1), thin-disk inertia `Ixx = Iyy = {wf['inertia_diag_kg_m2'][0]:.3e}`, "
        f"`Izz = {wf['inertia_diag_kg_m2'][2]:.3e} kg·m²`.",
        f"- **Pads:** {wf['pad_colliders']} (WEE-P01..P03, `fork_cache.npz` from the ARM-WEE CAD), each its own "
        "convex collider. The first draft merged them into one hull (a solid triangle under the wafer); that is gone.",
        f"- **Wafer collision hull: {wf['collision_thickness_mm']:.3f} mm**, bottom face at the real wafer underside, "
        "grown upward only. It is for contact dynamics only: the P3 clearance engine must use the true 0.525 mm "
        "(0.550 mm max) wafer.",
        "",
        "### 1.1 Why the hull is 1.0 mm: settle ablation on the fork (0.2 s, mu_s 0.25)",
        "",
        "| Pad colliders | Hull thickness [mm] | Steady `z` [mm] | `z` RMS [mm] | Falls through / sinks? |",
        "|---|---:|---:|---:|---|",
    ]
    for r in wf["ablation"].values():
        lines.append(
            f"| {r['pad_colliders']} | `{r['collision_thickness_mm']:.3f}` | `{r['steady_z_mm']:+.5f}` | "
            f"`{r['z_jitter_rms_mm']:.6f}` | {'**YES**' if r['tunneled'] else 'no'} |"
        )
    lines += [
        "",
        "Hulls of 0.70 mm and thinner fail on 3 separate pads; 0.80 mm and thicker hold. The wafer does not tunnel: "
        "it falls freely from the first step, i.e. no contact is generated at all. The threshold matches PhysX's "
        "convex-cooking plane tolerance (`PxCookingParams::planeTolerance` 0.0007 × tolerance length 1 m = 0.7 mm), "
        "so a thinner hull is cooked flat. The merged pad hull held even at 0.525 mm, which is why the first draft "
        "needed both changes together; only the thickness is needed. 1.0 mm keeps a 0.2 mm margin over the "
        "threshold and adds the least false volume above the wafer.",
        "",
        "### 1.2 Can the thicker hull hide or invent a collision? (point 1 of the review)",
        "",
        "The hull grows only upward from the real underside, so it cannot hide a contact under the wafer (pads, "
        "buttons, pins, chucks). It can only invent one above the wafer. Every place something passes close above "
        "a wafer:",
        "",
        "| Where (source) | Real wafer (0.550 max) [mm] | 1.0 mm hull [mm] | Real − tol [mm] | Hull − tol [mm] |",
        "|---|---:|---:|---:|---:|",
        f"| WIO-CAS: lifted wafer at hover Z_s + 2 under the shelf above (cas_calcs B) | "
        f"`{clr['lifted_wafer_to_shelf_above']['real_mm']:.2f}` | "
        f"`{clr['lifted_wafer_to_shelf_above']['hull_mm']:.2f}` | "
        f"`{clr['lifted_wafer_to_shelf_above']['real_with_tol_mm']:.2f}` | "
        f"`{clr['lifted_wafer_to_shelf_above']['hull_with_tol_mm']:.2f}` |",
        f"| WIO-CAS: empty paddle (tine bottom Z_s − 6) over the wafer in the slot below (cas_calcs B) | "
        f"`{clr['paddle_entry_to_wafer_below']['real_mm']:.2f}` | "
        f"`{clr['paddle_entry_to_wafer_below']['hull_mm']:.2f}` | "
        f"`{clr['paddle_entry_to_wafer_below']['real_with_tol_mm']:.2f}` | "
        f"`{clr['paddle_entry_to_wafer_below']['hull_with_tol_mm']:.2f}` |",
        "",
        f"WIO-CAS is the designed 5-slot carrier at **10 mm pitch** (`cas_params.PITCH`), seats z 180–220 above the "
        f"deck; the first draft's '9.52 mm alternate-slot pitch' was the ICD-03 cassette, not the built carrier. "
        f"Tolerance {clr['tolerance_mm']:.2f} mm = arm z repeatability 0.2 + 1° paddle tilt over 62 mm "
        f"(`{clr['tolerance_source']}`). With the 2.0 mm hull of the first draft the paddle-over-wafer case drops "
        "to 0.72 mm after tolerance. Station overheads (lids, dock bar) are measured from the USD in Test C "
        "(section 4): every one clears approach height + 1.0 mm hull.",
        "",
        "## 2. Test A · Tilt-slide (0 → 20° at 0.5°/s, F_vac = 0, 3 separate pads, mu_d = mu_s)",
        "",
        f"- **Result:** **{ta['levels_passed']}/{ta['levels_total']} PASS** · max `|θ_meas − arctan(μ_s)|` = "
        f"**`{ta['max_abs_angle_err_deg']:.3f}°`** (limit `≤ {ta['max_allowed_err_deg']:.2f}°`). μ_s sweep = "
        "`wee_params.MU_PEEK_SI` (0.20 / 0.25 / 0.35).",
        "",
        "| `μ_s` | Theory `arctan(μ_s)` [deg] | Measured slip (Δr > 0.2 mm) [deg] | Error [deg] | Predicted "
        "detection lag [deg] | Creep > 0.01 mm from [deg] | Settle `z` RMS [mm] | Status |",
        "|---:|---:|---:|---:|---:|---:|---:|---|",
    ]
    for c in ta["cases"]:
        lines.append(
            f"| `{c['mu_s']:.2f}` | `{c['theory_crit_deg']:.3f}` | `{_f(c['measured_slip_deg'])}` | "
            f"`{_f(c['angle_err_deg'], '+.3f')}` | `+{c['predicted_detection_lag_deg']:.3f}` | "
            f"`{_f(c['creep_onset_deg'])}` | `{c['settle_z_jitter_rms_mm']:.6f}` | "
            f"**{'PASS' if c['passed'] else 'FAIL'}** |"
        )
    lines += [
        "",
        "Before/after on the same sweep, first-draft model (merged pad hull, 2.0 mm hull, mu_d = 0.85 mu_s):",
        "",
        "| `μ_s` | Theory [deg] | First draft [deg] | Error [deg] | This model [deg] | Error [deg] |",
        "|---:|---:|---:|---:|---:|---:|",
    ]
    for c_new, c_old in zip(ta["cases"], ta["first_draft_model"]):
        lines.append(
            f"| `{c_new['mu_s']:.2f}` | `{c_new['theory_crit_deg']:.3f}` | `{_f(c_old['measured_slip_deg'])}` | "
            f"`{_f(c_old['angle_err_deg'], '+.3f')}` | `{_f(c_new['measured_slip_deg'])}` | "
            f"`{_f(c_new['angle_err_deg'], '+.3f')}` |"
        )
    lines += [
        "",
        "### 2.1 Cause of the early slip in the first draft (point 2 of the review)",
        "",
        "Slip-onset study at μ_s = 0.20 (theory 11.310°), one variable at a time:",
        "",
        "| Variant | Slip at [deg] | Error [deg] | `tan(θ)/μ_s` | Creep > 0.01 mm from [deg] |",
        "|---|---:|---:|---:|---:|",
    ]
    for c in ta["onset_study"]:
        lines.append(
            f"| {c['label']} | `{_f(c['measured_slip_deg'])}` | `{_f(c['angle_err_deg'], '+.3f')}` | "
            f"`{_f(c['tan_onset_over_mu_s'], '.3f')}` | `{_f(c['creep_onset_deg'])}` |"
        )
    lines += [
        "",
        "**Cause.** The onset follows μ_d, not μ_s: with μ_d = 0.85 μ_s the wafer lets go at `tan θ ≈ 0.86–0.88 μ_s`, "
        "with 0.95 at ≈ 0.96, with 1.00 at ≈ 1.00. PhysX static friction is not perfectly rigid: from about 90 % "
        "of the friction cone the contact creeps (micrometres, column 'creep'), and a creeping patch is treated as "
        "sliding and gets μ_d. Unequal pad loads are not the cause (CoM at the pad centroid gives the same result), "
        "and the merged hull is not a fix: it adds its own early bias (−0.24° even with μ_d = μ_s) "
        "and only happened to "
        "offset part of the μ_d effect in the first draft (0.97 μ_s). "
        "The detection threshold and ramp add a small *late* bias: on a 0.5°/s ramp the wafer needs "
        "`+0.12°` past the limit to travel 0.2 mm (column 'predicted lag'), measured `+0.04…+0.10°`; on a 0.1°/s "
        "ramp creep reaches 0.2 mm slightly *before* the limit.",
        "",
        "**Fix.** The model uses μ_d = μ_s (no source exists for PEEK/Si μ_d; "
        "`physics_spec.PEEK_DYNAMIC_FRICTION_RATIO`), "
        "so the simulated onset is the Coulomb limit the ARM-WEE and ARM-INT calcs use. Domain randomisation spans "
        "μ_d/μ_s = 0.85…1.0.",
        "",
        "**Safety direction.** The onset is within −0.18…+0.10° (−1.6…+0.9 % in μ) of Coulomb, early on slow "
        "ramps; with μ_d < μ_s the sim slips "
        "earlier than Coulomb, i.e. it is **conservative** for 'the wafer never slips'. After slip the sliding "
        "resistance is up to 15 % too high if the real μ_d is 0.85 μ_s, so slide *distances* after a slip are "
        "optimistic; any slip already fails the RL reward and ARM-INT-R03, so the onset is the number that matters.",
        "",
        f"## 3. Test B · Lateral acceleration and vacuum failure (μ_s = {tb['mu_s']:.2f}, 3 separate pads)",
        "",
        f"- **Friction only (F_vac = 0):** theory `a_crit = μ_s g = {tb['a_crit_theory_m_s2']:.4f} m/s²`; measured "
        f"onset **`{vo['measured_threshold_m_s2']:.4f} m/s²`** (**`{vo['threshold_err_pct']:+.2f} %`**, limit ±5 %). "
        f"First-draft model: `{vo['first_draft_model_threshold_m_s2']:.4f} m/s²` "
        f"(`{vo['first_draft_model_err_pct']:+.2f} %`).",
        f"- **Vacuum (F_vac = {von['f_vac_n']:.2f} N, applied at the pad centroid):** max Δr "
        f"`{von['max_dr_mm']:.5f} mm` over 0.5–2.5 m/s²; 5.0 m/s² stress `{von['stress_5mps2_dr_mm']:.5f} mm`; "
        f"5.0 m/s² with the slot-only lower-bound clamp ({von['f_vac_range_n'][0]:.2f} N) "
        f"`{von['stress_5mps2_slot_only_dr_mm']:.5f} mm`. Randomisation range "
        f"{von['f_vac_range_n'][0]:.2f}–{von['f_vac_range_n'][1]:.2f} N.",
        f"- **Vacuum failure at 2.5 m/s²:** pre-fault Δr `{flt['pre_fault_max_dr_mm']:.5f} mm`; single-pad seal loss "
        f"injected at {flt['fault_injected_at_s'] * 1000:.0f} ms; the S5 fault flag is raised "
        f"`{flt['s5_detect_ms']:.2f} ms` later. **This is a model parameter, not a result**: the vacuum model raises "
        "S5 8 ms after the fault (wee_calcs: 7.96 ms for one pad open, S5 0.35 m from U1), quantised to the "
        f"physics step. Manifold pressure collapses in 10 ms (placeholder); the wafer then slips "
        f"(final Δr `{flt['final_dr_mm']:.3f} mm`).",
        "",
        "| `a_lat` [m/s²] | F_vac = 0 max Δr [mm] | Slipped? | F_vac nominal max Δr [mm] | Slipped? |",
        "|---:|---:|---|---:|---|",
    ]
    for c_off, c_on in zip(vo["sweep"], von["sweep"]):
        lines.append(
            f"| `{c_off['a_cmd_m_s2']:.1f}` | `{c_off['max_dr_mm']:.5f}` | {'YES' if c_off['slipped'] else 'NO'} | "
            f"`{c_on['max_dr_mm']:.5f}` | {'YES' if c_on['slipped'] else 'NO'} |"
        )
    lines += ["", "Fine threshold sweep (F_vac = 0):", "", "| `a_lat` [m/s²] | `a/a_crit` | max Δr [mm] | Slipped? |",
              "|---:|---:|---:|---|"]
    for c in vo["fine_threshold_sweep"]:
        lines.append(
            f"| `{c['a_cmd_m_s2']:.4f}` | `{c['a_cmd_m_s2'] / tb['a_crit_theory_m_s2']:.3f}` | "
            f"`{c['max_dr_mm']:.5f}` | "
            f"{'YES' if c['slipped'] else 'NO'} |"
        )
    lines += [
        "",
        f"## 4. Test C · Seating on every wafer hand-off seat (`mcore_cell.usd`, {tc['seats_tested']} seats, "
        f"{tc['chucks_tested']} stations)",
        "",
        f"- **Result:** **{tc['seats_passed']}/{tc['seats_tested']} PASS** · max steady penetration "
        f"**`{tc['max_steady_penetration_mm']:.5f} mm`** (< 0.05), max lateral shift "
        f"**`{tc['max_release_lateral_shift_mm']:.5f} mm`** (< 0.10).",
        "- **Seat list:** every row of `placements.yaml` `handoffs:` (WIO-CAS slots 1–5, WIO-PAL, CTS-SPN, WET-BNC, "
        "CUR-HOT, PRS-CHK); the first draft missed WIO-PAL and tested only WIO-CAS slot 5. PRS-CHK `z_s` (TBD in "
        "placements) = PRS frame + PRS-CHK frame + chuck seat Z_s 12.075 (PRS-CHK design.md 2.1).",
        "- **Method:** raycast down on a 1 mm grid over the wafer footprint finds the support top `z_sup` on the live "
        "colliders; raycast up from the real wafer top finds the lowest overhead collider; the wafer is dropped "
        "0.20 mm above `z_sup` at 5 mm/s. WIO-CAS wafers are set down 3.0 mm short of the stop pins "
        "(`cas_params.PLACE_BACKOFF`).",
        "- **Scene state:** the PRS dock is EMPTY (PRS-T1S `dockState` variant `empty`; the `docked` in-use pose puts "
        "the stylus tip on the focal plane) for "
        "every seat: a PRS hand-off starts only with the dock EMPTY (PRS-DCK design.md, R15, owner decision "
        "30). Every lid and the shutter are open at full stroke **with colliders on**; the CUR-HOT lid turns about "
        "its C10 pin (`twin.yaml` `hinge_offset` 4.0 mm, MCORE-270 Step 0; Phase 2 had to switch its colliders off "
        "because the Phase 1 hinge axis drove the pan into the pin).",
        "",
        "| Seat | Support collider | `z_sup − z_s` [mm] | Steady pen. [mm] | Max lat. shift [mm] | Tilt [deg] | "
        "Overhead gap [mm] (collider) | Needed: A + hull [mm] | Status |",
        "|---|---|---:|---:|---:|---:|---|---:|---|",
    ]
    for r in tc["chucks"]:
        over = "none within 200 mm" if r["overhead_gap_mm"] is None else (
            f"`{r['overhead_gap_mm']:.2f}` ({str(r['overhead_prim']).rsplit('/', 1)[-1]})"
        )
        lines.append(
            f"| {r['seat']} | {str(r['support_prim']).rsplit('/', 1)[-1]} | `{r['support_minus_zs_mm']:+.3f}` | "
            f"`{r['steady_penetration_mm']:.5f}` | "
            f"`{max(r['steady_lateral_shift_mm'], r['max_lateral_bounce_mm']):.5f}` | "
            f"`{r['steady_tilt_deg']:.4f}` | {over} | `{r['overhead_needed_hull_mm']:.2f}` | "
            f"**{'PASS' if r['passed'] and r['overhead_ok'] else 'FAIL'}** |"
        )
    lines += [
        "",
        "## 5. reBot B601-DM actuator model",
        "",
        f"- **Effort limits (URDF verbatim):** `{act['effort_limits_nm']} N·m`.",
        f"- **Joint velocity cap:** `{act['operational_velocity_limits_rad_s'][0]:.4f} rad/s` (60°/s) on all joints, "
        "the SW-ORC value read from `mcore_orc/devices/arm.py`, so the RL env can never move joints faster than the "
        "orchestrator. URDF tags (50 / 200 rad/s) are unclamped vendor values.",
        f"- **TCP caps:** free `{act['tcp_speed_cap_wafer_mm_s']:.0f} mm/s`, corridor 20, final 5 mm/s (SW-ORC "
        "`SPEED_MM_S`); with a wafer ≤ 1.0 m/s², ≤ 10 m/s³ (ARM-INT design.md R03 row).",
        f"- **UNVERIFIED placeholders** (no source in the repo; P7 sim-to-real calibrates them): "
        f"{', '.join(f'`{p}`' for p in act['unverified_params'])}. Domain-randomisation scale ranges: "
        + ", ".join(f"`{k}` ×{v[0]}–{v[1]}" for k, v in act["dr_scale_ranges"].items())
        + ".",
        f"- **Control latency:** {act['control_latency_steps']} step · **Singularity monitor** (σ_min ≥ 0.10 m/rad): "
        f"transit hub `{act['hub_sigma_min_m_rad']:.4f}`, park `{act['park_sigma_min_m_rad']:.4f} m/rad`.",
        "",
        "## 6. Where every input number comes from",
        "",
        "| Quantity | Source (`file:line`) |",
        "|---|---|",
    ]
    for row in report["sources"]:
        lines.append(f"| {row['quantity']} | {row['source']} |")
    lines += [
        "",
        "## 7. Visual evidence",
        "",
        "- ![Test A, Test B and vacuum-failure plots](../img/p2_tilt_slip_validation.png)",
        "- ![Isaac Sim RTX close-up of the 100 mm wafer on the 3 ARM-WEE pads](../img/p2_wafer_fork_contact.png)",
        "",
    ]
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    os.environ.setdefault("CUDA_VISIBLE_DEVICES", "0")
    os.environ.setdefault("OMNI_KIT_ACCEPT_EULA", "YES")

    parser = argparse.ArgumentParser(description="Run Phase 2 PhysX 5 validation Tests A, B, and C (MCORE-264).")
    parser.add_argument("--usd-dir", type=Path, default=PACKAGE_ROOT / "outputs" / "usd")
    parser.add_argument("--manifest", type=Path, default=PACKAGE_ROOT / "benchmarks" / "p1_usd_manifest.json")
    parser.add_argument("--out-json", type=Path, default=PACKAGE_ROOT / "benchmarks" / "p2_physics_validation.json")
    parser.add_argument("--out-md", type=Path, default=PACKAGE_ROOT / "benchmarks" / "p2_physics_validation.md")
    parser.add_argument("--out-plot", type=Path, default=PACKAGE_ROOT / "img" / "p2_tilt_slip_validation.png")
    parser.add_argument(
        "--collision-thickness-mm",
        type=float,
        default=WAFER_COLLISION_THICKNESS_M * 1e3,
        help="Wafer collision hull thickness [mm], bottom face at the wafer underside (default 1.000 mm).",
    )
    parser.add_argument(
        "--render-only",
        action="store_true",
        help="Rebuild the Markdown report and plot from an existing --out-json (no simulation).",
    )
    args = parser.parse_args(argv)
    if args.render_only:
        report = json.loads(args.out_json.read_text(encoding="utf-8"))
        args.out_md.write_text(_format_markdown(report), encoding="utf-8")
        _generate_plot(report, args.out_plot.resolve())
        return 0 if report["passed"] else 1

    t0 = time.perf_counter()
    spec = load_cell_spec()
    manifest = json.loads(args.manifest.resolve().read_text(encoding="utf-8"))
    cell_usd = (args.usd_dir / "mcore_cell.usd").resolve()
    assert cell_usd.exists(), f"Required Phase 1 USD missing: {cell_usd}. Run scripts/export_isaac_usd.py first."
    fork_parts_fp = _load_fork_parts_fp_m(spec.repo_root)

    solver = HIGH_PRECISION_SOLVER_SPEC
    solver.validate()
    col_thick_m = args.collision_thickness_mm * 1e-3
    wafer_spec = WaferContactSpec(collision_thickness_m=col_thick_m)
    wafer_spec.validate()

    from isaaclab.app import AppLauncher

    app_launcher = AppLauncher({"headless": True})
    sim_app = app_launcher.app
    try:
        import omni.usd

        usd_ctx = omni.usd.get_context()

        # -------------------- Thin-Wafer Collision Disk Calibration Probe -----------------
        print("=== Running Thin-Wafer Collision Thickness Ablation ===", flush=True)
        ablation = _run_thin_wafer_ablation(usd_ctx, fork_parts_fp, solver)

        # -------------------- Test A: Inclined-Plane Static Tilt-Slide --------------------
        print("=== Running Test A: Inclined-Plane Static Tilt-Slide ===", flush=True)
        test_a_cases = [
            _run_test_a_single(usd_ctx, fork_parts_fp, solver, mu_s, collision_thickness_m=col_thick_m)
            for mu_s in PEEK_STATIC_FRICTION_SWEEP
        ]
        ta_passed = sum(1 for c in test_a_cases if c["passed"])
        ta_max_err = max(
            (c["abs_angle_err_deg"] if c["abs_angle_err_deg"] is not None else 999.0) for c in test_a_cases
        )
        # Same sweep with the first draft's model (merged pad hull, 2.0 mm hull, mu_d = 0.85 mu_s): before/after.
        test_a_draft = [
            _run_test_a_single(
                usd_ctx, fork_parts_fp, solver, mu_s, collision_thickness_m=0.002,
                unified_pad_patch=True, dynamic_ratio=0.85,
            )
            for mu_s in PEEK_STATIC_FRICTION_SWEEP
        ]

        # -------------------- Slip-onset study (cause of the early slip in the first draft) ----------
        print("=== Running slip-onset study ===", flush=True)
        mu_o = PEEK_STATIC_FRICTION_MIN
        pad_centroid_y = float(np.mean([pos[1] for _, pos in WEE_PADS_FP_M]))
        onset_variants: list[tuple[str, dict[str, Any]]] = [
            ("3 pads, mu_d = 1.00 mu_s, 0.5 deg/s (model)", {}),
            ("3 pads, mu_d = 0.95 mu_s", {"dynamic_ratio": 0.95}),
            ("3 pads, mu_d = 0.85 mu_s", {"dynamic_ratio": 0.85}),
            ("3 pads, mu_d = 0.85 mu_s, equal pad loads (CoM at pad centroid)",
             {"dynamic_ratio": 0.85, "com_offset_y_m": pad_centroid_y}),
            ("3 pads, mu_d = 1.00 mu_s, 0.1 deg/s", {"tilt_rate_deg_s": 0.1}),
            ("merged hull 2.0 mm, mu_d = 0.85 mu_s (first draft)",
             {"dynamic_ratio": 0.85, "unified_pad_patch": True, "thickness": 0.002}),
            ("merged hull 2.0 mm, mu_d = 1.00 mu_s", {"unified_pad_patch": True, "thickness": 0.002}),
        ]
        onset_study = []
        for label, kw in onset_variants:
            kw = dict(kw)
            th = kw.pop("thickness", col_thick_m)
            res = _run_test_a_single(usd_ctx, fork_parts_fp, solver, mu_o, collision_thickness_m=th, **kw)
            res["label"] = label
            res.pop("trace_theta_deg", None)
            res.pop("trace_disp_mm", None)
            onset_study.append(res)

        # -------------------- Test B: Lateral Acceleration Impulse & Fault ----------------
        print("=== Running Test B: Lateral Acceleration Impulse & Vacuum Fault ===", flush=True)
        mu_b = PEEK_STATIC_FRICTION_MIN
        a_crit_theory = critical_lateral_accel_m_s2(mu_b, f_vac_n=0.0, gravity_m_s2=solver.gravity_m_s2)
        fine_levels = tuple(round(a_crit_theory * f, 4) for f in (0.94, 0.96, 0.98, 0.99, 1.00, 1.01, 1.02, 1.04))

        def _threshold(fine: list[dict[str, Any]]) -> float:
            first_slip = next((c for c in fine if c["slipped"]), None)
            last_stick = next((c for c in reversed(fine) if not c["slipped"]), None)
            if first_slip and last_stick:
                return 0.5 * (last_stick["a_achieved_m_s2"] + first_slip["a_achieved_m_s2"])
            return first_slip["a_achieved_m_s2"] if first_slip else 999.0

        vac_off_sweep = [
            _run_test_b_impulse_case(
                usd_ctx, fork_parts_fp, solver, mu_b, a_lat, vacuum_on=False, collision_thickness_m=col_thick_m
            )
            for a_lat in TEST_B_ACCEL_LEVELS_M_S2
        ]
        fine_sweep = [
            _run_test_b_impulse_case(
                usd_ctx, fork_parts_fp, solver, mu_b, a_lat, vacuum_on=False, collision_thickness_m=col_thick_m
            )
            for a_lat in fine_levels
        ]
        meas_thresh = _threshold(fine_sweep)
        thresh_err_pct = ((meas_thresh - a_crit_theory) / a_crit_theory) * 100.0
        fine_sweep_draft = [
            _run_test_b_impulse_case(
                usd_ctx, fork_parts_fp, solver, mu_b, a_lat, vacuum_on=False, collision_thickness_m=0.002,
                unified_pad_patch=True, dynamic_ratio=0.85,
            )
            for a_lat in tuple(round(a_crit_theory * f, 4) for f in (0.90, 0.92, 0.94, 0.96, 0.98, 1.00))
        ]
        meas_thresh_draft = _threshold(fine_sweep_draft)
        vac_off_logic_ok = (
            all(not c["slipped"] for c in vac_off_sweep if c["a_cmd_m_s2"] < a_crit_theory)
            and all(c["slipped"] for c in vac_off_sweep if c["a_cmd_m_s2"] > a_crit_theory)
            and abs(thresh_err_pct) <= TEST_B_THRESHOLD_TOL_REL * 100.0
        )
        print(
            f"[Test B Vac-OFF] theory={a_crit_theory:.4f} m/s^2, measured={meas_thresh:.4f} m/s^2 "
            f"({thresh_err_pct:+.2f}%), first-draft model {meas_thresh_draft:.4f} -> "
            f"{'PASS' if vac_off_logic_ok else 'FAIL'}",
            flush=True,
        )

        vac_on_sweep = [
            _run_test_b_impulse_case(
                usd_ctx, fork_parts_fp, solver, mu_b, a_lat, vacuum_on=True, collision_thickness_m=col_thick_m
            )
            for a_lat in TEST_B_ACCEL_LEVELS_M_S2
        ]
        vac_on_stress = _run_test_b_impulse_case(
            usd_ctx, fork_parts_fp, solver, mu_b, 5.0, vacuum_on=True, collision_thickness_m=col_thick_m
        )
        slot_only_spec = VacuumSpec(a_eff_total_m2=VACUUM_SLOT_ONLY_AREA_M2)
        vac_on_stress_low = _run_test_b_impulse_case(
            usd_ctx, fork_parts_fp, solver, mu_b, 5.0, vacuum_on=True, collision_thickness_m=col_thick_m,
            vacuum_spec=slot_only_spec,
        )
        vac_on_ok = (
            all(not c["slipped"] for c in vac_on_sweep)
            and (not vac_on_stress["slipped"])
            and (not vac_on_stress_low["slipped"])
        )
        print(
            f"[Test B Vac-ON] max_dr={max(c['max_dr_mm'] for c in vac_on_sweep):.5f} mm, "
            f"5.0 m/s^2 stress dr={vac_on_stress['max_dr_mm']:.5f} mm (slot-only clamp "
            f"{vac_on_stress_low['max_dr_mm']:.5f} mm) -> {'PASS' if vac_on_ok else 'FAIL'}",
            flush=True,
        )

        fault_case = _run_test_b_impulse_case(
            usd_ctx,
            fork_parts_fp,
            solver,
            mu_b,
            2.5,
            vacuum_on=True,
            collision_thickness_m=col_thick_m,
            duration_s=0.45,
            inject_fault_at_s=0.18,
        )
        fault_ok = (
            fault_case["pre_fault_max_dr_mm"] < TEST_A_SLIP_THRESHOLD_MM
            and fault_case["s5_detect_ms"] is not None
            and 0.0 < fault_case["s5_detect_ms"] <= TEST_B_S5_DETECT_MAX_MS
            and bool(fault_case["post_fault_slipped"])
        )
        print(
            f"[Test B Fault] pre_dr={fault_case['pre_fault_max_dr_mm']:.5f} mm, "
            f"S5 flag after {fault_case['s5_detect_ms']} ms (model parameter), "
            f"post_slip={fault_case['post_fault_slipped']} (final_dr={fault_case['final_dr_mm']:.3f} mm) "
            f"-> {'PASS' if fault_ok else 'FAIL'}",
            flush=True,
        )
        test_b_passed = vac_off_logic_ok and vac_on_ok and fault_ok

        # -------------------- Test C: Chuck Seating & Zero Penetration --------------------
        print("=== Running Test C: Chuck Seating & Zero-Penetration ===", flush=True)
        test_c = _run_test_c_chucks(usd_ctx, cell_usd, manifest, solver, collision_thickness_m=col_thick_m)

        DEFAULT_ACTUATOR_SPEC.validate()
        hub_sing = check_singularity(np.radians(HUB_DEG))
        park_sing = check_singularity(np.radians(PARK_DEG))

        overall_pass = (ta_passed == len(test_a_cases)) and test_b_passed and bool(test_c["passed"])
        cal_note = (
            f"Wafer collision hull {args.collision_thickness_mm:.3f} mm thick, bottom face at the real wafer underside "
            "(z = 0); 3 separate ESD-PEEK pad colliders (WEE-P01..P03). Visual mesh 0.525 mm; mass and thin-disk "
            "inertia from wee_params.WAFER_MASS_G. The hull is for contact dynamics only: clearance checks use the "
            "real 0.525 mm wafer."
        )

        report: dict[str, Any] = {
            "plane_item": "MCORE-264",
            "epic_plane_item": "MCORE-261",
            "timestamp_utc": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
            "mcore_git_sha": spec.mcore_git_sha,
            "transits_geometry_hash16": spec.transits_geometry_hash16,
            "elapsed_s": round(time.perf_counter() - t0, 2),
            "passed": overall_pass,
            "solver": solver.to_physx_scene_dict(),
            "sources": p2_source_table(spec.repo_root),
            "wafer_calibration": {
                "diameter_mm": round(WAFER_100MM.diameter_m * 1e3, 3),
                "visual_thickness_mm": round(WAFER_100MM.thickness_m * 1e3, 3),
                "collision_thickness_mm": round(args.collision_thickness_mm, 3),
                "bottom_plane_z_mm": 0.0,
                "mass_g": round(WAFER_100MM.mass_kg * 1e3, 3),
                "inertia_diag_kg_m2": list(WAFER_100MM.inertia_diag_kg_m2),
                "pad_colliders": "3 separate pads",
                "calibration_note": cal_note,
                "ablation": ablation,
                "clearances": wafer_hull_clearances(args.collision_thickness_mm, spec.repo_root),
            },
            "test_a_tilt_slide": {
                "tilt_rate_deg_s": 0.5,
                "slip_threshold_mm": TEST_A_SLIP_THRESHOLD_MM,
                "max_allowed_err_deg": TEST_A_MAX_TILT_ERR_DEG,
                "dynamic_ratio": PEEK_DYNAMIC_FRICTION_RATIO,
                "levels_total": len(test_a_cases),
                "levels_passed": ta_passed,
                "max_abs_angle_err_deg": round(ta_max_err, 4),
                "passed": ta_passed == len(test_a_cases),
                "cases": test_a_cases,
                "first_draft_model": [
                    {k: v for k, v in c.items() if not k.startswith("trace_")} for c in test_a_draft
                ],
                "onset_study": onset_study,
            },
            "test_b_lateral_impulse": {
                "mu_s": mu_b,
                "a_crit_theory_m_s2": round(a_crit_theory, 5),
                "passed": test_b_passed,
                "vacuum_off": {
                    "measured_threshold_m_s2": round(meas_thresh, 5),
                    "threshold_err_pct": round(thresh_err_pct, 3),
                    "first_draft_model_threshold_m_s2": round(meas_thresh_draft, 5),
                    "first_draft_model_err_pct": round((meas_thresh_draft - a_crit_theory) / a_crit_theory * 100.0, 3),
                    "passed": vac_off_logic_ok,
                    "sweep": vac_off_sweep,
                    "fine_threshold_sweep": fine_sweep,
                    "first_draft_fine_sweep": fine_sweep_draft,
                },
                "vacuum_on": {
                    "f_vac_n": round(VACUUM_HOLD_FORCE_N, 4),
                    "f_vac_range_n": [round(v, 4) for v in VACUUM_HOLD_FORCE_RANGE_N],
                    "all_zero_slip": vac_on_ok,
                    "max_dr_mm": round(max(c["max_dr_mm"] for c in vac_on_sweep), 5),
                    "stress_5mps2_dr_mm": vac_on_stress["max_dr_mm"],
                    "stress_5mps2_slot_only_dr_mm": vac_on_stress_low["max_dr_mm"],
                    "sweep": vac_on_sweep,
                    "stress_5mps2": vac_on_stress,
                    "stress_5mps2_slot_only": vac_on_stress_low,
                },
                "vacuum_failure_fault": {**fault_case, "passed": fault_ok},
            },
            "test_c_chuck_seating": test_c,
            "actuator_summary": {
                "effort_limits_nm": list(DEFAULT_ACTUATOR_SPEC.effort_limits_nm),
                "operational_velocity_limits_rad_s": [
                    round(v, 6) for v in DEFAULT_ACTUATOR_SPEC.operational_velocity_limits_rad_s
                ],
                "operational_accel_limits_rad_s2": list(DEFAULT_ACTUATOR_SPEC.operational_accel_limits_rad_s2),
                "operational_jerk_limits_rad_s3": list(DEFAULT_ACTUATOR_SPEC.operational_jerk_limits_rad_s3),
                "tcp_speed_cap_wafer_mm_s": DEFAULT_ACTUATOR_SPEC.tcp_speed_cap_wafer_m_s * 1000.0,
                "control_latency_steps": DEFAULT_ACTUATOR_SPEC.control_latency_steps,
                "hub_sigma_min_m_rad": round(hub_sing.sigma_min_m_rad, 5),
                "park_sigma_min_m_rad": round(park_sing.sigma_min_m_rad, 5),
                "unverified_params": list(UNVERIFIED_ACTUATOR_PARAMS),
                "dr_scale_ranges": {k: list(v) for k, v in ACTUATOR_DR_SCALE_RANGES.items()},
            },
        }

        args.out_json.parent.mkdir(parents=True, exist_ok=True)
        args.out_json.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        args.out_md.write_text(_format_markdown(report), encoding="utf-8")
        plot_bytes = _generate_plot(report, args.out_plot.resolve())
        status_tag = "PASS" if overall_pass else "FAIL"
        print(
            f"[verify_p2_physics] Wrote {args.out_json}, {args.out_md}, and {args.out_plot} "
            f"({plot_bytes / 1024:.1f} KB) in {report['elapsed_s']:.1f} s | OVERALL={status_tag}",
            flush=True,
        )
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
