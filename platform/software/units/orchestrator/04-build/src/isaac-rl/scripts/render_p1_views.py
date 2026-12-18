#!/usr/bin/env python3
"""Render Phase 1 Isaac Sim RTX verification views of the layered USD MCore cell (MCORE-263).

Plane: [MCORE-263](https://plane.raybello.com/voltpak/browse/MCORE-263/) (SW-ORC)

Produces 3 lightweight (< 500 KB) PNG views under ``img/``:
  1. ``img/p1_cell_iso_closed.png``    - Full 30-unit cell isometric view, lids/shutter closed (0.0)
  2. ``img/p1_cell_iso_open_lids.png`` - Full 30-unit cell isometric view, all 4 mechanisms open (1.0)
  3. ``img/p1_arm_wee_closeup.png``    - Close-up of B601-DM wrist, ARM-ATC, ARM-WEE fork & 100 mm wafer

Usage (RBPC):
  set CUDA_VISIBLE_DEVICES=0
  C:\\venvs\\mcore-isaac\\Scripts\\python.exe scripts/render_p1_views.py
"""

from __future__ import annotations

import argparse
import json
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

from mcore_isaac_rl.cell_spec import load_cell_spec  # noqa: E402
from mcore_isaac_rl.kinematics_ref import (  # noqa: E402
    D2R,
    HUB_DEG,
    fk_frames_deck,
    make_transform,
    rot_to_quat_wxyz,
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


def _save_png_under_limit(rgba: np.ndarray, out_path: Path, caption: str, max_bytes: int = 480_000) -> int:
    rgb = rgba[:, :, :3].astype(np.uint8)
    img = Image.fromarray(rgb)

    # Add a clean bottom caption bar so key metadata is readable without cluttering the 3D scene
    bar_h = 34
    canvas = Image.new("RGB", (img.width, img.height + bar_h), (22, 25, 30))
    canvas.paste(img, (0, 0))
    draw = ImageDraw.Draw(canvas)
    try:
        font = ImageFont.truetype("arial.ttf", 15)
    except Exception:
        font = ImageFont.load_default()
    draw.text((14, img.height + 9), caption, fill=(235, 240, 245), font=font)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out_path, format="PNG", optimize=True, compress_level=9)
    size = out_path.stat().st_size
    if size > max_bytes:
        # Quantize smoothly with adaptive 256-color palette to keep crisp edges well below 500 KB
        quant = canvas.quantize(colors=256, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
        quant.save(out_path, format="PNG", optimize=True, compress_level=9)
        size = out_path.stat().st_size
    return size


def main(argv: list[str] | None = None) -> int:
    os.environ.setdefault("CUDA_VISIBLE_DEVICES", "0")
    os.environ.setdefault("OMNI_KIT_ACCEPT_EULA", "YES")

    parser = argparse.ArgumentParser(description="Render 3 Isaac Sim RTX verification views for MCORE-263.")
    parser.add_argument(
        "--usd",
        type=Path,
        default=PACKAGE_ROOT / "outputs" / "usd" / "mcore_cell.usd",
    )
    parser.add_argument(
        "--manifest",
        type=Path,
        default=PACKAGE_ROOT / "benchmarks" / "p1_usd_manifest.json",
    )
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=PACKAGE_ROOT / "img",
    )
    parser.add_argument("--width", type=int, default=1024)
    parser.add_argument("--height", type=int, default=640)
    args = parser.parse_args(argv)

    spec = load_cell_spec()
    manifest = json.loads(args.manifest.resolve().read_text(encoding="utf-8"))

    from isaaclab.app import AppLauncher

    # Use D3D12 on Windows RTX 5070 Ti (avoids Vulkan rtx.scenedb access violation on driver 621.24)
    app_launcher = AppLauncher({"headless": True, "enable_cameras": True, "kit_args": "--/app/vulkan=false"})
    sim_app = app_launcher.app
    try:
        import omni.replicator.core as rep
        import omni.usd
        from isaacsim.core.api import SimulationContext
        from isaacsim.core.prims import SingleArticulation
        from pxr import Gf, UsdGeom, UsdPhysics

        usd_ctx = omni.usd.get_context()
        assert usd_ctx.open_stage(str(args.usd.resolve()))
        stage = usd_ctx.get_stage()

        # Zero gravity so arm & wafer stay cleanly poised for inspection renders
        phys_scene = UsdPhysics.Scene.Get(stage, "/World/PhysicsScene")
        if phys_scene:
            phys_scene.GetGravityMagnitudeAttr().Set(0.0)

        # Hide transparent FRM-ENC front/side glazing panels in overview shots so interior stations pop cleanly
        enc_prim = stage.GetPrimAtPath("/World/Units/FRM_ENC")
        if enc_prim:
            for child in enc_prim.GetChildren():
                pname = child.GetAttribute("mcore:partName").Get() or ""
                if any(tok in pname.lower() for tok in ("_solid", "_twin", "_pc", "door_")):
                    UsdGeom.Imageable(child).MakeInvisible()

        # Also hide FRM-STD wood stand for clean bench-focused framing (still present in USD!)
        std_prim = stage.GetPrimAtPath("/World/Units/FRM_STD")
        if std_prim:
            UsdGeom.Imageable(std_prim).MakeInvisible()

        # Make wafer kinematic for static pose renders
        wafer_prim = stage.GetPrimAtPath("/World/Wafer")
        if wafer_prim:
            rb = UsdPhysics.RigidBodyAPI.Apply(wafer_prim)
            rb.CreateKinematicEnabledAttr(True)

        # Create reusable USD camera
        cam_path = "/World/RenderCam"
        cam = UsdGeom.Camera.Define(stage, cam_path)
        cam.CreateFocalLengthAttr(28.0)
        cam.CreateHorizontalApertureAttr(36.0)
        cam.CreateClippingRangeAttr(Gf.Vec2f(0.01, 50.0))

        def _set_cam(
            eye: tuple[float, float, float], target: tuple[float, float, float], focal_mm: float = 28.0
        ) -> None:
            cam.GetFocalLengthAttr().Set(float(focal_mm))
            M = _look_at_matrix(eye, target)
            xf = UsdGeom.Xformable(cam.GetPrim())
            xf.ClearXformOpOrder()
            t = M[:3, 3]
            q = rot_to_quat_wxyz(M[:3, :3])
            xf.AddTranslateOp(UsdGeom.XformOp.PrecisionDouble).Set(Gf.Vec3d(float(t[0]), float(t[1]), float(t[2])))
            xf.AddOrientOp(UsdGeom.XformOp.PrecisionDouble).Set(Gf.Quatd(q[0], Gf.Vec3d(q[1], q[2], q[3])))

        def _place_wafer_on_fork(q_rad: np.ndarray) -> None:
            T_pad = fk_frames_deck(q_rad)["wee_pad_center"]
            xf = UsdGeom.Xformable(wafer_prim)
            xf.ClearXformOpOrder()
            t = T_pad[:3, 3]
            q = rot_to_quat_wxyz(T_pad[:3, :3])
            xf.AddTranslateOp(UsdGeom.XformOp.PrecisionDouble).Set(Gf.Vec3d(float(t[0]), float(t[1]), float(t[2])))
            xf.AddOrientOp(UsdGeom.XformOp.PrecisionDouble).Set(Gf.Quatd(q[0], Gf.Vec3d(q[1], q[2], q[3])))

        sim = SimulationContext(physics_dt=1.0 / 120.0, rendering_dt=1.0 / 60.0, stage_units_in_meters=1.0)
        sim.initialize_physics()

        arm = SingleArticulation(prim_path="/World/Arm", name="render_arm")
        mech_arts: dict[str, SingleArticulation] = {}
        for art_spec in spec.articulations:
            mroot = manifest["articulations"][art_spec.key]["articulation_root"]
            mech_arts[art_spec.key] = SingleArticulation(prim_path=mroot, name=art_spec.key.replace(".", "_"))

        sim.reset()
        arm.initialize()
        for mart in mech_arts.values():
            mart.initialize()

        rp = rep.create.render_product(cam_path, (args.width, args.height))
        rgb_annot = rep.AnnotatorRegistry.get_annotator("rgb")
        rgb_annot.attach([rp])

        def _capture(out_file: Path, caption: str, warmup: int = 8) -> None:
            print(f"[render_p1_views] Rendering {out_file.name}...", flush=True)
            for _ in range(warmup):
                sim.render()
            data = rgb_annot.get_data()
            rgba = np.asarray(data)
            if rgba.ndim != 3 or rgba.shape[0] == 0:
                for _ in range(15):
                    sim.render()
                    rgba = np.asarray(rgb_annot.get_data())
                    if rgba.ndim == 3 and rgba.shape[0] > 0:
                        break
            assert rgba.ndim == 3 and rgba.shape[0] > 0, f"Empty RGB frame from Replicator: shape={rgba.shape}"
            sz = _save_png_under_limit(rgba, out_file, caption)
            print(f"[render_p1_views] Saved {out_file} ({sz / 1024:.1f} KB, shape={rgba.shape})", flush=True)

        def _set_state(q_deg: tuple[float, ...], mech_val: float) -> np.ndarray:
            q_rad = np.array(q_deg, dtype=float) * D2R
            arm.set_joint_positions(q_rad)
            arm.set_joint_velocities(np.zeros(6, dtype=float))
            arm._articulation_view.set_joint_position_targets(q_rad.reshape(1, -1))
            for art_spec in spec.articulations:
                if art_spec.joint_type == "prismatic":
                    assert art_spec.translate_mm is not None
                    cmd = float(np.linalg.norm(art_spec.translate_mm) * 1e-3 * mech_val)
                else:
                    assert art_spec.rotate_y_deg is not None
                    cmd = math.radians(art_spec.rotate_y_deg * mech_val)
                mart = mech_arts[art_spec.key]
                mart.set_joint_positions(np.array([cmd], dtype=float))
                mart.set_joint_velocities(np.array([0.0], dtype=float))
                mart._articulation_view.set_joint_position_targets(np.array([[cmd]], dtype=float))
            _place_wafer_on_fork(q_rad)
            sim.physics_sim_view.update_articulations_kinematic()
            sim.step(render=True)
            # Re-lock exact pose after one sync step so USD/Fabric reflects exact target state
            arm.set_joint_positions(q_rad)
            arm.set_joint_velocities(np.zeros(6, dtype=float))
            for art_spec in spec.articulations:
                cmd = (
                    float(np.linalg.norm(art_spec.translate_mm) * 1e-3 * mech_val)
                    if art_spec.joint_type == "prismatic"
                    else math.radians(art_spec.rotate_y_deg * mech_val)
                )
                mech_arts[art_spec.key].set_joint_positions(np.array([cmd], dtype=float))
                mech_arts[art_spec.key].set_joint_velocities(np.array([0.0], dtype=float))
            sim.physics_sim_view.update_articulations_kinematic()
            return q_rad

        out_dir = args.out_dir.resolve()
        hash_tag = spec.transits_geometry_hash16

        # View 1: Isometric full cell, lids & shutter CLOSED (0.0), arm at transit hub
        _set_state(HUB_DEG, 0.0)
        _set_cam(eye=(1.58, -0.96, 1.04), target=(0.49, 0.44, 0.24), focal_mm=28.0)
        _capture(
            out_dir / "p1_cell_iso_closed.png",
            f"MCORE-263 Isaac Sim 5.1 RTX | 30/30 CAD units (Deck Frame D) | "
            f"Lids & shutter CLOSED (0.0) | hash {hash_tag}",
        )

        # View 2: Isometric full cell, all 4 articulated mechanisms OPEN (1.0)
        _set_state((-25.0, -68.0, -40.0, 52.0, 0.0, 15.0), 1.0)
        _set_cam(eye=(1.58, -0.96, 1.04), target=(0.49, 0.44, 0.24), focal_mm=28.0)
        _capture(
            out_dir / "p1_cell_iso_open_lids.png",
            f"MCORE-263 Isaac Sim 5.1 RTX | CTS +55mm, WET +65mm, CUR +85 deg, "
            f"Shutter +90mm OPEN (1.0) | hash {hash_tag}",
        )

        # View 3: Unobstructed close-up of B601-DM wrist, ARM-ATC 5 deg wedge, ARM-WEE fork & 100 mm Si wafer
        # Pose arm extended toward front-right open deck with level paddle for clear inspection
        q_showcase = (-70.0, -72.0, -48.0, 60.0, 30.0, -90.0)
        q_rad = _set_state(q_showcase, 0.0)
        fr = fk_frames_deck(q_rad)
        pad_pos = fr["wee_pad_center"][:3, 3]
        flange_pos = fr["flange"][:3, 3]
        mid = 0.55 * pad_pos + 0.45 * flange_pos
        # Place camera outboard on the front-right looking inward toward wrist + fork + golden wafer
        eye_close = (float(mid[0] + 0.26), float(mid[1] - 0.28), float(mid[2] + 0.20))
        _set_cam(eye=eye_close, target=(float(mid[0]), float(mid[1]), float(mid[2] - 0.015)), focal_mm=34.0)
        _capture(
            out_dir / "p1_arm_wee_closeup.png",
            "MCORE-263 Close-Up | B601-DM link5-6 + ARM-ATC (5 deg) + ARM-WEE fork (3 PEEK pads) + 100 mm Si wafer",
        )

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
