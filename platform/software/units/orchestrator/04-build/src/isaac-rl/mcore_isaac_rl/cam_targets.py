"""Camera test targets and measurements for the MCORE-270 verification (GPU-free).

Plane: [MCORE-270](https://plane.raybello.com/voltpak/browse/MCORE-270/) (SW-ORC Phase 2b)

* cam-scope: wafer Au film with the ICD-05 5.5 global crosses; Au reflectance and scribe contrast from the PRS-OPT
  photon budget; PRS stage axes from the PRS frame rotation in placements.yaml; registration ground truth.
* cam-up: 0402, SOIC-8 and 4 x 4 mm bare die as box models at the FDR-UPC inspection plane, and the image
  measurements that show they are resolved at the FDR-UPC pixel scale.

Package dimensions not in the repo come from the public package standards, cited per value (EIA-0402 / IEC 60115
1005 metric chip; JEDEC MS-012 AA for SOIC-8). FDR-UPC design.md gives the 0402 and SOIC-8 spans it was sized for.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import yaml

from .mechanism_spec import text_value
from .sources import find_repo_root

OPT_CALCS_REL = "stations/precision-station/units/microscope/02-design/calcs/optics_calcs.py"
OPT_RESULTS_REL = "stations/precision-station/units/microscope/02-design/calcs/optics_results.md"
PLACEMENTS_REL = "00-program/layout/placements.yaml"


def au_reflectance(root: Path | None = None) -> float:
    """Au film reflectance at 590 nm used by the PRS-OPT photon budget (optics_calcs.py)."""
    return float(text_value(OPT_CALCS_REL, r"ret = ([\d.]+) \* .*Au reflectance", root or find_repo_root()).value)


def scribe_contrast(root: Path | None = None) -> float:
    """Edge contrast of a scribed line in Au (PRS-OPT photon budget section 7: 60 %)."""
    sv = text_value(OPT_RESULTS_REL, r"full well, (\d+) % contrast", root or find_repo_root())
    return float(sv.value) / 100.0


def SCRIBE_REFLECTANCE(root: Path | None = None) -> float:  # noqa: N802 - reads like a constant at call sites
    """Reflectance of the scribed line = Au x (1 - contrast) (0.9 x 0.4 = 0.36, close to bare Si at 590 nm)."""
    return au_reflectance(root) * (1.0 - scribe_contrast(root))


def stage_axes_deck(root: Path | None = None) -> np.ndarray:
    """2 x 2 matrix: deck xy = A @ stage xy. PRS stage axes follow the PRS frame (placements.yaml frames.PRS
    rotation about Z)."""
    pl = yaml.safe_load(((root or find_repo_root()) / PLACEMENTS_REL).read_text(encoding="utf-8"))
    rz = math.radians(float(pl["frames"]["PRS"].get("rotation", [0, 0, 0])[2]))
    c, s = math.cos(rz), math.sin(rz)
    return np.array([[c, -s], [s, c]])


@dataclass(frozen=True)
class SimilarityTruth:
    """Ground truth of the wafer -> stage-on-axis similarity that SW-VIS registration estimates."""

    tx: float
    ty: float
    theta_rad: float
    scale: float = 1.0

    def apply(self, pts_um: np.ndarray) -> np.ndarray:
        c, s = math.cos(self.theta_rad), math.sin(self.theta_rad)
        r = self.scale * np.array([[c, -s], [s, c]])
        return np.asarray(pts_um, float) @ r.T + np.array([self.tx, self.ty])


def registration_truth(wafer_xy_um: tuple[float, float], wafer_theta_rad: float) -> SimilarityTruth:
    """A wafer point w sits on the chuck at c = R(theta) w + d; the stage puts it on the axis at S = -c
    (``mcore_vision.synth``: offset from the axis o = c + S). So S = R(theta + pi) w - d."""
    return SimilarityTruth(-float(wafer_xy_um[0]), -float(wafer_xy_um[1]), float(wafer_theta_rad) + math.pi)


def registration_errors(truth: SimilarityTruth, nominal_um: np.ndarray, measured_um: np.ndarray,
                        fit_tx: float, fit_ty: float, fit_theta: float, fit_scale: float) -> dict[str, object]:
    """Per-fiducial location error (measured on-axis stage position - truth) and the fitted transform error."""
    true_pos = truth.apply(nominal_um)
    err = np.asarray(measured_um, float) - true_pos
    d_theta = math.atan2(math.sin(fit_theta - truth.theta_rad), math.cos(fit_theta - truth.theta_rad))
    r_max = float(np.max(np.hypot(nominal_um[:, 0], nominal_um[:, 1])))
    return {
        "per_fiducial_err_um": [[round(float(a), 4), round(float(b), 4)] for a, b in err],
        "per_fiducial_err_norm_um": [round(float(v), 4) for v in np.hypot(err[:, 0], err[:, 1])],
        "max_fiducial_err_um": round(float(np.max(np.hypot(err[:, 0], err[:, 1]))), 4),
        "fit_dtx_um": round(fit_tx - truth.tx, 4),
        "fit_dty_um": round(fit_ty - truth.ty, 4),
        "fit_dtheta_urad": round(d_theta * 1e6, 3),
        "fit_dtheta_at_field_edge_um": round(abs(d_theta) * r_max, 4),
        "fit_dscale_ppm": round((fit_scale - truth.scale) * 1e6, 3),
    }


# ------------------------------------------------------------------ cam-up parts
@dataclass(frozen=True)
class PartSpec:
    """A part as boxes in its own frame (mm): imaged face at z = 0, body toward +z (toward the nozzle).

    ``boxes_mm``: (cx, cy, z0, sx, sy, sz, material). ``materials``: name -> (reflectance, metallic, roughness).
    ``features``: nominal dimensions the measurement checks (mm), each with its source."""

    key: str
    boxes_mm: tuple[tuple[float, float, float, float, float, float, str], ...]
    materials: dict[str, tuple[float, float, float]]
    features: dict[str, tuple[float, str]]


EIA_0402 = "EIA-0402 / IEC 60115-8 1005 metric chip (external standard, not in the repo)"
JEDEC_MS012 = "JEDEC MS-012 AA SOIC-8 (external standard, not in the repo)"
UPC_DESIGN_REL = "stations/feeder-station/units/up-camera/02-design/design.md"

# Reflectances (no repo source): matte tin plating on terminations / leads ~0.8 (diffuse: a flat mirror would send the
# ring light away from the up-looking camera and the leads would image black), ceramic and epoxy bodies dark, ground
# Si backside grey. (reflectance, metallic, roughness) of a UsdPreviewSurface.
TIN, CERAMIC, EPOXY, SI_GROUND, NOZZLE = (0.80, 0.0, 0.7), (0.30, 0.0, 0.6), (0.06, 0.0, 0.5), (0.36, 0.0, 0.8), \
    (0.03, 0.0, 0.9)


def part_specs(root: Path | None = None) -> dict[str, PartSpec]:
    root = root or find_repo_root()
    span = text_value(UPC_DESIGN_REL, r"lead-to-lead \(`([\d.]+) × [\d.]+ mm`", root)
    die = text_value(UPC_DESIGN_REL, r"bare Si die up to `(\d+) × \d+ mm`", root)
    e = float(span.value)  # SOIC-8 lead tip to tip
    pitch, lw, body_l, body_w, foot = 1.27, 0.41, 4.90, 3.90, 0.835
    nozzle = (0.0, 0.0, 0.8, 9.0, 9.0, 0.5, "nozzle")  # dark tool body behind the part (no T4N CAD used)
    # FDR-UPC design.md:30 frames the 6.00 mm lead span along the 7.18 mm FOV width (x) and the 4.90 mm body
    # length along the 5.36 mm height (y): leads at y = (i - 1.5) pitch, feet at x = +-(span/2 - foot/2).
    leads = []
    shoulder = e / 2.0 - foot - body_w / 2.0
    for side in (-1, 1):
        for i in range(4):
            y = (i - 1.5) * pitch
            leads.append((side * (e / 2.0 - foot / 2.0), y, 0.0, foot, lw, 0.2, "tin"))
            leads.append((side * (body_w / 2.0 + shoulder / 2.0), y, 0.2, shoulder + 0.05, lw, 0.25, "tin"))
    d = float(die.value)
    return {
        "0402": PartSpec(
            "chip_0402",
            ((0.0, 0.0, 0.0, 1.0, 0.5, 0.35, "ceramic"), (-0.375, 0.0, -0.01, 0.25, 0.5, 0.37, "tin"),
             (0.375, 0.0, -0.01, 0.25, 0.5, 0.37, "tin"), nozzle),
            {"ceramic": CERAMIC, "tin": TIN, "nozzle": NOZZLE},
            {"length_mm": (1.0, EIA_0402), "width_mm": (0.5, EIA_0402), "terminal_mm": (0.25, EIA_0402),
             "gap_mm": (0.5, EIA_0402 + " (length - 2 terminals)")},
        ),
        "soic8": PartSpec(
            "soic8",
            ((0.0, 0.0, 0.15, body_w, body_l, 1.5, "epoxy"), *leads, nozzle),
            {"epoxy": EPOXY, "tin": TIN, "nozzle": NOZZLE},
            {"lead_span_mm": (e, f"{span.ref} (FDR-UPC sized for it)"), "pitch_mm": (pitch, JEDEC_MS012),
             "lead_width_mm": (lw, JEDEC_MS012 + " (0.31-0.51, nominal)"), "leads": (8.0, JEDEC_MS012)},
        ),
        "die4": PartSpec(
            "die_4x4",
            ((0.0, 0.0, 0.0, d, d, 0.3, "si"), nozzle),
            {"si": SI_GROUND, "nozzle": NOZZLE},
            {"edge_mm": (d, die.ref)},
        ),
    }


def runs_above(profile: np.ndarray, thr: float) -> list[tuple[float, float]]:
    """Sub-pixel (start, end) of every run of ``profile`` above ``thr`` (linear interpolation at the crossings)."""
    p = np.asarray(profile, float)
    above = p > thr
    out = []
    i, n = 0, len(p)
    while i < n:
        if above[i]:
            j = i
            while j + 1 < n and above[j + 1]:
                j += 1
            s = i - 0.5 if i == 0 else (i - 1) + (thr - p[i - 1]) / (p[i] - p[i - 1])
            e = j + 0.5 if j == n - 1 else j + (thr - p[j]) / (p[j + 1] - p[j])
            out.append((float(s), float(e)))
            i = j + 1
        else:
            i += 1
    return out


RAYLEIGH_DIP = 0.265


def _band(img: np.ndarray, axis: int, centre_px: float, half: int = 3) -> np.ndarray:
    c = int(round(centre_px))
    return img[c - half:c + half + 1, :].mean(0) if axis == 0 else img[:, c - half:c + half + 1].mean(1)


def measure_part(img: np.ndarray, key: str, um_per_px: float, spec: PartSpec) -> dict[str, object]:
    """Measure the features of ``spec`` in a cam-up frame (part centred on the optical axis).

    Threshold = midway between the feature and its surround; positions from the sub-pixel threshold crossings.
    "resolved" = every expected feature is a separate run and the intensity between neighbouring features dips at
    least ``RAYLEIGH_DIP`` below their peak (the Rayleigh two-point criterion, 26.5 %)."""
    im = np.asarray(img, float)
    h, w = im.shape
    cy, cx = (h - 1) / 2.0, (w - 1) / 2.0
    mm = um_per_px * 1e-3
    res: dict[str, object] = {"part": key, "um_per_px": um_per_px}

    def thr_of(p):
        lo, hi = np.percentile(p, 5), np.percentile(p, 95)
        return 0.5 * (lo + hi), lo, hi

    if key == "die4":
        row, col = _band(im, 0, cy), _band(im, 1, cx)
        t, lo, hi = thr_of(row)
        rr = max(runs_above(row, t), key=lambda r: r[1] - r[0], default=(0.0, 0.0))
        rc = max(runs_above(col, thr_of(col)[0]), key=lambda r: r[1] - r[0], default=(0.0, 0.0))
        meas = {"edge_mm": 0.5 * ((rr[1] - rr[0]) + (rc[1] - rc[0])) * mm}
        res["dip"] = round(float(1.0 - lo / max(hi, 1e-9)), 4)  # die against its surround
        res["resolved"] = bool(res["dip"] >= RAYLEIGH_DIP)
    elif key == "0402":
        row = _band(im, 0, cy)
        t, lo, hi = thr_of(row)
        runs = runs_above(row, t)
        runs = sorted(runs, key=lambda r: r[1] - r[0], reverse=True)[:2]
        runs.sort()
        if len(runs) == 2:
            gap_lo = float(row[int(runs[0][1]) + 1:int(runs[1][0])].min()) if runs[1][0] - runs[0][1] > 2 else hi
            gap_mid = float(row[int(round(0.5 * (runs[0][1] + runs[1][0])))])
            meas = {"length_mm": (runs[1][1] - runs[0][0]) * mm, "gap_mm": (runs[1][0] - runs[0][1]) * mm,
                    "terminal_mm": 0.5 * ((runs[0][1] - runs[0][0]) + (runs[1][1] - runs[1][0])) * mm}
            col = _band(im, 1, 0.5 * (runs[0][0] + runs[0][1]))
            cr = max(runs_above(col, thr_of(col)[0]), key=lambda r: r[1] - r[0], default=(0.0, 0.0))
            meas["width_mm"] = (cr[1] - cr[0]) * mm
            res["dip"] = round(1.0 - gap_mid / max(hi, 1e-9), 4)
            res["resolved"] = bool(res["dip"] >= RAYLEIGH_DIP and gap_lo < t)
        else:
            meas, res["resolved"], res["dip"] = {}, False, 0.0
    elif key == "soic8":
        meas = {}
        # lead span: a row through one lead (y = +0.635 mm): two foot runs, left and right
        row = _band(im, 0, cy + 0.635 / mm)
        rr = [r for r in runs_above(row, thr_of(row)[0]) if (r[1] - r[0]) * mm > 0.1]
        if len(rr) >= 2:
            meas["lead_span_mm"] = (rr[-1][1] - rr[0][0]) * mm
        counts, pitches, widths, dips = [], [], [], []
        foot_x = (float(spec.features["lead_span_mm"][0]) / 2.0 - 0.835 / 2.0) / mm
        for side in (-1, 1):  # a column through each row of feet
            col = _band(im, 1, cx + side * foot_x)
            t, lo, hi = thr_of(col)
            runs = [r for r in runs_above(col, t) if (r[1] - r[0]) * mm > 0.1]
            counts.append(len(runs))
            centres = [0.5 * (a + b) for a, b in runs]
            pitches += list(np.diff(centres) * mm)
            widths += [(b - a) * mm for a, b in runs]
            dips += [1.0 - float(col[int(round(0.5 * (runs[i][1] + runs[i + 1][0])))]) / max(hi, 1e-9)
                     for i in range(len(runs) - 1)]
        meas["leads"] = float(sum(counts))
        if pitches:
            meas["pitch_mm"] = float(np.mean(pitches))
            meas["lead_width_mm"] = float(np.mean(widths))
        res["dip"] = round(float(min(dips)) if dips else 0.0, 4)
        res["resolved"] = bool(sum(counts) == 8 and dips and min(dips) >= RAYLEIGH_DIP)
    else:
        raise ValueError(key)
    feats = {}
    for name, (nominal, source) in spec.features.items():
        m = meas.get(name)
        feats[name] = {
            "nominal": nominal,
            "measured": None if m is None else round(float(m), 4),
            "error": None if m is None else round(float(m) - nominal, 4),
            "error_px": None if m is None or name == "leads" else round((float(m) - nominal) / mm, 3),
            "source": source,
        }
    res["features"] = feats
    return res
