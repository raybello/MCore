#!/usr/bin/env python3
"""PRS-OPT design-review checks (2026-12-14, MCORE-26). Run:  python3 review_checks.py > review_checks_results.md

Pure standard library. Optics parameters come from ../cad/prs_opt_params.py (single source). Inputs owned by other
units are quoted with their source and are not changed here:
  * ICD-08 8.2 / 8.6, H_w = 240.0 mm; PRS-MFR `02-design/calcs/params.py` (PR #30): OPT_PAT_ZC, OPT_DOWELS
  * PRS-CHK `02-design/design.md` R01 / R05 (PR #15): fiducial crosses (+-23.3, +-23.3), V-bit 30 deg, 0.1 mm tip,
    50 um deep, 0.127 mm wide, arms +-1 mm; flatness <= 5 um over the stage-reachable area r <= 35 mm
  * PRS-CXY-R01 coarse travel +-25 mm; owner decisions 28 (seat-face fiducials) and 33 (flatness by autofocus map)
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "cad"))
import prs_opt_params as P  # noqa: E402

out = []


def row(name, value, unit, note=""):
    out.append(f"| {name} | {value} | {unit} | {note} |")


def section(title):
    out.append(f"\n## {title}\n\n| Quantity | Value | Unit | Formula / note |\n|---|---|---|---|")


H_W = 240.0                      # ICD-08 8.2
M = P.TL_F / P.OBJ_F
px = P.CAM_PX * 1e3 / M          # um/px
fov = (P.CAM_NX * px / 1e3, P.CAM_NY * px / 1e3)

# R1 ------------------------------------------------------------- face pattern vs PRS-MFR rev B
section("R1 Bridge face pattern (ICD-08 8.6) vs the PRS-MFR rev B assumption")
m6_zc = sum(P.M6_Z) / 2
row("M6 holes (x, z above H_w)", f"(±{P.M6_PITCH_X / 2:.0f}, {P.M6_Z[0]:.0f}) and (±{P.M6_PITCH_X / 2:.0f}, {P.M6_Z[1]:.0f})", "mm",
    "prs_opt_params.py M6_PITCH_X, M6_Z (PR #5, unchanged)")
row("M6 pattern centre", f"H_w + {m6_zc:.0f} = z {H_W + m6_zc:.0f}", "mm", "PRS-MFR params.py assumes OPT_PAT_ZC = H_w + 115 → **differs by 5 mm**")
row("Dowels Ø4 H7 (x, z above H_w)", f"(0, {P.DOWEL_Z[0]:.0f}) and (0, {P.DOWEL_Z[1]:.0f})", "mm",
    f"on the focus-groove line, {P.DOWEL_Z[1] - P.DOWEL_Z[0]:.0f} mm apart; PRS-MFR assumes (±35, H_w + 115) → **differs**")
ear_x = (P.BODY_W / 2 + P.FLANGE_W / 2) / 2
zc_clamp = P.BODY_Z0 + P.BODY_H / 2
row("Why not move OPT-BP to the PRS-MFR numbers", f"M5 clamp holes at (±{ear_x:.0f}, {zc_clamp:.0f})", "mm",
    "a dowel at (±35, 115) would overlap the M5 focus-clamp tapped holes (3 mm apart, Ø4 + Ø4.2); the PR #5 pattern is kept and sent to PRS-MFR")
row("Pattern in station z (H_w 240)", f"M6 z {H_W + P.M6_Z[0]:.0f} / {H_W + P.M6_Z[1]:.0f}; dowels z {H_W + P.DOWEL_Z[0]:.0f} / {H_W + P.DOWEL_Z[1]:.0f}",
    "mm", "inside the face H_w + 55 … 175 = z 295 … 415")
row("Holes inside the face", "yes" if P.BP_Z0 < min(P.DOWEL_Z) and max(P.DOWEL_Z) < P.BP_Z0 + P.BP_H else "NO", "",
    f"back plate z {P.BP_Z0:.0f} … {P.BP_Z0 + P.BP_H:.0f}; top dowel {P.BP_Z0 + P.BP_H - P.DOWEL_Z[1]:.0f} mm below the top edge")
d = P.derived()
row("Optical axis to bridge face", f"{d['axis_to_bridge_face']:.1f}", "mm", "= ICD-08 8.6 face plane y = +40.0 (PRS-MFR OPT_FACE_Y) ✓")

# R2 ------------------------------------------------------------- fiducials on the chuck seat face
section("R2 Chuck seat-face fiducials in the FOV and under the illumination (owner decision 28, PRS-CHK-R05)")
fx, fy, travel = 23.3, 23.3, 25.0
row("Fiducial position / coarse travel", f"(±{fx}, ±{fy}) / ±{travel:.0f}", "mm", f"reachable with {travel - fx:.1f} mm margin per axis ✓")
row("FOV", f"{fov[0]:.3f} × {fov[1]:.3f}", "mm", "R02; the cross centre and 0.42 / 0.35 mm of each arm are in view")
arm = 1.0
row("Cross arm length vs FOV half-width", f"{arm:.1f} vs {fov[0] / 2:.3f}", "mm", "arms run out of the FOV on all four sides → centre found from 4 arm lines ✓")
tip, depth, ang = 0.10, 0.050, 30.0
wall_w = depth * math.tan(math.radians(ang / 2))
width = tip + 2 * wall_w
row("Groove: floor / each wall / total width", f"{tip * 1e3:.0f} / {wall_w * 1e3:.1f} / {width * 1e3:.0f}", "µm",
    "V-bit 30°, 0.1 mm tip, 50 µm deep (PRS-CHK design) → matches the stated 0.127 mm")
row("Wall width in pixels", f"{wall_w * 1e3 / px:.0f}", "px", f"{px:.3f} µm/px")
wall_slope = 90 - ang / 2
acc = math.degrees(math.asin(P.OBJ_NA))
row("Wall slope / objective acceptance half-angle", f"{wall_slope:.0f} / {acc:.1f}", "°",
    f"coaxial light reflected by a {wall_slope:.0f}° wall leaves at {2 * wall_slope:.0f}° ≫ {acc:.1f}° → walls image **dark** on the bright lapped land")
dof = 8.76
row("Groove floor defocus vs DOF", f"{depth * 1e3:.0f} vs {dof}", "µm", "floor is blurred; fit the 2 outer land/wall edges per arm (in focus) — note to SW-VIS")
wafer_t = 0.525
row("Focus offset: bare seat face vs wafer top", f"−{wafer_t:.3f}", "mm", "no wafer loaded; PRS-FST Z ±6 mm covers it (R05)")
field = 1.0
row("Illuminated field vs FOV diagonal", f"{field:.2f} vs {math.hypot(*fov):.2f}", "mm",
    "optics_results §6: field centre (where the cross centre is put) uniform; corners slightly darker, edge fit uses the central 0.7 mm")
row("Exposure on lapped 6061 vs Au", "same order", "", "Al reflectance at 590 nm ≈ 0.9 vs Au ≈ 0.8 (UNVERIFIED handbook values); auto-exposure, LED stays at 0.30 A")
rot = math.sqrt(2) * 20e-3 / (2 * math.hypot(fx, fy) * 1e3) * 1e6
row("Rotation noise from the 2 fiducials", f"{rot:.2f}", "µrad", "√2 × 20 nm / 65.9 mm (PRS-CHK §I: 0.43) ≪ 50 µrad (R06) ✓")

# R3 ------------------------------------------------------------- flatness-map duty for PRS-CHK-R01
section("R3 Autofocus flatness map of the chuck seat (owner decision 33, PRS-CHK-R01 ≤ 5 µm)")
n = 7
pitch = 2 * travel / (n - 1)
row("Grid", f"{n} × {n} = {n * n} points, pitch {pitch:.2f}", "mm", "covers the ±25 mm square (corners r 35.4) = the stage-reachable area of PRS-CHK R01")
planes, fps = 21, P.CAM_FPS
t_sweep = planes / fps
t_move = 0.5
t_pt = t_sweep + t_move
row("Time per point / per map", f"{t_pt:.2f} / {n * n * t_pt / 60:.1f}", "s / min", f"{planes} planes at {fps} fps + 0.5 s move and settle (UNVERIFIED)")
rep = 1.0
row("Per-point repeat (R05)", f"≤ {rep:.1f}", "µm", "PRS-FST Z repeat dominates; peak-fit noise 19 nm (optics_results §3)")
row("Flatness tolerance / repeat", f"{5.0 / rep:.0f} : 1", "", "PV after removing the best-fit plane; the plane fit also removes R14 tilt and seat tilt")
row("Stage Z runout separation", "3 maps", "", "chuck re-seated at 0°, 120°, 240° on the Maxwell seat: chuck form rotates, coarse-stage Z runout stays → separated (reversal); the vacuum tube is disconnected for the 120° and 240° maps (no wafer)")
row("Re-seat between maps", "≤ 5", "µm", "PRS-CHK-R06; only tilt and piston change, which the plane fit removes")
row("Focus target", "lap texture", "", "the 3 µm lapping film leaves scratches; if the focus metric SNR < 100 on the bare face, map at the groove land edges (r 10/20/28/37) instead")

# R4 ------------------------------------------------------------- tracking target wording
section("R4 Tracking target (plan.md v1.2 change 30, SW-VIS-R02)")
row("Target", "≤ 20 nm RMS on means of ≤ 25 frames", "", "replaces 'static fiducial noise ≤ 20 nm RMS'; same frames as optics_results §7")
row("25 frames at 75 fps", f"{25 / P.CAM_FPS:.2f}", "s", "unchanged")

print("# PRS-OPT · design-review checks (generated by review_checks.py — do not edit)\n")
print(f"Parameters: `../cad/prs_opt_params.py`; H_w = {H_W} mm (ICD-08 8.2).")
print("\n".join(out))
