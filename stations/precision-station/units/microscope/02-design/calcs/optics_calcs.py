#!/usr/bin/env python3
"""PRS-OPT optics calculations. Run:  python3 optics_calcs.py > optics_results.md
Pure standard library. Parameters (with sources / UNVERIFIED flags) come from ../cad/prs_opt_params.py.
Formula references are given inline; see ../design.md for the narrative.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "cad"))
import prs_opt_params as P  # noqa: E402

lam = P.LED_LAMBDA_NM * 1e-3          # um
out = []


def row(name, value, unit, note=""):
    out.append(f"| {name} | {value} | {unit} | {note} |")


def section(title):
    out.append(f"\n## {title}\n\n| Quantity | Value | Unit | Formula / note |\n|---|---|---|---|")


# 1 ------------------------------------------------------------------ imaging scale
M = P.TL_F / P.OBJ_F
px_obj = P.CAM_PX * 1e3 / M          # um per pixel in object space
fov_x = P.CAM_NX * px_obj / 1e3
fov_y = P.CAM_NY * px_obj / 1e3
sensor_x = P.CAM_NX * P.CAM_PX
sensor_y = P.CAM_NY * P.CAM_PX
section("1 Magnification, pixel scale, field of view (R02)")
row("Magnification M", f"{M:.2f}", "×", "f_TL / f_obj = 200 / 20")
row("Pixel scale", f"{px_obj:.4f}", "µm/px", "3.45 µm / M")
row("Sensor size", f"{sensor_x:.2f} × {sensor_y:.2f}", "mm", "2448 × 2048 × 3.45 µm (2/3-inch)")
row("FOV on wafer", f"{fov_x:.3f} × {fov_y:.3f}", "mm", "sensor / M (plan.md: ≈ 0.85 × 0.7)")
row("FOV diagonal", f"{math.hypot(fov_x, fov_y):.3f}", "mm", "")
fn_needed = math.hypot(sensor_x, sensor_y)
row("Image-side field needed", f"{fn_needed:.1f}", "mm", "sensor diagonal; Mitutoyo M Plan Apo field number 24 mm (Edmund datasheet) covers it")

# 2 ------------------------------------------------------------------ resolution
section("2 Resolution (R03)")
rayleigh = 0.61 * lam / P.OBJ_NA
row("Rayleigh limit (incoherent)", f"{rayleigh:.3f}", "µm", "0.61 λ / NA, λ = 0.590 µm")
inc_cut = lam / (2 * P.OBJ_NA)
row("Incoherent cutoff period", f"{inc_cut:.3f}", "µm", "λ / (2 NA)  (σ = 1)")
usaf = {"G8E6": 2 ** (8 + 5 / 6), "G9E4": 2 ** (9 + 3 / 6)}
for k, lpmm in usaf.items():
    period = 1e3 / lpmm
    row(f"USAF {k}", f"{lpmm:.1f} lp/mm → {period:.3f} µm period, {period/2:.3f} µm line", "", "2^(g + (e−1)/6)")


def mtf_incoh(nu_ratio):
    if nu_ratio >= 1:
        return 0.0
    return (2 / math.pi) * (math.acos(nu_ratio) - nu_ratio * math.sqrt(1 - nu_ratio ** 2))


for sigma in (0.5, 0.8, 1.0):
    cut = lam / (P.OBJ_NA * (1 + sigma))
    row(f"Partially coherent cutoff, σ = {sigma}", f"{cut:.3f}", "µm period", "λ / (NA (1 + σ)); σ = NA_ill / NA_obj")
for k, lpmm in usaf.items():
    period = 1e3 / lpmm
    row(f"Incoherent-limit MTF at {k}", f"{mtf_incoh(inc_cut / period):.2f}", "", "diffraction MTF, σ = 1 approximation (lower bound for 0.8 < σ ≤ 1 is similar)")
row("Sampling: pixels per G9E4 period", f"{(1e3 / usaf['G9E4']) / px_obj:.2f}", "px", "≥ 2 required (Nyquist) → met")
row("Sampling: Rayleigh / pixel", f"{rayleigh / px_obj:.2f}", "px", "≥ 2 → camera does not limit resolution")
sigma_req = lam / (P.OBJ_NA * (1e3 / usaf["G9E4"])) - 1
row("Minimum σ to pass G9E4", f"{sigma_req:.2f}", "", "solve λ/(NA(1+σ)) = 1.38 µm; design fills the pupil (σ ≈ 1), §6")

# 3 ------------------------------------------------------------------ depth of field
section("3 Depth of field and focus (R05, R14)")
dof_wave = lam / P.OBJ_NA ** 2
dof_geo = P.CAM_PX * 1e3 / (M * P.OBJ_NA)
dof = dof_wave + dof_geo
row("DOF, wave term", f"{dof_wave:.2f}", "µm", "λ n / NA²")
row("DOF, detector term", f"{dof_geo:.2f}", "µm", "n e / (M NA), e = pixel pitch")
row("Total depth of field", f"{dof:.2f}", "µm", "Nikon/Olympus standard formula")
row("Focus range for λ/4 wavefront error (Strehl ≈ 0.8)", f"±{lam / (4 * P.OBJ_NA**2) / 2:.2f}", "µm", "λ/4 wavefront → ±λ/(8 NA²)")
tilt = 2e-3
diag_um = math.hypot(fov_x, fov_y) * 1e3
row("Focus change across FOV at 2 mrad tilt", f"{diag_um * tilt:.2f}", "µm", f"diag × tilt; < DOF/2 = {dof/2:.2f} µm (R14)")
# Autofocus repeat: peak of a sharpness curve with FWHM ≈ DOF sampled at N points, SNR per point
N, snr = 21, 100.0
af_sigma = dof / (snr * math.sqrt(N))
row("Autofocus peak-fit noise (N = 21, SNR 100)", f"{af_sigma*1e3:.0f}", "nm", "≈ FWHM / (SNR √N); total repeat dominated by PRS-FST Z repeat ≤ 0.5 µm → ≤ 1 µm (R05)")

# 4 ------------------------------------------------------------------ infinity space and apertures
section("4 Infinity space, vignetting, beamsplitter size")
pupil_d = 2 * P.OBJ_F * P.OBJ_NA
half_field = math.hypot(sensor_x, sensor_y) / 2 / P.TL_F          # rad
row("Objective exit-pupil diameter", f"{pupil_d:.2f}", "mm", "2 f_obj NA")
row("Max field angle in infinity space", f"{half_field*1e3:.1f}", "mrad", "sensor half-diagonal / f_TL")
L_bs = P.PORT_Z - P.OBJ_PARFOCAL + P.OBJ_EXIT_PUPIL_BELOW_SHOULDER
L_tl = P.TL_Z - P.OBJ_PARFOCAL + P.OBJ_EXIT_PUPIL_BELOW_SHOULDER
r_bs = pupil_d / 2 + L_bs * half_field
r_tl = pupil_d / 2 + L_tl * half_field
row("Beam radius at beamsplitter", f"{r_bs:.2f}", "mm", f"pupil→BS {L_bs:.0f} mm; EBS1 at 45° gives {P.BS_D/2*math.cos(math.pi/4):.1f} mm half-height → no vignetting")
row("Beam radius at tube lens", f"{r_tl:.2f}", "mm", f"pupil→TL {L_tl:.0f} mm; AC254 clear radius {P.TL_D*P.TL_CLEAR_FRAC/2:.1f} mm → no vignetting")
row("Beam radius in cavity", f"{r_bs:.2f}", "mm", f"cavity bore Ø{P.CAVITY_D} → radius {P.CAVITY_D/2} mm")
row("Tube-lens working f-number", f"{P.TL_F / pupil_d:.1f}", "", "f_TL / pupil; f/17.9 at ±1.6° field — achromat aberrations ≪ diffraction (verify with USAF across field)")

# 5 ------------------------------------------------------------------ mechanical sensitivity
section("5 Image-shift sensitivity to mechanical motion (DR-01, R07)")
row("Objective lateral shift → apparent wafer shift", "1.000", "µm/µm", "objective is in the metrology loop")
row("Tube lens or camera lateral shift → object shift", f"{1/M:.3f}", "µm/µm", "1/M")
row("Tilt of tube-lens+camera group vs objective", f"{P.OBJ_F:.1f}", "nm/µrad", "object shift = f_obj × φ (= f_TL φ / M)")
row("Tilt allowed for 20 nm (R07)", f"{20/P.OBJ_F:.1f}", "µrad", "→ upper group must be metal, short, clamped (no printed parts)")
row("Plate-beamsplitter tilt / shift in collimated space", "0", "nm", "plane-parallel plate in a collimated beam: zero angular deviation → no image shift; insert may be printed")
row("Sensor rotation vs stage", "calibrated", "", "R06 rotation calibration absorbs a fixed angle; drift budget ≤ 0.05 mrad")

# 6 ------------------------------------------------------------------ photon budget
section("6 Photon budget, exposure (R04, R07, R13)")
p_led = P.LED_P_MIN_MW * 1e-3 * (P.LED_I_OP_A / P.LED_I_MAX_A)   # linear approximation
na_coll = math.sin(math.atan(P.COLLECTOR_D / 2 / P.COLLECTOR_F))
f_coll = na_coll ** 2                                  # Lambertian fraction into NA
beam_d = P.COLLECTOR_D
f_pupil = min(1.0, (pupil_d / beam_d) ** 2)
field_mm = P.LED_DIE * P.OBJ_F / P.COLLECTOR_F          # LED die imaged at infinity → field size on wafer
area = field_mm ** 2 * 1e-6                           # m²
p_sample = p_led * f_coll * P.DIFFUSER_T * f_pupil * P.BS_R * 0.8
irr = p_sample / area
px_area = (px_obj * 1e-6) ** 2
ret = 0.9 * 0.8 * (1 - P.BS_R) * 0.95                  # Au reflectance, objective, BS transmit, tube lens
e_photon = 6.626e-34 * 2.998e8 / (P.LED_LAMBDA_NM * 1e-9)
e_rate = irr * px_area * ret / e_photon * P.CAM_QE_590
t_fill = 0.7 * P.CAM_FULL_WELL_E / e_rate
row("LED optical power at operating current", f"{p_led*1e3:.0f}", "mW", f"{P.LED_I_OP_A} A of {P.LED_I_MAX_A} A, linear")
row("Collector capture (Lambertian, NA)", f"{f_coll:.2f}", "", f"NA = {na_coll:.2f}")
row("Illuminated field on wafer", f"{field_mm:.2f}", "mm", "die × f_obj / f_collector (Köhler-type: die imaged to infinity)")
row("Pupil fill σ", f"{min(1.0, beam_d / pupil_d):.1f} (capped 1)", "", "collimated beam Ø25 ≫ pupil Ø11.2 → σ ≈ 1 (R03)")
row("Irradiance on wafer", f"{irr:.0f}", "W/m²", "× diffuser 0.3, pupil fraction, BS 0.5, objective 0.8")
row("Signal rate per pixel (Au)", f"{e_rate:.2e}", "e⁻/s", "QE 0.6 at 590 nm (UNVERIFIED)")
row("Exposure to 70 % full well", f"{t_fill*1e6:.0f}", "µs", "≪ 13 ms frame time at 75 fps → large margin; can run LED at ~0.1 A")
p_heat = P.LED_I_OP_A * P.LED_VF_V
row("LED electrical power (heat) at operating point", f"{p_heat:.2f}", "W", "I × Vf (upper bound) ≤ 2.0 W (R13)")

# 7 ------------------------------------------------------------------ tracking noise floor
section("7 Sub-pixel tracking shot-noise floor (R07)")
signal = 0.7 * P.CAM_FULL_WELL_E
contrast = 0.6                                # Au vs scribed/etched SiO2 edge (assumption)
dI = contrast * signal
sig_I = math.sqrt(signal + P.CAM_READ_NOISE_E ** 2)
edge_w = rayleigh / px_obj                    # edge width in px
rows_used = 2 * 2 * int(50 / px_obj)          # 50 µm cross: 2 edges × 2 arms per axis
per_row = sig_I * math.sqrt(edge_w) / dI
floor = per_row / math.sqrt(rows_used) * px_obj * 1e3
row("Edge step / pixel noise", f"{dI:.0f} / {sig_I:.0f}", "e⁻", "70 % full well, 60 % contrast")
row("Edge-pixel rows per axis (50 µm cross)", f"{rows_used}", "", "")
row("Single-frame shot-noise floor", f"{floor:.2f}", "nm", "σ ≈ σ_I √w / ΔI / √N_rows → ≪ 20 nm; budget is mechanical/thermal (SYS-014)")
row("Frames averaged for 20 nm if vibration = 0.1 µm RMS", f"{math.ceil((100/20)**2)}", "frames", "white-noise averaging; 25 frames = 0.33 s at 75 fps")

# 8 ------------------------------------------------------------------ calibration
section("8 Calibration (R06)")
L_cal = 0.70e3                                # µm move across the FOV
sig_pos = 20e-3 * math.sqrt(2)                # µm, difference of two positions
n_rep = 10
rot = sig_pos / L_cal / math.sqrt(n_rep) * 1e3
row("Rotation from a 0.70 mm stage move", f"{rot:.3f}", "mrad", f"√2 × 20 nm / 700 µm / √{n_rep} ≤ 0.05 mrad")
grid_err = 0.2                                # µm cumulative over 1 mm reference grid (spec to procure)
row("Pixel scale from a 1 mm reference grid", f"{grid_err/1e3*100:.3f}", "%", "≤ 0.2 µm/mm grid error → 0.02 % (< 0.05 %); grid certificate UNVERIFIED")
row("Pixel scale from encoder-only stage move", f"{3/700*100:.2f}", "%", "PRS-CXY ±3 µm over 0.7 mm → 0.4 % ✗ — a reference grid is required")

# 9 ------------------------------------------------------------------ stack heights and clearance
section("9 Mechanical stack (heights above the focal plane) and clearance (R08, R15)")
d = P.derived()
for k, v in d.items():
    row(k.replace("_", " "), f"{v:.1f}", "mm", "")
row("Free height under objective", f"{P.OBJ_WD:.1f}", "mm", "≥ 25 mm required (R08): paddle 2 + wafer 0.55 + margin 5 = 7.6 mm used, 26 mm spare for tools")
row("Objective barrel radius vs nozzle axis", f"{P.OBJ_BARREL_D/2:.1f} / 22.0", "mm", f"{22 - P.OBJ_BARREL_D/2:.1f} mm left for the nozzle body radius + clearance (ICD-02)")

print("# PRS-OPT · Optics calculation results (generated)\n")
print("Generated by `optics_calcs.py` from `../cad/prs_opt_params.py`. Do not edit by hand; rerun.\n")
print("\n".join(out))
