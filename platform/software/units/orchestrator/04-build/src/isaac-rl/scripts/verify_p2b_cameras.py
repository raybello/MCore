#!/usr/bin/env python3
"""Phase 2b camera verification on RTX frames (MCORE-270): SW-VIS registration + autofocus, cam-up parts, frames.

Plane: [MCORE-270](https://plane.raybello.com/voltpak/browse/MCORE-270/) (SW-ORC)

Phases (one Kit process each; results merge into ``benchmarks/p2b_cameras.json`` and ``.md``):

* ``scope``: cam-scope (PRS-OPT) on the PRS optical axis over a wafer carriage with the 4 ICD-05 5.5 global crosses,
  wafer placed with a known offset and rotation. SW-VIS's own procedures, unmodified, run on the rendered frames
  through the ``Camera`` / ``Stage`` protocols: ``calibrate_stage_mapping`` (stage -> pixel matrix), then
  ``register_global`` (acquire, centre, 25-frame track each fiducial, similarity fit). Fiducial registration error =
  measured on-axis stage position - ground truth, per fiducial (exit criterion <= 1.0 um). Then 30 SW-VIS
  ``autofocus`` runs from random starts within +-30 um (SW-VIS-R04: <= 1 um 3 sigma).
* ``up``: cam-up (FDR-UPC) at full sensor on an 0402, an SOIC-8 and a 4 x 4 mm bare die at the inspection plane,
  lit by the bright-field LED ring; features measured from the frames at 4.929 um/px.
* ``frames``: full-sensor sample frames from all three cameras into ``img/``.
* ``report``: rebuild the Markdown from the JSON (no Kit).

Usage (RBPC): ``python scripts/verify_p2b_cameras.py --phase scope`` (then up, frames, report).
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import math
import os
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

SCRIPT_DIR = Path(__file__).resolve().parent
PACKAGE_ROOT = SCRIPT_DIR.parent
if str(PACKAGE_ROOT) not in sys.path:
    sys.path.insert(0, str(PACKAGE_ROOT))

import numpy as np  # noqa: E402

from mcore_isaac_rl.cam_targets import part_specs, registration_errors, registration_truth  # noqa: E402
from mcore_isaac_rl.camera_spec import (  # noqa: E402
    camera_poses,
    fiducial_spec,
    load_camera_specs,
    plane_mismatches,
)
from mcore_isaac_rl.cell_spec import load_cell_spec  # noqa: E402

OUT_JSON = PACKAGE_ROOT / "benchmarks" / "p2b_cameras.json"
OUT_MD = PACKAGE_ROOT / "benchmarks" / "p2b_cameras.md"
IMG = PACKAGE_ROOT / "img"
WAFER_XY_UM = (37.0, -21.0)  # prealignment error the registration must find (ICD-03 prealigner: <= 0.5 deg)
WAFER_THETA_RAD = 0.0035  # 0.20 deg
REG_LIMIT_UM = 1.0  # MCORE-270 exit criterion / SW-VIS-R03 (each fiducial <= 1 um)
AF_LIMIT_UM = 1.0  # SW-VIS-R04: <= 1 um repeat (3 sigma, 30 runs, starts within +-30 um)
UP_WARMUP_RENDERS = 64  # cam-up: renders after attaching, before the first part (see phase_up)


def _vram_mib() -> int:
    try:
        out = subprocess.run(["nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader,nounits", "-i", "0"],
                             capture_output=True, text=True, timeout=10).stdout.strip()
        return int(out.splitlines()[0])
    except Exception:
        return -1


def _load() -> dict[str, Any]:
    return json.loads(OUT_JSON.read_text(encoding="utf-8")) if OUT_JSON.exists() else {}


def _save(d: dict[str, Any]) -> None:
    OUT_JSON.write_text(json.dumps(d, indent=2) + "\n", encoding="utf-8")


def _kit_phase(fn):
    """Run a phase inside Kit; print any traceback before Kit's close() ends the process (it exits with 0)."""

    def run(args):
        app = _start_kit()
        try:
            return fn(args)
        except Exception:
            import traceback

            traceback.print_exc()
            sys.stdout.flush()
            sys.stderr.flush()
            os._exit(1)
        finally:
            app.close()

    return run


def _start_kit():
    from isaaclab.app import AppLauncher

    return AppLauncher({"headless": True, "enable_cameras": True, "kit_args": "--/app/vulkan=false"}).app


def _open_cell(usd: Path):
    import camera_rig as R
    import carb
    import omni.usd
    from isaacsim.core.api import SimulationContext
    from pxr import UsdPhysics

    R.configure_rtx(carb.settings.get_settings())
    ctx = omni.usd.get_context()
    assert ctx.open_stage(str(usd.resolve())), usd
    st = ctx.get_stage()
    sc = UsdPhysics.Scene.Get(st, "/World/PhysicsScene")
    if sc:
        sc.GetGravityMagnitudeAttr().Set(0.0)  # static scene: cameras only
    # PRS-CHK draws a reference wafer at the focal plane; the camera target replaces it
    p = st.GetPrimAtPath("/World/Units/PRS_CHK/WAFER")
    if p:
        p.SetActive(False)
    sim = SimulationContext(physics_dt=1 / 60, rendering_dt=1 / 60, stage_units_in_meters=1.0)
    sim.initialize_physics()
    sim.reset()
    return st, sim


# ------------------------------------------------------------------ cam-scope
@_kit_phase
def phase_scope(args) -> dict[str, Any]:
    if True:
        import camera_rig as R
        from mcore_vision.autofocus import autofocus
        from mcore_vision.calibration import CameraCalibration, calibrate_stage_mapping
        from mcore_vision.fiducial import CrossSpec, locate_cross
        from mcore_vision.registration import Similarity, register_global
        from mcore_vision.tracker import Tracker

        from mcore_isaac_rl.sensor_model import SensorModel

        st, sim = _open_cell(args.usd)
        spec = load_camera_specs()["cam-scope"]
        pose = camera_poses()["cam-scope"]
        fs = fiducial_spec()
        a = float(fs["global_xy_mm"].value) * 1e3
        nominal = np.array([[-a, -a], [a, -a], [a, a], [-a, a]])
        target = R.build_scope_target(st, pose.target_deck_m, nominal, float(fs["global_arm_um"].value),
                                      float(fs["global_line_um"].value), WAFER_XY_UM, WAFER_THETA_RAD)
        w_s, h_s = int(spec.width_px.value), int(spec.height_px.value)
        n = args.roi
        roi = ((w_s - n) // 2, (h_s - n) // 2, n, n)
        rc = R.attach(R.define_camera(st, spec, pose, roi=roi, supersample=args.supersample), "cpu", depth=True)
        stage = R.IsaacStage(target, seed=7)
        model = SensorModel(spec, supersample=args.supersample)
        cam = R.IsaacCamera(rc, model, sim.render, focal_distance_m=pose.eye_deck_m[2] - pose.target_deck_m[2],
                            exposure_us=float(spec.extra["exposure_us"].value), seed=11)
        # Deterministic Monte Carlo (MCORE-266): the sensor noise, stage and autofocus starts are seeded, and every
        # frame after a stage move renders the same in every run, but the first renders after the camera is attached
        # do not. The white level used to come from the 2nd render and took one of two values (3.238 / 3.348); every
        # registration and autofocus number moved with it. Warm the renderer up before the first measurement.
        cam.warm_up()
        truth = registration_truth(WAFER_XY_UM, WAFER_THETA_RAD)
        # exposure: bare Au in view (1 mm off fiducial 0) at fill x full well (PRS-OPT 207 us -> 70 %)
        s0 = truth.apply(nominal[:1])[0]
        stage.move_to(s0[0] + 1000.0, s0[1] + 1000.0, 0.0)
        model.white_level = float(np.median(cam.render_lum()))
        print(f"[scope] white level {model.white_level:.3f}", flush=True)
        sig_um = model.blur_sigma_px(0.0) * model.um_per_px
        cs = CrossSpec.from_um(float(fs["global_arm_um"].value), float(fs["global_line_um"].value),
                               spec.um_per_px, sigma_um=sig_um)
        # 1. stage -> camera calibration on fiducial 0 (SW-VIS calibrate_stage_mapping, 5 x 5 grid +-50 um)
        stage.move_to(s0[0], s0[1], 0.0)
        t0 = time.perf_counter()
        fit = calibrate_stage_mapping(cam, stage, cs, span_um=50.0, n=5, frames=1)
        dec = fit.decompose()
        axis_px = ((w_s - 1) / 2.0, (h_s - 1) / 2.0)
        calib = CameraCalibration(cam.serial, dec["um_per_px_u"], dec["um_per_px_v"], dec["theta_rad"],
                                  dec["flip_v"] > 0.5, axis_px, notes="Isaac Sim RTX cam-scope, MCORE-270")
        print(f"[scope] calibration {dec} rms {fit.rms_um:.4f} um", flush=True)
        # single-frame locator check against truth at the axis
        f = cam.grab(1)[0]
        r = locate_cross(f.data, cs)
        # 2. registration on the 4 global fiducials (guess = nominal mapping, as from the prealigner)
        guess = Similarity(0.0, 0.0, math.pi, 1.0, np.zeros(1), 0.0)
        tracker = Tracker(cam, cs, calib, frames=args.frames)
        reg = register_global(tracker, stage, guess)
        errs = registration_errors(truth, nominal, reg.measured_um, reg.fit.tx, reg.fit.ty, reg.fit.theta_rad,
                                   reg.fit.scale)
        t_reg = time.perf_counter() - t0
        print(f"[scope] registration {errs} residual rms {reg.fit.rms_um:.4f} um ({t_reg:.1f} s)", flush=True)
        # 3. autofocus: 30 runs from random starts within +-30 um on fiducial 0
        stage.move_to(s0[0], s0[1], 0.0)
        rng = np.random.default_rng(42)
        af = []
        t1 = time.perf_counter()
        for i in range(args.af_runs):
            z0 = float(rng.uniform(-30.0, 30.0))
            stage.move_to(z=z0)
            res = autofocus(cam, stage, z_center=z0)
            af.append({"start_um": round(z0, 3), "z_best_um": round(float(res.z_best), 4), "frames": res.frames})
            print(f"[scope] AF {i:2d}: start {z0:+7.2f} -> {res.z_best:+.4f} um ({res.frames} frames)", flush=True)
        t_af = time.perf_counter() - t1
        zb = np.array([x["z_best_um"] for x in af])
        out = {
            "roi": list(roi),
            "supersample": args.supersample,
            "white_level": model.white_level,
            "blur_sigma_um_in_focus": round(sig_um, 4),
            "calibration": {k: (round(v, 8) if isinstance(v, float) else v) for k, v in dec.items()}
            | {"rms_um": round(fit.rms_um, 5), "um_per_px_spec": spec.um_per_px},
            "single_frame_locate_px": [round(r.u + f.roi[0], 4), round(r.v + f.roi[1], 4)],
            "truth": {"wafer_xy_um": list(WAFER_XY_UM), "wafer_theta_rad": WAFER_THETA_RAD,
                      "tx": truth.tx, "ty": truth.ty, "theta_rad": truth.theta_rad},
            "registration": errs | {"fit_residual_rms_um": round(reg.fit.rms_um, 5),
                                    "fit_residuals_um": [round(float(v), 5) for v in reg.fit.residuals_um],
                                    "frames_per_fiducial": args.frames, "sw_vis_passed": reg.passed,
                                    "limit_um": REG_LIMIT_UM, "time_s": round(t_reg, 1),
                                    "passed": bool(errs["max_fiducial_err_um"] <= REG_LIMIT_UM and reg.passed)},
            "autofocus": {"runs": af, "mean_um": round(float(zb.mean()), 4), "sd_um": round(float(zb.std(ddof=1)), 4),
                          "three_sigma_um": round(3.0 * float(zb.std(ddof=1)), 4),
                          "bias_um": round(float(zb.mean()), 4), "limit_3sigma_um": AF_LIMIT_UM,
                          "frames_per_run": int(np.mean([x["frames"] for x in af])), "time_s": round(t_af, 1),
                          "passed": bool(3.0 * zb.std(ddof=1) <= AF_LIMIT_UM)},
            "grab_ms_median": round(float(np.median(cam.grab_ms)), 1),
            "vram_mib": _vram_mib(),
        }
        d = _load()
        d["scope"] = out
        _save(d)
        return out


# ------------------------------------------------------------------ cam-up
@_kit_phase
def phase_up(args) -> dict[str, Any]:
    if True:
        import camera_rig as R

        from mcore_isaac_rl.cam_targets import measure_part
        from mcore_isaac_rl.sensor_model import SensorModel, to_display_u8

        st, sim = _open_cell(args.usd)
        spec = load_camera_specs()["cam-up"]
        pose = camera_poses()["cam-up"]
        pt = R.up_inspect_point()
        parts = part_specs()
        paths = {k: R.build_up_target(st, p, pt) for k, p in parts.items()}
        R.build_up_ring_light(st)
        rc = R.attach(R.define_camera(st, spec, pose, supersample=args.supersample), "cpu", depth=True)
        model = SensorModel(spec, supersample=args.supersample)
        cam = R.IsaacCamera(rc, model, sim.render, focal_distance_m=pose.target_deck_m[2] - pose.eye_deck_m[2],
                            seed=5)
        # The parts are switched by visibility, which does not reset the renderer's temporal history as a stage move
        # does: the first part (0402) carried the non-reproducible first renders after attaching (dip 0.6302 / 0.629
        # in two runs). 64 renders shrink that start-up difference; the unmeasured pass below removes the rest.
        cam.warm_up(UP_WARMUP_RENDERS)
        out: dict[str, Any] = {"um_per_px": spec.um_per_px, "supersample": args.supersample, "parts": {}}
        # One unmeasured pass over all parts first (MCORE-266): the SOIC-8 and the die, measured after another part,
        # rendered bit-identically in every run, but the first part after the warm-up (0402) still came out as one of
        # two or three frames depending on renderer timing.
        for key in parts:
            R.show_up_part(st, paths, key)
            cam.settle()
        for key in parts:
            R.show_up_part(st, paths, key)
            # one settled frame per part, white level and measurement from that same frame (MCORE-266): two renders
            # after the part switch gave the first part (0402) one of three frames, depending on renderer timing
            lum = cam.settle()
            model.white_level = float(np.percentile(lum, 99.5))  # brightest 0.5 % at fill
            fr = cam.frame_from_lum(lum)
            res = measure_part(fr.data.astype(float), key, spec.um_per_px, parts[key])
            res["defocus_um"] = round(cam.last_defocus_um, 2)
            out["parts"][key] = res
            np.save(Path(args.work) / f"up_{key}.npy", fr.data)
            from PIL import Image

            Image.fromarray(to_display_u8(fr.data, spec.bits)).save(Path(args.work) / f"up_{key}.png")
            print(f"[up] {key}: {json.dumps(res['features'])} resolved={res['resolved']} "
                  f"dip={res['dip']}", flush=True)
        out["passed"] = all(p["resolved"] for p in out["parts"].values())
        out["vram_mib"] = _vram_mib()
        d = _load()
        d["up"] = out
        _save(d)
        return out


# ------------------------------------------------------------------ sample frames
def _save_frame(img_u8: np.ndarray, path: Path, caption: str, max_px: int = 1600) -> int:
    from PIL import Image, ImageDraw, ImageFont

    im = Image.fromarray(img_u8).convert("RGB")  # gray (h, w) or colour (h, w, 3)
    if im.width > max_px:
        im = im.resize((max_px, round(im.height * max_px / im.width)), Image.LANCZOS)
    bar = 30
    canvas = Image.new("RGB", (im.width, im.height + bar), (22, 25, 30))
    canvas.paste(im, (0, 0))
    try:
        font = ImageFont.truetype("arial.ttf", 15)
    except Exception:
        font = ImageFont.load_default()
    ImageDraw.Draw(canvas).text((10, im.height + 7), caption, fill=(235, 240, 245), font=font)
    canvas.save(path, format="PNG", optimize=True)
    return path.stat().st_size


@_kit_phase
def phase_frames(args) -> dict[str, Any]:
    if True:
        import camera_rig as R

        from mcore_isaac_rl.sensor_model import SensorModel, apply_rgb, to_display_u8

        st, sim = _open_cell(args.usd)
        specs = load_camera_specs()
        poses = camera_poses()
        fs = fiducial_spec()
        a = float(fs["global_xy_mm"].value) * 1e3
        nominal = np.array([[-a, -a], [a, -a], [a, a], [-a, a]])
        target = R.build_scope_target(st, poses["cam-scope"].target_deck_m, nominal,
                                      float(fs["global_arm_um"].value), float(fs["global_line_um"].value),
                                      WAFER_XY_UM, WAFER_THETA_RAD)
        stage = R.IsaacStage(target, repeat_um=0.0, enc_noise_um=0.0)
        truth = registration_truth(WAFER_XY_UM, WAFER_THETA_RAD)
        s0 = truth.apply(nominal[:1])[0]
        pt = R.up_inspect_point()
        soic = part_specs()["soic8"]
        R.build_up_target(st, soic, pt)
        R.build_up_ring_light(st)
        R.build_enclosure_lights(st)  # FRM-ENC amber strips: the light inside the closed cell (cam-spare)
        R.open_enclosure_glazing(st)  # room light through the glazing (not transmitted by RTX real-time)
        out = {}
        for role in ("cam-scope", "cam-up", "cam-spare"):
            spec = specs[role]
            rgb = spec.channels == 3  # cam-spare: tone-mapped colour overview, 2x supersampled
            rc = R.attach(R.define_camera(st, spec, poses[role], supersample=2 if rgb else 1), "cpu",
                          depth=not rgb, hdr=not rgb)
            model = SensorModel(spec, noise=True)
            focal = abs(poses[role].eye_deck_m[2] - poses[role].target_deck_m[2])
            cam = R.IsaacCamera(rc, model, sim.render, focal_distance_m=focal, seed=3)
            # Deterministic stills (MCORE-266): every image is taken from a settled frame (IsaacCamera.settle), and
            # the white level of the cam-up frame comes from that same frame. Taking it from an earlier frame let a
            # render that had not settled set the exposure: CI run 51521367236 wrote the SOIC-8 frame at 0.62x gain.
            if role == "cam-scope":
                stage.move_to(s0[0] + 1000.0, s0[1] + 1000.0, 0.0)
                model.white_level = float(np.median(cam.settle()))       # bare Au at fill
                n_white = cam.last_settle_frames
                stage.move_to(s0[0] + 120.0, s0[1] - 80.0, 0.0)  # fiducial off-centre in the full field
                lum = cam.settle()
            elif not rgb:
                lum = cam.settle()
                n_white = cam.last_settle_frames
                model.white_level = float(np.percentile(lum, 99.5))     # brightest 0.5 % at fill, this frame
            if rgb:
                model.supersample = 2
                cam.settle()  # RTX auto exposure has converged when the tone-mapped frame stops changing
                n_white = cam.last_settle_frames
                u8 = apply_rgb(model, np.asarray(rc.rgb.get_data()), np.random.default_rng(3))
                shape = list(u8.shape)
            else:
                fr = cam.frame_from_lum(lum)
                u8 = to_display_u8(fr.data, spec.bits)
                shape = list(fr.data.shape)
            print(f"[frames] {role}: settled after {n_white} / {cam.last_settle_frames} renders, white level "
                  f"{model.white_level:.4f}", flush=True)
            name = {"cam-scope": "p2b_cam_scope_frame.png", "cam-up": "p2b_cam_up_soic8.png",
                    "cam-spare": "p2b_cam_spare_frame.png"}[role]
            cap = {"cam-scope": f"cam-scope (PRS-OPT) RTX | {spec.width_px.value:g}x{spec.height_px.value:g} "
                                f"| {spec.um_per_px:.3f} um/px | ICD-05 200 um global cross on Au, Mono12",
                   "cam-up": f"cam-up (FDR-UPC) RTX | {spec.width_px.value:g}x{spec.height_px.value:g} | "
                             f"{spec.um_per_px:.3f} um/px | SOIC-8 on the BF LED ring, Mono12",
                   "cam-spare": "cam-spare RTX | 1280x720 RGB | cell overview, RTX tone mapper + sensor noise "
                                "(UNVERIFIED camera)"}[role]
            size = _save_frame(u8, IMG / name, cap)
            out[role] = {"file": f"img/{name}", "bytes": size, "shape": shape}
            print(f"[frames] {role}: {name} {size / 1024:.0f} KB", flush=True)
            rc.rgb.detach()
            if rc.depth is not None:
                rc.depth.detach()
        d = _load()
        d["frames"] = out
        _save(d)
        return out


# ------------------------------------------------------------------ report
def write_report() -> None:
    d = _load()
    specs = load_camera_specs()
    spec_rows = [r for s in specs.values() for r in s.source_rows()]
    mism = plane_mismatches(specs)
    poses = camera_poses()
    cell = load_cell_spec()
    d.update({"schema_version": "1.0", "plane_item": "MCORE-270",
              "timestamp_utc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
              "mcore_git_sha": cell.mcore_git_sha, "sources": spec_rows, "plane_vs_repo": mism,
              "poses": {k: {"eye_deck_m": p.eye_deck_m, "target_deck_m": p.target_deck_m, "source": p.source}
                        for k, p in poses.items()}})
    _save(d)
    L = ["# Phase 2b · RTX cameras: SW-VIS on rendered frames, cam-up resolution, sources", "",
         "- **Plane:** [MCORE-270](https://plane.raybello.com/voltpak/browse/MCORE-270/) (SW-ORC)",
         f"- **Timestamp (UTC):** `{d['timestamp_utc']}` · **Git SHA:** `{d['mcore_git_sha']}`", ""]
    sc = d.get("scope")
    if sc:
        rg, af = sc["registration"], sc["autofocus"]
        L += ["## 1. cam-scope (PRS-OPT): SW-VIS registration and autofocus on RTX frames", "",
              f"Orthographic RTX camera ({sc['roi'][2]} x {sc['roi'][3]} px ROI of the 2448 x 2048 sensor, rendered "
              f"{sc['supersample']}x supersampled), wafer carriage moved by `IsaacStage` (PRS stage axes, PRS-CXY "
              "repeat 1.67 um 1 sigma, 50 nm encoder noise). Sensor model: Airy-core PSF + thin-lens defocus from the "
              "rendered depth, 70 % full well on Au, shot + 2.5 e- read noise, Mono12. SW-VIS code unmodified "
              "(`platform/software/units/vision/04-build/src`).", "",
              f"- Wafer placed at **{sc['truth']['wafer_xy_um']} um, {math.degrees(sc['truth']['wafer_theta_rad']):.3f}"
              f" deg** on the chuck (ground truth). Calibration (5 x 5 grid, +-50 um): "
              f"`{sc['calibration']['um_per_px_u']:.6f}` / `{sc['calibration']['um_per_px_v']:.6f}` um/px "
              f"(spec {sc['calibration']['um_per_px_spec']:.4f}), rms {sc['calibration']['rms_um']} um.",
              f"- **Fiducial registration error (measured on-axis stage position - truth), per fiducial:** "
              f"`{rg['per_fiducial_err_norm_um']}` um → **max `{rg['max_fiducial_err_um']}` um** vs limit "
              f"≤ {rg['limit_um']} um → **{'PASS' if rg['passed'] else 'FAIL'}**.",
              f"- Fit error vs truth: dtx `{rg['fit_dtx_um']}` um, dty `{rg['fit_dty_um']}` um, dθ "
              f"`{rg['fit_dtheta_urad']}` µrad (`{rg['fit_dtheta_at_field_edge_um']}` um at the fiducial radius), "
              f"scale `{rg['fit_dscale_ppm']}` ppm; SW-VIS residual rms `{rg['fit_residual_rms_um']}` um "
              f"({rg['frames_per_fiducial']} frames per fiducial, {rg['time_s']} s).",
              f"- **Autofocus (SW-VIS `autofocus`, {len(af['runs'])} runs, starts within ±30 um):** mean "
              f"`{af['mean_um']}` um, 3σ **`{af['three_sigma_um']}` um** vs ≤ {af['limit_3sigma_um']} um → "
              f"**{'PASS' if af['passed'] else 'FAIL'}** ({af['frames_per_run']} frames per run, {af['time_s']} s "
              f"total on RBPC).",
              f"- Grab (render + CPU readback + sensor model) median `{sc['grab_ms_median']}` ms; VRAM "
              f"`{sc['vram_mib']}` MiB.", "",
              "Limit of the method: RTX renders geometric optics; diffraction and defocus are the sensor model's "
              "Gaussian (same physics as SW-VIS `synth`), driven by the rendered depth. Autofocus therefore tests "
              "SW-VIS's sweep and peak fit on RTX image content, not the optics' real through-focus PSF.", ""]
    up = d.get("up")
    if up:
        L += ["## 2. cam-up (FDR-UPC): parts at 4.929 um/px", "",
              f"Pinhole at the lens front principal plane, full sensor 1456 x 1088 rendered {up['supersample']}x "
              "supersampled; bright-field zone = 20 point LEDs on the LED PCB ring (upc_params LED_PCB_*); the 20° "
              "dark-field ring is not modelled. Part dims: EIA-0402, JEDEC MS-012 (external standards) and FDR-UPC "
              "design.md:30.", "",
              "| Part | Feature | Nominal [mm] | Measured [mm] | Error [px] | Source |", "|---|---|---:|---:|---:|---|"]
        for key, p in up["parts"].items():
            for name, f in p["features"].items():
                L.append(f"| {key} | {name} | `{f['nominal']}` | `{f['measured']}` | `{f['error_px']}` | "
                         f"{f['source']} |")
            L.append(f"| {key} | **resolved** (Rayleigh dip `{p['dip']}` ≥ 0.265) | | | | "
                     f"**{'PASS' if p['resolved'] else 'FAIL'}** |")
        L.append("")
    L += ["## 3. Sources (every optical number, read from the file at run time)", "",
          "| Role | Quantity | Value | Source |", "|---|---|---|---|"]
    L += [f"| {r['role']} | {r['quantity']} | `{r['value']}` | {r['source']} |" for r in spec_rows]
    L += ["", "## 4. Plane MCORE-270 scope vs repo (the repo wins)", "",
          "| Role | Quantity | Plane | Repo | Source | Status |", "|---|---|---|---|---|---|"]
    L += [f"| {m['role']} | {m['quantity']} | `{m['plane']}` | `{m['repo']}` | {m['source']} | **{m['status']}** |"
          for m in mism]
    L += ["", "## 5. Camera poses (deck frame D, m)", ""]
    L += [f"- `{k}`: eye `{tuple(round(v, 5) for v in p['eye_deck_m'])}` → target "
          f"`{tuple(round(v, 5) for v in p['target_deck_m'])}` ({p['source']})" for k, p in d["poses"].items()]
    bench = PACKAGE_ROOT / "benchmarks"
    br = json.loads((bench / "p2b_stream.json").read_text()) if (bench / "p2b_stream.json").exists() else None
    ui = json.loads((bench / "p2b_stream_ui.json").read_text()) if (bench / "p2b_stream_ui.json").exists() else None
    if br or ui:
        L += ["", "## 6. Live stream: Isaac Sim -> SW-ORC -> SW-UI (exit: >= 30 fps, < 50 ms glass-to-UI)", ""]
    if br:
        L += [f"`camera_bridge.py` on RBPC (RTX 5070 Ti, Ryzen 5 2600X): all three cameras rendered every loop "
              f"(cam-scope at 2x its 612 x 512 stream, cam-up at 2x its 728 x 544 stream = native, cam-spare RGB at "
              f"its 640 x 360 stream), sensor model on the GPU, gray8 (mono) and rgb8 (cam-spare) frames to the SW-ORC "
              f"hub. **{br['fps_per_stream']} fps per stream** over "
              f"{br['seconds']} s ({br['loops']} loops); loop p50 `{br['ms_p50']['loop']}` ms / p95 "
              f"`{br['ms_p95']['loop']}` ms (render `{br['ms_p50']['render']}`, sensor model + copy "
              f"`{br['ms_p50']['process']}`, send `{br['ms_p50']['send']}` ms p50); VRAM `{br['vram_mib']}` MiB.", ""]
    if ui:
        L += [f"Measured in the real SW-UI (web build served by `mcore-orc serve --sim --isaac-cameras`, Chromium with "
              f"GPU: {ui.get('webgl_renderer', '?')}), from the camera inset's own counters "
              "(`src/lib/camstream.ts`: latency = draw time - glass time, same host clock), "
              f"{ui['seconds_per_role']} s per role:", "",
              "| Stream | fps p50 (min) | Glass-to-UI p50 / p95 / max [ms] | ≥ 30 fps | < 50 ms |",
              "|---|---:|---:|---|---|"]
        for role, r in ui["roles"].items():
            L.append(f"| {role} | `{r['fps_p50']:.1f}` (`{r['fps_min']:.1f}`) | `{r['latency_ms_p50']:.1f}` / "
                     f"`{r['latency_ms_p95']:.1f}` / `{r['latency_ms_max']:.1f}` | "
                     f"**{'PASS' if r['fps_p50'] >= 30 else 'FAIL'}** | "
                     f"**{'PASS' if r['latency_ms_p95'] < 50 else 'FAIL'}** |")
        L += ["", "SW-ORC runs uvicorn without WebSocket per-message deflate: with it, deflating the noisy frames cost "
              "~40 ms per cam-up frame (60.7 ms p50 glass-to-client measured, 16.9 ms without)."]
    tc = bench / "p2b_tiled_camera.json"
    if tc.exists():
        t = json.loads(tc.read_text())
        L += ["", "## 7. Isaac Lab TiledCamera mode (vision-in-the-loop RL)", "",
              "`bench_tiled_camera.py`: per env a 100 mm wafer on a fork plate under one TiledCamera (RGB + depth), "
              "PhysX at 1/240 s, one render per step, 200 steps after 10 warm-up steps. VRAM = whole GPU 0 from "
              "nvidia-smi (about 1 GiB of it is the idle desktop). Limit: < 10 GiB.", "",
              "| Envs | Resolution | Step [ms] | Steps/s | Env-frames/s | VRAM [MiB] |",
              "|---:|---|---:|---:|---:|---:|"]
        L += [f"| {r['num_envs']} | {r['resolution'][0]} x {r['resolution'][1]} RGB + depth | `{r['step_ms']}` | "
              f"`{1000.0 / r['step_ms']:.1f}` | `{r['env_frames_per_s']}` | `{r['vram_mib']}` |" for r in t["results"]]
    L.append("")
    OUT_MD.write_text("\n".join(L), encoding="utf-8")
    print(f"[report] wrote {OUT_MD}", flush=True)


def main(argv: list[str] | None = None) -> int:
    os.environ.setdefault("CUDA_VISIBLE_DEVICES", "0")
    os.environ.setdefault("OMNI_KIT_ACCEPT_EULA", "YES")
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--phase", choices=("scope", "up", "frames", "report"), required=True)
    ap.add_argument("--usd", type=Path, default=PACKAGE_ROOT / "outputs" / "usd" / "mcore_cell.usd")
    ap.add_argument("--roi", type=int, default=1024)
    ap.add_argument("--supersample", type=int, default=2)
    ap.add_argument("--frames", type=int, default=25)
    ap.add_argument("--af-runs", type=int, default=30)
    ap.add_argument("--work", default=str(PACKAGE_ROOT / "outputs"))
    args = ap.parse_args(argv)
    Path(args.work).mkdir(parents=True, exist_ok=True)
    if args.phase == "report":
        write_report()
        return 0
    try:
        {"scope": phase_scope, "up": phase_up, "frames": phase_frames}[args.phase](args)
        write_report()
        return 0
    except Exception:
        import traceback

        traceback.print_exc()
        sys.stdout.flush()
        os._exit(1)


if __name__ == "__main__":
    sys.exit(main())
