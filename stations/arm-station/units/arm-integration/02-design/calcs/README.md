# ARM-INT calcs

Python 3.12+, numpy only. Run from this folder:

    python3 arm_calcs.py > arm_calcs_output.txt          # 15-25 min on a laptop (pose study with IK)

| File | Content |
|---|---|
| `arm_model.py` | B601-DM kinematics from the vendor URDF (joint origins, axes, limits, masses verbatim), FK, damped-least-squares IK, tool definitions (fork, changer, nozzle), link point clouds, clearance, gravity torques, base moment |
| `reach.py` | vectorised FK used for reach maps and IK seeds |
| `scene.py` | bench model in the deck frame: PRS (PRS-MFR rev. B, PRS-DCK, PRS-OPT envelope), station bodies, enclosure walls, every hand-off target, riser height, PRS axis, dock-plate offset |
| `study.py` | sampled joint-space map, map-seeded IK, pose scoring (acceptance limits), approach / release / retreat sequence |
| `arm_calcs.py` | sections A–L (see its docstring; L: the park cradle support, every margin ≥ 2); writes `poses_draft.yaml` and `data/park_f2.json` (the first, point-model park search; superseded) |
| `arm_calcs_output.txt` | last run |
| `poses_draft.yaml` | solved joint angles per station and pose: the seed of `config/poses.yaml` (R04) |
| `data/b601dm_collision_points.csv` | the vendor collision meshes downsampled to 8 mm voxels (centroid + radius), per link frame |
| `data/make_points.py` | regenerates the point-cloud CSV from the vendor meshes |
| `park_cradle.py` | park pose and park cradle (MCORE-240): margins, self, cell, envelope, seats and head profile, support LP, pad load, seat and final-leg clearance, power-off sag table, J4 housing proof, TPU hit (sections A–J, see its docstring). Needs the SW-ORC package with `twin/selfcol.py` (PR #77) and the vendor collision meshes (`VENDOR_MESHES`, from `arm_selfcol_cache.py` in SW-ORC) |
| `park_cradle_output.txt` | last run |
| `cradle_support.py` | the one source of the park cradle support dimensions (MCORE-240 Step 0, option A′): column at deck (618, 346), P10/P11 cantilevers, P10 43 mm under its head on a C15 post, P07 polygon and its deck-grid pin and bolts; envelope meshes used by `park_cradle.py` (rule 2, sag) and the constants used by `../cad/arm_int_cad.py` |
| `cradle_frame.py` | 3D Euler-Bernoulli frame (12 DOF beams, Roark J for the bars) used by `arm_calcs.py` L: static, hit, stiffness, first mode |
| `cradle_stackup.py` | worst-case build stack-up of the cradle's gaps to the nearest static parts (P07 → CTS-SPN M10 3.0 → 1.29 mm, floor 1.0); `cradle_stackup_output.txt` |
| `park_cradle_renders.py` | renders and GIFs of the cradle into `../img/park_cradle_*` |
| `data/park.json` | park pose, pre-seat, seats and head profiles, summary; read by `../cad/arm_int_cad.py` and `../cad/park_cradle_brep.py` |
| `data/park_sag.json`, `data/park_sag.jsonl` | power-off sag paths and results |
| `data/link4_j4_housing_faces.npy` | link4 faces of the J4 housing (review.md item 27) |
| `data/park_f2.json` | the old F2 park (record); §F2 also evaluates the seated park from `data/park.json` (MCORE-277) |
| `f9_cts_study/` | F9 feasibility study (CTS-SPN hand-off), see its README |

## Sources
* Arm: https://github.com/Seeed-Projects/reBot-DevArm at commit `99255f66f2667e8dd6cf914a09253947290d26e3`:
  `Rebot_Arm_description/DM/urdf/ReBot_Arm_DM.urdf`, `Rebot_Arm_description/DM/meshes/collision/*.STL`,
  `hardware/reBot_B601_DM/Metal_Parts/02_FLANGE.step`, `02_Gripper_Connector_A.step` (interface F), README
  (payload 1.5 kg, reach 767 mm, ~4.5 kg, repeatability < ±0.2 mm, DC 24 V, Python SDK / ROS 2). Hardware
  CERN-OHL-W-2.0, SDK Apache-2.0.
* `data/b601dm_collision_points.csv` regeneration: `python3 data/make_points.py <mesh dir> > data/b601dm_collision_points.csv`
  (8 mm voxels, centroid + largest vertex-to-centroid distance per voxel; reproduces the committed file exactly).
* Bench: plan.md v1.2 3.1; ICD-01 1.3/1.5; ICD-03 3.2–3.4; ICD-08 8.2; PRS-MFR rev. B design (PR #30: granite top
  103.0 mm above the deck, columns, bridge plate, tray); PRS-DCK design (PR #28: dock bar, plate at H_w + 49.5,
  release force, Ø60 master); FRM-BAS design (pedestal, C6, C10); ADR-0017 (riser ≤ 0.8 kg); mass roll-up v1.1.

## Method and limits
* Collision model: every station is an axis-aligned box. Arm links are their collision-mesh point clouds plus the
  voxel radius; tools are point sets with a radius. This is conservative for boxes that fill a station's whole
  footprint; each unit replaces its box with its real envelope when its design exists.
* A pose passes when it has ≥ 10° to every URDF limit, ≥ 20 mm to other stations, ≥ 10 mm to the station served,
  ≥ 30 mm to the enclosure walls and σ_min ≥ 0.10 m/rad, at the hand-off and at its approach, release and retreat.
* Paths between poses are not planned here; the driver interpolates in joint space with the keep-out check
  (design §5 R02), and `img/arm_paths.gif` shows the straight joint-space paths for illustration, ending with the
  pre-seat pose and the seating leg onto the park cradle from `data/park.json`.
