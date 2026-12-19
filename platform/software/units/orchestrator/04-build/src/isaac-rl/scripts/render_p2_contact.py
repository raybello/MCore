#!/usr/bin/env python3
"""Render Phase 2 Isaac Sim 5.1 RTX close-up of the 100 mm Si wafer seated on ARM-WEE pads.

Plane: [MCORE-264](https://plane.raybello.com/voltpak/browse/MCORE-264/) (SW-ORC Phase 2)

Produces a lightweight (< 500 KB) PNG render at ``img/p2_wafer_fork_contact.png`` using
D3D12 on RBPC (RTX 5070 Ti). Nothing is placed by hand: the exported ``wafer_100mm.usd`` (9.6 g, 1.0 mm collision
hull) is dropped as a dynamic body onto the exported ``arm_wee_fork.usd`` (kinematic, one convex collider per
ESD-PEEK pad WEE-P01..P03) with the P2 validation solver (TGS, 1/480 s), settled under gravity, and rendered at
the pose PhysX gives it. The caption reports the settled height and tilt.

Usage (RBPC):
  set CUDA_VISIBLE_DEVICES=0
  set OMNI_KIT_ACCEPT_EULA=YES
  C:\\venvs\\mcore-isaac\\Scripts\\python.exe scripts/render_p2_contact.py
"""

from __future__ import annotations

import argparse
import math
import os
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

SCRIPT_DIR = Path(__file__).resolve().parent
PACKAGE_ROOT = SCRIPT_DIR.parent
if str(PACKAGE_ROOT) not in sys.path:
    sys.path.insert(0, str(PACKAGE_ROOT))

from mcore_isaac_rl.kinematics_ref import (  # noqa: E402
    WAFER_100MM,
    fp_from_fm_m,
    make_transform,
    quat_wxyz_to_rot,
    rot_to_quat_wxyz,
    rpy_to_rot,
)


def _look_at_matrix(eye: tuple[float, float, float], target: tuple[float, float, float]) -> np.ndarray:
    """Build USD camera world 4x4 transform (+X right, +Y up, -Z forward)."""
    e = np.asarray(eye, dtype=float)
    t = np.asarray(target, dtype=float)
    fwd = t - e
    fwd /= np.linalg.norm(fwd)
    up_hint = np.array([0.0, 0.0, 1.0], dtype=float)
    right = np.cross(fwd, up_hint)
    if np.linalg.norm(right) < 1e-6:
        up_hint = np.array([0.0, 1.0, 0.0], dtype=float)
        right = np.cross(fwd, up_hint)
    right /= np.linalg.norm(right)
    up = np.cross(right, fwd)
    up /= np.linalg.norm(up)
    R = np.column_stack([right, up, -fwd])
    return make_transform(R, e)


def _set_xform(prim, M: np.ndarray) -> None:
    from pxr import Gf, UsdGeom

    xf = UsdGeom.Xformable(prim)
    xf.ClearXformOpOrder()
    t = M[:3, 3]
    q = rot_to_quat_wxyz(M[:3, :3])
    xf.AddTranslateOp(UsdGeom.XformOp.PrecisionDouble).Set(Gf.Vec3d(float(t[0]), float(t[1]), float(t[2])))
    xf.AddOrientOp(UsdGeom.XformOp.PrecisionDouble).Set(Gf.Quatd(q[0], Gf.Vec3d(q[1], q[2], q[3])))


def _save_png_under_limit(rgba: np.ndarray, out_path: Path, caption: str, max_bytes: int = 480_000) -> int:
    rgb = rgba[:, :, :3].astype(np.uint8)
    img = Image.fromarray(rgb)

    bar_h = 36
    canvas = Image.new("RGB", (img.width, img.height + bar_h), (20, 24, 30))
    canvas.paste(img, (0, 0))
    draw = ImageDraw.Draw(canvas)
    try:
        font = ImageFont.truetype("arial.ttf", 14)
    except Exception:
        font = ImageFont.load_default()
    draw.text((14, img.height + 10), caption, fill=(235, 240, 246), font=font)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out_path, format="PNG", optimize=True, compress_level=9)
    size = out_path.stat().st_size
    if size > max_bytes:
        quant = canvas.quantize(colors=256, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
        quant.save(out_path, format="PNG", optimize=True, compress_level=9)
        size = out_path.stat().st_size
    return size


def main(argv: list[str] | None = None) -> int:
    os.environ.setdefault("CUDA_VISIBLE_DEVICES", "0")
    os.environ.setdefault("OMNI_KIT_ACCEPT_EULA", "YES")

    parser = argparse.ArgumentParser(description="Render MCORE-264 RTX closeup of wafer-on-ARM-WEE pad contact.")
    parser.add_argument("--usd-dir", type=Path, default=PACKAGE_ROOT / "outputs" / "usd")
    parser.add_argument("--out", type=Path, default=PACKAGE_ROOT / "img" / "p2_wafer_fork_contact.png")
    parser.add_argument("--width", type=int, default=1024)
    parser.add_argument("--height", type=int, default=640)
    args = parser.parse_args(argv)

    fork_usd = (args.usd_dir / "arm_wee_fork.usd").resolve()
    wafer_usd = (args.usd_dir / "wafer_100mm.usd").resolve()
    assert fork_usd.exists() and wafer_usd.exists(), "Run scripts/export_isaac_usd.py first."

    from isaaclab.app import AppLauncher

    # D3D12 on Windows RTX 5070 Ti avoids Vulkan rtx.scenedb crash on driver 621.24
    app_launcher = AppLauncher({"headless": True, "enable_cameras": True, "kit_args": "--/app/vulkan=false"})
    sim_app = app_launcher.app
    try:
        import omni.replicator.core as rep
        import omni.usd
        from isaacsim.core.api import SimulationContext
        from pxr import Gf, Sdf, UsdGeom, UsdLux, UsdPhysics, UsdShade

        usd_ctx = omni.usd.get_context()
        assert usd_ctx.new_stage()
        stage = usd_ctx.get_stage()
        UsdGeom.SetStageMetersPerUnit(stage, 1.0)
        UsdGeom.SetStageUpAxis(stage, UsdGeom.Tokens.z)
        world = UsdGeom.Xform.Define(stage, "/World")
        stage.SetDefaultPrim(world.GetPrim())

        from verify_p2_physics import _configure_physx_scene

        from mcore_isaac_rl.physics_spec import HIGH_PRECISION_SOLVER_SPEC

        _configure_physx_scene(stage, HIGH_PRECISION_SOLVER_SPEC)

        # Clean studio backdrop floor well below the fork for crisp contact silhouette
        floor = UsdGeom.Cube.Define(stage, "/World/Backdrop")
        floor.CreateSizeAttr(1.0)
        fxf = UsdGeom.Xformable(floor.GetPrim())
        fxf.AddTranslateOp(UsdGeom.XformOp.PrecisionDouble).Set(Gf.Vec3d(0.0, 0.0, -0.15))
        fxf.AddScaleOp(UsdGeom.XformOp.PrecisionDouble).Set(Gf.Vec3d(3.0, 3.0, 0.01))
        bmat = UsdShade.Material.Define(stage, "/World/Materials/BackdropMat")
        bsh = UsdShade.Shader.Define(stage, "/World/Materials/BackdropMat/Surface")
        bsh.CreateIdAttr("UsdPreviewSurface")
        bsh.CreateInput("diffuseColor", Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(0.10, 0.12, 0.15))
        bsh.CreateInput("roughness", Sdf.ValueTypeNames.Float).Set(0.85)
        bmat.CreateSurfaceOutput().ConnectToSource(bsh.ConnectableAPI(), "surface")
        UsdShade.MaterialBindingAPI.Apply(floor.GetPrim()).Bind(bmat)

        # Three-point studio lighting so metallic 6061 tines, dark ESD-PEEK pads, and Si wafer pop
        UsdGeom.Scope.Define(stage, "/World/Lighting")
        dome = UsdLux.DomeLight.Define(stage, "/World/Lighting/DomeLight")
        dome.CreateIntensityAttr(550.0)
        dome.CreateColorAttr(Gf.Vec3f(0.95, 0.97, 1.0))

        key = UsdLux.DistantLight.Define(stage, "/World/Lighting/KeyLight")
        key.CreateIntensityAttr(2200.0)
        key.CreateAngleAttr(1.5)
        key.CreateColorAttr(Gf.Vec3f(1.0, 0.98, 0.94))
        _set_xform(
            key.GetPrim(),
            make_transform(rpy_to_rot(math.radians(-35.0), math.radians(25.0), math.radians(-40.0)), (0.0, 0.0, 0.0)),
        )

        rim = UsdLux.DistantLight.Define(stage, "/World/Lighting/RimLight")
        rim.CreateIntensityAttr(900.0)
        rim.CreateAngleAttr(3.0)
        rim.CreateColorAttr(Gf.Vec3f(0.82, 0.90, 1.0))
        _set_xform(
            rim.GetPrim(),
            make_transform(rpy_to_rot(math.radians(30.0), math.radians(-20.0), math.radians(140.0)), (0.0, 0.0, 0.0)),
        )

        # Place ARM-WEE fork with Fp pad-top plane at exact world origin (0, 0, 0), +Z up
        fork_prim = stage.DefinePrim("/World/ARM_WEE", "Xform")
        fork_prim.GetReferences().AddReference(str(fork_usd))
        _set_xform(fork_prim, fp_from_fm_m())
        if fork_prim.HasAPI(UsdPhysics.RigidBodyAPI):
            UsdPhysics.RigidBodyAPI(fork_prim).CreateKinematicEnabledAttr(True)

        # Drop the 100 mm wafer (dynamic) 0.01 mm above the pad-top plane; PhysX settles it on the 3 pads
        wafer_prim = stage.DefinePrim("/World/Wafer", "Xform")
        wafer_prim.GetReferences().AddReference(str(wafer_usd))
        _set_xform(wafer_prim, make_transform(np.eye(3), (0.0, 0.0, 1e-5)))
        assert wafer_prim.HasAPI(UsdPhysics.RigidBodyAPI), "wafer_100mm.usd must be a rigid body"

        # Side-by-side composite:
        # Left shot: Oblique isometric close-up of wafer seated on 3 ESD-PEEK pads + paddle/neck
        # Right shot: Low grazing-angle macro view of the wafer edge resting on the 0.5 mm proud PEEK pad
        cam_path = "/World/ContactCam"
        cam = UsdGeom.Camera.Define(stage, cam_path)
        cam.CreateHorizontalApertureAttr(36.0)
        cam.CreateClippingRangeAttr(Gf.Vec2f(0.005, 20.0))

        from isaacsim.core.prims import RigidPrim

        dt = HIGH_PRECISION_SOLVER_SPEC.physics_dt_s
        sim = SimulationContext(physics_dt=dt, rendering_dt=1.0 / 60.0, stage_units_in_meters=1.0)
        sim.initialize_physics()
        wafer_view = RigidPrim(prim_paths_expr="/World/Wafer", name="wafer_render")
        sim.reset()
        wafer_view.initialize()
        z_hist: list[float] = []
        for _ in range(int(round(0.5 / dt))):
            sim.step(render=False)
            wp, _ = wafer_view.get_world_poses()
            z_hist.append(float(wp[0][2]) * 1000.0)
        wp, wq = wafer_view.get_world_poses()
        settle_z_mm = float(np.mean(z_hist[-40:]))
        settle_tilt_deg = math.degrees(math.acos(min(1.0, float(quat_wxyz_to_rot(np.asarray(wq[0], float))[2, 2]))))
        assert abs(settle_z_mm) < 0.05, f"wafer did not settle on the pads: z = {settle_z_mm:.4f} mm"
        sim.pause()

        half_w = args.width // 2
        rp = rep.create.render_product(cam_path, (half_w, args.height))
        rgb_annot = rep.AnnotatorRegistry.get_annotator("rgb")
        rgb_annot.attach([rp])

        def _render_shot(
            eye: tuple[float, float, float], target: tuple[float, float, float], focal_mm: float
        ) -> np.ndarray:
            cam.CreateFocalLengthAttr(float(focal_mm))
            _set_xform(cam.GetPrim(), _look_at_matrix(eye, target))
            for _ in range(12):
                sim.render()
            rgba = np.asarray(rgb_annot.get_data())
            for _ in range(10):
                if rgba.ndim == 3 and rgba.shape[0] > 0:
                    break
                sim.render()
                rgba = np.asarray(rgb_annot.get_data())
            assert rgba.ndim == 3 and rgba.shape[0] > 0, f"Empty RTX frame: {rgba.shape}"
            return rgba[:, :, :3].astype(np.uint8)

        # Shot 1: 3/4 overhead close-up showing entire 100 mm Si wafer seated across all 3 ESD-PEEK pads & tines
        left_rgb = _render_shot(eye=(0.135, 0.145, 0.115), target=(0.005, -0.025, -0.002), focal_mm=42.0)

        # Shot 2: Grazing-angle macro close-up on front-right tine pad WEE-P01 (45.5, 16.8, 0.0 mm) showing
        # 0.525 mm wafer bottom plane flush on the 0.5 mm proud ESD-PEEK stadium pad above the 6061 tine
        right_rgb = _render_shot(eye=(0.095, 0.055, 0.018), target=(0.036, 0.012, -0.0005), focal_mm=65.0)

        # Stitch side-by-side with a crisp 2px divider
        divider = np.full((args.height, 2, 3), 55, dtype=np.uint8)
        composite = np.concatenate([left_rgb, divider, right_rgb], axis=1)

        out_path = args.out.resolve()
        caption = (
            f"MCORE-264 Isaac Sim 5.1 RTX | 100 mm wafer ({WAFER_100MM.mass_kg * 1e3:.1f} g) settled by PhysX on "
            f"3 ESD-PEEK pads: z {settle_z_mm:+.4f} mm, tilt {settle_tilt_deg:.4f} deg | Left: fork  Right: WEE-P01"
        )
        sz = _save_png_under_limit(composite, out_path, caption)
        print(f"[render_p2_contact] Saved {out_path} ({sz / 1024:.1f} KB, shape={composite.shape})", flush=True)
        return 0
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
