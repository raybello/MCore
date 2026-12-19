#!/usr/bin/env python3
"""Realtime RTX camera bridge: Isaac Sim cam-scope / cam-up / cam-spare -> SW-ORC -> SW-UI (MCORE-270).

Plane: [MCORE-270](https://plane.raybello.com/voltpak/browse/MCORE-270/) (SW-ORC)

Renders the three ICD-06 cameras in the cell USD every frame (RTX real-time), keeps the frames on the GPU
(``HdrColor`` annotators on CUDA -> torch), runs the same sensor model as the verification
(``mcore_isaac_rl.sensor_model``: pixel integration, Airy + defocus blur, exposure, shot/read noise) at the stream
resolution, and pushes each frame to the SW-ORC frame hub (``mcore-orc serve --sim --isaac-cameras HOST:PORT``,
``mcore_orc/devices/isaac_camera.py``) with its glass time. SW-UI shows the stream in the camera inset and measures
glass-to-UI latency.

The scene moves so every stream is live: the PRS stage scans over a global fiducial and breathes in Z (defocus), the
SOIC-8 turns over the up-camera, the arm sweeps through the cam-spare view.

Usage (RBPC):
    # SW-ORC with the hub (WSL or the cell PC):  mcore-orc serve --sim --isaac-cameras 0.0.0.0:5571 --ui-dir <web build>
    C:\\venvs\\mcore-isaac\\Scripts\\python.exe scripts\\camera_bridge.py --hub 127.0.0.1:5571 --seconds 60
    # measure the renderer alone:  --no-send ;  record GIF clips into img/:  --record-gif
"""

from __future__ import annotations

import argparse
import json
import math
import os
import socket
import subprocess
import sys
import time
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
PACKAGE_ROOT = SCRIPT_DIR.parent
if str(PACKAGE_ROOT) not in sys.path:
    sys.path.insert(0, str(PACKAGE_ROOT))

import numpy as np  # noqa: E402

from mcore_isaac_rl.cam_targets import part_specs, registration_truth  # noqa: E402
from mcore_isaac_rl.camera_spec import camera_poses, fiducial_spec, load_camera_specs  # noqa: E402
from mcore_isaac_rl.frame_wire import encode_frame  # noqa: E402

# Stream resolution: integer box factor of the native sensor (operator view; the full-sensor frames are the
# verification path). cam-scope 2448 -> 612, cam-up 1456 -> 728, cam-spare 1280 -> 640.
STREAM_FACTOR = {"cam-scope": 4, "cam-up": 2, "cam-spare": 2}
HUB_DEG = (-60.0, -75.0, -45.0, 55.0, 0.0, 0.0)


def _vram_mib() -> int:
    try:
        out = subprocess.run(["nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader,nounits", "-i", "0"],
                             capture_output=True, text=True, timeout=10).stdout.strip()
        return int(out.splitlines()[0])
    except Exception:
        return -1


class HubLink:
    """TCP link to the SW-ORC frame hub; reconnects, never blocks the render loop for long."""

    def __init__(self, endpoint: str | None):
        self.endpoint = endpoint
        self.sock: socket.socket | None = None
        self.sent = 0
        self.t_next_try = 0.0

    def send(self, msg: bytes) -> None:
        if self.endpoint is None:
            return
        if self.sock is None:
            if time.monotonic() < self.t_next_try:
                return
            host, _, port = self.endpoint.rpartition(":")
            try:
                self.sock = socket.create_connection((host or "127.0.0.1", int(port)), timeout=0.5)
                self.sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
            except OSError:
                self.sock, self.t_next_try = None, time.monotonic() + 1.0
                return
        try:
            self.sock.sendall(msg)
            self.sent += 1
        except OSError:
            self.sock = None


def main(argv: list[str] | None = None) -> int:
    os.environ.setdefault("CUDA_VISIBLE_DEVICES", "0")
    os.environ.setdefault("OMNI_KIT_ACCEPT_EULA", "YES")
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--usd", type=Path, default=PACKAGE_ROOT / "outputs" / "usd" / "mcore_cell.usd")
    ap.add_argument("--hub", default="127.0.0.1:5571", help="SW-ORC frame hub HOST:PORT")
    ap.add_argument("--no-send", action="store_true", help="render and process only (renderer benchmark)")
    ap.add_argument("--seconds", type=float, default=30.0)
    ap.add_argument("--warmup", type=float, default=3.0)
    ap.add_argument("--record-gif", action="store_true", help="write short GIF clips of each stream into img/")
    ap.add_argument("--out", type=Path, default=PACKAGE_ROOT / "benchmarks" / "p2b_stream.json")
    args = ap.parse_args(argv)

    from isaaclab.app import AppLauncher

    app = AppLauncher({"headless": True, "enable_cameras": True, "kit_args": "--/app/vulkan=false"}).app
    try:
        import camera_rig as R
        import torch
        import verify_p2b_cameras as V
        import warp as wp
        from isaacsim.core.prims import SingleArticulation

        from mcore_isaac_rl.sensor_model import SensorModel, apply_rgb, luminance, to_display_u8

        st, sim = V._open_cell(args.usd)
        specs, poses = load_camera_specs(), camera_poses()
        fs = fiducial_spec()
        a = float(fs["global_xy_mm"].value) * 1e3
        nominal = np.array([[-a, -a], [a, -a], [a, a], [-a, a]])
        target = R.build_scope_target(st, poses["cam-scope"].target_deck_m, nominal,
                                      float(fs["global_arm_um"].value), float(fs["global_line_um"].value),
                                      V.WAFER_XY_UM, V.WAFER_THETA_RAD)
        stage = R.IsaacStage(target, repeat_um=0.0, enc_noise_um=0.0)
        s0 = registration_truth(V.WAFER_XY_UM, V.WAFER_THETA_RAD).apply(nominal[:1])[0]
        pt = R.up_inspect_point()
        soic_path = R.build_up_target(st, part_specs()["soic8"], pt)
        R.build_up_ring_light(st)
        R.build_enclosure_lights(st)  # FRM-ENC amber strips: the light inside the closed cell (cam-spare)
        R.open_enclosure_glazing(st)  # room light through the glazing (not transmitted by RTX real-time)
        arm = SingleArticulation(prim_path="/World/Arm", name="bridge_arm")
        sim.reset()
        arm.initialize()

        cams = {}
        for role in ("cam-scope", "cam-up", "cam-spare"):
            # render at 2x the stream resolution (pixel integration by a 2 x 2 box), same field of view
            f = STREAM_FACTOR[role]
            ss = 1 if specs[role].channels == 3 else min(2, f)  # RGB overview at stream size: frame-rate headroom
            rc = R.define_camera(st, specs[role], poses[role])
            w, h = int(specs[role].width_px.value) // f * ss, int(specs[role].height_px.value) // f * ss
            rc.resolution = (w, h)
            R.attach(rc, "cuda", depth=False, hdr=specs[role].channels == 1)  # cam-spare: tone-mapped RGB
            cams[role] = (rc, SensorModel(specs[role], supersample=ss, output_scale_px=float(f)))
        link = HubLink(None if args.no_send else args.hub)
        gif: dict[str, list[np.ndarray]] = {r: [] for r in cams}
        t_ms: dict[str, list[float]] = {"render": [], "process": [], "send": [], "loop": []}
        stage.move_to(s0[0] + 1000.0, s0[1] + 1000.0, 0.0)
        for _ in range(4):
            sim.render()
        for role, (rc, model) in cams.items():  # exposure from the first frame (see verify_p2b_cameras)
            if model.spec.channels == 3:
                continue  # RGB overview: RTX auto exposure
            lum = luminance(wp.to_torch(rc.rgb.get_data()), torch)
            # cam-scope: bare Au at fill; others: brightest 0.5 % at fill (auto exposure, UNVERIFIED target)
            ref = {"cam-scope": lum.median(), "cam-spare": 4.0 * lum.median()}.get(
                role, torch.quantile(lum.flatten()[::16], 0.995))
            model.white_level = float(ref)
        frame_id = 0
        t_start = time.perf_counter()
        t_end = t_start + args.warmup + args.seconds
        soic_prim = st.GetPrimAtPath(soic_path)
        from pxr import Gf, UsdGeom

        soic_xf = UsdGeom.Xformable(soic_prim)
        soic_xf.ClearXformOpOrder()  # rotate the part about the optical axis: T(axis) Rz T(-axis)
        soic_xf.AddTranslateOp(UsdGeom.XformOp.PrecisionDouble, "pivot").Set(Gf.Vec3d(pt[0], pt[1], 0.0))
        rot_op = soic_xf.AddRotateZOp()
        soic_xf.AddTranslateOp(UsdGeom.XformOp.PrecisionDouble, "pivotInv").Set(Gf.Vec3d(-pt[0], -pt[1], 0.0))
        measuring = False
        n_meas = 0
        while time.perf_counter() < t_end:
            t0 = time.perf_counter()
            t = t0 - t_start
            if not measuring and t >= args.warmup:
                measuring, t_meas0 = True, t0
                for v in t_ms.values():
                    v.clear()
            # scene motion
            stage.move_to(s0[0] + 150.0 * math.sin(2 * math.pi * t / 6.0),
                          s0[1] + 120.0 * math.sin(2 * math.pi * t / 4.0), 10.0 * math.sin(2 * math.pi * t / 8.0))
            rot_op.Set(6.0 * math.sin(2 * math.pi * t / 5.0))
            q = np.radians(np.array(HUB_DEG) + np.array([25.0, 10.0, -12.0, 15.0, 0.0, 30.0]) *
                           math.sin(2 * math.pi * t / 7.0))
            arm.set_joint_positions(q)
            sim.physics_sim_view.update_articulations_kinematic()
            sim.render()
            t1 = time.perf_counter()
            msgs = []
            frame_id += 1
            t_glass = time.time_ns()
            for role, (rc, model) in cams.items():
                if model.spec.channels == 3:
                    u8 = apply_rgb(model, wp.to_torch(rc.rgb.get_data()), xp=torch).contiguous().cpu().numpy()
                    enc = "rgb8"
                else:
                    lum = luminance(wp.to_torch(rc.rgb.get_data()), torch)
                    defocus = stage.true_position()[2] if role == "cam-scope" else 0.0
                    dn = model.apply(lum, defocus, xp=torch)
                    u8 = to_display_u8(dn, model.spec.bits, torch).contiguous().cpu().numpy()
                    enc = "gray8"
                h, w = u8.shape[:2]
                msgs.append(encode_frame({"role": role, "frame_id": frame_id, "t_glass_ns": t_glass, "w": w, "h": h,
                                          "encoding": enc, "source": "isaac-sim-rtx"}, u8.tobytes()))
                if args.record_gif and measuring and frame_id % 4 == 0 and len(gif[role]) < 36:
                    gif[role].append(u8)
            t2 = time.perf_counter()
            for m in msgs:
                link.send(m)
            t3 = time.perf_counter()
            if measuring:
                n_meas += 1
                t_ms["render"].append((t1 - t0) * 1e3)
                t_ms["process"].append((t2 - t1) * 1e3)
                t_ms["send"].append((t3 - t2) * 1e3)
                t_ms["loop"].append((t3 - t0) * 1e3)
        dur = time.perf_counter() - t_meas0
        res = {
            "plane_item": "MCORE-270",
            "seconds": round(dur, 2),
            "loops": n_meas,
            "fps_per_stream": round(n_meas / dur, 2),
            "streams": {r: {"native": [int(specs[r].width_px.value), int(specs[r].height_px.value)],
                            "stream": [int(specs[r].width_px.value) // STREAM_FACTOR[r],
                                       int(specs[r].height_px.value) // STREAM_FACTOR[r]]} for r in cams},
            "ms_p50": {k: round(float(np.median(v)), 2) for k, v in t_ms.items() if v},
            "ms_p95": {k: round(float(np.percentile(v, 95)), 2) for k, v in t_ms.items() if v},
            "sent_frames": link.sent,
            "hub": None if args.no_send else args.hub,
            "vram_mib": _vram_mib(),
        }
        args.out.write_text(json.dumps(res, indent=2) + "\n", encoding="utf-8")
        print(f"[bridge] {json.dumps(res)}", flush=True)
        if args.record_gif:
            from PIL import Image

            for role, frames in gif.items():
                if not frames:
                    continue
                wd = min(360, frames[0].shape[1])
                ht = round(frames[0].shape[0] * wd / frames[0].shape[1])
                ims = [Image.fromarray((f // 8) * 8).convert("RGB").resize((wd, ht))
                       .convert("P", palette=Image.ADAPTIVE, colors=64 if f.ndim == 3 else 32) for f in frames]
                path = PACKAGE_ROOT / "img" / f"p2b_{role.replace('-', '_')}_live.gif"
                ims[0].save(path, save_all=True, append_images=ims[1:], duration=133, loop=0, optimize=True)
                print(f"[bridge] {path.name} {path.stat().st_size / 1024:.0f} KB", flush=True)
        return 0
    except Exception:
        import traceback

        traceback.print_exc()
        sys.stdout.flush()
        os._exit(1)
    finally:
        app.close()


if __name__ == "__main__":
    sys.exit(main())
