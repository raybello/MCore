# Phase 2b Step 0 · Dynamic mechanism stroke (collisions and gravity on)

- **Plane:** [MCORE-270](https://plane.raybello.com/voltpak/browse/MCORE-270/) (SW-ORC)
- **Timestamp (UTC):** `2026-12-19T03:48:03Z` · **Git SHA:** `a1c7ac55a15e1ae21c248dbe8f30e805244bd2d4`
- **Solver:** PhysX 5 TGS, GPU dynamics, dt = 1/480 s
- **Overall:** **FAIL** (3/4)

Pass: full stroke, hold error ≤ 0.05 mm open and closed, contact penetration ≤ 0.01 mm (PhysX noise floor; deeper = interpenetration), no divergence. Ramp tracking is reported only (stroke times partly UNVERIFIED; 0.5 mm for reference). Rotary errors are at the lid tip.
Deactivated prims (diagnostic): none

| Mechanism | Stroke reached | Hold open [mm] | Hold closed [mm] | Max tracking [mm] | Max penetration [mm] (deepest contact) | Status |
|---|---:|---:|---:|---:|---|---|
| `CTS-SPN.lid` | `0.000 %` | `55.0000` | `0.0000` | `55.0000` | `1.9809` (ARM_INT_C12_park_cradle_column_link3_COTS_saw_cut @ settle 0.0000) | **FAIL** |
| `WET-BNC.lid` | `99.993 %` | `0.0045` | `0.0000` | `0.0432` | `0.0000` (W06_bowl_wall_ring_PP_H_from_pipe @ settle 0.0000) | **PASS** |
| `CUR-HOT.lid` | `100.000 %` | `0.0000` | `0.0000` | `1.4868` | `0.0000` (no contact) | **PASS** |
| `WET-EXH.shutter` | `99.999 %` | `0.0005` | `0.0000` | `0.0082` | `0.0000` (no contact) | **PASS** |

## Drive model and sources

| Mechanism | Moving mass [kg] (source) | Actuator (source) | Stroke speed (source) | Stiffness | Predicted sag [mm] |
|---|---|---|---|---:|---:|
| `CTS-SPN.lid` | `0.167` (stations/coat-station/units/spin-coater/02-design/calcs/cts_calcs_output.txt:91) | `23.5383 N` (stations/coat-station/units/spin-coater/02-design/calcs/cts_calcs_output.txt:91 (net lift + lid weight)) | `0.05 m/s` (stations/coat-station/units/spin-coater/02-design/calcs/cts_calcs_output.txt:93) | `1176913.5` | `0.001392` |
| `WET-BNC.lid` | `0.733945` (stations/wet-station/units/wet-bench/02-design/calcs/bnc_calcs_output.txt:86 (7.2 N lid weight / g)) | `21.0 N` (stations/wet-station/units/wet-bench/02-design/calcs/bnc_calcs_output.txt:86) | `0.05 m/s` (stations/coat-station/units/spin-coater/02-design/calcs/cts_calcs_output.txt:93 (same CTS-SPN cylinder family, bnc_params.py reuse rule)) | `1050000.0` | `0.006857` |
| `CUR-HOT.lid` | `0.164` (stations/cure-station/units/cure-hotplate/02-design/calcs/cur_calcs_output.txt:45) | `0.3 N m` (stations/cure-station/units/cure-hotplate/02-design/design.md:249 (UNVERIFIED: assumed in the CUR-HOT design, OI-4)) | `1.48353 rad/s` (UNVERIFIED: no lid opening time in the CUR-HOT design; 85 deg in 1.0 s) | `2400.0` | `0.00858` |
| `WET-EXH.shutter` | `0.149` (stations/wet-station/units/extraction-containment/02-design/calcs/exh_calcs_output.txt:128) | `15.7 N` (stations/wet-station/units/extraction-containment/02-design/calcs/exh_calcs_output.txt:128) | `0.05 m/s` (stations/coat-station/units/spin-coater/02-design/calcs/cts_calcs_output.txt:93 (UNVERIFIED for WET-EXH: CTS-SPN meter-out speed used)) | `785000.0` | `0.001862` |

Hinge: the CUR-HOT lid turns about the C10 pin, 4.0 mm outboard of the pan edge (`twin.yaml` `hinge_offset`, from `cur_params.py` `HINGE_X = LID_HALF + 4.0`). Phase 1 put the axis on the pan edge, so the pan swept through the pin and the joint diverged at the 85° stop.
