# Plan clearance margin from the measured DR tracking displacement (generated)

Runs: sag/g3_s9266_vc_both, sag/vc_s9366, sag/vc_control, sag/vc_ff0.85, sag/vc_ff1.15, sag/vc_nom_0.03, sag/vc_nom_0.10. D [mm] = the largest displacement of the body (bounding-box corners, nearest reference pose) on every moving step, per TCP speed class; p99.9 in brackets. Margin = 0.5 mm + D (self pairs D(a) + D(b)); a motion takes the largest D over the classes up to its own.

| Body | <=20 mm/s | 20-100 mm/s | 100-250 mm/s |
|---|---|---|---|
| base_link | 0.01 (0.01) | 0.01 (0.01) | 0.01 (0.01) |
| fork-neck | 2.29 (2.22) | 2.37 (1.88) | 1.97 (1.18) |
| fork-tines | 2.13 (2.07) | 2.20 (1.70) | 1.65 (1.06) |
| link1 | 0.17 (0.17) | 0.19 (0.16) | 0.12 (0.09) |
| link2 | 0.93 (0.83) | 0.92 (0.80) | 0.81 (0.53) |
| link3 | 1.13 (1.07) | 1.53 (1.06) | 1.06 (0.73) |
| link4 | 1.55 (1.45) | 1.82 (1.36) | 1.37 (0.81) |
| link5 | 1.39 (1.32) | 1.66 (1.23) | 1.23 (0.73) |
| link6 | 1.55 (1.44) | 1.72 (1.31) | 1.35 (0.80) |
| tool-docking | 1.16 (1.08) | 1.69 (1.42) | 1.42 (1.00) |
| tool-fork | 1.63 (1.59) | 1.72 (1.41) | 1.40 (0.77) |
| tool-none | 1.56 (1.48) | 1.56 (1.32) | 1.37 (0.87) |
| wafer | 1.37 (1.33) | 1.49 (1.40) | 1.47 (1.07) |

**Joint-max upper bound (A1, documented, not used):** sum_j e_j l_j with e = [0.458, 0.672, 0.72, 0.468, 0.398, 0.485] deg and levers [600.0, 450.0, 450.0, 150.0, 150.0, 150.0] mm/rad gives 19.76 mm at a fork point, against a measured fork displacement of 2.20 mm (9.0x) and a native clearance loss of at most 5.73 mm (3.4x).

**Convergence (running max of the per-episode largest displacement):**

- sag/g3_s9266_vc_both: 16 ep 1.05 mm, 32 ep 1.05 mm, 64 ep 1.19 mm, 128 ep 1.19 mm, 256 ep 1.56 mm, 512 ep 1.56 mm, 1024 ep 1.67 mm, 1536 ep 1.67 mm, 2048 ep 1.67 mm
- sag/vc_s9366: 16 ep 1.30 mm, 32 ep 1.30 mm, 64 ep 1.30 mm, 128 ep 1.30 mm, 256 ep 1.30 mm, 512 ep 1.51 mm, 1024 ep 1.57 mm, 1536 ep 1.64 mm, 2048 ep 1.77 mm

**Slow-zone study** (largest displacement at <= 100 mm/s, constant slow nominal speed under DR; without / with the settle integral kept on below the slow joint speed):

| Run | base_link | fork-neck | fork-tines | link1 | link2 | link3 | link4 | link5 | link6 | tool-docking | tool-fork | tool-none | wafer |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| track4/nom_0.10_s1 | 0.01 / 0.01 | 8.04 / 0.57 | 7.65 / 0.52 | 0.38 / 0.04 | 2.88 / 0.22 | 5.33 / 0.33 | 7.03 / 0.47 | 6.23 / 0.42 | 6.59 / 0.46 | 8.02 / 0.38 | 6.06 / 0.43 | 6.48 / 0.49 | 7.23 / 0.48 |
| track4/nom_0.03 | 0.01 / 0.01 | 7.80 / 0.31 | 6.95 / 0.24 | 0.41 / 0.02 | 2.89 / 0.11 | 5.33 / 0.18 | 7.03 / 0.25 | 6.23 / 0.23 | 6.59 / 0.24 | 8.03 / 0.25 | 5.94 / 0.23 | 6.69 / 0.25 | 7.11 / 0.24 |
