"""ICD-06 section 6.4 camera roles for the Isaac Sim RTX cell: every optical number read from its source file.

Plane: [MCORE-270](https://plane.raybello.com/voltpak/browse/MCORE-270/) (SW-ORC Phase 2b)

``cam-scope`` (PRS-OPT microscope), ``cam-up`` (FDR-UPC up-looking camera) and ``cam-spare`` (cell overview).
Numbers are parsed from the owning unit's design / calcs file at run time (``SourcedValue`` with ``path:line``),
never copied. ``cam-spare`` has no part number, mount or optics anywhere in the repository: all its numbers are
``UNVERIFIED`` placeholders (Plane MCORE-270 scope text), listed as such in the source table.

Camera models (simulation choices, stated in the report):

* ``cam-scope``: the Mitutoyo M Plan Apo 10x is object-side telecentric, so the RTX camera is **orthographic**
  with an object-space width = sensor width x pixel / M. Defocus, diffraction and noise are applied by
  ``sensor_model`` (thin-lens geometric blur + Airy-core Gaussian, the same physics as SW-VIS ``synth``).
* ``cam-up``: 25 mm lens + 17.5 mm extension is an entocentric lens; RTX **pinhole** at the front principal plane,
  image distance f (1 + M) so that the inspection plane is imaged at M.
* ``cam-spare``: wide-angle pinhole, UNVERIFIED.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from pathlib import Path

import yaml

from .mechanism_spec import text_value
from .sources import SourcedValue, find_repo_root, repo_constant

OPT_DESIGN_REL = "stations/precision-station/units/microscope/02-design/design.md"
OPT_RESULTS_REL = "stations/precision-station/units/microscope/02-design/calcs/optics_results.md"
OPT_CALCS_REL = "stations/precision-station/units/microscope/02-design/calcs/optics_calcs.py"
UPC_PARAMS_REL = "stations/feeder-station/units/up-camera/02-design/calcs/upc_params.py"
UPC_DESIGN_REL = "stations/feeder-station/units/up-camera/02-design/design.md"
ICD06_REL = "00-program/interfaces/ICD-06-device-protocols.md"
ICD05_REL = "00-program/interfaces/ICD-05-dft-pad-array.md"
PLACEMENTS_REL = "00-program/layout/placements.yaml"

UNVERIFIED = "UNVERIFIED"


def _unverified(name: str, value: float, why: str) -> SourcedValue:
    return SourcedValue(name=name, value=value, path=f"{UNVERIFIED}: {why}", line=0)


def _ref(sv: SourcedValue) -> str:
    return sv.path if sv.line == 0 else sv.ref


@dataclass(frozen=True)
class CameraSpec:
    """One ICD-06 camera role. Lengths in micrometres / millimetres as named; poses in the deck frame (m)."""

    role: str
    unit: str
    projection: str  # "orthographic" | "perspective"
    width_px: SourcedValue
    height_px: SourcedValue
    pixel_um: SourcedValue
    magnification: SourcedValue
    fps: SourcedValue
    wavelength_nm: SourcedValue
    bits: int
    full_well_e: SourcedValue
    read_noise_e: SourcedValue
    fill: SourcedValue  # background (bright reference) level as a fraction of full well
    na: SourcedValue | None = None  # object-side NA (cam-scope)
    f_number: SourcedValue | None = None  # working f-number (cam-up)
    focal_mm: SourcedValue | None = None  # lens focal length (cam-up, cam-spare)
    dof_um: SourcedValue | None = None  # quoted full depth of field
    distortion_pct: SourcedValue | None = None
    extra: dict[str, SourcedValue] = field(default_factory=dict)
    channels: int = 1  # 1 = mono measurement camera (linear HDR + sensor model), 3 = RGB overview (tone-mapped)

    @property
    def um_per_px(self) -> float:
        return float(self.pixel_um.value) / float(self.magnification.value)

    @property
    def fov_mm(self) -> tuple[float, float]:
        return (self.width_px.value * self.um_per_px * 1e-3, self.height_px.value * self.um_per_px * 1e-3)

    @property
    def sensor_mm(self) -> tuple[float, float]:
        return (self.width_px.value * self.pixel_um.value * 1e-3, self.height_px.value * self.pixel_um.value * 1e-3)

    def psf_sigma_um(self) -> float:
        """Diffraction PSF as a Gaussian fitted to the Airy core, object side: 0.21 lambda / NA (SW-VIS synth)."""
        lam = self.wavelength_nm.value * 1e-3
        na = self.object_na()
        return 0.21 * lam / na

    def object_na(self) -> float:
        if self.na is not None:
            return float(self.na.value)
        if self.f_number is not None:
            # working f-number N_w = N (1 + M) on the image side; object-side NA = M / (2 N_w)
            m = float(self.magnification.value)
            n_w = float(self.f_number.value) * (1.0 + m)
            return m / (2.0 * n_w)
        return 0.05  # cam-spare: UNVERIFIED wide-angle, effectively in focus

    def defocus_sigma_um(self, defocus_um: float) -> float:
        """Geometric thin-lens blur for a surface ``defocus_um`` from focus, as a Gaussian (sigma = radius / 2)."""
        na = self.object_na()
        r = abs(defocus_um) * na / math.sqrt(1.0 - na * na)
        return 0.5 * r

    def source_rows(self) -> list[dict[str, str]]:
        rows = []
        for name in ("width_px", "height_px", "pixel_um", "magnification", "fps", "wavelength_nm", "full_well_e",
                     "read_noise_e", "fill", "na", "f_number", "focal_mm", "dof_um", "distortion_pct"):
            sv = getattr(self, name)
            if sv is not None:
                rows.append({"role": self.role, "quantity": name, "value": f"{sv.value:g}", "source": _ref(sv)})
        for name, sv in self.extra.items():
            val = sv.value if not isinstance(sv.value, float) else f"{sv.value:g}"
            rows.append({"role": self.role, "quantity": name, "value": str(val), "source": _ref(sv)})
        rows.append({"role": self.role, "quantity": "um_per_px (derived)", "value": f"{self.um_per_px:.4f}",
                     "source": "pixel_um / magnification"})
        return rows


def _placements(root: Path) -> dict:
    return yaml.safe_load((root / PLACEMENTS_REL).read_text(encoding="utf-8"))


def cam_scope_spec(root: Path | None = None) -> CameraSpec:
    root = root or find_repo_root()
    tv = lambda rel, pat, g=1: text_value(rel, pat, root, g)  # noqa: E731
    contrast = tv(OPT_RESULTS_REL, r"full well, (\d+) % contrast")
    au = tv(OPT_CALCS_REL, r"ret = ([\d.]+) \* .*Au reflectance")
    return CameraSpec(
        role="cam-scope",
        unit="PRS-OPT",
        projection="orthographic",
        width_px=tv(OPT_DESIGN_REL, r"IMX250 mono global shutter, (\d+) ×"),
        height_px=tv(OPT_DESIGN_REL, r"IMX250 mono global shutter, \d+ × (\d+)"),
        pixel_um=tv(OPT_DESIGN_REL, r"MP\), ([\d.]+) µm, \d+ fps"),
        magnification=tv(OPT_DESIGN_REL, r"→ M = ([\d.]+), [\d.]+ µm/px"),
        fps=tv(OPT_DESIGN_REL, r"µm, (\d+) fps ≥ 30"),
        wavelength_nm=tv(OPT_DESIGN_REL, r"M590L4 (\d+) nm amber"),
        bits=12,
        full_well_e=SourcedValue("full_well_e", tv(OPT_DESIGN_REL, r"Camera full well (\d+) ke").value * 1e3,
                                 OPT_DESIGN_REL, tv(OPT_DESIGN_REL, r"Camera full well (\d+) ke").line),
        read_noise_e=tv(OPT_DESIGN_REL, r"read noise ([\d.]+) e⁻, body"),
        fill=SourcedValue("fill", tv(OPT_RESULTS_REL, r"Exposure to (\d+) % full well").value / 100.0,
                          OPT_RESULTS_REL, tv(OPT_RESULTS_REL, r"Exposure to (\d+) % full well").line),
        na=tv(OPT_DESIGN_REL, r"10×, NA ([\d.]+), WD"),
        dof_um=tv(OPT_DESIGN_REL, r"DOF ([\d.]+) µm;"),
        distortion_pct=_unverified("distortion_pct", 0.0, "no PRS-OPT distortion figure; plan apo assumed 0"),
        extra={
            "wd_mm": tv(OPT_DESIGN_REL, r"NA [\d.]+, WD ([\d.]+) mm"),
            "fov_w_mm_quoted": tv(OPT_DESIGN_REL, r"FOV ([\d.]+) × [\d.]+ mm \(calcs"),
            "fov_h_mm_quoted": tv(OPT_DESIGN_REL, r"FOV [\d.]+ × ([\d.]+) mm \(calcs"),
            "um_per_px_quoted": tv(OPT_DESIGN_REL, r"M = [\d.]+, ([\d.]+) µm/px"),
            "exposure_us": tv(OPT_RESULTS_REL, r"Exposure to 70 % full well \| (\d+)"),
            "au_reflectance": au,
            "scribe_contrast": SourcedValue("scribe_contrast", contrast.value / 100.0, contrast.path, contrast.line),
            "icd06_pixel_size_um": tv(ICD06_REL, r"pixel_size_um: ([\d.]+)\s+# PRS-OPT"),
            "icd06_magnification": tv(ICD06_REL, r"magnification: ([\d.]+)\s+# 200 mm"),
            "icd06_fps": tv(ICD06_REL, r"fps: (\d+)\s+# ≥ 30"),
            "icd06_exposure_us": tv(ICD06_REL, r"exposure_us: (\d+)\s+# start value"),
        },
    )


def cam_up_spec(root: Path | None = None) -> CameraSpec:
    root = root or find_repo_root()
    rc = lambda name: repo_constant(UPC_PARAMS_REL, name, root)  # noqa: E731
    tv = lambda rel, pat, g=1: text_value(rel, pat, root, g)  # noqa: E731
    ext, f = rc("EXT_TUBE_L"), rc("LENS_FOCAL_MM")
    mag = SourcedValue("MAGNIFICATION", float(ext.value) / float(f.value), UPC_PARAMS_REL,
                       repo_constant(UPC_PARAMS_REL, "LENS_FOCAL_MM", root).line + 1)
    fw = rc("SENSOR_FW_E")
    return CameraSpec(
        role="cam-up",
        unit="FDR-UPC",
        projection="perspective",
        width_px=rc("SENSOR_PX_W"),
        height_px=rc("SENSOR_PX_H"),
        pixel_um=rc("PIXEL_PITCH_UM"),
        magnification=mag,
        fps=tv(UPC_DESIGN_REL, r"`(\d+) fps` \(`≥ 30 fps`"),
        wavelength_nm=rc("WAVELENGTH_NM"),
        bits=12,
        full_well_e=SourcedValue(fw.name, float(fw.value), fw.path, fw.line),
        read_noise_e=_unverified("read_noise_e", 2.5, "no IMX296 read noise in FDR-UPC; IMX250 figure used"),
        fill=_unverified("fill", 0.70, "no FDR-UPC exposure target; PRS-OPT 70 % used"),
        f_number=rc("F_NUMBER"),
        focal_mm=f,
        dof_um=SourcedValue("dof_um", tv(UPC_DESIGN_REL, r"\*\*`([\d.]+) mm` \(`±").value * 1e3, UPC_DESIGN_REL,
                            tv(UPC_DESIGN_REL, r"\*\*`([\d.]+) mm` \(`±").line),
        distortion_pct=tv(UPC_DESIGN_REL, r"\(`< ([\d.]+)%` TV distortion\)"),
        extra={
            "ext_tube_mm": ext,
            "wd_cover_glass_mm": rc("WD_COVER_GLASS_MM"),
            "hood_top_z_deck_mm": rc("HOD_Z1"),
            "axis_xy_deck_mm": rc("ORIGIN_D"),
            "quoted_um_per_px": tv(UPC_DESIGN_REL, r"\*\*`([\d.]+) µm/px`\*\*"),
            "quoted_fov_w_mm": tv(UPC_DESIGN_REL, r"\*\*`([\d.]+) × [\d.]+ mm`\*\*"),
            "quoted_fov_h_mm": tv(UPC_DESIGN_REL, r"\*\*`[\d.]+ × ([\d.]+) mm`\*\*"),
            "bf_ring_deg": tv(UPC_DESIGN_REL, r"Zone 1 \(Brightfield (\d+)°\)"),
            "df_ring_deg": tv(UPC_DESIGN_REL, r"Zone 2 \(Darkfield (\d+)° grazing\)"),
            "soic8_lead_span_mm": tv(UPC_DESIGN_REL, r"lead-to-lead \(`([\d.]+) × [\d.]+ mm`"),
            "soic8_lead_span_y_mm": tv(UPC_DESIGN_REL, r"lead-to-lead \(`[\d.]+ × ([\d.]+) mm`"),
            "die_mm": tv(UPC_DESIGN_REL, r"bare Si die up to `(\d+) × \d+ mm`"),
            "icd06_object_um_per_px_max": tv(ICD06_REL, r'object_um_per_px: "≤ (\d+)"'),
            "icd06_pixel_size_um": tv(ICD06_REL, r"cam-up:\s+\{pixel_size_um: ([\d.]+)"),
        },
    )


def cam_spare_spec() -> CameraSpec:
    why = "no cam-spare part number, mount or optics in the repo (MCORE-270 scope text only)"
    return CameraSpec(
        role="cam-spare",
        unit="FRM-ENC (no unit owns cam-spare)",
        projection="perspective",
        width_px=_unverified("width_px", 1280, why),
        height_px=_unverified("height_px", 720, why),
        pixel_um=_unverified("pixel_um", 3.0, why),
        magnification=_unverified("magnification", 1.0, why + " (not meaningful for a wide-angle camera)"),
        fps=_unverified("fps", 30, why),
        wavelength_nm=_unverified("wavelength_nm", 550, why + " (RGB camera, cell lighting)"),
        bits=8,
        full_well_e=_unverified("full_well_e", 6000.0, why),
        read_noise_e=_unverified("read_noise_e", 3.0, why),
        fill=_unverified("fill", 0.5, why),
        focal_mm=_unverified("focal_mm", 2.8, why + " (wide angle, about 100 deg horizontal on a 1/2.7 in sensor)"),
        channels=3,  # RGB overview camera (MCORE-270 scope text)
    )


def load_camera_specs(root: Path | None = None) -> dict[str, CameraSpec]:
    root = root or find_repo_root()
    return {"cam-scope": cam_scope_spec(root), "cam-up": cam_up_spec(root), "cam-spare": cam_spare_spec()}


# ------------------------------------------------------------------ scene geometry from placements / CAD
@dataclass(frozen=True)
class CameraPose:
    """Where a camera sits in the deck frame D (m) and what it looks at."""

    role: str
    eye_deck_m: tuple[float, float, float]
    target_deck_m: tuple[float, float, float]
    up: tuple[float, float, float]
    source: str


def camera_poses(root: Path | None = None) -> dict[str, CameraPose]:
    """Deck-frame poses: cam-scope on the PRS optical axis looking down at the focal plane H_w; cam-up on the
    FDR-UPC axis looking up at the inspection plane; cam-spare UNVERIFIED (front-right top corner of FRM-ENC)."""
    root = root or find_repo_root()
    pl = _placements(root)
    frames = pl["frames"]
    prs = frames["PRS"]["position"]
    hw = frames["PRS-HW"]["position"]
    deck_top = _deck_top_mm(pl)
    h_w_deck = (float(prs[2]) + float(hw[2]) - deck_top) * 1e-3
    up = cam_up_spec(root)
    ax = up.extra["axis_xy_deck_mm"].value
    wd = float(up.extra["wd_cover_glass_mm"].value)
    hood = float(up.extra["hood_top_z_deck_mm"].value)
    inspect = (hood + wd) * 1e-3
    m = float(up.magnification.value)
    f = float(up.focal_mm.value)
    obj_dist = f * (1.0 + 1.0 / m) * 1e-3  # front principal plane to the inspection plane (upc_params formula)
    scope = cam_scope_spec(root)
    wd_scope = float(scope.extra["wd_mm"].value) * 1e-3
    return {
        "cam-scope": CameraPose(
            "cam-scope", (float(prs[0]) * 1e-3, float(prs[1]) * 1e-3, h_w_deck + wd_scope - 0.001),
            (float(prs[0]) * 1e-3, float(prs[1]) * 1e-3, h_w_deck), (0.0, 1.0, 0.0),
            f"{PLACEMENTS_REL} frames PRS + PRS-HW (H_w); orthographic, 1 mm inside the objective WD "
            f"{_ref(scope.extra['wd_mm'])} (height does not change an orthographic image)",
        ),
        "cam-up": CameraPose(
            "cam-up", (ax[0] * 1e-3, ax[1] * 1e-3, inspect - obj_dist), (ax[0] * 1e-3, ax[1] * 1e-3, inspect),
            (0.0, 1.0, 0.0),
            f"{_ref(up.extra['axis_xy_deck_mm'])} axis, inspection plane HOD_Z1 + WD_COVER_GLASS_MM, principal "
            "plane f (1 + 1/M) below it",
        ),
        "cam-spare": CameraPose(
            "cam-spare", (0.93, 0.07, 0.75), (0.45, 0.45, 0.10), (0.0, 0.0, 1.0),
            f"{UNVERIFIED}: no cam-spare mount; front-right top corner inside FRM-ENC (twin.yaml walls x 30..970, "
            "y 30..820) looking at the arm workspace",
        ),
    }


def _deck_top_mm(pl: dict) -> float:
    """Deck top in the bench frame (placements ``bench.deck_top_z`` if present, else the ADR-0018 value)."""
    b = pl.get("bench") or {}
    for key in ("deck_top_z", "deck_z"):
        if key in b:
            return float(b[key])
    return 186.18


def fiducial_spec(root: Path | None = None) -> dict[str, SourcedValue]:
    """ICD-05 5.5 global crosses: positions (+-24, +-24) mm in Fw, 200 um arm, 20 um line."""
    root = root or find_repo_root()
    tv = lambda pat: text_value(ICD05_REL, pat, root)  # noqa: E731
    return {
        "global_xy_mm": tv(r"4 crosses at \(±([\d.]+), ±"),
        "global_arm_um": tv(r"cross (\d+) µm arm length, \d+ µm line, plus a vernier"),
        "global_line_um": tv(r"cross \d+ µm arm length, (\d+) µm line, plus a vernier"),
    }


def plane_mismatches(specs: dict[str, CameraSpec]) -> list[dict[str, str]]:
    """Plane MCORE-270 scope numbers vs the repo (the repo wins; mismatches are reported, not fixed here)."""
    sc, up = specs["cam-scope"], specs["cam-up"]
    plane = [
        ("cam-scope", "sensor", "2448x2048", f"{sc.width_px.value:g}x{sc.height_px.value:g}", _ref(sc.width_px)),
        ("cam-scope", "pixel um", "3.45", f"{sc.pixel_um.value:g}", _ref(sc.pixel_um)),
        ("cam-scope", "fps", "75", f"{sc.fps.value:g}", _ref(sc.fps)),
        ("cam-scope", "um/px", "0.345", f"{sc.um_per_px:.4f}", "derived"),
        ("cam-scope", "FOV mm", "0.845x0.707", f"{sc.fov_mm[0]:.3f}x{sc.fov_mm[1]:.3f}", "derived"),
        ("cam-scope", "wavelength nm", "590", f"{sc.wavelength_nm.value:g}", _ref(sc.wavelength_nm)),
        ("cam-scope", "ICD-06 fps", "-", f"{sc.extra['icd06_fps'].value:g} (config, >= 30)",
         _ref(sc.extra["icd06_fps"])),
        ("cam-up", "sensor", "1456x1088", f"{up.width_px.value:g}x{up.height_px.value:g}", _ref(up.width_px)),
        ("cam-up", "fps", "60", f"{up.fps.value:g}", _ref(up.fps)),
        ("cam-up", "M", "0.700", f"{up.magnification.value:.3f}", _ref(up.magnification)),
        ("cam-up", "um/px", "4.929", f"{up.um_per_px:.3f}", "derived"),
        ("cam-up", "FOV mm", "7.176x5.362", f"{up.fov_mm[0]:.3f}x{up.fov_mm[1]:.3f}", "derived"),
        ("cam-up", "WD mm", "42.0", f"{up.extra['wd_cover_glass_mm'].value:g}", _ref(up.extra["wd_cover_glass_mm"])),
        ("cam-up", "DOF mm", "+-0.192", f"{up.dof_um.value / 2e3:.4f}" if up.dof_um else "-",
         _ref(up.dof_um) if up.dof_um else "-"),
        ("cam-up", "ICD-06 pixel_size_um", "3.45", f"{up.extra['icd06_pixel_size_um'].value:g}",
         _ref(up.extra["icd06_pixel_size_um"])),
    ]
    out = []
    for role, qty, p, r, src in plane:
        same = p.replace(" ", "") == r.split(" ")[0] or _num_eq(p, r)
        status = "info" if p == "-" else ("match" if same else "MISMATCH")
        out.append({"role": role, "quantity": qty, "plane": p, "repo": r, "source": src, "status": status})
    return out


def _num_eq(a: str, b: str) -> bool:
    try:
        return abs(float(a.replace("+-", "")) - float(b.split(" ")[0])) <= 1e-3 * max(1.0, abs(float(b.split(" ")[0])))
    except ValueError:
        return False


ENC_PARAMS_REL = "platform/frame-enclosure/units/enclosure/02-design/calcs/enc_params.py"
ENC_DESIGN_REL = "platform/frame-enclosure/units/enclosure/02-design/design.md"


@dataclass(frozen=True)
class StripLight:
    """One FRM-ENC amber LED strip (deck frame D, m): centre, length along x, width along y, emitting down."""

    name: str
    centre_deck_m: tuple[float, float, float]
    length_m: float
    width_m: float
    source: str


def enclosure_lights(root: Path | None = None) -> list[StripLight]:
    """FRM-ENC-R05 cell light: 2 x 0.94 m amber 590 nm strips on the front and back top rails (FRM-ENC design 7).

    Footprint from enc_params.py: x X_IN0..X_IN1 (the twin.yaml inner walls 30..970), 12.0 mm wide against the front
    (Y_IN0) and back (Y_IN1) inner faces, emitting face at the top-rail underside Z_TOP0 - 5 = Z_ROOF - P - 5."""
    root = root or find_repo_root()
    pl = _placements(root)
    deck = _deck_top_mm(pl)
    twin = yaml.safe_load((root / "platform/software/units/orchestrator/02-design/orc/mcore_orc/config/twin.yaml")
                          .read_text(encoding="utf-8"))
    x0, x1 = (float(v) for v in twin["walls"]["x"])
    y0, y1 = (float(v) for v in twin["walls"]["y"])
    z_roof = float(repo_constant(ENC_PARAMS_REL, "Z_ROOF", root).value)
    prof = float(repo_constant(ENC_PARAMS_REL, "P", root).value)
    width = text_value(ENC_PARAMS_REL, r"Y_IN0 \+ ([\d.]+)\)", root)
    dz = text_value(ENC_PARAMS_REL, r"LED_Z = \(Z_TOP0 - ([\d.]+)", root)
    z = (z_roof - prof - float(dz.value) - deck) * 1e-3
    w = float(width.value)
    design = text_value(ENC_DESIGN_REL, r"(\d+) × 0.94 m amber", root)
    src = f"{design.ref}; {width.ref}; {dz.ref}; twin.yaml walls"
    xc, length = 0.5 * (x0 + x1) * 1e-3, (x1 - x0) * 1e-3
    return [StripLight("led_front", (xc, (y0 + w / 2) * 1e-3, z), length, w * 1e-3, src),
            StripLight("led_back", (xc, (y1 - w / 2) * 1e-3, z), length, w * 1e-3, src)]
