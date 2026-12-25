"""Isaac Sim RTX camera rig for the MCore cell (MCORE-270): camera prims, targets, SW-VIS Camera/Stage adapters.

Plane: [MCORE-270](https://plane.raybello.com/voltpak/browse/MCORE-270/) (SW-ORC)

Imported by ``verify_p2b_cameras.py`` and ``camera_bridge.py`` after Kit has started (needs ``pxr``,
``omni.replicator``). Geometry, optics and photon numbers come from ``mcore_isaac_rl.camera_spec`` /
``cam_targets`` (sourced, GPU-free); this file only builds the USD and talks to the renderer.

* ``cam-scope``: orthographic camera on the PRS optical axis (telecentric 10x objective), ``IsaacStage`` moves a
  wafer carriage (Au film + ICD-05 global crosses) under it like PRS-CXY/PRS-FST move the chuck, with the stage
  axes of the PRS frame (rotated 90 deg in the deck, placements.yaml). Coaxial Koehler light = a distant light along
  the optical axis with the illumination NA of a filled pupil.
* ``cam-up``: pinhole on the FDR-UPC axis at the lens front principal plane, looking up at the inspection plane;
  bright-field ring = 20 point LEDs on the LED PCB ring (upc_params LED_PCB_*).
* ``cam-spare``: wide-angle pinhole (UNVERIFIED mount).
"""

from __future__ import annotations

import math
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import numpy as np

SCRIPT_DIR = Path(__file__).resolve().parent
PACKAGE_ROOT = SCRIPT_DIR.parent
if str(PACKAGE_ROOT) not in sys.path:
    sys.path.insert(0, str(PACKAGE_ROOT))

from mcore_isaac_rl.cam_targets import (  # noqa: E402
    SCRIBE_REFLECTANCE,
    PartSpec,
    au_reflectance,
    stage_axes_deck,
)
from mcore_isaac_rl.camera_spec import CameraPose, CameraSpec, cam_up_spec  # noqa: E402
from mcore_isaac_rl.kinematics_ref import make_transform, rot_to_quat_wxyz  # noqa: E402
from mcore_isaac_rl.mechanism_spec import text_value  # noqa: E402
from mcore_isaac_rl.sensor_model import SensorModel, luminance  # noqa: E402
from mcore_isaac_rl.sources import find_repo_root, repo_constant  # noqa: E402

REPO = find_repo_root(PACKAGE_ROOT)
SW_VIS_SRC = REPO / "platform" / "software" / "units" / "vision" / "04-build" / "src" / "src"
if str(SW_VIS_SRC) not in sys.path:
    sys.path.insert(0, str(SW_VIS_SRC))

UPC_PARAMS_REL = "stations/feeder-station/units/up-camera/02-design/calcs/upc_params.py"
OPT_RESULTS_REL = "stations/precision-station/units/microscope/02-design/calcs/optics_results.md"
# Orthographic camera: its height does not change the image. It sits 1.0 mm inside the 34.0 mm working distance and
# the pupil emitter 0.5 mm above it, both below the objective front face (no CAD part between them and the wafer).
SCOPE_CAMERA_HEIGHT_M = 0.033
SCOPE_LIGHT_HEIGHT_M = 0.0335
# IsaacCamera.settle: a frame is settled when its 99.5th percentile and mean luminance change by <= 0.5 % for 4
# renders in a row, after at least 16 renders (measured on RBPC: cam-up changes 0.1-0.3 % per render after the 3rd)
SETTLE_MIN_FRAMES = 16
SETTLE_MAX_FRAMES = 240
SETTLE_REL_TOL = 0.005
SETTLE_STABLE = 4
# IsaacCamera.warm_up: renders right after a camera is attached, before anything is measured. The first renders after
# attaching are not reproducible between processes (cam-scope median at the 2nd render: 3.238 or 3.348, measured on
# RBPC); after 16 renders every later frame was bit-identical in 3 of 3 processes.
WARMUP_RENDERS = 16


def configure_rtx(settings) -> None:
    """Deterministic, alias-free frames: no temporal AA / DLSS (a temporal filter moves sub-pixel edges between
    frames); pixel integration is done by supersampling in ``sensor_model``. No frame-rate limiter. The measurement
    cameras read linear ``HdrColor`` (before the tone mapper); the RGB overview camera reads the tone-mapped ``rgb``
    with RTX's default tone mapper and auto exposure, like the Phase 1 renders."""
    settings.set("/rtx/post/aa/op", 0)
    settings.set("/rtx/post/dlss/execMode", 0)
    settings.set("/rtx/post/motionblur/enabled", False)
    settings.set("/rtx/post/lensFlares/enabled", False)
    settings.set("/app/runLoops/main/rateLimitEnabled", False)


def look_at(eye, target, up_hint) -> np.ndarray:
    """USD camera world transform (+X right, +Y up, looking down -Z)."""
    e, t = np.asarray(eye, float), np.asarray(target, float)
    fwd = (t - e) / np.linalg.norm(t - e)
    up = np.asarray(up_hint, float)
    right = np.cross(fwd, up)
    if np.linalg.norm(right) < 1e-9:
        right = np.cross(fwd, np.array([1.0, 0.0, 0.0]))
    right /= np.linalg.norm(right)
    up = np.cross(right, fwd)
    return make_transform(np.column_stack([right, up, -fwd]), e)


def _set_matrix(prim, m: np.ndarray) -> None:
    from pxr import Gf, UsdGeom

    xf = UsdGeom.Xformable(prim)
    xf.ClearXformOpOrder()
    q = rot_to_quat_wxyz(m[:3, :3])
    xf.AddTranslateOp(UsdGeom.XformOp.PrecisionDouble).Set(Gf.Vec3d(*map(float, m[:3, 3])))
    xf.AddOrientOp(UsdGeom.XformOp.PrecisionDouble).Set(Gf.Quatd(float(q[0]), Gf.Vec3d(*map(float, q[1:]))))


def preview_material(stage, path: str, grey: float, metallic: float, roughness: float):
    """UsdPreviewSurface with a grey albedo = the material's reflectance at the camera wavelength."""
    from pxr import Gf, Sdf, UsdShade

    mat = UsdShade.Material.Define(stage, path)
    sh = UsdShade.Shader.Define(stage, f"{path}/Shader")
    sh.CreateIdAttr("UsdPreviewSurface")
    sh.CreateInput("diffuseColor", Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(grey, grey, grey))
    sh.CreateInput("metallic", Sdf.ValueTypeNames.Float).Set(float(metallic))
    sh.CreateInput("roughness", Sdf.ValueTypeNames.Float).Set(float(roughness))
    mat.CreateSurfaceOutput().ConnectToSource(sh.ConnectableAPI(), "surface")
    return mat


def _bind(prim, mat) -> None:
    from pxr import UsdShade

    UsdShade.MaterialBindingAPI.Apply(prim).Bind(mat)


def _box(stage, path: str, center, size, mat):
    from pxr import Gf, UsdGeom

    cube = UsdGeom.Cube.Define(stage, path)
    cube.CreateSizeAttr(1.0)
    xf = UsdGeom.Xformable(cube.GetPrim())
    xf.AddTranslateOp(UsdGeom.XformOp.PrecisionDouble).Set(Gf.Vec3d(*map(float, center)))
    xf.AddScaleOp(UsdGeom.XformOp.PrecisionDouble).Set(Gf.Vec3d(*map(float, size)))
    _bind(cube.GetPrim(), mat)
    return cube.GetPrim()


# ------------------------------------------------------------------ cameras
@dataclass
class RenderedCamera:
    role: str
    spec: CameraSpec
    pose: CameraPose
    prim_path: str
    resolution: tuple[int, int]
    supersample: int
    roi: tuple[int, int, int, int]  # on the full sensor
    rp: Any = None
    rgb: Any = None
    depth: Any = None


def define_camera(stage, spec: CameraSpec, pose: CameraPose, roi: tuple[int, int, int, int] | None = None,
                  supersample: int = 1, prim_path: str | None = None) -> RenderedCamera:
    """Camera prim whose image is exactly ``roi`` of the sensor (default full frame), ``supersample`` x finer."""
    from pxr import Gf, UsdGeom

    w_s, h_s = int(spec.width_px.value), int(spec.height_px.value)
    roi = roi or (0, 0, w_s, h_s)
    path = prim_path or f"/World/Cameras/{spec.role.replace('-', '_')}"
    cam = UsdGeom.Camera.Define(stage, path)
    ox, oy, rw, rh = roi
    # ROI centre offset from the sensor centre (pixels, u right / v down) -> aperture offset
    du = (ox + (rw - 1) / 2.0) - (w_s - 1) / 2.0
    dv = (oy + (rh - 1) / 2.0) - (h_s - 1) / 2.0
    if spec.projection == "orthographic":
        w_obj = rw * spec.um_per_px * 1e-6  # object-space width, m
        h_obj = rh * spec.um_per_px * 1e-6
        cam.CreateProjectionAttr(UsdGeom.Tokens.orthographic)
        # USD apertures are in tenths of a stage unit (m here): measured 290 px for a 200 um cross at 0.69 um/px
        cam.CreateHorizontalApertureAttr(w_obj * 10.0)
        cam.CreateVerticalApertureAttr(h_obj * 10.0)
        cam.CreateHorizontalApertureOffsetAttr(du * spec.um_per_px * 1e-6 * 10.0)
        cam.CreateVerticalApertureOffsetAttr(-dv * spec.um_per_px * 1e-6 * 10.0)
        near = 1e-4
    else:
        # pinhole: aperture = ROI on the sensor (mm), focal length = image distance (mm); only the ratio matters
        px_mm = float(spec.pixel_um.value) * 1e-3
        m = float(spec.magnification.value)
        f = float(spec.focal_mm.value) if spec.focal_mm is not None else 3.0
        img_dist = f * (1.0 + m) if spec.role == "cam-up" else f
        cam.CreateFocalLengthAttr(img_dist)
        cam.CreateHorizontalApertureAttr(rw * px_mm)
        cam.CreateVerticalApertureAttr(rh * px_mm)
        cam.CreateHorizontalApertureOffsetAttr(du * px_mm)
        cam.CreateVerticalApertureOffsetAttr(-dv * px_mm)
        # cam-up sits inside its own lens: clip the lens barrel, cover glass and hood (<= 18.7 mm from the
        # principal plane, upc_params LENS_TOP_Z / GLS_TOP_Z / HOD_Z1); the inspection plane is 60.7 mm away.
        near = 0.0192 if spec.role == "cam-up" else 0.01
    cam.CreateClippingRangeAttr(Gf.Vec2f(near, 5.0))
    _set_matrix(cam.GetPrim(), look_at(pose.eye_deck_m, pose.target_deck_m, pose.up))
    return RenderedCamera(spec.role, spec, pose, path, (rw * supersample, rh * supersample), supersample, roi)


def attach(rc: RenderedCamera, device: str = "cpu", depth: bool = False, hdr: bool = True) -> RenderedCamera:
    """Render product + colour annotator (``HdrColor`` = linear float radiance, no tone curve or 8-bit step)."""
    import omni.replicator.core as rep

    rc.rp = rep.create.render_product(rc.prim_path, rc.resolution)
    rc.rgb = rep.AnnotatorRegistry.get_annotator("HdrColor" if hdr else "rgb", device=device)
    rc.rgb.attach([rc.rp])
    if depth:
        rc.depth = rep.AnnotatorRegistry.get_annotator("distance_to_image_plane", device="cpu")
        rc.depth.attach([rc.rp])
    return rc


# ------------------------------------------------------------------ cam-scope target and stage
@dataclass
class ScopeTarget:
    path: str
    axis_deck_m: tuple[float, float, float]
    stage_axes: np.ndarray  # 2 x 2: deck xy = stage_axes @ stage xy
    wafer_xy_um: tuple[float, float]
    wafer_theta_rad: float
    fiducials_um: np.ndarray


def build_scope_target(stage, axis_deck_m, fiducials_um: np.ndarray, arm_um: float, line_um: float,
                       wafer_xy_um=(0.0, 0.0), wafer_theta_rad: float = 0.0, root: Path | None = None,
                       light_height_m: float = SCOPE_LIGHT_HEIGHT_M, light_intensity: float = 2.0e4) -> ScopeTarget:
    """Wafer carriage on the PRS chuck: Au film (wafer top at H_w at stage z = 0) with scribed crosses.

    Carriage frame = chuck frame (moves with the stage). The wafer sits on the chuck at ``wafer_xy_um`` /
    ``wafer_theta_rad`` (the prealignment error registration must find)."""
    from pxr import Gf, UsdGeom, UsdLux

    root = root or REPO
    au = au_reflectance(root)
    mats = "/World/ScopeTargetMaterials"
    m_au = preview_material(stage, f"{mats}/Au", au, 1.0, 0.25)
    m_si = preview_material(stage, f"{mats}/ScribedSi", SCRIBE_REFLECTANCE(root), 1.0, 0.25)
    carriage = UsdGeom.Xform.Define(stage, "/World/ScopeTarget")
    wafer = UsdGeom.Xform.Define(stage, "/World/ScopeTarget/Wafer")
    c, s = math.cos(wafer_theta_rad), math.sin(wafer_theta_rad)
    axes = stage_axes_deck(root)
    m = np.eye(4)
    r2 = axes @ np.array([[c, -s], [s, c]])
    m[:2, :2] = r2
    m[:2, 3] = axes @ (np.asarray(wafer_xy_um, float) * 1e-6)
    _set_matrix(wafer.GetPrim(), m)
    # Film: 100 mm wafer top 10 um thick slab, top at z = 0 of the carriage (= H_w at stage z = 0)
    _box(stage, "/World/ScopeTarget/Wafer/film", (0, 0, -5e-6), (0.100, 0.100, 10e-6), m_au)
    t = 1e-6  # scribed cross drawn 1 um proud of the film (avoids depth fighting; << DOF 8.8 um)
    for i, (fx, fy) in enumerate(np.asarray(fiducials_um, float) * 1e-6):
        _box(stage, f"/World/ScopeTarget/Wafer/cross{i}_h", (fx, fy, t / 2), (arm_um * 1e-6, line_um * 1e-6, t), m_si)
        _box(stage, f"/World/ScopeTarget/Wafer/cross{i}_v", (fx, fy, t / 2), (line_um * 1e-6, arm_um * 1e-6, t), m_si)
    _set_matrix(carriage.GetPrim(), make_transform(np.eye(3), axis_deck_m))
    # Coaxial Koehler bright field: the filled objective pupil is the light source the specular wafer reflects into
    # the camera. Model it as a disk emitter of the entrance-pupil diameter (optics_results.md: pupil 11.2 mm,
    # sigma ~ 1) just inside the objective front, facing the wafer.
    pupil_d = float(text_value(OPT_RESULTS_REL, r"pupil Ø([\d.]+)", root).value) * 1e-3
    lt = UsdLux.DiskLight.Define(stage, "/World/ScopeTargetLight")
    lt.CreateRadiusAttr(0.5 * pupil_d)
    lt.CreateIntensityAttr(float(light_intensity))
    lt.CreateColorAttr(Gf.Vec3f(1.0, 1.0, 1.0))
    _set_matrix(lt.GetPrim(), make_transform(np.eye(3), (axis_deck_m[0], axis_deck_m[1],
                                                          axis_deck_m[2] + light_height_m)))
    return ScopeTarget("/World/ScopeTarget", tuple(axis_deck_m), axes, tuple(wafer_xy_um), wafer_theta_rad,
                       np.asarray(fiducials_um, float))


@dataclass
class IsaacStage:
    """SW-VIS ``Stage`` protocol on the wafer carriage: position in um in the PRS stage frame.

    Like ``mcore_vision.stage.SimStage``: ``repeat_um`` is a random move error the encoder sees (read-back =
    command + move error + encoder noise), so it does not bias registration; the carriage is drawn at the true
    position. Defaults = the SW-VIS sim rig (PRS-CXY-R04 5 um 3 sigma, 50 nm encoder noise)."""

    target: ScopeTarget
    repeat_um: float = 1.67
    enc_noise_um: float = 0.05
    seed: int = 0
    _cmd: list[float] = field(default_factory=lambda: [0.0, 0.0, 0.0])
    _err: list[float] = field(default_factory=lambda: [0.0, 0.0, 0.0])

    def __post_init__(self) -> None:
        self._rng = np.random.default_rng(self.seed)
        self._apply()

    def _apply(self) -> None:
        import omni.usd

        st = omni.usd.get_context().get_stage()
        true = np.array(self._cmd) + np.array(self._err)
        xy = self.target.stage_axes @ (true[:2] * 1e-6)
        ax = np.asarray(self.target.axis_deck_m, float)
        _set_matrix(st.GetPrimAtPath(self.target.path),
                    make_transform(np.eye(3), (ax[0] + xy[0], ax[1] + xy[1], ax[2] + true[2] * 1e-6)))

    def move_to(self, x: float | None = None, y: float | None = None, z: float | None = None) -> None:
        for i, val in enumerate((x, y, z)):
            if val is not None:
                self._cmd[i] = float(val)
                self._err[i] = float(self._rng.normal() * (self.repeat_um if i < 2 else 0.0))
        self._apply()

    def position(self) -> tuple[float, float, float]:
        n = self._rng.normal(size=3) * self.enc_noise_um
        return tuple(float(c + e + k) for c, e, k in zip(self._cmd, self._err, n))  # type: ignore[return-value]

    def true_position(self) -> tuple[float, float, float]:
        return tuple(float(c + e) for c, e in zip(self._cmd, self._err))  # type: ignore[return-value]


@dataclass
class IsaacCamera:
    """SW-VIS ``Camera`` protocol on an RTX render product: rendered luminance -> ``SensorModel`` -> Mono12 Frame.

    Defocus comes from the rendered depth (``distance_to_image_plane`` at the ROI centre) against the focal plane,
    so the blur follows the geometry the renderer actually drew."""

    rc: RenderedCamera
    model: SensorModel
    render: Any  # callable that advances the renderer one frame
    focal_distance_m: float
    serial: str = "ISAAC-SIM"
    exposure_us: float = 207.0
    seed: int = 0
    last_defocus_um: float = 0.0
    last_settle_frames: int = 0
    grab_ms: list[float] = field(default_factory=list)
    _n: int = 0

    def __post_init__(self) -> None:
        self._rng = np.random.default_rng(self.seed)

    @property
    def roi(self) -> tuple[int, int, int, int]:
        return self.rc.roi

    def set_exposure(self, us: float) -> None:
        self.exposure_us = float(us)

    def set_roi(self, roi) -> None:
        raise NotImplementedError("the RTX camera ROI is fixed when the render product is created")

    def render_lum(self) -> np.ndarray:
        for _ in range(2):  # one frame of latency between a USD edit and the annotator
            self.render()
        rgba = np.asarray(self.rc.rgb.get_data())
        return luminance(rgba)

    def warm_up(self, n: int = WARMUP_RENDERS) -> None:
        """Render ``n`` frames right after the camera is attached, so that every frame measured afterwards is the same
        in every run (MCORE-266: the white level read in the first renders made the autofocus Monte Carlo differ)."""
        for _ in range(n):
            self.render()

    def settle(self, min_frames: int = SETTLE_MIN_FRAMES, max_frames: int = SETTLE_MAX_FRAMES,
               rel_tol: float = SETTLE_REL_TOL, stable: int = SETTLE_STABLE) -> np.ndarray:
        """Render until the frame stops changing and return its luminance (the CI sample stills, MCORE-266).

        A fixed number of renders after a camera is attached or the scene changes does not always reach the same
        frame: which frame the annotator returns depends on the renderer's timing, and RTX lighting and auto
        exposure converge over frames. Render at least ``min_frames``, then until the 99.5th percentile and the mean
        luminance have changed by at most ``rel_tol`` for ``stable`` renders in a row. Raises when that does not
        happen within ``max_frames`` (a frame that never settles is not a representative image)."""
        prev: tuple[float, float] | None = None
        run = 0
        for i in range(1, max_frames + 1):
            self.render()
            rgba = np.asarray(self.rc.rgb.get_data())
            if rgba.size == 0:
                prev, run = None, 0
                continue
            lum = luminance(rgba)
            s = (float(np.percentile(lum, 99.5)), float(lum.mean()))
            ok = prev is not None and all(abs(a - b) <= rel_tol * max(abs(b), 1e-12) for a, b in zip(s, prev))
            run = run + 1 if ok else 0
            prev = s
            if i >= min_frames and run >= stable:
                self.last_settle_frames = i
                return lum
        raise RuntimeError(f"{self.rc.role}: frame did not settle within {max_frames} renders "
                           f"(last p99.5 / mean {prev})")

    def frame_from_lum(self, lum: np.ndarray):
        """One Mono frame from an already rendered luminance (e.g. from ``settle``): defocus + sensor model."""
        from mcore_vision.types import Frame

        self.last_defocus_um = self.defocus_um()
        data = self.model.apply(lum, self.last_defocus_um, self._rng)
        self._n += 1
        t_ns = time.monotonic_ns()
        return Frame(data, self._n, t_ns, t_ns, self.exposure_us, self.serial, self.rc.roi)

    def defocus_um(self) -> float:
        if self.rc.depth is None:
            return 0.0
        d = np.asarray(self.rc.depth.get_data(), dtype=np.float64)
        c = d[np.isfinite(d)]  # median over the ROI: the surface that fills the view (film, part face)
        return float((self.focal_distance_m - np.median(c)) * 1e6) if c.size else 0.0

    def grab(self, n: int = 1):
        from mcore_vision.types import Frame

        out = []
        for _ in range(n):
            t0 = time.perf_counter()
            lum = self.render_lum()
            self.last_defocus_um = self.defocus_um()
            data = self.model.apply(lum, self.last_defocus_um, self._rng)
            self._n += 1
            t_ns = time.monotonic_ns()
            out.append(Frame(data, self._n, t_ns, t_ns, self.exposure_us, self.serial, self.rc.roi))
            self.grab_ms.append((time.perf_counter() - t0) * 1e3)
        return out

    def close(self) -> None:
        pass


# ------------------------------------------------------------------ cam-up target and ring light
def build_up_target(stage, part: PartSpec, inspect_deck_m) -> str:
    """Part held face-down at the FDR-UPC inspection plane (its underside = the imaged face at the plane)."""
    from pxr import UsdGeom

    path = f"/World/UpTarget/{part.key}"
    UsdGeom.Xform.Define(stage, "/World/UpTarget")
    xf = UsdGeom.Xform.Define(stage, path)
    xf.AddTranslateOp(UsdGeom.XformOp.PrecisionDouble, "show")  # show_up_part: 0 at the plane, else 1 m aside
    mats = {}
    for k, (grey, metal, rough) in part.materials.items():
        mats[k] = preview_material(stage, f"/World/UpTargetMaterials/{part.key}_{k}", grey, metal, rough)
    for i, b in enumerate(part.boxes_mm):
        cx, cy, z0, sx, sy, sz, mat = b
        _box(stage, f"{path}/b{i}", (inspect_deck_m[0] + cx * 1e-3, inspect_deck_m[1] + cy * 1e-3,
                                     inspect_deck_m[2] + (z0 + sz / 2) * 1e-3), (sx * 1e-3, sy * 1e-3, sz * 1e-3),
             mats[mat])
    return path


def show_up_part(stage, paths: dict[str, str], key: str) -> None:
    """Put part ``key`` at the inspection plane and park the others 1 m aside (a transform edit reaches the renderer
    on the next frame; toggling ``active`` was seen to leave the previous part drawn)."""
    from pxr import Gf, UsdGeom

    for k, p in paths.items():
        op = UsdGeom.Xformable(stage.GetPrimAtPath(p)).GetOrderedXformOps()[0]
        op.Set(Gf.Vec3d(0.0, 0.0, 0.0) if k == key else Gf.Vec3d(1.0, 0.0, 0.0))


def build_up_ring_light(stage, root: Path | None = None, intensity: float = 2.0e5) -> list[str]:
    """FDR-UPC bright-field zone: 20 LEDs (design.md Zone 1) on the LED PCB ring between LED_PCB_ID and LED_PCB_OD
    at LED_PCB_Z on the FDR-UPC axis. The 20 deg dark-field side ring is not modelled (no geometry in upc_params)."""
    from pxr import Gf, UsdGeom, UsdLux

    root = root or REPO
    rc = lambda n: float(repo_constant(UPC_PARAMS_REL, n, root).value)  # noqa: E731
    ax = repo_constant(UPC_PARAMS_REL, "ORIGIN_D", root).value
    r = 0.25 * (rc("LED_PCB_ID") + rc("LED_PCB_OD")) * 1e-3
    z = (rc("LED_PCB_Z") + rc("LED_PCB_T")) * 1e-3
    paths = []
    UsdGeom.Scope.Define(stage, "/World/UpRingLight")
    for i in range(20):
        a = 2 * math.pi * i / 20
        p = f"/World/UpRingLight/led{i:02d}"
        lt = UsdLux.SphereLight.Define(stage, p)
        lt.CreateRadiusAttr(0.0015)
        lt.CreateIntensityAttr(intensity)
        lt.CreateColorAttr(Gf.Vec3f(1.0, 1.0, 1.0))
        UsdGeom.Xformable(lt.GetPrim()).AddTranslateOp(UsdGeom.XformOp.PrecisionDouble).Set(
            Gf.Vec3d(ax[0] * 1e-3 + r * math.cos(a), ax[1] * 1e-3 + r * math.sin(a), z))
        paths.append(p)
    return paths


def up_inspect_point(root: Path | None = None) -> tuple[float, float, float]:
    spec = cam_up_spec(root or REPO)
    ax = spec.extra["axis_xy_deck_mm"].value
    z = float(spec.extra["hood_top_z_deck_mm"].value) + float(spec.extra["wd_cover_glass_mm"].value)
    return (ax[0] * 1e-3, ax[1] * 1e-3, z * 1e-3)


# Amber 590 nm as sRGB (approximate, display only) and an emitter intensity tuned for the overview camera: the strips
# are specified electrically (9 W, enc_calcs L2), not photometrically, so the intensity is UNVERIFIED.
AMBER_RGB = (1.0, 0.62, 0.05)
STRIP_INTENSITY = 6.0e4


def build_enclosure_lights(stage, root: Path | None = None) -> list[str]:
    """FRM-ENC-R05 cell light (``camera_spec.enclosure_lights``) as two rect lights facing down. With the
    enclosure closed they are the light inside the cell, so the overview camera needs them."""
    from pxr import Gf, UsdGeom, UsdLux

    from mcore_isaac_rl.camera_spec import enclosure_lights

    paths = []
    UsdGeom.Scope.Define(stage, "/World/EnclosureLights")
    for s in enclosure_lights(root or REPO):
        p = f"/World/EnclosureLights/{s.name}"
        lt = UsdLux.RectLight.Define(stage, p)
        lt.CreateWidthAttr(s.length_m)
        lt.CreateHeightAttr(s.width_m)
        lt.CreateIntensityAttr(STRIP_INTENSITY)
        lt.CreateColorAttr(Gf.Vec3f(*AMBER_RGB))
        UsdGeom.Xformable(lt.GetPrim()).AddTranslateOp(UsdGeom.XformOp.PrecisionDouble).Set(Gf.Vec3d(*s.centre_deck_m))
        paths.append(p)
    return paths


def open_enclosure_glazing(stage) -> int:
    """Let room light into the closed cell: FRM-ENC panels pass room light through their amber film (FRM-ENC design
    7), but RTX real-time does not transmit light through the glazing, so the panel and door bodies (and their
    opaque twin duplicates) are hidden, as in the Phase 1 renders (render_p1_views.py). Returns the count hidden."""
    from pxr import UsdGeom

    enc = stage.GetPrimAtPath("/World/Units/FRM_ENC")
    n = 0
    if enc:
        for child in enc.GetChildren():
            attr = child.GetAttribute("mcore:partName")
            pname = (attr.Get() if attr else "") or child.GetName()
            if any(tok in pname.lower() for tok in ("_solid", "_twin", "_pc", "door_")):
                UsdGeom.Imageable(child).MakeInvisible()
                n += 1
    return n
