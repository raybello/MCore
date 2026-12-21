# Plan clearance margin from the measured DR tracking displacement (generated)

Runs: track4/g3_policy_s9266, track4/g3_policy_s9366, track4/g3_control_s9266, track4/g3_policy_ff0.85, track4/g3_policy_ff1.15, track4/nom_0.03, track4/nom_0.10. D [mm] = the largest displacement of the body (bounding-box corners, nearest reference pose) on every moving step, per TCP speed class; p99.9 in brackets. Margin = 0.5 mm + D (self pairs D(a) + D(b)); a motion takes the largest D over the classes up to its own.

| Body | <=20 mm/s | 20-100 mm/s | 100-250 mm/s |
|---|---|---|---|
| base_link | 0.01 (0.01) | 0.01 (0.01) | 0.01 (0.01) |
| fork-neck | 9.72 (7.58) | 10.82 (7.94) | 10.77 (8.28) |
| fork-tines | 9.57 (7.26) | 10.15 (7.52) | 10.13 (7.73) |
| link1 | 0.41 (0.26) | 0.49 (0.28) | 0.53 (0.24) |
| link2 | 3.26 (2.66) | 3.61 (2.60) | 3.62 (2.27) |
| link3 | 6.82 (4.65) | 6.73 (4.15) | 6.34 (4.12) |
| link4 | 8.43 (6.00) | 8.41 (5.80) | 8.02 (5.75) |
| link5 | 7.57 (5.34) | 7.56 (5.39) | 7.17 (5.36) |
| link6 | 7.90 (5.90) | 7.94 (5.89) | 7.87 (5.93) |
| tool-docking | 9.34 (7.64) | 9.40 (7.58) | 9.09 (7.75) |
| tool-fork | 6.55 (5.63) | 7.43 (5.97) | 7.39 (5.82) |
| tool-none | 8.06 (6.13) | 8.36 (6.26) | 8.31 (6.63) |
| wafer | 7.35 (6.75) | 8.61 (7.30) | 8.37 (7.17) |

**Joint-max upper bound (A1, documented, not used):** sum_j e_j l_j with e = [0.458, 0.672, 0.72, 0.468, 0.398, 0.485] deg and levers [600.0, 450.0, 450.0, 150.0, 150.0, 150.0] mm/rad gives 19.76 mm at a fork point, against a measured fork displacement of 10.15 mm (1.9x) and a native clearance loss of at most 5.73 mm (3.4x).

**Convergence (running max of the per-episode largest displacement):**

- track4/g3_policy_s9266: 16 ep 7.44 mm, 32 ep 7.44 mm, 64 ep 7.44 mm, 128 ep 7.80 mm, 256 ep 7.80 mm, 512 ep 7.80 mm, 1024 ep 7.80 mm, 1536 ep 7.92 mm, 2048 ep 8.65 mm
- track4/g3_policy_s9366: 16 ep 4.62 mm, 32 ep 4.62 mm, 64 ep 4.98 mm, 128 ep 8.03 mm, 256 ep 8.03 mm, 512 ep 8.03 mm, 1024 ep 8.64 mm, 1536 ep 8.64 mm, 2048 ep 8.64 mm

**Slow-zone study** (largest displacement at <= 100 mm/s, constant slow nominal speed under DR; without / with the settle integral kept on below the slow joint speed):

| Run | base_link | fork-neck | fork-tines | link1 | link2 | link3 | link4 | link5 | link6 | tool-docking | tool-fork | tool-none | wafer |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| track4/nom_0.10_s1 | 0.01 / 0.01 | 8.04 / 0.57 | 7.65 / 0.52 | 0.38 / 0.04 | 2.88 / 0.22 | 5.33 / 0.33 | 7.03 / 0.47 | 6.23 / 0.42 | 6.59 / 0.46 | 8.02 / 0.38 | 6.06 / 0.43 | 6.48 / 0.49 | 7.23 / 0.48 |
| track4/nom_0.03 | 0.01 / 0.01 | 7.80 / 0.31 | 6.95 / 0.24 | 0.41 / 0.02 | 2.89 / 0.11 | 5.33 / 0.18 | 7.03 / 0.25 | 6.23 / 0.23 | 6.59 / 0.24 | 8.03 / 0.25 | 5.94 / 0.23 | 6.69 / 0.25 | 7.11 / 0.24 |
