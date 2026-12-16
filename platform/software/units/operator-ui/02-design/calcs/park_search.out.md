# Park pose search (calcs/park_search.py)

Coarse grid 2880 poses, 144 clear; refined 343 poses, 272 clear.
Clear = SW-ORC self-collision ≥ 5 mm (vendor meshes, conservative) and the twin's ICD-03 cell rules, for fork (with / without wafer), bare changer and docking tool on the flange; joint margin ≥ 10°.

| rank | q deg | min self distance mm (5 mm pairs) | min cell margin above rule mm | Δ to ARM-INT park deg |
|---|---|---|---|---|
| 1 | [0.0, -65.0, -45.0, 65.0, 0.0, 0.0] | 28.7 | 16.0 | 36.7 |
| 2 | [0.0, -65.0, -45.0, 62.5, 0.0, 0.0] | 27.4 | 18.6 | 37.2 |
| 3 | [0.0, -62.5, -45.0, 70.0, 0.0, 0.0] | 29.6 | 20.1 | 37.2 |
| 4 | [0.0, -62.5, -45.0, 67.5, 0.0, 0.0] | 28.7 | 20.1 | 37.2 |
| 5 | [0.0, -62.5, -45.0, 72.5, 0.0, 0.0] | 30.4 | 18.8 | 37.2 |
| 6 | [0.0, -62.5, -45.0, 65.0, 0.0, 0.0] | 27.4 | 20.1 | 37.5 |
| 7 | [0.0, -62.5, -45.0, 62.5, 0.0, 0.0] | 26.0 | 20.1 | 37.9 |
| 8 | [0.0, -67.5, -47.5, 70.0, 0.0, 0.0] | 30.4 | 17.7 | 38.2 |
| 9 | [0.0, -67.5, -47.5, 67.5, 0.0, 0.0] | 29.6 | 18.9 | 38.3 |
| 10 | [0.0, -67.5, -47.5, 65.0, 0.0, 0.0] | 28.7 | 20.1 | 38.6 |

ARM-INT park [0.0, -75.0, -10.0, 70.0, 0.0, 0.0]: self pairs failing: base_link-link6 0.0 mm (red), link1-link5 0.0 mm (red), link1-link6 0.0 mm (red), link2-link5 0.0 mm (red), link2-link6 0.0 mm (red), base_link-tool-fork 0.0 mm (red), link1-tool-fork 0.0 mm (red), base_link-fork-neck 0.0 mm (red)
