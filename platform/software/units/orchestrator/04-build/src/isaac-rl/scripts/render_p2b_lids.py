#!/usr/bin/env python3
"""Before/after visuals of the MCORE-270 Step 0 lid fixes, rendered from the sim (never by hand).

Plane: [MCORE-270](https://plane.raybello.com/voltpak/browse/MCORE-270/) (SW-ORC)

* ``--hinge``: RTX close-up of the CUR-HOT hinge with the lid at its 85 deg stop, for one USD (run it on the
  pre-fix export and on the current one, then ``--compose``).
* ``--gif``: the current CUR-HOT lid stroking 0 -> 85 -> 0 deg under its drive with **colliders on** (PhysX), one
  frame every 40 ms of sim time. ``--lid CTS-SPN.lid`` strokes the coater lid 0 -> 55 -> 0 mm instead, with the
  ARM-INT park cradle in view (MCORE-265 Phase 3 Step 0, MCORE-240).
* ``--compose``: side-by-side hinge images + stroke-trace plots (target vs measured joint, from
  ``verify_mechanisms.py --trace`` JSONs before and after) into ``img/p2b_step0_lids_before_after.png``.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
PACKAGE_ROOT = SCRIPT_DIR.parent
if str(PACKAGE_ROOT) not in sys.path:
    sys.path.insert(0, str(PACKAGE_ROOT))

import numpy as np  # noqa: E402

IMG = PACKAGE_ROOT / "img"


def _kit_render(args) -> int:
    from isaaclab.app import AppLauncher

    app = AppLauncher({"headless": True, "enable_cameras": True, "kit_args": "--/app/vulkan=false"}).app
    try:
        import camera_rig as R
        import carb
        import omni.replicator.core as rep
        import omni.usd
        from isaacsim.core.api import SimulationContext
        from isaacsim.core.prims import SingleArticulation
        from PIL import Image
        from pxr import UsdGeom, UsdPhysics

        from mcore_isaac_rl.mechanism_spec import load_mechanism_drives, stroke_profile

        R.configure_rtx(carb.settings.get_settings())
        carb.settings.get_settings().set("/rtx/post/aa/op", 3)  # DLSS AA for the visual only
        manifest = json.loads(Path(args.manifest).read_text(encoding="utf-8"))
        ainfo = manifest["articulations"][args.lid]
        from mcore_isaac_rl.cell_spec import load_cell_spec

        art = next(a for a in load_cell_spec().articulations if a.key == args.lid)
        prismatic = art.joint_type == "prismatic"
        full = float(np.linalg.norm(art.translate_mm) * 1e-3) if prismatic else math.radians(float(art.rotate_y_deg))
        ctx = omni.usd.get_context()
        assert ctx.open_stage(str(Path(args.usd).resolve()))
        st = ctx.get_stage()
        if not args.gif:
            UsdPhysics.Scene.Get(st, "/World/PhysicsScene").GetGravityMagnitudeAttr().Set(0.0)
        enc = st.GetPrimAtPath("/World/Units/FRM_ENC")
        if enc:
            UsdGeom.Imageable(enc).MakeInvisible()
        piv = np.array(ainfo["pivot_deck_m"], float)
        cam = UsdGeom.Camera.Define(st, "/World/LidCam")
        cam.CreateFocalLengthAttr(42.0 if not args.gif else 30.0)
        cam.CreateHorizontalApertureAttr(36.0)
        cam.CreateClippingRangeAttr((0.01, 10.0))
        if args.gif and args.lid == "CTS-SPN.lid":    # front-right, the cradle column and cantilevers in view
            eye, tgt = piv + np.array([0.36, -0.30, 0.30]), piv + np.array([0.04, 0.10, 0.10])
        elif args.gif:
            eye, tgt = piv + np.array([0.20, -0.33, 0.20]), piv + np.array([-0.07, 0.0, 0.05])
        else:
            eye, tgt = piv + np.array([0.075, -0.115, 0.055]), piv + np.array([-0.004, -0.075, 0.010])
        R._set_matrix(cam.GetPrim(), R.look_at(eye, tgt, (0.0, 0.0, 1.0)))
        sim = SimulationContext(physics_dt=1 / 480, rendering_dt=1 / 480, stage_units_in_meters=1.0)
        sim.initialize_physics()
        mart = SingleArticulation(prim_path=ainfo["articulation_root"], name="lid")
        sim.reset()
        mart.initialize()
        rp = rep.create.render_product("/World/LidCam", (960, 600) if args.gif else (1100, 760))
        ann = rep.AnnotatorRegistry.get_annotator("rgb")
        ann.attach([rp])
        if not args.gif:
            q = math.radians(85.0)
            mart.set_joint_positions(np.array([q]))
            mart._articulation_view.set_joint_position_targets(np.array([[q]]))
            sim.physics_sim_view.update_articulations_kinematic()
            for _ in range(20):
                sim.render()
            Image.fromarray(np.asarray(ann.get_data())[..., :3]).save(args.out)
            print(f"[lids] hinge view -> {args.out}", flush=True)
            return 0
        drive = load_mechanism_drives()[args.lid]
        frames = []
        prof = stroke_profile(drive, full, 1 / 480)
        for i, (_ph, tgt_q) in enumerate(prof):
            mart._articulation_view.set_joint_position_targets(np.array([[tgt_q]]))
            sim.step(render=(i % 38 == 0))
            if i % 38 == 0:
                q = float(np.asarray(mart.get_joint_positions()).reshape(-1)[0])
                im = Image.fromarray(np.asarray(ann.get_data())[..., :3]).resize((400, 250))
                from PIL import ImageDraw

                val = f"{q * 1e3:5.1f} mm" if prismatic else f"{math.degrees(q):5.1f} deg"
                ImageDraw.Draw(im).text((10, 8), f"{args.lid.split('.')[0]} lid {val}  (colliders on, PhysX)",
                                        fill=(255, 255, 255))
                frames.append(im.convert("P", palette=Image.ADAPTIVE, colors=32))
        frames[0].save(args.out, save_all=True, append_images=frames[1:], duration=120, loop=0, optimize=True)
        print(f"[lids] gif {len(frames)} frames -> {args.out} ({Path(args.out).stat().st_size / 1024:.0f} KB)",
              flush=True)
        return 0
    except Exception:
        import traceback

        traceback.print_exc()
        sys.stdout.flush()
        os._exit(1)
    finally:
        app.close()


def compose(args) -> int:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from PIL import Image

    before, after = json.loads(Path(args.trace_before).read_text()), json.loads(Path(args.trace_after).read_text())
    sb, sa = json.loads(Path(args.stroke_before).read_text()), json.loads(Path(args.stroke_after).read_text())
    keys = list(after)
    fig = plt.figure(figsize=(16, 13), dpi=100)
    gs = fig.add_gridspec(3, 4, height_ratios=[1.35, 1, 1])
    for j, (path, title) in enumerate(((args.hinge_before, "BEFORE: hinge axis on the pan edge"),
                                       (args.hinge_after, "AFTER: hinge axis on the C10 pin (+4.0 mm)"))):
        ax = fig.add_subplot(gs[0, 2 * j:2 * j + 2])
        ax.imshow(Image.open(path))
        ax.set_title(f"CUR-HOT lid at 85 deg, RTX: {title}", fontsize=12)
        ax.axis("off")
    for i, key in enumerate(keys):
        for row, (tr, sm, lab) in enumerate(((before, sb, "before"), (after, sa, "after"))):
            ax = fig.add_subplot(gs[1 + row, i])
            d = tr.get(key)
            r = sm["results"].get(key, {})
            if d:
                scale = 1e3 if "CUR" not in key else 180.0 / math.pi
                t = np.arange(len(d["q"])) * 8 / 480.0
                ax.plot(t, np.array(d["target"]) * scale, "k--", lw=1, label="target")
                ax.plot(t, np.array(d["q"]) * scale, lw=1.6, color="#c0392b" if not r.get("passed") else "#1e8449",
                        label="joint")
            unit = "deg" if "CUR" in key else "mm"
            verdict = "PASS" if r.get("passed") else "FAIL"
            ax.set_title(f"{key} {lab}: {verdict}\nreached {r.get('reached_open', 0) * 100:.1f} %, "
                         f"hold {r.get('hold_err_open_mm', float('nan')):.3f} mm, pen "
                         f"{r.get('max_penetration_mm', float('nan')):.2f} mm", fontsize=9)
            if not r.get("passed") and r.get("worst_contact"):
                ax.text(0.02, 0.5, f"blocked by\n{r['worst_contact'].split(' @')[0][:38]}", transform=ax.transAxes,
                        fontsize=7, color="#c0392b")
            ax.set_ylabel(unit)
            ax.set_xlabel("s")
            ax.grid(alpha=0.3)
    fig.suptitle("MCORE-270 Step 0: station mechanisms stroked in PhysX with colliders and gravity on "
                 "(verify_mechanisms.py)", fontsize=13)
    fig.tight_layout()
    fig.savefig(args.out, dpi=80)
    print(f"[lids] composed -> {args.out} ({Path(args.out).stat().st_size / 1024:.0f} KB)")
    return 0


def main(argv: list[str] | None = None) -> int:
    os.environ.setdefault("CUDA_VISIBLE_DEVICES", "0")
    os.environ.setdefault("OMNI_KIT_ACCEPT_EULA", "YES")
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--usd", default=str(PACKAGE_ROOT / "outputs" / "usd" / "mcore_cell.usd"))
    ap.add_argument("--manifest", default=str(PACKAGE_ROOT / "benchmarks" / "p1_usd_manifest.json"))
    ap.add_argument("--out", default=str(IMG / "p2b_step0_lids_before_after.png"))
    ap.add_argument("--hinge", action="store_true")
    ap.add_argument("--gif", action="store_true")
    ap.add_argument("--lid", default="CUR-HOT.lid", help="articulation key for --gif (CUR-HOT.lid, CTS-SPN.lid, ...)")
    ap.add_argument("--compose", action="store_true")
    ap.add_argument("--hinge-before")
    ap.add_argument("--hinge-after")
    ap.add_argument("--trace-before")
    ap.add_argument("--trace-after")
    ap.add_argument("--stroke-before")
    ap.add_argument("--stroke-after", default=str(PACKAGE_ROOT / "benchmarks" / "p2b_mechanism_stroke.json"))
    args = ap.parse_args(argv)
    if args.compose:
        return compose(args)
    return _kit_render(args)


if __name__ == "__main__":
    sys.exit(main())
